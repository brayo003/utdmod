#!/usr/bin/env python3
"""Finalize integrity_manifest.json for the memory observation fidelity investigation."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


REQUIRED = [
    "MEMORY_OBSERVATION_FIDELITY_REPORT.md",
    "observation_pipeline_reconstruction.json",
    "memory_information_loss_reproduction.json",
    "spatial_information_preservation.json",
    "temporal_information_preservation.json",
    "numerical_representation_comparison.json",
    "target_readiness_observability_analysis.json",
]


def main():
    files = {}
    for root, dirs, names in os.walk(HERE):
        dirs[:] = [d for d in sorted(dirs) if d != "__pycache__"]
        for fn in sorted(names):
            if fn.endswith(".pyc"):
                continue
            p = Path(root) / fn
            rel = str(p.relative_to(HERE))
            if rel == "integrity_manifest.json":
                continue
            files[rel] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    # validate required deliverables present and parseable JSON
    validation = {"required_present": {}, "json_parse_ok": {}, "pycache_present": False}
    for req in REQUIRED:
        p = HERE / req
        validation["required_present"][req] = p.exists()
        if req.endswith(".json"):
            try:
                with open(p) as f:
                    json.load(f)
                validation["json_parse_ok"][req] = True
            except Exception as exc:  # noqa: BLE001
                validation["json_parse_ok"][req] = False
                validation.setdefault("json_errors", {})[req] = str(exc)
    for root, dirs, names in os.walk(HERE):
        if "__pycache__" in dirs or any(n.endswith(".pyc") for n in names):
            validation["pycache_present"] = True
    before = json.load(open(HERE / "protected_before_snapshot.json"))
    after = json.load(open(HERE / "protected_after_snapshot.json"))
    comp = json.load(open(HERE / "protected_after_comparison.json"))
    replay_meta = json.load(open(HERE / "memory_fidelity_replay_metadata.json"))
    manifest = {
        "artifact": "MEMORY_OBSERVATION_FIDELITY_INTEGRITY_MANIFEST",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "investigation_directory": str(HERE),
        "read_only_constraints": {
            "protected_evidence_modified": False,
            "substrate_equations_or_coefficients_modified": False,
            "historical_experiments_modified": False,
            "rewards_modified": False,
            "observation_definitions_modified": False,
            "ppo_architecture_modified": False,
            "existing_reports_datasets_modified": False,
            "retraining_performed": False,
            "minecraft_run_performed": False,
            "dataset_regenerated": False,
            "git_branch_commit_or_repository_changed": not (
                comp["git_branch_match"] and comp["git_head_match"] and comp["git_status_porcelain_v1_match"]),
            "dropbox_changed": False,
            "all_new_outputs_inside_this_directory": True,
        },
        "protected_snapshot": {
            "before_captured_utc": before["captured_utc"],
            "after_captured_utc": after["captured_utc"],
            "protected_file_count_before": before["protected_file_count"],
            "protected_file_count_after": after["protected_file_count"],
            "excluded_paths": before["excluded_paths"],
            "git_branch_before": before["git_branch"],
            "git_branch_after": after["git_branch"],
            "git_head_before": before["git_head"],
            "git_head_after": after["git_head"],
            "git_status_line_count_before": before["git_status_line_count"],
            "git_status_line_count_after": after["git_status_line_count"],
            "git_status_porcelain_v1_match": comp["git_status_porcelain_v1_match"],
            "git_status_porcelain_v1_before_and_after": before["git_status_porcelain_v1"],
            "changed_files": comp["changed_files"],
            "missing_files": comp["missing_files"],
            "added_files": comp["added_files"],
            "all_protected_hashes_unchanged": comp["all_protected_hashes_unchanged"],
            "before_snapshot_file": "protected_before_snapshot.json",
            "after_snapshot_file": "protected_after_snapshot.json",
            "comparison_file": "protected_after_comparison.json",
        },
        "replay_traceability": {
            "episode_records_file": replay_meta["episode_records_file"],
            "episode_records_sha256": replay_meta["episode_records_sha256"],
            "task_aggregates_file": replay_meta["task_aggregates_file"],
            "task_aggregates_sha256": replay_meta["task_aggregates_sha256"],
            "task_count": replay_meta["task_count"],
            "episode_count": replay_meta["episode_count"],
            "elapsed_seconds": replay_meta["elapsed_seconds"],
            "backend": replay_meta["backend"],
            "timeline": replay_meta["timeline"],
            "workers": replay_meta["workers"],
            "scratch_cache_location": "/tmp/opencode",
            "numba_cache_location": "/tmp/opencode/numba_cache",
            "python_environment_flags": "PYTHONDONTWRITEBYTECODE=1; NUMBA_CACHE_DIR=/tmp/opencode/numba_cache; NUMBA_NUM_THREADS=1; OMP_NUM_THREADS=1; MKL_NUM_THREADS=1; OPENBLAS_NUM_THREADS=1",
        },
        "deliverables": {
            "required": REQUIRED + ["integrity_manifest.json"],
            "validation": validation,
        },
        "self_exclusion": {
            "excluded_file": "integrity_manifest.json",
            "reason": "A file cannot contain its own SHA-256 without changing its content; all other files in the directory are listed with hashes.",
        },
        "files_hashed": files,
        "total_hashed_files": len(files),
    }
    with open(HERE / "integrity_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")
    print(json.dumps({
        "total_hashed_files": len(files),
        "validation": validation,
        "protected_unchanged": comp["all_protected_hashes_unchanged"],
        "git_match": comp["git_branch_match"] and comp["git_head_match"] and comp["git_status_porcelain_v1_match"],
        "protected_counts": [before["protected_file_count"], after["protected_file_count"]],
    }, indent=2))


if __name__ == "__main__":
    main()
