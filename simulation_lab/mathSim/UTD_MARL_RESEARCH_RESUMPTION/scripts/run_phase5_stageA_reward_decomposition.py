"""
run_phase5_stageA_reward_decomposition.py
=========================================

PHASE 5 — Stage A: establish the actual incentive problem.

Before changing any reward, quantify (from real rollouts on the zero-divergence substrate)
how the episode reward is composed, and what it costs an agent to interact with memory.

Question (check.txt + endorsed plan, Stage A): does the CURRENT reward function make
memory-mediated coordination economically worthwhile from the policy's perspective?

Policies decomposed:
  random            — uniform action selection (non-learning reference)
  scripted_harvest  — always HARVEST (greedy extraction reference)
  scripted_m_rest   — environment-aware: REST when (A<0.01 and M>0.1) else HARVEST
                      (scripted upper-bound on the M-mediated recovery bonus; evidence of
                       ACCESSIBILITY, not learning, per the protocol)
  ppo_full          — PPO trained on the full observation (learned reference)

Metrics per policy:
  - reward decomposition: harvest / degradation / recovery / survival totals + shares
  - recovery-bonus realisation rate (how often the M-recovery gate is even eligible)
  - opportunity cost of REST: mean local resource forgone when choosing REST vs HARVEST
  - action distribution, resource extracted, mean local M

Read-only w.r.t. the substrate and the existing evidence. Writes only phase5_stageA_*.json.
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "MARL_LEARNING")))

from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, N_ACTIONS, HARVEST, REST,
)
from run_phase4_learned_stigmergy import train  # noqa: E402

GRID = (4, 4)
MAX_STEPS = 500
GRID_SEED = 1
EVAL_EPISODES = 40
TRAIN_EPISODES = 60


# ------------------------------------------------------------------------------------------------
# Policies -> action vector
# ------------------------------------------------------------------------------------------------
def _random_actions(env):
    return [int(np.random.randint(N_ACTIONS)) for _ in range(env.n_agents)]


def _scripted_harvest(env):
    return [HARVEST] * env.n_agents


def _scripted_m_rest(env):
    acts = []
    for i in range(env.n_agents):
        x, y = env.pos[i]
        st = env.grid.states[(x, y)]
        acts.append(REST if (st.activation < 0.01 and st.memory > 0.1) else HARVEST)
    return acts


def _ppo_actions(agents, obs):
    import torch
    acts = []
    for i in range(len(agents)):
        a, _ = agents[i].select_action(obs[i])
        acts.append(int(a))
    return acts


# ------------------------------------------------------------------------------------------------
# Rollout + aggregation
# ------------------------------------------------------------------------------------------------
def rollout(env, policy_fn, agents=None):
    obs = env.reset()
    recs = []
    for _ in range(MAX_STEPS):
        if agents is None:
            acts = policy_fn(env)
        else:
            acts = _ppo_actions(agents, obs)
        obs, rew, done, _ = env.step(acts)
        recs.extend(env.last_records)
        if done[0]:
            break
    return recs


def aggregate(recs, episodes):
    n = len(recs)
    comp = {k: sum(r[k] for r in recs) for k in ("harvest", "degradation", "recovery", "survival", "total")}
    actions = np.zeros(N_ACTIONS)
    for r in recs:
        actions[r["action"]] += 1
    harvest_steps = [r for r in recs if r["action"] == HARVEST]
    rest_steps = [r for r in recs if r["action"] == REST]
    elig = sum(1 for r in recs if r["recovery_eligible"])
    extracted = sum(r["yield"] for r in recs)

    def _mean(xs, key):
        return float(np.mean([r[key] for r in xs])) if xs else 0.0

    return {
        "steps": n,
        "episodes": episodes,
        "totals": {k: float(v) for k, v in comp.items()},
        "shares": {k: float(comp[k] / comp["total"]) if comp["total"] else 0.0
                   for k in ("harvest", "degradation", "recovery", "survival")},
        "per_step_total": float(comp["total"] / n) if n else 0.0,
        "recovery_eligible_steps": elig,
        "recovery_eligible_frac": float(elig / n) if n else 0.0,
        "action_dist": (actions / max(1, n)).tolist(),
        "resource_extracted_total": float(extracted),
        "mean_res_at_harvest": _mean(harvest_steps, "res_here"),   # realised yield opportunity
        "mean_res_at_rest": _mean(rest_steps, "res_here"),         # forgone harvest (opportunity cost)
        "mean_yield_when_harvest": _mean(harvest_steps, "yield"),
        "mean_M_here": _mean(recs, "M_here"),
        "mean_M_here_when_rest": _mean(rest_steps, "M_here"),
    }


def main():
    out = {"config": {"grid": list(GRID), "max_steps": MAX_STEPS, "eval_episodes": EVAL_EPISODES,
                      "train_episodes": TRAIN_EPISODES, "seed": GRID_SEED},
           "policies": {}}

    plans = [
        ("random", _random_actions, None),
        ("scripted_harvest", _scripted_harvest, None),
        ("scripted_m_rest", _scripted_m_rest, None),
    ]

    for name, fn, _ in plans:
        all_recs = []
        for ep in range(EVAL_EPISODES):
            env = FaithfulMARLEnv(grid_size=GRID, n_agents=2, max_steps=MAX_STEPS,
                                  obs_mode="full", seed=GRID_SEED + 9000 + ep)
            all_recs.extend(rollout(env, fn))
        out["policies"][name] = aggregate(all_recs, EVAL_EPISODES)
        print(f"[eval] {name:>16}  done", flush=True)

    # Learned reference
    print(f"[train] ppo_full ({TRAIN_EPISODES} eps) ...", flush=True)
    agents = train("full", 2, episodes=TRAIN_EPISODES, seed=GRID_SEED)
    all_recs = []
    for ep in range(EVAL_EPISODES):
        env = FaithfulMARLEnv(grid_size=GRID, n_agents=2, max_steps=MAX_STEPS,
                              obs_mode="full", seed=GRID_SEED + 9000 + ep)
        all_recs.extend(rollout(env, None, agents=agents))
    out["policies"]["ppo_full"] = aggregate(all_recs, EVAL_EPISODES)

    path = os.path.join(_HERE, "phase5_stageA_reward_decomposition.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)

    # ---- report ------------------------------------------------------------------------------
    print("\n" + "=" * 100)
    print("PHASE 5 — STAGE A: REWARD DECOMPOSITION (per-episode totals, 2 agents avg over episodes)")
    print("=" * 100)
    hdr = f"{'policy':>16} {'total/ep':>9} {'harvest':>9} {'degrade':>9} {'recovery':>9} {'surv':>8} {'recov%':>7} {'elig%':>6}"
    print(hdr)
    for name in ["random", "scripted_harvest", "scripted_m_rest", "ppo_full"]:
        p = out["policies"][name]
        te = p["per_step_total"] * MAX_STEPS  # approx per episode (both agents, capped steps)
        print(f"{name:>16} {te:>9.1f} "
              f"{p['shares']['harvest']*100:>8.2f}% {p['shares']['degradation']*100:>8.2f}% "
              f"{p['shares']['recovery']*100:>8.3f}% {p['shares']['survival']*100:>7.2f}% "
              f"{p['recovery_eligible_frac']*100:>6.2f}%")

    print("\nOpportunity cost of interacting with memory (mean local resource):")
    print(f"{'policy':>16} {'res@HARVEST':>12} {'res@REST':>10} {'yield@HARV':>11} {'M@REST':>9} {'extracted':>11}")
    for name in ["random", "scripted_harvest", "scripted_m_rest", "ppo_full"]:
        p = out["policies"][name]
        print(f"{name:>16} {p['mean_res_at_harvest']:>12.2f} {p['mean_res_at_rest']:>10.2f} "
              f"{p['mean_yield_when_harvest']:>11.2f} {p['mean_M_here_when_rest']:>9.4f} "
              f"{p['resource_extracted_total']:>11.0f}")

    # the headline ratio
    s = out["policies"]["scripted_m_rest"]
    if s["totals"]["recovery"] > 0 and s["steps"]:
        ratio = s["totals"]["recovery"] / s["totals"]["total"]
        print(f"\nBest-case M-recovery share achievable by a scripted environment-aware agent: "
              f"{ratio*100:.3f}% of total reward.")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
