#!/usr/bin/env python3
"""Run all pre-registered Phase 2 training conditions/seeds deterministically."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import subprocess
import sys
import time
from pathlib import Path

PHASE_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = Path(__file__).resolve().parent / "train_policy.py"


def run_one(condition: str, seed: int, config: Path, out_dir: Path, ckpt_dir: Path,
            log_dir: Path) -> dict:
    start = time.time()
    cmd = [
        sys.executable, str(SCRIPT),
        "--condition", condition, "--seed", str(seed),
        "--config", str(config),
        "--out-dir", str(out_dir), "--checkpoint-dir", str(ckpt_dir), "--quiet",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    log_dir.mkdir(parents=True, exist_ok=True)
    (log_dir / f"{condition}_seed{seed}.log").write_text(
        proc.stdout + ("\nSTDERR:\n" + proc.stderr if proc.stderr else ""), encoding="utf-8")
    if proc.returncode != 0:
        return {"condition": condition, "seed": seed, "ok": False,
                "returncode": proc.returncode, "error": proc.stderr[-2000:]}
    payload = json.loads(proc.stdout)
    payload["ok"] = True
    payload["elapsed_seconds"] = round(time.time() - start, 2)
    return payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", type=Path, default=PHASE_ROOT / "configs/training_config.json")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    out_dir = PHASE_ROOT / "results/train"
    ckpt_dir = PHASE_ROOT / "results/checkpoints"
    log_dir = PHASE_ROOT / "results/train_logs"
    jobs = [(c, int(s)) for c in config["conditions"] for s in config["train_seeds"]]
    results = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(run_one, c, s, args.config, out_dir, ckpt_dir, log_dir) for c, s in jobs]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            print(json.dumps(res), flush=True)
    results.sort(key=lambda r: (r["condition"], r["seed"]))
    summary = {
        "schema": "utd-phase2-training-all-summary-v1",
        "config": config,
        "runs": results,
        "all_ok": all(r.get("ok") for r in results),
    }
    (PHASE_ROOT / "results/training_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 0 if summary["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
