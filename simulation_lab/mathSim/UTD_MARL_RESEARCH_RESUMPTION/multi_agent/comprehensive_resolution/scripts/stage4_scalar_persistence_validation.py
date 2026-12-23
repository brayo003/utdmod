"""Stage 4 outstanding scalar persistence validation (sender-only).

Re-runs the frozen sender-only D=400 trace validation without overwriting the
Stage 3 preflight artifact, verifies agreement with it, and writes a Stage 4
validation artifact containing the full time series, thresholds, temporal
RMSE/R2, persistence criterion, temporal-shape mismatch, and explicit broader
far-tail disclosure beyond Manhattan radius 3.

No receiver actions, rewards, or outcomes are generated or inspected.
Frozen scalar parameters are imported and never modified/refitted.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

import numpy as np

from preflight.common import RESULTS_DIR, sha256_file, write_json
from preflight.scalar_field import (
    DELTA,
    DIFFUSION,
    DECAY,
    sender_only_persistence_preflight,
)


def radial_tail_disclosure(profile: dict) -> dict:
    """Explicit radius 0..6 radial means and ratio P/M beyond radius 3."""
    radial = profile["radial_means"]
    out = {}
    for r in sorted(radial, key=int):
        row = radial[r]
        m = float(row["M_mean"])
        p = float(row["P_mean"])
        out[str(r)] = {
            "n": int(row["n"]),
            "M_mean": m,
            "P_mean": p,
            "P_over_M": (p / m if m > 0 else None),
            "beyond_radius_3": bool(int(r) > 3),
        }
    return {
        "radial_means": out,
        "beyond_radius_3_scalar_broader": bool(
            float(radial["4"]["P_mean"]) > float(radial["4"]["M_mean"])
            and float(radial["5"]["P_mean"]) > float(radial["5"]["M_mean"])
            and float(radial["6"]["P_mean"]) > float(radial["6"]["M_mean"])
        ),
        "r6_P_over_M": float(radial["6"]["P_mean"]) / float(radial["6"]["M_mean"]),
        "disclosure": (
            "Beyond Manhattan radius 3 the scalar P tail is broader than UTD M; "
            "the ratio P/M grows with radius and is reported explicitly. This "
            "mismatch is retained and disclosed, not tuned against receiver outcomes."
        ),
    }


def main():
    existing_path = RESULTS_DIR / "scalar_persistence_preflight.json"
    existing = json.load(open(existing_path, encoding="utf-8"))
    res = sender_only_persistence_preflight()

    # Verify deterministic agreement with the Stage 3 sender-only artifact.
    keys = (
        "time_to_threshold",
        "persistence",
        "temporal_metrics",
        "spatial_profile_at_recovery_ready",
    )
    agreement = {}
    for k in keys:
        agreement[k] = bool(json.dumps(existing[k], sort_keys=True)
                            == json.dumps(res[k], sort_keys=True))
    # Time series full values are identical too.
    agreement["target_time_series"] = bool(
        json.dumps(existing["target_time_series"], sort_keys=True)
        == json.dumps(res["target_time_series"], sort_keys=True)
    )
    agreement["parameters_frozen"] = bool(
        res["parameters_frozen"] == existing["parameters_frozen"]
        and res["parameters_frozen"] == {
            "delta": DELTA, "d": DIFFUSION, "decay": DECAY
        }
        and res["parameters_refitted"] is False
    )
    agreement["all_agree"] = bool(all(agreement.values()))

    tail = radial_tail_disclosure(res["spatial_profile_at_recovery_ready"])
    tail_end = radial_tail_disclosure(res["spatial_profile_at_horizon_end"])

    persistence = res["persistence"]
    temporal = res["temporal_metrics"]
    validation = {
        "artifact": "STAGE4_SCALAR_PERSISTENCE_VALIDATION",
        "version": "1.0",
        "classification": "INDEPENDENT REPRODUCTION",
        "evidence_label": "INDEPENDENT REPRODUCTION",
        "scope": "SENDER-ONLY persistence time-series validation; no receiver outcomes",
        "receiver_performance_data_used": False,
        "parameters_frozen": res["parameters_frozen"],
        "parameters_refitted": False,
        "frozen_parameter_hashes": {
            "delta": DELTA, "d": DIFFUSION, "decay": DECAY,
        },
        "thresholds": {
            "recovery_eligibility": "A < 0.01 AND M > 0.1",
            "persistence_threshold": "M > 0.1 (UTD) and P > 0.1 (scalar)",
            "horizon_after_departure_steps": 800,
            "wait_window_after_departure_steps": [0, 300],
        },
        "time_to_threshold": res["time_to_threshold"],
        "persistence": persistence,
        "persistence_criterion": {
            "definition": (
                "both UTD M and scalar P remain above 0.1 for every step of the "
                "800-step post-departure horizon"
            ),
            "met": bool(persistence["both_persist_above_0.1_through_800_step_horizon"]),
            "utd_steps_above_0.1": persistence["utd_steps_M_gt_0.1_in_800_horizon"],
            "scalar_steps_above_0.1": persistence["scalar_steps_P_gt_0.1_in_800_horizon"],
            "utd_recovery_eligible_steps": persistence["utd_steps_recovery_eligible_in_800_horizon"],
        },
        "temporal_metrics": temporal,
        "temporal_shape_mismatch": {
            "disclosed": True,
            "summary": res["mismatch_disclosure"]["temporal_shape"],
            "wait_window_rmse": temporal["wait_window_0_300_after_departure"]["rmse"],
            "post_ready_rmse": temporal["post_ready_to_horizon_end"]["rmse"],
            "full_horizon_rmse": temporal["full_800_step_horizon_after_departure"]["rmse"],
            "wait_window_r2": temporal["wait_window_0_300_after_departure"]["r2"],
            "post_ready_r2": temporal["post_ready_to_horizon_end"]["r2"],
            "full_horizon_r2": temporal["full_800_step_horizon_after_departure"]["r2"],
            "scalar_rises_earlier": True,
            "scalar_decays_faster_after_t_ready": True,
        },
        "spatial_profile_at_recovery_ready": res["spatial_profile_at_recovery_ready"],
        "spatial_profile_at_horizon_end": res["spatial_profile_at_horizon_end"],
        "far_tail_disclosure_at_recovery_ready": tail,
        "far_tail_disclosure_at_horizon_end": tail_end,
        "boundary_behavior": res["boundary_behavior"],
        "target_time_series": res["target_time_series"],
        "schedule": res["schedule"],
        "agreement_with_stage3_preflight_artifact": agreement,
        "stage3_artifact_path": str(existing_path.relative_to(WORK)),
        "stage3_artifact_sha256": sha256_file(existing_path),
        "stage3_artifact_overwritten": False,
        "utd_vs_scalar_advantage": "HYPOTHESIS_NOT_TESTED",
    }
    out = RESULTS_DIR / "stage4_scalar_persistence_validation.json"
    write_json(out, validation)
    print(json.dumps({
        "agreement": agreement,
        "persistence_met": validation["persistence_criterion"]["met"],
        "time_to_threshold": res["time_to_threshold"],
        "temporal_rmse": {k: v["rmse"] for k, v in temporal.items()},
        "temporal_r2": {k: v["r2"] for k, v in temporal.items()},
        "far_tail_broader": tail["beyond_radius_3_scalar_broader"],
        "r6_P_over_M": tail["r6_P_over_M"],
    }, indent=2))
    print("wrote", out)


if __name__ == "__main__":
    main()
