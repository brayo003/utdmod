"""
field_ablation_run.py (V2)
==========================

Orchestrator for the Stage 2b-D **Per-Field Evaluation-Time Ablation**, V2 design
(n = 9 independent arm-B policy seeds: [0,1,2,3,4,5,7,8,9]; 8 conditions; 72 units).

V2 behaviour relative to the original orchestrator
--------------------------------------------------
* Seed/condition/design defaults come from ``FIELD_ABLATION_DESIGN_V2.json`` via
  ``field_ablation_config_v2`` (the protected ``stage2b_d_gate2_common.SEEDS`` is not edited).
* New evaluation units are written to the isolated V2 output tree
  ``diagnostics/stage2b_d_field_ablation/redesign/runs/``; existing legacy units under
  ``diagnostics/stage2b_d_field_ablation/runs/`` are never modified, renamed or overwritten.
* The 9 legacy units are reused ONLY after an automated compatibility check (file SHA-256
  manifest, condition/seed, snapshot hash, config fingerprint, zeroed field metadata, arm policy).
* Every job carries the expected arm-B checkpoint SHA-256 (legacy manifest; fresh seeds pending
  training until an extension checkpoint exists) and the worker verifies it before evaluation.
* Workers/probes/reward probes are unchanged: this file never trains, never modifies a checkpoint,
  and imports the registered Gate-2 modules unmodified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import numpy as np  # noqa: E402

import field_ablation_config_v2 as CFG  # noqa: E402
import field_ablation_lib as L          # noqa: E402

LEGACY_RUNS_DIR = CFG.LEGACY_RUNS_DIR
V2_OUTPUT_ROOT = CFG.V2_OUTPUT_ROOT
V2_RUNS_DIR = CFG.V2_RUNS_DIR


def _sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _log(log_path, msg):
    line = f"[{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}] {msg}"
    print(line, flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(log_path)), exist_ok=True)
    with open(log_path, "a") as f:
        f.write(line + "\n")
        f.flush()


def unit_path(outdir, cond, seed):
    return os.path.join(outdir, "runs", f"{cond}_seed{int(seed)}.json")


def legacy_unit_path(cond, seed):
    return os.path.join(LEGACY_RUNS_DIR, f"{cond}_seed{int(seed)}.json")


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


def _legacy_unit_compatible(path, cond, seed):
    """Fast compatibility gate used by the scheduler before reusing an existing legacy unit.

    Full structural/integrity compatibility is independently re-verified by the integrity and
    compatibility modules before reporting/analysis.  Here we require the frozen file hash from
    the V2 design manifest (if recorded) and the core identity/metadata fields.
    """
    key = f"{cond}_seed{int(seed)}"
    if not os.path.exists(path):
        return False
    expected_sha = CFG.LEGACY_UNIT_SHA256.get(key)
    if expected_sha is not None and _sha256_file(path) != expected_sha:
        return False
    try:
        with open(path) as f:
            rec = json.load(f)
    except Exception:
        return False
    if rec.get("condition") != cond or int(rec.get("seed", -1)) != int(seed):
        return False
    if rec.get("arm_policy") != "B":
        return False
    if rec.get("snapshot_hash") != CFG.SNAPSHOT_HASH:
        return False
    if rec.get("config_fingerprint") != CFG.CONFIG_FINGERPRINT:
        return False
    if rec.get("zeroed_block_fields") != list(CFG.expected_zero_fields(cond)):
        return False
    exp_abs = CFG.expected_zero_indices(cond)
    got_abs = rec.get("zeroed_absolute_indices")
    if cond == "SPATIAL_SHAM":
        if got_abs != "ALL_5_FIELDS_VIA_SHAM":
            return False
    else:
        if got_abs != list(exp_abs or ()):
            return False
    return True


def resolve_unit_path(outdir, cond, seed):
    """Return the accepted on-disk path for (cond, seed), or None if it still needs evaluation.

    Precedence: new V2 unit in outdir, else a compatible legacy unit (read-only reuse).
    """
    newp = unit_path(outdir, cond, seed)
    if _unit_done(newp):
        return newp
    if int(seed) in CFG.LEGACY_SEEDS:
        leg = legacy_unit_path(cond, seed)
        if _unit_done(leg) and _legacy_unit_compatible(leg, cond, seed):
            return leg
    return None


def _worker(job):
    cond, seed = job["condition"], job["seed"]
    t = time.time()
    try:
        rec = L.run_condition_seed(job)
        return {"condition": cond, "seed": seed, "ok": True,
                "wall": round(time.time() - t, 1),
                "recovery_prim_sampled": rec["E_prim"]["sampled"]["recovery_mean"]}
    except Exception as exc:
        import traceback
        return {"condition": cond, "seed": seed, "ok": False,
                "wall": round(time.time() - t, 1), "error": repr(exc),
                "traceback": traceback.format_exc()}


def build_jobs(conditions, seeds, expected_snap, outdir=None):
    outdir = outdir or CFG.V2_OUTPUT_ROOT
    jobs = []
    for c in conditions:
        for s in seeds:
            cpin = CFG.checkpoint_record(s)
            jobs.append({
                "condition": c, "seed": int(s), "outdir": outdir,
                "expected_snap": expected_snap,
                "expected_ckpt_sha256": cpin.get("sha256"),
            })
    return jobs


def assemble_runs_jsonl(conditions, seeds, outdir=None, jsonl_path=None):
    outdir = outdir or CFG.V2_OUTPUT_ROOT
    jsonl_path = jsonl_path or os.path.join(outdir, "FIELD_ABLATION_RUNS_N9.jsonl")
    os.makedirs(outdir, exist_ok=True)
    n = 0
    missing = []
    with open(jsonl_path, "w") as out:
        for cond in conditions:
            for seed in seeds:
                p = resolve_unit_path(outdir, cond, seed)
                if p is None:
                    missing.append((cond, seed))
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
    return n, missing


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2b-D field ablation V2 evaluation orchestrator")
    ap.add_argument("--conditions", default=",".join(CFG.CONDITIONS))
    ap.add_argument("--seeds", default=",".join(str(s) for s in CFG.SEEDS))
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--outdir", default=CFG.V2_OUTPUT_ROOT)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    conditions = [c for c in args.conditions.split(",") if c.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip() != ""]
    for c in conditions:
        if c not in CFG.CONDITIONS:
            raise SystemExit(f"unknown condition {c!r}; valid: {CFG.CONDITIONS}")
    if len(seeds) != len(set(seeds)):
        raise SystemExit("duplicate seeds in --seeds")
    unknown = [s for s in seeds if s not in CFG.SEEDS]
    if unknown:
        raise SystemExit(f"unregistered V2 seeds {unknown}; registered: {CFG.SEEDS}")

    outdir = os.path.abspath(args.outdir)
    if os.path.abspath(outdir) == os.path.abspath(_HERE):
        raise SystemExit("refusing to use the legacy field-ablation directory as V2 outdir")
    os.makedirs(os.path.join(outdir, "runs"), exist_ok=True)
    log_path = os.path.join(outdir, "FIELD_ABLATION_EXECUTION_N9.log")

    L.B.activate("accelerated")
    L.B.limit_threads(1)
    snap, snap_h = L.B.build_snapshot()
    if snap_h != CFG.SNAPSHOT_HASH:
        raise SystemExit(f"snapshot hash mismatch: current {snap_h} != design {CFG.SNAPSHOT_HASH}")

    todo = [j for j in build_jobs(conditions, seeds, snap_h, outdir=outdir)
            if resolve_unit_path(outdir, j["condition"], j["seed"]) is None]
    units_total = len(conditions) * len(seeds)
    reused = []
    for c in conditions:
        for s in seeds:
            rp = resolve_unit_path(outdir, c, s)
            if rp is not None and os.path.abspath(rp) != os.path.abspath(unit_path(outdir, c, s)):
                reused.append(f"{c}/seed{s}")

    _log(log_path, f"RUN start workers={args.workers} snapshot={snap_h} "
                   f"conditions={conditions} seeds={seeds} units_total={units_total} "
                   f"reused_legacy={len(reused)} todo={len(todo)}")
    if args.dry_run:
        for j in todo:
            _log(log_path, f"DRY-RUN would run {j['condition']} seed={j['seed']}")
        return 0
    if todo:
        ctx = mp.get_context("spawn")
        n_ok = n_fail = 0
        with ctx.Pool(processes=args.workers, maxtasksperchild=1) as pool:
            for res in pool.imap_unordered(_worker, todo):
                tag = f"{res['condition']}/seed{res['seed']}"
                if res["ok"]:
                    n_ok += 1
                    _log(log_path, f"unit {tag} OK wall={res['wall']}s "
                                   f"recovery_prim_sampled={round(res['recovery_prim_sampled'], 4)}")
                else:
                    n_fail += 1
                    _log(log_path, f"unit {tag} FAILED wall={res['wall']}s error={res['error']}")
                    with open(log_path, "a") as f:
                        f.write(res.get("traceback", "") + "\n")
        _log(log_path, f"RUN pool finished ok={n_ok} failed={n_fail}")

    n_lines, missing = assemble_runs_jsonl(conditions, seeds, outdir=outdir)
    _log(log_path, f"RUN assembled FIELD_ABLATION_RUNS_N9.jsonl lines={n_lines}")
    _log(log_path, f"RUN coverage complete={len(missing) == 0} missing={missing}")
    return 0 if not missing else 2


if __name__ == "__main__":
    sys.exit(main())
