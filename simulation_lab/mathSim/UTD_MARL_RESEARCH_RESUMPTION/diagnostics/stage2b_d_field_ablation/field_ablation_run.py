"""
field_ablation_run.py
=====================

Orchestrator for the Stage 2b-D **Per-Field Evaluation-Time Ablation**.

Runs the 8 conditions x 6 registered seeds (48 evaluation units) of the frozen arm-B policy in
parallel worker processes, persisting one atomic JSON per (condition, seed) under ``runs/`` so the
job is fully RESUMABLE.  It never retrains, never modifies a checkpoint, and never touches any
historical artifact.

After the units complete it assembles ``FIELD_ABLATION_RUNS.jsonl`` (one JSON object per rollout)
from the per-unit files and appends to ``FIELD_ABLATION_EXECUTION.log``.

USAGE
-----
    python3 field_ablation_run.py --workers 3
    python3 field_ablation_run.py --conditions BASE,A_ZERO --seeds 0,1 --workers 2

Nothing here mutates a frozen source.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import field_ablation_lib as L  # noqa: E402

LOG_PATH = os.path.join(_HERE, "FIELD_ABLATION_EXECUTION.log")
RUNS_JSONL = os.path.join(_HERE, "FIELD_ABLATION_RUNS.jsonl")


def _log(msg):
    line = f"[{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}] {msg}"
    print(line, flush=True)
    with open(LOG_PATH, "a") as f:
        f.write(line + "\n")
        f.flush()


def unit_path(cond, seed):
    return os.path.join(_HERE, "runs", f"{cond}_seed{int(seed)}.json")


def _unit_done(path):
    if not os.path.exists(path):
        return False
    try:
        with open(path) as f:
            rec = json.load(f)
        return (rec.get("E_prim", {}).get("sampled", {}).get("recovery_mean") is not None
                and rec.get("probe", {}).get("grid_state_hash") is not None)
    except Exception:
        return False


def _worker(job):
    """Top-level worker (picklable for spawn): run one unit and report status."""
    cond, seed = job["condition"], job["seed"]
    t = time.time()
    try:
        rec = L.run_condition_seed(job)
        return {"condition": cond, "seed": seed, "ok": True,
                "wall": round(time.time() - t, 1),
                "recovery_prim_sampled": rec["E_prim"]["sampled"]["recovery_mean"]}
    except Exception as exc:  # keep the pool alive; report the failure
        import traceback
        return {"condition": cond, "seed": seed, "ok": False,
                "wall": round(time.time() - t, 1), "error": repr(exc),
                "traceback": traceback.format_exc()}


def build_jobs(conditions, seeds, expected_snap):
    return [{"condition": c, "seed": s, "outdir": _HERE, "expected_snap": expected_snap}
            for c in conditions for s in seeds]


def assemble_runs_jsonl(conditions, seeds):
    """Flatten the per-unit files into ``FIELD_ABLATION_RUNS.jsonl`` (one object per rollout)."""
    n = 0
    with open(RUNS_JSONL, "w") as out:
        for cond in conditions:
            for seed in seeds:
                p = unit_path(cond, seed)
                if not os.path.exists(p):
                    continue
                with open(p) as f:
                    rec = json.load(f)
                for tier in ("E_prim", "E_gen"):
                    for mode in ("sampled", "greedy"):
                        for r in rec[tier][f"{mode}_records"]:
                            line = {
                                "condition": cond, "seed": seed, "arm_policy": "B",
                                "tier": tier, "mode": mode,
                                "centre": r.get("centre"), "offset": r.get("offset"),
                                "start": r.get("start"), "steps": r.get("steps"),
                                "recovery": r.get("recovery"),
                                "reward_components": r.get("reward_components"),
                                "eligible_steps": r.get("eligible_steps"),
                                "steps_on_patch": r.get("steps_on_patch"),
                                "discovered": r.get("discovered"),
                                "time_to_discovery": r.get("time_to_discovery"),
                                "action_counts": r.get("action_counts"),
                                "entropy_mean": r.get("entropy_mean"),
                                "harvest_used": r.get("harvest_used"),
                                "agent_cell_fields": r.get("agent_cell_fields"),
                                "agent_final_pos": r.get("agent_final_pos"),
                                "final_state_hash": r.get("final_state_hash"),
                                "final_resource_hash": r.get("final_resource_hash"),
                            }
                            out.write(json.dumps(line, sort_keys=True) + "\n")
                            n += 1
    return n


def main(argv=None):
    ap = argparse.ArgumentParser(description="Per-field ablation evaluation orchestrator")
    ap.add_argument("--conditions", default=",".join(L.CONDITIONS))
    ap.add_argument("--seeds", default=",".join(str(s) for s in L.G2.SEEDS))
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    conditions = [c for c in args.conditions.split(",") if c.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip() != ""]
    for c in conditions:
        if c not in L.CONDITIONS:
            raise SystemExit(f"unknown condition {c!r}; valid: {L.CONDITIONS}")

    os.makedirs(os.path.join(_HERE, "runs"), exist_ok=True)

    # Parent builds the snapshot once (fast) purely to fix the expected hash for the workers.
    L.B.activate("accelerated")
    L.B.limit_threads(1)
    snap, snap_h = L.B.build_snapshot()

    todo = [j for j in build_jobs(conditions, seeds, snap_h)
            if not _unit_done(unit_path(j["condition"], j["seed"]))]
    done_already = len(conditions) * len(seeds) - len(todo)

    _log(f"RUN start workers={args.workers} snapshot={snap_h} "
         f"conditions={conditions} seeds={seeds} units_total={len(conditions)*len(seeds)} "
         f"already_done={done_already} todo={len(todo)}")
    if args.dry_run:
        for j in todo:
            _log(f"DRY-RUN would run {j['condition']} seed={j['seed']}")
        return 0
    if not todo:
        _log("RUN nothing to do; all units present")
    else:
        ctx = mp.get_context("spawn")
        n_ok = n_fail = 0
        with ctx.Pool(processes=args.workers, maxtasksperchild=1) as pool:
            for res in pool.imap_unordered(_worker, todo):
                tag = f"{res['condition']}/seed{res['seed']}"
                if res["ok"]:
                    n_ok += 1
                    _log(f"unit {tag} OK wall={res['wall']}s "
                         f"recovery_prim_sampled={round(res['recovery_prim_sampled'],4)}")
                else:
                    n_fail += 1
                    _log(f"unit {tag} FAILED wall={res['wall']}s error={res['error']}")
                    with open(LOG_PATH, "a") as f:
                        f.write(res.get("traceback", "") + "\n")
        _log(f"RUN pool finished ok={n_ok} failed={n_fail}")

    n_lines = assemble_runs_jsonl(conditions, seeds)
    _log(f"RUN assembled FIELD_ABLATION_RUNS.jsonl lines={n_lines}")

    missing = [f"{j['condition']}/seed{j['seed']}" for j in build_jobs(conditions, seeds, snap_h)
               if not _unit_done(unit_path(j["condition"], j["seed"]))]
    _log(f"RUN coverage complete={len(missing) == 0} missing={missing}")
    return 0 if not missing else 2


if __name__ == "__main__":
    sys.exit(main())
