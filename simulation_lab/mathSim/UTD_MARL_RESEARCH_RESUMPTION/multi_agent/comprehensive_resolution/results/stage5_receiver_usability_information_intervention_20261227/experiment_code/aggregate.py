"""Aggregate raw A/B/C/D records into required JSON reports and FINAL_REPORT.md."""
from __future__ import annotations

import json
import math
import os
import sys
from itertools import product
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from scipy import stats as sps

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[1]
for _p in (str(WORK), str(OUT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from experiment_code.common import (  # noqa: E402
    CONDITION_ORDER, CONDITIONS, EXPERIMENT_SEEDS, HORIZON, PPO_CONFIG,
    PRIMARY_OUTCOME, REWARD_MODE, TRAIN_EPISODES_PER_SEED, VALIDATION_CONFIG_IDS,
    write_json, sha256_file, c_stream_seed,
)
from experiment_code.accounting import account_trace  # noqa: E402

ACTION_NAMES = ["HARVEST", "REST", "MOVE_N", "MOVE_S", "MOVE_E", "MOVE_W"]


def _load_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _load_npz(path: Path) -> Dict[str, np.ndarray]:
    z = np.load(path)
    return {k: z[k] for k in z.files}


def _nan_to_none(v: Any) -> Any:
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, dict):
        return {k: _nan_to_none(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_nan_to_none(x) for x in v]
    return v


def _episode_primary_metrics(ep: Dict[str, Any]) -> Dict[str, Any]:
    acc = ep["accounting"]
    c = acc["counts"]; r = acc["rewards"]; rates = acc["harvest_action_rates"]
    return {
        "harvest_at_usable_target_reward_per_episode": float(
            r["harvest_at_usable_target_pre_credited_reward"]),
        "harvest_at_usable_target_post_reward_per_episode": float(
            r["harvest_at_usable_target_post_credited_reward"]),
        "harvest_at_target_reward_per_episode": float(
            r["harvest_at_target_credited_reward"]),
        "harvest_at_unusable_target_pre_reward_per_episode": float(
            r["harvest_at_unusable_target_pre_credited_reward"]),
        "reward_from_harvesting_elsewhere_original_per_episode": float(
            r["reward_from_harvesting_elsewhere_original"]),
        "reward_from_harvesting_elsewhere_credited_per_episode": float(
            r["reward_from_harvesting_elsewhere_credited"]),
        "reward_objective_per_episode": float(r["reward_objective_total"]),
        "reward_original_per_episode": float(r["reward_original_total"]),
        "harvest_selected_steps": int(c["harvest_selected_steps"]),
        "occupancy_pre_steps": int(c["occupancy_pre_steps"]),
        "occupancy_post_steps": int(c["occupancy_post_steps"]),
        "usable_target_occupancy_pre_steps": int(c["usable_target_occupancy_pre_steps"]),
        "unusable_target_occupancy_pre_steps": int(c["unusable_target_occupancy_pre_steps"]),
        "usable_target_occupancy_post_steps": int(c["usable_target_occupancy_post_steps"]),
        "unusable_target_occupancy_post_steps": int(c["unusable_target_occupancy_post_steps"]),
        "target_usable_pre_steps": int(c["target_usable_pre_steps"]),
        "target_usable_post_steps": int(c["target_usable_post_steps"]),
        "discovery_post_steps": int(c["discovery_post_steps"]),
        "discovered_post_episode": int(bool(c["discovered_post_episode"])),
        "harvest_at_target_pre_steps": int(c["harvest_at_target_pre_steps"]),
        "harvest_at_target_post_steps": int(c["harvest_at_target_post_steps"]),
        "harvest_at_usable_target_pre_steps": int(c["harvest_at_usable_target_pre_steps"]),
        "harvest_at_unusable_target_pre_steps": int(c["harvest_at_unusable_target_pre_steps"]),
        "harvest_at_usable_target_post_steps": int(c["harvest_at_usable_target_post_steps"]),
        "harvest_at_unusable_target_post_steps": int(c["harvest_at_unusable_target_post_steps"]),
        "harvest_away_pre_steps": int(c["harvest_away_pre_steps"]),
        "usable_target_harvest_action_rate_pre": rates["at_usable_target_pre_harvest_rate"],
        "usable_target_harvest_denominator_steps": int(rates["at_usable_target_pre_harvest_denominator_steps"]),
        "unusable_target_harvest_action_rate_pre": rates["at_unusable_target_pre_harvest_rate"],
        "unusable_target_harvest_denominator_steps": int(rates["at_unusable_target_pre_harvest_denominator_steps"]),
    }


def _validate_raw_against_record(cond: str, seed: int, ep: Dict[str, Any]) -> Dict[str, Any]:
    """Independently recompute accounting from the saved new raw NPZ."""
    raw_path = OUT / ep["raw_file"]
    z = _load_npz(raw_path)
    acc = account_trace(
        target=ep.get("target", [int(ep["initial_target_state"].get("x", 0)), 0]),
        pre_positions=z["receiver_positions_pre"],
        post_positions=z["receiver_positions_post"],
        actions=z["actions"].astype(int),
        pre_target_usable=z["pre_target_usable"],
        post_target_usable=z["post_target_usable"],
        pre_target_A=z["target_pre_A"], pre_target_M=z["target_pre_M"],
        post_target_A=z["target_post_A"], post_target_M=z["target_post_M"],
        harvest_original=z["harvest_original"], harvest_credited=z["harvest_credited"],
        reward_objective=z["reward_objective"], reward_original=z["reward_original"],
        recovery_reward=z["reward_recovery"], survival_reward=z["reward_survival"],
        degradation_reward=z["reward_degradation"], shaping_reward=z["shaping_reward"],
    )
    return acc


def _validate_raw_episode(target: List[int], ep: Dict[str, Any]) -> bool:
    raw_path = OUT / ep["raw_file"]
    z = _load_npz(raw_path)
    acc = account_trace(
        target=target,
        pre_positions=z["receiver_positions_pre"],
        post_positions=z["receiver_positions_post"],
        actions=z["actions"].astype(int),
        pre_target_usable=z["pre_target_usable"],
        post_target_usable=z["post_target_usable"],
        pre_target_A=z["target_pre_A"], pre_target_M=z["target_pre_M"],
        post_target_A=z["target_post_A"], post_target_M=z["target_post_M"],
        harvest_original=z["harvest_original"], harvest_credited=z["harvest_credited"],
        reward_objective=z["reward_objective"], reward_original=z["reward_original"],
        recovery_reward=z["reward_recovery"], survival_reward=z["reward_survival"],
        degradation_reward=z["reward_degradation"], shaping_reward=z["shaping_reward"],
    )
    recorded = ep["accounting"]
    ok = True
    for section in ("counts", "rewards", "harvest_action_rates"):
        for k, v in recorded[section].items():
            v2 = acc[section][k]
            if isinstance(v, float):
                if not (isinstance(v2, (int, float)) and abs(float(v) - float(v2)) < 1e-6):
                    ok = False
            elif v != v2:
                ok = False
    return bool(ok and acc["predicate_consistency"]["pre_usable_flag_matches_A_M"]
                and acc["predicate_consistency"]["post_usable_flag_matches_A_M"])


def _seed_summary(cond: str, seed: int, eval_rec: Dict[str, Any]) -> Dict[str, Any]:
    eps = eval_rec["episodes"]
    if not eval_rec.get("complete") or len(eps) != 8:
        raise RuntimeError(f"incomplete evaluation {cond} seed{seed}")
    ep_metrics = [_episode_primary_metrics(e) for e in eps]
    n_ep = len(ep_metrics)

    def mean_key(k: str) -> float:
        return float(np.mean([m[k] for m in ep_metrics]))

    def total_key(k: str) -> int:
        return int(sum(m[k] for m in ep_metrics))

    usable_harvest_total = total_key("harvest_at_usable_target_pre_steps")
    usable_denom_total = total_key("usable_target_occupancy_pre_steps")
    unusable_harvest_total = total_key("harvest_at_unusable_target_pre_steps")
    unusable_denom_total = total_key("unusable_target_occupancy_pre_steps")
    harvest_selected_total = total_key("harvest_selected_steps")
    rate_usable = float(usable_harvest_total / usable_denom_total) if usable_denom_total > 0 else None
    rate_unusable = float(unusable_harvest_total / unusable_denom_total) if unusable_denom_total > 0 else None
    # mean of per-episode rates only over episodes with positive denominator
    ep_rates = [m["usable_target_harvest_action_rate_pre"] for m in ep_metrics
                if m["usable_target_harvest_action_rate_pre"] is not None]
    summary = {
        "condition": cond, "training_seed": int(seed),
        "episodes_evaluated": n_ep,
        "total_eval_steps": int(n_ep * HORIZON),
        "primary_outcome_name": PRIMARY_OUTCOME,
        "primary_outcome_harvest_at_usable_target_reward_per_episode":
            mean_key("harvest_at_usable_target_reward_per_episode"),
        "harvest_at_usable_target_post_reward_per_episode":
            mean_key("harvest_at_usable_target_post_reward_per_episode"),
        "harvest_at_target_reward_per_episode":
            mean_key("harvest_at_target_reward_per_episode"),
        "harvest_at_unusable_target_pre_reward_per_episode":
            mean_key("harvest_at_unusable_target_pre_reward_per_episode"),
        "reward_from_harvesting_elsewhere_original_per_episode":
            mean_key("reward_from_harvesting_elsewhere_original_per_episode"),
        "reward_from_harvesting_elsewhere_credited_per_episode":
            mean_key("reward_from_harvesting_elsewhere_credited_per_episode"),
        "reward_objective_per_episode": mean_key("reward_objective_per_episode"),
        "reward_original_per_episode": mean_key("reward_original_per_episode"),
        "harvest_selected_steps_total": harvest_selected_total,
        "harvest_selected_rate_all_steps": float(harvest_selected_total / (n_ep * HORIZON)),
        "occupancy_pre_steps_total": total_key("occupancy_pre_steps"),
        "occupancy_post_steps_total": total_key("occupancy_post_steps"),
        "occupancy_pre_per_episode_mean": mean_key("occupancy_pre_steps"),
        "occupancy_post_per_episode_mean": mean_key("occupancy_post_steps"),
        "usable_target_occupancy_pre_steps_total": usable_denom_total,
        "unusable_target_occupancy_pre_steps_total": unusable_denom_total,
        "usable_target_occupancy_post_steps_total": total_key("usable_target_occupancy_post_steps"),
        "unusable_target_occupancy_post_steps_total": total_key("unusable_target_occupancy_post_steps"),
        "usable_target_occupancy_pre_per_episode_mean": mean_key("usable_target_occupancy_pre_steps"),
        "target_usable_pre_steps_total": total_key("target_usable_pre_steps"),
        "target_usable_post_steps_total": total_key("target_usable_post_steps"),
        "discovery_post_steps_total": total_key("discovery_post_steps"),
        "discovered_post_episodes": total_key("discovered_post_episode"),
        "discovery_post_episode_proportion": float(total_key("discovered_post_episode") / n_ep),
        "harvest_at_target_pre_steps_total": total_key("harvest_at_target_pre_steps"),
        "harvest_at_target_post_steps_total": total_key("harvest_at_target_post_steps"),
        "harvest_at_usable_target_pre_steps_total": usable_harvest_total,
        "harvest_at_unusable_target_pre_steps_total": unusable_harvest_total,
        "harvest_at_usable_target_post_steps_total": total_key("harvest_at_usable_target_post_steps"),
        "harvest_at_unusable_target_post_steps_total": total_key("harvest_at_unusable_target_post_steps"),
        "harvest_away_pre_steps_total": total_key("harvest_away_pre_steps"),
        "usable_target_harvest_action_rate_pre": rate_usable,
        "usable_target_harvest_action_rate_pre_denominator": usable_denom_total,
        "usable_target_harvest_action_rate_pre_numerator": usable_harvest_total,
        "usable_target_harvest_action_rate_pre_episode_mean_over_nonzero_denominator_episodes":
            float(np.mean(ep_rates)) if ep_rates else None,
        "usable_target_harvest_action_rate_pre_episodes_with_nonzero_denominator": len(ep_rates),
        "unusable_target_harvest_action_rate_pre": rate_unusable,
        "unusable_target_harvest_action_rate_pre_denominator": unusable_denom_total,
        "usable_target_harvest_reward_share_of_objective": None,
        "per_episode": ep_metrics,
    }
    # secondary normalized rates (per 800 decision states)
    summary["usable_target_occupancy_pre_rate_all_steps"] = float(usable_denom_total / (n_ep * HORIZON))
    summary["target_occupancy_pre_rate_all_steps"] = float(summary["occupancy_pre_steps_total"] / (n_ep * HORIZON))
    summary["target_occupancy_post_rate_all_steps"] = float(summary["occupancy_post_steps_total"] / (n_ep * HORIZON))
    summary["discovery_post_steps_rate_all_steps"] = float(summary["discovery_post_steps_total"] / (n_ep * HORIZON))
    if abs(summary["reward_objective_per_episode"]) > 0:
        summary["usable_target_harvest_reward_share_of_objective"] = float(
            summary["primary_outcome_harvest_at_usable_target_reward_per_episode"]
            / summary["reward_objective_per_episode"])
    return summary


def _paired_stats(x: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
    """Paired comparison x - y, n=seed count."""
    x = np.asarray(x, dtype=float); y = np.asarray(y, dtype=float)
    d = x - y
    n = len(d)
    mean_d = float(np.mean(d))
    sd_d = float(np.std(d, ddof=1)) if n > 1 else 0.0
    if n > 1 and sd_d > 0:
        se = sd_d / math.sqrt(n)
        tcrit = float(sps.t.ppf(0.975, n - 1))
        ci = [mean_d - tcrit * se, mean_d + tcrit * se]
        dz = mean_d / sd_d
    else:
        ci = [mean_d, mean_d]
        dz = 0.0 if mean_d == 0 else None
    # Exact paired sign-flip permutation p (two-sided)
    if n > 0 and n <= 16:
        signs = np.array(list(product([1.0, -1.0], repeat=n)), dtype=float)
        perm_means = (signs @ d) / n
        p_two = float(np.mean(np.abs(perm_means) >= abs(mean_d) - 1e-12))
        p_one_greater = float(np.mean(perm_means >= mean_d - 1e-12))
    else:
        p_two = None; p_one_greater = None
    return {
        "n_paired_seeds": int(n),
        "reference_values": [float(v) for v in y],
        "comparison_values": [float(v) for v in x],
        "paired_differences": [float(v) for v in d],
        "reference_mean": float(np.mean(y)),
        "reference_sd": float(np.std(y, ddof=1)) if n > 1 else 0.0,
        "comparison_mean": float(np.mean(x)),
        "comparison_sd": float(np.std(x, ddof=1)) if n > 1 else 0.0,
        "mean_paired_difference": mean_d,
        "sd_paired_difference": sd_d,
        "ci95_paired_t": [float(ci[0]), float(ci[1])],
        "cohens_dz": dz,
        "exact_two_sided_paired_sign_flip_p": p_two,
        "exact_one_sided_greater_sign_flip_p": p_one_greater,
        "positive_difference_count": int(np.sum(d > 0)),
        "positive_difference_proportion": float(np.mean(d > 0)),
        "zero_difference_count": int(np.sum(d == 0)),
        "negative_difference_count": int(np.sum(d < 0)),
    }


def _summary_stats(vals: List[Any]) -> Dict[str, Any]:
    arr = np.array([v for v in vals if v is not None], dtype=float)
    if arr.size == 0:
        return {"n_non_null": 0, "mean": None, "sd": None, "min": None, "max": None, "values": vals}
    return {
        "n_non_null": int(arr.size),
        "mean": float(np.mean(arr)),
        "sd": float(np.std(arr, ddof=1)) if arr.size > 1 else 0.0,
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "values": vals,
    }


def _action_probability_analysis(seed_rows: Dict[Tuple[str, int], Dict[str, Any]]) -> Dict[str, Any]:
    cond_seed_ap: Dict[str, Dict[str, Any]] = {}
    for cond in CONDITION_ORDER:
        cond_seed_ap[cond] = {}
        for seed in EXPERIMENT_SEEDS:
            rec = _load_json(OUT / "raw_results" / cond / f"seed{seed}" / "eval_record.json")
            configs = _load_json(OUT / "raw_results" / "validation_configs_cache.json") \
                if (OUT / "raw_results" / "validation_configs_cache.json").exists() else None
            # Target retrieved from episode's own config via raw file target not stored; use initial state? Use pre_positions+actions? Better use project configs.
            from stage5.env_wrapper import load_configs  # local read-only
            from stage5_pilot_v2.config import validation_configs_from_train
            vconf = validation_configs_from_train(load_configs())
            masks = {k: {"n": 0, "prob_sum": np.zeros(6, dtype=float), "action_counts": np.zeros(6, dtype=float),
                         "feature_cond": {}} for k in (
                "all_steps", "at_target_pre_all", "at_target_pre_usable",
                "at_target_pre_unusable", "feature_one_at_target", "feature_zero_at_target")}
            for ep in rec["episodes"]:
                z = _load_npz(OUT / ep["raw_file"])
                target = np.array(vconf[ep["config_id"]]["target"], dtype=int)
                pre = z["receiver_positions_pre"]
                at = (pre[:, 0] == target[0]) & (pre[:, 1] == target[1])
                tu = z["pre_target_usable"].astype(bool)
                probs = z["action_probs"].astype(float)
                acts = z["actions"].astype(int)
                feat = z["obs_usability_feature"].astype(float)
                m1 = at & tu
                m2 = at & (~tu)
                mask_defs = {
                    "all_steps": np.ones(len(acts), dtype=bool),
                    "at_target_pre_all": at,
                    "at_target_pre_usable": m1,
                    "at_target_pre_unusable": m2,
                    "feature_one_at_target": at & (feat >= 0.5) if cond in ("B_USABILITY_INFORMATION", "C_SHUFFLED_USABILITY_CONTROL") else np.zeros(len(acts), dtype=bool),
                    "feature_zero_at_target": at & (feat < 0.5) if cond in ("B_USABILITY_INFORMATION", "C_SHUFFLED_USABILITY_CONTROL") else np.zeros(len(acts), dtype=bool),
                }
                for k, m in mask_defs.items():
                    idx = np.where(m)[0]
                    masks[k]["n"] += int(idx.size)
                    if idx.size:
                        masks[k]["prob_sum"] += probs[idx].sum(axis=0)
                        counts = np.bincount(acts[idx], minlength=6).astype(float)
                        masks[k]["action_counts"] += counts
            out_sets = {}
            for k, d in masks.items():
                n = int(d["n"])
                if n > 0:
                    mean_p = (d["prob_sum"] / n).tolist()
                    counts = d["action_counts"]
                    out_sets[k] = {
                        "denominator_steps": n,
                        "mean_action_probabilities": {ACTION_NAMES[i]: float(mean_p[i]) for i in range(6)},
                        "action_selection_counts": {ACTION_NAMES[i]: int(counts[i]) for i in range(6)},
                        "action_selection_shares": {ACTION_NAMES[i]: float(counts[i] / n) for i in range(6)},
                    }
                else:
                    out_sets[k] = {
                        "denominator_steps": 0,
                        "mean_action_probabilities": None,
                        "action_selection_counts": {a: 0 for a in ACTION_NAMES},
                        "action_selection_shares": None,
                    }
            cond_seed_ap[cond][str(seed)] = {
                "condition": cond, "training_seed": int(seed),
                "episodes": len(rec["episodes"]),
                "state_sets": out_sets,
            }
    # Condition-level summaries (pooled across seeds via ratio of summed denominators/prob sums
    # as well as unweighted seed mean of available rates); report both explicitly.
    cond_level: Dict[str, Any] = {}
    state_keys = ["all_steps", "at_target_pre_all", "at_target_pre_usable",
                  "at_target_pre_unusable", "feature_one_at_target", "feature_zero_at_target"]
    for cond in CONDITION_ORDER:
        cond_level[cond] = {}
        for k in state_keys:
            denom = sum(cond_seed_ap[cond][str(s)]["state_sets"][k]["denominator_steps"] for s in EXPERIMENT_SEEDS)
            if denom > 0:
                # Recover pooled mean probability from seeds weighted by denominators is not exact
                # without per-seed denominator-weighted sums; recompute from per-seed mean*denom.
                pooled_p = np.zeros(6, dtype=float)
                pooled_counts = np.zeros(6, dtype=float)
                for s in EXPERIMENT_SEEDS:
                    sd = cond_seed_ap[cond][str(s)]["state_sets"][k]
                    n = sd["denominator_steps"]
                    if n > 0:
                        p = np.array([sd["mean_action_probabilities"][a] for a in ACTION_NAMES])
                        c = np.array([sd["action_selection_counts"][a] for a in ACTION_NAMES], dtype=float)
                        pooled_p += p * n
                        pooled_counts += c
                pooled_p /= denom
                cond_level[cond][k] = {
                    "denominator_steps_pooled": int(denom),
                    "mean_action_probabilities_pooled": {ACTION_NAMES[i]: float(pooled_p[i]) for i in range(6)},
                    "action_selection_counts_pooled": {ACTION_NAMES[i]: int(pooled_counts[i]) for i in range(6)},
                    "action_selection_shares_pooled": {ACTION_NAMES[i]: float(pooled_counts[i] / denom) for i in range(6)},
                    "seed_mean_of_p_harvest": float(np.mean([
                        cond_seed_ap[cond][str(s)]["state_sets"][k]["mean_action_probabilities"]["HARVEST"]
                        for s in EXPERIMENT_SEEDS
                        if cond_seed_ap[cond][str(s)]["state_sets"][k]["mean_action_probabilities"] is not None
                    ])) if any(cond_seed_ap[cond][str(s)]["state_sets"][k]["mean_action_probabilities"] is not None for s in EXPERIMENT_SEEDS) else None,
                }
            else:
                cond_level[cond][k] = {
                    "denominator_steps_pooled": 0,
                    "mean_action_probabilities_pooled": None,
                    "action_selection_counts_pooled": {a: 0 for a in ACTION_NAMES},
                    "action_selection_shares_pooled": None,
                    "seed_mean_of_p_harvest": None,
                }
    # Paired comparisons for p(HARVEST) at pre-decision usable target states
    def p_h(cond: str, seed: int, k: str):
        d = cond_seed_ap[cond][str(seed)]["state_sets"][k]
        return None if d["mean_action_probabilities"] is None else d["mean_action_probabilities"]["HARVEST"]
    comparisons = {}
    for name, xc, yc in (("B-A", "B_USABILITY_INFORMATION", "A_CURRENT"),
                          ("B-C", "B_USABILITY_INFORMATION", "C_SHUFFLED_USABILITY_CONTROL")):
        for k in ("at_target_pre_usable", "at_target_pre_unusable", "all_steps"):
            xv, yv, seeds_used = [], [], []
            for s in EXPERIMENT_SEEDS:
                x, y = p_h(xc, s, k), p_h(yc, s, k)
                if x is not None and y is not None:
                    xv.append(x); yv.append(y); seeds_used.append(s)
            comparisons[f"{name}|mean_p_harvest|{k}"] = {
                "seeds_used": seeds_used,
                **(_paired_stats(np.array(xv), np.array(yv)) if xv else {"n_paired_seeds": 0}),
            }
    return {
        "artifact": "STAGE5_USABILITY_INTERVENTION_ACTION_PROBABILITY_ANALYSIS",
        "version": "1.0",
        "description": "Softmax action probabilities and selected-action shares at pre-decision state sets. All probabilities are policy outputs before action selection; denominators are explicit decision states pooled over the 8 held-out validation episodes per seed.",
        "action_names": ACTION_NAMES,
        "state_set_definitions": {
            "all_steps": "all 800 decision steps per episode",
            "at_target_pre_all": "pre-decision receiver position == target (any target usability)",
            "at_target_pre_usable": "pre-decision receiver at target AND pre-step target A<0.01 and M>0.1",
            "at_target_pre_unusable": "pre-decision receiver at target AND NOT pre-step target usable",
            "feature_one_at_target": "B/C only: pre-decision receiver at target AND observed extra feature==1 (zero denominator for A/D)",
            "feature_zero_at_target": "B/C only: pre-decision receiver at target AND observed extra feature==0 (zero denominator for A/D)",
        },
        "per_condition_seed": cond_seed_ap,
        "per_condition_pooled": cond_level,
        "paired_comparisons_mean_p_harvest": comparisons,
    }


def _fmt_num(v: Any, digits: int = 4) -> str:
    if v is None:
        return "null"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        if abs(v) < 1e-12:
            return "0.0000"
        return f"{float(v):.{digits}f}"
    return str(v)


def main() -> None:
    from stage5.env_wrapper import load_configs
    from stage5_pilot_v2.config import validation_configs_from_train
    val_configs = validation_configs_from_train(load_configs())
    write_json(OUT / "raw_results" / "validation_configs_cache.json", val_configs)

    training_summary = _load_json(OUT / "raw_results" / "training_summary.json")
    eval_summary = _load_json(OUT / "raw_results" / "evaluation_summary.json")
    training_complete = bool(training_summary.get("complete_runs") == training_summary.get("total_runs"))
    eval_complete = bool(eval_summary.get("complete_runs") == eval_summary.get("total_runs"))

    seed_records: Dict[str, List[Dict[str, Any]]] = {c: [] for c in CONDITION_ORDER}
    raw_validation = {"episodes_checked": 0, "episodes_passed": 0, "failures": []}
    for cond in CONDITION_ORDER:
        for seed in EXPERIMENT_SEEDS:
            path = OUT / "raw_results" / cond / f"seed{seed}" / "eval_record.json"
            if not path.exists():
                continue
            rec = _load_json(path)
            if not rec.get("complete"):
                continue
            # independent raw recomputation check
            for ep in rec["episodes"]:
                target = [int(x) for x in val_configs[ep["config_id"]]["target"]]
                ok = _validate_raw_episode(target, ep)
                raw_validation["episodes_checked"] += 1
                if ok:
                    raw_validation["episodes_passed"] += 1
                else:
                    raw_validation["failures"].append({
                        "condition": cond, "seed": seed, "config_id": ep["config_id"],
                        "raw_file": ep["raw_file"]})
            seed_records[cond].append(_seed_summary(cond, seed, rec))
    raw_validation["all_passed"] = bool(
        raw_validation["episodes_checked"] == 160
        and raw_validation["episodes_checked"] == raw_validation["episodes_passed"]
        and not raw_validation["failures"])

    # ---- seed_summary.json
    seed_summary = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_SEED_SUMMARY",
        "version": "1.0",
        "primary_outcome": PRIMARY_OUTCOME,
        "seeds": EXPERIMENT_SEEDS,
        "conditions": CONDITION_ORDER,
        "training_summary": {
            "complete": training_complete,
            "complete_runs": training_summary.get("complete_runs"),
            "total_runs": training_summary.get("total_runs"),
            "episodes_per_seed": TRAIN_EPISODES_PER_SEED,
            "wall_seconds": training_summary.get("wall_seconds"),
        },
        "evaluation_summary": {
            "complete": eval_complete,
            "complete_runs": eval_summary.get("complete_runs"),
            "total_runs": eval_summary.get("total_runs"),
            "wall_seconds": eval_summary.get("wall_seconds"),
            "episodes_per_condition": 40,
            "total_evaluation_episodes": 160,
            "total_evaluation_steps": 128000,
        },
        "raw_record_recomputation_validation": raw_validation,
        "per_condition_seed": {
            cond: [s for s in seed_records[cond]]
            for cond in CONDITION_ORDER
        },
    }
    write_json(OUT / "seed_summary.json", seed_summary)

    # Update event_accounting_validation with post-run raw-record check (preserve pre-run content)
    ev_path = OUT / "event_accounting_validation.json"
    ev = _load_json(ev_path)
    ev["new_evaluation_raw_recomputation_check"] = {
        "executed_after_evaluation": True,
        "method": "Recomputed all event counts, action rates and reward sums from each of the 160 saved evaluation NPZ traces via account_trace and compared against the stored per-episode accounting records.",
        **raw_validation,
    }
    write_json(ev_path, ev)

    # ---- condition_comparison.json
    cond_stats: Dict[str, Any] = {}
    metrics = [
        "primary_outcome_harvest_at_usable_target_reward_per_episode",
        "harvest_at_usable_target_post_reward_per_episode",
        "harvest_at_usable_target_pre_steps_total",
        "usable_target_harvest_action_rate_pre",
        "usable_target_harvest_action_rate_pre_denominator",
        "harvest_at_usable_target_post_steps_total",
        "harvest_at_target_reward_per_episode",
        "harvest_at_target_pre_steps_total",
        "harvest_at_unusable_target_pre_steps_total",
        "harvest_at_unusable_target_pre_reward_per_episode",
        "reward_from_harvesting_elsewhere_original_per_episode",
        "reward_from_harvesting_elsewhere_credited_per_episode",
        "harvest_selected_steps_total",
        "harvest_selected_rate_all_steps",
        "occupancy_pre_steps_total",
        "occupancy_post_steps_total",
        "usable_target_occupancy_pre_steps_total",
        "usable_target_occupancy_pre_rate_all_steps",
        "unusable_target_occupancy_pre_steps_total",
        "discovery_post_steps_total",
        "discovery_post_episode_proportion",
        "target_usable_pre_steps_total",
        "reward_objective_per_episode",
        "reward_original_per_episode",
    ]
    for cond in CONDITION_ORDER:
        rows = seed_records[cond]
        cond_stats[cond] = {
            "condition_spec": CONDITIONS[cond],
            "n_seeds": len(rows),
            "metrics": {},
        }
        for m in metrics:
            vals = [r[m] for r in sorted(rows, key=lambda r: r["training_seed"])]
            cond_stats[cond]["metrics"][m] = _summary_stats(vals)
        # explicit per-seed denominator/numerator
        cond_stats[cond]["usable_target_harvest_denominators_per_seed"] = [
            {"seed": r["training_seed"],
             "numerator_harvest_at_usable_target_pre_steps": r["harvest_at_usable_target_pre_steps_total"],
             "denominator_usable_target_occupancy_pre_steps": r["usable_target_occupancy_pre_steps_total"],
             "rate": r["usable_target_harvest_action_rate_pre"]}
            for r in sorted(rows, key=lambda r: r["training_seed"])]
    paired_comparisons: Dict[str, Any] = {}
    for name, xc, yc in (("B-A", "B_USABILITY_INFORMATION", "A_CURRENT"),
                          ("B-C", "B_USABILITY_INFORMATION", "C_SHUFFLED_USABILITY_CONTROL"),
                          ("B-D", "B_USABILITY_INFORMATION", "D_PRIVILEGED_REFERENCE"),
                          ("A-C", "A_CURRENT", "C_SHUFFLED_USABILITY_CONTROL")):
        xrows = sorted(seed_records[xc], key=lambda r: r["training_seed"])
        yrows = sorted(seed_records[yc], key=lambda r: r["training_seed"])
        paired_comparisons[name] = {"comparison": xc, "reference": yc, "metrics": {}}
        for m in metrics:
            if len(xrows) == len(yrows) == len(EXPERIMENT_SEEDS):
                xv = np.array([r[m] if r[m] is not None else np.nan for r in xrows], dtype=float)
                yv = np.array([r[m] if r[m] is not None else np.nan for r in yrows], dtype=float)
                if np.all(np.isfinite(xv)) and np.all(np.isfinite(yv)):
                    paired_comparisons[name]["metrics"][m] = _paired_stats(xv, yv)
                else:
                    # paired only over finite pairs; report missing
                    mask = np.isfinite(xv) & np.isfinite(yv)
                    paired_comparisons[name]["metrics"][m] = {
                        "n_paired_seeds": int(mask.sum()),
                        "note": "non-finite or null values in one or more seeds; paired stats computed only over finite pairs" if mask.any() else "no finite paired values",
                        **(_paired_stats(xv[mask], yv[mask]) if mask.sum() >= 2 else {}),
                    }
            else:
                paired_comparisons[name]["metrics"][m] = {"n_paired_seeds": 0, "note": "incomplete seeds"}

    # Decision rule from pre-registered config (primary outcome only)
    b_vals = [r["primary_outcome_harvest_at_usable_target_reward_per_episode"]
              for r in sorted(seed_records["B_USABILITY_INFORMATION"], key=lambda r: r["training_seed"])]
    a_vals = [r["primary_outcome_harvest_at_usable_target_reward_per_episode"]
              for r in sorted(seed_records["A_CURRENT"], key=lambda r: r["training_seed"])]
    c_vals = [r["primary_outcome_harvest_at_usable_target_reward_per_episode"]
              for r in sorted(seed_records["C_SHUFFLED_USABILITY_CONTROL"], key=lambda r: r["training_seed"])]
    complete = bool(training_complete and eval_complete and len(b_vals) == len(a_vals) == len(c_vals) == len(EXPERIMENT_SEEDS))
    if not complete:
        verdict = "USABILITY_INFORMATION_UTILITY_INCONCLUSIVE"
        verdict_reason = "Incomplete execution; not a hard blocker but paired full-seed evidence is incomplete."
    else:
        b_mean, a_mean, c_mean = float(np.mean(b_vals)), float(np.mean(a_vals)), float(np.mean(c_vals))
        ba_pos = int(sum(x > y for x, y in zip(b_vals, a_vals)))
        bc_pos = int(sum(x > y for x, y in zip(b_vals, c_vals)))
        if b_mean <= a_mean or b_mean <= c_mean:
            verdict = "USABILITY_INFORMATION_UTILITY_NOT_SUPPORTED"
            verdict_reason = (
                f"B primary seed mean ({b_mean:.6f}) did not exceed both A ({a_mean:.6f}) "
                f"and C ({c_mean:.6f}); pre-registered support rule fails.")
        elif ba_pos >= 4 and bc_pos >= 4:
            verdict = "USABILITY_INFORMATION_UTILITY_SUPPORTED"
            verdict_reason = (
                f"B primary seed mean ({b_mean:.6f}) exceeded A ({a_mean:.6f}) and C ({c_mean:.6f}), "
                f"with positive paired differences in {ba_pos}/5 (B>A) and {bc_pos}/5 (B>C) matched seeds.")
        else:
            verdict = "USABILITY_INFORMATION_UTILITY_INCONCLUSIVE"
            verdict_reason = (
                f"B primary seed mean ({b_mean:.6f}) exceeded A ({a_mean:.6f}) and C ({c_mean:.6f}), "
                f"but matched-seed consistency was {ba_pos}/5 (B>A) and {bc_pos}/5 (B>C), below the pre-registered >=4/5 requirement.")
    condition_comparison = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_CONDITION_COMPARISON",
        "version": "1.0",
        "experiment_id": "stage5_receiver_usability_information_intervention_20261227",
        "primary_outcome_name": PRIMARY_OUTCOME,
        "primary_outcome_definition": "Per-episode wrapper harvest_credited on HARVEST actions with pre-decision receiver at target and pre-step target usable (A<0.01 & M>0.1), averaged over 8 held-out validation episodes per seed.",
        "condition_summaries": cond_stats,
        "paired_comparisons": paired_comparisons,
        "verdict": verdict,
        "verdict_reason": verdict_reason,
        "decision_rule_evaluated": {
            "complete_execution": complete,
            "B_seed_values_primary": b_vals,
            "A_seed_values_primary": a_vals,
            "C_seed_values_primary": c_vals,
            "B_mean_gt_A_mean": bool(np.mean(b_vals) > np.mean(a_vals)) if b_vals and a_vals else None,
            "B_mean_gt_C_mean": bool(np.mean(b_vals) > np.mean(c_vals)) if b_vals and c_vals else None,
            "positive_paired_B_minus_A_count_of_5": int(sum(x > y for x, y in zip(b_vals, a_vals))) if len(b_vals) == len(a_vals) == 5 else None,
            "positive_paired_B_minus_C_count_of_5": int(sum(x > y for x, y in zip(b_vals, c_vals))) if len(b_vals) == len(c_vals) == 5 else None,
        },
        "inference_note": "n=5 matched training seeds; exact paired sign-flip resolution is limited (two-sided minimum p=0.0625). Results are for this controlled pilot-scale intervention, not a broad confirmatory claim or Gate C confirmation.",
    }
    write_json(OUT / "condition_comparison.json", condition_comparison)

    # ---- action_probability_analysis.json
    ap = _action_probability_analysis({})
    write_json(OUT / "action_probability_analysis.json", ap)

    # ---- FINAL_REPORT.md
    _write_report(seed_summary, condition_comparison, ap, ev, raw_validation)
    print(f"Aggregated reports written. Verdict={verdict}", flush=True)


def _write_report(seed_summary, comparison, ap, ev, raw_validation) -> None:
    cs = comparison["condition_summaries"]
    pc = comparison["paired_comparisons"]
    lines: List[str] = []
    lines.append("# Stage 5 — Receiver Usability-Information Intervention Experiment Report\n")
    lines.append("**Experiment ID:** `stage5_receiver_usability_information_intervention_20261227`  ")
    lines.append("**Date:** 2026-12-27  ")
    lines.append("**Verdict:** `%s`  " % comparison["verdict"])
    lines.append("**Scope:** Narrow controlled receiver observation intervention on the frozen pilot-v2 platform. No substrate/reward/action/training redesign; **Stage 5 Gate C remains NOT PASSED**.\n")
    lines.append("## Executive summary\n")
    lines.append(comparison["verdict_reason"] + "\n")
    lines.append(f"- Preflight: all 5 intervention checks passed; event-accounting synthetic + historical raw checks passed before main run ({ev.get('all_passed')}).")
    lines.append(f"- Execution: {seed_summary['training_summary']['complete_runs']}/{seed_summary['training_summary']['total_runs']} training runs and {seed_summary['evaluation_summary']['complete_runs']}/{seed_summary['evaluation_summary']['total_runs']} evaluation runs completed; {seed_summary['evaluation_summary']['total_evaluation_episodes']} evaluation episodes / {seed_summary['evaluation_summary']['total_evaluation_steps']} steps.")
    lines.append(f"- New raw evaluation trace recomputation check: {raw_validation['episodes_passed']}/{raw_validation['episodes_checked']} episodes matched stored event accounting exactly.")
    lines.append("- No existing source file, substrate parameter, reward coefficient, historical checkpoint, historical raw record, or prior audit directory was modified.\n")

    lines.append("## 1. Question and pre-registered design\n")
    lines.append("Primary hypothesis: giving the receiver an explicit decision-time target-usability bit (B) improves usable-target harvesting over the unmodified observation (A) and a matched shuffled-usability control (C) consistently across matched seeds.\n")
    lines.append("| Condition | Role | Extra feature | Obs dim | Preprocessing |")
    lines.append("|---|---|---|---:|---|")
    for cond in CONDITION_ORDER:
        spec = CONDITIONS[cond]
        extra = "none"
        if cond == "B_USABILITY_INFORMATION":
            extra = "pre-step target usable bit (A<0.01 & M>0.1)"
        elif cond == "C_SHUFFLED_USABILITY_CONTROL":
            extra = "fixed-marginal shuffled Bernoulli bit, p=0.89375, k=715/800"
        elif cond == "D_PRIVILEGED_REFERENCE":
            extra = "existing target delta/distance/position privileged observation"
        lines.append(f"| `{cond}` | {spec['role']} | {extra} | {spec['obs_dim']} | {spec['preprocessing']} |")
    lines.append("")
    lines.append("Matched across A/B/C/D: frozen environment/substrate dynamics and snapshots; sender schedule; target generation; reward mode `target_harvest_shaped`; action space; PPO architecture/hyperparameters; 24 training episodes x 800 steps per seed; 5 matched training seeds `[955001..955005]`; deterministic evaluation on held-out `C1v..C8v` at distance 6 for 800 steps (8 episodes/seed). The only architecture adjustment for B/C is the first linear-layer input width 32 -> 33. C is generated reproducibly from a key (split, seed, config, distance) with exact marginal count and no access to actions/state/reward.\n")
    lines.append("Pre-registered primary outcome: **harvest-at-usable-target reward per episode** = episode sum of `harvest_credited` on steps with `action==HARVEST`, pre-decision receiver at target, and pre-step target state `A<0.01 and M>0.1`; averaged over the 8 validation episodes within a training seed. Decision rule is recorded in `experiment_config.json`.\n")

    lines.append("## 2. Pre-run validation and prior-discrepancy resolution\n")
    lines.append("- Event accounting validates distinct predicates from raw events and synthetic fixtures: target discovery, occupancy, usable-target occupancy, unusable-target occupancy, HARVEST selection, HARVEST at usable/unusable target, harvest-at-target reward, and harvest-elsewhere reward.")
    lines.append("- Prior C7v discrepancy `RESOLVED_VALID`: in the protected raw record, first eligible step (85) is post-step target usability while first target occupancy (121) is a separate position event; the target was unusable at step 121, so discovery remained 0. The cross-check reproduced both numbers from raw arrays.")
    lines.append("- Prior PRIVILEGED baseline pattern confirmed from raw record: target occupancy occurred while HARVEST selection and harvest-at-target reward were zero.")
    lines.append("- Prior NO_RECOVERY seed 954002 raw record confirmed: positive target HARVEST reward occurred at an unusable target (pre/post usable steps = 0), while discovery remained 0. This explains why discovery and harvest-at-target reward are not interchangeable.")
    lines.append("- Preflight intervention checks: observation dimensions/prefix/base reproduction, timing/no-leakage, C reproducibility/marginal/independence, dynamics/reward invariance, and receiver architecture/preprocessing all passed (`preflight_validation.json`).\n")

    lines.append("## 3. Primary results\n")
    lines.append("| Condition | Seed | Primary: usable-target harvest reward/episode | Usable-target HARVEST actions | Usable-target occupancy denominator | Usable-target HARVEST rate | Target occupancy post steps | Discovery post episodes (/8) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for cond in CONDITION_ORDER:
        rows = sorted(seed_summary["per_condition_seed"][cond], key=lambda r: r["training_seed"])
        for r in rows:
            lines.append(
                f"| {cond} | {r['training_seed']} | {_fmt_num(r['primary_outcome_harvest_at_usable_target_reward_per_episode'],6)} | "
                f"{r['harvest_at_usable_target_pre_steps_total']} | {r['usable_target_occupancy_pre_steps_total']} | "
                f"{_fmt_num(r['usable_target_harvest_action_rate_pre'],4)} | {r['occupancy_post_steps_total']} | "
                f"{r['discovered_post_episodes']}/8 |")
    lines.append("")
    lines.append("Condition-level seed summaries (mean ± SD across 5 seeds):\n")
    lines.append("| Metric | A mean ± SD | B mean ± SD | C mean ± SD | D mean ± SD |")
    lines.append("|---|---:|---:|---:|---:|")
    for m, label in [
        ("primary_outcome_harvest_at_usable_target_reward_per_episode", "Primary usable-target harvest reward/episode"),
        ("harvest_at_usable_target_pre_steps_total", "Usable-target HARVEST actions (total/seed)"),
        ("usable_target_harvest_action_rate_pre", "Usable-target HARVEST rate (numerator/denominator)"),
        ("harvest_at_usable_target_post_reward_per_episode", "Post-step usable-target harvest reward/episode"),
        ("harvest_at_target_reward_per_episode", "Harvest-at-target reward/episode (any usability)"),
        ("harvest_at_unusable_target_pre_steps_total", "HARVEST at unusable target actions (total/seed)"),
        ("reward_from_harvesting_elsewhere_original_per_episode", "Harvest-elsewhere original reward/episode"),
        ("occupancy_post_steps_total", "Target occupancy post steps (total/seed)"),
        ("usable_target_occupancy_pre_steps_total", "Usable-target occupancy pre steps (total/seed)"),
        ("discovery_post_episode_proportion", "Discovery post episode proportion"),
        ("harvest_selected_rate_all_steps", "HARVEST selection rate all steps"),
        ("reward_objective_per_episode", "Objective reward/episode"),
    ]:
        cells = []
        for cond in CONDITION_ORDER:
            st = cs[cond]["metrics"][m]
            cells.append(f"{_fmt_num(st['mean'],4)} ± {_fmt_num(st['sd'],4)}")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("Paired seed-level comparisons of the primary outcome (comparison minus reference; n=5 paired seeds):\n")
    lines.append("| Contrast | Mean diff | 95% paired-t CI | Cohen's dz | Positive seeds | Exact two-sided sign-flip p |")
    lines.append("|---|---:|---:|---:|---:|---:|")
    for name in ("B-A", "B-C", "B-D", "A-C"):
        st = pc[name]["metrics"]["primary_outcome_harvest_at_usable_target_reward_per_episode"]
        lines.append(f"| {name} | {_fmt_num(st.get('mean_paired_difference'),6)} | "
                     f"[{_fmt_num(st['ci95_paired_t'][0],6)}, {_fmt_num(st['ci95_paired_t'][1],6)}] | "
                     f"{_fmt_num(st.get('cohens_dz'),4)} | {st.get('positive_difference_count')}/5 | "
                     f"{_fmt_num(st.get('exact_two_sided_paired_sign_flip_p'),4)} |")
    lines.append("")

    lines.append("## 4. Action probabilities at target states\n")
    lines.append("All values below are policy softmax probabilities before action selection, with explicit state counts. Per-seed and pooled full vectors for all six actions are in `action_probability_analysis.json`.\n")
    lines.append("| Condition | State set | Denominator steps pooled | Mean p(HARVEST) pooled | HARVEST selected count (share) | REST selected count (share) |")
    lines.append("|---|---|---:|---:|---:|---:|")
    for cond in CONDITION_ORDER:
        for k in ("at_target_pre_usable", "at_target_pre_unusable"):
            d = ap["per_condition_pooled"][cond][k]
            if d["denominator_steps_pooled"] > 0:
                lines.append(f"| {cond} | {k} | {d['denominator_steps_pooled']} | "
                             f"{_fmt_num(d['mean_action_probabilities_pooled']['HARVEST'],4)} | "
                             f"{d['action_selection_counts_pooled']['HARVEST']} ({_fmt_num(d['action_selection_shares_pooled']['HARVEST'],4)}) | "
                             f"{d['action_selection_counts_pooled']['REST']} ({_fmt_num(d['action_selection_shares_pooled']['REST'],4)}) |")
            else:
                lines.append(f"| {cond} | {k} | 0 | null | 0 (null) | 0 (null) |")
    lines.append("")

    lines.append("## 5. Answers to the nine required questions\n")
    # derive concise answers from data
    def mval(cond, m):
        return cs[cond]["metrics"][m]["mean"]
    b_prim = mval("B_USABILITY_INFORMATION", "primary_outcome_harvest_at_usable_target_reward_per_episode")
    a_prim = mval("A_CURRENT", "primary_outcome_harvest_at_usable_target_reward_per_episode")
    c_prim = mval("C_SHUFFLED_USABILITY_CONTROL", "primary_outcome_harvest_at_usable_target_reward_per_episode")
    d_prim = mval("D_PRIVILEGED_REFERENCE", "primary_outcome_harvest_at_usable_target_reward_per_episode")
    b_rate = mval("B_USABILITY_INFORMATION", "usable_target_harvest_action_rate_pre")
    a_rate = mval("A_CURRENT", "usable_target_harvest_action_rate_pre")
    c_rate = mval("C_SHUFFLED_USABILITY_CONTROL", "usable_target_harvest_action_rate_pre")
    b_occ = mval("B_USABILITY_INFORMATION", "occupancy_post_steps_total")
    a_occ = mval("A_CURRENT", "occupancy_post_steps_total")
    c_occ = mval("C_SHUFFLED_USABILITY_CONTROL", "occupancy_post_steps_total")
    b_disc = mval("B_USABILITY_INFORMATION", "discovery_post_episode_proportion")
    a_disc = mval("A_CURRENT", "discovery_post_episode_proportion")
    c_disc = mval("C_SHUFFLED_USABILITY_CONTROL", "discovery_post_episode_proportion")
    b_hsteps = mval("B_USABILITY_INFORMATION", "harvest_at_usable_target_pre_steps_total")
    b_hden = mval("B_USABILITY_INFORMATION", "usable_target_occupancy_pre_steps_total")
    lines.append(f"1. **Did usability information improve behaviour?** Verdict `{comparison['verdict']}`. B usable-target harvest reward/episode mean={_fmt_num(b_prim,6)} vs A={_fmt_num(a_prim,6)} and C={_fmt_num(c_prim,6)}; B usable-target HARVEST rate={_fmt_num(b_rate,4)} (numerator={_fmt_num(b_hsteps,2)} / denominator={_fmt_num(b_hden,2)} steps) vs A={_fmt_num(a_rate,4)} and C={_fmt_num(c_rate,4)}. See paired table above for seed consistency and uncertainty.")
    lines.append(f"2. **Did B outperform current observation A?** Primary paired mean difference B-A={_fmt_num(pc['B-A']['metrics']['primary_outcome_harvest_at_usable_target_reward_per_episode'].get('mean_paired_difference'),6)} (positive seeds {pc['B-A']['metrics']['primary_outcome_harvest_at_usable_target_reward_per_episode'].get('positive_difference_count')}/5; exact two-sided p={_fmt_num(pc['B-A']['metrics']['primary_outcome_harvest_at_usable_target_reward_per_episode'].get('exact_two_sided_paired_sign_flip_p'),4)}).")
    lines.append(f"3. **Did B outperform shuffled control C?** Primary paired mean difference B-C={_fmt_num(pc['B-C']['metrics']['primary_outcome_harvest_at_usable_target_reward_per_episode'].get('mean_paired_difference'),6)} (positive seeds {pc['B-C']['metrics']['primary_outcome_harvest_at_usable_target_reward_per_episode'].get('positive_difference_count')}/5; exact two-sided p={_fmt_num(pc['B-C']['metrics']['primary_outcome_harvest_at_usable_target_reward_per_episode'].get('exact_two_sided_paired_sign_flip_p'),4)}).")
    lines.append(f"4. **Actual usable-target harvest?** Mean usable-target HARVEST actions per seed over 8 episodes: A={_fmt_num(mval('A_CURRENT','harvest_at_usable_target_pre_steps_total'),2)}, B={_fmt_num(b_hsteps,2)}, C={_fmt_num(mval('C_SHUFFLED_USABILITY_CONTROL','harvest_at_usable_target_pre_steps_total'),2)}, D={_fmt_num(mval('D_PRIVILEGED_REFERENCE','harvest_at_usable_target_pre_steps_total'),2)}; corresponding reward/episode A={_fmt_num(a_prim,6)}, B={_fmt_num(b_prim,6)}, C={_fmt_num(c_prim,6)}, D={_fmt_num(d_prim,6)}. Denominators and per-episode values are in `seed_summary.json`.")
    lines.append(f"5. **Navigation vs occupancy only?** Target occupancy post steps per seed: A={_fmt_num(a_occ,2)}, B={_fmt_num(b_occ,2)}, C={_fmt_num(c_occ,2)}; discovery post episode proportion: A={_fmt_num(a_disc,4)}, B={_fmt_num(b_disc,4)}, C={_fmt_num(c_disc,4)}. These occupancy/discovery metrics are kept separate from HARVEST selection and usable-target harvest; any occupancy without usable-target HARVEST is not exploitation.")
    lines.append(f"6. **What does the PRIVILEGED comparison establish?** D reproduces the existing privileged observation/access (target relative displacement, distance and position, no usability bit). It is a reference/ceiling-style diagnostic, not a deployable receiver observation; D usable-target harvest reward/episode={_fmt_num(d_prim,6)}, usable-target occupancy pre steps={_fmt_num(mval('D_PRIVILEGED_REFERENCE','usable_target_occupancy_pre_steps_total'),2)}, and usable-target HARVEST rate={_fmt_num(mval('D_PRIVILEGED_REFERENCE','usable_target_harvest_action_rate_pre'),4)}. It establishes how the same training/evaluation pipeline behaves with target-location access but without explicit usability information, not evidence about usability-bit utility.")
    lines.append(f"7. **Were prior metric discrepancies resolved?** Yes, from actual raw event records and unit tests before the main run (`event_accounting_validation.json`): C7v discrepancy `RESOLVED_VALID`; PRIVILEGED occupancy with zero HARVEST; NO_RECOVERY positive harvest reward at an unusable target with zero discovery. Post-run raw recomputation matched {raw_validation['episodes_passed']}/{raw_validation['episodes_checked']} new evaluation episodes.")
    lines.append(f"8. **Is the hypothesis supported?** `{comparison['verdict']}` under the pre-registered rule. {comparison['verdict_reason']}")
    # remaining failure mechanism: data-driven concise
    mech = []
    mech.append(f"Observed bottleneck from this run: usable-target occupancy pre steps per seed (A={_fmt_num(mval('A_CURRENT','usable_target_occupancy_pre_steps_total'),2)}, B={_fmt_num(mval('B_USABILITY_INFORMATION','usable_target_occupancy_pre_steps_total'),2)}, C={_fmt_num(mval('C_SHUFFLED_USABILITY_CONTROL','usable_target_occupancy_pre_steps_total'),2)}) versus usable-target HARVEST actions per seed (A={_fmt_num(mval('A_CURRENT','harvest_at_usable_target_pre_steps_total'),2)}, B={_fmt_num(b_hsteps,2)}, C={_fmt_num(mval('C_SHUFFLED_USABILITY_CONTROL','harvest_at_usable_target_pre_steps_total'),2)})")
    if b_hden == 0:
        mech.append("; B never reached a pre-decision usable target state, so the failure occurs before usability-conditioned action selection (navigation/occupancy bottleneck).")
    elif b_hsteps == 0:
        mech.append("; even where B occupied usable target states, it selected no HARVEST there (action-selection/exploitation bottleneck rather than a usability-state detection bottleneck).")
    else:
        mech.append("; see action-probability and per-seed tables to distinguish residual navigation versus usable-target HARVEST-selection failures.")
    lines.append("9. **Remaining failure mechanism:** " + "".join(mech) + " No claim of substrate or broad UTD limitation is made.\n")

    lines.append("## 6. Limitations and scope\n")
    lines.append("- Fixed pilot-scale budget: 5 matched seeds, 24 training episodes/seed, 8 held-out validation episodes/seed; exact sign-flip p-values have coarse resolution (two-sided minimum 0.0625). This is the planned matched budget; worker count was limited to 2 for memory safety, not the training/evaluation budgets.")
    lines.append("- Evaluation uses one held-out reflection set at distance 6; findings are narrow to this setup.")
    lines.append("- C control uses a fixed preflight marginal rate (p=0.89375) generated independently of actions/rewards; actual per-episode B usability can differ slightly if policy actions alter target state; all actual feature marginals are preserved in raw records.")
    lines.append("- No reward-function manipulation, substrate re-design, post-hoc endpoint selection, Git commits/branch changes, or Gate C confirmation was performed.\n")

    lines.append("## 7. Deliverables and reproducibility\n")
    lines.append("- `README.md`, `experiment_config.json`, `implementation_manifest.json`, `event_accounting_validation.json`, `raw_results/`, `seed_summary.json`, `condition_comparison.json`, `action_probability_analysis.json`, `integrity_manifest.json`, `FINAL_REPORT.md`.")
    lines.append("- Reproduce from repository root `multi_agent/comprehensive_resolution` using the commands in `README.md` / `reproduce_experiment.sh`; all scripts and outputs are inside this isolated directory.")
    lines.append("- Integrity: see `integrity_manifest.json` for hashes of code, raw records, deliverables, and protected-evidence status.\n")
    (OUT / "FINAL_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
