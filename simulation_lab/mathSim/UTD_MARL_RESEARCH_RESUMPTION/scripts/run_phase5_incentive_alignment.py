"""
run_phase5_incentive_alignment.py
=================================

PHASE 5 — Incentive Alignment and Causal Learning of Stigmergic Coordination.

Central question:
    Can two independently acting agents LEARN to use persistent modifications of a shared
    UTD substrate to improve their JOINT performance, without direct communication?

Substrate dynamics are frozen (zero-divergence port). Only the REWARD CHANNEL varies:

  baseline      — production reward (recovery bonus 0.3).              [control]
  mem_incentive — recovery bonus scaled up (MDIR_BETA) so M-use is economically worthwhile.
  coord         — mem_incentive + a producer bonus: when agent j collects the M-recovery
                  bonus, the agent i who deposited the trace (last_producer) is also rewarded.
                  This is the counterfactual coordination term (J_trace - J_counterfactual;
                  the M-ablated twin yields zero by construction).

For every trained policy we run FROZEN-POLICY CAUSAL EVALUATIONS on the SAME frozen weights:
  intact   (full obs)   — baseline behaviour
  m_ablate (M hidden)   — does behaviour depend on the M signal?
  sham_M   (M replaced by a position-decoupled pattern) — does behaviour track GENUINE M,
             or merely any M-shaped input? (guards against proxy-metric inflation)

Multi-seed (SEEDS). Writes only phase5_results.json. Read-only wrt the substrate and prior evidence.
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

from phase5_env import Phase5Env, MDIR_BETA, PRODUCER_BONUS  # noqa: E402
from faithful_marl_env import N_ACTIONS  # noqa: E402
from run_phase4_learned_stigmergy import make_ppo, GAMMA, LAM  # noqa: E402
from ppo_architecture import RolloutBuffer  # noqa: E402

GRID = (4, 4)
MAX_STEPS = 500
EPISODES = 70
SEEDS = [1, 2, 3]

# (condition name, reward_mode, train obs_mode)
CONDITIONS = [
    ("baseline", "baseline", "full"),
    ("mem_incentive", "mem_incentive", "full"),
    ("coord", "coord", "full"),
    ("coord_scaled", "coord", "scaled"),        # observability variant (M amplified in obs)
    ("coord_mablate", "coord", "m_ablation"),   # necessity control (M hidden from obs)
]


# ------------------------------------------------------------------------------------------------
def train(reward_mode, obs_mode, n_agents, episodes, seed):
    env = Phase5Env(reward_mode=reward_mode, obs_mode=obs_mode, grid_size=GRID,
                    n_agents=n_agents, max_steps=MAX_STEPS, seed=seed)
    agents = [make_ppo(env.obs_dim, seed=seed * 101 + i) for i in range(n_agents)]
    for ep in range(episodes):
        obs = env.reset()
        bufs = [RolloutBuffer(env.obs_dim, N_ACTIONS, MAX_STEPS, gamma=GAMMA, lam=LAM,
                              estimator="gae") for _ in range(n_agents)]
        for t in range(MAX_STEPS):
            actions, lps, vals = [], [], []
            for i in range(n_agents):
                a, lp = agents[i].select_action(obs[i])
                with torch.no_grad():
                    v = agents[i].critic(torch.tensor(obs[i], dtype=torch.float32)).item()
                actions.append(a); lps.append(lp); vals.append(v)
            nobs, rews, dones, _ = env.step(actions)
            for i in range(n_agents):
                bufs[i].add(obs[i], actions[i], lps[i], rews[i], vals[i], done=False,
                            truncated=bool(dones[i]))
            obs = nobs
            if dones[0]:
                break
        for i in range(n_agents):
            agents[i].update(bufs[i], epochs=4, mini_batch_size=128)
    return agents


def evaluate(agents, reward_mode, obs_mode, n_agents, seed, episodes=12):
    """Frozen-policy rollout. Records action probabilities (for M-sensitivity) and returns."""
    samples = []          # (local_M, probs[6])
    returns = []
    adist = np.zeros(N_ACTIONS)
    mem_sum = 0.0
    prod_sum = 0.0
    for ep in range(episodes):
        env = Phase5Env(reward_mode=reward_mode, obs_mode=obs_mode, grid_size=GRID,
                        n_agents=n_agents, max_steps=MAX_STEPS, seed=seed + 7000 + ep)
        obs = env.reset()
        tot = [0.0] * n_agents
        for t in range(MAX_STEPS):
            actions = []
            for i in range(n_agents):
                with torch.no_grad():
                    logits = agents[i].actor(obs[i])
                    probs = torch.softmax(logits, dim=-1).cpu().numpy()
                a = int(np.random.choice(N_ACTIONS, p=probs))
                actions.append(a)
                adist[a] += 1
                samples.append((env.local_memory(i), probs))
            obs, rews, dones, _ = env.step(actions)
            for i in range(n_agents):
                tot[i] += rews[i]
                mem_sum += env.last_records[i].get("mem_incentive", 0.0)
                prod_sum += env.last_records[i].get("coord_credit", 0.0)
            if dones[0]:
                break
        returns.extend(tot)
    tv, thr, d_rest, d_harv = _m_sensitivity(samples)
    return {
        "return": float(np.mean(returns)),
        "m_sensitivity_TV": tv, "dP_rest": d_rest, "dP_harvest": d_harv,
        "action_dist": (adist / max(1, adist.sum())).tolist(),
        "mem_bonus_total": float(mem_sum), "producer_credit_total": float(prod_sum),
    }


def _m_sensitivity(samples):
    if not samples:
        return 0.0, 0.0, 0.0, 0.0
    ms = np.array([s[0] for s in samples])
    ps = np.array([s[1] for s in samples], dtype=np.float64)
    thr = float(np.median(ms))
    hi, lo = ps[ms > thr], ps[ms <= thr]
    if len(hi) < 10 or len(lo) < 10:
        return 0.0, thr, 0.0, 0.0
    mhi, mlo = hi.mean(0), lo.mean(0)
    tv = 0.5 * float(np.abs(mhi - mlo).sum())
    return tv, thr, float(mhi[1] - mlo[1]), float(mhi[0] - mlo[0])


def _tv_between(p, q):
    p = np.asarray(p, dtype=np.float64); q = np.asarray(q, dtype=np.float64)
    return 0.5 * float(np.abs(p - q).sum())


COND_KEYS = ["intact_return", "m_ablate_return", "sham_return", "ret_drop_mablate",
             "ret_drop_sham", "m_sensitivity_TV", "dP_rest", "dP_harvest",
             "tv_intact_vs_mablate", "tv_intact_vs_sham", "mem_bonus_total",
             "producer_credit_total"]
STD_KEYS = ["intact_return", "m_sensitivity_TV", "dP_rest", "tv_intact_vs_mablate",
            "tv_intact_vs_sham"]


def run_condition(name, rmode, tob):
    per_seed = []
    for seed in SEEDS:
        print(f"[train] {name} seed={seed} (reward={rmode}, obs={tob}) ...", flush=True)
        agents = train(rmode, tob, 2, EPISODES, seed)
        intact = evaluate(agents, rmode, tob, 2, seed)
        mabl = evaluate(agents, rmode, "m_ablation", 2, seed)
        sham = evaluate(agents, rmode, "sham_M", 2, seed)
        rec = {
            "seed": seed,
            "intact_return": intact["return"], "m_ablate_return": mabl["return"],
            "sham_return": sham["return"],
            "ret_drop_mablate": intact["return"] - mabl["return"],
            "ret_drop_sham": intact["return"] - sham["return"],
            "m_sensitivity_TV": intact["m_sensitivity_TV"],
            "dP_rest": intact["dP_rest"], "dP_harvest": intact["dP_harvest"],
            "tv_intact_vs_mablate": _tv_between(intact["action_dist"], mabl["action_dist"]),
            "tv_intact_vs_sham": _tv_between(intact["action_dist"], sham["action_dist"]),
            "action_dist_intact": intact["action_dist"],
            "mem_bonus_total": intact["mem_bonus_total"],
            "producer_credit_total": intact["producer_credit_total"],
        }
        per_seed.append(rec)
        print(f"        intact={intact['return']:.1f} mabl={mabl['return']:.1f} "
              f"sham={sham['return']:.1f}  M_sens={intact['m_sensitivity_TV']:.3f} "
              f"dPrest={intact['dP_rest']:+.3f}  TV(i,mabl)={rec['tv_intact_vs_mablate']:.3f} "
              f"mem={intact['mem_bonus_total']:.0f} prod={intact['producer_credit_total']:.0f}",
              flush=True)

    def m(k):
        return float(np.mean([s[k] for s in per_seed]))

    def sd(k):
        return float(np.std([s[k] for s in per_seed]))

    return {"per_seed": per_seed,
            "mean": {k: m(k) for k in COND_KEYS},
            "std": {k: sd(k) for k in STD_KEYS}}


def _cfg():
    return {"grid": list(GRID), "episodes": EPISODES, "seeds": SEEDS,
            "mdir_beta": MDIR_BETA, "producer_bonus": PRODUCER_BONUS,
            "note": "frozen substrate; only reward channel varies"}


def _print_summary(results):
    print("\n" + "=" * 104)
    print("PHASE 5 SUMMARY — incentive alignment (mean over %d seeds)" % len(SEEDS))
    print("=" * 104)
    print(f"{'condition':>14} {'intact':>8} {'m_abl':>8} {'sham':>8} {'Δmabl':>8} {'Δsham':>8} "
          f"{'M_sens':>7} {'dPrest':>7} {'TVi,mabl':>9} {'TVi,sham':>9} {'mem$':>8} {'prod$':>8}")
    for name, _, _ in CONDITIONS:
        mm = results[name]["mean"]
        print(f"{name:>14} {mm['intact_return']:>8.1f} {mm['m_ablate_return']:>8.1f} "
              f"{mm['sham_return']:>8.1f} {mm['ret_drop_mablate']:>+8.1f} {mm['ret_drop_sham']:>+8.1f} "
              f"{mm['m_sensitivity_TV']:>7.3f} {mm['dP_rest']:>+7.3f} "
              f"{mm['tv_intact_vs_mablate']:>9.3f} {mm['tv_intact_vs_sham']:>9.3f} "
              f"{mm['mem_bonus_total']:>8.0f} {mm['producer_credit_total']:>8.0f}")


def aggregate():
    """Merge the per-condition files written by parallel runs into phase5_results.json."""
    out = {"config": _cfg(), "results": {}}
    for name, _, _ in CONDITIONS:
        p = os.path.join(_HERE, f"phase5_results_{name}.json")
        with open(p) as f:
            out["results"][name] = json.load(f)["results"][name]
    path = os.path.join(_HERE, "phase5_results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    _print_summary(out["results"])
    print(f"\nWrote {path}")


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only == "aggregate":
        aggregate()
        return
    if only:  # run a single condition (for parallel execution) -> per-condition file
        entry = next(c for c in CONDITIONS if c[0] == only)
        res = run_condition(*entry)
        path = os.path.join(_HERE, f"phase5_results_{only}.json")
        with open(path, "w") as f:
            json.dump({"config": _cfg(), "results": {only: res}}, f, indent=2)
        print(f"Wrote {path}")
        return

    out = {"config": _cfg(), "results": {}}
    for c in CONDITIONS:
        out["results"][c[0]] = run_condition(*c)
    path = os.path.join(_HERE, "phase5_results.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)
    _print_summary(out["results"])
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
