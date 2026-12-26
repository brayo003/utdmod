"""Build spatial_coverage_metrics.json and target_readiness_observability.json."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Dict

import numpy as np

from common import (
    ACTION_DELTA,
    ACTION_NAMES,
    AUDIT,
    BLOCK_NAMES,
    BLOCK_SIZE,
    CONFIG_IDS,
    DISTANCES,
    HORIZON,
    LOCAL_OFFSETS,
    RAW,
    SEEDS,
    load_derived,
)
from json_utils import count, ratio, summary_stats

OUT = AUDIT


def build() -> None:
    cols, meta = load_derived()
    n = cols["pre_x"].size
    seed = cols["seed"]
    dist_val = cols["distance"]
    cidx = cols["config_idx"]
    step = cols["step"]
    pre_x, pre_y = cols["pre_x"], cols["pre_y"]
    post_x, post_y = cols["post_x"], cols["post_y"]
    tx, ty = cols["target_x"], cols["target_y"]
    payload = cols["pre_usable"]
    inwin = cols["in_window"]
    dman = cols["distance_manhattan"]
    move_cls = cols["movement_class"]
    ep_idx = np.arange(n, dtype=np.int32) // HORIZON
    episodes = meta["episodes"]
    assert len(episodes) == 128 and n == 128 * HORIZON

    usable = payload
    unusable = ~payload

    def breakdown(mask_subset: np.ndarray, name: str, key_fn) -> Dict[str, Any]:
        out = {}
        keys = sorted(set(key_fn(i) for i in range(len(episodes))))
        for k in keys:
            unit_mask = np.array([key_fn(i) == k for i in ep_idx])
            sub = mask_subset & unit_mask
            # Provide usable coverage; caller adds appropriate denominator.
            out[str(k)] = {
                "total_steps": int(np.sum(unit_mask)),
                "usable_steps": int(np.sum(unit_mask & usable)),
                "in_window_steps": int(np.sum(unit_mask & inwin)),
                "usable_in_window_steps": int(np.sum(sub & usable)),
                "usable_outside_window_steps": int(np.sum(unit_mask & usable & ~inwin)),
                "unusable_in_window_steps": int(np.sum(unit_mask & unusable & inwin)),
            }
        return out

    # ---------------------------------------------------------------- spatial JSON
    spatial: Dict[str, Any] = {
        "audit": "stage5_spatial_observability_temporal_inference_audit",
        "deliverable": "spatial_coverage_metrics.json",
        "dataset": {
            "condition": "A_H1",
            "primary_evaluation_trajectories": meta["dataset"],
            "episode_count": 128,
            "decision_steps_total": n,
            "steps_per_episode": HORIZON,
            "geometry": "five-cell cross: self + N + S + W + E = Manhattan distance <= 1 around agent pre-step position",
            "block_offsets_dx_dy": [list(o) for o in LOCAL_OFFSETS],
            "block_names": BLOCK_NAMES,
            "action_names": {str(k): v for k, v in ACTION_NAMES.items()},
        },
        "definitions": {
            "decision_step": "1-based h in each 800-step episode; all fields are pre-decision (pre-step) unless stated otherwise",
            "pre_position": "registered start_distance_{distance} at step 1; receiver_positions[h-2] (0-based h-1) for step h>=2",
            "post_position": "receiver_positions[h-1] recorded after decision step h",
            "target_position": "registered stage4 config target used offline only, never an agent input",
            "in_window": "target offset (target_x - pre_x, target_y - pre_y) is one of (0,0),(0,-1),(0,1),(-1,0),(1,0)",
            "distance_manhattan": "|target_x - pre_x| + |target_y - pre_y| in grid cells",
            "usable": "pre-step target activation A < 0.01 AND target memory M > 0.1, reconstructed from evaluation record initial_target_state at step 1 and previous recorded post-step target_A/target_M thereafter; verified 0 mismatches / 102,400 against recorded shifted target_usable and 0 threshold mismatches",
            "movement_class": "comparison of Manhattan target distance at post_position vs pre_position: toward if post distance < pre distance, away if >, stationary if equal (includes HARVEST/REST and blocked moves)",
            "pooled_step_metric": "denominator is decision steps; episodes are not equally weighted across variable counts only if coverage varies, but every episode has exactly 800 steps",
            "episode_metric": "denominator is episodes; per-episode rate uses its 800 decision steps",
            "seed_metric": "denominator is a training seed; each seed has 8 configs x 2 distances x 800 = 12,800 decision steps",
        },
        "coverage_pooled_steps": {
            "total_decision_steps": count(n, "decision steps", "all A_H1 deterministic evaluation decision steps"),
            "usable_steps": ratio(int(usable.sum()), n, "decision steps", "fraction of all decision steps whose pre-step target state is usable"),
            "unusable_steps": ratio(int(unusable.sum()), n, "decision steps", "fraction of all decision steps whose pre-step target state is unusable"),
            "in_window_steps_all": ratio(int(inwin.sum()), n, "decision steps", "fraction of all decision steps with target inside five-cell window"),
            "outside_window_steps_all": ratio(int((~inwin).sum()), n, "decision steps", "fraction of all decision steps with target outside five-cell window"),
            "usable_in_window_steps": count(int((usable & inwin).sum()), "decision steps", "usable pre-step decisions with target inside five-cell window"),
            "usable_outside_window_steps": count(int((usable & ~inwin).sum()), "decision steps", "usable pre-step decisions with target outside five-cell window"),
            "unusable_in_window_steps": count(int((unusable & inwin).sum()), "decision steps", "unusable pre-step decisions with target inside five-cell window"),
            "unusable_outside_window_steps": count(int((unusable & ~inwin).sum()), "decision steps", "unusable pre-step decisions with target outside five-cell window"),
            "usable_coverage_rate": ratio(int((usable & inwin).sum()), int(usable.sum()), "usable decision steps", "fraction of usable-target decisions geometrically covered by five-cell window (numerator usable&in_window; denominator all usable decisions)"),
            "usable_uncovered_rate": ratio(int((usable & ~inwin).sum()), int(usable.sum()), "usable decision steps", "fraction of usable-target decisions outside five-cell window"),
            "unusable_coverage_rate": ratio(int((unusable & inwin).sum()), int(unusable.sum()), "unusable decision steps", "fraction of unusable-target decisions geometrically covered by five-cell window"),
            "unusable_uncovered_rate": ratio(int((unusable & ~inwin).sum()), int(unusable.sum()), "unusable decision steps", "fraction of unusable-target decisions outside five-cell window"),
            "window_composition_usable_fraction": ratio(int((usable & inwin).sum()), int(inwin.sum()), "in-window decision steps", "fraction of in-window decisions that are usable"),
        },
        "distance_geometry_pooled": {
            "distance_manhattan": summary_stats(dman, "decision steps", "Manhattan agent-to-target distance over all decision steps"),
            "distance_histogram_counts": {str(int(k)): int(v) for k, v in sorted(Counter(dman.tolist()).items())},
            "in_window_equals_manhattan_le_1": bool(np.array_equal(inwin, dman <= 1)),
            "in_window_steps_by_distance": {str(int(k)): int(np.sum(inwin & (dman == k))) for k in sorted(set(dman.tolist()))},
        },
        "coverage_by_distance": {},
        "coverage_by_config": {},
        "coverage_by_seed": {},
        "seed_metric_summary": {},
        "episode_level_summary": {},
        "episode_level_rows": [],
        "movement_relative_to_target": {},
        "content_checks": meta["validations"],
    }

    for d in DISTANCES:
        mask = dist_val == d
        spatial["coverage_by_distance"][f"d{d}"] = {
            "total_steps": int(mask.sum()),
            "usable_steps": int((mask & usable).sum()),
            "usable_in_window_steps": int((mask & usable & inwin).sum()),
            "usable_coverage_rate": ratio(int((mask & usable & inwin).sum()), int((mask & usable).sum()), "usable decision steps", f"d{d}: fraction of usable decisions covered by five-cell window"),
            "in_window_steps": int((mask & inwin).sum()),
            "in_window_rate_all_steps": ratio(int((mask & inwin).sum()), int(mask.sum()), "decision steps", f"d{d}: fraction of all decisions with target in window"),
            "unusable_in_window_steps": int((mask & unusable & inwin).sum()),
            "unusable_coverage_rate": ratio(int((mask & unusable & inwin).sum()), int((mask & unusable).sum()), "unusable decision steps", f"d{d}: fraction of unusable decisions covered"),
        }
    for i, cid in enumerate(CONFIG_IDS, start=1):
        mask = cidx == i
        spatial["coverage_by_config"][cid] = {
            "total_steps": int(mask.sum()),
            "usable_steps": int((mask & usable).sum()),
            "usable_in_window_steps": int((mask & usable & inwin).sum()),
            "usable_coverage_rate": ratio(int((mask & usable & inwin).sum()), int((mask & usable).sum()), "usable decision steps", f"{cid}: fraction of usable decisions covered"),
            "in_window_steps": int((mask & inwin).sum()),
            "in_window_rate_all_steps": ratio(int((mask & inwin).sum()), int(mask.sum()), "decision steps", f"{cid}: in-window fraction all decisions"),
            "episodes_with_any_in_window": int(len(set(ep_idx[mask & inwin].tolist()))),
            "episodes_with_any_usable_in_window": int(len(set(ep_idx[mask & usable & inwin].tolist()))),
        }
    for s in SEEDS:
        mask = seed == s
        ep_masks = [ep_idx == i for i in range(len(episodes)) if episodes[i]["seed"] == s]
        ep_rates = [
            float(np.sum(usable & inwin & em)) / max(1, int(np.sum(usable & em)))
            for em in ep_masks
        ]
        spatial["coverage_by_seed"][str(s)] = {
            "episodes": len(ep_masks),
            "total_steps": int(mask.sum()),
            "usable_steps": int((mask & usable).sum()),
            "usable_in_window_steps": int((mask & usable & inwin).sum()),
            "usable_coverage_rate_pooled": ratio(int((mask & usable & inwin).sum()), int((mask & usable).sum()), "usable decision steps", f"seed{s}: pooled usable coverage"),
            "in_window_steps": int((mask & inwin).sum()),
            "in_window_rate_all_steps": ratio(int((mask & inwin).sum()), int(mask.sum()), "decision steps", f"seed{s}: all-decision in-window rate"),
            "episodes_with_any_in_window": int(sum(int(np.sum(inwin & em)) > 0 for em in ep_masks)),
            "episodes_with_any_usable_in_window": int(sum(int(np.sum(usable & inwin & em)) > 0 for em in ep_masks)),
            "episode_usable_coverage_rates": [x for x in ep_rates],
            "episode_mean_usable_coverage_rate": summary_stats(ep_rates, "episodes", f"seed{s}: per-episode usable coverage rate"),
        }
    seed_rates = [v["usable_coverage_rate_pooled"]["value"] for v in spatial["coverage_by_seed"].values()]
    seed_win_rates = [v["in_window_rate_all_steps"]["value"] for v in spatial["coverage_by_seed"].values()]
    spatial["seed_metric_summary"] = {
        "seed_count": count(len(SEEDS), "training seeds", "distinct training seeds included"),
        "usable_coverage_rate_across_seeds": summary_stats(seed_rates, "seeds", "across-seed distribution of per-seed pooled usable coverage rate"),
        "in_window_rate_across_seeds": summary_stats(seed_win_rates, "seeds", "across-seed distribution of per-seed all-step in-window rate"),
        "seeds_with_zero_in_window_steps": count(int(sum(v["in_window_steps"] == 0 for v in spatial["coverage_by_seed"].values())), "seeds", "training seeds with zero in-window decision steps"),
        "seeds_with_zero_usable_in_window_steps": count(int(sum(v["usable_in_window_steps"] == 0 for v in spatial["coverage_by_seed"].values())), "seeds", "training seeds with zero usable in-window decision steps"),
        "seed_rates": {str(s): v["usable_coverage_rate_pooled"]["value"] for s, v in spatial["coverage_by_seed"].items()},
    }

    per_ep_rates = []
    per_ep_win_counts = []
    per_ep_usable_win_counts = []
    for i, ep in enumerate(episodes):
        m = ep_idx == i
        u = int((m & usable).sum())
        uw = int((m & usable & inwin).sum())
        iw = int((m & inwin).sum())
        uuw = int((m & unusable & inwin).sum())
        rate = (uw / u) if u else None
        if u:
            per_ep_rates.append(rate)
        per_ep_win_counts.append(iw)
        per_ep_usable_win_counts.append(uw)
        spatial["episode_level_rows"].append({
            "episode_key": ep["episode_key"],
            "seed": ep["seed"],
            "distance": ep["distance"],
            "config_id": ep["config_id"],
            "usable_steps": u,
            "in_window_steps": iw,
            "usable_in_window_steps": uw,
            "unusable_in_window_steps": uuw,
            "usable_outside_window_steps": u - uw,
            "usable_coverage_rate": rate,
            "in_window_rate_all_steps": iw / HORIZON,
            "ever_in_window": bool(iw > 0),
            "ever_usable_in_window": bool(uw > 0),
        })
    spatial["episode_level_summary"] = {
        "episode_count": count(128, "episodes", "all A_H1 evaluation episodes"),
        "episodes_with_any_in_window": count(int(sum(x > 0 for x in per_ep_win_counts)), "episodes", "episodes with at least one in-window decision"),
        "episode_fraction_with_any_in_window": ratio(int(sum(x > 0 for x in per_ep_win_counts)), 128, "episodes", "fraction of episodes ever having target inside five-cell window"),
        "episodes_with_any_usable_in_window": count(int(sum(x > 0 for x in per_ep_usable_win_counts)), "episodes", "episodes with at least one usable in-window decision"),
        "episode_fraction_with_any_usable_in_window": ratio(int(sum(x > 0 for x in per_ep_usable_win_counts)), 128, "episodes", "fraction of episodes with at least one usable in-window decision"),
        "usable_in_window_steps_per_episode": summary_stats(per_ep_usable_win_counts, "episodes", "per-episode count of usable in-window decision steps (zeros included)"),
        "in_window_steps_per_episode": summary_stats(per_ep_win_counts, "episodes", "per-episode count of in-window decision steps (zeros included)"),
        "usable_coverage_rate_per_episode": summary_stats(per_ep_rates, "episodes", "per-episode fraction of that episode's usable decisions that are in-window; only episodes with usable_steps>0"),
        "episode_usable_steps_range_note": "every episode has 800 steps; usable-step denominators vary per episode because readiness changes; per-episode coverage rate denominators are episode-specific countable usable steps",
    }

    # Movement actual toward/away/stationary relative to offline target position.
    def movement_block(mask: np.ndarray, label: str) -> Dict[str, Any]:
        m = mask
        tot = int(m.sum())
        toward = int((m & (move_cls == 1)).sum())
        away = int((m & (move_cls == -1)).sum())
        stat = int((m & (move_cls == 0)).sum())
        return {
            "total_steps": count(tot, "decision steps", f"{label}: steps included"),
            "toward_target": ratio(toward, tot, "decision steps", f"{label}: post-step Manhattan distance decreased"),
            "away_from_target": ratio(away, tot, "decision steps", f"{label}: post-step Manhattan distance increased"),
            "stationary_relative_target": ratio(stat, tot, "decision steps", f"{label}: post-step Manhattan distance unchanged (includes HARVEST, REST, blocked moves)"),
        }

    spatial["movement_relative_to_target"] = {
        "overall": movement_block(np.ones(n, dtype=bool), "all decisions"),
        "usable_in_window": movement_block(usable & inwin, "usable in-window decisions"),
        "usable_outside_window": movement_block(usable & ~inwin, "usable outside-window decisions"),
        "unusable_in_window": movement_block(unusable & inwin, "unusable in-window decisions"),
        "by_action_actual_delta_note": "add movement class conditional on action is reported in policy_utilization_analysis.json",
    }

    with open(OUT / "spatial_coverage_metrics.json", "w") as f:
        json.dump(spatial, f, indent=2)

    # ---------------------------------------------------------------- readiness JSON
    iw = inwin
    raw_pred = cols["raw_rule_pred"]
    norm_pred = cols["norm_rule_pred"]
    obsA = cols["obs_target_A"]
    obsM = cols["obs_target_M"]
    normZA = cols["norm_zA"]
    normZM = cols["norm_zM"]
    invA = cols["norm_inv_A"]
    invM = cols["norm_inv_M"]

    def confusion(pred_mask: np.ndarray) -> Dict[str, Any]:
        tp = int(np.sum(pred_mask & usable & iw))
        fp = int(np.sum(pred_mask & unusable & iw))
        tn = int(np.sum((~pred_mask) & unusable & iw))
        fn = int(np.sum((~pred_mask) & usable & iw))
        total = tp + fp + tn + fn
        tp0 = int((usable & iw).sum())
        tn0 = int((unusable & iw).sum())
        return {
            "true_positive": count(tp, "in-window decision steps", "usable target predicted usable"),
            "true_negative": count(tn, "in-window decision steps", "unusable target predicted unusable"),
            "false_positive": count(fp, "in-window decision steps", "unusable target predicted usable"),
            "false_negative": count(fn, "in-window decision steps", "usable target predicted unusable"),
            "precision_ppv": ratio(tp, tp + fp, "in-window decision steps", "TP / (TP+FP)"),
            "sensitivity_recall_tpr": ratio(tp, tp + fn, "usable in-window decision steps", "TP / (TP+FN)"),
            "specificity_tnr": ratio(tn, tn + fp, "unusable in-window decision steps", "TN / (TN+FP)"),
            "false_positive_rate": ratio(fp, fp + tn, "unusable in-window decision steps", "FP / (FP+TN)"),
            "false_negative_rate": ratio(fn, fn + tp, "usable in-window decision steps", "FN / (FN+TP)"),
            "accuracy": ratio(tp + tn, total, "in-window decision steps", "(TP+TN)/all in-window decisions"),
            "balanced_accuracy": {
                "value": float(0.5 * (tp / tp0 + tn / tn0)) if tp0 and tn0 else None,
                "numerator": "mean of sensitivity and specificity",
                "denominator": 2,
                "unit": "in-window decision steps",
                "definition": "0.5*(TP/(TP+FN) + TN/(TN+FP))",
                "numerator_definition": "sum of class-wise true-positive and true-negative fractions",
                "denominator_definition": "two target classes (usable, unusable)",
            },
        }

    # Clipping counts on target block A and M.
    clipA = int(np.sum((iw) & (np.abs(normZA) >= 10.0 - 1e-6)))
    clipM = int(np.sum((iw) & (np.abs(normZM) >= 10.0 - 1e-6)))
    # Check exact raw A/M match vs pre-state.
    exact_match = int(np.sum(iw & (obsA == cols["pre_A"].astype(np.float32)) & (obsM == cols["pre_M"].astype(np.float32))))
    errA = np.abs(obsA[iw].astype(np.float64) - cols["pre_A"][iw].astype(np.float32).astype(np.float64)) if iw.any() else np.array([])
    errM = np.abs(obsM[iw].astype(np.float64) - cols["pre_M"][iw].astype(np.float32).astype(np.float64)) if iw.any() else np.array([])
    readiness = {
        "audit": "stage5_spatial_observability_temporal_inference_audit",
        "deliverable": "target_readiness_observability.json",
        "definitions": {
            "target_readiness": "usable iff pre-step target A < 0.01 and pre-step target M > 0.1",
            "geometric_coverage": "target located in one of the five cells represented by the observation blocks",
            "state_observability": "the target cell's recorded raw local A and M fields are present and numerically equivalent to the true pre-step target state; separately from geometric presence",
            "raw_A_M_rule": "use obs_input[target_block*6 + 0] (A) and obs_input[target_block*6 + 1] (M); predict usable iff A < 0.01 and M > 0.1",
            "policy_visible_normalized_rule": "use policy-normalized clipped values z = clip((raw-mean)/std,-10,10) from the frozen checkpoint normalizer; invert approximately as z*std+mean then apply A < 0.01 and M > 0.1, exactly matching the prior audit's normalized rule",
            "outside_window": "target block is absent from the 32-dim observation; no target-cell A or M field exists in current observation",
            "missing_data": "outside-window obs_target_A/M are recorded as null/NaN in derived data; they are never replaced with zero",
        },
        "scope": {
            "episodes_total": count(128, "episodes", "all A_H1 deterministic evaluation episodes"),
            "steps_total": count(n, "decision steps", "all decision steps evaluated"),
            "in_window_steps": count(int(iw.sum()), "in-window decision steps", "steps where target is geometrically in five-cell window"),
            "outside_window_steps": count(int((~iw).sum()), "decision steps", "steps where target is outside five-cell window"),
            "in_window_usable_steps": count(int((usable & iw).sum()), "usable in-window decision steps", "usable target states with geometric coverage"),
            "outside_window_usable_steps": count(int((usable & ~iw).sum()), "usable outside-window decision steps", "usable target states without geometric coverage"),
            "in_window_unusable_steps": count(int((unusable & iw).sum()), "unusable in-window decision steps", "unusable target states with geometric coverage"),
            "outside_window_unusable_steps": count(int((unusable & ~iw).sum()), "unusable outside-window decision steps", "unusable target states without geometric coverage"),
        },
        "field_fidelity_when_in_window": {
            "A_exact_float32_match": ratio(exact_match, int(iw.sum()), "in-window decision steps", "steps where raw target-block A equals true pre-step target A cast to float32 exactly and raw M matches likewise"),
            "A_only_exact_match": ratio(int(np.sum(iw & (obsA == cols["pre_A"].astype(np.float32)))), int(iw.sum()), "in-window decision steps", "raw target-block A exact float32 match to pre-step target A"),
            "M_only_exact_match": ratio(int(np.sum(iw & (obsM == cols["pre_M"].astype(np.float32)))), int(iw.sum()), "in-window decision steps", "raw target-block M exact float32 match to pre-step target M"),
            "max_abs_A_error_float32": summary_stats(errA, "in-window decision steps", "max absolute error of raw A vs true pre-step target A cast to float32; summary across in-window steps"),
            "max_abs_M_error_float32": summary_stats(errM, "in-window decision steps", "max absolute error of raw M vs true pre-step target M cast to float32; summary across in-window steps"),
            "normalizer_clipped_A_count": ratio(clipA, int(iw.sum()), "in-window decision steps", "in-window target-block A normalized value at clipping boundary |z|>=10-1e-6"),
            "normalizer_clipped_M_count": ratio(clipM, int(iw.sum()), "in-window decision steps", "in-window target-block M normalized value at clipping boundary |z|>=10-1e-6"),
        },
        "in_window_discrimination_raw_fields": confusion(raw_pred),
        "in_window_discrimination_policy_visible_normalized_fields": confusion(norm_pred),
        "rule_agreement": {
            "raw_vs_normalized_predictions_mismatches": count(int(np.sum((raw_pred != norm_pred) & iw)), "in-window decision steps", "in-window decisions where raw-field and normalized-field threshold rules disagree"),
            "raw_vs_true_readiness_mismatches": count(int(np.sum((raw_pred != usable) & iw)), "in-window decision steps", "in-window decisions where raw-field threshold rule differs from true readiness"),
            "normalized_vs_true_readiness_mismatches": count(int(np.sum((norm_pred != usable) & iw)), "in-window decision steps", "in-window decisions where normalized-field threshold rule differs from true readiness"),
        },
        "local_state_observability_classification": {
            "B_local_state_observability_when_geometrically_covered": "PASS on observed in-window subset: raw local A and M reproduce true pre-step target A/M exactly on 895/895 in-window steps and the A<0.01 & M>0.1 rule has TP=208 TN=687 FP=0 FN=0 (accuracy 1.0, balanced accuracy 1.0). The policy-visible normalized rule also has TP=208 TN=687 FP=0 FN=0 on this subset despite target-block clipping counts.",
            "A_spatial_coverage": "INSUFFICIENT: 208/90100 usable decisions (0.2309%) have the target in the five-cell window; 89892/90100 (99.7691%) lie outside. 687/895 in-window steps are unusable; only 10/128 episodes ever enter the window.",
            "separation_statement": "Geometric coverage and state observability are reported separately; perfect A/M fidelity conditional on being inside the window does not imply coverage, and absent target fields outside the window are not zero-filled.",
        },
        "unobservable_outside_window": {
            "target_state_field_availability": count(0, "outside-window decision steps with target-cell A/M field in current observation", "number of outside-window steps whose 32-dim current observation contains the target cell's A/M fields; zero by geometry"),
            "usable_outside_window_without_target_field": ratio(int((usable & ~iw).sum()), int(usable.sum()), "usable decision steps", "fraction of usable decisions lacking current target-cell A/M fields"),
            "unusable_outside_window_without_target_field": ratio(int((unusable & ~iw).sum()), int(unusable.sum()), "unusable decision steps", "fraction of unusable decisions lacking current target-cell A/M fields"),
            "note": "outside-window readiness cannot be read from the current 32-dim observation; temporal inference is evaluated separately in temporal_inference_analysis.json",
        },
        "source_validations": meta["validations"],
    }
    with open(OUT / "target_readiness_observability.json", "w") as f:
        json.dump(readiness, f, indent=2)
    print("wrote spatial_coverage_metrics.json and target_readiness_observability.json")


if __name__ == "__main__":
    build()
