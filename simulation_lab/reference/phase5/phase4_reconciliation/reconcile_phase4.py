#!/usr/bin/env python3
"""Phase 5 Stage 4: independently reconcile Phase 4 evidence from raw artifacts.

Reads only Phase 4 manifests, configs, run directories and analysis CSVs.
Writes reconciliation_checks.csv and reconciliation_summary.txt under phase5/.
"""
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path

OUT = Path("simulation_lab/reference/phase5/phase4_reconciliation")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_props(path):
    values = {}
    for raw in Path(path).read_text().splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        key, value = line.split("=", 1)
        values.setdefault(key.strip(), []).append(value.strip())
    return values


INITIAL_KEYS = {
    "grid.width", "grid.height", "grid.loaded", "initial.default",
    "initial.materialize", "initial.cell", "initial.timers",
}
SCHEDULE_KEYS = {
    "ticks", "integration.every", "snapshot.mode", "modal.enabled",
    "input", "input.range", "input.series", "aspect",
}


def section_hash(values, keys):
    canonical = "".join(
        f"{key}={value}\n" for key in sorted(keys) for value in values.get(key, [])
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def tree_hash(directory):
    lines = []
    for path in sorted(Path(directory).rglob("*")):
        if path.is_file() and path.name != "run_info.properties":
            lines.append(f"{path.relative_to(directory).as_posix()}  {sha(path)}")
    return hashlib.sha256(("\n".join(sorted(lines))).encode()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open("simulation_lab/reference/phase4/manifests/run_index.csv")))
    checks = []
    problems = []

    def check(name, condition, detail=""):
        checks.append((name, "PASS" if condition else "FAIL", detail))
        if not condition:
            problems.append((name, detail))

    check("run_count_153", len(rows) == 153, str(len(rows)))
    check("unique_run_ids", len({r["run_id"] for r in rows}) == 153)
    check("all_status_ok", all(r["status"] == "OK" for r in rows),
          str(Counter(r["status"] for r in rows)))
    check("arms_61", len({(r["family"], r["arm"]) for r in rows}) == 61,
          str(len({(r["family"], r["arm"]) for r in rows})))
    classes = Counter(r["class"] for r in rows)
    check("class_A_147", classes["CLASS_A"] == 147, str(classes))
    check("class_A_baseline_3", classes["CLASS_A_BASELINE"] == 3, str(classes))
    check("class_B_3", classes["CLASS_B"] == 3, str(classes))
    check("class_total_153", sum(classes.values()) == 153)

    standard = [r for r in rows if r["family"] not in ("F09", "F10")]
    missing, hash_bad, records_bad = [], [], []
    config_bad, param_bad, contract_bad = [], [], []
    init_bad, schedule_bad = [], []
    for r in standard:
        run_dir = Path(r["run_dir"])
        trajectory = run_dir / "trajectory.csv"
        info = run_dir / "run_info.properties"
        params = run_dir / "parameters.txt"
        if not trajectory.is_file() or not info.is_file() or not params.is_file():
            missing.append(r["run_id"])
            continue
        if sha(trajectory) != r["trajectory_sha256"]:
            hash_bad.append(r["run_id"])
        if sum(1 for _ in open(trajectory)) - 1 != int(r["records"]):
            records_bad.append(r["run_id"])
        config = Path(r["config"])
        if not config.is_file() or sha(config) != r["config_sha256"]:
            config_bad.append(r["run_id"])
        if sha(params) != r["parameter"]:
            param_bad.append(r["run_id"])
        if parse_props(info).get("contract.sha256", [""])[0] != r["contract"]:
            contract_bad.append(r["run_id"])
        values = parse_props(config)
        if section_hash(values, INITIAL_KEYS) != r["initial_hash"]:
            init_bad.append(r["run_id"])
        if section_hash(values, SCHEDULE_KEYS) != r["schedule_hash"]:
            schedule_bad.append(r["run_id"])

    check("standard_runs_149", len(standard) == 149, str(len(standard)))
    check("standard_run_dirs_complete", not missing, str(missing[:5]))
    check("standard_trajectory_hashes_match", not hash_bad, str(hash_bad[:5]))
    check("standard_record_counts_match", not records_bad, str(records_bad[:5]))
    check("standard_config_hashes_match", not config_bad, str(config_bad[:5]))
    check("standard_parameter_hashes_match", not param_bad, str(param_bad[:5]))
    check("standard_contract_hashes_match", not contract_bad, str(contract_bad[:5]))
    check("standard_initial_section_hashes_match", not init_bad, str(init_bad[:5]))
    check("standard_schedule_section_hashes_match", not schedule_bad, str(schedule_bad[:5]))

    fixture_suites = []
    for family, fixtures, comparisons, refreshes in [
        ("F09", 13, 441, 21),
        ("F10", 16, 631, None),
    ]:
        for rep in ("1", "2"):
            row = next(x for x in rows if x["family"] == family
                       and x["arm"] == "fixture_suite" and x["rep"] == rep)
            info = parse_props(Path(row["run_dir"]) / "run_info.properties")
            ok = (
                int(info.get("failures", ["-1"])[0]) == 0
                and int(info.get("comparisons", ["-1"])[0]) == comparisons
                and int(info.get("fixtures", ["-1"])[0]) == fixtures
                and info.get("contract.sha256", [""])[0] == row["contract"]
            )
            if refreshes is not None:
                ok = ok and int(info.get("refreshes", ["-1"])[0]) == refreshes
            fixture_suites.append(ok)
    check("fixture_suites_F09_F10_valid", all(fixture_suites), str(fixture_suites))

    determinism = list(csv.DictReader(
        open("simulation_lab/reference/phase4/analysis/determinism.csv")))
    det_map = {(r["family"], r["arm"]): r for r in determinism}
    fixture_tree = []
    for family in ("F09", "F10"):
        expected = det_map[(family, "fixture_suite")]["trajectory_sha256"]
        first = tree_hash(f"simulation_lab/reference/phase4/runs/{family}/fixture_suite/rep1")
        second = tree_hash(f"simulation_lab/reference/phase4/runs/{family}/fixture_suite/rep2")
        fixture_tree.append(first == second == expected)
    check("fixture_suite_trees_byte_identical", all(fixture_tree), str(fixture_tree))

    override_bad = [
        r["run_id"] for r in rows
        if (r["class"] == "CLASS_B") != bool(r["overrides"].strip())
    ]
    check("class_override_separation", not override_bad, str(override_bad))

    groups = defaultdict(list)
    for r in rows:
        groups[(r["family"], r["arm"])].append(r)
    determinism_bad, multi, single = [], 0, 0
    for key, members in groups.items():
        hashes = {r["trajectory_sha256"] for r in members}
        if len(members) > 1:
            multi += 1
            if len(hashes) != 1:
                determinism_bad.append((key, len(members), len(hashes)))
        else:
            single += 1
    check("determinism_rows_61", len(determinism) == 61, str(len(determinism)))
    check("byte_identical_50", sum(1 for r in determinism
          if r["determinism_status"] == "BYTE_IDENTICAL") == 50)
    check("single_run_11", sum(1 for r in determinism
          if r["determinism_status"] == "SINGLE_RUN") == 11)
    check("replicates_sum_153", sum(int(r["replicates"]) for r in determinism) == 153)
    check("arm_replicate_hashes_consistent", not determinism_bad, str(determinism_bad))
    check("computed_multi_50_single_11", (multi, single) == (50, 11), f"{multi},{single}")

    acceptance = list(csv.DictReader(
        open("simulation_lab/reference/phase4/analysis/acceptance.csv")))
    verdicts = Counter(r["verdict"] for r in acceptance)
    check("acceptance_56", len(acceptance) == 56, str(len(acceptance)))
    check("acceptance_PASS_40", verdicts["PASS"] == 40, str(verdicts))
    check("acceptance_FAIL_2", verdicts["FAIL"] == 2, str(verdicts))
    check("acceptance_INCONCLUSIVE_10", verdicts["INCONCLUSIVE"] == 10, str(verdicts))
    check("acceptance_NOT_TESTED_4", verdicts["NOT_TESTED"] == 4, str(verdicts))

    family_verdicts = list(csv.DictReader(
        open("simulation_lab/reference/phase4/analysis/family_verdicts.csv")))
    family_counts = Counter(r["verdict"] for r in family_verdicts)
    check("family_verdicts_14", len(family_verdicts) == 14, str(len(family_verdicts)))
    check("family_PASS_7", family_counts["PASS"] == 7, str(family_counts))
    check("family_CONDITIONAL_5", family_counts["CONDITIONAL_RESULT"] == 5, str(family_counts))
    check("family_INCONCLUSIVE_2", family_counts["INCONCLUSIVE"] == 2, str(family_counts))

    by_family = defaultdict(Counter)
    for r in acceptance:
        by_family[r["family"]][r["verdict"]] += 1
    inconsistent = []
    for r in family_verdicts:
        counts = by_family[r["family"]]
        if r["verdict"] == "PASS" and (counts["FAIL"] or counts["INCONCLUSIVE"]):
            inconsistent.append((r["family"], r["verdict"], dict(counts)))
        if (r["verdict"] == "CONDITIONAL_RESULT" and counts["FAIL"] == 0
                and counts["INCONCLUSIVE"] == 0 and counts["NOT_TESTED"] == 0):
            inconsistent.append((r["family"], r["verdict"], dict(counts)))
        if r["verdict"] == "INCONCLUSIVE" and counts["PASS"] == len(acceptance):
            inconsistent.append((r["family"], r["verdict"], dict(counts)))
    check("family_verdicts_consistent_with_acceptance", not inconsistent, str(inconsistent))

    provenance = list(csv.DictReader(
        open("simulation_lab/reference/phase4/analysis/provenance.csv")))
    flags = ["contract_ok", "hashes_present", "classB_has_override",
             "classA_no_override", "unique_run_id"]
    check("provenance_153", len(provenance) == 153, str(len(provenance)))
    check("provenance_all_flags", all(
        all(r[f] in ("1", "True") for f in flags) for r in provenance))

    metrics = list(csv.DictReader(
        open("simulation_lab/reference/phase4/analysis/metrics_all.csv")))
    records = {
        (r["family"], r["arm"], r["rep"]): float(r["value"])
        for r in metrics if r["metric"] == "records"
    }
    metric_mismatch = []
    for r in rows:
        key = (r["family"], r["arm"], r["rep"])
        if key in records and int(records[key]) != int(r["records"]):
            metric_mismatch.append((key, records[key], r["records"]))
    check("metrics_records_match_registry", not metric_mismatch, str(metric_mismatch[:5]))

    check("all_configs_exist", all(Path(r["config"]).exists() for r in rows))
    check("contract_manifest_unchanged", sha(
        "simulation_lab/reference/contract/source_hashes.txt")
        == "2f1ce0ed639a0d921ca08792f447d4d7e5c3bc83ac5ce9d611c096ada5e58725")
    check("build_gradle_unchanged", sha("build.gradle")
        == "f7529a013e337a14337186e584864496562aa9621041e668bf258d1e8cdb9e50")

    with open(OUT / "reconciliation_checks.csv", "w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["check", "status", "detail"])
        writer.writerows(checks)

    summary = [
        "PHASE 4 EVIDENCE RECONCILIATION — INDEPENDENT COUNTS",
        f"unique_runs={len(rows)}",
        f"standard_runs={len(standard)}",
        "fixture_suite_runs=4",
        f"arms={len({(r['family'], r['arm']) for r in rows})}",
        f"class_A={classes['CLASS_A']}",
        f"class_A_baseline={classes['CLASS_A_BASELINE']}",
        f"class_B={classes['CLASS_B']}",
        (f"acceptance_rows={len(acceptance)} PASS={verdicts['PASS']} "
         f"FAIL={verdicts['FAIL']} INCONCLUSIVE={verdicts['INCONCLUSIVE']} "
         f"NOT_TESTED={verdicts['NOT_TESTED']}"),
        (f"family_verdicts={len(family_verdicts)} PASS={family_counts['PASS']} "
         f"CONDITIONAL_RESULT={family_counts['CONDITIONAL_RESULT']} "
         f"INCONCLUSIVE={family_counts['INCONCLUSIVE']}"),
        (f"determinism_rows={len(determinism)} "
         f"BYTE_IDENTICAL={sum(1 for r in determinism if r['determinism_status'] == 'BYTE_IDENTICAL')} "
         f"SINGLE_RUN={sum(1 for r in determinism if r['determinism_status'] == 'SINGLE_RUN')}"),
        (f"checks={len(checks)} passed={sum(1 for c in checks if c[1] == 'PASS')} "
         f"failed={len(problems)}"),
    ]
    summary.extend(f"FAIL {name}: {detail}" for name, detail in problems)
    (OUT / "reconciliation_summary.txt").write_text("\n".join(summary) + "\n")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
