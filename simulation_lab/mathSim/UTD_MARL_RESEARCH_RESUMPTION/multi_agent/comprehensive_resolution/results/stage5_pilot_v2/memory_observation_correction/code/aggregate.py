"""Aggregate matched training and deterministic evaluation records into the
required JSON deliverables of the Stage 5 memory-observation correction
experiment.

Reads only files inside this experiment directory.  Writes nothing outside.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
if str(OUT.parent.parent.parent) not in sys.path:
    sys.path.insert(0, str(OUT.parent.parent.parent))
if str(OUT) not in sys.path:
    sys.path.insert(0, str(OUT))

from code.common import (  # noqa: E402
    EVAL_DISTANCE_PRIMARY, EVAL_SEED_BASE, EVAL_VALIDATION_SEED_BASE,
    EXPERIMENT_DATE, EXPERIMENT_ID, EXPERIMENT_SEEDS, EXPERIMENT_VERSION,
    FROZEN_LOG_DIV, FROZEN_LOG_EPS, PRIMARY_REPRESENTATION,
    TRAIN_DISTANCE_CYCLE, TRAIN_EPISODES_PER_SEED, TRAIN_CONFIG_IDS,
    VALIDATION_CONFIG_IDS,
)
from stage5.constants import (  # noqa: E402
    GATE_C_TOTAL_SEEDS_REQUIRED, GATE_C_TOTAL_THRESHOLD, ORACLE_REF_TOTAL,
    PRACTICAL_MARGIN, QUALIFYING_SEEDS_REQUIRED,
)

ARMS = ["CONTROL_ORIGINAL", "INTERVENTION_CORRECTED_MEMORY"]
DATASETS = ["original_C1_C8_d6", "heldout_C1v_C8v_d6"]
# User-specified primary Gate C total-return threshold: 50% of the harvest-capable
# oracle total 196.470075.  Registered as the primary threshold before training;
# the historical 78.11 reference is preserved and reported separately.
USER_ORACLE_THRESHOLD = 98.24
USER_ORACLE_SEEDS_REQUIRED = 4
HISTORICAL_GATE_C_THRESHOLD = float(GATE_C_TOTAL_THRESHOLD)  # 78.11
HARVEST_MARGIN_THRESHOLD = float(PRACTICAL_MARGIN)  # 2.500
HARVEST_MARGIN_SEEDS_REQUIRED = int(QUALIFYING_SEEDS_REQUIRED)  # 7


def _f(x: Any) -> Optional[float]:
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    return v


def _mean(vals: List[Optional[float]]) -> Optional[float]:
    xs = [float(v) for v in vals if v is not None]
    if not xs:
        return None
    return float(sum(xs) / len(xs))


def _median(vals: List[Optional[float]]) -> Optional[float]:
    xs = [float(v) for v in vals if v is not None]
    if not xs:
        return None
    return float(statistics.median(xs))


def _frac(num: float, den: float) -> Optional[float]:
    if not den:
        return None
    return float(num) / float(den)


def load_training() -> Dict[str, Dict[int, Dict[str, Any]]]:
    out: Dict[str, Dict[int, Dict[str, Any]]] = {}
    for arm in ARMS:
        out[arm] = {}
        for seed in EXPERIMENT_SEEDS:
            p = OUT / "raw" / "training_records" / arm / f"seed{seed}.json"
            if not p.exists():
                raise FileNotFoundError(p)
            out[arm][seed] = json.load(open(p))
    return out


def load_eval() -> Dict[str, Dict[str, Dict[int, Dict[str, Any]]]]:
    out: Dict[str, Dict[str, Dict[int, Dict[str, Any]]]] = {}
    for arm in ARMS:
        out[arm] = {}
        for dataset in DATASETS:
            out[arm][dataset] = {}
            for seed in EXPERIMENT_SEEDS:
                p = OUT / "raw" / "eval_records" / arm / dataset / f"seed{seed}.json"
                if not p.exists():
                    raise FileNotFoundError(p)
                out[arm][dataset][seed] = json.load(open(p))
    return out


def eval_episode_derived(ep: Dict[str, Any]) -> Dict[str, Any]:
    """Derived behavior/exploitation metrics for one deterministic eval episode."""
    at_u = int(ep.get("at_target_usable_steps", 0))
    at_n = int(ep.get("at_target_unusable_steps", 0))
    at_t = int(ep.get("at_target_steps", 0))
    h_at = int(ep.get("harvest_at_target_steps", 0))
    h_u = int(ep.get("harvest_at_usable_target_steps", 0))
    h_n = int(ep.get("harvest_at_unusable_target_steps", 0))
    h_steps = int(ep.get("harvest_steps", 0))
    h_total_r = _f(ep.get("harvest_reward")) or 0.0
    h_target_r = _f(ep.get("harvest_at_target_reward")) or 0.0
    h_usable_r = _f(ep.get("harvest_at_usable_target_reward")) or 0.0
    return {
        "discovered": bool(ep.get("discovered")),
        "discovery_rate_episode": 1.0 if ep.get("discovered") else 0.0,
        "target_occupancy_rate": _f(ep.get("target_occupancy_rate")) or 0.0,
        "target_occupancy_usable_rate": _f(ep.get("target_occupancy_usable_rate")) or 0.0,
        "at_target_steps": at_t,
        "at_target_usable_steps": at_u,
        "at_target_unusable_steps": at_n,
        "eligible_steps": int(ep.get("eligible_steps", 0)),
        "harvest_steps": h_steps,
        "harvest_frequency": _f(ep.get("harvest_frequency")) or 0.0,
        "harvest_at_target_steps": h_at,
        "harvest_at_usable_target_steps": h_u,
        "harvest_at_unusable_target_steps": h_n,
        "harvest_at_target_usable_fraction": _frac(h_u, h_at),
        "harvest_at_target_unusable_fraction": _frac(h_n, h_at),
        "harvest_at_target_fraction_of_all_harvest": _frac(h_at, h_steps),
        "harvest_rate_at_usable_target": _f(ep.get("harvest_rate_at_usable_target")),
        "harvest_rate_at_unusable_target": _f(ep.get("harvest_rate_at_unusable_target")),
        "harvest_reward_total": h_total_r,
        "harvest_reward_at_target": h_target_r,
        "harvest_reward_at_usable_target": h_usable_r,
        "harvest_reward_away": _f(ep.get("harvest_away_reward")) or 0.0,
        "exploitation_reward_fraction_of_harvest_reward": _frac(h_usable_r, h_total_r),
        "exploitation_reward_fraction_of_total_reward": _frac(
            h_usable_r, _f(ep.get("total_reward")) or 0.0),
        "total_reward": _f(ep.get("total_reward")) or 0.0,
        "survival_reward": _f(ep.get("survival_reward")) or 0.0,
        "recovery_reward": _f(ep.get("recovery_reward")) or 0.0,
        "harvest_reward": h_total_r,
        "degradation_reward": _f(ep.get("degradation_reward")) or 0.0,
        "false_discovery_episode": bool(ep.get("false_discovery_episode")),
        "first_discovery_step": ep.get("first_discovery_step"),
        "first_eligible_step": ep.get("first_eligible_step"),
        "first_target_occupancy_step": ep.get("first_target_occupancy_step"),
        "first_usable_target_occupancy_step": ep.get("first_usable_target_occupancy_step"),
        "first_harvest_at_target_step": ep.get("first_harvest_at_target_step"),
        "first_successful_harvest_step": ep.get("first_successful_harvest_step"),
        "moves_attempted": int(ep.get("moves_attempted", 0)),
        "moves_effective": int(ep.get("moves_effective", 0)),
        "move_effective_fraction": _frac(int(ep.get("moves_effective", 0)),
                                        int(ep.get("moves_attempted", 0))),
        "action_counts": ep.get("action_counts", {}),
        "target_resource_depletion": _f(ep.get("target_resource_depletion")) or 0.0,
    }


def _agg_eval(episodes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate deterministic eval episode list (8 configs for one seed)."""
    ders = [dict(ep, **eval_episode_derived(ep)) for ep in episodes]
    n = len(ders)

    def m(key: str) -> Optional[float]:
        return _mean([_f(d.get(key)) for d in ders])

    def med(key: str) -> Optional[float]:
        return _median([_f(d.get(key)) for d in ders])

    def sumkey(key: str) -> float:
        return float(sum((_f(d.get(key)) or 0.0) for d in ders))

    discovered = [d for d in ders if d["discovered"]]
    successful = [d for d in ders if d["first_successful_harvest_step"] is not None]
    occupied = [d for d in ders if d["first_target_occupancy_step"] is not None]
    eligible = [d for d in ders if d.get("first_eligible_step") is not None]
    total_reward = sumkey("total_reward")
    harvest_reward = sumkey("harvest_reward")
    usable_harvest_reward = sumkey("harvest_reward_at_usable_target")
    target_at_steps = sumkey("at_target_steps")
    target_at_usable_steps = sumkey("at_target_usable_steps")
    target_at_unusable_steps = sumkey("at_target_unusable_steps")
    h_at_steps = sumkey("harvest_at_target_steps")
    h_usable_steps = sumkey("harvest_at_usable_target_steps")
    h_unusable_steps = sumkey("harvest_at_unusable_target_steps")

    def agg_times(rows: List[Dict[str, Any]], key: str) -> Dict[str, Any]:
        vals = [int(r[key]) for r in rows if r.get(key) is not None]
        return {
            "n_with_event": len(vals),
            "fraction_episodes_with_event": _frac(len(vals), n),
            "mean_step_conditional": _mean([float(v) for v in vals]),
            "median_step_conditional": _median([float(v) for v in vals]),
            "min_step_conditional": min(vals) if vals else None,
            "max_step_conditional": max(vals) if vals else None,
        }

    return {
        "n_episodes": n,
        "episode_total_reward_mean": _mean([d["total_reward"] for d in ders]),
        "episode_total_reward_sum_over_configs": total_reward,
        "episode_survival_reward_mean": _mean([d["survival_reward"] for d in ders]),
        "episode_harvest_reward_mean": _mean([d["harvest_reward"] for d in ders]),
        "episode_recovery_reward_mean": _mean([d["recovery_reward"] for d in ders]),
        "episode_degradation_reward_mean": _mean([d["degradation_reward"] for d in ders]),
        "episode_harvest_reward_at_usable_target_mean": _mean(
            [d["harvest_reward_at_usable_target"] for d in ders]),
        "episode_harvest_reward_at_target_mean": _mean(
            [d["harvest_reward_at_target"] for d in ders]),
        "total_harvest_reward_sum": harvest_reward,
        "usable_target_harvest_reward_sum": usable_harvest_reward,
        "exploitation_share_of_harvest_reward": _frac(usable_harvest_reward, harvest_reward),
        "exploitation_share_of_total_reward": _frac(usable_harvest_reward, total_reward),
        "discovery_rate_episode_fraction": _frac(len(discovered), n),
        "discovered_episodes": len(discovered),
        "successful_harvest_episodes": len(successful),
        "successful_harvest_episode_fraction": _frac(len(successful), n),
        "occupied_target_episode_fraction": _frac(len(occupied), n),
        "false_discovery_episode_fraction": _frac(
            sum(1 for d in ders if d["false_discovery_episode"]), n),
        "target_occupancy_rate_mean": m("target_occupancy_rate"),
        "target_occupancy_rate_median": med("target_occupancy_rate"),
        "target_occupancy_usable_rate_mean": m("target_occupancy_usable_rate"),
        "at_target_usable_episode_fraction": _frac(
            sum(1 for d in ders if d["at_target_usable_steps"] > 0), n),
        "at_target_steps_total_over_configs": target_at_steps,
        "at_target_usable_steps_total_over_configs": target_at_usable_steps,
        "at_target_unusable_steps_total_over_configs": target_at_unusable_steps,
        "at_target_usable_fraction_of_occupancy": _frac(target_at_usable_steps,
                                                       target_at_steps),
        "harvest_frequency_mean": m("harvest_frequency"),
        "harvest_steps_total_over_configs": sumkey("harvest_steps"),
        "harvest_at_target_steps_total_over_configs": h_at_steps,
        "harvest_at_usable_target_steps_total_over_configs": h_usable_steps,
        "harvest_at_unusable_target_steps_total_over_configs": h_unusable_steps,
        "harvest_at_target_usable_fraction": _frac(h_usable_steps, h_at_steps),
        "harvest_at_target_unusable_fraction": _frac(h_unusable_steps, h_at_steps),
        "harvest_at_target_fraction_of_all_harvest_steps": _frac(
            h_at_steps, sumkey("harvest_steps")),
        "harvest_rate_at_usable_target": _frac(h_usable_steps, target_at_usable_steps),
        "harvest_rate_at_unusable_target": _frac(h_unusable_steps, target_at_unusable_steps),
        "moves_attempted_mean": m("moves_attempted"),
        "moves_effective_mean": m("moves_effective"),
        "move_effective_fraction_mean": m("move_effective_fraction"),
        "time_to_first_target_occupancy": agg_times(
            ders, "first_target_occupancy_step"),
        "time_to_first_eligible": agg_times(ders, "first_eligible_step"),
        "time_to_first_discovery": agg_times(ders, "first_discovery_step"),
        "time_to_first_usable_target_occupancy": agg_times(
            ders, "first_usable_target_occupancy_step"),
        "time_to_first_harvest_at_target": agg_times(
            ders, "first_harvest_at_target_step"),
        "time_to_first_successful_harvest": agg_times(
            ders, "first_successful_harvest_step"),
        "per_config": {
            ep["config_id"]: {
                "total_reward": _f(ep["total_reward"]),
                "harvest_reward": _f(ep["harvest_reward"]),
                "recovery_reward": _f(ep["recovery_reward"]),
                "survival_reward": _f(ep["survival_reward"]),
                "degradation_reward": _f(ep["degradation_reward"]),
                "harvest_at_usable_target_reward": _f(
                    ep["harvest_at_usable_target_reward"]),
                "discovered": bool(ep["discovered"]),
                "occupancy": _f(ep.get("target_occupancy_rate")),
                "occupancy_usable": _f(ep.get("target_occupancy_usable_rate")),
                "harvest_frequency": _f(ep.get("harvest_frequency")),
                "harvest_at_target_steps": int(ep.get("harvest_at_target_steps", 0)),
                "harvest_at_usable_target_steps": int(
                    ep.get("harvest_at_usable_target_steps", 0)),
                "first_discovery_step": ep.get("first_discovery_step"),
                "first_successful_harvest_step": ep.get(
                    "first_successful_harvest_step"),
                "false_discovery_episode": bool(ep.get("false_discovery_episode")),
            }
            for ep in ders
        },
    }


