"""
stage2b_c_ppo.py  --  Stage 2b-C: Reliable PPO Completion (READ-ONLY w.r.t. frozen sources).

Implements the execution preregistration:
  STAGE2B_C_RELIABLE_COMPLETION_PREREGISTRATION.md

Scientific design is UNCHANGED from Stage 2b-B and is not redefined here: this script
reuses the validated Stage 2b-B code paths (snapshot, arms, rollout, aggregation, gate)
without altering any coefficient, hyperparameter, threshold, seed, or episode count.

What changes is EXECUTION ONLY:
  - three blocks, one seed per block (block k = the four arms of seed k);
  - each block is a separate process/session using exactly 4 single-threaded workers;
  - block 1 (seed 0) is the full-workload 4-worker benchmark and must finish in <=420 s;
  - each session has an internal deadline of 580 s and the absolute 600 s ceiling;
  - new run directory/aggregate; Stage 2b-B records are never touched or combined.

Usage (one block per invocation):
  python3 stage2b_c_ppo.py --block 0
  python3 stage2b_c_ppo.py --block 1
  python3 stage2b_c_ppo.py --block 2
  python3 stage2b_c_ppo.py --aggregate
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import hashlib
import json
import sys
import time
import traceback

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage2b_b_ppo as B  # validated implementation; unchanged

# ---------------------------------------------------------------- 2b-C config
RUN_DIR = os.path.join(HERE, "stage2b_c_runs")
OUT = os.path.join(HERE, "stage2b_c_ppo.json")
VALIDATION_OUT = os.path.join(HERE, "stage2b_c_ppo_validation.json")
BLOCK_OUT = os.path.join(HERE, "stage2b_c_block{seed}.json")

BLOCK_GATE_S = 420.0          # preregistered full-workload 4-worker gate
SESSION_CEILING_S = 600.0     # absolute per-session ceiling
INTERNAL_DEADLINE_S = 580.0   # preregistered internal deadline
N_WORKERS = 4

FROZEN_SHA = {
    "java_faithful_substrate.py":
        "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5",
    "faithful_marl_env.py":
        "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377",
}
FROZEN_PATHS = {
    "java_faithful_substrate.py": os.path.join(
        B.BUNDLE, "scripts", "java_faithful_substrate.py"),
    "faithful_marl_env.py": os.path.join(
        B.BUNDLE, "scripts", "faithful_marl_env.py"),
}


# ---------------------------------------------------------------- helpers
def _write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


def verify_frozen_hashes():
    out = {}
    ok = True
    for name, expected in FROZEN_SHA.items():
        path = FROZEN_PATHS[name]
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        got = h.hexdigest()
        match = got == expected
        ok = ok and match
        out[name] = {"sha256": got, "expected": expected, "match": bool(match)}
    out["all_match"] = bool(ok)
    return out


def _read_json(path):
    with open(path) as f:
        return json.load(f)


def _block_gate(seed):
    """Return (allowed, reason) based on previously recorded block gates."""
    for prev in range(seed):
        p = BLOCK_OUT.format(seed=prev)
        if not os.path.exists(p):
            return False, f"block {prev} not found; blocks must run in order"
        d = _read_json(p)
        wall = d.get("block_wall_seconds")
        if wall is None or wall > BLOCK_GATE_S:
            return False, f"block {prev} gate failed (wall={wall} > {BLOCK_GATE_S})"
        if d.get("status") != "completed":
            return False, f"block {prev} did not complete fully"
    return True, "ok"


def _run_block(seed):
    t0 = time.time()
    frozen = verify_frozen_hashes()
    print(f"[stage2b-c] block {seed} frozen hashes all_match={frozen['all_match']}",
          flush=True)
    if not frozen["all_match"]:
        payload = {"seed": seed, "status": "aborted", "reason": "frozen hash mismatch",
                   "frozen": frozen, "block_wall_seconds": 0.0}
        _write_json_atomic(BLOCK_OUT.format(seed=seed), payload)
        return 2

    allowed, reason = _block_gate(seed)
    if not allowed:
        print(f"[stage2b-c] block {seed} NOT LAUNCHED: {reason}", flush=True)
        payload = {"seed": seed, "status": "not_launched", "reason": reason,
                   "block_wall_seconds": 0.0}
        _write_json_atomic(BLOCK_OUT.format(seed=seed), payload)
        return 3

    cpu, mem_mb = B._resource_check()
    print(f"[stage2b-c] block {seed}: cpu={cpu} mem_available="
          f"{None if mem_mb is None else round(mem_mb)}MB -> workers={N_WORKERS}",
          flush=True)
    if cpu < N_WORKERS:
        payload = {"seed": seed, "status": "aborted",
                   "reason": f"only {cpu} usable CPUs", "block_wall_seconds": 0.0}
        _write_json_atomic(BLOCK_OUT.format(seed=seed), payload)
        return 2

    os.makedirs(RUN_DIR, exist_ok=True)
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    snap, snap_h = B.build_snapshot()
    print(f"[stage2b-c] block {seed} snapshot hash={snap_h}", flush=True)

    validation = None
    if seed == 0:
        validation = B.validate_harness(snap, snap_h)
        _write_json_atomic(VALIDATION_OUT, {
            "stage": "2b-C", "block": 0, "snapshot_hash": snap_h,
            "validation": validation, "frozen": frozen})
        print(f"[stage2b-c] pre-PPO harness validation pass={validation['pass']}",
              flush=True)
        if not validation["pass"]:
            payload = {"seed": 0, "status": "aborted",
                       "reason": "harness validation failed before any PPO",
                       "validation": validation, "snapshot_hash": snap_h,
                       "frozen": frozen, "block_wall_seconds": round(time.time() - t0, 2)}
            _write_json_atomic(BLOCK_OUT.format(seed=0), payload)
            return 2

    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor

    ctx = mp.get_context("spawn")
    deadline = min(t0 + INTERNAL_DEADLINE_S, t0 + SESSION_CEILING_S - 20.0)
    jobs = {}
    for arm in B.ARMS:
        jobs[arm] = {"seed": seed, "arm": arm, "deadline": deadline,
                     "run_dir": RUN_DIR, "expected_snapshot_hash": snap_h}

    t_block = time.time()
    results = {}
    print(f"[stage2b-c] block {seed}: launching {len(B.ARMS)} runs on "
          f"{N_WORKERS} workers...", flush=True)
    from concurrent.futures import as_completed
    with ProcessPoolExecutor(max_workers=N_WORKERS, mp_context=ctx) as ex:
        futs = {ex.submit(B.run_job, jobs[a]): a for a in B.ARMS}
        for fut in as_completed(futs):
            arm = futs[fut]
            try:
                results[arm] = fut.result()
            except Exception:
                results[arm] = {"seed": seed, "arm": arm, "status": "error",
                                "error": traceback.format_exc(),
                                "skipped_by_deadline": 0,
                                "train": [], "eval": [], "initial": [],
                                "wall_seconds": None}
            print(f"[stage2b-c] block {seed} finished arm={arm} "
                  f"status={results[arm].get('status')} "
                  f"wall={results[arm].get('wall_seconds')}s", flush=True)

    block_wall = time.time() - t_block
    statuses = {a: results[a].get("status") for a in B.ARMS}
    complete = all(statuses[a] == "completed" for a in B.ARMS)
    gate_pass = bool(block_wall <= BLOCK_GATE_S)

    payload = {
        "stage": "2b-C", "seed": seed,
        "status": "completed" if complete else "incomplete",
        "block_wall_seconds": round(block_wall, 2),
        "gate_seconds": BLOCK_GATE_S,
        "gate_pass": gate_pass,
        "ceiling_seconds": SESSION_CEILING_S,
        "internal_deadline_seconds": INTERNAL_DEADLINE_S,
        "workers": N_WORKERS,
        "snapshot_hash": snap_h,
        "frozen": frozen,
        "validation": validation,
        "run_status": {
            a: {"status": results[a].get("status"),
                "train_done": len(results[a].get("train", [])),
                "eval_done": len(results[a].get("eval", [])),
                "initial_done": len(results[a].get("initial", [])),
                "skipped_by_deadline": results[a].get("skipped_by_deadline", 0),
                "wall_seconds": results[a].get("wall_seconds"),
                "error": (results[a].get("error") or "")[:400]}
            for a in B.ARMS},
    }
    _write_json_atomic(BLOCK_OUT.format(seed=seed), payload)

    print(f"[stage2b-c] block {seed} wall={block_wall:.1f}s gate(<= {BLOCK_GATE_S:.0f}s)="
          f"{'PASS' if gate_pass else 'FAIL'} complete={complete}", flush=True)
    if not gate_pass:
        print(f"[stage2b-c] ABORT: block {seed} exceeded the {BLOCK_GATE_S:.0f}s gate; "
              f"blocks {seed + 1}+ will not be launched.", flush=True)
        return 3
    if not complete:
        print(f"[stage2b-c] block {seed} incomplete; campaign cannot be adjudicated.",
              flush=True)
        return 4
    return 0


def _aggregate():
    frozen = verify_frozen_hashes()
    blocks = {}
    for s in B.SEEDS:
        p = BLOCK_OUT.format(seed=s)
        if os.path.exists(p):
            blocks[str(s)] = _read_json(p)
        else:
            blocks[str(s)] = None

    runs = []
    missing = []
    for s in B.SEEDS:
        for a in B.ARMS:
            p = os.path.join(RUN_DIR, f"{s}_{a}.json")
            if os.path.exists(p):
                try:
                    runs.append(_read_json(p))
                except Exception:
                    missing.append(f"{s}_{a}")
            else:
                missing.append(f"{s}_{a}")

    run_status = [{
        "seed": r.get("seed"), "arm": r.get("arm"), "status": r.get("status"),
        "train_done": len(r.get("train", [])), "eval_done": len(r.get("eval", [])),
        "initial_done": len(r.get("initial", [])),
        "skipped_by_deadline": r.get("skipped_by_deadline", 0),
        "wall_seconds": r.get("wall_seconds"),
        "error": (r.get("error") or "")[:400],
    } for r in runs]

    all_present = len(runs) == len(B.SEEDS) * len(B.ARMS)
    all_completed = all_present and all(r.get("status") == "completed" for r in runs)
    all_blocks_passed = all(
        blocks[str(s)] is not None
        and blocks[str(s)].get("status") == "completed"
        and blocks[str(s)].get("gate_pass") is True
        for s in B.SEEDS)

    by_seed = {}
    for r in runs:
        if r.get("status") != "completed":
            continue
        by_seed.setdefault(r["seed"], {})[r["arm"]] = B.summarize_run(r)
    per_seed = {}
    for s in B.SEEDS:
        if s in by_seed and all(a in by_seed[s] for a in B.ARMS):
            per_seed[str(s)] = by_seed[s]

    div = B.divergence_controls(runs) if runs else {}

    # random baseline (deterministic, action-independent field; same as 2b-B)
    rand_bl = None
    snap_h = None
    if runs:
        snap, snap_h = B.build_snapshot()
        fields = B.precompute_fields(snap)
        rand_bl = B.random_baseline(fields, reps=100)

    controls = {
        "all_runs_present": bool(all_present),
        "all_runs_completed": bool(all_completed),
        "all_blocks_gate_pass": bool(all_blocks_passed),
        "missing_runs": missing,
        "block_walls_seconds": {k: (v.get("block_wall_seconds") if v else None)
                                for k, v in blocks.items()},
        "snapshot_hash_parent": snap_h,
        "snapshot_hash_all_match": (bool(runs) and snap_h is not None
                                    and all(r.get("snapshot_hash") == snap_h
                                            for r in runs)),
        "actor_init_hash_by_seed": {
            str(s): {a: (next((x for x in runs if x.get("seed") == s
                               and x.get("arm") == a), {})
                         .get("rng", {}) or {}).get("policy_init_actor_hash")
                     for a in B.ARMS} for s in B.SEEDS},
        "actor_init_matched_by_seed": {},
        "divergence": div,
        "harvest_actions_total": int(sum(
            e.get("harvest_used", 0) for r in runs
            for e in (r.get("train", []) + r.get("eval", [])))),
        "integrity_by_run": {f"{r.get('seed')}_{r.get('arm')}": r.get("integrity")
                             for r in runs},
        "frozen": frozen,
    }
    for s in B.SEEDS:
        hashes = {controls["actor_init_hash_by_seed"][str(s)][a] for a in B.ARMS}
        controls["actor_init_matched_by_seed"][str(s)] = (
            len(hashes) == 1 and None not in hashes)

    controls_ok = bool(
        all_completed and all_blocks_passed
        and controls["snapshot_hash_all_match"]
        and all(controls["actor_init_matched_by_seed"].values())
        and all(v.get("divergence_zero", False)
                for v in div.values() if isinstance(v, dict))
        and controls["harvest_actions_total"] == 0
        and frozen["all_match"])

    gate = None
    if all_completed and all_blocks_passed and rand_bl is not None:
        if controls_ok:
            gate = B.evaluate_gate(per_seed, rand_bl)
        else:
            gate = {"criteria": None, "preliminary_positive": False,
                    "strong_preliminary_positive": False,
                    "label": "INCONCLUSIVE",
                    "inconclusive_reason":
                        "a required control is invalid or runs incomplete"}
    else:
        reasons = []
        if not all_present:
            reasons.append(f"missing runs: {missing}")
        if not all_completed:
            reasons.append("not all runs completed")
        if not all_blocks_passed:
            reasons.append("a block gate failed or a block is missing")
        if not controls_ok:
            reasons.append("a required control is invalid")
        gate = {"criteria": None, "preliminary_positive": False,
                "strong_preliminary_positive": False,
                "label": "INCONCLUSIVE",
                "inconclusive_reason": "; ".join(reasons)}

    payload = {
        "stage": "2b-C",
        "preregistration": "STAGE2B_C_RELIABLE_COMPLETION_PREREGISTRATION.md",
        "config": {
            "grid": B.GRID, "center": list(B.CENTER),
            "patch": [list(c) for c in B.PATCH],
            "arm_cells": [list(c) for c in sorted(B.ARM_CELLS)],
            "impulse": B.IMPULSE, "harvest_yield": B.YIELD, "regen": B.REGEN,
            "farm_dwell": B.FARM_DWELL, "cooldown": B.COOLDOWN,
            "seeds": B.SEEDS, "arms": B.ARMS,
            "train_eps": B.TRAIN_EPS, "steps": B.STEPS, "eval_eps": B.EVAL_EPS,
            "train_starts": [list(c) for c in B.TRAIN_STARTS],
            "eval_starts": [list(c) for c in B.EVAL_STARTS],
            "harvest_disabled": True, "action_map": B.ACT_MAP,
            "ppo_kwargs": B.PPO_KW, "workers": N_WORKERS,
            "block_gate_seconds": BLOCK_GATE_S,
            "session_ceiling_seconds": SESSION_CEILING_S,
            "internal_deadline_seconds": INTERNAL_DEADLINE_S,
            "frozen_equations": True, "reward_coefficients_frozen": True,
            "hyperparameter_tuning": False, "training": True,
        },
        "blocks": blocks,
        "controls": controls,
        "controls_ok": controls_ok,
        "random_baseline": rand_bl,
        "per_seed": per_seed,
        "per_start": {
            str(s): {a: ({"recovery": per_seed[str(s)][a]["eval"]["recovery_per_start"],
                          "discovery": per_seed[str(s)][a]["eval"]["discovery_by_start"]}
                         if str(s) in per_seed and a in per_seed[str(s)] else None)
                     for a in B.ARMS} for s in B.SEEDS},
        "interpretation_gate": gate,
        "run_status": run_status,
        "runs": runs,
    }
    _write_json_atomic(OUT, payload)
    print(f"[stage2b-c] aggregate -> {OUT}")
    print(f"[stage2b-c] label={gate['label']} controls_ok={controls_ok}")
    if gate.get("inconclusive_reason"):
        print(f"[stage2b-c] reason: {gate['inconclusive_reason']}")
    return payload


def main(argv):
    args = [a for a in argv[1:]]
    if "--aggregate" in args:
        _aggregate()
        return 0
    if "--block" in args:
        i = args.index("--block")
        seed = int(args[i + 1])
        if seed not in B.SEEDS:
            raise SystemExit(f"--block must be one of {B.SEEDS}")
        return _run_block(seed)
    raise SystemExit("usage: stage2b_c_ppo.py --block {0,1,2} | --aggregate")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
