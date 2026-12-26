"""Build STAGE5_PILOT_INTEGRITY_MANIFEST.json for pilot v2 and protected evidence."""
from __future__ import annotations

import json
import sys
from pathlib import Path

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, write_json, sha256_file

PROTECTED = {
    "STAGE5_EXECUTION_REPORT.md": "70f499d063b244f4586a4dd0fbd08d8edf0be3d54d41eb9c819564a4b750a67b",
    "results/stage5_reproducibility_integrity_manifest.json": "7dabd7b8ffe6388c02c0f99fbf42e34144e6f06a92bf07f7882862add1f3f616",
}


def hash_files(paths):
    out = {}
    for p in sorted(paths):
        if p.is_file():
            out[str(p.relative_to(WORK))] = {"sha256": sha256_file(p), "bytes": p.stat().st_size}
    return out


def main():
    protected = {}
    for rel, expected in PROTECTED.items():
        p = WORK / rel
        actual = sha256_file(p)
        protected[rel] = {"sha256": actual, "expected_sha256": expected,
                          "unchanged": bool(actual == expected)}
    # Additional historical Stage 3/4 protected artifacts hashed for record (not modified)
    historical = {}
    for rel in (
        "STAGE3_EXECUTION_REPORT.md", "STAGE4_EXECUTION_REPORT.md",
        "manifests/stage4_execution_manifest.json",
        "results/stage4_reproducibility_integrity_manifest.json",
        "results/stage4_statistics.json",
        "results/stage5_stats/stage5_statistics.json",
        "manifests/stage5_execution_manifest.json",
    ):
        p = WORK / rel
        if p.exists():
            historical[rel] = sha256_file(p)
    src_paths = []
    for d in ("stage5_diag", "stage5_pilot_v2"):
        src_paths += list((WORK / d).glob("*.py"))
    src_paths += list((WORK / "scripts").glob("stage5_diag_*.py"))
    src_paths += list((WORK / "scripts").glob("stage5_pilot_v2_*.py"))
    # configs / snapshots / final artifacts
    pilot = WORK / "results" / "stage5_pilot_v2"
    data_paths = list(pilot.glob("validation_snapshots_*.npz"))
    data_paths += [pilot / "validation_snapshots_metadata.json", pilot / "pilot1_functional_isolation.json",
                   pilot / "tests_pilot_v2.json", WORK / "stage5_pilot_v2" / "VERSION_RECORD.md"]
    final = pilot / "final_pilot3"
    final_paths = list(final.glob("checkpoints/*/*.pt")) + list(final.glob("training_records/*/*.json"))
    final_paths += list(final.glob("eval_records/*/*.json")) + list(final.glob("eval_raw/*/*/*.npz"))
    final_paths += [final / "training_summaries.json", final / "eval_summaries.json"]
    diag_paths = list((WORK / "results" / "stage5_diag").glob("*.json"))
    deliverables = [WORK / n for n in (
        "STAGE5_FAILURE_DIAGNOSIS.md", "STAGE5_DIAGNOSTIC_RESULTS.md",
        "STAGE5_PILOT_EXECUTION_REPORT.md", "STAGE5_PILOT_STATISTICS.json",
        "STAGE5_MEGA_RUN_READINESS.md",
    )]
    manifest = {
        "artifact": "STAGE5_PILOT_INTEGRITY_MANIFEST",
        "version": "2.1",
        "date": "2026-12-23",
        "pilot_version": "stage5_pilot_v2.1",
        "protected_evidence": protected,
        "protected_evidence_all_unchanged": bool(all(v["unchanged"] for v in protected.values())),
        "historical_artifacts_sha256": historical,
        "source_files": hash_files(src_paths),
        "data_and_config_files": hash_files(data_paths),
        "final_pilot3_artifacts": hash_files(final_paths),
        "diagnostic_artifacts": hash_files(diag_paths),
        "deliverables": hash_files(deliverables),
    }
    out = WORK / "STAGE5_PILOT_INTEGRITY_MANIFEST.json"
    write_json(out, manifest)
    print("wrote", out)
    print("protected unchanged", manifest["protected_evidence_all_unchanged"])
    print("final artifacts", len(manifest["final_pilot3_artifacts"]))
    print("source files", len(manifest["source_files"]))


if __name__ == "__main__":
    main()
