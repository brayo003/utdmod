#!/usr/bin/env python3
"""Re-run one failed planned Phase 7 cohort cell on a fresh disposable world.

The original CSV and failed server log are preserved. The output CSV is an
adjudicated 80-row copy in which only the failed cell is replaced by a fresh
complete trial of the same seed/condition; the failed attempt is never counted
as an outcome or as zero.
"""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_taskd_cohort as C


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", required=True, help="original Phase 7 seed-level CSV")
    parser.add_argument("--condition", required=True, choices=C.CONDITIONS)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--trial-id", required=True, help="new distinct replacement trial ID")
    args = parser.parse_args()
    csv_path = Path(args.csv).resolve()
    if not csv_path.is_file():
        raise SystemExit(f"missing original CSV: {csv_path}")
    with csv_path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    failed_indices = [
        i for i, row in enumerate(rows)
        if int(row["seed"]) == args.seed and row["condition"] == args.condition
        and row.get("status") != "complete"
    ]
    if len(failed_indices) != 1:
        raise SystemExit(f"expected exactly one failed cell for {args.seed}/{args.condition}, "
                         f"found {len(failed_indices)}")
    if any(row["trial_id"] == args.trial_id for row in rows):
        raise SystemExit("replacement trial ID already appears in CSV")
    if C.SERVER.resolve() != Path("/tmp/utd-marl-phase7-server"):
        raise SystemExit("refusing non-disposable server path")
    try:
        active = C.Rcon("127.0.0.1", 25595, C.RCON_PASSWORD, timeout=1)
        active.sock.close()
    except (OSError, ConnectionError):
        pass
    else:
        raise SystemExit("disposable cohort server is still listening on RCON 25595")

    before = C.frozen_model_hashes()
    expected = C.read_baseline_hashes()
    if len(before) != 20 or before != expected:
        raise SystemExit("frozen model hashes do not match baseline before replacement")
    events = C.one_trial(args.trial_id, args.condition, args.seed)
    after = C.frozen_model_hashes()
    if after != before:
        raise SystemExit("frozen model files changed during replacement trial")
    outcome = next(event for event in reversed(events) if event.get("event") == "outcome")
    observations = [event for event in events if event.get("event") == "observation"]
    initialized = next(event for event in events if event.get("event") == "trial_initialized")
    replacement = {
        "trial_id": args.trial_id, "condition": args.condition, "seed": args.seed,
        "status": "complete", "error": "",
        "a1_action": outcome.get("a1_action"), "a2_action": outcome.get("a2_action"),
        "a1_reward": outcome.get("a1_reward"), "a2_reward": outcome.get("a2_reward"),
        "a1_success": outcome.get("a1_success"), "a2_success": outcome.get("a2_success"),
        "joint_success": outcome.get("joint_success"),
        "collective_reward": outcome.get("collective_reward"),
        "actual_objective_completed": outcome.get("actual_objective_completed"),
        "actual_world_changed": outcome.get("actual_world_changed"),
        "a1_epoch": next((e.get("published_epoch_id") for e in observations if e.get("role") == "A1"), None),
        "a2_epoch": next((e.get("published_epoch_id") for e in observations if e.get("role") == "A2"), None),
        "episode_ticks": int(outcome.get("server_tick", 0)) - int(initialized.get("server_tick", 0)),
        "telemetry_records": len(events),
    }
    original_failed = rows[failed_indices[0]]
    rows[failed_indices[0]] = replacement
    if csv_path.stem.endswith("_adjudicated"):
        final_csv = csv_path
    else:
        final_csv = csv_path.with_name(csv_path.stem + "_adjudicated.csv")
    with final_csv.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    record = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "original_csv": str(csv_path),
        "original_csv_sha256": sha256(csv_path),
        "original_failed_row": original_failed,
        "original_failed_server_log": str(C.RESULTS / "server_logs" / f"{original_failed['trial_id']}.log"),
        "replacement_trial_id": args.trial_id,
        "replacement_row": replacement,
        "replacement_raw_trial": str(C.RESULTS / "raw_trials" / f"{args.trial_id}.jsonl"),
        "replacement_server_log": str(C.RESULTS / "server_logs" / f"{args.trial_id}.log"),
        "adjudicated_csv": str(final_csv),
        "adjudicated_csv_sha256": sha256(final_csv),
        "frozen_model_hashes_unchanged": after == before,
        "note": "Original failed launch is preserved as an operational failure and is not counted as an outcome or zero; the replacement is a fresh-world same-seed/same-condition trial.",
    }
    base_stem = csv_path.stem[:-len("_adjudicated")] if csv_path.stem.endswith("_adjudicated") else csv_path.stem
    record_path = C.RESULTS / f"phase7_cohort_replacement_{base_stem}_{args.seed}_{args.condition.lower()}.json"
    record_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    print(json.dumps(record, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