def main():
    train = load_training()
    ev = load_eval()

    # ---------------- per_episode_metrics.jsonl ----------------
    jsonl_path = OUT / "per_episode_metrics.jsonl"
    rows: List[Dict[str, Any]] = []
    for arm in ARMS:
        for seed in EXPERIMENT_SEEDS:
            rec = train[arm][seed]
            for ep in rec["episodes"]:
                m = ep["metrics"]
                rows.append({
                    "phase": "training_rollout",
                    "arm": arm, "training_seed": int(seed),
                    "episode_index": int(ep["episode_index"]),
                    "config_id": ep["config_id"], "distance": int(ep["distance"]),
                    "episode_length": 800,
                    "metrics": {
                        "total_reward": _f(m.get("total_reward")),
                        "survival_reward": _f(m.get("survival_reward")),
                        "harvest_reward": _f(m.get("harvest_reward")),
                        "recovery_reward": _f(m.get("recovery_reward")),
                        "degradation_reward": _f(m.get("degradation_reward")),
                        "harvest_steps": int(m.get("harvest_steps", 0)),
                        "harvest_frequency": _f(ep.get("harvest_frequency")),
                        "at_target_steps": int(m.get("at_target_steps", 0)),
                        "eligible_steps": int(m.get("eligible_steps", 0)),
                        "harvest_at_target_steps": int(
                            m.get("harvest_at_target_steps", 0)),
                        "harvest_at_usable_target_steps": int(
                            m.get("harvest_at_usable_target_steps", 0)),
                        "harvest_at_target_reward": _f(
                            m.get("harvest_at_target_reward")),
                        "harvest_at_usable_target_reward": _f(
                            m.get("harvest_at_usable_target_reward")),
                        "harvest_away_steps": int(m.get("harvest_away_steps", 0)),
                        "harvest_away_reward": _f(m.get("harvest_away_reward")),
                        "discovered": bool(m.get("discovered")),
                        "first_discovery_step": m.get("first_discovery_step"),
                        "first_target_occupancy_step": m.get(
                            "first_target_occupancy_step"),
                        "first_eligible_step": m.get("first_eligible_step"),
                        "first_harvest_at_target_step": m.get(
                            "first_harvest_at_target_step"),
                        "first_successful_harvest_step": m.get(
                            "first_successful_harvest_step"),
                        "false_discovery_episode": bool(
                            m.get("false_discovery_episode")),
                        "moves_attempted": int(m.get("moves_attempted", 0)),
                        "moves_effective": int(m.get("moves_effective", 0)),
                    },
                    "action_counts": ep.get("action_counts"),
                    "hedonic_update": ep.get("update"),
                    "raw_trace_file": ep.get("raw_file"),
                    "raw_trace_sha256": ep.get("raw_file_sha256"),
                })
        for dataset in DATASETS:
            for seed in EXPERIMENT_SEEDS:
                rec = ev[arm][dataset][seed]
                for ep in rec["episodes"]:
                    d = eval_episode_derived(ep)
                    rows.append({
                        "phase": "deterministic_evaluation",
                        "arm": arm, "dataset": dataset,
                        "training_seed": int(seed),
                        "config_id": ep["config_id"], "distance": int(ep["distance"]),
                        "eval_rng_seed": ep.get("eval_rng_seed"),
                        "episode_length": 800,
                        "metrics": {
                            "total_reward": d["total_reward"],
                            "survival_reward": d["survival_reward"],
                            "harvest_reward": d["harvest_reward"],
                            "recovery_reward": d["recovery_reward"],
                            "degradation_reward": d["degradation_reward"],
                            "harvest_steps": d["harvest_steps"],
                            "harvest_frequency": d["harvest_frequency"],
                            "discovered": d["discovered"],
                            "discovery_rate_episode": d["discovery_rate_episode"],
                            "target_occupancy_rate": d["target_occupancy_rate"],
                            "target_occupancy_usable_rate": d["target_occupancy_usable_rate"],
                            "at_target_steps": d["at_target_steps"],
                            "at_target_usable_steps": d["at_target_usable_steps"],
                            "at_target_unusable_steps": d["at_target_unusable_steps"],
                            "eligible_steps": d["eligible_steps"],
                            "harvest_at_target_steps": d["harvest_at_target_steps"],
                            "harvest_at_usable_target_steps": d[
                                "harvest_at_usable_target_steps"],
                            "harvest_at_unusable_target_steps": d[
                                "harvest_at_unusable_target_steps"],
                            "harvest_at_target_usable_fraction": d[
                                "harvest_at_target_usable_fraction"],
                            "harvest_rate_at_usable_target": d[
                                "harvest_rate_at_usable_target"],
                            "harvest_rate_at_unusable_target": d[
                                "harvest_rate_at_unusable_target"],
                            "harvest_reward_at_target": d["harvest_reward_at_target"],
                            "harvest_reward_at_usable_target": d[
                                "harvest_reward_at_usable_target"],
                            "exploitation_reward_fraction_of_harvest_reward": d[
                                "exploitation_reward_fraction_of_harvest_reward"],
                            "exploitation_reward_fraction_of_total_reward": d[
                                "exploitation_reward_fraction_of_total_reward"],
                            "harvest_reward_away": d["harvest_reward_away"],
                            "false_discovery_episode": d["false_discovery_episode"],
                            "first_discovery_step": d["first_discovery_step"],
                            "first_target_occupancy_step": d[
                                "first_target_occupancy_step"],
                            "first_eligible_step": d["first_eligible_step"],
                            "first_usable_target_occupancy_step": d[
                                "first_usable_target_occupancy_step"],
                            "first_harvest_at_target_step": d[
                                "first_harvest_at_target_step"],
                            "first_successful_harvest_step": d[
                                "first_successful_harvest_step"],
                            "moves_attempted": d["moves_attempted"],
                            "moves_effective": d["moves_effective"],
                            "move_effective_fraction": d["move_effective_fraction"],
                            "target_resource_depletion": d["target_resource_depletion"],
                        },
                        "action_counts": d["action_counts"],
                        "raw_trace_file": ep.get("raw_file"),
                        "raw_trace_sha256": ep.get("raw_file_sha256"),
                    })
    with open(jsonl_path, "w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    print(f"wrote {jsonl_path} ({len(rows)} rows)")

    # ---------------- per-seed aggregation and paired comparison ----------------
    per_seed: Dict[str, Any] = {
        "artifact": "STAGE5_MEMORY_OBSERVATION_CORRECTION_PER_SEED_COMPARISON",
        "version": EXPERIMENT_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "date": EXPERIMENT_DATE,
        "pairing": "matched independent seeds; identical configs/distances/PPO "
                   "budget per arm; deterministic eval",
        "seeds": EXPERIMENT_SEEDS,
        "datasets": {},
        "training": {},
    }

    for dataset in DATASETS:
        ds_out: Dict[str, Any] = {"per_seed": {}, "paired_differences": {}}
        metric_keys = [
            "episode_total_reward_mean", "episode_harvest_reward_mean",
            "episode_recovery_reward_mean", "episode_survival_reward_mean",
            "episode_degradation_reward_mean",
            "episode_harvest_reward_at_usable_target_mean",
            "episode_harvest_reward_at_target_mean",
            "discovery_rate_episode_fraction", "target_occupancy_rate_mean",
            "target_occupancy_usable_rate_mean",
            "harvest_frequency_mean", "harvest_at_target_usable_fraction",
            "harvest_rate_at_usable_target", "harvest_rate_at_unusable_target",
            "exploitation_share_of_harvest_reward",
            "exploitation_share_of_total_reward",
            "successful_harvest_episode_fraction",
            "false_discovery_episode_fraction",
            "moves_effective_mean",
        ]
        arm_seed_agg: Dict[str, Dict[int, Dict[str, Any]]] = {a: {} for a in ARMS}
        for arm in ARMS:
            for seed in EXPERIMENT_SEEDS:
                eps = ev[arm][dataset][seed]["episodes"]
                a = _agg_eval(eps)
                arm_seed_agg[arm][seed] = a
                # drop per_config from per-seed compact copy? keep it
                ds_out["per_seed"].setdefault(arm, {})[str(seed)] = a
        # paired differences & consistency
        paired: Dict[str, Any] = {}
        for key in metric_keys:
            diffs = []
            wins = 0
            losses = 0
            ties = 0
            c_vals = []
            i_vals = []
            for seed in EXPERIMENT_SEEDS:
                c = _f(arm_seed_agg["CONTROL_ORIGINAL"][seed].get(key))
                i = _f(arm_seed_agg["INTERVENTION_CORRECTED_MEMORY"][seed].get(key))
                c_vals.append(c)
                i_vals.append(i)
                if c is None or i is None:
                    continue
                d = i - c
                diffs.append(d)
                if d > 0:
                    wins += 1
                elif d < 0:
                    losses += 1
                else:
                    ties += 1
            paired[key] = {
                "control_mean": _mean(c_vals),
                "control_median": _median(c_vals),
                "intervention_mean": _mean(i_vals),
                "intervention_median": _median(i_vals),
                "paired_difference_mean": _mean(diffs),
                "paired_difference_median": _median(diffs),
                "seeds_intervention_gt_control": wins,
                "seeds_intervention_lt_control": losses,
                "seeds_tie": ties,
                "n_paired": len(diffs),
            }
        ds_out["paired_differences"] = paired
        # per-config aggregated across seeds
        cfg_out: Dict[str, Any] = {}
        all_cids = sorted({ep["config_id"] for arm in ARMS
                           for seed in EXPERIMENT_SEEDS
                           for ep in ev[arm][dataset][seed]["episodes"]})
        for cid in all_cids:
            cfg_out[cid] = {}
            for arm in ARMS:
                vals = []
                for seed in EXPERIMENT_SEEDS:
                    for ep in ev[arm][dataset][seed]["episodes"]:
                        if ep["config_id"] == cid:
                            vals.append(ep)
                if vals:
                    cfg_out[cid][arm] = _agg_eval(vals)
        ds_out["per_config_across_seeds"] = cfg_out
        per_seed["datasets"][dataset] = ds_out

    # Training per-seed summary
    for arm in ARMS:
        per_seed["training"][arm] = {}
        for seed in EXPERIMENT_SEEDS:
            rec = train[arm][seed]
            s = rec["summary"]
            eps = rec["episodes"]
            per_seed["training"][arm][str(seed)] = {
                "episodes_completed": int(s["episodes_completed"]),
                "complete": bool(s["complete"]),
                "errors": s["errors"],
                "mean_episode_total_reward": _f(s["mean_episode_total_reward"]),
                "mean_episode_harvest_reward": _f(s["mean_episode_harvest_reward"]),
                "mean_episode_recovery_reward": _f(s["mean_episode_recovery_reward"]),
                "mean_episode_survival_reward": _f(s["mean_episode_survival_reward"]),
                "mean_episode_degradation_reward": _f(s["mean_episode_degradation_reward"]),
                "mean_episode_harvest_steps": _f(s["mean_episode_harvest_steps"]),
                "mean_episode_at_target_steps": _f(s["mean_episode_at_target_steps"]),
                "mean_episode_discovery_rate": _f(s["mean_episode_discovery_rate"]),
                "mean_episode_harvest_at_target_reward": _f(
                    s["mean_episode_harvest_at_target_reward"]),
                "mean_episode_harvest_at_usable_target_reward": _f(
                    s["mean_episode_harvest_at_usable_target_reward"]),
                "final_episode_total_reward": _f(eps[-1]["metrics"]["total_reward"])
                if eps else None,
                "checkpoint_sha256": rec.get("checkpoint_sha256"),
            }
    train_paired: Dict[str, Any] = {}
    for key in ["mean_episode_total_reward", "mean_episode_harvest_reward",
                "mean_episode_recovery_reward", "mean_episode_survival_reward",
                "mean_episode_discovery_rate",
                "mean_episode_harvest_at_usable_target_reward"]:
        c_vals = [_f(per_seed["training"]["CONTROL_ORIGINAL"][str(s)][key])
                  for s in EXPERIMENT_SEEDS]
        i_vals = [_f(per_seed["training"]["INTERVENTION_CORRECTED_MEMORY"][str(s)][key])
                  for s in EXPERIMENT_SEEDS]
        train_paired[key] = {
            "control_mean": _mean(c_vals),
            "intervention_mean": _mean(i_vals),
            "paired_difference_mean": _mean(
                [i - c for c, i in zip(c_vals, i_vals) if c is not None and i is not None]),
            "seeds_intervention_gt_control": sum(
                1 for c, i in zip(c_vals, i_vals)
                if c is not None and i is not None and i > c),
            "seeds_intervention_lt_control": sum(
                1 for c, i in zip(c_vals, i_vals)
                if c is not None and i is not None and i < c),
        }
    per_seed["training_paired_differences"] = train_paired
    (OUT / "per_seed_comparison.json").write_text(
        json.dumps(per_seed, indent=2) + "\n")
    print("wrote per_seed_comparison.json")

    # ---------------- learning_performance_comparison.json ----------------
    performance: Dict[str, Any] = {
        "artifact": "STAGE5_MEMORY_OBSERVATION_CORRECTION_LEARNING_PERFORMANCE_COMPARISON",
        "version": EXPERIMENT_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "date": EXPERIMENT_DATE,
        "comparison": "matched CONTROL_ORIGINAL vs INTERVENTION_CORRECTED_MEMORY "
                      "(A_H1, original reward objective, 24 train eps/seed, 8 independent "
                      "matched seeds, deterministic held-out evaluation)",
        "arms": ARMS,
        "controlled_identical": {
            "substrate_equations_coefficients_initialization_update_order": True,
            "rewards_and_coefficients": True,
            "ppo_architecture_hidden_dim_64_n_actions_6": True,
            "ppo_hyperparameters": {"lr": 3e-4, "gamma": 0.99, "lam": 0.95,
                                    "clip_epsilon": 0.2, "entropy_coeff": 0.01,
                                    "value_coeff": 0.5, "grad_clip": 0.5,
                                    "epochs": 4, "mini_batch_size": 128},
            "action_space": 6,
            "snapshots_and_dynamics": True,
            "train_episodes_per_seed": TRAIN_EPISODES_PER_SEED,
            "train_distance_cycle": TRAIN_DISTANCE_CYCLE,
            "eval_horizon": 800,
            "eval_policy": "deterministic argmax",
            "termination": True,
            "seeds_independent_and_matched": EXPERIMENT_SEEDS,
            "only_difference": "CONTROL uses unmodified original Stage5Episode + "
                               "ReceiverPolicy/RunningNormalizer; INTERVENTION uses "
                               "CorrectedMemoryEpisode + CorrectedMemoryReceiverPolicy "
                               "with selected representation " + PRIMARY_REPRESENTATION,
        },
        "datasets": {},
        "training_comparison": train_paired,
    }
    for dataset in DATASETS:
        ds_perf: Dict[str, Any] = {"by_arm": {}, "paired_differences": {}}
        for arm in ARMS:
            all_eps = []
            for seed in EXPERIMENT_SEEDS:
                all_eps.extend(ev[arm][dataset][seed]["episodes"])
            ds_perf["by_arm"][arm] = _agg_eval(all_eps)
        ds_perf["paired_differences"] = per_seed["datasets"][dataset][
            "paired_differences"]
        # explicit required questions
        d = ds_perf["paired_differences"]
        ds_perf["required_metric_summary"] = {
            "discovery_rate": {
                "control": d["discovery_rate_episode_fraction"]["control_mean"],
                "intervention": d["discovery_rate_episode_fraction"]["intervention_mean"],
                "paired_diff": d["discovery_rate_episode_fraction"]["paired_difference_mean"],
            },
            "occupancy": {
                "control": d["target_occupancy_rate_mean"]["control_mean"],
                "intervention": d["target_occupancy_rate_mean"]["intervention_mean"],
                "paired_diff": d["target_occupancy_rate_mean"]["paired_difference_mean"],
            },
            "usability_recognition_proxy_harvest_at_usable_fraction": {
                "control": d["harvest_at_target_usable_fraction"]["control_mean"],
                "intervention": d["harvest_at_target_usable_fraction"]["intervention_mean"],
                "note": "Fraction of harvest-at-target decisions taken while target was "
                        "usable (post-step). Direct target-readiness observability is "
                        "quantified separately in target_readiness_observability.json.",
            },
            "harvest_at_usable_target_reward": {
                "control": d["episode_harvest_reward_at_usable_target_mean"]["control_mean"],
                "intervention": d["episode_harvest_reward_at_usable_target_mean"][
                    "intervention_mean"],
                "paired_diff": d["episode_harvest_reward_at_usable_target_mean"][
                    "paired_difference_mean"],
            },
            "harvest_at_unusable_target_reward": {
                "control": d["episode_harvest_reward_at_target_mean"]["control_mean"],
                "intervention": d["episode_harvest_reward_at_target_mean"][
                    "intervention_mean"],
                "note": "episode_harvest_reward_at_target_mean includes both usable and "
                        "unusable target harvest; see per_episode_metrics for split",
            },
            "harvest_frequency": {
                "control": d["harvest_frequency_mean"]["control_mean"],
                "intervention": d["harvest_frequency_mean"]["intervention_mean"],
                "paired_diff": d["harvest_frequency_mean"]["paired_difference_mean"],
                "warning": "harvest frequency alone is not evidence of learned "
                           "exploitation; see exploitation reward metrics.",
            },
            "harvest_reward": {
                "control": d["episode_harvest_reward_mean"]["control_mean"],
                "intervention": d["episode_harvest_reward_mean"]["intervention_mean"],
                "paired_diff": d["episode_harvest_reward_mean"]["paired_difference_mean"],
            },
            "recovery_reward": {
                "control": d["episode_recovery_reward_mean"]["control_mean"],
                "intervention": d["episode_recovery_reward_mean"]["intervention_mean"],
                "paired_diff": d["episode_recovery_reward_mean"]["paired_difference_mean"],
            },
            "survival_reward": {
                "control": d["episode_survival_reward_mean"]["control_mean"],
                "intervention": d["episode_survival_reward_mean"]["intervention_mean"],
                "paired_diff": d["episode_survival_reward_mean"]["paired_difference_mean"],
            },
            "total_reward": {
                "control": d["episode_total_reward_mean"]["control_mean"],
                "intervention": d["episode_total_reward_mean"]["intervention_mean"],
                "paired_diff": d["episode_total_reward_mean"]["paired_difference_mean"],
            },
            "time_to_first_discovery": {
                arm: ds_perf["by_arm"][arm]["time_to_first_discovery"]
                for arm in ARMS
            },
            "time_to_first_successful_harvest": {
                arm: ds_perf["by_arm"][arm]["time_to_first_successful_harvest"]
                for arm in ARMS
            },
            "independent_seed_consistency": {
                key: {
                    "seeds_intervention_gt_control": d[key][
                        "seeds_intervention_gt_control"],
                    "seeds_intervention_lt_control": d[key][
                        "seeds_intervention_lt_control"],
                    "n_paired": d[key]["n_paired"],
                }
                for key in ("episode_total_reward_mean",
                            "episode_harvest_reward_at_usable_target_mean",
                            "discovery_rate_episode_fraction",
                            "harvest_frequency_mean")
            },
        }
        performance["datasets"][dataset] = ds_perf
    (OUT / "learning_performance_comparison.json").write_text(
        json.dumps(performance, indent=2) + "\n")
    print("wrote learning_performance_comparison.json")

    # ---------------- stage5_gate_c_assessment.json ----------------
    gate: Dict[str, Any] = {
        "artifact": "STAGE5_MEMORY_OBSERVATION_CORRECTION_GATE_C_ASSESSMENT",
        "version": EXPERIMENT_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "date": EXPERIMENT_DATE,
        "gate_c_definition": "Learned receiver reaches at least 50% of scripted-oracle "
                             "return in at least 4 independent training seeds; no claim "
                             "from one seed, harvest frequency, recovery reward, privileged "
                             "information, scripted controllers, or training reward without "
                             "held-out deterministic evaluation.",
        "pre_registered_thresholds": {
            "user_specified_primary_total_return_threshold": USER_ORACLE_THRESHOLD,
            "user_specified_basis": "50% of harvest-capable oracle total 196.470075 "
                                    "(196.470075 * 0.50 = 98.235, user-stated 98.24)",
            "seeds_required_user_primary": USER_ORACLE_SEEDS_REQUIRED,
            "historical_preserved_total_return_threshold": HISTORICAL_GATE_C_THRESHOLD,
            "historical_basis": "50% of historical Stage 4 OD-LGS oracle total 156.22 "
                                "(preserved in stage5.constants; reported separately)",
            "amended_harvest_margin_threshold": HARVEST_MARGIN_THRESHOLD,
            "amended_harvest_margin_seeds_required": HARVEST_MARGIN_SEEDS_REQUIRED,
            "oracle_total_reference": float(ORACLE_REF_TOTAL),
            "reconciliation": "Threshold 98.24 is the primary user-specified Gate C "
                              "total-return condition, applied pre-registered and "
                              "not redefined after results.  Historical 78.11 and the "
                              "amended harvest margin (2.500 in >=7/8 seeds) are reported "
                              "separately; no threshold is mixed with another.",
        },
        "comparability_check": {
            "objective": "original Stage 5 reward objective (not v2 target-only harvest "
                         "or shaping) for both arms",
            "control_arm_original_path": True,
            "intervention_arm_only_memory_representation_differs": True,
            "evaluation": "deterministic argmax, frozen original C1..C8 distance 6 "
                          "for Gate C comparability plus held-out C1v..C8v distance 6 "
                          "for held-out-config behaviour",
            "eval_rng_original_base": EVAL_SEED_BASE,
            "eval_rng_heldout_base": EVAL_VALIDATION_SEED_BASE,
            "disjoint_from_training_and_original_experiments": True,
            "reward_oracle_comparable": True,
        },
        "datasets": {},
    }
    for dataset in DATASETS:
        ds_gate: Dict[str, Any] = {}
        for arm in ARMS:
            seed_totals = []
            seed_harvest = []
            seed_usable = []
            seed_disc = []
            for seed in EXPERIMENT_SEEDS:
                a = per_seed["datasets"][dataset]["per_seed"][arm][str(seed)]
                seed_totals.append(float(a["episode_total_reward_mean"]))
                seed_harvest.append(float(a["episode_harvest_reward_mean"]))
                seed_usable.append(
                    float(a["episode_harvest_reward_at_usable_target_mean"]))
                seed_disc.append(
                    1.0 if a["discovery_rate_episode_fraction"] else 0.0)
            n_total_user = sum(1 for v in seed_totals if v >= USER_ORACLE_THRESHOLD)
            n_total_hist = sum(1 for v in seed_totals if v >= HISTORICAL_GATE_C_THRESHOLD)
            n_harvest = sum(1 for v in seed_harvest if v >= HARVEST_MARGIN_THRESHOLD)
            ds_gate[arm] = {
                "per_seed_episode_mean_total_reward": seed_totals,
                "per_seed_episode_mean_harvest_reward": seed_harvest,
                "per_seed_episode_mean_harvest_reward_at_usable_target": seed_usable,
                "mean_episode_total_reward_across_seeds": _mean(seed_totals),
                "median_episode_total_reward_across_seeds": _median(seed_totals),
                "min_episode_total_reward_across_seeds": min(seed_totals),
                "max_episode_total_reward_across_seeds": max(seed_totals),
                "seeds_ge_user_threshold_98.24": n_total_user,
                "user_primary_total_return_gate_passed": bool(
                    n_total_user >= USER_ORACLE_SEEDS_REQUIRED),
                "seeds_ge_historical_threshold_78.11": n_total_hist,
                "historical_total_return_reference_passed": bool(
                    n_total_hist >= GATE_C_TOTAL_SEEDS_REQUIRED),
                "seeds_ge_harvest_margin_2.500": n_harvest,
                "amended_harvest_margin_passed": bool(
                    n_harvest >= HARVEST_MARGIN_SEEDS_REQUIRED),
                "fraction_seeds_with_any_discovery_episode": _mean(seed_disc),
                "episode_discovery_rate": per_seed["datasets"][dataset][
                    "per_seed"][arm][str(seed)]["discovery_rate_episode_fraction"]
                    if len(EXPERIMENT_SEEDS) == 1 else _mean([
                        per_seed["datasets"][dataset]["per_seed"][arm][str(s)][
                            "discovery_rate_episode_fraction"] for s in EXPERIMENT_SEEDS]),
                "mean_recovery_reward": _mean([
                    float(per_seed["datasets"][dataset]["per_seed"][arm][str(s)][
                        "episode_recovery_reward_mean"]) for s in EXPERIMENT_SEEDS]),
                "exploitation_reward_mean": _mean(seed_usable),
                "harvest_frequency_mean": _mean([
                    float(per_seed["datasets"][dataset]["per_seed"][arm][str(s)][
                        "harvest_frequency_mean"]) for s in EXPERIMENT_SEEDS]),
            }
        ds_gate["gate_c_status"] = {
            "user_primary_threshold_98.24_ge4_seeds": (
                "PASSED" if (ds_gate["CONTROL_ORIGINAL"][
                    "user_primary_total_return_gate_passed"] and
                    ds_gate["INTERVENTION_CORRECTED_MEMORY"][
                    "user_primary_total_return_gate_passed"]) else "NOT_PASSED"),
            "historical_threshold_78.11_ge4_seeds": (
                "PASSED" if (ds_gate["CONTROL_ORIGINAL"][
                    "historical_total_return_reference_passed"] and
                    ds_gate["INTERVENTION_CORRECTED_MEMORY"][
                    "historical_total_return_reference_passed"]) else "NOT_PASSED"),
            "amended_harvest_margin_2.500_ge7_seeds": (
                "PASSED" if (ds_gate["CONTROL_ORIGINAL"][
                    "amended_harvest_margin_passed"] and
                    ds_gate["INTERVENTION_CORRECTED_MEMORY"][
                    "amended_harvest_margin_passed"]) else "NOT_PASSED"),
            "note": "Gate C requires total reward >= 50% of harvest-capable oracle in "
                    ">=4 independent seeds; harvest-frequency or recovery reward cannot "
                    "substitute. If total reward is composed mainly of harvest away from "
                    "the target (not learned target exploitation), that is the original "
                    "Stage 5 objective and is reported as such, not as target readiness.",
        }
        gate["datasets"][dataset] = ds_gate
    gate["overall_gate_c_status"] = {
        "user_primary_98.24_ge4_seeds_original_configs": gate["datasets"][
            "original_C1_C8_d6"]["gate_c_status"][
            "user_primary_threshold_98.24_ge4_seeds"],
        "user_primary_98.24_ge4_seeds_heldout_configs": gate["datasets"][
            "heldout_C1v_C8v_d6"]["gate_c_status"][
            "user_primary_threshold_98.24_ge4_seeds"],
        "historical_78.11_ge4_seeds_original_configs": gate["datasets"][
            "original_C1_C8_d6"]["gate_c_status"][
            "historical_threshold_78.11_ge4_seeds"],
        "amended_harvest_margin_2.500_ge7_seeds_original_configs": gate["datasets"][
            "original_C1_C8_d6"]["gate_c_status"][
            "amended_harvest_margin_2.500_ge7_seeds"],
        "claim_rule": "A Gate C claim is made only for the pre-registered user primary "
                      "total-return threshold >=98.24 in >=4/8 independent seeds on the "
                      "held-out deterministic evaluation; the historical and amended "
                      "thresholds are reported separately and never substituted.",
    }
    (OUT / "stage5_gate_c_assessment.json").write_text(
        json.dumps(gate, indent=2) + "\n")
    print("wrote stage5_gate_c_assessment.json")

    # ---------------- experiment_registry.json ----------------
    registry = {
        "artifact": "STAGE5_MEMORY_OBSERVATION_CORRECTION_EXPERIMENT_REGISTRY",
        "version": EXPERIMENT_VERSION,
        "experiment_id": EXPERIMENT_ID,
        "date": EXPERIMENT_DATE,
        "status": "COMPLETED_MATCHED_TRAINING_AND_DETERMINISTIC_EVALUATION",
        "scope": "Isolated memory-observation representation correction experiment "
                 "under original Stage 5 A_H1 condition; original code/evidence/"
                 "substrate/rewards/PPO/actions/dynamics/coverage/target generation "
                 "unchanged; corrected pathway isolated behind new experimental modules.",
        "selected_representation": {
            "id": PRIMARY_REPRESENTATION,
            "formula": "sign(x) * log1p(|x| / 1e-8) / (8 * ln(10)); computed in float64 "
                       "from exact float64 substrate memory for the same 5 local cells "
                       "(self,N,S,W,E), cast once to float32 at the observation interface; "
                       "corrected M slots bypass the running normalizer; non-M fields keep "
                       "the original raw frame and original RunningNormalizer.",
            "selection": "pre-registered after Phase A comparison of stable log1p primary, "
                         "range-matched eps=2^-153, sqrt-log1p, and references",
            "representation_alternatives_considered": [
                "stable_signed_log1p_eps1e8_f64_to_f32 (selected)",
                "stable_signed_log1p_eps2^-153_f64_to_f32",
                "signed_sqrt_log1p_eps1e8_f64_to_f32",
                "stable_signed_log1p_eps1e8_f64_to_f64 (incompatible interface)",
                "frozen_sign_log_f32_to_f32",
                "raw_float32_identity",
            ],
        },
        "conditions": {
            "control_arm": "CONTROL_ORIGINAL",
            "intervention_arm": "INTERVENTION_CORRECTED_MEMORY",
            "stage5_condition": "A_H1",
            "observation_dim": 32,
            "history": 1,
            "substrate": "UTD_RAW",
            "sensor_coverage": "unchanged local 5-cell cross (self,N,S,W,E)",
            "action_space": 6,
            "horizon": 800,
            "dwell": 400,
        },
        "arms": {
            "CONTROL_ORIGINAL": {
                "episode_class": "stage5.env_wrapper.Stage5Episode (unmodified original)",
                "policy_class": "stage5.receiver.ReceiverPolicy (unmodified original)",
                "preprocessing": "original RunningNormalizer on all 32 features",
                "representation": "original_running_normalizer",
            },
            "INTERVENTION_CORRECTED_MEMORY": {
                "episode_class": "code.corrected_env.CorrectedMemoryEpisode",
                "policy_class": "code.corrected_receiver.CorrectedMemoryReceiverPolicy",
                "preprocessing": "original RunningNormalizer for non-M fields; corrected "
                                 "M slots bypass normalizer; all other logic unchanged",
                "representation": PRIMARY_REPRESENTATION,
            },
        },
        "training": {
            "train_episodes_per_seed": TRAIN_EPISODES_PER_SEED,
            "train_distance_cycle": TRAIN_DISTANCE_CYCLE,
            "train_config_ids": TRAIN_CONFIG_IDS,
            "schedule": "seed+17 RandomState shuffles C1..C8 per distance in [6,3,6]",
            "independent_matched_seeds": EXPERIMENT_SEEDS,
            "seeds_disjoint_from": [951001, 951002, 951003, 951004, 951005, 951006,
                                    951007, 951008, 952001, 970000, 971000, 972000],
            "total_runs": 16,
            "ppo_config": {
                "hidden_dim": 64, "n_actions": 6, "lr": 3e-4, "gamma": 0.99,
                "lam": 0.95, "clip_epsilon": 0.2, "entropy_coeff": 0.01,
                "value_coeff": 0.5, "grad_clip": 0.5, "epochs": 4,
                "mini_batch_size": 128, "advantage_estimator": "gae",
            },
            "checkpoints_path": "checkpoints/{arm}/seed{seed}.pt",
            "records_path": "raw/training_records/{arm}/seed{seed}.json",
            "raw_traces_path": "raw/training_raw/{arm}/seed{seed}/",
        },
        "evaluation": {
            "policy": "deterministic argmax",
            "horizon": 800,
            "distance": EVAL_DISTANCE_PRIMARY,
            "datasets": {
                "original_C1_C8_d6": {
                    "configs": [f"C{i}" for i in range(1, 9)],
                    "eval_rng_base": EVAL_SEED_BASE,
                    "purpose": "Gate C comparability with original Stage 5 protocol",
                },
                "heldout_C1v_C8v_d6": {
                    "configs": VALIDATION_CONFIG_IDS,
                    "eval_rng_base": EVAL_VALIDATION_SEED_BASE,
                    "purpose": "held-out-config behaviour, never seen in training",
                },
            },
            "episodes_per_arm_dataset_seed": 8,
            "total_episodes": 2 * 2 * 8 * 8,
            "records_path": "raw/eval_records/{arm}/{dataset}/seed{seed}.json",
            "raw_traces_path": "raw/eval_raw/{arm}/{dataset}/seed{seed}/",
        },
        "phase_abc_validation": {
            "source": "original Stage 5 A_H1 deterministic evaluation raw trajectories "
                      "(seeds 951001..951008, C1..C8, distances 6 and 3), 128 episodes, "
                      "102400 steps, 5120 sampled full-grid frozen states",
            "phase_a_status": "PASS_WITH_QUANTIFIED_RESIDUAL_TAIL",
            "phase_b_status": "PASS",
            "phase_c_status": "TARGET_READINESS_OBSERVABLE_ONLY_IN_WINDOW_COVERAGE_LIMITATION_REMAINS",
            "validation_completed_before_training": True,
            "deliverables": [
                "representation_validation.json",
                "observation_semantics_validation.json",
                "target_readiness_observability.json",
            ],
        },
        "gate_c_registration": gate["pre_registered_thresholds"],
        "deliverables": [
            "MEMORY_OBSERVATION_CORRECTION_REPORT.md",
            "representation_validation.json",
            "observation_semantics_validation.json",
            "target_readiness_observability.json",
            "experiment_registry.json",
            "per_episode_metrics.jsonl",
            "per_seed_comparison.json",
            "learning_performance_comparison.json",
            "stage5_gate_c_assessment.json",
            "integrity_manifest.json",
        ],
        "raw_evidence_preserved": {
            "training_records": "raw/training_records/",
            "training_raw_npz": "raw/training_raw/",
            "training_summary": "raw/training_summary.json",
            "training_run_log": "raw/training_run.log",
            "eval_records": "raw/eval_records/",
            "eval_raw_npz": "raw/eval_raw/",
            "eval_summary": "raw/eval_summary.json",
            "phase_abc_raw": "raw/phase_abc_raw.json",
            "phase_abc_run_log": "raw/phase_abc_run.log",
            "semantics_tests": "raw/semantics_tests.json",
            "protected_before_snapshot": "raw/protected_before_snapshot.json",
            "checkpoints": "checkpoints/",
        },
        "protected_evidence_integrity": "see integrity_manifest.json; original files "
                                        "unchanged; no Git commits/pushes/branch changes",
        "classifications_taxonomy_available": [
            "CORRECTION_VALIDATED",
            "CORRECTION_NUMERICALLY_VALID_BUT_NO_LEARNING_GAIN",
            "CORRECTION_IMPROVES_LEARNING_BUT_GATE_C_NOT_PASSED",
            "CORRECTION_PASSES_GATE_C",
            "OBSERVABILITY_LIMITATION_REMAINS",
            "NUMERICAL_CORRECTION_INSUFFICIENT",
            "INSUFFICIENT_EVIDENCE",
        ],
    }
    (OUT / "experiment_registry.json").write_text(
        json.dumps(registry, indent=2) + "\n")
    print("wrote experiment_registry.json")

    # concise console summary
    for dataset in DATASETS:
        print(f"\n=== {dataset} ===")
        for arm in ARMS:
            g = gate["datasets"][dataset][arm]
            print(f"{arm}: total_mean={g['mean_episode_total_reward_across_seeds']:.4f} "
                  f"harvest_mean={_mean(g['per_seed_episode_mean_harvest_reward']):.4f} "
                  f"usable_target_reward={g['exploitation_reward_mean']:.4f} "
                  f"disc_rate={g['episode_discovery_rate']:.4f} "
                  f"harvest_freq={g['harvest_frequency_mean']:.4f} "
                  f"n>=98.24={g['seeds_ge_user_threshold_98.24']} "
                  f"n>=78.11={g['seeds_ge_historical_threshold_78.11']} "
                  f"n>=2.5={g['seeds_ge_harvest_margin_2.500']}")
        print("status:", gate["datasets"][dataset]["gate_c_status"])
    print("\noverall:", json.dumps(gate["overall_gate_c_status"], indent=2))


if __name__ == "__main__":
    main()
