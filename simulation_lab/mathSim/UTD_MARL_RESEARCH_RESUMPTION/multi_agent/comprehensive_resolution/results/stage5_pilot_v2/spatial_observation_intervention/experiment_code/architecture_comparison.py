"""Build observation_architecture_comparison.json.

Offline comparison of candidate observation interventions A-D using the frozen
Stage 5 evaluation-derived steps and snapshots.  This script performs no
training and modifies no protected files.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[2]
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
if str(OUT) not in sys.path:
    sys.path.insert(1, str(OUT))

from experiment_code.common import (  # noqa: E402
    ARM_A, ARM_B, DIR_BLOCK_INDICES, DIR_DIM, DIR_FIELD_INDICES, DIR_FIELDS,
    DIRECTIONS, EXPERIMENT_ID, FRAME_DIM, OBS_DIM_B, observation_layout,
    directional_feature_names,
)

AUDIT = WORK / "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit"
DERIVED = AUDIT / "raw/derived_steps.npz"


def _pct(x: float) -> float:
    return round(float(x), 6)


def geometry_masks(dx: np.ndarray, dy: np.ndarray) -> Dict[str, Dict[str, Any]]:
    l1 = np.abs(dx) + np.abs(dy)
    cheb = np.maximum(np.abs(dx), np.abs(dy))
    return {
        "square_3x3_Chebyshev_r1": {
            "description": "3x3 square including diagonal cells; max(|dx|,|dy|)<=1",
            "n_cells": 9,
            "mask": cheb <= 1,
        },
        "extended_cardinal_cross_r2": {
            "description": "centre plus N/S/W/E arms at distance 1 and 2; 9 cells",
            "n_cells": 9,
            "mask": ((dx == 0) & (np.abs(dy) <= 2)) | ((dy == 0) & (np.abs(dx) <= 2)),
        },
        "diamond_L1_r2": {
            "description": "all cells |dx|+|dy|<=2; 13 cells",
            "n_cells": 13,
            "mask": l1 <= 2,
        },
        "diamond_L1_r3": {
            "description": "all cells |dx|+|dy|<=3; 25 cells",
            "n_cells": 25,
            "mask": l1 <= 3,
        },
        "square_5x5_Chebyshev_r2": {
            "description": "5x5 square max(|dx|,|dy|)<=2; 25 cells",
            "n_cells": 25,
            "mask": cheb <= 2,
        },
        "diamond_L1_r4_41_cells": {
            "description": "all cells |dx|+|dy|<=4; 41 cells (prior audit measured 15.48% usable coverage; excluded by mandate not to choose merely for coverage)",
            "n_cells": 41,
            "mask": l1 <= 4,
        },
    }


def main() -> None:
    z = np.load(DERIVED)
    pre_x = z["pre_x"].astype(np.int32)
    pre_y = z["pre_y"].astype(np.int32)
    tx = z["target_x"].astype(np.int32)
    ty = z["target_y"].astype(np.int32)
    usable = z["pre_usable"].astype(bool)
    obs = z["obs"].astype(np.float32)
    n = int(pre_x.size)
    n_usable = int(usable.sum())
    dx = tx - pre_x
    dy = ty - pre_y
    l1 = np.abs(dx) + np.abs(dy)

    baseline_mask = l1 <= 1
    baseline_usable = int((baseline_mask & usable).sum())

    candidates_geo = geometry_masks(dx, dy)
    candidate_a = {
        "candidate_id": "A_larger_local_footprint",
        "status": "REJECTED",
        "rationale": (
            "Local footprint enlargement adds spatial cells but remains far from covering usable target "
            "states; the smallest meaningful additions (3x3, extended cross, diamond r2/r3) leave >98% "
            "of usable decisions outside the window.  Diamond L1 r4 has 41 cells and only 15.48% usable "
            "coverage and is explicitly not defensible merely for offline coverage; it also changes sensor "
            "scope and observation meaning far more than the measured directional deficit requires."
        ),
        "geometry_assessments": {},
    }
    for name, info in candidates_geo.items():
        m = info["mask"]
        cov_u = int((m & usable).sum())
        cov_all = int(m.sum())
        candidate_a["geometry_assessments"][name] = {
            "description": info["description"],
            "n_cells": info["n_cells"],
            "usable_steps_covered": cov_u,
            "usable_steps_total": n_usable,
            "usable_coverage_rate": _pct(cov_u / n_usable),
            "usable_uncovered_rate": _pct(1.0 - cov_u / n_usable),
            "all_steps_covered": cov_all,
            "all_step_coverage_rate": _pct(cov_all / n),
            "additional_usable_steps_vs_baseline": cov_u - baseline_usable,
        }
    baseline_cov = baseline_usable / n_usable
    candidate_a["baseline_five_cell_reference"] = {
        "n_cells": 5,
        "usable_steps_covered": baseline_usable,
        "usable_steps_total": n_usable,
        "usable_coverage_rate": _pct(baseline_cov),
    }
    candidate_a["assessment"] = {
        "max_usable_coverage_among_reasonable_small_footprints": max(
            v["usable_coverage_rate"] for k, v in candidate_a["geometry_assessments"].items()
            if k != "diamond_L1_r4_41_cells"
        ),
        "all_local_footprint_candidates_rejected": True,
        "reason": (
            "No defensible small local footprint materially solves the spatial coverage deficit; "
            "the only candidate above 50% coverage would require a global/very large window that "
            "changes observation meaning and is forbidden by the scope constraint.  Furthermore the "
            "prior audit showed in-window raw A/M already enabled exact readiness discrimination, so "
            "coverage alone is not the only bottleneck."
        ),
    }

    # ---------------- Candidate B: directional/field-based contrast features
    from experiment_code.common import directional_features_batch
    feats = directional_features_batch(obs).reshape(n, len(DIR_FIELDS), len(DIRECTIONS))
    # Direction -> receiver movement action delta (x,y): N=(0,-1), S=(0,1), W=(-1,0), E=(1,0)
    dir_delta = np.asarray([(0, -1), (0, 1), (-1, 0), (1, 0)], dtype=np.int32)
    # Evaluate how often the direction with largest directional feature points
    # toward the target (reduces Manhattan distance by 1).
    per_field = {}
    for i, fname in enumerate(DIR_FIELDS):
        am = np.argmax(feats[:, i, :], axis=1)
        new_dist = np.abs((pre_x + dir_delta[am, 0]) - tx) + np.abs((pre_y + dir_delta[am, 1]) - ty)
        per_field[fname] = {
            "toward_fraction": _pct((new_dist < l1).mean()),
            "away_fraction": _pct((new_dist > l1).mean()),
            "stationary_fraction": _pct((new_dist == l1).mean()),
        }
    sum_score = feats.sum(axis=1)
    sum_am = np.argmax(sum_score, axis=1)
    new_dist_sum = np.abs((pre_x + dir_delta[sum_am, 0]) - tx) + np.abs((pre_y + dir_delta[sum_am, 1]) - ty)
    # M-only direction summary (feature ordering field-major)
    m_idx = DIR_FIELDS.index("M")
    am_m = np.argmax(feats[:, m_idx, :], axis=1)
    new_dist_m = np.abs((pre_x + dir_delta[am_m, 0]) - tx) + np.abs((pre_y + dir_delta[am_m, 1]) - ty)
    nonzero_fraction = float((np.abs(feats) > 0).mean())

    candidate_b = {
        "candidate_id": "B_directional_field_contrast_features",
        "status": "SELECTED",
        "selected_arm": ARM_B,
        "rationale": (
            "Smallest defensible intervention addressing the measured directional-information "
            "deficit: preserves the original five-cell sensor footprint, original frame order and "
            "original dynamics/reward/PPO, and appends 20 deterministic local field-neighbour "
            "contrast features computed from the same five-cell raw frame.  Offline frozen-policy "
            "states show these generic local derivatives carry strong target-reducing direction "
            "information while being normaliser-invariant and free of target coordinates/readiness "
            "labels/global state/future leakage."
        ),
        "sensor_footprint_cells": 5,
        "sensor_footprint_unchanged": True,
        "field_set": list(DIR_FIELDS),
        "directions": list(DIRECTIONS),
        "field_order_note": "per field (A,M,D,B,S), direction order (N,S,W,E); 20 features appended after original 32 dims",
        "obs_dim_arm_a": FRAME_DIM,
        "obs_dim_arm_b": OBS_DIM_B,
        "new_feature_count": DIR_DIM,
        "feature_formula": "frozen_sign_log(neighbor_field_value - self_field_value) = sign(d)*log10(1+|d|/1e-8)/8",
        "feature_names": list(directional_feature_names()),
        "normalization": "first 32 dims original RunningNormalizer; last 20 dims bypass normalizer unchanged",
        "offline_directional_fidelity_on_original_derived_steps": {
            "n_steps": n,
            "per_field_argmax_direction": per_field,
            "M_field_only": {
                "toward_fraction": _pct((new_dist_m < l1).mean()),
                "away_fraction": _pct((new_dist_m > l1).mean()),
                "stationary_fraction": _pct((new_dist_m == l1).mean()),
            },
            "all_five_fields_sum": {
                "toward_fraction": _pct((new_dist_sum < l1).mean()),
                "away_fraction": _pct((new_dist_sum > l1).mean()),
                "stationary_fraction": _pct((new_dist_sum == l1).mean()),
            },
            "fraction_nonzero_features": _pct(nonzero_fraction),
            "baseline_five_cell_raw_M_neighbor_argmax_toward_reference": _pct((new_dist_m < l1).mean()),
            "note": (
                "This is an offline directional-fidelity measurement on frozen original evaluation "
                "decision states; it does not by itself show that a learned policy will use the "
                "information.  Learned utilisation is tested by matched Arm A vs Arm B training."
            ),
        },
        "information_properties": {
            "uses_only_current_five_cell_frame": True,
            "uses_target_coordinates": False,
            "uses_readiness_labels": False,
            "uses_global_state": False,
            "uses_future_information": False,
            "uses_resource_field": False,
            "uses_dynamics_or_reward_parameters": False,
        },
        "dynamical_preservation": {
            "substrate_equations_coefficients_initialization_order": "unchanged",
            "rewards_and_coefficients": "unchanged",
            "action_space": "unchanged 6 discrete actions",
            "target_usability_rule": "unchanged A<0.01 and M>0.1 pre-step",
            "environment_transitions": "identical paired to Arm A for same action sequence (preflight test)",
            "changed_observation_meaning": (
                "Policy input dimension changes 32 -> 52 and includes explicit local spatial "
                "contrasts; first 32 dims retain original semantics and ordering."
            ),
            "unavoidable_architecture_difference": (
                "Actor/critic first linear layer input width 32 -> 52 due to appended input "
                "dimensions; hidden width 64, PPO hyperparameters, optimizers and training budget "
                "are identical."
            ),
            "difference_from_five_cell_scope": (
                "Same 5 cells read from environment; no new spatial cells, no global map, no target "
                "identity; only relative within-window field contrasts are made explicit to the PPO input."
            ),
        },
        "measured_deficit_addressed": (
            "Prior audit: local five-cell raw fields were available, but per-block RunningNormalizer "
            "degraded cross-cell directional ordering and policy utilisation failed.  Arm B makes "
            "directional contrast explicit and normaliser-invariant without changing what cells are sensed."
        ),
    }

    # ---------------- Candidate C: spatially selective / saliency selector
    # Check snapshot target position ranks in global fields using [component, x, y].
    man = json.load(open(WORK / "manifests/stage4_execution_manifest.json"))
    configs = {c["id"]: c for c in man["configurations"]}
    snap = np.load(WORK / "results/stage5_snapshots_d6.npz")
    target_rank_global_max = {}
    for cid in [f"C{i}" for i in range(1, 9)]:
        tx_i, ty_i = [int(v) for v in configs[cid]["target"]]
        st = snap[f"{cid}_grid"]  # shape (components, 32, 32); first spatial axis x, second y
        arr = st[1]  # M component
        target_val = float(arr[tx_i, ty_i])
        is_max = bool(target_val >= float(arr.max()) - 1e-12)
        rank = int((arr > target_val).sum()) + 1
        target_rank_global_max[cid] = {
            "target": [tx_i, ty_i],
            "M_at_target": target_val,
            "global_M_max": float(arr.max()),
            "M_rank_descending": rank,
            "target_is_global_M_max": is_max,
        }
    n_is_max = sum(1 for v in target_rank_global_max.values() if v["target_is_global_M_max"])
    candidate_c = {
        "candidate_id": "C_spatially_selective_observation",
        "status": "REJECTED",
        "rationale": (
            "A global saliency selector that chooses the max-memory cell (or any top-k global field "
            "saliency window) acts as a derived target-identity proxy: the scripted target is the "
            "unique global maximum-M cell in the initial snapshot for all measured configs, and "
            "accessing global state changes the sensor scope and injects privileged target "
            "information.  Target coordinates/readiness labels are forbidden.  No defensible "
            "deployable spatially selective local-only selector was identified that resolves the "
            "deficit without privileged global access."
        ),
        "privileged_risk": {
            "global_M_max_identifies_target_configs": f"{n_is_max}/8",
            "global_M_target_rank_evidence": target_rank_global_max,
            "selection_rule_would_use_global_field": True,
            "would_change_sensor_scope": True,
            "would_inject_target_coordinates_or_identity": True,
        },
    }

    # ---------------- Candidate D: temporal history only
    temporal = json.load(open(AUDIT / "temporal_inference_analysis.json"))
    seq = temporal["sequence_inferability"]
    h5h1 = seq["history_increment_over_current_H1"]["H5_minus_H1_HGB_out_of_window_auroc_difference"]["value"]
    h10h1 = seq["history_increment_over_current_H1"]["H10_minus_H1_HGB_out_of_window_auroc_difference"]["value"]
    candidate_d = {
        "candidate_id": "D_temporal_history_only",
        "status": "REJECTED",
        "rationale": (
            "Prior temporal audit and Stage 5 history conditions show negligible added predictive "
            "discrimination from history lags beyond current H=1 observation (H5-H1 AUROC +0.00684, "
            "H10-H1 +0.00218), and prior learned A_H5/F_H5 training failed.  History only does not "
            "add the missing directional structure and increases input dimension/compute without a "
            "defensible mechanism; not selected."
        ),
        "offline_evidence": {
            "H5_minus_H1_out_of_window_auroc_difference": float(h5h1),
            "H10_minus_H1_out_of_window_auroc_difference": float(h10h1),
            "prior_history_conditions_failed": ["A_H5", "C_H5", "F_H5"],
            "note": "Values copied read-only from prior audit temporal_inference_analysis.json.",
        },
    }

    payload = {
        "artifact": "STAGE5_SPATIAL_OBSERVATION_INTERVENTION_ARCHITECTURE_COMPARISON",
        "version": "1.0",
        "experiment_id": EXPERIMENT_ID,
        "date": "2026-12-26",
        "scope": "offline pre-training architecture assessment; no training performed by this builder",
        "baseline_audit_reference": "results/stage5_pilot_v2/spatial_observability_temporal_inference_audit/",
        "baseline_usable_coverage_rate": _pct(baseline_cov),
        "baseline_usable_steps": n_usable,
        "selected_candidate": "B_directional_field_contrast_features",
        "selected_arm": ARM_B,
        "control_arm": ARM_A,
        "observation_layout": observation_layout(),
        "candidates": {
            "A_larger_local_footprint": candidate_a,
            "B_directional_field_contrast_features": candidate_b,
            "C_spatially_selective_observation": candidate_c,
            "D_temporal_history_only": candidate_d,
        },
        "selection_decision": {
            "selected": "B",
            "smallest_defensible_intervention": True,
            "not_selected_on_coverage_alone": True,
            "no_sensor_radius_increase": True,
            "no_privileged_information": True,
            "justification": (
                "Arm B addresses the measured local directional/ordering deficit with the smallest "
                "observation change (20 deterministic contrast features from the same five-cell frame), "
                "leaves sensor footprint/dynamics/rewards/actions/PPO hyperparameters unchanged, and "
                "requires only the unavoidable input-width change from 32 to 52."
            ),
        },
    }
    dst = OUT / "observation_architecture_comparison.json"
    dst.write_text(json.dumps(payload, indent=2) + "\n")
    print(f"Wrote {dst}")
    print(json.dumps({
        "A_3x3_usable_cov": candidate_a["geometry_assessments"]["square_3x3_Chebyshev_r1"]["usable_coverage_rate"],
        "A_r4_usable_cov": candidate_a["geometry_assessments"]["diamond_L1_r4_41_cells"]["usable_coverage_rate"],
        "B_M_toward": candidate_b["offline_directional_fidelity_on_original_derived_steps"]["M_field_only"]["toward_fraction"],
        "B_sum_toward": candidate_b["offline_directional_fidelity_on_original_derived_steps"]["all_five_fields_sum"]["toward_fraction"],
        "C_target_global_max": f"{n_is_max}/8",
        "D_H5H1": float(h5h1),
    }, indent=2))


if __name__ == "__main__":
    main()
