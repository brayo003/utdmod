"""
run_phase4_learned_stigmergy.py
===============================

PHASE 4 — Learned exploitation of the demonstrated environmental memory.

Question (check.txt Phase 4): can PPO discover a policy that exploits persistent
environmental history left by ANOTHER agent, without direct communication?

Runs on the zero-divergence substrate (faithful_marl_env -> java_faithful_substrate).

Conditions (reward structure held fixed; only the OBSERVATION / learner varies):
  1. full           (2 agents) — full substrate observation.
  2. m_ablation     (2 agents) — M zeroed in observation; tests dependence on M.
  3. resource_only  (2 agents) — all substrate fields zeroed; resource + position only.
  4. random         (2 agents) — untrained random policy (non-learning baseline).
  5. full_solo      (1 agent)  — controlled: only the agent's OWN trace exists
                                 (other-agent-trace control).

Metrics: episode return, total resource, and an M-SENSITIVITY score = total-variation
distance between the action distribution in high-M vs low-M chunks (0 = ignores M,
1 = fully determined by M).

Determinism: all seeds fixed. Reported numbers are exact for the given seed.
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "MARL_LEARNING")))

from faithful_marl_env import FaithfulMARLEnv, N_ACTIONS  # noqa: E402
from ppo_architecture import PPOAgent, PPODiscreteActor, PPOCritic, RolloutBuffer  # noqa: E402

GAMMA = 0.99
LAM = 0.95
EPISODES = 150
MAX_STEPS = 500
GRID = (4, 4)


def make_ppo(obs_dim=32, seed=0):
    torch.manual_seed(seed)
    actor = PPODiscreteActor(observation_dim=obs_dim, hidden_dim=64, n_actions=N_ACTIONS)
    critic = PPOCritic(observation_dim=obs_dim, hidden_dim=64)
    return PPOAgent(actor_critic=(actor, critic), lr=3e-4, gamma=GAMMA, lam=LAM,
                    clip_epsilon=0.2, entropy_coeff=0.01, value_coeff=0.5,
                    grad_clip=0.5, device="cpu")


def train(obs_mode, n_agents, episodes=EPISODES, seed=0, max_steps=MAX_STEPS):
    env = FaithfulMARLEnv(grid_size=GRID, n_agents=n_agents, max_steps=max_steps,
                          obs_mode=obs_mode, seed=seed)
    agents = [make_ppo(env.obs_dim, seed=seed * 101 + i) for i in range(n_agents)]
    ep_returns = []
    for ep in range(episodes):
        obs = env.reset()
        bufs = [RolloutBuffer(env.obs_dim, N_ACTIONS, max_steps, gamma=GAMMA, lam=LAM,
                              estimator="gae") for _ in range(n_agents)]
        tot = [0.0] * n_agents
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
                tot[i] += rews[i]
            obs = nobs
            if dones[0]:
                break
        for i in range(n_agents):
            agents[i].update(bufs[i], epochs=4, mini_batch_size=128)
        ep_returns.append(float(np.mean(tot)))
    return agents


def evaluate(agents, obs_mode, n_agents, seed, episodes=10, random=False):
    """Roll out the (stochastic) policy, recording (local M, action-probability vector).

    Probabilities — not sampled actions — are recorded so the M-sensitivity metric measures
    the policy itself rather than sampling noise.
    """
    samples = []            # (local_M, probs[6])
    returns = []
    for ep in range(episodes):
        env = FaithfulMARLEnv(grid_size=GRID, n_agents=n_agents, max_steps=MAX_STEPS,
                              obs_mode=obs_mode, seed=seed + 7000 + ep)
        obs = env.reset()
        tot = [0.0] * n_agents
        for t in range(MAX_STEPS):
            actions = []
            for i in range(n_agents):
                if random:
                    probs = np.ones(N_ACTIONS, dtype=np.float64) / N_ACTIONS
                else:
                    with torch.no_grad():
                        logits = agents[i].actor(obs[i])
                        probs = torch.softmax(logits, dim=-1).cpu().numpy()
                a = int(np.random.choice(N_ACTIONS, p=probs))
                actions.append(a)
                samples.append((env.local_memory(i), probs))
            obs, rews, dones, _ = env.step(actions)
            for i in range(n_agents):
                tot[i] += rews[i]
            if dones[0]:
                break
        returns.extend(tot)
    return samples, float(np.mean(returns))


def m_sensitivity(samples):
    """TV distance between the policy's MEAN action distribution in high-M vs low-M chunks,
    plus the REST-probability gap (REST is the action that collects the M-dependent recovery bonus)."""
    if not samples:
        return 0.0, 0.0, 0.0, 0.0
    ms = np.array([s[0] for s in samples])
    ps = np.array([s[1] for s in samples], dtype=np.float64)   # (N, 6)
    thr = float(np.median(ms))
    hi, lo = ps[ms > thr], ps[ms <= thr]
    if len(hi) < 10 or len(lo) < 10:
        return 0.0, thr, 0.0, 0.0
    mhi, mlo = hi.mean(0), lo.mean(0)
    tv = 0.5 * float(np.abs(mhi - mlo).sum())
    d_rest = float(mhi[1] - mlo[1])       # REST (index 1)
    d_harv = float(mhi[0] - mlo[0])       # HARVEST (index 0)
    return tv, thr, d_rest, d_harv


def main():
    results = {"config": {"grid": list(GRID), "episodes": EPISODES, "max_steps": MAX_STEPS,
                          "gamma": GAMMA, "lam": LAM, "n_actions": N_ACTIONS},
               "conditions": {}}

    plan = [
        ("full", "full", 2),
        ("m_ablation", "m_ablation", 2),
        ("resource_only", "resource_only", 2),
        ("full_solo", "full", 1),
    ]

    for name, mode, na in plan:
        print(f"[train] {name} (obs={mode}, agents={na}) ...", flush=True)
        agents = train(mode, na, seed=1)
        samples, ret = evaluate(agents, mode, na, seed=1)
        tv, thr, d_rest, d_harv = m_sensitivity(samples)
        results["conditions"][name] = {
            "obs_mode": mode, "n_agents": na, "eval_return": ret,
            "m_sensitivity_TV": tv, "m_median": thr,
            "delta_p_rest_hi_minus_lo": d_rest, "delta_p_harvest_hi_minus_lo": d_harv,
        }
        print(f"        return={ret:.1f}  M_sens(TV)={tv:.3f}  dP(rest)={d_rest:+.3f}", flush=True)

    # Random (non-learning) baseline
    print("[eval ] random ...", flush=True)
    samples, ret = evaluate(None, "full", 2, seed=1, random=True)
    tv, thr, d_rest, d_harv = m_sensitivity(samples)
    results["conditions"]["random"] = {
        "obs_mode": "full", "n_agents": 2, "eval_return": ret,
        "m_sensitivity_TV": tv, "m_median": thr,
        "delta_p_rest_hi_minus_lo": d_rest, "delta_p_harvest_hi_minus_lo": d_harv,
    }
    print(f"        return={ret:.1f}  M_sens(TV)={tv:.3f}  dP(rest)={d_rest:+.3f}", flush=True)

    out = os.path.join(_HERE, "phase4_results.json")
    with open(out, "w") as f:
        json.dump(results, f, indent=2)

    print("\n" + "=" * 78)
    print("PHASE 4 SUMMARY — learned exploitation of environmental memory")
    print("=" * 78)
    print(f"{'condition':>14} {'return':>9} {'M_sens(TV)':>11} {'dP(rest)':>10} {'dP(harvest)':>12}")
    for name in ["full", "m_ablation", "resource_only", "full_solo", "random"]:
        c = results["conditions"][name]
        print(f"{name:>14} {c['eval_return']:>9.1f} {c['m_sensitivity_TV']:>11.3f} "
              f"{c['delta_p_rest_hi_minus_lo']:>+10.3f} {c['delta_p_harvest_hi_minus_lo']:>+12.3f}")
    print(f"\nWrote {out}")


if __name__ == "__main__":
    main()
