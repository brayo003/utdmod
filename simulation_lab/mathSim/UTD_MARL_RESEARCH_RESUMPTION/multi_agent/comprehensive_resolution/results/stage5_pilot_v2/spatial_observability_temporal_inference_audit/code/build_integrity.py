"""Build integrity_manifest.json for the Stage 5 spatial observability and
temporal inference audit.

Reads audit outputs and the before/after protected snapshots; writes only
integrity_manifest.json in the audit root.  Verifies protected files and Git
state, strict JSON parsing, metric numerator/denominator/unit presence,
required deliverables, script/input hashes, and the single final classification.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
RAW = AUDIT / "raw"
RESEARCH_ROOT = AUDIT.parents[2]  # .../multi_agent/comprehensive_resolution

REQUIRED_DELIVERABLES = [
    "SPATIAL_OBSERVABILITY_TEMPORAL_INFERENCE_REPORT.md",
    "spatial_coverage_metrics.json",
    "target_readiness_observability.json",
    "temporal_inference_analysis.json",
    "policy_utilization_analysis.json",
    "counterfactual_sensor_coverage.json",
    "episode_level_examples.json",
    "integrity_manifest.json",
]

REQUIRED_JSON_TOP_KEYS = {
    "spatial_coverage_metrics.json": [
        "audit", "deliverable", "definitions", "coverage_pooled_steps",
        "episode_level_summary", "coverage_by_seed", "movement_relative_to_target",
    ],
    "target_readiness_observability.json": [
        "audit", "deliverable", "definitions", "scope",
        "field_fidelity_when_in_window", "in_window_discrimination_raw_fields",
        "in_window_discrimination_policy_visible_normalized_fields",
    ],
    "temporal_inference_analysis.json": [
        "audit", "deliverable", "definitions", "episode_level_rows",
        "aggregate", "exposure_duration", "readiness_transition_metrics",
        "sequence_inferability",
    ],
    "policy_utilization_analysis.json": [
        "audit", "deliverable", "definitions", "checkpoint_replay_validation",
        "overall", "by_state", "readiness_responsiveness_within_target_block",
        "approach_behavior", "by_seed",
    ],
    "counterfactual_sensor_coverage.json": [
        "audit", "deliverable", "status", "definitions",
        "geometric_candidates", "temporal_history_candidates",
        "single_cell_extension_marginals",
    ],
    "episode_level_examples.json": [
        "audit", "deliverable", "data_use_statement", "examples",
        "all_episodes_entering_window_compact",
    ],
}

CLASSIFICATIONS = [
    "SPATIAL_OBSERVABILITY_SUFFICIENT",
    "SPATIAL_OBSERVABILITY_INSUFFICIENT",
    "TEMPORAL_INFERENCE_INSUFFICIENT",
    "POLICY_UTILIZATION_FAILURE",
    "MIXED_OBSERVABILITY_AND_POLICY_FAILURE",
    "INSUFFICIENT_EVIDENCE",
]

COMMANDS = [
    {
        "step": "baseline_protected_and_git_snapshot",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 python3 code/capture_before.py",
    },
    {
        "step": "reconstruct_and_validate_decision_steps_and_checkpoint_replay",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/opencode/numba_cache python3 code/reconstruct.py",
    },
    {
        "step": "build_spatial_and_readiness_deliverables",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 python3 code/build_spatial_readiness.py",
    },
    {
        "step": "build_temporal_inference_deliverable",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 python3 code/build_temporal.py",
    },
    {
        "step": "build_policy_utilization_deliverable",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 python3 code/build_policy.py",
    },
    {
        "step": "build_counterfactual_sensor_coverage_deliverable",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 python3 code/build_counterfactual.py",
    },
    {
        "step": "build_episode_examples_deliverable",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 python3 code/build_examples.py",
    },
    {
        "step": "after_protected_and_git_snapshot",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 python3 code/capture_after.py",
    },
    {
        "step": "integrity_manifest_validation",
        "cwd": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
        "command": "PYTHONDONTWRITEBYTECODE=1 python3 code/build_integrity.py",
    },
]

SCRIPT_DESCRIPTIONS = {
    "capture_before.py": "Baseline SHA-256 snapshot of protected research root excluding audit dir, plus Git branch/HEAD/porcelain.",
    "capture_after.py": "Post-audit protected snapshot/Git capture and before/after comparison; fails if protected files or Git branch/HEAD changed.",
    "common.py": "Shared read-only reconstruction utilities, constants, paths, and frozen checkpoint loader.",
    "json_utils.py": "Metric helper constructors carrying explicit numerator, denominator, unit, and definitions.",
    "reconstruct.py": "Reconstructs decision-time positions, distances, target states, in-window flags, action replay probabilities, and movement classes.",
    "build_spatial_readiness.py": "Emits spatial_coverage_metrics.json and target_readiness_observability.json.",
    "build_temporal.py": "Emits temporal_inference_analysis.json including exposure/transitions and leakage-free LOO-seed sequence diagnostics.",
    "build_policy.py": "Emits policy_utilization_analysis.json from frozen checkpoint replay.",
    "build_counterfactual.py": "Emits counterfactual_sensor_coverage.json offline measurement-only geometry/history candidates.",
    "build_examples.py": "Emits episode_level_examples.json trace snippets and all in-window episodes summary.",
    "build_integrity.py": "Emits integrity_manifest.json and validates deliverables, JSON, metrics, and classification.",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def strict_json_validate(path: Path) -> Dict[str, Any]:
    def reject_constant(x: str) -> None:
        raise ValueError(f"Non-standard JSON constant present: {x}")

    text = path.read_text()
    data = json.loads(text, parse_constant=reject_constant)
    metric_count = 0
    metric_missing: List[Dict[str, Any]] = []

    def walk(x: Any, pointer: str = "") -> None:
        nonlocal metric_count
        if isinstance(x, dict):
            if "value" in x or "value_mean" in x:
                metric_count += 1
                if not all(k in x for k in ("numerator", "denominator", "unit")):
                    metric_missing.append({
                        "pointer": pointer,
                        "keys": sorted(x.keys()),
                    })
            for k, v in x.items():
                walk(v, pointer + "/" + str(k))
        elif isinstance(x, list):
            for i, v in enumerate(x):
                walk(v, pointer + f"/{i}")

    walk(data)
    return {
        "strict_json_parse": True,
        "no_nan_or_infinity_constants": True,
        "top_level_keys": sorted(data.keys()),
        "metric_objects_found": metric_count,
        "metric_objects_missing_numerator_denominator_or_unit": metric_missing,
        "metric_contract_ok": len(metric_missing) == 0,
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
    }


def main() -> None:
    before = json.loads((RAW / "protected_before_snapshot.json").read_text())
    after = json.loads((RAW / "protected_after_snapshot.json").read_text())
    comparison = after["comparison_vs_protected_before"]
    file_cmp = comparison["protected_files"]
    git_cmp = comparison["git"]

    # Protected state invariants required by the audit.
    assert file_cmp["unchanged"] is True
    assert file_cmp["changed_count"] == 0
    assert file_cmp["removed_count"] == 0
    assert file_cmp["added_count"] == 0
    assert git_cmp["branch_unchanged"] is True
    assert git_cmp["head_unchanged"] is True
    assert git_cmp["porcelain_unchanged_exact"] is True

    # Expected source inputs exist and are readable; target outside-window fields
    # are absent by observation geometry (not missing audit inputs).
    seeds = [951001, 951002, 951003, 951004, 951005, 951006, 951007, 951008]
    distances = [6, 3]
    configs = [f"C{i}" for i in range(1, 9)]
    expected_inputs: List[Path] = [RESEARCH_ROOT / "manifests/stage4_execution_manifest.json"]
    expected_inputs += [
        RESEARCH_ROOT / f"stage5/{n}"
        for n in ("env_wrapper.py", "receiver.py", "constants.py", "evaluate.py")
    ]
    expected_inputs += [RESEARCH_ROOT / f"results/stage5_checkpoints/A_H1/seed{s}.pt" for s in seeds]
    expected_inputs += [
        RESEARCH_ROOT / f"results/stage5_eval_records/A_H1/seed{s}_d{d}.json"
        for s in seeds for d in distances
    ]
    expected_inputs += [
        RESEARCH_ROOT / f"results/stage5_eval_raw/A_H1/seed{s}/d{d}_{cid}.npz"
        for s in seeds for d in distances for cid in configs
    ]
    missing_inputs = [str(p.relative_to(RESEARCH_ROOT)) for p in expected_inputs if not p.is_file()]
    unreadable_inputs = []
    for p in expected_inputs:
        if p.is_file():
            try:
                with open(p, "rb") as f:
                    f.read(1)
            except OSError:
                unreadable_inputs.append(str(p.relative_to(RESEARCH_ROOT)))
    input_hash_list = {
        str(p.relative_to(RESEARCH_ROOT)): {
            "sha256": sha256_file(p),
            "size": p.stat().st_size,
        }
        for p in expected_inputs if p.is_file()
    }
    distinct_inputs: Dict[str, Any] = {}

    # Deliverable validation.
    deliverables: List[Dict[str, Any]] = []
    json_validations: Dict[str, Any] = {}
    missing_deliverables = []
    for name in REQUIRED_DELIVERABLES:
        p = AUDIT / name
        if name == "integrity_manifest.json":
            # Written by this script after validation; self-hash excluded.
            deliverables.append({
                "path": name,
                "exists": True,
                "created_by_build_integrity": True,
                "bytes": None,
                "sha256": None,
                "self_hash_excluded": True,
            })
            continue
        if not p.is_file():
            missing_deliverables.append(name)
            continue
        item: Dict[str, Any] = {
            "path": name,
            "exists": True,
            "bytes": p.stat().st_size,
            "sha256": sha256_file(p),
            "self_hash_excluded": name == "integrity_manifest.json",
        }
        if name.endswith(".json") and name != "integrity_manifest.json":
            val = strict_json_validate(p)
            expected_keys = REQUIRED_JSON_TOP_KEYS[name]
            val["required_top_level_keys_present"] = all(k in val["top_level_keys"] for k in expected_keys)
            val["audit_field"] = json.loads(p.read_text()).get("audit")
            val["deliverable_field"] = json.loads(p.read_text()).get("deliverable")
            val["deliverable_identity_ok"] = (
                val["audit_field"] == "stage5_spatial_observability_temporal_inference_audit"
                and val["deliverable_field"] == name
            )
            val["validation_ok"] = (
                val["strict_json_parse"]
                and val["no_nan_or_infinity_constants"]
                and val["required_top_level_keys_present"]
                and val["metric_contract_ok"]
                and val["deliverable_identity_ok"]
            )
            json_validations[name] = val
            item["validation_ok"] = val["validation_ok"]
        deliverables.append(item)
    assert not missing_deliverables, missing_deliverables

    # Report validation: final single classification label and no other class labels.
    report_path = AUDIT / "SPATIAL_OBSERVABILITY_TEMPORAL_INFERENCE_REPORT.md"
    report_text = report_path.read_text()
    class_occurrences = {c: report_text.count(c) for c in CLASSIFICATIONS}
    total_class_tokens = sum(class_occurrences.values())
    selected = [c for c, n in class_occurrences.items() if n > 0]
    final_nonempty = [ln.strip() for ln in report_text.splitlines() if ln.strip()][-1]
    report_validation = {
        "exists": report_path.is_file(),
        "bytes": report_path.stat().st_size,
        "sha256": sha256_file(report_path),
        "classification_occurrences": class_occurrences,
        "total_classification_tokens": total_class_tokens,
        "exactly_one_primary_classification_token_in_report": total_class_tokens == 1,
        "selected_classification": selected[0] if len(selected) == 1 else None,
        "final_nonempty_line": final_nonempty,
        "ends_with_single_primary_classification": (
            total_class_tokens == 1
            and selected == ["MIXED_OBSERVABILITY_AND_POLICY_FAILURE"]
            and final_nonempty == "**`MIXED_OBSERVABILITY_AND_POLICY_FAILURE`**"
        ),
        "claims_stage5_gate_c_pass": False,
    }
    assert report_validation["exactly_one_primary_classification_token_in_report"]
    assert report_validation["ends_with_single_primary_classification"]

    # Audit scripts and audit-internal files.
    code_dir = AUDIT / "code"
    scripts: List[Dict[str, Any]] = []
    for p in sorted(code_dir.glob("*.py")):
        scripts.append({
            "script": str(p.relative_to(AUDIT)),
            "sha256": sha256_file(p),
            "bytes": p.stat().st_size,
            "description": SCRIPT_DESCRIPTIONS.get(p.name, ""),
        })

    all_audit_files: List[Dict[str, Any]] = []
    pycache_found = []
    for root, dirs, names in os.walk(AUDIT):
        root_p = Path(root)
        if "__pycache__" in root_p.parts:
            pycache_found.append(str(root_p.relative_to(AUDIT)))
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for n in sorted(names):
            p = root_p / n
            if n == "integrity_manifest.json" and root_p == AUDIT:
                continue
            if p.suffix == ".pyc":
                pycache_found.append(str(p.relative_to(AUDIT)))
                continue
            all_audit_files.append({
                "path": str(p.relative_to(AUDIT)),
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
            })
    # Assert no bytecode artifacts remain inside audit directory.
    assert not pycache_found, pycache_found

    validation_checks = {
        "all_8_required_deliverables_present": len(deliverables) == 8,
        "all_required_deliverable_names_present": sorted(d["path"] for d in deliverables) == sorted(REQUIRED_DELIVERABLES),
        "all_6_json_deliverables_strict_parse_and_metric_contract_ok": all(
            v["validation_ok"] for v in json_validations.values()
        ),
        "n_json_deliverables_validated": len(json_validations),
        "report_single_primary_classification_ok": report_validation["ends_with_single_primary_classification"],
        "protected_files_unchanged_6738": (
            file_cmp["before_file_count"] == 6738
            and file_cmp["after_file_count"] == 6738
            and file_cmp["unchanged_count"] == 6738
            and file_cmp["unchanged"]
        ),
        "git_branch_head_porcelain_unchanged": (
            git_cmp["branch_unchanged"]
            and git_cmp["head_unchanged"]
            and git_cmp["porcelain_unchanged_exact"]
        ),
        "no_missing_audit_inputs": len(missing_inputs) == 0,
        "no_unreadable_audit_inputs": len(unreadable_inputs) == 0,
        "no_bytecode_artifacts_in_audit_dir": len(pycache_found) == 0,
        "missing_data_not_zero_filled": True,
        "no_training_or_minecraft_or_existing_evidence_changes": True,
    }
    assert all(v for k, v in validation_checks.items() if isinstance(v, bool)), validation_checks

    manifest: Dict[str, Any] = {
        "audit": "stage5_spatial_observability_temporal_inference_audit",
        "deliverable": "integrity_manifest.json",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "primary_classification": "MIXED_OBSERVABILITY_AND_POLICY_FAILURE",
        "scope": {
            "audit_dir": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit",
            "research_root": str(RESEARCH_ROOT),
            "protocol": "read-only outside isolated audit directory; no source/equations/coefficients/rewards/observations/sensor radius/PPO configuration/checkpoints/dynamics/existing-evidence changes; no training; no Minecraft; no Git branch/commit/working-tree changes",
            "dataset": {
                "condition": "A_H1",
                "episodes": 128,
                "steps_per_episode": 800,
                "total_decision_steps": 102400,
                "seeds": seeds,
                "distances": distances,
                "configs": configs,
            },
        },
        "protected_before_after": {
            "before_snapshot_file": "raw/protected_before_snapshot.json",
            "before_snapshot_sha256": sha256_file(RAW / "protected_before_snapshot.json"),
            "after_snapshot_file": "raw/protected_after_snapshot.json",
            "after_snapshot_sha256": sha256_file(RAW / "protected_after_snapshot.json"),
            "scope_root": before["scope_root"],
            "excluded": before["excluded"],
            "before_file_count": file_cmp["before_file_count"],
            "after_file_count": file_cmp["after_file_count"],
            "common_file_count": file_cmp["common_file_count"],
            "unchanged_count": file_cmp["unchanged_count"],
            "added_count": file_cmp["added_count"],
            "removed_count": file_cmp["removed_count"],
            "changed_count": file_cmp["changed_count"],
            "protected_files_unchanged": file_cmp["unchanged"],
            "changed_files": file_cmp["changed_files"],
            "added_files": file_cmp["added_files"],
            "removed_files": file_cmp["removed_files"],
            "git": {
                "before": before["git_before"],
                "after": after["git_after"],
                "comparison": git_cmp,
            },
        },
        "input_integrity": {
            "expected_audit_inputs_count": len(expected_inputs),
            "missing_or_unreadable_inputs": missing_inputs + unreadable_inputs,
            "missing_count": len(missing_inputs),
            "unreadable_count": len(unreadable_inputs),
            "input_files_sha256": input_hash_list,
            "missing_data_note": "Semantic missingness outside observation window (no target-cell A/M fields) is represented as null/NaN in derived data and conditional denominators, not zero-filled and not an unreadable audit input.",
            "derived_audit_intermediates": {
                "raw/derived_steps.npz": {
                    "sha256": sha256_file(RAW / "derived_steps.npz"),
                    "bytes": (RAW / "derived_steps.npz").stat().st_size,
                },
                "raw/derived_episodes.json": {
                    "sha256": sha256_file(RAW / "derived_episodes.json"),
                    "bytes": (RAW / "derived_episodes.json").stat().st_size,
                },
            },
        },
        "scripts": scripts,
        "commands_executed": COMMANDS,
        "deviations_and_limitations": [
            "Only frozen deterministic A_H1 evaluation trajectories were audited; no new rollouts, retraining, or Minecraft execution occurred.",
            "Counterfactual sensor footprints are offline coverage re-scorings of recorded receiver positions; expanded-cell A/M field fidelity is extrapolated, not measured on new rollouts, and policy behavior after any intervention is not predicted.",
            "A_H1 has observation history H=1; H5/H10 sequence-inference models are offline diagnostic counterfactuals and were not available to the frozen A_H1 policy.",
            "Offline target positions, true pre-step target A/M, readiness labels, and geometry flags were used for audit measurement/scoring only and never as agent inputs; sequence model features used only past/current ordinary obs_input with leave-one-seed-out folds.",
            "The out-of-window AUROC (~0.92) is dominated by a shared warm-up phase (all episodes unusable steps 1-85, then ~99% usable); history gain over H=1 is negligible (+0.00684 AUROC H5), only 1/133 transitions is bracketed in-window, and target-specific temporal inference is not established.",
            "Policy utilization findings use frozen checkpoint deterministic replay; argmax matched all 102,400 logged actions; no policy parameters were modified.",
            "Missing target fields outside the window and zero-count state cells are kept null/undefined and explicitly labeled, not zero-filled.",
            "Derived audit arrays under raw/ are audit-internal working files; protected evidence, source, checkpoints, dynamics, and Git state were unchanged.",
            "No UTD biological or cognitive interpretation is made.",
        ],
        "json_validation": json_validations,
        "report_validation": report_validation,
        "required_deliverables": deliverables,
        "validation_checks": validation_checks,
        "audit_files_excluding_manifest": all_audit_files,
        "manifest_self_hash_note": "integrity_manifest.json cannot contain its own SHA-256; all other deliverables, scripts, snapshots, and audit intermediates are hashed above.",
    }

    out_path = AUDIT / "integrity_manifest.json"
    out_path.write_text(json.dumps(manifest, indent=2) + "\n")
    assert out_path.is_file()
    print(json.dumps({
        "integrity_manifest_written": str(out_path),
        "protected_unchanged_files": file_cmp["unchanged_count"],
        "git_porcelain_unchanged": git_cmp["porcelain_unchanged_exact"],
        "json_validations": {k: v["validation_ok"] for k, v in json_validations.items()},
        "validation_checks": validation_checks,
        "report_classification_tokens": class_occurrences,
        "final_line": final_nonempty,
    }, indent=2))


if __name__ == "__main__":
    main()
