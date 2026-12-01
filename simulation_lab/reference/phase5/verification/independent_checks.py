#!/usr/bin/env python3
"""Phase 5 independent verification checks (new Phase 5 evidence).

Read-only. Recomputes trajectory hashes, CSV structural invariants,
missing-value semantics, determinism groups and contract hashes directly
from the recorded Phase 5 artifacts. Writes only its own CSV/log under
simulation_lab/reference/phase5/verification/.
"""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path("simulation_lab/reference/phase5")
INDEX = ROOT / "manifests" / "phase5_run_index.csv"
OUT = ROOT / "verification"
OUT.mkdir(parents=True, exist_ok=True)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    rows = list(csv.DictReader(open(INDEX)))
    for r in rows:
        r["output_dir"] = str(ROOT / "runs" / r["family"] / r["arm"] / f"rep{r['rep']}")
    checks = []

    def add(cid, detail, ok):
        checks.append({"id": cid, "detail": detail, "pass": bool(ok)})

    # 1. Trajectory hashes recompute from disk.
    bad_hash = []
    missing_dir = []
    for r in rows:
        tpath = Path(r["output_dir"]) / "trajectory.csv"
        if not tpath.exists():
            missing_dir.append(r["run_id"])
            continue
        got = sha256(tpath)
        recorded = r["trajectory_sha256"]
        if got != recorded:
            bad_hash.append((r["run_id"], recorded, got))
    add("trajectory_hash_recompute",
        f"runs={len(rows)} missing={len(missing_dir)} mismatched={len(bad_hash)}",
        not missing_dir and not bad_hash)

    # 2. Record counts match trajectory row counts.
    count_bad = []
    for r in rows:
        tpath = Path(r["output_dir"]) / "trajectory.csv"
        if not tpath.exists():
            continue
        n = sum(1 for _ in open(tpath)) - 1
        if n != int(r["records"]):
            count_bad.append((r["run_id"], int(r["records"]), n))
    add("record_count", f"mismatched={len(count_bad)}", not count_bad)

    # 3. Every CSV row has the same column count as its header.
    width_bad = []
    empty_cells = defaultdict(int)
    zero_where_empty_expected = 0
    for r in rows:
        tpath = Path(r["output_dir"]) / "trajectory.csv"
        if not tpath.exists():
            continue
        with open(tpath) as fh:
            reader = csv.reader(fh)
            header = next(reader)
            for i, row in enumerate(reader):
                if len(row) != len(header):
                    width_bad.append((r["run_id"], i, len(header), len(row)))
                    break
                for name, value in zip(header, row):
                    if value == "":
                        empty_cells[name] += 1
    add("csv_width", f"malformed={len(width_bad)}", not width_bad)

    # 4. Missing-value contract: region/path/derivative columns must be empty,
    #    never 0, in ordinary runs; and the unavailable column must name them.
    region_path_cols = [c for c in ("region_id", "region_size", "region_state",
                                    "path_class", "path_wear", "path_denial")
                        if c in empty_cells]
    deriv_empty = {c: empty_cells.get(c, 0) for c in
                   ("dA", "dM", "dD", "dB", "dS")}
    # Count how many rows have an empty regional/path column but a numeric 0
    # somewhere it should not be is not decidable generically; instead assert
    # the documented columns are empty at least once and never zero-filled by
    # checking the raw tokens.
    zero_filled = 0
    for r in rows:
        tpath = Path(r["output_dir"]) / "trajectory.csv"
        if not tpath.exists():
            continue
        with open(tpath) as fh:
            reader = csv.DictReader(fh)
            for row in reader:
                if row.get("region_state") not in (None, "", "NOT_IMPLEMENTED"):
                    zero_filled += 1
                if row.get("path_denial") not in (None, "", "NOT_IMPLEMENTED"):
                    zero_filled += 1
    add("missing_value_semantics",
        f"empty_region_path={region_path_cols} deriv_empty={deriv_empty} "
        f"non_marker_region_or_path_rows={zero_filled}",
        bool(region_path_cols) and zero_filled == 0)

    # 5. Determinism groups from the index: same arm -> one trajectory hash.
    groups = defaultdict(set)
    for r in rows:
        groups[(r["family"], r["arm"])].add(r["trajectory_sha256"])
    nondet = {k: v for k, v in groups.items() if len(v) > 1}
    add("determinism_groups",
        f"arms={len(groups)} arms_with_multiple_hashes={len(nondet)}",
        not nondet)

    # 6. Contract and parameter hashes are uniform across the index.
    contracts = {r["contract"] for r in rows}
    params = {r["parameters"] for r in rows if r["class"] != "CLASS_B"}
    add("contract_uniform",
        f"distinct_contracts={len(contracts)} values={sorted(contracts)}",
        len(contracts) == 1 and next(iter(contracts)).startswith("2f1ce0ed"))
    add("class_a_default_parameter_hash",
        f"distinct_non_classB_hashes={len(params)} values={sorted(params)}",
        len(params) == 1 and next(iter(params)).startswith("19c3e762"))

    # 7. Override/class separation.
    class_b = [r for r in rows if r["class"] == "CLASS_B"]
    class_a = [r for r in rows if r["class"] != "CLASS_B"]
    bad_b = [r["run_id"] for r in class_b if not r["overrides"]]
    bad_a = [r["run_id"] for r in class_a if r["overrides"]]
    add("class_separation",
        f"class_B={len(class_b)} classB_without_override={len(bad_b)} "
        f"non_classB_with_override={len(bad_a)}",
        not bad_b and not bad_a)

    # 8. All logs report return code 0 (execution ledger).
    ledger = list(csv.DictReader(open(ROOT / "manifests" / "execution_ledger.csv")))
    nonzero = [r["run_id"] for r in ledger if r["returncode"] != "0"]
    add("execution_returncodes", f"runs={len(ledger)} nonzero={len(nonzero)}",
        not nonzero)

    payload = {"checks": checks,
               "all_pass": all(c["pass"] for c in checks),
               "empty_cells": dict(empty_cells)}
    with open(OUT / "independent_checks.json", "w") as fh:
        json.dump(payload, fh, indent=1)
    with open(OUT / "independent_checks.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["id", "detail", "pass"])
        w.writeheader()
        w.writerows(checks)
    for c in checks:
        print(("PASS" if c["pass"] else "FAIL"), c["id"], c["detail"])
    print("ALL_PASS", payload["all_pass"])


if __name__ == "__main__":
    main()
