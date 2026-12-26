"""Aggregate training/evaluation raw evidence into the four required JSON reports:
training_results.json, evaluation_results.json, policy_utilization_comparison.json,
seed_level_statistics.json.
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[2]
for p in (str(WORK), str(OUT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from experiment_code.common import (  # noqa: E402
    ARM_A, ARM_B, ARMS,
)
from experiment_code.common import (  # noqa: E402
    EVAL_SEED_BASE, EVAL_VALIDATION_SEED_BASE, EXPERIMENT_ID, EXPERIMENT_SEEDS,
    FRAME_DIM, GATE_C_ORACLE_TOTAL, GATE_C_SEEDS_REQUIRED, GATE_C_THRESHOLD,
    HORIZON, OBS_DIM_B, TRAIN_EPISODES_PER_SEED, VALIDATION_CONFIG_IDS,
)

DATASETS = ["original_C1_C8_d6", "original_C1_C8_d3", "heldout_C1v_C8v_d6"]
MOVE_ACTIONS = (2, 3, 4, 5)


def _mean(vals):
    vals = [v for v in vals if v is not None]
    return float(np.mean(vals)) if vals else None


def _std(vals):
    vals = [v for v in vals if v is not None]
    return float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0


def _median(vals):
    vals = [v for v in vals if v is not None]
    return float(np.median(vals)) if vals else None


def _min(vals):
    vals = [v for v in vals if v is not None]
    return float(np.min(vals)) if vals else None


def _max(vals):
    vals = [v for v in vals if v is not None]
    return float(np.max(vals)) if vals else None


def _summary(vals):
    vals = [float(v) for v in vals if v is not None]
    return {
        "n": len(vals),
        "mean": _mean(vals),
        "std": _std(vals),
        "median": _median(vals),
        "min": _min(vals),
        "max": _max(vals),
    }


def _max_run(mask: np.ndarray) -> int:
    best = cur = 0
    for v in mask:
        if bool(v):
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    return int(best)


def _counts(arr: np.ndarray, mask=None) -> Dict[str, Any]:
    vals = arr if mask is None else arr[mask]
    n = int(vals.size)
    c = np.bincount(vals.astype(np.int64), minlength=6) if n else np.zeros(6, dtype=np.int64)
    counts = {str(i): int(c[i]) for i in range(6)}
    rates = {str(i): (float(c[i]) / n if n else None) for i in range(6)}
    return {"n": n, "counts": counts, "rates": rates,
            "harvest_rate": rates["0"], "rest_rate": rates["1"],
            "movement_rate": (float(c[2:6].sum()) / n if n else None)}


def load_targets() -> Dict[Tuple[str, str], Tuple[int, int]]:
    out = {}
    man = json.load(open(WORK / "manifests/stage4_execution_manifest.json"))
    for c in man["configurations"]:
        for ds in ("original_C1_C8_d6", "original_C1_C8_d3"):
            out[(ds, c["id"])] = (int(c["target"][0]), int(c["target"][1]))
    meta = json.load(open(WORK / "results/stage5_pilot_v2/validation_snapshots_metadata.json"))
    for cid in VALIDATION_CONFIG_IDS:
        c = meta["configs"][cid]
        out[("heldout_C1v_C8v_d6", cid)] = (int(c["target"][0]), int(c["target"][1]))
    return out


def trace_stats(trace_path: Path, target: Tuple[int, int], arm: str) -> Dict[str, Any]:
    z = np.load(trace_path)
    pre_pos = z["pre_receiver_positions"].astype(np.int32)
    post_pos = z["receiver_positions"].astype(np.int32)
    actions = z["actions"].astype(np.int8)
    probs = z["policy_probs"].astype(np.float32)
    obs = z["obs_input"].astype(np.float32)
    pre_usable = z["pre_target_usable"].astype(bool)
    post_usable = z["target_usable"].astype(bool)
    at_target_post = z["at_target"].astype(bool)
    n = int(actions.size)
    tx, ty = int(target[0]), int(target[1])
    pre_dx = tx - pre_pos[:, 0]
    pre_dy = ty - pre_pos[:, 1]
    pre_l1 = np.abs(pre_dx) + np.abs(pre_dy)
    post_l1 = np.abs(tx - post_pos[:, 0]) + np.abs(ty - post_pos[:, 1])
    pre_at_target = pre_l1 == 0
    pre_adjacent = pre_l1 == 1
    pre_in_window = pre_l1 <= 1
    post_usable_target = post_usable & at_target_post

    # Toward action at a pre-step position (unique when adjacent; for general
    # states it picks a target-reducing axis move where one exists).
    toward_action = np.full(n, -1, dtype=np.int8)
    # E=4 if dx>0, W=5 if dx<0, S=3 if dy>0, N=2 if dy<0
    toward_action[(pre_dy < 0)] = 2
    toward_action[(pre_dy > 0)] = 3
    toward_action[(pre_dx > 0)] = 4
    toward_action[(pre_dx < 0)] = 5
    # For diagonal states, prefer vertical/horizontal if both nonzero: we only
    # use adjacent-state approach metric where unique, plus general movement class.
    pre_usable_target = pre_usable & pre_at_target
    pre_usable_adjacent = pre_usable & pre_adjacent
    pre_usable_inwindow = pre_usable & pre_in_window
    pre_usable_outwindow = pre_usable & ~pre_in_window
    pre_unusable_target = (~pre_usable) & pre_at_target
    pre_unusable_inwindow = (~pre_usable) & pre_in_window
    pre_outside = ~pre_in_window

    action_move = np.isin(actions, MOVE_ACTIONS)
    moved = post_l1 < pre_l1
    away = post_l1 > pre_l1
    stationary = post_l1 == pre_l1

    # Raw M neighbor argmax cue from original prefix; contrast M cue for Arm B.
    blocks = obs[:, :30].reshape(n, 5, 6)
    map_cue = np.array([2, 3, 5, 4], dtype=np.int8)  # N,S,W,E -> actions
    raw_cue_action = map_cue[np.argmax(blocks[:, 1:, 1], axis=1)]
    # Compute cue-reduces-distance for raw cue
    delta = np.zeros((6, 2), dtype=np.int32)
    delta[2] = (0, -1); delta[3] = (0, 1); delta[4] = (1, 0); delta[5] = (-1, 0)
    raw_cue_newdist = np.abs(pre_pos[:, 0] + delta[raw_cue_action, 0] - tx) + \
        np.abs(pre_pos[:, 1] + delta[raw_cue_action, 1] - ty)
    raw_cue_reduces = raw_cue_newdist < pre_l1
    follow_raw_cue_when_toward = (actions == raw_cue_action) & raw_cue_reduces
    if arm == ARM_B:
        dir_feats = obs[:, FRAME_DIM:].reshape(n, 5, 4)  # fields A,M,D,B,S x dirs N,S,W,E
        contrast_m_cue_action = map_cue[np.argmax(dir_feats[:, 1, :], axis=1)]
        c_newdist = np.abs(pre_pos[:, 0] + delta[contrast_m_cue_action, 0] - tx) + \
            np.abs(pre_pos[:, 1] + delta[contrast_m_cue_action, 1] - ty)
        contrast_cue_reduces = c_newdist < pre_l1
        follow_contrast_cue_when_toward = (actions == contrast_m_cue_action) & contrast_cue_reduces
    else:
        follow_contrast_cue_when_toward = None
        contrast_cue_reduces = None

    # Sensitivity traces
    az = z["ablate_zero_actions"].astype(np.int8)
    anz = z["ablate_negative_actions"].astype(np.int8)
    pz = z["ablate_zero_probs"].astype(np.float32)
    pn = z["ablate_negative_probs"].astype(np.float32)
    tv_zero = 0.5 * np.abs(probs - pz).sum(axis=1)
    tv_neg = 0.5 * np.abs(probs - pn).sum(axis=1)
    sens_applicable = arm == ARM_B
    if sens_applicable:
        sens = {
            "applicable": True,
            "action_change_rate_zero_ablation": float(np.mean(actions != az)),
            "action_change_rate_negative_ablation": float(np.mean(actions != anz)),
            "mean_total_variation_zero_ablation": float(np.mean(tv_zero)),
            "max_total_variation_zero_ablation": float(np.max(tv_zero)),
            "mean_total_variation_negative_ablation": float(np.mean(tv_neg)),
            "max_total_variation_negative_ablation": float(np.max(tv_neg)),
            "action_change_rate_zero_ablation_at_pre_usable_inwindow": (
                float(np.mean(actions[pre_usable_inwindow] != az[pre_usable_inwindow]))
                if pre_usable_inwindow.any() else None
            ),
            "mean_total_variation_zero_ablation_at_pre_usable_inwindow": (
                float(np.mean(tv_zero[pre_usable_inwindow])) if pre_usable_inwindow.any() else None
            ),
            "actual_action_counts": _counts(actions)["counts"],
            "zero_ablation_action_counts": _counts(az)["counts"],
            "negative_ablation_action_counts": _counts(anz)["counts"],
        }
    else:
        sens = {
            "applicable": False,
            "action_change_rate_zero_ablation": 0.0,
            "action_change_rate_negative_ablation": 0.0,
            "mean_total_variation_zero_ablation": 0.0,
            "max_total_variation_zero_ablation": 0.0,
            "mean_total_variation_negative_ablation": 0.0,
            "max_total_variation_negative_ablation": 0.0,
            "action_change_rate_zero_ablation_at_pre_usable_inwindow": 0.0 if pre_usable_inwindow.any() else None,
            "mean_total_variation_zero_ablation_at_pre_usable_inwindow": 0.0 if pre_usable_inwindow.any() else None,
            "actual_action_counts": _counts(actions)["counts"],
            "zero_ablation_action_counts": _counts(actions)["counts"],
            "negative_ablation_action_counts": _counts(actions)["counts"],
        }

    states = {
        "all_steps": _counts(actions),
        "pre_target_any": _counts(actions, pre_at_target),
        "pre_target_usable": _counts(actions, pre_usable_target),
        "pre_target_unusable": _counts(actions, pre_unusable_target),
        "pre_adjacent_usable": _counts(actions, pre_usable_adjacent),
        "pre_inwindow_usable": _counts(actions, pre_usable_inwindow),
        "pre_inwindow_unusable": _counts(actions, pre_unusable_inwindow),
        "pre_outside_window": _counts(actions, pre_outside),
        "pre_outside_window_usable": _counts(actions, pre_usable_outwindow),
    }
    # Correctly timed pre-step HARVEST at usable target decision state
    n_pre_usable_target = int(pre_usable_target.sum())
    harvest_at_pre_usable_target = int((actions == 0)[pre_usable_target].sum())
    # Approach action at usable adjacent decision states
    n_usable_adjacent = int(pre_usable_adjacent.sum())
    approach_ok = int((actions == toward_action)[pre_usable_adjacent].sum())
    away_moves_adj = int((np.isin(actions, MOVE_ACTIONS) & (actions != toward_action))[pre_usable_adjacent].sum())
    rest_adj = int((actions == 1)[pre_usable_adjacent].sum())
    harvest_adj = int((actions == 0)[pre_usable_adjacent].sum())
    # Movement outcome at usable states (pre decision state)
    n_usable_states = int(pre_usable.sum())
    toward_at_usable = int((moved & pre_usable).sum())
    away_at_usable = int((away & pre_usable).sum())
    stationary_at_usable = int((stationary & pre_usable).sum())
    # HARVEST away / unusable / usable target decision-state vs post outcome
    harvest_away_pre = int(((actions == 0) & (~pre_at_target)).sum())
    harvest_at_unusable_pre = int(((actions == 0) & pre_unusable_target).sum())
    harvest_outside_usable_pre = int(((actions == 0) & (~pre_usable_target)).sum())
    harvest_away_post = int(((actions == 0) & (~at_target_post)).sum())
    harvest_at_unusable_post = int(((actions == 0) & at_target_post & (~post_usable)).sum())
    harvest_at_usable_post = int(((actions == 0) & post_usable_target).sum())

    def safe_ratio(num, den):
        return float(num) / float(den) if den else None

    out = {
        "n_steps": n,
        "pre_target_usable_steps": n_pre_usable_target,
        "pre_target_unusable_steps": int(pre_unusable_target.sum()),
        "pre_in_window_steps": int(pre_in_window.sum()),
        "pre_usable_in_window_steps": int(pre_usable_inwindow.sum()),
        "pre_usable_outside_window_steps": int(pre_usable_outwindow.sum()),
        "usable_target_exposure_pre_steps": n_pre_usable_target,
        "usable_target_exposure_pre_longest_run": _max_run(pre_usable_target),
        "target_occupancy_pre_steps": int(pre_at_target.sum()),
        "target_occupancy_pre_longest_run": _max_run(pre_at_target),
        "first_pre_target_occupancy_step": (int(np.where(pre_at_target)[0][0]) + 1) if pre_at_target.any() else None,
        "first_pre_usable_target_occupancy_step": (int(np.where(pre_usable_target)[0][0]) + 1) if pre_usable_target.any() else None,
        "correctly_timed_harvest_steps_pre": harvest_at_pre_usable_target,
        "correctly_timed_harvest_rate_pre": safe_ratio(harvest_at_pre_usable_target, n_pre_usable_target),
        "rest_rate_at_pre_usable_target": states["pre_target_usable"]["rest_rate"],
        "movement_rate_at_pre_usable_target": states["pre_target_usable"]["movement_rate"],
        "harvest_rate_at_pre_usable_target": states["pre_target_usable"]["harvest_rate"],
        "usable_adjacent_decision_steps": n_usable_adjacent,
        "approach_action_rate_at_pre_usable_adjacent": safe_ratio(approach_ok, n_usable_adjacent),
        "rest_rate_at_pre_usable_adjacent": safe_ratio(rest_adj, n_usable_adjacent),
        "harvest_rate_at_pre_usable_adjacent": safe_ratio(harvest_adj, n_usable_adjacent),
        "away_move_rate_at_pre_usable_adjacent": safe_ratio(away_moves_adj, n_usable_adjacent),
        "usable_state_movement_toward_steps": toward_at_usable,
        "usable_state_movement_away_steps": away_at_usable,
        "usable_state_movement_stationary_steps": stationary_at_usable,
        "usable_state_toward_fraction": safe_ratio(toward_at_usable, n_usable_states),
        "harvest_away_pre_steps": harvest_away_pre,
        "harvest_at_unusable_target_pre_steps": harvest_at_unusable_pre,
        "harvest_outside_usable_pre_steps": harvest_outside_usable_pre,
        "harvest_away_post_steps": harvest_away_post,
        "harvest_at_unusable_target_post_steps": harvest_at_unusable_post,
        "harvest_at_usable_target_post_steps": harvest_at_usable_post,
        "moves_attempted": int(action_move.sum()),
        "moves_effective": int((post_pos != pre_pos).any(axis=1).sum()),
        "movement_toward_target_steps": int(moved.sum()),
        "movement_away_target_steps": int(away.sum()),
        "movement_stationary_steps": int(stationary.sum()),
        "movement_toward_fraction": safe_ratio(int(moved.sum()), n),
        "pre_distance_to_target_mean": float(np.mean(pre_l1)),
        "pre_distance_to_target_median": float(np.median(pre_l1)),
        "pre_distance_to_target_min": int(np.min(pre_l1)),
        "pre_distance_to_target_final": int(pre_l1[-1]),
        "post_distance_to_target_min": int(np.min(post_l1)),
        "post_distance_to_target_final": int(post_l1[-1]),
        "raw_M_cue_reduces_distance_steps": int(raw_cue_reduces.sum()),
        "follow_raw_M_cue_when_reduces_steps": int(follow_raw_cue_when_toward.sum()),
        "follow_raw_M_cue_when_reduces_rate": safe_ratio(int(follow_raw_cue_when_toward.sum()), int(raw_cue_reduces.sum())),
        "states": states,
        "policy_sensitivity": sens,
    }
    if arm == ARM_B:
        out.update({
            "contrast_M_cue_reduces_distance_steps": int(contrast_cue_reduces.sum()),
            "follow_contrast_M_cue_when_reduces_steps": int(follow_contrast_cue_when_toward.sum()),
            "follow_contrast_M_cue_when_reduces_rate": safe_ratio(int(follow_contrast_cue_when_toward.sum()), int(contrast_cue_reduces.sum())),
        })
    else:
        out.update({
            "contrast_M_cue_reduces_distance_steps": None,
            "follow_contrast_M_cue_when_reduces_steps": None,
            "follow_contrast_M_cue_when_reduces_rate": None,
        })
    return out


def load_episode_table() -> List[Dict[str, Any]]:
    targets = load_targets()
    rows: List[Dict[str, Any]] = []
    for arm in ARMS:
        for dataset in DATASETS:
            for seed in EXPERIMENT_SEEDS:
                rec_path = OUT / "raw" / "eval_records" / arm / dataset / f"seed{seed}.json"
                rec = json.load(open(rec_path))
                for ep in rec["episodes"]:
                    cid = ep["config_id"]
                    trace_path = OUT / ep["raw_file"]
                    tr = trace_stats(trace_path, targets[(dataset, cid)], arm)
                    row = {
                        "arm": arm,
                        "dataset": dataset,
                        "training_seed": int(seed),
                        "config_id": cid,
                        "distance": int(ep["distance"]),
                        "eval_rng_seed": int(ep["eval_rng_seed"]),
                        "checkpoint_sha256": ep["checkpoint_sha256"],
                        "raw_file_sha256": ep["raw_file_sha256"],
                    }
                    # outcome metrics from eval record (original Stage 5 definitions)
                    for k in (
                        "total_reward", "survival_reward", "harvest_reward",
                        "recovery_reward", "degradation_reward", "degradation_cost",
                        "harvest_steps", "harvest_frequency", "harvest_at_target_steps",
                        "harvest_at_unusable_target_steps", "harvest_at_usable_target_steps",
                        "harvest_at_target_reward", "harvest_at_usable_target_reward",
                        "harvest_away_reward", "at_target_steps", "at_target_usable_steps",
                        "at_target_unusable_steps", "max_consecutive_usable_target_occupancy",
                        "max_consecutive_target_occupancy", "eligible_steps",
                        "target_occupancy_rate", "target_occupancy_usable_rate",
                        "harvest_rate_at_usable_target", "harvest_rate_at_unusable_target",
                        "discovered", "first_discovery_step", "first_eligible_step",
                        "first_target_occupancy_step", "first_usable_target_occupancy_step",
                        "first_harvest_at_target_step", "first_successful_harvest_step",
                        "false_discovery_episode", "false_discovery_target_steps",
                        "moves_attempted", "moves_effective", "distance_travelled_manhattan",
                        "action_counts", "initial_target_state", "final_target_state",
                        "initial_target_resource", "final_target_resource",
                        "target_resource_depletion", "min_target_resource",
                        "target_usable_steps", "pre_target_usable_steps",
                    ):
                        row[k] = ep.get(k)
                    row["trace"] = tr
                    rows.append(row)
    return rows


def aggregate_metrics(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not rows:
        return {}
    n = len(rows)

    def m(key):
        return _summary([r.get(key) for r in rows])

    def mt(key):
        return _summary([r["trace"].get(key) for r in rows])

    # Pooled state action counts and sensitivity across episodes
    pooled_states: Dict[str, Dict[str, Any]] = {}
    state_names = list(rows[0]["trace"]["states"].keys())
    for sname in state_names:
        total_n = 0
        counts = np.zeros(6, dtype=np.int64)
        for r in rows:
            st = r["trace"]["states"][sname]
            total_n += int(st["n"])
            for a in range(6):
                counts[a] += int(st["counts"][str(a)])
        rates = {str(a): (float(counts[a]) / total_n if total_n else None) for a in range(6)}
        pooled_states[sname] = {
            "n": int(total_n), "counts": {str(a): int(counts[a]) for a in range(6)},
            "rates": rates,
            "harvest_rate": rates["0"], "rest_rate": rates["1"],
            "movement_rate": (float(counts[2:6].sum()) / total_n if total_n else None),
        }

    # Sensitivity pooled weighted by steps (mean of per-episode means summarized)
    sens_keys = [
        "action_change_rate_zero_ablation",
        "action_change_rate_negative_ablation",
        "mean_total_variation_zero_ablation",
        "max_total_variation_zero_ablation",
        "mean_total_variation_negative_ablation",
        "max_total_variation_negative_ablation",
        "action_change_rate_zero_ablation_at_pre_usable_inwindow",
        "mean_total_variation_zero_ablation_at_pre_usable_inwindow",
    ]
    sens = {k: _summary([r["trace"]["policy_sensitivity"].get(k) for r in rows]) for k in sens_keys}
    sens["applicable"] = rows[0]["trace"]["policy_sensitivity"]["applicable"]
    # Pooled action counts actual / zero / neg
    for key, arrkey in (("actual", "actual_action_counts"), ("zero_ablation", "zero_ablation_action_counts"),
                        ("negative_ablation", "negative_ablation_action_counts")):
        tot = np.zeros(6, dtype=np.int64)
        for r in rows:
            c = r["trace"]["policy_sensitivity"][arrkey]
            for a in range(6):
                tot[a] += int(c[str(a)])
        sens[f"{key}_action_distribution"] = {
            "counts": {str(a): int(tot[a]) for a in range(6)},
            "rates": {str(a): float(tot[a]) / max(1, int(tot.sum())) for a in range(6)},
        }

    # per-config aggregated
    per_config = {}
    for cid in sorted(set(r["config_id"] for r in rows)):
        sub = [r for r in rows if r["config_id"] == cid]
        per_config[cid] = {
            "n_episodes": len(sub),
            "mean_total_reward": _mean([r["total_reward"] for r in sub]),
            "mean_harvest_reward": _mean([r["harvest_reward"] for r in sub]),
            "mean_recovery_reward": _mean([r["recovery_reward"] for r in sub]),
            "mean_harvest_at_usable_target_reward": _mean([r["harvest_at_usable_target_reward"] for r in sub]),
            "discovery_rate": _mean([1.0 if r["discovered"] else 0.0 for r in sub]),
            "usable_target_occupancy_rate": _mean([r["target_occupancy_usable_rate"] for r in sub]),
            "mean_first_discovery_step": _mean([r["first_discovery_step"] for r in sub]),
            "harvest_at_usable_target_steps_total": int(sum(r["harvest_at_usable_target_steps"] for r in sub)),
            "harvest_at_unusable_target_steps_total": int(sum(r["harvest_at_unusable_target_steps"] for r in sub)),
            "harvest_away_reward_mean": _mean([r["harvest_away_reward"] for r in sub]),
            "trace": {
                "correctly_timed_harvest_steps_pre_total": int(sum(r["trace"]["correctly_timed_harvest_steps_pre"] for r in sub)),
                "pre_usable_target_steps_total": int(sum(r["trace"]["pre_target_usable_steps"] for r in sub)),
                "approach_action_rate_at_pre_usable_adjacent": _mean([r["trace"]["approach_action_rate_at_pre_usable_adjacent"] for r in sub]),
                "follow_raw_M_cue_when_reduces_rate": _mean([r["trace"]["follow_raw_M_cue_when_reduces_rate"] for r in sub]),
                "follow_contrast_M_cue_when_reduces_rate": _mean([r["trace"]["follow_contrast_M_cue_when_reduces_rate"] for r in sub]),
            },
        }

    # action distribution pooled from eval record action_counts
    action_tot = np.zeros(6, dtype=np.int64)
    for r in rows:
        for a in range(6):
            action_tot[a] += int(r["action_counts"][str(a)] if str(a) in r["action_counts"] else r["action_counts"].get(a, 0))
    total_steps = int(action_tot.sum())

    total_rewards = [r["total_reward"] for r in rows]
    out = {
        "n_episodes": n,
        "episodes_per_seed": n // len(EXPERIMENT_SEEDS),
        "total_reward": {
            "episode_mean": _mean(total_rewards),
            "episode_std": _std(total_rewards),
            "episode_median": _median(total_rewards),
            "episode_min": _min(total_rewards),
            "episode_max": _max(total_rewards),
            "episode_sum": float(np.sum(total_rewards)),
            "all_episode_values": [float(v) for v in total_rewards],
        },
        "reward_components_episode_mean": {
            "survival": m("survival_reward")["mean"],
            "harvest": m("harvest_reward")["mean"],
            "recovery": m("recovery_reward")["mean"],
            "degradation": m("degradation_reward")["mean"],
            "exploitation_harvest_at_usable_target": m("harvest_at_usable_target_reward")["mean"],
            "harvest_at_target": m("harvest_at_target_reward")["mean"],
            "harvest_away_from_target": m("harvest_away_reward")["mean"],
        },
        "discovery_and_entry": {
            "episode_discovery_fraction": _mean([1.0 if r["discovered"] else 0.0 for r in rows]),
            "discovered_episodes": int(sum(1 for r in rows if r["discovered"])),
            "false_discovery_episode_fraction": _mean([1.0 if r["false_discovery_episode"] else 0.0 for r in rows]),
            "episode_any_target_occupancy_fraction": _mean([1.0 if (r["at_target_steps"] or 0) > 0 else 0.0 for r in rows]),
            "episode_any_usable_target_occupancy_fraction": _mean([1.0 if (r["at_target_usable_steps"] or 0) > 0 else 0.0 for r in rows]),
            "first_discovery_step": _summary([r["first_discovery_step"] for r in rows]),
            "first_target_occupancy_step": _summary([r["first_target_occupancy_step"] for r in rows]),
            "first_usable_target_occupancy_step": _summary([r["first_usable_target_occupancy_step"] for r in rows]),
            "first_pre_target_occupancy_step": _summary([r["trace"]["first_pre_target_occupancy_step"] for r in rows]),
            "first_pre_usable_target_occupancy_step": _summary([r["trace"]["first_pre_usable_target_occupancy_step"] for r in rows]),
        },
        "usable_target_occupancy_and_exposure": {
            "at_target_usable_steps_per_episode": m("at_target_usable_steps"),
            "at_target_usable_fraction_of_800": mt("usable_target_exposure_pre_steps"),
            "pre_usable_target_steps_per_episode": mt("pre_target_usable_steps"),
            "max_consecutive_usable_target_occupancy_post": m("max_consecutive_usable_target_occupancy"),
            "max_consecutive_usable_target_occupancy_pre": mt("usable_target_exposure_pre_longest_run"),
            "max_consecutive_target_occupancy_any": m("max_consecutive_target_occupancy"),
            "target_occupancy_rate_post": m("target_occupancy_rate"),
            "target_occupancy_rate_usable_post": m("target_occupancy_usable_rate"),
        },
        "harvest_timing_and_selection": {
            "harvest_steps_per_episode": m("harvest_steps"),
            "harvest_frequency": m("harvest_frequency"),
            "harvest_at_target_steps_per_episode": m("harvest_at_target_steps"),
            "harvest_at_usable_target_steps_per_episode": m("harvest_at_usable_target_steps"),
            "harvest_at_unusable_target_steps_per_episode": m("harvest_at_unusable_target_steps"),
            "harvest_at_usable_target_reward": m("harvest_at_usable_target_reward"),
            "harvest_at_target_reward": m("harvest_at_target_reward"),
            "harvest_away_reward": m("harvest_away_reward"),
            "harvest_rate_at_usable_target": m("harvest_rate_at_usable_target"),
            "harvest_rate_at_unusable_target": m("harvest_rate_at_unusable_target"),
            "trace_correctly_timed_harvest_steps_pre": mt("correctly_timed_harvest_steps_pre"),
            "trace_correctly_timed_harvest_rate_pre": mt("correctly_timed_harvest_rate_pre"),
            "trace_harvest_away_pre_steps": mt("harvest_away_pre_steps"),
            "trace_harvest_at_unusable_target_pre_steps": mt("harvest_at_unusable_target_pre_steps"),
            "trace_harvest_outside_usable_pre_steps": mt("harvest_outside_usable_pre_steps"),
            "trace_harvest_away_post_steps": mt("harvest_away_post_steps"),
            "trace_harvest_at_unusable_target_post_steps": mt("harvest_at_unusable_target_post_steps"),
            "trace_harvest_at_usable_target_post_steps": mt("harvest_at_usable_target_post_steps"),
        },
        "rest_and_movement_selection": {
            "action_distribution_pooled": {
                "counts": {str(a): int(action_tot[a]) for a in range(6)},
                "rates": {str(a): float(action_tot[a]) / max(1, total_steps) for a in range(6)},
                "labels": {"0": "HARVEST", "1": "REST", "2": "MOVE_N", "3": "MOVE_S", "4": "MOVE_E", "5": "MOVE_W"},
            },
            "states": pooled_states,
            "rest_rate_at_pre_usable_target": mt("rest_rate_at_pre_usable_target"),
            "movement_rate_at_pre_usable_target": mt("movement_rate_at_pre_usable_target"),
            "approach_action_rate_at_pre_usable_adjacent": mt("approach_action_rate_at_pre_usable_adjacent"),
            "rest_rate_at_pre_usable_adjacent": mt("rest_rate_at_pre_usable_adjacent"),
            "away_move_rate_at_pre_usable_adjacent": mt("away_move_rate_at_pre_usable_adjacent"),
            "usable_state_toward_fraction": mt("usable_state_toward_fraction"),
            "moves_attempted": m("moves_attempted"),
            "moves_effective": m("moves_effective"),
            "movement_toward_fraction": mt("movement_toward_fraction"),
        },
        "distance_to_target": {
            "pre_distance_mean": mt("pre_distance_to_target_mean"),
            "pre_distance_median": mt("pre_distance_to_target_median"),
            "pre_distance_min": mt("pre_distance_to_target_min"),
            "pre_distance_final": mt("pre_distance_to_target_final"),
            "post_distance_min": mt("post_distance_to_target_min"),
            "post_distance_final": mt("post_distance_to_target_final"),
        },
        "policy_sensitivity_to_new_information": sens,
        "stimulus_action_following": {
            "raw_M_cue_reduces_distance_steps_per_episode": mt("raw_M_cue_reduces_distance_steps"),
            "raw_M_cue_followed_when_reduces_steps_per_episode": mt("follow_raw_M_cue_when_reduces_steps"),
            "follow_raw_M_cue_when_reduces_rate": mt("follow_raw_M_cue_when_reduces_rate"),
            "contrast_M_cue_followed_when_reduces_rate": mt("follow_contrast_M_cue_when_reduces_rate"),
        },
        "resource_and_target_state": {
            "initial_target_resource": m("initial_target_resource"),
            "final_target_resource": m("final_target_resource"),
            "target_resource_depletion": m("target_resource_depletion"),
            "target_usable_steps": m("target_usable_steps"),
            "pre_target_usable_steps": m("pre_target_usable_steps"),
        },
        "per_config": per_config,
    }
    return out


def per_seed_from_rows(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    out = {}
    for seed in EXPERIMENT_SEEDS:
        sub = [r for r in rows if int(r["training_seed"]) == int(seed)]
        if not sub:
            continue
        rewards = [r["total_reward"] for r in sub]
        out[str(seed)] = {
            "n_episodes": len(sub),
            "mean_episode_total_reward": _mean(rewards),
            "episode_total_rewards": [float(v) for v in rewards],
            "mean_episode_harvest_reward": _mean([r["harvest_reward"] for r in sub]),
            "mean_episode_recovery_reward": _mean([r["recovery_reward"] for r in sub]),
            "mean_episode_survival_reward": _mean([r["survival_reward"] for r in sub]),
            "mean_episode_degradation_reward": _mean([r["degradation_reward"] for r in sub]),
            "mean_harvest_at_usable_target_reward": _mean([r["harvest_at_usable_target_reward"] for r in sub]),
            "mean_harvest_at_target_reward": _mean([r["harvest_at_target_reward"] for r in sub]),
            "mean_harvest_away_reward": _mean([r["harvest_away_reward"] for r in sub]),
            "episode_discovery_rate": _mean([1.0 if r["discovered"] else 0.0 for r in sub]),
            "episode_any_usable_target_occupancy_rate": _mean([1.0 if (r["at_target_usable_steps"] or 0) > 0 else 0.0 for r in sub]),
            "mean_at_target_usable_steps": _mean([r["at_target_usable_steps"] for r in sub]),
            "mean_target_occupancy_rate": _mean([r["target_occupancy_rate"] for r in sub]),
            "mean_harvest_at_usable_target_steps": _mean([r["harvest_at_usable_target_steps"] for r in sub]),
            "mean_harvest_at_unusable_target_steps": _mean([r["harvest_at_unusable_target_steps"] for r in sub]),
            "mean_harvest_frequency": _mean([r["harvest_frequency"] for r in sub]),
            "mean_trace_correctly_timed_harvest_steps_pre": _mean([r["trace"]["correctly_timed_harvest_steps_pre"] for r in sub]),
            "mean_pre_usable_target_steps": _mean([r["trace"]["pre_target_usable_steps"] for r in sub]),
            "mean_approach_action_rate_at_pre_usable_adjacent": _mean([r["trace"]["approach_action_rate_at_pre_usable_adjacent"] for r in sub]),
            "mean_follow_raw_M_cue_when_reduces_rate": _mean([r["trace"]["follow_raw_M_cue_when_reduces_rate"] for r in sub]),
            "mean_follow_contrast_M_cue_when_reduces_rate": _mean([r["trace"]["follow_contrast_M_cue_when_reduces_rate"] for r in sub]),
            "mean_total_variation_zero_ablation": _mean([r["trace"]["policy_sensitivity"]["mean_total_variation_zero_ablation"] for r in sub]),
            "action_change_rate_zero_ablation": _mean([r["trace"]["policy_sensitivity"]["action_change_rate_zero_ablation"] for r in sub]),
            "mean_pre_distance_to_target": _mean([r["trace"]["pre_distance_to_target_mean"] for r in sub]),
            "mean_movement_toward_fraction": _mean([r["trace"]["movement_toward_fraction"] for r in sub]),
            "action_counts_sum": {
                str(a): int(sum(int(r["action_counts"].get(str(a), r["action_counts"].get(a, 0))) for r in sub))
                for a in range(6)
            },
        }
    return out


def build_training_results() -> Dict[str, Any]:
    s = json.load(open(OUT / "raw" / "training_summary.json"))
    by_arm = {arm: [r for r in s["runs"] if r["arm"] == arm] for arm in ARMS}
    metrics = [
        "mean_episode_total_reward", "mean_episode_harvest_reward",
        "mean_episode_recovery_reward", "mean_episode_degradation_reward",
        "mean_episode_survival_reward", "mean_episode_harvest_steps",
        "mean_episode_at_target_steps", "mean_episode_discovery_rate",
        "mean_episode_harvest_at_target_reward",
        "mean_episode_harvest_at_usable_target_reward",
    ]
    agg = {}
    for arm, runs in by_arm.items():
        agg[arm] = {
            "n_runs": len(runs),
            "complete_runs": int(sum(1 for r in runs if r["complete"])),
            "obs_dim": int(runs[0]["obs_dim"]) if runs else None,
            "across_seed_summary": {k: _summary([r[k] for r in runs]) for k in metrics},
            "per_seed": [
                {k: r.get(k) for k in (
                    "training_seed", "complete", "episodes_completed", "obs_dim",
                    "training_wall_seconds", "checkpoint", "checkpoint_sha256",
                    "record_path", *metrics,
                )}
                for r in sorted(runs, key=lambda x: x["training_seed"])
            ],
        }
    # Verify schedule identical per seed across arms from training records.
    schedule_identical = {}
    for seed in EXPERIMENT_SEEDS:
        scheds = []
        for arm in ARMS:
            rec = json.load(open(OUT / "raw" / "training_records" / arm / f"seed{seed}.json"))
            scheds.append(rec["train_schedule"])
        schedule_identical[str(seed)] = bool(scheds[0] == scheds[1])
    payload = {
        "artifact": "STAGE5_SPATIAL_OBSERVATION_INTERVENTION_TRAINING_RESULTS",
        "version": "1.0",
        "experiment_id": EXPERIMENT_ID,
        "date": "2026-12-26",
        "arms": ARMS,
        "seeds": EXPERIMENT_SEEDS,
        "train_episodes_per_seed": TRAIN_EPISODES_PER_SEED,
        "distance_cycle": [6, 3, 6],
        "complete_runs": s["complete_runs"],
        "total_runs": s["total_runs"],
        "wall_seconds": s["wall_seconds"],
        "training_protocol": {
            "arm_a_obs_dim": FRAME_DIM,
            "arm_b_obs_dim": OBS_DIM_B,
            "identical_schedule_per_seed_across_arms": schedule_identical,
            "all_schedules_identical": all(schedule_identical.values()),
            "ppo_hyperparameters_identical": True,
            "reward_dynamics_identical": True,
            "note": "Arm B differs only in the 20 appended directional contrast features and the resulting first-layer input width (52 vs 32).",
        },
        "by_arm": agg,
        "per_seed_comparison": [
            {
                "training_seed": int(seed),
                "arm_a_mean_episode_total_reward": next(r["mean_episode_total_reward"] for r in by_arm[ARM_A] if r["training_seed"] == seed),
                "arm_b_mean_episode_total_reward": next(r["mean_episode_total_reward"] for r in by_arm[ARM_B] if r["training_seed"] == seed),
                "delta_b_minus_a": next(r["mean_episode_total_reward"] for r in by_arm[ARM_B] if r["training_seed"] == seed)
                - next(r["mean_episode_total_reward"] for r in by_arm[ARM_A] if r["training_seed"] == seed),
            }
            for seed in EXPERIMENT_SEEDS
        ],
        "raw_summary_file": "raw/training_summary.json",
        "complete_all_runs": bool(s["complete_runs"] == s["total_runs"] == 16),
    }
    (OUT / "training_results.json").write_text(json.dumps(payload, indent=2) + "\n")
    return payload


def build_all() -> None:
    rows = load_episode_table()
    # evaluation_results.json
    datasets_payload = {}
    for dataset in DATASETS:
        arm_payload = {}
        for arm in ARMS:
            sub = [r for r in rows if r["dataset"] == dataset and r["arm"] == arm]
            agg = aggregate_metrics(sub)
            seed_map = per_seed_from_rows(sub)
            per_seed_rewards = [seed_map[str(s)]["mean_episode_total_reward"] for s in EXPERIMENT_SEEDS]
            n_ge = int(sum(1 for v in per_seed_rewards if v >= GATE_C_THRESHOLD))
            arm_payload[arm] = {
                "aggregate": agg,
                "per_seed": seed_map,
                "gate_c_assessment": {
                    "dataset": dataset,
                    "threshold": GATE_C_THRESHOLD,
                    "oracle_total_reference": GATE_C_ORACLE_TOTAL,
                    "seeds_required": GATE_C_SEEDS_REQUIRED,
                    "per_seed_episode_mean_total_reward": [float(v) for v in per_seed_rewards],
                    "seeds_ge_threshold": n_ge,
                    "gate_c_passed": bool(n_ge >= GATE_C_SEEDS_REQUIRED),
                    "across_seed_total_reward_summary": _summary(per_seed_rewards),
                    "seeds_ge_historical_78_11": int(sum(1 for v in per_seed_rewards if v >= 78.11)),
                    "note": "Original Stage 5 Gate C primary threshold 98.24 (50% of harvest-capable oracle 196.47) is reported unmodified; per-seed value is mean over the 8 deterministic config episodes of that seed.",
                },
            }
        datasets_payload[dataset] = arm_payload
    eval_payload = {
        "artifact": "STAGE5_SPATIAL_OBSERVATION_INTERVENTION_EVALUATION_RESULTS",
        "version": "1.0",
        "experiment_id": EXPERIMENT_ID,
        "date": "2026-12-26",
        "arms": ARMS,
        "seeds": EXPERIMENT_SEEDS,
        "evaluation_run_completeness": {
            "complete_runs": int(json.load(open(OUT / "raw" / "eval_summary.json"))["complete_runs"]),
            "total_runs": int(json.load(open(OUT / "raw" / "eval_summary.json"))["total_runs"]),
            "all_checkpoints_unchanged_by_eval": bool(json.load(open(OUT / "raw" / "eval_summary.json"))["all_checkpoints_unchanged"]),
            "n_episode_traces": int(len(rows)),
        },
        "datasets": {
            "original_C1_C8_d6": {
                "description": "original Stage 5 frozen C1..C8 configurations, distance 6",
                "eval_seed_base": EVAL_SEED_BASE,
                "distance": 6,
            },
            "original_C1_C8_d3": {
                "description": "original Stage 5 frozen C1..C8 configurations, distance 3",
                "eval_seed_base": EVAL_SEED_BASE,
                "distance": 3,
            },
            "heldout_C1v_C8v_d6": {
                "description": "held-out centrally reflected C1v..C8v configurations, distance 6",
                "eval_seed_base": EVAL_VALIDATION_SEED_BASE,
                "distance": 6,
            },
        },
        "evaluation_protocol": {
            "policy": "deterministic argmax over frozen checkpoints",
            "horizon_steps_per_episode": HORIZON,
            "configs_per_seed": 8,
            "episodes_per_arm_seed_dataset": 8,
            "total_episodes_per_arm": 8 * 8 * len(DATASETS),
            "gate_c_definition": "At least 4 independent training seeds with per-seed mean episode total reward >= 98.24 on deterministic evaluation; threshold unchanged (50% of harvest-capable oracle 196.47).",
            "metric_conventions": {
                "episode_outcome_metrics": "Original Stage 5 evaluation definitions: reward components from env records; at_target/target_usable/harvest_at_usable_target use post-step state; discovery = at post-step target with post-step usable target.",
                "trace_decision_metrics": "Pre-step decision-state analysis uses pre-step receiver position and pre-step target usability to classify policy selection (e.g., HARVEST selected at usable target decision state). Both are reported separately.",
            },
        },
        "gate_c_primary_reference": {
            "oracle_total": GATE_C_ORACLE_TOTAL,
            "threshold": GATE_C_THRESHOLD,
            "seeds_required": GATE_C_SEEDS_REQUIRED,
            "unchanged_from_original_stage5": True,
            "original_configs_result_by_arm": {
                arm: datasets_payload["original_C1_C8_d6"][arm]["gate_c_assessment"]
                for arm in ARMS
            },
            "heldout_configs_result_by_arm": {
                arm: datasets_payload["heldout_C1v_C8v_d6"][arm]["gate_c_assessment"]
                for arm in ARMS
            },
        },
        "datasets_results": datasets_payload,
        "raw_eval_summary_file": "raw/eval_summary.json",
    }
    (OUT / "evaluation_results.json").write_text(json.dumps(eval_payload, indent=2) + "\n")

    # policy_utilization_comparison.json
    comp = {}
    for dataset in DATASETS:
        comp[dataset] = {}
        for arm in ARMS:
            sub = [r for r in rows if r["dataset"] == dataset and r["arm"] == arm]
            agg = aggregate_metrics(sub)
            comp[dataset][arm] = {
                "usable_target_exposure": agg["usable_target_occupancy_and_exposure"],
                "discovery_and_entry": agg["discovery_and_entry"],
                "harvest_timing_and_selection": agg["harvest_timing_and_selection"],
                "rest_and_movement_selection": agg["rest_and_movement_selection"],
                "distance_to_target": agg["distance_to_target"],
                "policy_sensitivity_to_new_information": agg["policy_sensitivity_to_new_information"],
                "stimulus_action_following": agg["stimulus_action_following"],
            }
    comparison_deltas = {}
    for dataset in DATASETS:
        a = comp[dataset][ARM_A]
        b = comp[dataset][ARM_B]
        comparison_deltas[dataset] = {
            "episode_mean_total_reward_delta_b_minus_a": (
                datasets_payload[dataset][ARM_B]["aggregate"]["total_reward"]["episode_mean"]
                - datasets_payload[dataset][ARM_A]["aggregate"]["total_reward"]["episode_mean"]
            ),
            "episode_discovery_fraction_delta_b_minus_a": (
                b["discovery_and_entry"]["episode_discovery_fraction"]
                - a["discovery_and_entry"]["episode_discovery_fraction"]
            ),
            "usable_target_occupancy_rate_delta_b_minus_a": (
                b["usable_target_exposure"]["target_occupancy_rate_usable_post"]["mean"]
                - a["usable_target_exposure"]["target_occupancy_rate_usable_post"]["mean"]
            ),
            "harvest_at_usable_target_reward_delta_b_minus_a": (
                b["harvest_timing_and_selection"]["harvest_at_usable_target_reward"]["mean"]
                - a["harvest_timing_and_selection"]["harvest_at_usable_target_reward"]["mean"]
            ),
            "follow_raw_M_cue_when_reduces_rate_delta_b_minus_a": (
                b["stimulus_action_following"]["follow_raw_M_cue_when_reduces_rate"]["mean"]
                - a["stimulus_action_following"]["follow_raw_M_cue_when_reduces_rate"]["mean"]
            ),
            "arm_b_action_change_rate_zero_ablation_mean": b["policy_sensitivity_to_new_information"]["action_change_rate_zero_ablation"]["mean"],
            "arm_b_mean_total_variation_zero_ablation_mean": b["policy_sensitivity_to_new_information"]["mean_total_variation_zero_ablation"]["mean"],
        }
    policy_payload = {
        "artifact": "STAGE5_SPATIAL_OBSERVATION_INTERVENTION_POLICY_UTILIZATION_COMPARISON",
        "version": "1.0",
        "experiment_id": EXPERIMENT_ID,
        "date": "2026-12-26",
        "definitions": {
            "pre_state_vs_post_outcome": "Decision-state utilization uses pre-step receiver position and pre-step target usability (A<0.01 and M>0.1); original Stage 5 outcome metrics use post-step state and are reported separately in evaluation_results.json.",
            "usable_target_exposure": "Pre-step decisions with receiver at target and target usable; longest run is maximum consecutive decisions in that state.",
            "correctly_timed_harvest_pre": "Action HARVEST (0) selected at a pre-step usable-target decision state.",
            "harvest_outside_usable": "HARVEST selected away from target or while target is not usable (pre and post variants reported).",
            "approach_action_at_usable_adjacent": "At pre-step adjacent usable target states (Manhattan distance 1), fraction of steps selecting the unique cardinal action that moves onto the target.",
            "policy_sensitivity_arm_b": "Raw trace diagnostics re-evaluate the frozen Arm B policy with the 20 new directional contrast features zeroed or sign-negated at each state; action change rate and total variation distance quantify reliance on the new information. Arm A has no appended feature block so sensitivity is not applicable (reported 0).",
            "stimulus_action_following": "Raw M neighbor argmax cue from the original prefix (both arms) and contrast-M argmax cue (Arm B), restricted to states where the cue points to a target-distance-reducing move; follow rate = fraction choosing that action.",
        },
        "by_dataset": comp,
        "arm_b_minus_arm_a_deltas": comparison_deltas,
        "raw_trace_scope": {
            "n_episode_traces": 2 * len(EXPERIMENT_SEEDS) * 8 * len(DATASETS),
            "raw_root": "raw/eval_raw",
            "policy_probabilities_stored": True,
            "ablation_probabilities_stored_for_arm_b": True,
        },
    }
    (OUT / "policy_utilization_comparison.json").write_text(json.dumps(policy_payload, indent=2) + "\n")

    # seed_level_statistics.json
    seed_payload = {
        "artifact": "STAGE5_SPATIAL_OBSERVATION_INTERVENTION_SEED_LEVEL_STATISTICS",
        "version": "1.0",
        "experiment_id": EXPERIMENT_ID,
        "date": "2026-12-26",
        "seeds": EXPERIMENT_SEEDS,
        "gate_c": {},
        "by_dataset": {},
        "paired_arm_differences_by_seed": {},
        "training_by_seed": {},
    }
    # training seed-level summary
    train = json.load(open(OUT / "training_results.json"))
    seed_payload["training_by_seed"] = {
        "arm_a": {
            str(r["training_seed"]): r for r in train["by_arm"][ARM_A]["per_seed"]
        },
        "arm_b": {str(r["training_seed"]): r for r in train["by_arm"][ARM_B]["per_seed"]},
        "paired_delta_mean_training_episode_total_reward": [
            r for r in train["per_seed_comparison"]
        ],
    }
    for dataset in DATASETS:
        ds = {}
        per_arm = {}
        for arm in ARMS:
            sub = [r for r in rows if r["dataset"] == dataset and r["arm"] == arm]
            seed_map = per_seed_from_rows(sub)
            per_seed_rewards = [seed_map[str(s)]["mean_episode_total_reward"] for s in EXPERIMENT_SEEDS]
            per_arm[arm] = seed_map
            ds[arm] = {
                "per_seed": seed_map,
                "across_seed_summary": {
                    "episode_mean_total_reward": _summary(per_seed_rewards),
                    "episode_discovery_rate": _summary([seed_map[str(s)]["episode_discovery_rate"] for s in EXPERIMENT_SEEDS]),
                    "episode_any_usable_target_occupancy_rate": _summary([seed_map[str(s)]["episode_any_usable_target_occupancy_rate"] for s in EXPERIMENT_SEEDS]),
                    "mean_at_target_usable_steps": _summary([seed_map[str(s)]["mean_at_target_usable_steps"] for s in EXPERIMENT_SEEDS]),
                    "mean_harvest_at_usable_target_reward": _summary([seed_map[str(s)]["mean_harvest_at_usable_target_reward"] for s in EXPERIMENT_SEEDS]),
                    "mean_harvest_at_unusable_target_steps": _summary([seed_map[str(s)]["mean_harvest_at_unusable_target_steps"] for s in EXPERIMENT_SEEDS]),
                    "mean_harvest_frequency": _summary([seed_map[str(s)]["mean_harvest_frequency"] for s in EXPERIMENT_SEEDS]),
                    "mean_approach_action_rate_at_pre_usable_adjacent": _summary([seed_map[str(s)]["mean_approach_action_rate_at_pre_usable_adjacent"] for s in EXPERIMENT_SEEDS]),
                    "mean_follow_raw_M_cue_when_reduces_rate": _summary([seed_map[str(s)]["mean_follow_raw_M_cue_when_reduces_rate"] for s in EXPERIMENT_SEEDS]),
                    "mean_total_variation_zero_ablation": _summary([seed_map[str(s)]["mean_total_variation_zero_ablation"] for s in EXPERIMENT_SEEDS]),
                    "mean_movement_toward_fraction": _summary([seed_map[str(s)]["mean_movement_toward_fraction"] for s in EXPERIMENT_SEEDS]),
                },
                "seeds_ge_gate_c_threshold": int(sum(1 for v in per_seed_rewards if v >= GATE_C_THRESHOLD)),
                "gate_c_passed": bool(sum(1 for v in per_seed_rewards if v >= GATE_C_THRESHOLD) >= GATE_C_SEEDS_REQUIRED),
            }
        ds["paired_delta_arm_b_minus_arm_a_per_seed"] = [
            {
                "training_seed": int(seed),
                "delta_episode_mean_total_reward": per_arm[ARM_B][str(seed)]["mean_episode_total_reward"]
                - per_arm[ARM_A][str(seed)]["mean_episode_total_reward"],
                "delta_episode_discovery_rate": per_arm[ARM_B][str(seed)]["episode_discovery_rate"]
                - per_arm[ARM_A][str(seed)]["episode_discovery_rate"],
                "delta_mean_at_target_usable_steps": per_arm[ARM_B][str(seed)]["mean_at_target_usable_steps"]
                - per_arm[ARM_A][str(seed)]["mean_at_target_usable_steps"],
                "delta_mean_harvest_at_usable_target_reward": per_arm[ARM_B][str(seed)]["mean_harvest_at_usable_target_reward"]
                - per_arm[ARM_A][str(seed)]["mean_harvest_at_usable_target_reward"],
                "delta_follow_raw_M_cue_when_reduces_rate": per_arm[ARM_B][str(seed)]["mean_follow_raw_M_cue_when_reduces_rate"]
                - per_arm[ARM_A][str(seed)]["mean_follow_raw_M_cue_when_reduces_rate"],
            }
            for seed in EXPERIMENT_SEEDS
        ]
        deltas = [x["delta_episode_mean_total_reward"] for x in ds["paired_delta_arm_b_minus_arm_a_per_seed"]]
        ds["paired_delta_summary"] = {
            "mean_delta_episode_total_reward_b_minus_a": _mean(deltas),
            "std_delta_episode_total_reward_b_minus_a": _std(deltas),
            "median_delta_episode_total_reward_b_minus_a": _median(deltas),
            "min_delta": _min(deltas),
            "max_delta": _max(deltas),
            "n_seeds_b_better": int(sum(1 for v in deltas if v > 0)),
            "n_seeds_a_better": int(sum(1 for v in deltas if v < 0)),
        }
        pair = ds["paired_delta_arm_b_minus_arm_a_per_seed"]
        seed_payload["by_dataset"][dataset] = ds
        seed_payload["paired_arm_differences_by_seed"][dataset] = pair
        seed_payload["gate_c"][dataset] = {
            arm: {
                "per_seed_episode_mean_total_reward": [per_arm[arm][str(s)]["mean_episode_total_reward"] for s in EXPERIMENT_SEEDS],
                "seeds_ge_threshold": ds[arm]["seeds_ge_gate_c_threshold"],
                "gate_c_passed": ds[arm]["gate_c_passed"],
                "threshold": GATE_C_THRESHOLD,
                "seeds_required": GATE_C_SEEDS_REQUIRED,
            }
            for arm in ARMS
        }
    (OUT / "seed_level_statistics.json").write_text(json.dumps(seed_payload, indent=2) + "\n")
    print("Wrote training_results.json, evaluation_results.json, policy_utilization_comparison.json, seed_level_statistics.json")


if __name__ == "__main__":
    build_training_results()
    build_all()
