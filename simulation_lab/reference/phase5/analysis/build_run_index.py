#!/usr/bin/env python3
"""Build the Phase 5 run index and verify provenance/drift for every executed run."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
MATRIX = ROOT / "manifests" / "run_matrix.csv"
LEDGER = ROOT / "manifests" / "execution_ledger.csv"
INDEX = ROOT / "manifests" / "phase5_run_index.csv"
REPORT = ROOT / "manifests" / "DRIFT_CHECK.txt"

EXPECTED_CONTRACT = "2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725"
DEFAULT_PARAMS = "19c3e762c6807329891f37787b27dba0ca225f9fa139fe23f0073c575036ec97"
RUNNER = "phase5-runner-v1"
HEAD = "6a997755b235f5bd84590bc8d583b8cd8560973e"


def read_props(path):
    props = {}
    for line in path.read_text().splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        props[key.strip()] = value.strip()
    return props


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    matrix = {r["run_id"]: r for r in csv.DictReader(open(MATRIX))}
    ledger = {r["run_id"]: r for r in csv.DictReader(open(LEDGER))}
    problems = []
    rows = []
    for run_id, plan in matrix.items():
        out = Path(plan["output_dir"])
        info_path = out / "run_info.properties"
        traj = out / "trajectory.csv"
        if not info_path.exists() or not traj.exists():
            problems.append(f"missing output: {run_id}")
            continue
        info = read_props(info_path)
        actual_traj = sha256(traj)
        stored_traj = (out / "trajectory.sha256").read_text().split()[0]
        row = {
            "run_id": run_id, "family": plan["family"], "arm": plan["arm"],
            "rep": plan["rep"], "class": plan["class"],
            "config": plan["config"], "config_sha256": plan["config_sha256"],
            "overrides": plan["overrides"], "ticks": plan["ticks"],
            "contract": info.get("contract.sha256", ""),
            "contract_entries": info.get("contract.entries", ""),
            "parameters": info.get("parameter.sha256", ""),
            "parameter_default": info.get("parameter.default.sha256", ""),
            "initial_hash": info.get("initial.hash", ""),
            "schedule_hash": info.get("schedule.hash", ""),
            "runner": info.get("runner.version", ""),
            "git_commit": info.get("git.commit", ""),
            "reference_source_sha256": info.get("reference.source.sha256", ""),
            "records": info.get("records", ""),
            "trajectory_sha256": stored_traj,
            "trajectory_recomputed": actual_traj,
        }
        rows.append(row)
        checks = [
            (info.get("contract.sha256") == EXPECTED_CONTRACT, "contract"),
            (info.get("contract.entries") == "30", "contract entries"),
            (info.get("runner.version") == RUNNER, "runner version"),
            (info.get("git.commit") == HEAD, "git commit"),
            (stored_traj == actual_traj, "trajectory hash recomputed"),
            (ledger.get(run_id, {}).get("returncode") == "0", "return code"),
            (ledger.get(run_id, {}).get("contract") == EXPECTED_CONTRACT, "ledger contract"),
            (ledger.get(run_id, {}).get("trajectory_sha256") == stored_traj,
             "ledger trajectory hash"),
            (info.get("config.sha256") == plan["config_sha256"], "config hash"),
        ]
        if plan["class"] == "CLASS_B":
            checks.append((info.get("parameter.sha256") != DEFAULT_PARAMS,
                           "CLASS_B distinct parameter hash"))
            checks.append((info.get("parameter.overrides") != "", "CLASS_B override recorded"))
        else:
            checks.append((info.get("parameter.sha256") == DEFAULT_PARAMS,
                           "CLASS_A default parameter hash"))
            checks.append((info.get("parameter.overrides") == "", "CLASS_A no override"))
        for ok, label in checks:
            if not ok:
                problems.append(f"{run_id}: {label}")

    with open(INDEX, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    families = defaultdict(lambda: {"arms": set(), "runs": 0, "classes": Counter()})
    for row in rows:
        families[row["family"]]["arms"].add(row["arm"])
        families[row["family"]]["runs"] += 1
        families[row["family"]]["classes"][row["class"]] += 1
    replicate_groups = defaultdict(list)
    for row in rows:
        replicate_groups[(row["family"], row["arm"])].append(row["trajectory_sha256"])
    nonidentical = {k: v for k, v in replicate_groups.items() if len(set(v)) > 1}

    lines = [
        "PHASE 5 RUN INDEX AND DRIFT CHECK",
        "================================",
        f"matrix runs: {len(matrix)}",
        f"indexed runs: {len(rows)}",
        f"expected contract: {EXPECTED_CONTRACT}",
        f"default parameter hash: {DEFAULT_PARAMS}",
        f"runner: {RUNNER}",
        f"git commit: {HEAD}",
        "",
        "family totals:",
    ]
    for family in ["F01", "F12", "F14", "F11", "F13", "F05", "F04"]:
        entry = families[family]
        lines.append(f"  {family}: arms={len(entry['arms'])} runs={entry['runs']} "
                     f"classes={dict(entry['classes'])}")
    lines.append("")
    lines.append(f"replicate groups with non-identical trajectories: {len(nonidentical)}")
    for key, hashes in sorted(nonidentical.items()):
        lines.append(f"  {key[0]}/{key[1]}: {len(set(hashes))} distinct hashes")
    lines.append("")
    if problems:
        lines.append(f"PROBLEMS ({len(problems)}):")
        lines.extend(f"  {p}" for p in problems)
    else:
        lines.append("PROBLEMS: none")
    lines.append("")
    lines.append("VERDICT: " + ("NO DRIFT" if not problems else "DRIFT DETECTED"))
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
