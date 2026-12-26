"""Stage 5 harvest-capable oracle calibration (pre-training, frozen reference).

Runs the pre-registered candidate oracle schedule grid on C1..C8 at the primary
distance 6 using the frozen pre-horizon snapshots, selects the harvest-capable
oracle maximizing mean total reward subject to positive mean harvest reward,
and records per-configuration and seed-level details.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List

import multiprocessing as mp
import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, write_json
from stage5.env_wrapper import load_configs, load_snapshots_file
from stage5.oracle import candidate_policies, run_oracle_episode

_SNAP_CACHE = None


def _get_snaps():
    global _SNAP_CACHE
    if _SNAP_CACHE is None:
        _SNAP_CACHE = load_snapshots_file(6)
    return _SNAP_CACHE


def _worker(job):
    policy, cid, distance = job
    configs = load_configs()
    snaps = _get_snaps()
    rec = run_oracle_episode(configs[cid], distance, snaps[cid], policy, env_seed=0)
    # Summary record without long traces for the calibration grid.
    summary = {k: v for k, v in rec.items() if not k.endswith("_trace")}
    return summary


def _summarize(records: List[Dict[str, Any]], key: str) -> Dict[str, Any]:
    vals = np.array([float(r[key]) for r in records], dtype=np.float64)
    return {
        "mean": float(np.mean(vals)),
        "std": float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0,
        "median": float(np.median(vals)),
        "min": float(np.min(vals)),
        "max": float(np.max(vals)),
    }


def main():
    configs = load_configs()
    snaps = load_snapshots_file(6)
    policies = candidate_policies()
    jobs = [(p, cid, 6) for p in policies for cid in sorted(configs)]
    with ProcessPoolExecutor(max_workers=4, mp_context=mp.get_context("spawn")) as ex:
        records = list(ex.map(_worker, jobs))

    by_policy: Dict[str, List[Dict[str, Any]]] = {}
    for r in records:
        by_policy.setdefault(r["policy"]["name"], []).append(r)

    grid = []
    for p in policies:
        name = p["name"]
        recs = sorted(by_policy[name], key=lambda r: r["config_id"])
        summary = {
            "policy": p,
            "n_configs": len(recs),
            "mean_total_reward": _summarize(recs, "total_reward")["mean"],
            "mean_harvest_reward": _summarize(recs, "harvest_reward")["mean"],
            "mean_recovery_reward": _summarize(recs, "recovery_reward")["mean"],
            "mean_survival_reward": _summarize(recs, "survival_reward")["mean"],
            "mean_degradation_reward": _summarize(recs, "degradation_reward")["mean"],
            "mean_harvest_steps": _summarize(recs, "harvest_steps")["mean"],
            "mean_at_target_steps": _summarize(recs, "at_target_steps")["mean"],
            "mean_eligible_steps": _summarize(recs, "eligible_steps")["mean"],
            "discovery_count": int(sum(1 for r in recs if r["discovered"])),
            "mean_final_target_resource": _summarize(recs, "final_target_resource")["mean"],
            "mean_target_resource_depletion": _summarize(
                recs, "target_resource_depletion")["mean"],
            "per_config": recs,
            "summary_by_metric": {
                "total_reward": _summarize(recs, "total_reward"),
                "harvest_reward": _summarize(recs, "harvest_reward"),
                "recovery_reward": _summarize(recs, "recovery_reward"),
                "harvest_steps": _summarize(recs, "harvest_steps"),
                "eligible_steps": _summarize(recs, "eligible_steps"),
            },
        }
        grid.append(summary)

    # Pre-registered selection rule: positive mean harvest reward; maximize mean
    # total reward; tie-break smaller mean harvest_steps then policy name.
    eligible = [g for g in grid if g["mean_harvest_reward"] > 0.0]
    eligible.sort(key=lambda g: (-g["mean_total_reward"],
                                 g["mean_harvest_steps"],
                                 g["policy"]["name"]))
    selected = eligible[0]
    selection = {
        "rule": ("Among candidates with mean harvest reward > 0 across C1..C8 at "
                 "distance 6, select maximum mean total receiver reward; tie-break "
                 "smaller mean harvest steps, then policy name."),
        "n_candidates": len(grid),
        "n_eligible_positive_harvest": len(eligible),
        "selected_policy": selected["policy"],
        "selected_mean_total_reward": selected["mean_total_reward"],
        "selected_mean_harvest_reward": selected["mean_harvest_reward"],
        "selected_mean_recovery_reward": selected["mean_recovery_reward"],
        "selected_mean_degradation_reward": selected["mean_degradation_reward"],
        "selected_mean_survival_reward": selected["mean_survival_reward"],
    }
    calibration = {
        "artifact": "STAGE5_HARVEST_ORACLE_CALIBRATION",
        "version": "1.0",
        "distance": 6,
        "configurations": sorted(configs),
        "candidate_grid": grid,
        "selection": selection,
        "original_stage4_oracle_check": next(
            g for g in grid if g["policy"]["name"] == "rest_only"),
    }
    write_json(RESULTS_DIR / "stage5_oracle" / "stage5_oracle_calibration.json", calibration)

    # Run selected oracle with full traces on C1..C8 d6 and 4 environment seeds.
    sel_policy = selected["policy"]
    ref_records = []
    for cid in sorted(configs):
        ref_records.append(run_oracle_episode(configs[cid], 6, snaps[cid], sel_policy, env_seed=0))
    seed_records = []
    for env_seed in range(4):
        for cid in sorted(configs):
            rec = run_oracle_episode(configs[cid], 6, snaps[cid], sel_policy,
                                     env_seed=env_seed)
            seed_records.append({k: v for k, v in rec.items() if not k.endswith("_trace")})
    # Environment seed variability
    seed_means = {}
    for metric in ("total_reward", "harvest_reward", "recovery_reward",
                   "degradation_reward", "survival_reward"):
        vals_by_seed = []
        for env_seed in range(4):
            vals = [float(r[metric]) for r in seed_records if r["env_seed"] == env_seed]
            vals_by_seed.append(float(np.mean(vals)))
        seed_means[metric] = {
            "per_env_seed_means": vals_by_seed,
            "std_across_env_seeds": float(np.std(vals_by_seed, ddof=1)),
            "note": "production reset is deterministic IC-0; env seed is inert",
        }
    summary_metrics = {}
    for metric in ("total_reward", "harvest_reward", "recovery_reward",
                   "degradation_reward", "survival_reward", "harvest_steps",
                   "eligible_steps", "at_target_steps", "harvest_at_target_steps",
                   "harvest_at_usable_target_steps", "harvest_at_target_reward",
                   "harvest_away_reward", "target_resource_depletion",
                   "final_target_resource"):
        summary_metrics[metric] = _summarize(ref_records, metric)
    ref = {
        "artifact": "STAGE5_HARVEST_ORACLE_REFERENCE",
        "version": "1.0",
        "oracle_id": "STAGE5_HARVEST_ORACLE_V1",
        "definition": selected["policy"],
        "privileges": [
            "target coordinates for navigation",
            "target cell state (activation/memory/etc.) for registered candidate schedules",
            "target cell resource for resource-threshold candidates",
            "horizon step counter for periodic candidates",
        ],
        "receiver_horizon_steps": 800,
        "sender_schedule": "Stage 4 DwellThenLeave: 400-step HARVEST dwell at target, then axis-first move to park, REST",
        "distance": 6,
        "configurations": sorted(configs),
        "summary": summary_metrics,
        "per_config": ref_records,
        "env_seed_variability": seed_means,
        "selection": selection,
        "original_stage4_oracle_reference": {
            "controller": "PRIVILEGED_TARGET_ORACLE (navigate then REST; preserved in Stage 4)",
            "mean_total_return_stage4": 156.22,
            "mean_recovery_return_stage4": 148.22,
            "mean_harvest_return_stage4": 0.0,
            "calibration_rest_only_mean_total": selection and next(
                g["mean_total_reward"] for g in grid if g["policy"]["name"] == "rest_only"),
            "calibration_rest_only_mean_recovery": next(
                g["mean_recovery_reward"] for g in grid if g["policy"]["name"] == "rest_only"),
        },
        "practical_margin_reference": {
            "matched_harvest_reference": "mean harvest reward of STAGE5_HARVEST_ORACLE_V1 across C1..C8 distance 6",
            "reference_value": selected["mean_harvest_reward"],
            "margin_fraction": 0.10,
            "practical_margin_value": 0.10 * selected["mean_harvest_reward"],
        },
    }
    write_json(RESULTS_DIR / "stage5_oracle" / "stage5_harvest_oracle_reference.json", ref)
    print(json.dumps({
        "selected": selected["policy"],
        "selected_mean_total": selected["mean_total_reward"],
        "selected_mean_harvest": selected["mean_harvest_reward"],
        "selected_mean_recovery": selected["mean_recovery_reward"],
        "rest_only_total": next(g["mean_total_reward"] for g in grid
                                if g["policy"]["name"] == "rest_only"),
        "harvest_always_total": next(g["mean_total_reward"] for g in grid
                                     if g["policy"]["name"] == "harvest_always"),
        "harvest_always_harvest": next(g["mean_harvest_reward"] for g in grid
                                       if g["policy"]["name"] == "harvest_always"),
        "practical_margin": 0.10 * selected["mean_harvest_reward"],
    }, indent=2))


if __name__ == "__main__":
    main()
