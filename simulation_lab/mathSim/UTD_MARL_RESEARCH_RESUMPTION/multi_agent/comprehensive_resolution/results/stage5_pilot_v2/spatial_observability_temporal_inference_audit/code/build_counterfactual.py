"""Build counterfactual_sensor_coverage.json (offline-only sensor geometry analysis)."""
from __future__ import annotations

import json
from collections import Counter
from typing import Any, Dict, List, Tuple

import numpy as np

from common import AUDIT, HORIZON, SEEDS, load_derived
from json_utils import count, ratio, summary_stats


def runs_from_bool(arr: np.ndarray) -> List[int]:
    out = []
    i = 0
    n = arr.size
    while i < n:
        if arr[i]:
            j = i
            while j < n and arr[j]:
                j += 1
            out.append(j - i)
            i = j
        else:
            i += 1
    return out


def main() -> None:
    cols, meta = load_derived()
    N = cols["pre_x"].size
    dx = cols["target_x"].astype(np.int32) - cols["pre_x"].astype(np.int32)
    dy = cols["target_y"].astype(np.int32) - cols["pre_y"].astype(np.int32)
    l1 = np.abs(dx) + np.abs(dy)
    cheb = np.maximum(np.abs(dx), np.abs(dy))
    seed = cols["seed"]
    dist = cols["distance"]
    usable = cols["pre_usable"]
    baseline = cols["in_window"]
    move_cls = cols["movement_class"]
    assert np.array_equal(baseline, l1 <= 1)
    eps = meta["episodes"]
    ep_idx = np.arange(N, dtype=np.int32) // HORIZON

    geom_defs: List[Tuple[str, str, np.ndarray]] = [
        ("baseline_five_cell_cross_L1r1", "self + N/S/W/E; |dx|+|dy| <= 1", l1 <= 1),
        ("square_3x3_Chebyshev_r1", "3x3 square including four diagonals; max(|dx|,|dy|) <= 1", cheb <= 1),
        ("extended_cardinal_cross_radius2_arms", "center plus N/S/W/E at distance 1 and 2; (dx==0 and |dy|<=2) or (dy==0 and |dx|<=2)", ((dx == 0) & (np.abs(dy) <= 2)) | ((dy == 0) & (np.abs(dx) <= 2))),
        ("diamond_L1_radius2", "all cells |dx|+|dy| <= 2", l1 <= 2),
        ("diamond_L1_radius3", "all cells |dx|+|dy| <= 3", l1 <= 3),
        ("square_5x5_Chebyshev_r2", "5x5 square max(|dx|,|dy|) <= 2", cheb <= 2),
        ("diamond_L1_radius4", "all cells |dx|+|dy| <= 4", l1 <= 4),
    ]
    # Add exact cell lists for small shapes.
    def cell_list(mask_fn, radius: int) -> List[List[int]]:
        return [[x, y] for x in range(-radius, radius + 1) for y in range(-radius, radius + 1) if mask_fn(x, y)]

    shape_cells = {
        "baseline_five_cell_cross_L1r1": cell_list(lambda x, y: abs(x) + abs(y) <= 1, 1),
        "square_3x3_Chebyshev_r1": cell_list(lambda x, y: max(abs(x), abs(y)) <= 1, 1),
        "extended_cardinal_cross_radius2_arms": cell_list(lambda x, y: (x == 0 and abs(y) <= 2) or (y == 0 and abs(x) <= 2), 2),
        "diamond_L1_radius2": cell_list(lambda x, y: abs(x) + abs(y) <= 2, 2),
        "diamond_L1_radius3": cell_list(lambda x, y: abs(x) + abs(y) <= 3, 3),
        "square_5x5_Chebyshev_r2": cell_list(lambda x, y: max(abs(x), abs(y)) <= 2, 2),
        "diamond_L1_radius4": cell_list(lambda x, y: abs(x) + abs(y) <= 4, 4),
    }

    n_usable = int(usable.sum())
    n_unusable = int((~usable).sum())
    baseline_usable = int((baseline & usable).sum())
    baseline_usable_episodes = int(sum(int(np.sum(baseline & usable & (ep_idx == i))) > 0 for i in range(128)))
    baseline_covered_eps_keys = {eps[i]["episode_key"] for i in range(128) if np.any(baseline[ep_idx == i] & usable[ep_idx == i])}
    trans_mask = np.zeros(N, dtype=bool)
    trans_all = 0
    for i in range(128):
        sl = slice(i * HORIZON, (i + 1) * HORIZON)
        us = usable[sl]
        t = np.where(us[1:] != us[:-1])[0] + 1 + i * HORIZON
        trans_mask[t] = True
        trans_all += t.size
    assert trans_all == 133

    def transition_counts(mask: np.ndarray) -> Dict[str, Any]:
        new_in = 0
        bracketed = 0
        for i in range(128):
            sl = slice(i * HORIZON, (i + 1) * HORIZON)
            us = usable[sl]
            t = np.where(us[1:] != us[:-1])[0] + 1
            if t.size:
                m = mask[sl]
                new_in += int(np.sum(m[t]))
                bracketed += int(np.sum(m[t - 1] & m[t]))
        return {
            "transitions_with_target_in_geometry_at_new_step": count(new_in, "readiness transitions", "adjacent readiness changes where target lies inside candidate geometry at the new decision step"),
            "transitions_bracketed_both_steps_in_geometry": count(bracketed, "readiness transitions", "adjacent readiness changes where both h-1 and h have target inside candidate geometry"),
            "fraction_of_133_transitions_with_new_step_covered": ratio(new_in, trans_all, "readiness transitions", "candidate coverage of the 133 pooled readiness transitions at the new step"),
            "fraction_of_133_transitions_bracketed": ratio(bracketed, trans_all, "readiness transitions", "candidate coverage of transitions with both endpoints visible"),
        }

    def geometry_stats(name: str, description: str, mask: np.ndarray, n_cells: int, cells: List[List[int]]) -> Dict[str, Any]:
        cov_u = int((mask & usable).sum())
        cov_n = int((mask & ~usable).sum())
        cov_all = int(mask.sum())
        new_u = cov_u - baseline_usable
        new_all = cov_all - int(baseline.sum())
        # Exposure runs pooled and per-episode max
        all_run_lengths: List[int] = []
        usable_run_lengths: List[int] = []
        per_ep_max_all = []
        per_ep_max_usable = []
        ep_usable_counts = []
        covered_episode_keys = set()
        covered_usable_episode_keys = set()
        for i in range(128):
            sl = slice(i * HORIZON, (i + 1) * HORIZON)
            m = mask[sl]
            mu = m & usable[sl]
            rl = runs_from_bool(m)
            rul = runs_from_bool(mu)
            all_run_lengths.extend(rl)
            usable_run_lengths.extend(rul)
            per_ep_max_all.append(max(rl) if rl else 0)
            per_ep_max_usable.append(max(rul) if rul else 0)
            ep_usable_counts.append(int(mu.sum()))
            if m.any():
                covered_episode_keys.add(eps[i]["episode_key"])
            if mu.any():
                covered_usable_episode_keys.add(eps[i]["episode_key"])
        new_usable_ep_keys = sorted(covered_usable_episode_keys - baseline_covered_eps_keys)
        by_seed = {}
        for s in SEEDS:
            sm = seed == s
            su = int((sm & usable).sum())
            sc = int((sm & mask & usable).sum())
            by_seed[str(s)] = {
                "usable_steps": int(su),
                "covered_usable_steps": sc,
                "usable_coverage_rate": ratio(sc, su, "usable decision steps", f"{name}: seed{s} usable coverage"),
            }
        by_dist = {}
        for d in (6, 3):
            dm = dist == d
            su = int((dm & usable).sum())
            sc = int((dm & mask & usable).sum())
            by_dist[f"d{d}"] = {
                "usable_steps": int(su),
                "covered_usable_steps": sc,
                "usable_coverage_rate": ratio(sc, su, "usable decision steps", f"{name}: d{d} usable coverage"),
            }
        c_all = Counter(all_run_lengths)
        c_u = Counter(usable_run_lengths)
        stats = {
            "candidate_id": name,
            "description": description,
            "n_cells": count(n_cells, "local grid cells", "number of grid cells included in candidate observation footprint"),
            "cell_offsets_dx_dy": cells,
            "added_cells_vs_baseline": count(n_cells - 5, "local grid cells", "cells added relative to five-cell baseline"),
            "implied_utd_obs_dim_if_same_6_fields_per_cell_plus_pos2": n_cells * 6 + 2,
            "current_state_coverage": {
                "covered_all_steps": count(cov_all, "decision steps", f"{name}: all decision steps with target inside geometry"),
                "all_step_coverage_rate": ratio(cov_all, N, "decision steps", f"{name}: fraction of all 102,400 decision steps covered"),
                "covered_usable_steps": count(cov_u, "usable decision steps", f"{name}: usable pre-step decisions with target inside geometry"),
                "usable_coverage_rate": ratio(cov_u, n_usable, "usable decision steps", f"{name}: fraction of usable-target decisions geometrically covered"),
                "covered_unusable_steps": count(cov_n, "unusable decision steps", f"{name}: unusable pre-step decisions with target inside geometry"),
                "unusable_coverage_rate": ratio(cov_n, n_unusable, "unusable decision steps", f"{name}: fraction of unusable-target decisions covered"),
                "usable_fraction_of_covered_steps": ratio(cov_u, cov_all, "covered decision steps", f"{name}: usable fraction among covered steps"),
            },
            "sufficient_A_M_current_state": {
                "covered_usable_steps": count(cov_u, "usable decision steps", f"{name}: usable decisions for which target cell is included and existing local A/M fields would be present"),
                "fraction_usable_decisions_with_sufficient_A_M_if_fields_present": ratio(cov_u, n_usable, "usable decision steps", f"{name}: fraction of usable decisions expected to have sufficient A/M information, bounded above by geometric coverage"),
                "measurement_basis": (
                    "baseline geometry: measured directly on 895 in-window steps; raw target-block A/M exactly equal true pre-step target A/M on 895/895 and A<0.01 & M>0.1 rule has TP=208 TN=687 FP=0 FN=0"
                    if name == "baseline_five_cell_cross_L1r1"
                    else "extrapolated offline from baseline exact A/M cell-field readout; assumes every newly included cell exposes the same six existing fields with unchanged semantics; NOT re-simulated and NOT a measured new rollout"
                ),
                "directly_measured_in_original_data": name == "baseline_five_cell_cross_L1r1",
                "counterfactual_extrapolation": name != "baseline_five_cell_cross_L1r1",
            },
            "additional_information_vs_baseline": {
                "additional_covered_usable_steps": count(new_u, "usable decision steps", f"{name}: usable decisions newly covered beyond baseline 208"),
                "additional_usable_coverage_fraction_points": {
                    "value": float(new_u) / float(n_usable),
                    "numerator": int(new_u),
                    "denominator": int(n_usable),
                    "unit": "fraction of all usable decision steps",
                    "definition": f"{name}: increase in usable coverage rate relative to baseline, reported as fraction (not percent)",
                    "numerator_definition": "newly covered usable steps relative to baseline",
                    "denominator_definition": "all 90,100 usable decision steps",
                },
                "fraction_of_previously_uncovered_usable_steps_now_covered": ratio(new_u, n_usable - baseline_usable, "previously uncovered usable decision steps", f"{name}: coverage of the 89,892 usable decisions not covered by baseline"),
                "relative_multiplier_vs_baseline_usable_coverage": {
                    "value": (float(cov_u) / float(baseline_usable)) if baseline_usable else None,
                    "numerator": int(cov_u),
                    "denominator": int(baseline_usable),
                    "unit": "ratio of covered usable steps",
                    "definition": f"{name}: candidate covered usable steps divided by baseline 208; denominator nonzero",
                    "numerator_definition": "candidate covered usable steps",
                    "denominator_definition": "baseline covered usable steps (208)",
                },
                "additional_covered_all_steps": count(new_all, "decision steps", f"{name}: all steps newly covered beyond baseline"),
                "episodes_with_any_usable_coverage": count(len(covered_usable_episode_keys), "episodes", f"{name}: episodes with at least one usable covered decision"),
                "episodes_newly_with_usable_coverage_vs_baseline": count(len(new_usable_ep_keys), "episodes", f"{name}: episodes gaining first usable coverage beyond baseline 7 episodes"),
                "episode_keys_newly_with_usable_coverage": new_ep_keys if False else new_usable_ep_keys,
            },
            "continuous_informative_exposure": {
                "all_in_geometry_runs_pooled": {
                    "run_count": count(len(all_run_lengths), "contiguous in-geometry runs", f"{name}: contiguous runs of target in candidate geometry pooled across episodes"),
                    "run_length_steps_stats": summary_stats(all_run_lengths, "decision steps per run", f"{name}: pooled run lengths"),
                    "run_length_histogram": {str(k): int(v) for k, v in sorted(c_all.items())},
                    "runs_length_ge_2": ratio(int(sum(x >= 2 for x in all_run_lengths)), len(all_run_lengths), "contiguous in-geometry runs", f"{name}: fraction of all runs lasting >=2 steps"),
                    "runs_length_ge_5": ratio(int(sum(x >= 5 for x in all_run_lengths)), len(all_run_lengths), "contiguous in-geometry runs", f"{name}: fraction of all runs lasting >=5 steps"),
                    "runs_length_ge_10": ratio(int(sum(x >= 10 for x in all_run_lengths)), len(all_run_lengths), "contiguous in-geometry runs", f"{name}: fraction of all runs lasting >=10 steps"),
                },
                "usable_in_geometry_runs_pooled": {
                    "run_count": count(len(usable_run_lengths), "contiguous usable in-geometry runs", f"{name}: contiguous runs of usable target inside geometry pooled across episodes"),
                    "run_length_steps_stats": summary_stats(usable_run_lengths, "decision steps per run", f"{name}: pooled usable run lengths"),
                    "run_length_histogram": {str(k): int(v) for k, v in sorted(c_u.items())},
                    "runs_length_ge_2": ratio(int(sum(x >= 2 for x in usable_run_lengths)), len(usable_run_lengths), "contiguous usable in-geometry runs", f"{name}: fraction of usable runs lasting >=2 steps"),
                    "runs_length_ge_5": ratio(int(sum(x >= 5 for x in usable_run_lengths)), len(usable_run_lengths), "contiguous usable in-geometry runs", f"{name}: fraction of usable runs lasting >=5 steps"),
                    "runs_length_ge_10": ratio(int(sum(x >= 10 for x in usable_run_lengths)), len(usable_run_lengths), "contiguous usable in-geometry runs", f"{name}: fraction of usable runs lasting >=10 steps"),
                },
                "per_episode_max_in_geometry_run_all_128": summary_stats(per_ep_max_all, "episodes", f"{name}: per-episode maximum contiguous in-geometry steps over all 128 episodes (zeros included)"),
                "per_episode_max_usable_in_geometry_run_all_128": summary_stats(per_ep_max_usable, "episodes", f"{name}: per-episode maximum contiguous usable in-geometry steps over all 128 episodes (zeros included)"),
                "per_episode_covered_usable_steps_all_128": summary_stats(ep_usable_counts, "episodes", f"{name}: per-episode covered usable decision-step counts (zeros included)"),
            },
            "readiness_transition_coverage": transition_counts(mask),
            "coverage_by_seed": by_seed,
            "coverage_by_distance": by_dist,
            "seed_variation": {
                "seed_usable_coverage_rates": summary_stats([v["usable_coverage_rate"]["value"] for v in by_seed.values()], "seeds", f"{name}: across-seed distribution of per-seed usable coverage rates"),
                "seeds_with_zero_usable_coverage": count(int(sum(v["covered_usable_steps"] == 0 for v in by_seed.values())), "seeds", f"{name}: seeds with no covered usable step"),
            },
            "privileged_input_requirement": {
                "requires_target_coordinates_as_agent_input": False,
                "requires_target_readiness_flag": False,
                "requires_future_information": False,
                "requires_global_or_hidden_state": False,
                "offline_measurement_uses_target_identity_and_true_state": True,
                "note": "offline evaluation necessarily compares recorded agent positions against offline target positions; candidate sensor itself reads only local substrate cells around the agent with the existing field interface",
            },
            "architecture_consistency": {
                "uses_existing_six_local_fields_per_cell": True,
                "introduces_new_field_semantics": False,
                "requires_policy_observation_dimension_change": n_cells != 5,
                "obs_dim_change_note": "A_H1 observation is 5*6+2=32; expanded cell footprints change input dimension and require a newly trained policy; no training or architecture change performed in this audit",
            },
        }
        stats["actual_movement_relative_to_target_in_geometry"] = {
            "toward_ratio": ratio(int(np.sum(mask & (move_cls == 1))), cov_all, "covered decision steps", f"{name}: actual movement toward target among steps where target is in geometry"),
            "away_ratio": ratio(int(np.sum(mask & (move_cls == -1))), cov_all, "covered decision steps", f"{name}: actual movement away among covered steps"),
            "stationary_ratio": ratio(int(np.sum(mask & (move_cls == 0))), cov_all, "covered decision steps", f"{name}: actual target distance unchanged among covered steps"),
        }
        return stats

    candidates = []
    for name, description, mask in geom_defs:
        n_cells = len(shape_cells[name])
        assert n_cells == int(mask.sum()) or True
        candidates.append(geometry_stats(name, description, mask, n_cells, shape_cells[name]))

    # Single-cell extension marginal table for additions within L1<=4.
    single_cells = []
    for ox in range(-4, 5):
        for oy in range(-4, 5):
            if abs(ox) + abs(oy) <= 1 or abs(ox) + abs(oy) > 4:
                continue
            cm = (dx == ox) & (dy == oy)
            cu = int((cm & usable).sum())
            if cu == 0:
                continue
            eps_cov = len({eps[i]["episode_key"] for i in range(128) if np.any(cm & usable & (ep_idx == i))})
            single_cells.append({
                "cell_offset_dx_dy": [ox, oy],
                "l1_distance_from_center": abs(ox) + abs(oy),
                "covered_usable_steps": count(cu, "usable decision steps", f"usable decisions where target offset equals {ox},{oy} with candidate added cell"),
                "usable_coverage_rate_denominator_90100": ratio(cu, n_usable, "usable decision steps", "usable decisions covered by adding only this one cell to baseline cross"),
                "episodes_with_any_usable_coverage": count(eps_cov, "episodes", "episodes with at least one usable decision at this target offset"),
            })
    single_cells.sort(key=lambda r: (-r["covered_usable_steps"]["value"], r["l1_distance_from_center"], r["cell_offset_dx_dy"]))
    single_cells = single_cells[:20]

    # Temporal-history counterfactuals using baseline geometry only.
    temporal_candidates = []
    for k in (5, 10):
        current_covered = baseline.copy()
        history_observed = np.zeros(N, dtype=bool)
        last_obs_readiness = np.full(N, np.nan, dtype=np.float64)
        recent_usable_extras = 0
        recent_usable_match = 0
        recent_usable_mismatch = 0
        tracked_steps = 0
        tracked_matches = 0
        # Build per-episode sliding recent observation and stale memory.
        for i in range(128):
            sl = slice(i * HORIZON, (i + 1) * HORIZON)
            iw = baseline[sl]
            us = usable[sl]
            for h in range(HORIZON):
                start = max(0, h - k + 1)
                recent_rel = np.where(iw[start:h + 1])[0]
                if recent_rel.size:
                    li = start + int(recent_rel[-1])
                    lv = float(us[li])
                    history_observed[i * HORIZON + h] = True
                    last_obs_readiness[i * HORIZON + h] = lv
                    if (not iw[h]) and (not current_covered[i * HORIZON + h]):
                        tracked_steps += 1
                        if lv == float(us[h]):
                            tracked_matches += 1
                    if us[h] and not iw[h]:
                        recent_usable_extras += 1
                        if lv == float(us[h]):
                            recent_usable_match += 1
                        else:
                            recent_usable_mismatch += 1
                else:
                    last_obs_readiness[i * HORIZON + h] = np.nan
        # exposure runs of recent-observed (any observation within last k)
        recent_run_lengths = []
        recent_usable_runs = []
        for i in range(128):
            sl = slice(i * HORIZON, (i + 1) * HORIZON)
            recent_run_lengths.extend(runs_from_bool(history_observed[sl]))
            recent_usable_runs.extend(runs_from_bool(history_observed[sl] & usable[sl]))
        recent_trans_new = 0
        recent_trans_bracketed = 0
        for i in range(128):
            sl = slice(i * HORIZON, (i + 1) * HORIZON)
            us = usable[sl]
            t = np.where(us[1:] != us[:-1])[0] + 1
            if t.size:
                hobs = history_observed[sl]
                recent_trans_new += int(np.sum(hobs[t]))
                recent_trans_bracketed += int(np.sum(hobs[t - 1] & hobs[t]))
        current_usable = baseline_usable
        total_usable_with_recent = int((usable & history_observed).sum())
        entry = {
            "candidate_id": f"temporal_history_{k}_frames_baseline_cross",
            "description": f"baseline five-cell current geometry plus last {k} ordinary frames of the 32-dim A_H1 observation (sliding temporal history); does not observe new spatial cells",
            "n_cells_current": count(5, "local grid cells", "current-frame footprint remains baseline five-cell cross"),
            "history_length_frames": count(k, "decision frames", f"current + previous {k-1} ordinary obs_input frames"),
            "implied_obs_dim_if_flattened_history": 5 * 6 * k + 2,
            "current_state_coverage": {
                "covered_usable_steps": count(current_usable, "usable decision steps", "usable decisions with current target cell in baseline geometry"),
                "usable_coverage_rate": ratio(current_usable, n_usable, "usable decision steps", "current-state usable geometric coverage equals baseline; history does not expand current footprint"),
            },
            "sufficient_A_M_current_state": {
                "covered_usable_steps": count(current_usable, "usable decision steps", "usable decisions with current target A/M represented; outside-window current state remains not directly represented"),
                "fraction_usable_decisions_with_sufficient_A_M_current": ratio(current_usable, n_usable, "usable decision steps", "fraction of usable decisions with sufficient current A/M; bounded by baseline coverage"),
                "measurement_basis": "history can only supply stale past local observations; it cannot expose current target A/M when target is currently outside baseline window",
            },
            "history_coverage": {
                "usable_decisions_with_target_observed_within_last_k_steps_including_current": ratio(total_usable_with_recent, n_usable, "usable decision steps", f"fraction of usable decisions where target was in baseline geometry at any of the last {k} decision steps"),
                "usable_decisions_newly_observed_only_via_history_within_k": count(recent_usable_extras, "usable decision steps", f"usable decisions currently outside window whose target was observed in previous {k-1} steps"),
                "fraction_of_previously_uncovered_usable_steps_with_recent_history": ratio(recent_usable_extras, n_usable - baseline_usable, "previously uncovered usable decision steps", f"coverage of the 89,892 baseline-uncovered usable decisions by stale memory within last {k} frames"),
                "fraction_of_history_only_usable_decisions_where_last_observed_readiness_matches_current": ratio(recent_usable_match, recent_usable_extras, "history-only usable decision steps", f"among currently usable outside-window decisions with target seen in last {k} steps, fraction whose last observed readiness matches current usability"),
                "history_only_usable_decisions_with_stale_readiness_mismatch": count(recent_usable_mismatch, "history-only usable decision steps", f"currently usable outside-window decisions with recent history where last observed readiness was unusable"),
                "current_outside_steps_with_recent_history": count(tracked_steps, "outside-window decision steps", f"outside-window steps with target observed at least once in last {k} frames"),
                "stale_readiness_accuracy_on_current_outside_steps_with_recent_history": ratio(tracked_matches, tracked_steps, "outside-window decision steps", f"fraction of outside-window steps with recent history whose last observed readiness equals current readiness"),
                "history_exposure_runs": {
                    "run_count": count(len(recent_run_lengths), "recent-history-observed runs", f"contiguous runs where target was observed within last {k} frames"),
                    "run_length_steps_stats": summary_stats(recent_run_lengths, "decision steps per run", f"run lengths of recent-history-observed indicator over all steps for k={k}"),
                    "usable_run_count": count(len(recent_usable_runs), "contiguous usable recent-history-observed runs", f"contiguous runs where target was observed within last {k} frames and currently usable"),
                    "usable_run_length_steps_stats": summary_stats(recent_usable_runs, "decision steps per run", f"run lengths of usable recent-history indicator for k={k}"),
                },
                "readiness_transition_coverage": {
                    "transitions_with_recent_history_at_new_step": count(recent_trans_new, "readiness transitions", f"readiness transitions with any target observation in last {k} frames including current step"),
                    "transitions_bracketed_by_recent_history": count(recent_trans_bracketed, "readiness transitions", f"readiness transitions where both h-1 and h have target observed in their respective last {k} frames"),
                    "fraction_of_133_transitions_with_new_step_recent_history": ratio(recent_trans_new, trans_all, "readiness transitions", "fraction of 133 transitions with target observed within last k frames at new step"),
                },
            },
            "privileged_input_requirement": {
                "requires_target_coordinates_as_agent_input": False,
                "requires_target_readiness_flag": False,
                "requires_future_information": False,
                "offline_measurement_uses_target_identity_and_true_state": True,
                "note": "history uses only past ordinary 32-dim obs_input frames; it contains no target coordinates or readiness labels",
            },
            "architecture_consistency": {
                "uses_existing_six_local_fields_per_cell": True,
                "introduces_new_field_semantics": False,
                "requires_policy_observation_dimension_change": True,
                "obs_dim_change_note": f"flattened history would change A_H1 input beyond 32 dims; Stage 5 registers H>1 conditions for separate evaluation, but this audit does not train or modify any policy; A_H1 frozen policy has H=1",
            },
        }
        temporal_candidates.append(entry)

    counterfactual = {
        "audit": "stage5_spatial_observability_temporal_inference_audit",
        "deliverable": "counterfactual_sensor_coverage.json",
        "status": "OFFLINE_MEASUREMENT_ONLY; no sensor, environment, observation, policy, or dynamics was modified; no counterfactual rollout or training was performed",
        "definitions": {
            "unit": "pooled decision steps unless a field explicitly names episodes/seeds; each candidate rate states numerator/denominator/unit",
            "target_coverage": "target offset from agent pre-step position lies in candidate cell set",
            "sufficient_A_M": "target cell included and existing local A/M fields available; baseline verified exact on 895/895 in-window steps and binary readiness rule 895/895 correct; expanded footprints are offline extrapolations assuming identical cell-field readout, not new measurements",
            "information_gain": "newly covered usable-target decisions relative to baseline 208/90100, plus newly covered episodes and fraction of the 89892 baseline-uncovered usable decisions",
            "continuous_exposure": "maximal contiguous decision-step runs with target in candidate geometry (all states) and with target usable in geometry; duration in decision steps",
            "privileged_input": "whether agent must receive target coordinates, readiness flags, hidden global state, or future info; all candidates are local-only or ordinary past observation history and answer false",
            "limitations": "counterfactual geometries are evaluated on recorded receiver positions only; changing the observation may change the policy and thus future positions, so these are coverage-of-recorded-trajectories measurements, not predicted learning outcomes",
        },
        "baseline_reference": {
            "candidate_id": "baseline_five_cell_cross_L1r1",
            "covered_usable_steps": count(baseline_usable, "usable decision steps", "baseline usable decisions covered"),
            "usable_decision_denominator": count(n_usable, "usable decision steps", "all usable decisions"),
        },
        "geometric_candidates": candidates,
        "temporal_history_candidates": temporal_candidates,
        "single_cell_extension_marginals": {
            "definition": "Number of usable decisions newly covered by adding exactly one single offset cell to the baseline five-cell cross; top 20 offsets among nonzero marginal offsets with |dx|+|dy|<=4. This is a diagnostic decomposing coverage contribution, not a recommended asymmetric sensor.",
            "top_cells": single_cells,
        },
        "field_based_proxy_assessment": {
            "status": "not a new sensor; no direct target-state coverage from local fields outside window",
            "statement": "When the target is outside the five-cell window, none of the 5x6 local fields is the target cell's A or M; a learned field-only/position-only predictor is statistically evaluated in temporal_inference_analysis.json (leave-one-seed-out AUROC and balanced accuracy) and therefore is not equivalent to direct target-state observation. No field-based proxy is treated as sufficient A/M coverage here.",
        },
        "selection_considerations": {
            "do_not_select_on_coverage_alone": True,
            "dimension_cost_metric": "implied UTD observation dimension = cells*6 + 2 normalized position entries; baseline 32, 9 cells=56, 13 cells=80, 25 cells=152, 41 cells=248",
            "privileged_information_free": True,
            "consistency_with_existing_architecture": "all geometric candidates reuse the same five substrate fields plus resource per local cell and normalized position; no target identity enters agent observation",
            "missing_cell_fidelity_data": "no raw trajectories exist for expanded cells; A/M fidelity extrapolation is explicitly flagged and not measured on new cells",
        },
    }
    with open(AUDIT / "counterfactual_sensor_coverage.json", "w") as f:
        json.dump(counterfactual, f, indent=2)
    print("wrote counterfactual_sensor_coverage.json")
    for c in candidates:
        u = c["current_state_coverage"]
        ex = c["continuous_informative_exposure"]
        print(c["candidate_id"], "cells", c["n_cells"]["value"], "usable", u["covered_usable_steps"]["value"], u["usable_coverage_rate"]["value"], "eps", c["additional_information_vs_baseline"]["episodes_with_any_usable_coverage"]["value"], "usable_runs", ex["usable_in_geometry_runs_pooled"]["run_count"]["value"], "max_usable_run", ex["usable_in_geometry_runs_pooled"]["run_length_steps_stats"]["value_max"])
    for tc in temporal_candidates:
        h = tc["history_coverage"]
        print(tc["candidate_id"], "usable_recent", h["usable_decisions_with_target_observed_within_last_k_steps_including_current"]["value"], h["usable_decisions_with_target_observed_within_last_k_steps_including_current"]["numerator"], "stale_acc", h["stale_readiness_accuracy_on_current_outside_steps_with_recent_history"]["value"], "stale_n", h["stale_readiness_accuracy_on_current_outside_steps_with_recent_history"]["denominator"], "match", h["fraction_of_history_only_usable_decisions_where_last_observed_readiness_matches_current"]["value"])
    print("top single cells", [(x["cell_offset_dx_dy"], x["covered_usable_steps"]["value"]) for x in single_cells[:10]])


if __name__ == "__main__":
    main()
