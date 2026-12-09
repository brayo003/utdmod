#!/usr/bin/env python3
"""
start.py
========

Stage C calibration session runner — the Colab entrypoint.

Run ONE session per Colab runtime. Each session owns its own output directory and its
own disjoint seed subset, so no two runtimes ever touch the same file.

    # Session 1 (seeds 0,1)
    python start.py --session 1 --outdir /content/drive/MyDrive/utd_stagec/session1

    # Resume after a disconnect (same command, same outdir):
    python start.py --session 1 --outdir /content/drive/MyDrive/utd_stagec/session1

    # Benchmark ONE frozen run (excluded from calibration evidence):
    python start.py --benchmark --outdir /content/drive/MyDrive/utd_stagec/benchmark

Persistence guarantees
-----------------------
* A run-level status JSON is written the moment a run starts (so data exists even if the
  run never completes) and refreshed at every training checkpoint.
* A training checkpoint (model params, optimizers, numpy+torch RNG, episode index) is
  written at episode boundaries; a resumed run is bit-identical to an uninterrupted run
  (proved by the infrastructure recovery test).
* The COMPLETED run JSON is written atomically (tmp + os.replace) and never overwrites an
  already-valid completed run.
* All partial artifacts live in `<outdir>/_state/`, so they can never be mistaken for a
  completed run by the analysis loader.

Prohibitions enforced by construction: no change to substrate, environment, PPO, rewards,
action space, budget, grid or thresholds. Frozen source hashes are verified at startup.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

BUNDLE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(BUNDLE, "scripts")
sys.path.insert(0, BUNDLE)
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(SCRIPTS, "MARL_LEARNING"))

import torch  # noqa: E402

import checkpoint_manager as cm  # noqa: E402
import run_validator as rv  # noqa: E402
from run_validator import FROZEN_CONFIG, FROZEN_HASHES, ARMS  # noqa: E402
from stagec_env import BUDGET_STEPS, GRID, MAX_STEPS, N_AGENTS  # noqa: E402
from stagec_harness import evaluate_run, pair_assignment  # noqa: E402
from stagec_ckpt_harness import train_run_ckpt  # noqa: E402

STUDY_CALIBRATION = "calibration"
STUDY_BENCHMARK = "benchmark"
DEADLINE_GRACE_S = 5.0


class StopRequested(Exception):
    """Raised at a checkpoint boundary when the session deadline is reached."""


# ------------------------------------------------------------------ source identity
def bundle_hashes():
    return {
        "java_faithful_substrate.py": cm.sha256_file(
            os.path.join(SCRIPTS, "java_faithful_substrate.py")),
        "faithful_marl_env.py": cm.sha256_file(
            os.path.join(SCRIPTS, "faithful_marl_env.py")),
        "ppo_architecture.py": cm.sha256_file(
            os.path.join(SCRIPTS, "MARL_LEARNING", "ppo_architecture.py")),
        "stagec_env.py": cm.sha256_file(os.path.join(SCRIPTS, "stagec_env.py")),
        "stagec_harness.py": cm.sha256_file(os.path.join(SCRIPTS, "stagec_harness.py")),
    }


def verify_frozen_gate():
    h = bundle_hashes()
    bad = {k: (h.get(k), v) for k, v in FROZEN_HASHES.items() if h.get(k) != v}
    if bad:
        print("[GATE] FROZEN IDENTITY MISMATCH — refusing to execute:")
        for k, (got, want) in bad.items():
            print(f"   {k}: got {got} != {want}")
        sys.exit(1)
    return h


# ------------------------------------------------------------------ seed allocation
def load_allocation():
    with open(os.path.join(BUNDLE, "seed_allocation.json")) as f:
        return json.load(f)


def resolve_seeds(args, alloc):
    """Return (session_id, seeds). Rejects unassigned/duplicate execution."""
    if args.benchmark:
        return "benchmark", [args.bench_seed]
    if args.session is not None:
        key = str(int(args.session))
        if key not in alloc["sessions"]:
            print(f"[FATAL] session {key} not in allocation {sorted(alloc['sessions'])}")
            sys.exit(2)
        return f"session{key}", list(alloc["sessions"][key]["seeds"])
    if args.seeds:
        seeds = list(dict.fromkeys(int(s) for s in args.seeds))
        assigned = {s for v in alloc["sessions"].values() for s in v["seeds"]}
        stray = [s for s in seeds if s not in assigned]
        if stray:
            print(f"[FATAL] seeds {stray} are not part of the calibration allocation")
            sys.exit(2)
        return (args.session_id or "custom"), seeds
    print("[FATAL] provide --session N or --seeds ...")
    sys.exit(2)


# ------------------------------------------------------------------ checkpoint meta
def _ckpt_meta(arm, seed, cfg):
    return {
        "arm": arm, "run_seed": int(seed),
        "study": cfg["study"], "session_id": cfg["session_id"],
        "config_hash": cm.canonical_sha256(cfg["frozen_config"]),
        "source_hashes": cfg["source_hashes"],
    }


# ------------------------------------------------------------------ one job
def _execute_job(job, cfg):
    arm, seed = job
    outdir = cfg["outdir"]
    cm.ensure_dirs(outdir)
    episodes_total = max(1, int(cfg["budget_steps"]) // int(cfg["max_steps"]))
    completed = cm.completed_path(outdir, arm, seed)

    # (1) never overwrite a valid completed run
    if os.path.exists(completed):
        ok, reasons, _ = rv.validate_record_file(
            completed, require_calibration=cfg["calibration_eligible"])
        if ok:
            return {"arm": arm, "run_seed": seed, "action": "skipped_complete"}
        q = os.path.join(cm.state_dir(outdir), "quarantine")
        os.makedirs(q, exist_ok=True)
        os.replace(completed, os.path.join(q, f"{os.path.basename(completed)}.{int(time.time())}"))
        print(f"[runner] quarantined invalid completed record: {reasons}", flush=True)

    meta = _ckpt_meta(arm, seed, cfg)
    ck = cm.ckpt_path(outdir, arm, seed)
    resume_state, resumed = None, False

    # (2) resume only from an identity-compatible checkpoint
    if os.path.exists(ck):
        try:
            obj = torch.load(ck, map_location="cpu")
            if isinstance(obj, dict) and obj.get("meta") == meta and "state" in obj:
                resume_state, resumed = obj["state"], True
            else:
                raise ValueError("checkpoint identity/config mismatch")
        except Exception as e:
            q = os.path.join(cm.state_dir(outdir), "quarantine")
            os.makedirs(q, exist_ok=True)
            os.replace(ck, os.path.join(q, f"{os.path.basename(ck)}.{int(time.time())}"))
            print(f"[runner] rejected checkpoint ({e}); restarting run", flush=True)
            resume_state, resumed = None, False

    def _status(state, **extra):
        cm.write_status(outdir, arm, seed, state,
                        episodes_total=episodes_total,
                        episodes_done=(resume_state["episodes_done"] if resume_state else 0),
                        resumed=resumed, source_hashes=cfg["source_hashes"],
                        config=cfg["frozen_config"], session_id=cfg["session_id"],
                        study=cfg["study"], **extra)

    # (3) write status immediately — data exists even if this run never finishes
    _status("IN_PROGRESS")

    deadline = cfg.get("deadline")

    def _on_ckpt(snap, done):
        cm.atomic_torch_save(ck, {"meta": meta, "state": snap})
        cm.write_status(outdir, arm, seed, "IN_PROGRESS", episodes_total=episodes_total,
                        episodes_done=done, resumed=resumed,
                        source_hashes=cfg["source_hashes"], config=cfg["frozen_config"],
                        session_id=cfg["session_id"], study=cfg["study"])
        if deadline is not None and time.time() >= deadline - DEADLINE_GRACE_S:
            raise StopRequested()

    t0 = time.time()
    try:
        agents, _env, episodes_done = train_run_ckpt(
            arm, seed, budget_steps=cfg["budget_steps"], grid_size=tuple(cfg["grid"]),
            n_agents=cfg["n_agents"], max_steps=cfg["max_steps"],
            resume_state=resume_state, on_checkpoint=_on_ckpt,
            ckpt_every=cfg["ckpt_every"])
        ev = evaluate_run(agents, arm, eval_seed=cfg["eval_seed_base"] + int(seed),
                          eval_episodes=cfg["eval_episodes"], grid_size=tuple(cfg["grid"]),
                          n_agents=cfg["n_agents"], max_steps=cfg["max_steps"])
    except StopRequested:
        _status("INTERRUPTED", note="session deadline reached; resumable")
        return {"arm": arm, "run_seed": seed, "action": "deferred"}
    except KeyboardInterrupt:
        _status("INTERRUPTED", note="KeyboardInterrupt; resumable")
        raise
    except Exception as e:
        _status("INTERRUPTED", error=f"{type(e).__name__}: {e}")
        return {"arm": arm, "run_seed": seed, "action": "failed", "error": str(e)}

    rec = {
        "study": cfg["study"],
        "calibration_eligible": bool(cfg["calibration_eligible"]),
        "status": "COMPLETE",
        "arm": arm, "run_seed": int(seed),
        "grid": list(cfg["grid"]), "budget_steps": cfg["budget_steps"],
        "max_steps": cfg["max_steps"], "n_agents": cfg["n_agents"],
        "eval_episodes": cfg["eval_episodes"],
        "eval_seed": cfg["eval_seed_base"] + int(seed),
        "wall_s": round(time.time() - t0, 2),
        "episodes_done": int(episodes_done),
        "session_id": cfg["session_id"],
        "resumed": bool(resumed),
        "within_pair_Z": cfg["assignment_Z"].get(str(seed)),
        "source_hashes": cfg["source_hashes"],
        "produced_utc": cm.utc_now(),
        **ev,
    }
    rec["integrity_sha256"] = cm.integrity_hash(rec)
    cm.atomic_write_json(completed, rec)
    cm.write_status(outdir, arm, seed, "COMPLETE", episodes_total=episodes_total,
                    episodes_done=int(episodes_done), resumed=resumed,
                    source_hashes=cfg["source_hashes"], config=cfg["frozen_config"],
                    session_id=cfg["session_id"], study=cfg["study"],
                    integrity_sha256=rec["integrity_sha256"])
    return {"arm": arm, "run_seed": seed, "action": "completed",
            "resumed": resumed, "wall_s": rec["wall_s"]}


# ------------------------------------------------------------------ session driver
def run_session(session_id, seeds, outdir, args, hashes):
    cm.ensure_dirs(outdir)
    alloc = load_allocation()
    cfg = {
        "outdir": outdir, "session_id": session_id,
        "study": STUDY_BENCHMARK if args.benchmark else STUDY_CALIBRATION,
        "calibration_eligible": not args.benchmark,
        "budget_steps": args.budget_steps, "grid": [args.grid, args.grid],
        "max_steps": args.max_steps, "n_agents": args.n_agents,
        "eval_episodes": args.eval_episodes, "eval_seed_base": args.eval_seed_base,
        "ckpt_every": args.ckpt_every, "source_hashes": hashes,
        "frozen_config": dict(FROZEN_CONFIG),
        "assignment_Z": alloc.get("within_pair_assignment_Z", {}),
        "deadline": (time.time() + args.max_runtime_s) if args.max_runtime_s else None,
    }
    arms = ["B_full"] if args.benchmark else list(ARMS)
    jobs = [(arm, s) for s in seeds for arm in arms]

    manifest = {
        "session_id": session_id, "seeds": list(seeds), "arms": arms,
        "study": cfg["study"], "calibration_eligible": cfg["calibration_eligible"],
        "outdir": os.path.abspath(outdir), "config": FROZEN_CONFIG,
        "source_hashes": hashes, "frozen_identities": FROZEN_HASHES,
        "assignment_Z": {str(s): alloc.get("within_pair_assignment_Z", {}).get(str(s))
                         for s in seeds},
        "started_utc": cm.utc_now(),
    }
    cm.atomic_write_json(os.path.join(outdir, "session_manifest.json"), manifest)
    cm.write_session_status(outdir, session_id=session_id, seeds=list(seeds),
                            arms=arms, n_jobs=len(jobs), state="RUNNING")

    print(f"[runner] session={session_id} seeds={seeds} arms={arms} "
          f"jobs={len(jobs)} workers={args.workers} outdir={outdir}", flush=True)

    results = []
    t0 = time.time()
    if args.workers <= 1:
        for i, job in enumerate(jobs, 1):
            if cfg["deadline"] and time.time() >= cfg["deadline"]:
                results.append({"arm": job[0], "run_seed": job[1], "action": "deferred"})
                continue
            res = _execute_job(job, cfg)
            results.append(res)
            done = sum(1 for r in results if r["action"] in ("completed", "skipped_complete"))
            print(f"[runner] {i}/{len(jobs)}  {res['arm']} seed={res['run_seed']} "
                  f"-> {res['action']}  (done={done})  t+{(time.time()-t0)/60:.1f}min",
                  flush=True)
            cm.write_session_status(outdir, completed=done, total=len(jobs))
    else:
        from multiprocessing import get_context
        ctx = get_context("fork")
        with ctx.Pool(processes=args.workers) as pool:
            for i, res in enumerate(pool.imap_unordered(_execute_job, [(j, cfg) for j in jobs]), 1):
                results.append(res)
                done = sum(1 for r in results if r["action"] in ("completed", "skipped_complete"))
                print(f"[runner] {i}/{len(jobs)}  {res['arm']} seed={res['run_seed']} "
                      f"-> {res['action']}  (done={done})  t+{(time.time()-t0)/60:.1f}min",
                      flush=True)
                cm.write_session_status(outdir, completed=done, total=len(jobs))

    n_done = sum(1 for r in results if r["action"] in ("completed", "skipped_complete"))
    n_defer = sum(1 for r in results if r["action"] == "deferred")
    n_fail = sum(1 for r in results if r["action"] == "failed")
    manifest.update({
        "finished_utc": cm.utc_now(),
        "results": results,
        "n_completed_or_skipped": n_done, "n_deferred": n_defer, "n_failed": n_fail,
        "total_min": round((time.time() - t0) / 60, 2),
        "complete": bool(n_done == len(jobs)),
    })
    cm.atomic_write_json(os.path.join(outdir, "session_manifest.json"), manifest)
    cm.write_session_status(outdir, completed=n_done, total=len(jobs),
                            state="COMPLETE" if n_done == len(jobs) else "PARTIAL",
                            n_deferred=n_defer, n_failed=n_fail)
    print(f"[runner] SESSION DONE {session_id}: {n_done}/{len(jobs)} done, "
          f"{n_defer} deferred, {n_fail} failed, {manifest['total_min']}min", flush=True)
    return manifest


def main():
    ap = argparse.ArgumentParser(description="Stage C calibration session runner")
    ap.add_argument("--session", type=int, default=None, help="1..4 (uses seed_allocation)")
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    ap.add_argument("--session-id", default=None, help="label when --seeds is used")
    ap.add_argument("--outdir", required=True, help="session-unique output directory")
    ap.add_argument("--benchmark", action="store_true",
                    help="run ONE frozen run (B_full) as a labelled benchmark, not evidence")
    ap.add_argument("--bench-seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--ckpt-every", type=int, default=5, help="checkpoint every N episodes")
    ap.add_argument("--max-runtime-s", type=float, default=0.0,
                    help="stop scheduling/continue at an episode boundary after N seconds")
    # frozen config defaults (must not be changed)
    ap.add_argument("--budget-steps", type=int, default=BUDGET_STEPS)
    ap.add_argument("--grid", type=int, default=GRID[0])
    ap.add_argument("--max-steps", type=int, default=MAX_STEPS)
    ap.add_argument("--n-agents", type=int, default=N_AGENTS)
    ap.add_argument("--eval-episodes", type=int, default=10)
    ap.add_argument("--eval-seed-base", type=int, default=1000)
    args = ap.parse_args()

    # enforce the frozen config (refuse to run a drifted configuration)
    if (args.budget_steps, args.grid, args.max_steps, args.n_agents, args.eval_episodes) != \
       (BUDGET_STEPS, GRID[0], MAX_STEPS, N_AGENTS, 10):
        print("[FATAL] frozen configuration changed — refusing to execute.", file=sys.stderr)
        sys.exit(3)

    hashes = verify_frozen_gate()
    print(f"[GATE] frozen identities verified: {FROZEN_HASHES}", flush=True)

    alloc = load_allocation()
    session_id, seeds = resolve_seeds(args, alloc)
    run_session(session_id, seeds, args.outdir, args, hashes)


if __name__ == "__main__":
    main()
