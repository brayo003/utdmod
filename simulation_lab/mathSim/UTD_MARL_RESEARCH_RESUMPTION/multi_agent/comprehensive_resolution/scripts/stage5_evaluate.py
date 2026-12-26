"""Run Stage 5 deterministic evaluation for trained receiver seeds."""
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
from stage5.evaluate import evaluate_seed_distance, jobs_for_distance


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--distance", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    jobs = jobs_for_distance(int(args.distance))
    results = []
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=int(args.workers), mp_context=ctx) as ex:
        for i, res in enumerate(ex.map(evaluate_seed_distance, jobs)):
            results.append(res)
            print(f"[{i + 1}/{len(jobs)}] {res['condition']} seed={res['training_seed']} "
                  f"d={res['distance']} complete={res['complete']} "
                  f"episodes={res['n_episodes']} wall={res['wall_seconds']:.1f}s",
                  flush=True)
    payload = {
        "artifact": "STAGE5_EVALUATION_RUN_SUMMARY",
        "version": "1.0",
        "distance": int(args.distance),
        "n_jobs": len(jobs),
        "n_complete": int(sum(1 for r in results if r["complete"])),
        "runs": results,
    }
    write_json(RESULTS_DIR / "stage5_eval_records" /
               f"stage5_eval_run_summary_d{int(args.distance)}.json", payload)
    print(json.dumps({"distance": int(args.distance),
                      "n_jobs": payload["n_jobs"],
                      "n_complete": payload["n_complete"]}, indent=2))


if __name__ == "__main__":
    main()
