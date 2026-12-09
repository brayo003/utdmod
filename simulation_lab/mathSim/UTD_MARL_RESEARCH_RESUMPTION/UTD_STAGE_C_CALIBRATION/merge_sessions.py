#!/usr/bin/env python3
"""
merge_sessions.py
=================

Collision-free aggregation of the four Colab session output directories into a single
validated calibration dataset, then (optionally) the FB-3 estimator and the confirmatory
statistics.

    python merge_sessions.py \
        --inputs session1 session2 session3 session4 \
        --merged-out stagec_calibration_merged \
        --analyze

Guarantees
----------
* Only COMPLETE, integrity-checked, calibration-eligible records whose frozen hashes and
  configuration match the package are accepted.
* Duplicate (arm, seed) combinations are rejected — no record may enter twice.
* All four arms for every expected seed (0..7) must be present for a seed to count.
* Output records are copied byte-for-byte into `--merged-out`, so they remain exactly
  compatible with `stagec_analysis.load_runs`.
* Emits `merge_manifest.json` recording provenance, per-input accepts/rejects and the
  round-trip integrity hash of every accepted record.

The analysis keeps the two FB-3 quantities SEPARATE: ΣΔ (covariance of the paired B−A
deltas) and σd (SD of the per-run TV displacement). Neither substitutes the other.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

BUNDLE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(BUNDLE, "scripts")
sys.path.insert(0, BUNDLE)
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(SCRIPTS, "MARL_LEARNING"))

import checkpoint_manager as cm  # noqa: E402
import run_validator as rv  # noqa: E402
from run_validator import ARMS  # noqa: E402

CALIBRATION_SEEDS = list(range(8))
EXPECTED = {(arm, s) for s in CALIBRATION_SEEDS for arm in ARMS}


def collect(inputs):
    """Return (records_by_key, per_input_report, mismatches)."""
    records, per_input, mismatches = {}, [], []
    for d in inputs:
        acc, rej = rv.scan_completed(d, require_calibration=True)
        n_acc = 0
        for seed, arms in acc.items():
            for arm, rec in arms.items():
                key = (arm, seed)
                n_acc += 1
                if key in records:
                    prev = records[key]
                    if prev.get("integrity_sha256") != rec.get("integrity_sha256"):
                        mismatches.append({"key": list(key), "reason":
                                           "duplicate (arm,seed) with differing content",
                                           "dirs": [prev.get("_src"), d]})
                    else:
                        mismatches.append({"key": list(key), "reason":
                                           "duplicate (arm,seed) with identical content",
                                           "dirs": [prev.get("_src"), d]})
                    continue
                rec = dict(rec)
                rec["_src"] = os.path.abspath(d)
                records[key] = rec
        per_input.append({"input": os.path.abspath(d), "accepted": n_acc,
                          "rejected": rej})
    return records, per_input, mismatches


def merge(inputs, merged_out):
    os.makedirs(merged_out, exist_ok=True)
    records, per_input, mismatches = collect(inputs)

    present = set(records)
    missing = sorted(EXPECTED - present)
    # a seed only counts if all four arms are present
    seeds_complete = sorted(
        s for s in CALIBRATION_SEEDS
        if all((arm, s) in present for arm in ARMS))

    encoded = []
    for (arm, seed) in sorted(present):
        rec = records[(arm, seed)]
        src = rec.pop("_src")
        dst = cm.completed_path(merged_out, arm, seed)
        # copy the exact validated bytes through an atomic write (no re-serialisation drift)
        with open(os.path.join(src, f"{arm}__seed{seed}.json"), "rb") as f:
            cm.atomic_write_bytes(dst, f.read())
        # verify the round-trip is still valid, and record its integrity hash
        ok, reasons, _ = rv.validate_record_file(dst, require_calibration=True)
        encoded.append({"arm": arm, "run_seed": seed, "source_dir": src,
                        "integrity_sha256": rec.get("integrity_sha256"),
                        "roundtrip_valid": bool(ok), "roundtrip_reasons": reasons})

    manifest = {
        "kind": "CALIBRATION MERGE MANIFEST",
        "CONFIRMATORY": False,
        "created_utc": cm.utc_now(),
        "inputs": [os.path.abspath(d) for d in inputs],
        "merged_out": os.path.abspath(merged_out),
        "n_expected_combos": len(EXPECTED),
        "n_present_combos": len(present),
        "n_complete_seeds": len(seeds_complete),
        "complete_seeds": seeds_complete,
        "missing_combos": [list(k) for k in missing],
        "duplicates_or_mismatches": mismatches,
        "per_input": per_input,
        "accepted_records": encoded,
        "ready_for_estimator": bool(len(seeds_complete) >= 2 and not mismatches),
    }
    cm.atomic_write_json(os.path.join(merged_out, "merge_manifest.json"), manifest)
    return manifest


def analyze(merged_out):
    """Run the FB-3 estimator (ΣΔ, σd) and the confirmatory stats on the merged set."""
    from stagec_calibration import estimate, to_variability
    from stagec_analysis import analyze as confirmatory_analyze
    est = estimate(merged_out, flavour="P_sampled")
    cm.atomic_write_json(os.path.join(merged_out, "calibration_estimate.json"), est)
    out = {"calibration_estimate": est}
    if est.get("status") == "ESTIMATED":
        cm.atomic_write_json(os.path.join(merged_out, "variability.json"), to_variability(est))
        out["variability_written"] = True
    out["confirmatory_stats"] = confirmatory_analyze(merged_out)
    cm.atomic_write_json(os.path.join(merged_out, "analysis.json"), out)
    return out


def main():
    ap = argparse.ArgumentParser(description="Merge + validate Stage C session outputs")
    ap.add_argument("--inputs", nargs="+", required=True, help="session output dirs")
    ap.add_argument("--merged-out", required=True)
    ap.add_argument("--analyze", action="store_true",
                    help="run the FB-3 estimator + confirmatory stats after merging")
    args = ap.parse_args()

    man = merge(args.inputs, args.merged_out)
    print(json.dumps({k: man[k] for k in
                      ("n_present_combos", "n_complete_seeds", "complete_seeds",
                       "missing_combos", "duplicates_or_mismatches", "ready_for_estimator")},
                     indent=2))
    if args.analyze:
        res = analyze(args.merged_out)
        print(json.dumps({"status": res["calibration_estimate"].get("status"),
                          "Sigma_Delta": res["calibration_estimate"].get("Sigma_Delta"),
                          "sigma_d_ablation": res["calibration_estimate"].get("sigma_d_ablation"),
                          "sigma_d_sham": res["calibration_estimate"].get("sigma_d_sham")},
                         indent=2, default=str))


if __name__ == "__main__":
    sys.exit(main())
