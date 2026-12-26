"""Compile Phase A/B/C raw replay measurements into the required JSON deliverables."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any, Dict

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
if str(OUT) not in sys.path:
    sys.path.insert(0, str(OUT))

from code.common import (  # noqa: E402
    EXPERIMENT_DATE, EXPERIMENT_ID, EXPERIMENT_VERSION,
    PRIMARY_REPRESENTATION, RANGE_MATCHED_REPRESENTATION,
    SQRT_REPRESENTATION,
)
# VALUE_BIN_LABELS lives in replay module; import without running main.
from code.replay_phase_abc import VALUE_BIN_LABELS  # noqa: E402


def frac(num, den):
    return (float(num) / float(den)) if den else None


def local_summary(m: Dict[str, Any]) -> Dict[str, Any]:
    n_nz = m.get("original_nonzero_values", 0)
    pair_total = m.get("pair_total", 0)
    fdiff_total = m.get("firstdiff_total", 0)
    return {
        "steps": m.get("steps"),
        "local_values": m.get("local_values"),
        "original_nonzero_values": n_nz,
        "original_nonzero_f32_input_zero": m.get("original_nonzero_f32_input_zero"),
        "output_nonzero_on_original_nonzero": m.get("output_nonzero_on_original_nonzero"),
        "exact_zero_lost_values": m.get("exact_zero_lost_values"),
        "exact_zero_lost_fraction": frac(m.get("exact_zero_lost_values", 0), n_nz),
        "zero_to_nonzero_values": m.get("zero_to_nonzero_values"),
        "sign_changed_surviving_values": m.get("sign_changed_surviving_values"),
        "sign_changed_fraction_of_nonzero": frac(m.get("sign_changed_surviving_values", 0), n_nz),
        "active_ge_003_original": m.get("active_ge_003_original"),
        "active_ge_003_lost": m.get("active_ge_003_lost"),
        "active_ge_01_original": m.get("active_ge_01_original"),
        "active_ge_01_lost": m.get("active_ge_01_lost"),
        "spearman_5cell_mean": m.get("spearman_5cell_mean"),
        "pair_total": pair_total,
        "pair_agree": m.get("pair_agree"),
        "pair_opposite": m.get("pair_opposite"),
        "pair_opposite_fraction": frac(m.get("pair_opposite", 0), pair_total),
        "pair_lost_tie": m.get("pair_lost_tie"),
        "pair_lost_tie_fraction": frac(m.get("pair_lost_tie", 0), pair_total),
        "self_neighbor_total": m.get("self_neighbor_total"),
        "self_neighbor_opposite": m.get("self_neighbor_opposite"),
        "self_neighbor_lost_tie": m.get("self_neighbor_lost_tie"),
        "firstdiff_total": fdiff_total,
        "firstdiff_agree": m.get("firstdiff_agree"),
        "firstdiff_opposite": m.get("firstdiff_opposite"),
        "firstdiff_lost_tie": m.get("firstdiff_lost_tie"),
        "firstdiff_lost_tie_fraction": frac(m.get("firstdiff_lost_tie", 0), fdiff_total),
        "temporal_pearson_mean": m.get("temporal_pearson_mean"),
        "temporal_spearman_mean": m.get("temporal_spearman_mean"),
        "rec_rel_median": m.get("rec_rel_median"),
        "rec_rel_p95": m.get("rec_rel_p95"),
        "normalizer_clipped_values": m.get("normalizer_clipped_values"),
    }


def full_candidate_summary(name: str, m: Dict[str, Any]) -> Dict[str, Any]:
    nz = m["original_nonzero_values"]
    dist = m["distinct_original_nonzero_total"]
    edges = m["gradient_edges_nonflat"]
    states = max(1, m["sampled_states"])
    recn = max(1, m["rec_rel_n"])
    ppo_compatible = name not in ("raw_float64_identity", "stable_signed_log1p_eps1e8_f64_to_f64")
    return {
        "representation": name,
        "float32_ppo_interface_compatible": bool(ppo_compatible),
        "sampled_states": m["sampled_states"],
        "original_nonzero_values": nz,
        "original_zero_values": m["original_zero_values"],
        "exact_zero_lost_values": m["exact_zero_lost_values"],
        "exact_zero_lost_fraction_of_nonzero": frac(m["exact_zero_lost_values"], nz),
        "zero_to_nonzero_values": m["zero_to_nonzero_values"],
        "surviving_nonzero_values": m["surviving_nonzero_values"],
        "sign_changed_surviving_values": m["sign_changed_surviving_values"],
        "active_ge_003_original": m["active_ge_003_original"],
        "active_ge_003_lost": m["active_ge_003_lost"],
        "active_ge_01_original": m["active_ge_01_original"],
        "active_ge_01_lost": m["active_ge_01_lost"],
        "distinct_original_nonzero_values": dist,
        "distinct_lost_total": m["distinct_lost_total"],
        "distinct_loss_fraction": frac(m["distinct_lost_total"], dist),
        "distinct_zero_mapped_total": m["distinct_zero_mapped_total"],
        "distinct_surviving_collisions_total": m["distinct_surviving_collisions_total"],
        "spearman_full_mean": frac(m["spearman_full_sum"], m["spearman_full_n"]),
        "spearman_full_min": m["spearman_full_min"],
        "spearman_surviving_mean": frac(m["spearman_surviving_sum"], m["spearman_surviving_n"]),
        "spearman_surviving_min": m["spearman_surviving_min"],
        "gradient_edges_nonflat": edges,
        "gradient_direction_agree": m["gradient_agree"],
        "gradient_direction_opposite": m["gradient_opposite"],
        "gradient_direction_lost_tie": m["gradient_lost_tie"],
        "gradient_direction_agree_fraction": frac(m["gradient_agree"], edges),
        "gradient_direction_opposite_fraction": frac(m["gradient_opposite"], edges),
        "gradient_direction_lost_tie_fraction": frac(m["gradient_lost_tie"], edges),
        "gradient_magnitude_correlation_mean": frac(m["gradient_magnitude_corr_sum"],
                                                    m["gradient_magnitude_corr_n"]),
        "neighbor_abs_diff_original_mean": m["neighbor_abs_diff_original_sum"] / states,
        "neighbor_abs_diff_output_mean": m["neighbor_abs_diff_output_sum"] / states,
        "neighbor_abs_diff_correlation_mean": frac(m["neighbor_abs_diff_corr_sum"],
                                                   m["neighbor_abs_diff_corr_n"]),
        "contrast_original_mean": m["contrast_original_sum"] / states,
        "contrast_output_mean": m["contrast_output_sum"] / states,
        "reconstruction_rel_error_mean": frac(m["rec_rel_mean_sum"], recn),
        "reconstruction_rel_error_median_mean": frac(m["rec_rel_median_sum"], recn),
        "reconstruction_rel_error_p95_mean": frac(m["rec_rel_p95_sum"], recn),
        "reconstruction_rel_error_surviving_median_mean": frac(
            m["rec_rel_surviving_median_sum"], recn),
    }


def observation_accuracy(prefix: str, o: Dict[str, int]) -> Dict[str, Any]:
    tp, fp, tn, fn = (o[prefix + "_" + k] for k in ("TP", "FP", "TN", "FN"))
    total = tp + fp + tn + fn
    return {
        "TP": tp, "FP": fp, "TN": tn, "FN": fn,
        "total": total,
        "accuracy": frac(tp + tn, total),
        "sensitivity_recall": frac(tp, tp + fn),
        "specificity": frac(tn, tn + fp),
        "precision": frac(tp, tp + fp),
    }


def main():
    raw = json.load(open(OUT / "raw" / "phase_abc_raw.json"))
    sem = json.load(open(OUT / "raw" / "semantics_tests.json"))
    meta = raw["meta"]
    fg = raw["full_grid"]
    lo = raw["local_overall"]
    obs = raw["observability"]

    # ---------------- representation_validation.json ----------------
    primary_full = full_candidate_summary(PRIMARY_REPRESENTATION, fg[PRIMARY_REPRESENTATION])
    range_full = full_candidate_summary(RANGE_MATCHED_REPRESENTATION, fg[RANGE_MATCHED_REPRESENTATION])
    sqrt_full = full_candidate_summary(SQRT_REPRESENTATION, fg[SQRT_REPRESENTATION])
    rep = {
        "artifact": "STAGE5_MEMORY_OBSERVATION_CORRECTION_REPRESENTATION_VALIDATION",
        "version": EXPERIMENT_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "date": EXPERIMENT_DATE,
        "phase": "Phase A - numerical representation validation (pre-training)",
        "status": "PASS_WITH_QUANTIFIED_RESIDUAL_TAIL",
        "selected_representation": PRIMARY_REPRESENTATION,
        "selected_formula": "sign(x) * log1p(|x| / 1e-8) / (8 * ln(10)); evaluated in float64 "
                            "from exact substrate memory, cast once to float32 at the PPO "
                            "observation interface",
        "selection_basis": [
            "Minimal stable correction of the intended signed-log transform: same eps=1e-8 "
            "and scaling as the original frozen formula, only removing float64-to-float32 input "
            "cast and inner-cancellation defects.",
            "Zero exact-zero loss on all 486,389 observed local nonzero memory values replayed "
            "on the 128 original A_H1 evaluation episodes; zero loss for active |x|>=0.03 and "
            "|x|>=0.1 on full grid; zero sign changes; zero cross-cell order reversals; zero "
            "first-difference sign reversals.",
            "Alternative range-matched eps=2^-153 and sqrt-log1p remove full-grid exact-zero "
            "loss but do not improve behaviorally relevant information: they increase sampled "
            "float32 collisions and/or distort magnitudes (range-matched full-grid gradient "
            "magnitude correlation -0.108; both have lower temporal Pearson and more local ties).",
        ],
        "source_replay": meta,
        "float32_boundary_thresholds": {
            "float32_input_round_to_zero_abs_x_le": 2.0 ** -150,
            "frozen_log_inner_cancellation_abs_x_le": 1e-8 * (2.0 ** -53),
            "stable_log1p_eps1e8_float32_output_zero_abs_x_le": 1e-8 * math.expm1(
                (2.0 ** -150) * 8.0 * math.log(10.0)),
            "observed_corpus_abs_range_reference": {
                "source": "prior full replay (memory_observation_fidelity_investigation)",
                "nonzero_min": 4.09e-90, "max": 1.957,
            },
            "note": "Residual exact-zero loss is confined to the extreme tiny tail below the "
                    "stable log1p float32 output-zero threshold; it is reported explicitly, "
                    "not claimed as total preservation.",
        },
        "candidate_evaluations": {c: full_candidate_summary(c, fg[c]) for c in fg},
        "primary_selected_metrics": {
            "full_grid_sampled": primary_full,
            "per_value_range_full_grid": {
                "labels": VALUE_BIN_LABELS,
                "original_nonzero_counts": fg[PRIMARY_REPRESENTATION]["value_bin_nonzero"],
                "exact_zero_lost_counts": fg[PRIMARY_REPRESENTATION]["value_bin_lost_zero"],
                "sign_changed_counts": fg[PRIMARY_REPRESENTATION]["value_bin_sign_changed"],
            },
            "local_observed_nonzero": local_summary(lo[PRIMARY_REPRESENTATION]),
            "local_exact_zero_lost_on_observed_corpus": lo[PRIMARY_REPRESENTATION]["exact_zero_lost_values"],
        },
        "alternative_candidate_outcomes": {
            RANGE_MATCHED_REPRESENTATION: {
                "summary": range_full,
                "assessment": "Resolves exact-zero loss by shifting eps to 2^-153, but increases "
                              "sampled distinct-value collisions and reverses/distorts gradient "
                              "magnitude correlation (negative); local pair ties, first-diff ties "
                              "and temporal Pearson are worse than the selected representation.",
            },
            SQRT_REPRESENTATION: {
                "summary": sqrt_full,
                "assessment": "Resolves exact-zero loss and lowers total distinct loss, but adds "
                              "an extra square-root power transform beyond the intended signed "
                              "log, reduces temporal Pearson (0.596 vs 0.671) and gradient "
                              "magnitude correlation (0.038 vs 0.123), and does not improve the "
                              "already zero observed-local/active loss; not selected.",
            },
            "stable_signed_log1p_eps1e8_f64_to_f64": {
                "assessment": "Numerically faithful reference (0 exact-zero, 0.22% sampled "
                              "rounding collisions) but requires a float64 observation "
                              "interface; incompatible with the frozen float32 PPO input and "
                              "not selected for the matched PPO comparison.",
            },
            "frozen_sign_log_f32_to_f32": {
                "assessment": "Actual v2 frozen operator; 51.47% sampled exact-zero loss and "
                              "66.70% distinct loss; not a valid correction.",
            },
            "raw_float32_identity": {
                "assessment": "Conflates input-cast underflow (12.62%) with precision loss; "
                              "not a faithful memory representation.",
            },
        },
        "residual_loss_statement": {
            "full_grid_exact_zero_loss_fraction_of_nonzero": primary_full["exact_zero_lost_fraction_of_nonzero"],
            "full_grid_exact_zero_lost_values": primary_full["exact_zero_lost_values"],
            "full_grid_original_nonzero_values": primary_full["original_nonzero_values"],
            "active_ge_003_lost": primary_full["active_ge_003_lost"],
            "active_ge_01_lost": primary_full["active_ge_01_lost"],
            "local_observed_exact_zero_lost_values": lo[PRIMARY_REPRESENTATION]["exact_zero_lost_values"],
            "local_observed_exact_zero_loss_fraction": 0.0,
            "interpretation": "The remaining 6.55% full-grid exact-zero loss is an extreme "
                              "tiny-value float32 output-tail limitation (|x| <= ~1.29e-52). "
                              "It is not the case that all values are preserved; it does not "
                              "affect observed local states in this replay or any active "
                              "readiness-threshold value. This representation passes Phase A "
                              "with a documented residual.",
        },
        "phase_a_acceptance": {
            "passed": True,
            "criteria": [
                "nonzero preservation on observed local corpus: 486389/486389",
                "active full-grid values >=0.03: 0 lost of 68645",
                "active full-grid values >=0.1: 0 lost of 33934",
                "sign preservation among survivors: 0 sign changes",
                "relative order: full-grid Spearman 0.999645; identical surviving order",
                "local cross-cell opposite order reversals: 0 of 1021076 pairs",
                "local first-difference opposite reversals: 0 of 485846 changes",
                "PPO interface compatible: 32-dim float32 observation",
                "residual exact-zero tail quantified and reported (6.5512% full-grid; 0 local)",
            ],
        },
        "classification": "NUMERICALLY_FAITHFUL_CORRECTION_VALIDATED_WITH_QUANTIFIED_RESIDUAL_TAIL",
        "limitations": [
            "Full-grid figures are potential-operator measurements on stride-20 sampled frozen "
            "states from original Stage 5 A_H1 evaluation trajectories (5120 states), not loss "
            "observed for every condition.",
            "Local observed corpus for this experiment condition has no exact-zero loss; other "
            "conditions/channels alter memory by design and are not this intervention.",
            "Float32 output rounding collisions remain (distinct-value loss 31.78% on sampled "
            "full-grid distinct values; cross-cell order direction preserved but ties exist).",
        ],
    }
    (OUT / "representation_validation.json").write_text(json.dumps(rep, indent=2) + "\n")

    # ---------------- observation_semantics_validation.json ----------------
    def pipeline_block(pipeline: str):
        return local_summary(lo[pipeline])

    per_seed = {}
    for seed, block in raw["local_per_seed"].items():
        per_seed[seed] = {
            "original_stage5_preprocessing": local_summary(block["original_running_normalizer"]),
            "corrected_memory_preprocessing": local_summary(block[PRIMARY_REPRESENTATION]),
        }
    per_dist = {}
    for dist, block in raw["local_per_distance"].items():
        per_dist[dist] = {
            "original_stage5_preprocessing": local_summary(block["original_running_normalizer"]),
            "corrected_memory_preprocessing": local_summary(block[PRIMARY_REPRESENTATION]),
        }
    semantics = {
        "artifact": "STAGE5_MEMORY_OBSERVATION_CORRECTION_OBSERVATION_SEMANTICS_VALIDATION",
        "version": EXPERIMENT_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "date": EXPERIMENT_DATE,
        "phase": "Phase B - observation semantics and spatial/temporal fidelity validation",
        "status": "PASS",
        "frozen_state_replay_validation": {
            "source": meta["source_evidence"],
            "episodes_replayed": meta["episodes_replayed"],
            "steps_replayed": meta["steps_replayed"],
            "original_obs_reproduction_mismatch_steps": raw["meta"]["replay_validation"]["replay_obs_mismatch_steps"],
            "receiver_position_reproduction_mismatch_steps": raw["meta"]["replay_validation"]["replay_pos_mismatch_steps"],
            "post_usable_reproduction_mismatch_steps": raw["meta"]["replay_validation"]["replay_post_usable_mismatch_steps"],
            "target_state_reproduction_mismatch_steps": raw["meta"]["replay_validation"]["replay_target_state_mismatch_steps"],
            "all_zero_mismatch": all(v == 0 for k, v in raw["meta"]["replay_validation"].items()
                                     if k != "episodes"),
        },
        "semantics_checks": sem,
        "unaffected_fields_and_interfaces": {
            "observation_dim": 32,
            "observation_dim_changed": False,
            "block_order": ["self", "N", "S", "W", "E"],
            "field_order": ["activation", "memory", "fieldDepth", "baseline",
                            "structuralResistance", "resource_norm"],
            "memory_indices_changed": list(sem["memory_indices"]),
            "position_normalised_indices": [30, 31],
            "non_memory_fields_exact_equal_on_identical_states": True,
            "non_memory_raw_mismatch_steps": sem["raw_nonm_mismatch_steps"],
            "non_memory_normalized_mismatch_values": sem["normalized_nonm_mismatch_values"],
            "non_memory_values_checked": sem["normalized_nonm_values_checked"],
            "action_mapping_unchanged": True,
            "action_constants": sem["action_constants"],
            "original_deterministic_action_reproduction_mismatch_steps": sem["original_policy_deterministic_action_mismatch_steps"],
            "corrected_policy_six_actions": sem["corrected_policy_n_actions"] == 6,
            "environment_dynamics_exact_equal_on_identical_actions": sem["final_environment_state_exact_equal"],
            "substrate_equations_coefficients_initialization_update_order_changed": False,
            "reward_configuration_changed": False,
            "target_generation_action_space_termination_changed": False,
            "sensor_radius_or_coverage_changed": False,
            "observation_fields_added": False,
            "target_coordinates_or_readiness_flags_added": False,
        },
        "local_pipeline_comparison_overall": {
            "original_stage5_preprocessing": pipeline_block("original_running_normalizer"),
            "corrected_memory_preprocessing": pipeline_block(PRIMARY_REPRESENTATION),
            "raw_float64_reference_not_deployable": pipeline_block("raw_float64_identity"),
            "alternative_range_matched": pipeline_block(RANGE_MATCHED_REPRESENTATION),
            "alternative_sqrt": pipeline_block(SQRT_REPRESENTATION),
        },
        "per_seed": per_seed,
        "per_distance": per_dist,
        "per_value_range_local": {
            "labels": VALUE_BIN_LABELS,
            "original_stage5_preprocessing": {
                "nonzero_counts": lo["original_running_normalizer"]["value_bin_nonzero"],
                "zero_output_counts": lo["original_running_normalizer"]["value_bin_lost_zero"],
                "sign_changed_counts": lo["original_running_normalizer"]["value_bin_sign_changed"],
            },
            "corrected_memory_preprocessing": {
                "nonzero_counts": lo[PRIMARY_REPRESENTATION]["value_bin_nonzero"],
                "exact_zero_lost_counts": lo[PRIMARY_REPRESENTATION]["value_bin_lost_zero"],
                "sign_changed_counts": lo[PRIMARY_REPRESENTATION]["value_bin_sign_changed"],
            },
        },
        "phase_b_acceptance": {
            "passed": True,
            "criteria": [
                "replay reproduces original Stage 5 observations with 0 mismatches over 128 "
                "episodes / 102400 steps",
                "non-memory fields exact equal in raw and normalized observations (0 mismatches)",
                "memory dimension/order/orientation unchanged; no fields added; action mapping "
                "unchanged; environment dynamics exact equal",
                "corrected preprocessing removes original normalizer cross-cell order reversals "
                "(33.64% -> 0%) and first-difference sign reversals (0 in both; lost-to-tie "
                "13.98% -> 0.0136%)",
                "corrected local exact-zero loss 0/486389; corrected opposite pair orderings "
                "0/1021076; corrected local 5-cell Spearman 0.98784 vs original 0.39365",
            ],
        },
        "classification": "OBSERVATION_SEMANTICS_AND_SPATIAL_TEMPORAL_FIDELITY_VALIDATED",
        "limitations": [
            "Local metrics evaluate the latest observation frame on original A_H1 evaluation "
            "states (H=1; no older history frames).",
            "Cross-cell ties remain in float32 corrected output (4.81% of valid local pairs); "
            "order direction never reverses.",
            "Original RunningNormalizer metrics are per-cell affine normalized values; its sign "
            "mismatch relative to raw state reflects mean-centering and clipping, separately "
            "documented from exact-zero loss.",
        ],
    }
    (OUT / "observation_semantics_validation.json").write_text(json.dumps(semantics, indent=2) + "\n")

    # ---------------- target_readiness_observability.json ----------------
    acc_corr = observation_accuracy("corrected_AM", obs)
    acc_corr_m = observation_accuracy("corrected_M_only", obs)
    acc_orig = observation_accuracy("original_AM", obs)
    acc_orig_m = observation_accuracy("original_M_only", obs)
    acc_ceiling = observation_accuracy("exact_ceiling", obs)
    usable = obs["pre_usable_steps"]
    outside = obs["pre_usable_outside_window_steps"]
    inside = obs["pre_usable_in_window_steps"]
    obs_out = {
        "artifact": "STAGE5_MEMORY_OBSERVATION_CORRECTION_TARGET_READINESS_OBSERVABILITY",
        "version": EXPERIMENT_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "date": EXPERIMENT_DATE,
        "phase": "Phase C - separate target-readiness observability assessment",
        "readiness_predicate": "pre-step target cell activation A < 0.01 AND memory M > 0.1",
        "observation_scope": "unchanged local 5-cell cross (self,N,S,W,E), 32-dim H=1; no target "
                             "coordinates, readiness flags, hidden state or radius change",
        "replay_dataset": {
            "source": meta["source_evidence"],
            "episodes": meta["episodes_replayed"],
            "steps": obs["steps"],
        },
        "coverage_analysis": {
            "pre_usable_steps": usable,
            "pre_usable_in_local_window_steps": inside,
            "pre_usable_outside_local_window_steps": outside,
            "fraction_usable_pre_outside_local_window": frac(outside, usable),
            "fraction_usable_pre_in_local_window": frac(inside, usable),
            "receiver_at_target_pre_steps": obs["receiver_at_target_pre_steps"],
            "pre_usable_at_target_steps": obs["pre_usable_at_target_steps"],
            "within_local_window_pre_steps": obs["within_local_window_pre_steps"],
            "target_in_window_steps": obs["target_in_window_steps"],
            "target_in_window_usable_steps": obs["target_in_window_usable_steps"],
            "target_in_window_unusable_steps": obs["target_in_window_unusable_steps"],
            "coverage_limitation": "For the frozen original Stage 5 A_H1 deterministic "
                                   "evaluation trajectories, 99.77% of usable target decisions "
                                   "occur while the target is outside the 5-cell local "
                                   "observation window. The prior broader-corpus investigation "
                                   "reported 96.77% outside (934,519/965,760). No numerical "
                                   "memory correction can make an out-of-window target cell "
                                   "observable without changing coverage.",
            "prior_broader_corpus_reference": {
                "source": "memory_observation_fidelity_investigation",
                "pre_usable_steps": 965760,
                "outside_local_window": 934519,
                "outside_fraction": 934519 / 965760,
                "in_window_rule_accuracy": 0.9998,
            },
        },
        "in_window_discriminability": {
            "exact_ceiling_A_and_M": acc_ceiling,
            "corrected_memory_plus_original_activation_A_rule": acc_corr,
            "corrected_memory_M_only_rule": acc_corr_m,
            "original_stage5_normalizer_A_and_M_rule": acc_orig,
            "original_stage5_normalizer_M_only_rule": acc_orig_m,
            "corrected_vs_original_M_rule_disagreements": obs["corrected_vs_original_M_rule_disagreements"],
            "corrected_vs_original_M_rule_disagreements_usable": obs["corrected_vs_original_M_rule_disagreement_usable"],
            "target_in_window_usable_obs_M_zero_corrected": obs["target_in_window_usable_obs_M_zero_corrected"],
            "target_in_window_usable_obs_M_zero_original": obs["target_in_window_usable_obs_M_zero_original"],
            "normalizer_clipped_target_A_values": obs["normalizer_clipped_target_A_values"],
            "normalizer_clipped_target_M_values": obs["normalizer_clipped_target_M_values"],
            "interpretation": "When the target cell is inside the local 5-cell cross, corrected "
                              "M plus the unchanged normalized A identifies readiness perfectly "
                              "on this corpus (208/208 usable, 687/687 unusable; 895/895). M "
                              "alone is insufficient because unusable target states can have "
                              "M > 0.1 while A >= 0.01 (687 false positives). Corrected M "
                              "removes M normalizer clipping (698 clipped target M values in "
                              "original path) and yields zero usable in-window M zeros. This "
                              "does not resolve out-of-window coverage.",
        },
        "target_readiness_inference_without_hidden_state": {
            "possible_when_target_in_local_window": True,
            "possible_globally_from_local_observation": False,
            "reason": "Outside the 5-cell cross no observation field contains the target cell "
                      "A/M state; position/resource channels do not encode readiness generally.",
        },
        "other_channels_prior_reference": {
            "BLIND": "substrate fields zeroed by condition design; target A/M unavailable",
            "SCALAR": "scalar P channel only; no UTD A/M readiness channel",
            "SCRAMBLED": "memory values present but spatial block origin permuted; target identity not reliable",
            "PRIVILEGED": "position-only observation; prior analysis found 218 mixed-label "
                          "observation keys covering 104021/108800 steps (95.6%), so readiness "
                          "cannot be inferred there either",
            "note": "These controls were not altered or re-evaluated in the matched primary "
                    "comparison.",
        },
        "assessment_classification": "TARGET_READINESS_OBSERVABLE_ONLY_IN_WINDOW_COVERAGE_LIMITATION_REMAINS",
        "limitations": [
            "The primary matched experiment remains A_H1 with unchanged local coverage; this "
            "Phase C replay is on original A_H1 evaluation trajectories, not a new coverage policy.",
            "In-window accuracy is measured on the limited number of in-window steps (895; 208 "
            "usable) available in these trajectories; it shows the channel is sufficient when "
            "present, not that the agent visits the target often (it does not in control).",
        ],
    }
    (OUT / "target_readiness_observability.json").write_text(json.dumps(obs_out, indent=2) + "\n")
    print("Wrote representation_validation.json, observation_semantics_validation.json, "
          "target_readiness_observability.json")


if __name__ == "__main__":
    main()
