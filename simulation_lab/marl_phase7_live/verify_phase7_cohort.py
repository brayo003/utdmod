#!/usr/bin/env python3
"""Independent Phase 7 cohort completeness, evidence and Phase 6E reproducibility audit."""
import argparse
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RESULTS = REPO / "simulation_lab/marl_phase7_live/results"
PHASE6E = REPO / "simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_20261231T013928Z.csv"
CONDITIONS = {"B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
              "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT"}
SEEDS = set(range(4101, 4111))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def boolval(value):
    return str(value).strip().lower() == "true"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", help="Phase 7 seed-level CSV (default: latest)")
    args = parser.parse_args()
    if args.csv:
        csv_path = Path(args.csv)
    else:
        matches = sorted(RESULTS.glob("phase7_fabric_cohort_seed_level_*.csv"))
        if not matches:
            raise SystemExit("no Phase 7 cohort CSV found")
        csv_path = matches[-1]
    rows = list(csv.DictReader(csv_path.open()))
    audit = {
        "csv": str(csv_path),
        "csv_sha256": sha256(csv_path),
        "row_count": len(rows),
        "unique_pairs": len({(int(r["seed"]), r["condition"]) for r in rows}),
        "complete_rows": sum(r.get("status") == "complete" for r in rows),
        "failed_rows": [
            {"trial_id": r.get("trial_id"), "condition": r.get("condition"),
             "seed": r.get("seed"), "error": r.get("error")}
            for r in rows if r.get("status") != "complete"],
        "expected_80_pairs": len(rows) == 80
            and {(int(r["seed"]), r["condition"]) for r in rows}
            == {(s, c) for s in SEEDS for c in CONDITIONS},
    }
    raw_dir = RESULTS / "raw_trials"
    raw_index = {}
    for path in sorted(raw_dir.glob("*.jsonl")):
        events = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        inits = [e for e in events if e.get("event") == "trial_initialized"]
        if not inits:
            continue
        tid = inits[0].get("trial_id")
        raw_index[tid] = (path, events)
    audit["raw_file_count_for_csv_trials"] = sum(r["trial_id"] in raw_index for r in rows)
    audit["extra_raw_files"] = sorted(
        p.name for tid, (p, _) in raw_index.items()
        if tid not in {r["trial_id"] for r in rows})
    raw_errors = []
    raw_summary = {
        "two_observations": 0, "two_decisions": 0, "one_outcome": 0,
        "one_action_executed": 0, "sequence_unique": 0,
        "objective_completed_and_world_changed": 0,
        "a0_five_contributions": 0, "no_hidden_bit_in_observations": 0,
        "decision_matches_observation_and_outcome": 0,
    }
    for row in rows:
        tid = row["trial_id"]
        if tid not in raw_index:
            raw_errors.append({"trial_id": tid, "error": "missing raw JSONL"})
            continue
        path, events = raw_index[tid]
        events_sorted = sorted(events, key=lambda e: int(e.get("event_sequence", -1)))
        kinds = defaultdict(list)
        for event in events_sorted:
            kinds[event.get("event")].append(event)
        if len(kinds["observation"]) == 2: raw_summary["two_observations"] += 1
        if len(kinds["decision"]) == 2: raw_summary["two_decisions"] += 1
        if len(kinds["outcome"]) == 1: raw_summary["one_outcome"] += 1
        if len(kinds["action_executed"]) == 1: raw_summary["one_action_executed"] += 1
        seqs = [int(e.get("event_sequence", -1)) for e in events]
        if len(seqs) == len(set(seqs)) and -1 not in seqs:
            raw_summary["sequence_unique"] += 1
        else:
            raw_errors.append({"trial_id": tid, "error": "duplicate/missing sequence"})
        outcomes = kinds["outcome"]
        if len(outcomes) == 1:
            o = outcomes[0]
            if bool(o.get("actual_objective_completed")) and bool(o.get("actual_world_changed")):
                raw_summary["objective_completed_and_world_changed"] += 1
            else:
                raw_errors.append({"trial_id": tid, "error": "objective/world changed false"})
            if (str(o.get("a1_action")) != str(row.get("a1_action"))
                    or str(o.get("a2_action")) != str(row.get("a2_action"))
                    or abs(float(o.get("collective_reward")) - float(row.get("collective_reward"))) > 1e-9
                    or bool(o.get("joint_success")) != boolval(row.get("joint_success"))):
                raw_errors.append({"trial_id": tid, "error": "CSV/raw outcome mismatch"})
        else:
            raw_errors.append({"trial_id": tid, "error": "outcome count != 1"})
        a0_contrib = [e for e in kinds["contribution"] if e.get("role") == "PRODUCER"]
        if len(a0_contrib) == 5:
            raw_summary["a0_five_contributions"] += 1
        obs = kinds["observation"]
        if obs and all("hidden_bit" not in json.dumps(e.get("observation", {})) for e in obs):
            raw_summary["no_hidden_bit_in_observations"] += 1
        # Check decision observation equals independently logged observation payload.
        by_role = {e.get("role"): e for e in obs}
        by_dec = {e.get("receiver_role"): e for e in kinds["decision"]}
        ok = True
        for role, drole in (("A1", "RELAY"), ("A2", "DECIDER")):
            if role not in by_role or drole not in by_dec:
                ok = False; break
            if by_dec[drole].get("observation") != by_role[role].get("observation"):
                ok = False; break
        if ok and len(outcomes) == 1:
            o = outcomes[0]
            if (int(by_dec["RELAY"].get("effective_action", -99)) == int(o.get("a1_action", -98))
                    and int(by_dec["DECIDER"].get("effective_action", -99)) == int(o.get("a2_action", -98))):
                raw_summary["decision_matches_observation_and_outcome"] += 1
    audit["raw_summary"] = raw_summary
    audit["raw_errors"] = raw_errors
    audit["server_logs_for_csv_trials"] = sum(
        (RESULTS / "server_logs" / f"{r['trial_id']}.log").is_file() for r in rows)
    audit["server_logs_all_contain_done"] = all(
        "Done (" in (RESULTS / "server_logs" / f"{r['trial_id']}.log").read_text(errors="replace")
        for r in rows if (RESULTS / "server_logs" / f"{r['trial_id']}.log").is_file())

    # Compare against Phase 6E independent baseline if available.
    comparison = {}
    if PHASE6E.is_file():
        p6 = {(int(r["seed"]), r["condition"]): r
              for r in csv.DictReader(PHASE6E.open())}
        p7 = {(int(r["seed"]), r["condition"]): r for r in rows}
        fields = ["a1_action", "a2_action", "a1_reward", "a2_reward",
                  "a1_success", "a2_success", "joint_success", "collective_reward",
                  "actual_objective_completed", "actual_world_changed",
                  "a1_epoch", "a2_epoch", "episode_ticks", "telemetry_records"]
        common = sorted(set(p6) & set(p7))
        comparison = {
            "phase6e_csv": str(PHASE6E),
            "phase6e_csv_sha256": sha256(PHASE6E),
            "common_pairs": len(common),
            "field_mismatches": {},
        }
        for field in fields:
            mismatches = []
            for key in common:
                if str(p6[key].get(field)) != str(p7[key].get(field)):
                    mismatches.append({"seed": key[0], "condition": key[1],
                                       "phase6e": p6[key].get(field),
                                       "phase7": p7[key].get(field)})
            comparison["field_mismatches"][field] = mismatches
        comparison["exact_outcome_match_pairs"] = sum(
            all(str(p6[k][f]) == str(p7[k][f]) for f in fields) for k in common)
    audit["phase6e_comparison"] = comparison
    out = RESULTS / "phase7_cohort_audit.json"
    out.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n")
    lines = [
        f"csv={csv_path}",
        f"csv_sha256={audit['csv_sha256']}",
        f"rows={audit['row_count']} complete={audit['complete_rows']} expected_80_pairs={audit['expected_80_pairs']}",
        f"raw_files_matched={audit['raw_file_count_for_csv_trials']} server_logs_matched={audit['server_logs_for_csv_trials']}",
        f"raw_errors={len(raw_errors)}",
        "raw_summary=" + json.dumps(raw_summary, sort_keys=True),
    ]
    if comparison:
        lines.append("phase6e_common_pairs=" + str(comparison["common_pairs"]))
        lines.append("phase6e_exact_outcome_match_pairs=" + str(comparison["exact_outcome_match_pairs"]))
        lines.append("phase6e_field_mismatch_counts=" + json.dumps(
            {k: len(v) for k, v in comparison["field_mismatches"].items()}, sort_keys=True))
    summary = RESULTS / "phase7_cohort_audit.txt"
    summary.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(out)
    if not (audit["expected_80_pairs"] and audit["complete_rows"] == 80
            and audit["raw_file_count_for_csv_trials"] == 80 and not raw_errors
            and audit["server_logs_for_csv_trials"] == 80):
        sys.exit(1)


if __name__ == "__main__":
    main()
