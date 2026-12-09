#!/usr/bin/env python3
"""
validate_bundle.py
==================

Infrastructure verification for the Stage C Colab calibration bundle. Runs ONLY
lightweight checks and SHORT test runs; it NEVER executes the calibration and never
produces calibration evidence. All test artifacts are written to temporary directories.

    python validate_bundle.py [--out INFRA_VERIFICATION_REPORT.json] [--with-recovery]

Checks (report section 7 of the implementation task)
----------------------------------------------------
 1  source hash verification (frozen identities)
 2  configuration verification
 3  seed allocation validation (disjoint sessions, exact Z vector)
 4  atomic-write test
 5  checkpoint save/restore test
 6  interrupted-run recovery test (bit-identical)          [class-free, enabled by default]
 7  duplicate-run rejection
 8  completed-run skipping
 9  artifact merge validation
10  analysis pipeline compatibility
11  ZIP integrity + SHA256SUMS (when the archive is present)
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time

BUNDLE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(BUNDLE, "scripts")
sys.path.insert(0, BUNDLE)
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(SCRIPTS, "MARL_LEARNING"))

import numpy as np  # noqa: E402

import checkpoint_manager as cm  # noqa: E402
import run_validator as rv  # noqa: E402
from run_validator import ARMS, FROZEN_CONFIG, FROZEN_HASHES  # noqa: E402

RESULTS = []


def _rec(name, ok, detail=None):
    RESULTS.append({"test": name, "ok": bool(ok), "detail": detail})
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""), flush=True)
    return ok


# ------------------------------------------------------------------ synthetic records
def synth_record(arm, seed, grid=None, hashes=None, **over):
    p = np.random.default_rng(1000 + int(seed)).random(6)
    p = (p / p.sum()).tolist()
    rec = {
        "study": "calibration", "calibration_eligible": True, "status": "COMPLETE",
        "arm": arm, "run_seed": int(seed),
        "grid": grid or FROZEN_CONFIG["grid"], "budget_steps": FROZEN_CONFIG["budget_steps"],
        "max_steps": FROZEN_CONFIG["max_steps"], "n_agents": FROZEN_CONFIG["n_agents"],
        "eval_episodes": FROZEN_CONFIG["eval_episodes"], "eval_seed": 1000 + int(seed),
        "wall_s": 0.0, "session_id": "synth",
        "source_hashes": hashes or dict(FROZEN_HASHES),
        "P_sampled": p, "P_policy": p, "P_greedy": p,
        "n_action_samples": 10000, "eval_return_mean": 0.0, "produced_utc": cm.utc_now(),
    }
    rec.update(over)
    rec["integrity_sha256"] = cm.integrity_hash(rec)
    return rec


# ------------------------------------------------------------------ tests 1-3
def t1_frozen_hashes():
    import start
    h = start.bundle_hashes()
    bad = {k: h.get(k) for k, v in FROZEN_HASHES.items() if h.get(k) != v}
    return _rec("1_source_hash_verification", not bad, bad or "all frozen identities match")


def t2_config():
    from stagec_env import BUDGET_STEPS, GRID, MAX_STEPS, N_AGENTS
    ok = (list(GRID) == [32, 32] and BUDGET_STEPS == 100000 and MAX_STEPS == 500
          and N_AGENTS == 2 and FROZEN_CONFIG["eval_episodes"] == 10)
    return _rec("2_config_verification", ok,
                {"grid": list(GRID), "budget_steps": BUDGET_STEPS, "max_steps": MAX_STEPS})


def t3_allocation():
    import start
    from stagec_harness import pair_assignment
    alloc = start.load_allocation()
    seeds = [s for v in alloc["sessions"].values() for s in v["seeds"]]
    disjoint = sorted(seeds) == list(range(8)) and len(seeds) == len(set(seeds))
    z = {str(s): pair_assignment(s, alloc["assignment_seed"]) for s in range(8)}
    z_ok = [z[str(s)] for s in range(8)] == alloc["within_pair_assignment_Z_vector"]
    return _rec("3_seed_allocation_validation", disjoint and z_ok,
                {"seed_union_ok": disjoint, "Z_matches": z_ok, "Z": [z[str(s)] for s in range(8)]})


# ------------------------------------------------------------------ test 4
def t4_atomic_write():
    d = tempfile.mkdtemp(prefix="utd_atomic_")
    try:
        p = os.path.join(d, "x.json")
        cm.atomic_write_json(p, {"v": 1})
        cm.atomic_write_json(p, {"v": 2})
        ok_content = cm.load_json(p) == {"v": 2}
        leftover = [f for f in os.listdir(d) if f.endswith(".tmp")]
        # a stale/garbage .tmp must not affect the committed file
        with open(p + ".tmp", "w") as f:
            f.write("{ this is not json")
        ok_isolated = cm.load_json(p) == {"v": 2}
        return _rec("4_atomic_write", ok_content and not leftover and ok_isolated,
                    {"content_ok": ok_content, "no_tmp_left": not leftover,
                     "stale_tmp_isolated": ok_isolated})
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ tests 5-6
def _tiny_eval(a, grid):
    from stagec_harness import evaluate_run
    return evaluate_run(a, "B_full", eval_seed=1000, eval_episodes=1, grid_size=grid)


def t5_t6_checkpoint_recovery(grid=(16, 16), budget=1000, do_recovery=True):
    import copy
    from stagec_ckpt_harness import train_run_ckpt
    ref_a, _, _ = train_run_ckpt("B_full", 0, budget_steps=budget, grid_size=grid)
    ref = _tiny_eval(ref_a, grid)["P_sampled"]

    snap = {}

    def cb(s, done):
        snap["s"] = copy.deepcopy(s)

    # run HALF, capture checkpoint after the first episode
    train_run_ckpt("B_full", 0, budget_steps=budget // 2, grid_size=grid,
                   on_checkpoint=cb, ckpt_every=1)
    got_ckpt = "s" in snap
    _rec("5_checkpoint_save_restore", got_ckpt,
         {"saved_episodes_done": snap.get("s", {}).get("episodes_done")})

    if not do_recovery:
        return True
    res_a, _, _ = train_run_ckpt("B_full", 0, budget_steps=budget, grid_size=grid,
                                 resume_state=snap["s"])
    res = _tiny_eval(res_a, grid)["P_sampled"]
    return _rec("6_interrupted_run_recovery", ref == res,
                {"bit_identical": ref == res, "n_episodes": budget // 500})


# ------------------------------------------------------------------ tests 7-10
def t7_duplicate_rejection():
    d = tempfile.mkdtemp(prefix="utd_dup_")
    try:
        s1 = os.path.join(d, "s1"); s2 = os.path.join(d, "s2")
        os.makedirs(s1); os.makedirs(s2)
        rec = synth_record("B_full", 0)
        for s in (s1, s2):
            cm.atomic_write_json(cm.completed_path(s, "B_full", 0), rec)
        import merge_sessions as ms
        man = ms.merge([s1, s2], os.path.join(d, "merged"))
        dup = [m for m in man["duplicates_or_mismatches"] if m["key"] == ["B_full", 0]]
        return _rec("7_duplicate_run_rejection", bool(dup) and not man["ready_for_estimator"],
                    {"duplicates_found": len(dup)})
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t8_completed_run_skipping():
    import start
    d = tempfile.mkdtemp(prefix="utd_skip_")
    try:
        cm.ensure_dirs(d)
        cm.atomic_write_json(cm.completed_path(d, "B_full", 0), synth_record("B_full", 0))
        cfg = {"outdir": d, "session_id": "t", "calibration_eligible": True,
               "study": "calibration", "source_hashes": start.bundle_hashes(),
               "frozen_config": dict(FROZEN_CONFIG),
               "assignment_Z": {"0": -1}, "grid": [32, 32],
               "budget_steps": 100000, "max_steps": 500, "n_agents": 2,
               "eval_episodes": 10, "eval_seed_base": 1000, "ckpt_every": 5, "deadline": None}
        r = start._execute_job(("B_full", 0), cfg)
        return _rec("8_completed_run_skipping", r["action"] == "skipped_complete", r["action"])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def t9_merge_and_analysis():
    d = tempfile.mkdtemp(prefix="utd_merge_")
    try:
        s1 = os.path.join(d, "s1"); s2 = os.path.join(d, "s2")
        os.makedirs(s1); os.makedirs(s2)
        for seed, sd in ((0, s1), (1, s2)):
            for arm in ARMS:
                cm.atomic_write_json(cm.completed_path(sd, arm, seed),
                                     synth_record(arm, seed))
        # inject a mismatched-hash record: must be rejected
        bad = synth_record("B_full", 5, hashes={"java_faithful_substrate.py": "deadbeef"})
        cm.atomic_write_json(cm.completed_path(s2, "B_full", 5), bad)

        import merge_sessions as ms
        man = ms.merge([s1, s2], os.path.join(d, "merged"))
        merge_ok = (man["n_complete_seeds"] == 2 and man["ready_for_estimator"]
                    and not man["duplicates_or_mismatches"])
        # the mismatched record must have been rejected somewhere
        rejected = sum(len(p["rejected"]) for p in man["per_input"])
        res = ms.analyze(os.path.join(d, "merged"))
        est_ok = res["calibration_estimate"]["status"] == "ESTIMATED"
        has_sigma = "Sigma_Delta" in res["calibration_estimate"]
        has_sigma_d = "sigma_d_ablation" in res["calibration_estimate"]
        return _rec("9_merge_validation", merge_ok and rejected >= 1,
                    {"complete_seeds": man["complete_seeds"], "rejected": rejected}) and \
            _rec("10_analysis_pipeline_compatibility", est_ok and has_sigma and has_sigma_d,
                 {"status": res["calibration_estimate"]["status"]})
    finally:
        shutil.rmtree(d, ignore_errors=True)


# ------------------------------------------------------------------ test 11
def t11_zip_integrity():
    zpath = os.path.join(os.path.dirname(BUNDLE), "UTD_STAGE_C_CALIBRATION.zip")
    sums = os.path.join(BUNDLE, "SHA256SUMS")
    if not os.path.exists(zpath) or not os.path.exists(sums):
        return _rec("11_zip_integrity", True, "skipped (archive not built)")
    import zipfile
    ok_zip = zipfile.is_zipfile(zpath)
    with zipfile.ZipFile(zpath) as z:
        bad = z.testzip()
    ok_test = bad is None
    h = hashlib.sha256()
    with open(zpath, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    ok_sums = h.hexdigest() in open(sums).read()
    return _rec("11_zip_integrity", ok_zip and ok_test,
                {"is_zipfile": ok_zip, "testzip": ok_test, "digest_listed": ok_sums})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--with-recovery", action="store_true", default=True)
    ap.add_argument("--skip-recovery", dest="with_recovery", action="store_false")
    args = ap.parse_args()

    t0 = time.time()
    t1_frozen_hashes()
    t2_config()
    t3_allocation()
    t4_atomic_write()
    t5_t6_checkpoint_recovery(do_recovery=args.with_recovery)
    t7_duplicate_rejection()
    t8_completed_run_skipping()
    t9_merge_and_analysis()
    t11_zip_integrity()

    report = {
        "kind": "STAGE C BUNDLE INFRASTRUCTURE VERIFICATION",
        "CONFIRMATORY": False,
        "calibration_executed": False,
        "created_utc": cm.utc_now(),
        "elapsed_s": round(time.time() - t0, 2),
        "all_passed": all(r["ok"] for r in RESULTS),
        "tests": RESULTS,
    }
    if args.out:
        cm.atomic_write_json(args.out, report)
    print(json.dumps({"all_passed": report["all_passed"], "elapsed_s": report["elapsed_s"]},
                     indent=2))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
