"""
stagec_runner.py
================

Parallel, resumable runner for the Stage C calibration and confirmatory studies.

One experimental unit = one independent training run at the frozen configuration.
For every training seed `s` the four-arm star runs:

    A_resource_only, B_full, M_ablation, S_sham     (B is the shared hub)

so a completed seed contributes the three confirmatory contrasts:
    H1   : Δ_s = P_s^B − P_s^A
    H3a  : d_s = TV(P_s^B, P_s^{M_ablation})
    H3b  : d_s = TV(P_s^B, P_s^{S_sham})

Each run is persisted as its own JSON artifact (run-level action distributions), so
the study is resumable and never overwrites prior results.

This module does NOT touch the frozen substrate/environment/agent source; it only
drives the already-verified `stagec_env` / `stagec_harness` layers.

Usage
-----
  python stagec_runner.py --study calibration --seeds 0 1 2 --workers 3 \
      --outdir ../stagec_calibration --budget-steps 100000
  python stagec_runner.py --study <name> --seeds-start 100 --seeds-count <N> \
      --workers 3 --outdir ../stagec_confirmatory
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "MARL_LEARNING")))

from stagec_env import ARMS, BUDGET_STEPS, GRID, MAX_STEPS, N_AGENTS  # noqa: E402

ALL_ARMS = ("A_resource_only", "B_full", "M_ablation", "S_sham")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _source_hashes():
    return {
        "stagec_env.py": sha256(os.path.join(_HERE, "stagec_env.py")),
        "stagec_harness.py": sha256(os.path.join(_HERE, "stagec_harness.py")),
        "stagec_runner.py": sha256(os.path.join(_HERE, "stagec_runner.py")),
        "faithful_marl_env.py": sha256(os.path.join(_HERE, "faithful_marl_env.py")),
        "java_faithful_substrate.py": sha256(os.path.join(_HERE, "java_faithful_substrate.py")),
        "ppo_architecture.py": sha256(os.path.normpath(
            os.path.join(_HERE, "..", "..", "MARL_LEARNING", "ppo_architecture.py"))),
    }


def _git_summary():
    def run(args):
        try:
            return subprocess.check_output(["git"] + args, cwd=os.path.normpath(
                os.path.join(_HERE, "..", "..", "..", "..")), stderr=subprocess.DEVNULL,
                text=True).strip()
        except Exception as e:  # pragma: no cover
            return f"<unavailable: {e}>"
    return {"HEAD": run(["rev-parse", "HEAD"]),
            "porcelain": run(["status", "--porcelain"]).splitlines()}


# ==================================================================== worker
def _worker(payload):
    job, cfg = payload
    import torch
    torch.set_num_threads(1)
    from stagec_harness import evaluate_run, train_run

    arm, run_seed = job
    t0 = time.time()
    grid = tuple(cfg["grid"])
    agents, _ = train_run(arm, run_seed, budget_steps=cfg["budget_steps"],
                          grid_size=grid, n_agents=cfg["n_agents"], max_steps=cfg["max_steps"])
    ev = evaluate_run(agents, arm, eval_seed=cfg["eval_seed_base"] + int(run_seed),
                      eval_episodes=cfg["eval_episodes"], grid_size=grid,
                      n_agents=cfg["n_agents"], max_steps=cfg["max_steps"])
    return {
        "arm": arm, "run_seed": int(run_seed),
        "budget_steps": cfg["budget_steps"], "grid": cfg["grid"],
        "n_agents": cfg["n_agents"], "max_steps": cfg["max_steps"],
        "eval_seed": cfg["eval_seed_base"] + int(run_seed),
        "eval_episodes": cfg["eval_episodes"],
        "wall_s": round(time.time() - t0, 2),
        **ev,
    }


def _artifact_path(outdir, arm, run_seed):
    return os.path.join(outdir, f"{arm}__seed{run_seed}.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--study", required=True)
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--seeds-start", type=int, default=0)
    ap.add_argument("--seeds-count", type=int, default=0)
    ap.add_argument("--arms", nargs="*", default=list(ALL_ARMS))
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--budget-steps", type=int, default=BUDGET_STEPS)
    ap.add_argument("--grid", type=int, default=GRID[0])
    ap.add_argument("--max-steps", type=int, default=MAX_STEPS)
    ap.add_argument("--n-agents", type=int, default=N_AGENTS)
    ap.add_argument("--eval-episodes", type=int, default=10)
    ap.add_argument("--eval-seed-base", type=int, default=1000)
    ap.add_argument("--assignment-seed", type=int, default=20261209)
    args = ap.parse_args()

    os.makedirs(args.outdir, exist_ok=True)
    if args.seeds:
        seeds = list(args.seeds)
    else:
        seeds = list(range(args.seeds_start, args.seeds_start + args.seeds_count))

    cfg = {
        "study": args.study, "budget_steps": args.budget_steps,
        "grid": [args.grid, args.grid], "max_steps": args.max_steps,
        "n_agents": args.n_agents, "eval_episodes": args.eval_episodes,
        "eval_seed_base": args.eval_seed_base, "arms": args.arms, "seeds": seeds,
        "assignment_seed": args.assignment_seed,
    }

    manifest_path = os.path.join(args.outdir, "manifest.json")
    if not os.path.exists(manifest_path):
        from stagec_harness import assignment_vector
        manifest = {
            "study": args.study, "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "config": cfg, "source_hashes": _source_hashes(),
            "within_pair_assignment_Z": assignment_vector(len(seeds), args.assignment_seed),
            "git": _git_summary(),
        }
        with open(manifest_path, "w") as f:
            json.dump(manifest, f, indent=2)
        print(f"[runner] wrote manifest -> {manifest_path}", flush=True)

    jobs = [(arm, s) for s in seeds for arm in args.arms]
    todo = [j for j in jobs if not os.path.exists(_artifact_path(args.outdir, j[0], j[1]))]
    print(f"[runner] study={args.study} seeds={seeds} arms={args.arms} "
          f"jobs={len(jobs)} pending={len(todo)} workers={args.workers}", flush=True)
    if not todo:
        print("[runner] nothing to do (all artifacts present).", flush=True)
        return

    t0 = time.time()
    done = 0
    from multiprocessing import get_context
    ctx = get_context("fork")
    with ctx.Pool(processes=args.workers) as pool:
        for rec in pool.imap_unordered(_worker, [(j, cfg) for j in todo]):
            path = _artifact_path(args.outdir, rec["arm"], rec["run_seed"])
            with open(path, "w") as f:
                json.dump(rec, f, indent=2)
            done += 1
            elapsed = time.time() - t0
            print(f"[runner] {done}/{len(todo)}  {rec['arm']} seed={rec['run_seed']} "
                  f"wall={rec['wall_s']}s  elapsed={elapsed/60:.1f}min", flush=True)

    print(f"[runner] DONE study={args.study} runs={done} total_min={(time.time()-t0)/60:.1f}",
          flush=True)


if __name__ == "__main__":
    main()
