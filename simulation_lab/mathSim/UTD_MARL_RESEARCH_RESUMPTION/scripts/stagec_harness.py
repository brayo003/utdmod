"""
stagec_harness.py
=================

Stage C training / evaluation harness for the frozen 32x32 configuration.

Responsibilities
----------------
* Frozen PPO construction (`make_ppo`) — identical hyperparameters to the Phase-4
  reference harness, held constant across ALL arms.
* `train_run(arm, run_seed, ...)` — one independent training run = one experimental unit.
  Budget is fixed at `BUDGET_STEPS` (100,000 env steps = 200 episodes x 500).
* `evaluate_run(...)` — frozen-policy evaluation on a DISJOINT evaluation seed. Records the
  run-level marginal action distribution (primary behavioural estimand) in three flavours:
    - sampled   (empirical argmax over sampled actions)   -> primary
    - policy    (mean of the softmax action-probability vector) -> secondary
    - greedy    (distribution of argmax actions)          -> robustness
* `pair_assignment(pair_index, assignment_seed)` — randomized within-pair A/B assignment
  (Z ∈ {+1,-1}), drawn independently per training-seed pair from a recorded seed. This is
  the randomization justification for the sharp-null sign-flip test.
* Determinism: every run reseeds numpy + torch from derived seeds, so identical
  (arm, run_seed, config) reproduces identical behaviour.

NO reward, action-space, architecture or substrate change is made here.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "MARL_LEARNING")))

from faithful_marl_env import N_ACTIONS  # noqa: E402
from ppo_architecture import PPOAgent, PPODiscreteActor, PPOCritic, RolloutBuffer  # noqa: E402
from stagec_env import (  # noqa: E402
    ARMS, ARM_OBS_MODE, BUDGET_STEPS, GRID, MAX_STEPS, N_AGENTS, EPISODES_PER_RUN, make_env,
)

# ------------------------------------------------------------------ frozen PPO config
GAMMA = 0.99
LAM = 0.95
LR = 3e-4
CLIP = 0.2
ENTROPY = 0.01
VALUE_COEF = 0.5
GRAD_CLIP = 0.5
PPO_EPOCHS = 4
MINI_BATCH = 128

FROZEN_PPO = dict(lr=LR, gamma=GAMMA, lam=LAM, clip_epsilon=CLIP, entropy_coeff=ENTROPY,
                  value_coeff=VALUE_COEF, grad_clip=GRAD_CLIP, device="cpu")


def make_ppo(obs_dim, seed):
    torch.manual_seed(int(seed))
    actor = PPODiscreteActor(observation_dim=obs_dim, hidden_dim=64, n_actions=N_ACTIONS)
    critic = PPOCritic(observation_dim=obs_dim, hidden_dim=64)
    return PPOAgent(actor_critic=(actor, critic), **FROZEN_PPO)


def _seed_everything(run_seed):
    """Derived, independent seeds per run so runs are reproducible yet mutually independent."""
    base = int(run_seed)
    np.random.seed((base * 1000003 + 11) % (2**31 - 1))
    torch.manual_seed((base * 1000033 + 17) % (2**31 - 1))


# ==================================================================== randomized assignment
def pair_assignment(pair_index, assignment_seed):
    """Z ∈ {+1,-1} for one training-seed pair, drawn independently from a recorded seed.

    Z=+1 -> execution slot 0 receives the B (full) condition, slot 1 receives A (resource-only).
    Z=-1 -> the reverse. Under the sharp null (observation condition has no effect on the
    behavioural distribution) the two executions are exchangeable, so the realized assignment
    is a genuine randomization and licenses an exact sign-flip test.
    """
    rng = np.random.default_rng([int(assignment_seed), int(pair_index)])
    return 1 if rng.random() < 0.5 else -1


def assignment_vector(n_pairs, assignment_seed):
    return [pair_assignment(k, assignment_seed) for k in range(n_pairs)]


# ==================================================================== training
def train_run(arm, run_seed, budget_steps=BUDGET_STEPS, grid_size=GRID, n_agents=N_AGENTS,
              max_steps=MAX_STEPS, sham_seed=None, verbose=False):
    """One independent training run. Returns (agents, env)."""
    assert arm in ARMS, arm
    _seed_everything(run_seed)
    env = make_env(arm, seed=run_seed, grid_size=grid_size, n_agents=n_agents,
                   max_steps=max_steps, sham_seed=sham_seed)
    agents = [make_ppo(env.obs_dim, seed=(int(run_seed) * 131 + i)) for i in range(n_agents)]
    episodes = max(1, int(budget_steps) // int(max_steps))
    for ep in range(episodes):
        obs = env.reset()
        bufs = [RolloutBuffer(env.obs_dim, N_ACTIONS, max_steps, gamma=GAMMA, lam=LAM,
                              estimator="gae") for _ in range(n_agents)]
        for t in range(max_steps):
            actions, lps, vals = [], [], []
            for i in range(n_agents):
                a, lp = agents[i].select_action(obs[i])
                with torch.no_grad():
                    v = agents[i].critic(torch.tensor(obs[i], dtype=torch.float32)).item()
                actions.append(a); lps.append(lp); vals.append(v)
            nobs, rews, dones, _ = env.step(actions)
            for i in range(n_agents):
                bufs[i].add(obs[i], actions[i], lps[i], rews[i], vals[i],
                            done=False, truncated=bool(dones[i]))
            obs = nobs
            if dones[0]:
                break
        for i in range(n_agents):
            agents[i].update(bufs[i], epochs=PPO_EPOCHS, mini_batch_size=MINI_BATCH)
        if verbose and (ep + 1) % max(1, episodes // 10) == 0:
            print(f"    [train] arm={arm} seed={run_seed} ep={ep+1}/{episodes}", flush=True)
    return agents, env


# ==================================================================== evaluation
def _policy_probs(agent, obs):
    with torch.no_grad():
        logits = agent.actor(obs)
        return torch.softmax(logits, dim=-1).cpu().numpy().astype(np.float64)


def evaluate_run(agents, arm, eval_seed, eval_episodes, grid_size=GRID, n_agents=N_AGENTS,
                 max_steps=MAX_STEPS, sham_seed=None):
    """Frozen-policy evaluation. Eval env seed is disjoint from the training seed.

    Returns a dict with the run-level marginal action distributions and returns.
    """
    rng = np.random.default_rng([int(eval_seed), 424242])
    n_actions = N_ACTIONS
    sampled = np.zeros(n_actions, dtype=np.float64)
    greedy = np.zeros(n_actions, dtype=np.float64)
    policy_sum = np.zeros(n_actions, dtype=np.float64)
    n_steps = 0
    returns = []
    for ep in range(eval_episodes):
        env = make_env(arm, seed=int(eval_seed) + 7000 + ep, grid_size=grid_size,
                       n_agents=n_agents, max_steps=max_steps, sham_seed=sham_seed)
        obs = env.reset()
        tot = [0.0] * n_agents
        for t in range(max_steps):
            actions = []
            for i in range(n_agents):
                probs = _policy_probs(agents[i], obs[i])
                policy_sum += probs
                g = int(np.argmax(probs))
                s = int(rng.choice(n_actions, p=probs / probs.sum()))
                sampled[s] += 1.0
                greedy[g] += 1.0
                actions.append(s)
                n_steps += 1
            obs, rews, dones, _ = env.step(actions)
            for i in range(n_agents):
                tot[i] += rews[i]
            if dones[0]:
                break
        returns.extend(tot)
    if n_steps == 0:
        n_steps = 1
    return {
        "P_sampled": (sampled / sampled.sum()).tolist(),
        "P_policy": (policy_sum / policy_sum.sum()).tolist(),
        "P_greedy": (greedy / greedy.sum()).tolist(),
        "n_action_samples": int(sampled.sum()),
        "eval_return_mean": float(np.mean(returns)) if returns else 0.0,
    }


def tv(p, q):
    p = np.asarray(p, dtype=np.float64); q = np.asarray(q, dtype=np.float64)
    return 0.5 * float(np.abs(p - q).sum())


if __name__ == "__main__":
    import json
    import time
    # Tiny smoke: 1 episode, 16x16 — verifies wiring + determinism (NOT the calibration).
    t0 = time.time()
    a1, _ = train_run("B_full", run_seed=0, budget_steps=MAX_STEPS, grid_size=(16, 16),
                      verbose=False)
    r1 = evaluate_run(a1, "B_full", eval_seed=1000, eval_episodes=2, grid_size=(16, 16))
    a2, _ = train_run("B_full", run_seed=0, budget_steps=MAX_STEPS, grid_size=(16, 16))
    r2 = evaluate_run(a2, "B_full", eval_seed=1000, eval_episodes=2, grid_size=(16, 16))
    print(json.dumps({"P_sampled": r1["P_sampled"],
                      "reproducible": r1["P_sampled"] == r2["P_sampled"],
                      "elapsed_s": round(time.time() - t0, 2)}, indent=2))
