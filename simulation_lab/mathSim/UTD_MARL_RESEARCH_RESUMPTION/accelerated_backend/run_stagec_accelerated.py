#!/usr/bin/env python3
"""
run_stagec_accelerated.py
=========================

Non-frozen Stage C launcher for the ADOPTED accelerated backend.

It does NOT modify the frozen bundle. It:
  1. puts the frozen bundle on sys.path (so the frozen env / PPO / substrate are the ones used);
  2. runs the frozen-hash gate (`start.verify_frozen_gate`) and refuses to proceed on mismatch;
  3. activates the adopted accelerated backend via `stagec_backend.activate`
     (rebinding `faithful_marl_env.Grid = accelerated_substrate.AccelGrid`);
  4. enforces the frozen configuration and drives the calibration session through the bundle's
     resumable `start.run_session` (atomic writes, checkpoints, integrity hashes unchanged);
  5. writes `<outdir>/STAGEC_BACKEND_ACTIVATION.json` and re-verifies the frozen hashes afterwards.

Usage (identical knobs to the frozen `start.py`, plus `--backend`):

    python run_stagec_accelerated.py --session 1 \
        --outdir /some/unique/stagec_calibration/session1 --workers 3

    # show the plan without executing anything:
    python run_stagec_accelerated.py --session 1 --outdir ... --dry-run

The frozen reference remains the scientific authority; only the execution backend is swapped.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

# Force the accelerated kernel to a single thread per worker via numba's startup config. This is a
# config value only (read at numba import) and does NOT initialize OpenMP in the parent, so workers
# can still be forked safely. OpenMP must NOT be active in the parent before fork: calling
# torch/numba set_num_threads in the PARENT triggers libgomp's "fork() called from a process already
# using GNU OpenMP" abort. Threads are therefore limited inside each WORKER (see
# stagec_backend.parallel_shim), never in the parent. Rationale for 1 thread: at 32x32 the parallel
# kernel is slower than single-thread (5.80 vs 5.11 ms/step) and multi-threaded workers oversubscribe
# the host (observed load ~13 on 4 cores).
os.environ.setdefault("NUMBA_NUM_THREADS", "1")

_HERE = os.path.dirname(os.path.abspath(__file__))
_RESUMP = os.path.normpath(os.path.join(_HERE, ".."))
_BUNDLE = os.path.join(_RESUMP, "UTD_STAGE_C_CALIBRATION")
_SCRIPTS = os.path.join(_BUNDLE, "scripts")

# Bundle first so the FROZEN modules (env, substrate, PPO, stagec_*) resolve to the bundle copies.
for p in (_BUNDLE, _SCRIPTS, os.path.join(_SCRIPTS, "MARL_LEARNING"), _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

# Importing `start` pulls in the frozen modules (caches them in sys.modules) before any rebinding.
import start as bundle_start  # noqa: E402
import checkpoint_manager as cm  # noqa: E402
from run_validator import FROZEN_HASHES  # noqa: E402
from stagec_env import BUDGET_STEPS, GRID, MAX_STEPS, N_AGENTS  # noqa: E402
import stagec_backend  # noqa: E402
# NOTE: the frozen driver's workers>1 branch mis-packs `_execute_job` args; it is fixed
# non-invasively by `stagec_backend.install_parallel_shim(bundle_start)` in main(). No frozen
# file is modified.


def _activation_record(mode, hashes_before, hashes_after, outdir, argv, dry_run):
    return {
        "kind": "STAGE C ACCELERATED BACKEND ACTIVATION",
        "CONFIRMATORY": False,
        "dry_run": bool(dry_run),
        "backend": mode,
        "adopted_accel_sha256": stagec_backend.ADOPTED_ACCEL_SHA256,
        "active_backend": stagec_backend.active_backend(),
        "frozen_hashes": FROZEN_HASHES,
        "frozen_hashes_before": hashes_before,
        "frozen_hashes_after": hashes_after,
        "frozen_unchanged": (hashes_before == hashes_after) and all(
            hashes_after.get(k) == v for k, v in FROZEN_HASHES.items()),
        "host": stagec_backend.host_block(),
        "outdir": os.path.abspath(outdir),
        "argv": list(argv),
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def main():
    ap = argparse.ArgumentParser(description="Stage C launcher (adopted accelerated backend)")
    # backend selection
    ap.add_argument("--backend", choices=("accelerated", "reference"), default="accelerated")
    ap.add_argument("--dry-run", action="store_true",
                    help="run the gate + activation + plan check, then exit without executing")
    # identical knobs to the frozen start.py
    ap.add_argument("--session", type=int, default=None)
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--session-id", default=None)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--bench-seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--ckpt-every", type=int, default=5)
    ap.add_argument("--max-runtime-s", type=float, default=0.0)
    ap.add_argument("--budget-steps", type=int, default=BUDGET_STEPS)
    ap.add_argument("--grid", type=int, default=GRID[0])
    ap.add_argument("--max-steps", type=int, default=MAX_STEPS)
    ap.add_argument("--n-agents", type=int, default=N_AGENTS)
    ap.add_argument("--eval-episodes", type=int, default=10)
    ap.add_argument("--eval-seed-base", type=int, default=1000)
    args = ap.parse_args()

    # ---- frozen configuration is non-negotiable -------------------------------------------
    if (args.budget_steps, args.grid, args.max_steps, args.n_agents, args.eval_episodes) != \
       (BUDGET_STEPS, GRID[0], MAX_STEPS, N_AGENTS, 10):
        print("[FATAL] frozen configuration changed — refusing to execute.", file=sys.stderr)
        sys.exit(3)

    # ---- (2) frozen gate ------------------------------------------------------------------
    hashes_before = bundle_start.verify_frozen_gate()
    print(f"[GATE] frozen identities verified: {FROZEN_HASHES}", flush=True)

    # ---- (3) activate the backend ---------------------------------------------------------
    act = stagec_backend.activate(args.backend)
    assert stagec_backend.active_backend() == args.backend, stagec_backend.active_backend()
    # Non-invasive fix for the frozen parallel branch. Do NOT pin threads here: the parent must not
    # initialize GNU OpenMP before the Pool forks (else libgomp aborts the child). The shim pins
    # 1 thread inside each worker, post-fork.
    stagec_backend.install_parallel_shim(bundle_start)

    # ---- (4) resolve the session from the (frozen) allocation -----------------------------
    alloc = bundle_start.load_allocation()
    session_id, seeds = bundle_start.resolve_seeds(args, alloc)
    arms = ["B_full"] if args.benchmark else ["A_resource_only", "B_full", "M_ablation", "S_sham"]
    plan = {
        "session_id": session_id, "seeds": seeds, "arms": arms,
        "jobs": [(arm, s) for s in seeds for arm in arms],
        "budget_steps": args.budget_steps, "max_steps": args.max_steps,
        "grid": [args.grid, args.grid], "workers": args.workers,
        "outdir": os.path.abspath(args.outdir), "backend": args.backend,
    }
    print("[plan] " + json.dumps({k: plan[k] for k in (
        "session_id", "seeds", "arms", "budget_steps", "max_steps", "grid",
        "workers", "outdir", "backend")}, indent=2), flush=True)
    print(f"[plan] {len(plan['jobs'])} run(s).", flush=True)

    if args.dry_run:
        rec = _activation_record(args.backend, hashes_before, hashes_before,
                                 args.outdir, sys.argv, dry_run=True)
        rec["session_plan"] = plan
        print("[dry-run] activation record (not executed):")
        print(json.dumps(rec, indent=2))
        return 0

    # ---- (5) execute the session through the frozen resumable driver ----------------------
    cm.ensure_dirs(args.outdir)
    cm.atomic_write_json(os.path.join(args.outdir, "STAGEC_BACKEND_ACTIVATION.json"),
                         _activation_record(args.backend, hashes_before, hashes_before,
                                            args.outdir, sys.argv, dry_run=False))
    bundle_start.run_session(session_id, seeds, args.outdir, args, hashes_before)

    # ---- (6) re-verify frozen hashes after execution --------------------------------------
    hashes_after = bundle_start.verify_frozen_gate()
    rec = _activation_record(args.backend, hashes_before, hashes_after,
                             args.outdir, sys.argv, dry_run=False)
    assert stagec_backend.active_backend() == args.backend
    if rec["frozen_unchanged"]:
        print("[GATE] frozen identities re-verified unchanged after execution.", flush=True)
    else:
        print("[GATE][WARN] frozen hashes changed during execution!", file=sys.stderr)
    cm.atomic_write_json(os.path.join(args.outdir, "STAGEC_BACKEND_ACTIVATION.json"), rec)
    return 0


if __name__ == "__main__":
    sys.exit(main())
