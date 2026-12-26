"""Run a matched-budget set of pilot v2 training/evaluation jobs in parallel.

Usage: python scripts/stage5_pilot_v2_run.py --tag exploratory --conditions UTD_RAW,SCALAR,BLIND,PRIVILEGED --seeds 952001 --episodes 24
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from stage5_pilot_v2.config import PILOT_ROOT
from stage5_pilot_v2.train_v2 import train_run
from stage5_pilot_v2.eval_v2 import evaluate_checkpoint


def _train_job(args):
    condition, seed, episodes, out_root, reward_mode = args
    return train_run(condition, seed, episodes=episodes,
                     reward_mode=reward_mode, out_root=Path(out_root))


def _eval_job(args):
    condition, seed, out_root, config_kind, distance, reward_mode = args
    return evaluate_checkpoint(condition, seed, config_kind=config_kind,
                               distance=distance, out_root=Path(out_root),
                               reward_mode=reward_mode)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--conditions", required=True)
    ap.add_argument("--seeds", required=True)
    ap.add_argument("--episodes", type=int, default=24)
    ap.add_argument("--reward-mode", default="target_harvest_only")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--eval", action="store_true")
    args = ap.parse_args()
    out_root = PILOT_ROOT / args.tag
    out_root.mkdir(parents=True, exist_ok=True)
    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    train_jobs = [(c, s, args.episodes, str(out_root), args.reward_mode) for c in conditions for s in seeds]
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        summaries = list(ex.map(_train_job, train_jobs))
    print(json.dumps(summaries, indent=1))
    (out_root / "training_summaries.json").write_text(json.dumps(summaries, indent=2))
    if args.eval:
        eval_jobs = [(c, s, str(out_root), "validation", 6, args.reward_mode) for c in conditions for s in seeds]
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            evals = list(ex.map(_eval_job, eval_jobs))
        (out_root / "eval_summaries.json").write_text(json.dumps(evals, indent=2))
        for rec in evals:
            eps = rec["episodes"]
            print(f"{rec['condition']} seed={rec['training_seed']} "
                  f"obj={sum(e['reward_objective'] for e in eps)/len(eps):.2f} "
                  f"harvest={sum(e['harvest_credited'] for e in eps)/len(eps):.2f} "
                  f"disc={sum(e['discovered'] for e in eps)}/{len(eps)} "
                  f"at_target={sum(e['at_target_steps'] for e in eps)/len(eps):.1f} "
                  f"toward={sum(e['moves_toward'] for e in eps)/len(eps):.1f} "
                  f"away={sum(e['moves_away'] for e in eps)/len(eps):.1f}")


if __name__ == "__main__":
    main()
