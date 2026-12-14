"""
run_fixed_policy.py
===================
Run the Phase 13A fixed-policy factorial experiment.

Design: backend x environment x regeneration x policy x seed.
Primary unit: one episode.  Seeds are paired across every factor.

Writes:
  results/episodes_<tag>.jsonl     one machine-readable record per episode
  results/summary_<tag>.json      run manifest and aggregate counts
  trajectories/<tag>.npz          optional per-step trajectories for a subset

Usage:
  python run_fixed_policy.py --tag main
  python run_fixed_policy.py --tag ablation --ablation zero --envs ... 
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import time
from typing import Iterable, List, Sequence

import numpy as np

import phase13a_common as P
import phase13a_env as E
import phase13a_policies as POL


def _split(s: str, allowed: Sequence[str]) -> List[str]:
    if not s or s == "all":
        return list(allowed)
    out = [x.strip() for x in s.split(",") if x.strip()]
    for x in out:
        if x not in allowed:
            raise ValueError(f"unknown value {x!r}; allowed {allowed}")
    return out


def episode_metrics(env: E.ForagingEnv) -> dict:
    recs = env.step_records
    n = float(env.n_agents * env.horizon)
    total_harvest = float(sum(r["yield"] for r in recs))
    total_reward = float(sum(r["reward"] for r in recs))
    moves = sum(1 for r in recs if r["action"] in (2, 3, 4, 5))
    revisits = [r for r in recs if r["revisit"]]
    intervals = [r["revisit_interval"] for r in revisits if r["revisit_interval"] is not None]
    harvested_cells = {(r["x"], r["y"]) for r in recs if r["yield"] > 0}
    visited_cells = set()
    for i in range(env.n_agents):
        visited_cells |= env.visited[i]
    return {
        "total_harvest": total_harvest,
        "total_reward": total_reward,
        "discovery_rate_per_step": float(len(harvested_cells) / max(1, env.horizon)),
        "unique_harvested_cells": int(len(harvested_cells)),
        "unique_visited_cells": int(len(visited_cells)),
        "coverage": float(len(visited_cells) / (env.w * env.h)),
        "revisitation_count": int(len(revisits)),
        "revisitation_mean_interval": float(np.mean(intervals)) if intervals else None,
        "revisitation_median_interval": float(np.median(intervals)) if intervals else None,
        "premature_revisits_025": int(sum(r["premature_025"] for r in recs)),
        "premature_revisits_050": int(sum(r["premature_050"] for r in recs)),
        "premature_revisits_075": int(sum(r["premature_075"] for r in recs)),
        "premature_fraction_050": (float(sum(r["premature_050"] for r in recs)) / len(revisits)
                                   if revisits else None),
        "time_at_depleted_fraction": float(sum(r["at_depleted"] for r in recs) / n),
        "time_exploring_fraction": float(sum(r["exploring"] for r in recs) / n),
        "yield_per_move": float(total_harvest / moves) if moves else None,
        "yield_per_time": float(total_harvest / max(1, env.horizon)),
        "resource_at_revisit_mean": (float(np.mean([r["target_resource_fraction"] for r in revisits]))
                                     if revisits else None),
        "trace_at_decision_mean": float(np.mean([r["pre_trace"] for r in recs])),
        "age_at_decision_mean": float(np.mean([r["pre_age"] for r in recs])),
        "final_resource_total": float(env.resource.sum()),
        "final_capacity_total": float(env.capacity.sum()),
        "trace_summary_end": env._substrate_summary(),
        "actions_harvest": int(sum(1 for r in recs if r["action"] == 0)),
        "actions_rest": int(sum(1 for r in recs if r["action"] == 1)),
        "actions_move": int(moves),
    }


def run_episode(backend: str, environment: str, regen: str, policy: str, seed: int,
                ablation: str = "intact", trajectory: bool = False) -> dict:
    env = E.ForagingEnv(backend, environment, regen, seed, ablation=ablation,
                        record_fields=trajectory)
    for _ in range(env.horizon):
        actions = [POL.act(policy, env.observe(i)) for i in range(env.n_agents)]
        env.step(actions)
    m = episode_metrics(env)
    rec = {
        "phase": "13A",
        "backend": backend,
        "environment": environment,
        "regen": regen,
        "policy": policy,
        "seed": int(seed),
        "ablation": ablation,
        "horizon": env.horizon,
        **m,
    }
    if trajectory:
        rec["_trajectory"] = env.trajectory
    return rec


def _worker(task):
    return run_episode(*task[:5], ablation=task[5], trajectory=task[6])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="main")
    ap.add_argument("--seeds", default="all")
    ap.add_argument("--backends", default="all")
    ap.add_argument("--envs", default="all")
    ap.add_argument("--regens", default="all")
    ap.add_argument("--policies", default="all")
    ap.add_argument("--ablation", default="intact",
                    choices=("intact", "zero", "permute", "uniform"))
    ap.add_argument("--trajectory", action="store_true")
    ap.add_argument("--jobs", type=int, default=1)
    args = ap.parse_args(argv)

    seeds = ([int(x) for x in args.seeds.split(",")] if args.seeds != "all"
             else list(P.SEEDS))
    backends = _split(args.backends, P.BACKENDS)
    envs = _split(args.envs, P.ENVIRONMENTS)
    regens = _split(args.regens, tuple(P.REGEN_RATES))
    policies = _split(args.policies, P.POLICIES)

    P.write_config()
    os.makedirs(P.RESULTS_DIR, exist_ok=True)
    os.makedirs(P.TRAJ_DIR, exist_ok=True)
    episodes_path = os.path.join(P.RESULTS_DIR, f"episodes_{args.tag}.jsonl")
    summary_path = os.path.join(P.RESULTS_DIR, f"summary_{args.tag}.json")
    traj_path = os.path.join(P.TRAJ_DIR, f"{args.tag}.npz")

    t0 = time.time()
    count = 0
    traj_rows = []
    tasks = [(backend, environment, regen, policy, seed, args.ablation, args.trajectory)
             for backend in backends for environment in envs for regen in regens
             for policy in policies for seed in seeds]
    with open(episodes_path, "w") as f:
        if args.jobs > 1 and not args.trajectory:
            with mp.Pool(processes=args.jobs) as pool:
                iterator = pool.imap(_worker, tasks, chunksize=2)
                for rec in iterator:
                    f.write(json.dumps(rec, default=P.json_default) + "\n")
                    f.flush()
                    count += 1
                    if count % 100 == 0:
                        elapsed = time.time() - t0
                        msg = f"{count} episodes, {elapsed:.1f}s, {count / elapsed:.2f}/s"
                        print(msg, flush=True)
                        P.log("run_fixed_policy", msg)
        else:
            for task in tasks:
                rec = run_episode(*task[:5], ablation=task[5], trajectory=task[6])
                if args.trajectory:
                    tr = rec.pop("_trajectory")
                    traj_rows.append({"meta": {k: rec[k] for k in
                                               ("backend", "environment", "regen",
                                                "policy", "seed", "ablation")},
                                      "rows": tr})
                f.write(json.dumps(rec, default=P.json_default) + "\n")
                count += 1
                if count % 100 == 0:
                    elapsed = time.time() - t0
                    msg = f"{count} episodes, {elapsed:.1f}s, {count / elapsed:.2f}/s"
                    print(msg, flush=True)
                    P.log("run_fixed_policy", msg)
    summary = {
        "tag": args.tag,
        "ablation": args.ablation,
        "seeds": seeds,
        "backends": backends,
        "environments": envs,
        "regens": regens,
        "policies": policies,
        "episode_count": count,
        "elapsed_seconds": round(time.time() - t0, 3),
        "episodes_file": os.path.relpath(episodes_path, P._PHASE),
        "trajectories_file": os.path.relpath(traj_path, P._PHASE) if args.trajectory else None,
        "config": P.PREREGISTRATION,
    }
    if args.trajectory and traj_rows:
        # Store trajectory metadata as JSON string and each row list as object array.
        meta = np.array([json.dumps(r["meta"], sort_keys=True) for r in traj_rows], dtype=object)
        rows = np.array([json.dumps(r["rows"], default=P.json_default) for r in traj_rows],
                        dtype=object)
        np.savez_compressed(traj_path, meta=meta, rows=rows)
    P.atomic_json(summary_path, summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "config"}, indent=2))
    P.log("run_fixed_policy", f"done tag={args.tag} count={count} elapsed={summary['elapsed_seconds']}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
