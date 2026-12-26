"""Run Stage 5 confirmatory receiver training (8 conditions x 8 seeds)."""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import multiprocessing as mp

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, write_json
from stage5.train import jobs_for_all, train_run


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    manifest = json.load(open(WORK / "manifests" / "stage5_execution_manifest.json",
                             encoding="utf-8"))
    if not manifest.get("leakage_validation", {}).get("all_passed", False):
        raise SystemExit("Manifest leakage validation not passed; refusing training.")
    leakage = json.load(open(RESULTS_DIR / "stage5_leakage_tests.json", encoding="utf-8"))
    if not leakage.get("all_passed", False):
        raise SystemExit("Leakage tests failed; refusing training.")
    jobs = jobs_for_all()
    results = []
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=int(args.workers), mp_context=ctx) as ex:
        for i, res in enumerate(ex.map(train_run, jobs)):
            results.append(res)
            print(f"[{i + 1}/{len(jobs)}] {res['condition']} seed={res['training_seed']} "
                  f"complete={res['complete']} total={res['mean_episode_total_reward']:.3f} "
                  f"harvest={res['mean_episode_harvest_reward']:.3f} "
                  f"wall={res['training_wall_seconds']:.1f}s", flush=True)
    payload = {
        "artifact": "STAGE5_TRAINING_RUN_SUMMARY",
        "version": "1.0",
        "n_jobs": len(jobs),
        "n_complete": int(sum(1 for r in results if r["complete"])),
        "runs": results,
    }
    write_json(RESULTS_DIR / "stage5_training" / "stage5_training_run_summary.json", payload)
    print(json.dumps({"n_jobs": payload["n_jobs"],
                      "n_complete": payload["n_complete"]}, indent=2))


if __name__ == "__main__":
    main()
