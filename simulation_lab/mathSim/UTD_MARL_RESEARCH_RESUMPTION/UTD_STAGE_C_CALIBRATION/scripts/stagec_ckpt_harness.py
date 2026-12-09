"""
stagec_ckpt_harness.py
======================

Checkpointed variant of `stagec_harness.train_run`.

WHY THIS FILE EXISTS
--------------------
`stagec_harness.train_run` is a monolithic loop that only returns after the full
100,000-step budget, so an interrupted run loses all work. This module reproduces the
SAME loop with an episode-boundary checkpoint hook. The frozen scientific modules
(`java_faithful_substrate`, `faithful_marl_env`, `ppo_architecture`, `stagec_env`,
and `stagec_harness`) are imported UNMODIFIED — no equation, coefficient, reward,
action, observation or PPO setting is changed here.

WHY RESUME IS BIT-IDENTICAL
---------------------------
The substrate and environment are fully deterministic and consume NO global RNG:
  * `java_faithful_substrate.Grid.integrate` uses a deterministic hash (no RNG);
  * `faithful_marl_env.reset()` is deterministic (no RNG);
  * `ShamMARLEnv.reset()` draws its permutation from a LOCAL
    `np.random.default_rng([sham_seed, episode_index])`, not the global stream.
The only global RNG consumers in a training run are inside the PPO agent:
  * `torch` global RNG via `Categorical(logits).sample()` in `select_action`;
  * `numpy` global RNG via `np.random.permutation` in `update()`.
Consequently, at an EPISODE BOUNDARY the complete resumable state is:
  * every agent's actor/critic parameters + optimizers,
  * the numpy global RNG state,
  * the torch global RNG state,
  * the number of completed episodes.
Because the environment is re-`reset()` deterministically at the start of every
episode, no environment state needs to be persisted beyond the episode index (this
equivalence is asserted by the infrastructure recovery test).
"""

from __future__ import annotations

import os
import sys

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.join(_HERE, "MARL_LEARNING"))

from ppo_architecture import RolloutBuffer  # noqa: E402
from stagec_env import ARMS, BUDGET_STEPS, GRID, MAX_STEPS, N_AGENTS, make_env  # noqa: E402
from stagec_harness import (  # noqa: E402
    GAMMA, LAM, MINI_BATCH, PPO_EPOCHS, _seed_everything, make_ppo,
)

try:  # N_ACTIONS is defined by the frozen env
    from faithful_marl_env import N_ACTIONS  # noqa: E402
except Exception:  # pragma: no cover
    N_ACTIONS = 6


# ==================================================================== snapshot / restore
def snapshot_agents(agents, episodes_done):
    """Capture the full resumable training state at an episode boundary."""
    return {
        "episodes_done": int(episodes_done),
        "numpy_rng_state": np.random.get_state(),
        "torch_rng_state": torch.get_rng_state(),
        "agents": [
            {
                "actor": a.actor.state_dict(),
                "critic": a.critic.state_dict(),
                "actor_opt": a.actor_optimizer.state_dict(),
                "critic_opt": a.critic_optimizer.state_dict(),
                "total_steps": int(a.total_steps),
                "update_count": int(a.update_count),
                "epoch": int(a.epoch),
            }
            for a in agents
        ],
    }


def restore_agents(agents, snap):
    """Restore a snapshot into freshly built agents. Raises on structural mismatch."""
    if len(snap["agents"]) != len(agents):
        raise ValueError("agent-count mismatch between checkpoint and run")
    for a, s in zip(agents, snap["agents"]):
        a.actor.load_state_dict(s["actor"])
        a.critic.load_state_dict(s["critic"])
        a.actor_optimizer.load_state_dict(s["actor_opt"])
        a.critic_optimizer.load_state_dict(s["critic_opt"])
        a.total_steps = s.get("total_steps", 0)
        a.update_count = s.get("update_count", 0)
        a.epoch = s.get("epoch", 0)
    np.random.set_state(snap["numpy_rng_state"])
    torch.set_rng_state(snap["torch_rng_state"])


# ==================================================================== checkpointed trainer
def train_run_ckpt(arm, run_seed, budget_steps=BUDGET_STEPS, grid_size=GRID,
                   n_agents=N_AGENTS, max_steps=MAX_STEPS, sham_seed=None,
                   verbose=False, resume_state=None, on_checkpoint=None,
                   ckpt_every=1):
    """Faithful mirror of `stagec_harness.train_run` with an episode-boundary hook.

    Parameters
    ----------
    resume_state : dict | None
        A snapshot from `snapshot_agents`. When supplied, training continues from
        `resume_state["episodes_done"]` with RNG/params restored (bit-identical).
    on_checkpoint : callable(snapshot, episodes_done) | None
        Invoked after every `ckpt_every` completed episodes.

    Returns
    -------
    (agents, env, episodes_done)
    """
    assert arm in ARMS, arm
    _seed_everything(run_seed)
    env = make_env(arm, seed=run_seed, grid_size=grid_size, n_agents=n_agents,
                   max_steps=max_steps, sham_seed=sham_seed)
    agents = [make_ppo(env.obs_dim, seed=(int(run_seed) * 131 + i)) for i in range(n_agents)]
    episodes = max(1, int(budget_steps) // int(max_steps))

    start_ep = 0
    if resume_state is not None:
        restore_agents(agents, resume_state)
        start_ep = int(resume_state["episodes_done"])

    for ep in range(start_ep, episodes):
        # ---- episode rollout (identical to stagec_harness.train_run) ----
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
        # ---- checkpoint hook (does NOT consume RNG, so trajectory is unchanged) ----
        if on_checkpoint is not None and ((ep + 1) % int(ckpt_every) == 0):
            on_checkpoint(snapshot_agents(agents, ep + 1), ep + 1)

    return agents, env, episodes


if __name__ == "__main__":
    # Identity + recovery smoke (short budget, 16x16) — NOT the calibration.
    import copy
    import json
    import time
    from stagec_harness import evaluate_run

    BUDGET = 5000           # 10 episodes at 500 steps
    t0 = time.time()
    a_ref, _, _ = train_run_ckpt("B_full", run_seed=0, budget_steps=BUDGET, grid_size=(16, 16))
    ref = evaluate_run(a_ref, "B_full", eval_seed=1000, eval_episodes=2, grid_size=(16, 16))

    # interrupt at episode 5 then resume to completion
    seen = {}

    def _cb(snap, done):
        seen["snap"] = copy.deepcopy(snap)

    _, _, _ = train_run_ckpt("B_full", run_seed=0, budget_steps=2500, grid_size=(16, 16),
                             on_checkpoint=_cb, ckpt_every=5)
    a_res, _, _ = train_run_ckpt("B_full", run_seed=0, budget_steps=BUDGET, grid_size=(16, 16),
                                 resume_state=seen["snap"])
    res = evaluate_run(a_res, "B_full", eval_seed=1000, eval_episodes=2, grid_size=(16, 16))

    print(json.dumps({
        "P_sampled_reference": ref["P_sampled"],
        "P_sampled_resumed": res["P_sampled"],
        "bit_identical": ref["P_sampled"] == res["P_sampled"],
        "elapsed_s": round(time.time() - t0, 2),
    }, indent=2))
