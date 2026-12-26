"""Stage 5 statistical analysis of trained receiver evaluation records."""
from __future__ import annotations

import glob
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from preflight.common import RESULTS_DIR, write_json
from .constants import (
    ALPHA,
    BOOTSTRAP_N,
    BOOTSTRAP_SEED,
    CONDITIONS,
    EVAL_DISTANCE_PRIMARY,
    EVAL_DISTANCE_SECONDARY,
    GATE_C_TOTAL_SEEDS_REQUIRED,
    GATE_C_TOTAL_THRESHOLD,
    N_SEEDS,
    ORDERED_PRIMARIES,
    PRIMARY_CONDITION,
    QUALIFYING_SEEDS_REQUIRED,
    STAGE4_ODLGS_RAW_HARVEST,
    STAGE4_ODLGS_RAW_RECOVERY,
    STAGE4_ODLGS_RAW_TOTAL,
    STAGE4_ORACLE_TOTAL,
    TRAINING_SEEDS,
)

METRICS = [
    "total_reward", "harvest_reward", "recovery_reward", "survival_reward",
    "degradation_reward", "degradation_cost", "harvest_at_target_reward",
    "harvest_at_usable_target_reward", "harvest_away_reward", "harvest_steps",
    "harvest_frequency", "harvest_at_target_steps", "at_target_steps",
    "eligible_steps", "discovered", "first_discovery_step", "first_eligible_step",
    "false_discovery_episode", "moves_attempted", "moves_effective",
    "distance_travelled_manhattan", "target_resource_depletion",
    "min_target_resource", "target_usable_steps", "global_A_change",
    "global_M_change", "global_D_change", "max_target_A", "max_target_M",
]


def _bootstrap_mean_ci(vals: Sequence[float], seed: int = BOOTSTRAP_SEED,
                       n_boot: int = BOOTSTRAP_N) -> Optional[List[float]]:
    arr = np.asarray(vals, dtype=np.float64)
    if arr.size == 0:
        return None
    rng = np.random.RandomState(int(seed))
    idx = rng.randint(0, arr.size, size=(int(n_boot), arr.size))
    means = arr[idx].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> Optional[List[float]]:
    if n <= 0:
        return None
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return [max(0.0, center - half), min(1.0, center + half)]


def _binomial_greater_p(k: int, n: int, p0: float = 0.5) -> float:
    if k <= 0:
        return 1.0
    return float(sum(math.comb(n, i) * (p0 ** i) * ((1 - p0) ** (n - i))
                     for i in range(int(k), int(n) + 1)))


def _exact_sign_flip_p(diffs: Sequence[float], greater: bool = True) -> float:
    d = np.asarray(diffs, dtype=np.float64)
    n = len(d)
    if n == 0:
        return 1.0
    obs = float(d.mean())
    count = 0
    total = 1 << n
    for mask in range(total):
        signs = np.array([1.0 if (mask >> i) & 1 else -1.0 for i in range(n)])
        stat = float((signs * d).mean())
        if greater:
            if stat >= obs - 1e-12:
                count += 1
        else:
            if stat <= obs + 1e-12:
                count += 1
    return float(count / total)


def _paired_effect(a: Sequence[float], b: Sequence[float]) -> Dict[str, Any]:
    x = np.asarray(a, dtype=np.float64)
    y = np.asarray(b, dtype=np.float64)
    diff = x - y
    n = len(diff)
    mean_diff = float(diff.mean()) if n else None
    sd_diff = float(diff.std(ddof=1)) if n > 1 else None
    dz = (mean_diff / sd_diff) if (sd_diff is not None and sd_diff > 0) else None
    hedges = None
    if dz is not None and n > 1:
        j = 1.0 - 3.0 / (4.0 * (n - 1) - 1.0)
        hedges = float(dz * j)
    rng = np.random.RandomState(BOOTSTRAP_SEED)
    if n:
        idx = rng.randint(0, n, size=(BOOTSTRAP_N, n))
        boot = diff[idx].mean(axis=1)
        ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    else:
        ci = None
    mean_b = float(y.mean()) if n else None
    rel = (mean_diff / mean_b) if (mean_b not in (None, 0.0) and mean_diff is not None) else None
    return {
        "n_pairs": int(n),
        "mean_a": float(x.mean()) if n else None,
        "mean_b": mean_b,
        "mean_difference_a_minus_b": mean_diff,
        "median_difference_a_minus_b": float(np.median(diff)) if n else None,
        "sd_difference": sd_diff,
        "relative_difference": rel,
        "cohens_dz": dz,
        "hedges_g_av": hedges,
        "bootstrap_95_ci_difference": ci,
        "n_positive": int(np.sum(diff > 0)),
        "n_negative": int(np.sum(diff < 0)),
        "n_zero": int(np.sum(diff == 0)),
        "exact_sign_flip_one_sided_greater_p": _exact_sign_flip_p(diff, greater=True),
        "exact_sign_flip_one_sided_less_p": _exact_sign_flip_p(diff, greater=False),
        "all_differences": [float(v) for v in diff],
    }


def _summarize_values(vals: Sequence[float], seed_offset: int = 0) -> Dict[str, Any]:
    arr = np.asarray(vals, dtype=np.float64)
    if arr.size == 0:
        return {"n": 0}
    return {
        "n": int(arr.size),
        "mean": float(arr.mean()),
        "std": float(arr.std(ddof=1)) if arr.size > 1 else 0.0,
        "median": float(np.median(arr)),
        "min": float(arr.min()),
        "max": float(arr.max()),
        "bootstrap_95_ci_mean": _bootstrap_mean_ci(arr, seed=BOOTSTRAP_SEED + seed_offset),
        "values": [float(v) for v in arr],
    }


def load_records(distance: int) -> Tuple[Dict[Tuple[str, int], List[Dict[str, Any]]],
                                          List[Dict[str, Any]]]:
    records: Dict[Tuple[str, int], List[Dict[str, Any]]] = {}
    errors: List[Dict[str, Any]] = []
    pattern = str(RESULTS_DIR / "stage5_eval_records" / "*" / f"seed*_d{int(distance)}.json")
    for path in sorted(glob.glob(pattern)):
        d = json.load(open(path, encoding="utf-8"))
        key = (d["condition"], int(d["training_seed"]))
        records[key] = d.get("episodes", [])
        for e in d.get("errors", []):
            errors.append({"condition": d["condition"], "training_seed": d["training_seed"],
                           "distance": distance, "error": e})
        if not d.get("complete", False):
            errors.append({"condition": d["condition"], "training_seed": d["training_seed"],
                           "distance": distance,
                           "error": "incomplete_or_missing_episodes"})
    return records, errors


def seed_level(records: Dict[Tuple[str, int], List[Dict[str, Any]]],
               condition: str, seed: int, metric: str) -> Optional[float]:
    eps = records.get((condition, seed))
    if not eps:
        return None
    vals = []
    for e in eps:
        v = e.get(metric)
        if v is None:
            continue
        vals.append(float(v))
    if not vals:
        return None
    return float(np.mean(vals))


def seed_metric_vector(records, condition: str, metric: str) -> List[float]:
    out = []
    for s in TRAINING_SEEDS:
        v = seed_level(records, condition, s, metric)
        out.append(np.nan if v is None else float(v))
    return out


def holm_adjust(comparisons: List[Dict[str, Any]]) -> None:
    m = len(comparisons)
    order = sorted(range(m), key=lambda i: comparisons[i]["p_value"])
    prev = 0.0
    for rank, idx in enumerate(order):
        adj = min(1.0, comparisons[idx]["p_value"] * (m - rank))
        adj = max(prev, adj)
        prev = adj
        comparisons[idx]["holm_adjusted_p"] = float(adj)
        comparisons[idx]["holm_significant_alpha_0.05"] = bool(adj <= ALPHA)


def analyze_distance(distance: int) -> Dict[str, Any]:
    records, errors = load_records(distance)
    oracle_ref = json.load(open(
        RESULTS_DIR / "stage5_oracle" / "stage5_harvest_oracle_reference.json", encoding="utf-8"))
    oracle_harvest_ref = float(oracle_ref["summary"]["harvest_reward"]["mean"])
    practical_margin = 0.10 * oracle_harvest_ref
    complete_pairs = []
    for cond in CONDITIONS:
        for s in TRAINING_SEEDS:
            eps = records.get((cond, s))
            if eps and len(eps) == 8:
                complete_pairs.append((cond, s))

    per_condition: Dict[str, Any] = {}
    for cond in CONDITIONS:
        eps_all = []
        seed_tables = {}
        for s in TRAINING_SEEDS:
            eps = records.get((cond, s), [])
            eps_all.extend(eps)
            row = {"training_seed": int(s), "n_episodes": len(eps)}
            for metric in METRICS:
                row[metric] = seed_level(records, cond, s, metric)
            seed_tables[str(s)] = row
        cond_summary = {
            "n_seeds_complete": int(sum(1 for s in TRAINING_SEEDS
                                        if len(records.get((cond, s), [])) == 8)),
            "n_episodes_total": len(eps_all),
            "metrics": {},
            "per_seed": seed_tables,
        }
        for metric in METRICS:
            vec = [seed_tables[str(s)][metric] for s in TRAINING_SEEDS]
            vec_valid = [v for v in vec if v is not None and np.isfinite(v)]
            # Handle discovery-time as mean among discovered episodes per seed
            if metric in ("first_discovery_step", "first_eligible_step"):
                seed_vals = []
                for s in TRAINING_SEEDS:
                    eps = records.get((cond, s), [])
                    vals = [float(e[metric]) for e in eps if e.get(metric) is not None]
                    seed_vals.append(float(np.mean(vals)) if vals else None)
                vec_valid = [v for v in seed_vals if v is not None]
                cond_summary["metrics"][metric] = {
                    "seed_values_among_discovered": seed_vals,
                    "seed_defined_count": len(vec_valid),
                    "mean_among_discovered": float(np.mean(vec_valid)) if vec_valid else None,
                    "median_among_discovered": float(np.median(vec_valid)) if vec_valid else None,
                }
                continue
            summary = _summarize_values(vec_valid)
            if metric in ("discovered", "false_discovery_episode"):
                n_ep = len(eps_all)
                k_ep = int(sum(1 for e in eps_all if bool(e.get(metric))))
                summary["episode_count"] = k_ep
                summary["episode_rate"] = (k_ep / n_ep) if n_ep else None
                summary["episode_wilson_95_ci"] = _wilson(k_ep, n_ep)
                summary["seed_qualifying_count_positive"] = int(sum(1 for v in vec_valid if v > 0))
            cond_summary["metrics"][metric] = summary
        per_condition[cond] = cond_summary

    # Primary Gate C evaluation (A_H1 harvest)
    primary_vec = seed_metric_vector(records, PRIMARY_CONDITION, "harvest_reward")
    qualifying = [bool(np.isfinite(v) and v >= practical_margin) for v in primary_vec]
    k_qual = int(sum(qualifying))
    binom_p = _binomial_greater_p(k_qual, N_SEEDS, 0.5)
    p1_pass = bool(k_qual >= QUALIFYING_SEEDS_REQUIRED and binom_p <= ALPHA)
    primary_eval = {
        "condition": PRIMARY_CONDITION,
        "endpoint": "harvest_reward",
        "practical_margin": practical_margin,
        "oracle_reference_harvest_reward": oracle_harvest_ref,
        "seeds": [int(s) for s in TRAINING_SEEDS],
        "seed_mean_harvest_rewards": [float(v) if np.isfinite(v) else None for v in primary_vec],
        "qualifying_flags": qualifying,
        "n_qualifying": k_qual,
        "n_seeds": N_SEEDS,
        "qualifying_required": QUALIFYING_SEEDS_REQUIRED,
        "wilson_95_ci_qualifying_proportion": _wilson(k_qual, N_SEEDS),
        "exact_one_sided_binomial_p_vs_p0_0.5": binom_p,
        "alpha": ALPHA,
        "P1_pass": p1_pass,
        "p_values_reference": {"4/4": 0.0625, "5/5": 0.03125,
                               "7/8": 0.03515625, "8/8": 0.00390625},
    }
    # Historical total-return Gate C operational criterion
    total_vec = seed_metric_vector(records, PRIMARY_CONDITION, "total_reward")
    total_qual = [bool(np.isfinite(v) and v >= GATE_C_TOTAL_THRESHOLD) for v in total_vec]
    historical_total = {
        "condition": PRIMARY_CONDITION,
        "criterion": "per-seed mean total return >= 78.11 (50% of 156.22) in >=4 seeds",
        "threshold": GATE_C_TOTAL_THRESHOLD,
        "seed_mean_total_returns": [float(v) if np.isfinite(v) else None for v in total_vec],
        "qualifying_flags": total_qual,
        "n_qualifying": int(sum(total_qual)),
        "seeds_required": GATE_C_TOTAL_SEEDS_REQUIRED,
        "operational_criterion_met": bool(sum(total_qual) >= GATE_C_TOTAL_SEEDS_REQUIRED),
        "interpretation": "historical total-return criterion reported separately; not proof of novel learned behavior",
    }
    # All A-H conditions historical total criterion for transparency
    historical_total_by_condition = {}
    for cond in CONDITIONS:
        tv = seed_metric_vector(records, cond, "total_reward")
        q = [bool(np.isfinite(v) and v >= GATE_C_TOTAL_THRESHOLD) for v in tv]
        historical_total_by_condition[cond] = {
            "seed_mean_total_returns": [float(v) if np.isfinite(v) else None for v in tv],
            "n_qualifying": int(sum(q)),
            "operational_criterion_met": bool(sum(q) >= GATE_C_TOTAL_SEEDS_REQUIRED),
        }

    # Ordered primaries P1, P2, P3
    ordered = []
    ordered.append({
        "id": "P1", "name": "primary_harvest_A_H1",
        "description": ORDERED_PRIMARIES[0]["description"],
        "p_value": binom_p,
        "pass": p1_pass,
        "detail": primary_eval,
    })
    for pid, name, cond_a, cond_b, desc in [
        ("P2", "retention_A_H5_gt_F_H5", "A_H5", "F_H5",
         "A_H5 harvest reward > F_H5 temporal-shuffled control (paired sign-flip)"),
        ("P3", "utd_A_H1_gt_scalar_B_H1", "A_H1", "B_H1",
         "A_H1 harvest reward > B_H1 scalar control (paired sign-flip)"),
    ]:
        a = np.asarray(seed_metric_vector(records, cond_a, "harvest_reward"), dtype=np.float64)
        b = np.asarray(seed_metric_vector(records, cond_b, "harvest_reward"), dtype=np.float64)
        mask = np.isfinite(a) & np.isfinite(b)
        eff = _paired_effect(a[mask], b[mask])
        p = eff["exact_sign_flip_one_sided_greater_p"]
        ordered.append({
            "id": pid, "name": name, "description": desc,
            "p_value": p, "pass": bool(p <= ALPHA and eff["mean_difference_a_minus_b"] > 0),
            "effect": eff,
        })
    seq_stopped = False
    for item in ordered:
        item["evaluated_in_sequence"] = not seq_stopped
        if not seq_stopped and not item["pass"]:
            seq_stopped = True
        item["sequence_reached"] = item["evaluated_in_sequence"]

    # Secondary comparisons (Holm within family)
    secondary_specs = [
        ("A_H3_vs_A_H1_harvest", "A_H3", "A_H1", "harvest_reward"),
        ("A_H5_vs_A_H1_harvest", "A_H5", "A_H1", "harvest_reward"),
        ("A_H1_vs_E_H1_harvest", "A_H1", "E_H1", "harvest_reward"),
        ("A_H1_vs_C_H1_harvest", "A_H1", "C_H1", "harvest_reward"),
        ("A_H5_vs_C_H5_harvest", "A_H5", "C_H5", "harvest_reward"),
        ("A_H5_vs_A_H1_recovery", "A_H5", "A_H1", "recovery_reward"),
        ("A_H1_vs_B_H1_recovery", "A_H1", "B_H1", "recovery_reward"),
        ("A_H1_vs_E_H1_total", "A_H1", "E_H1", "total_reward"),
        ("A_H1_vs_C_H1_total", "A_H1", "C_H1", "total_reward"),
        ("A_H1_vs_B_H1_total", "A_H1", "B_H1", "total_reward"),
        ("A_H5_vs_F_H5_recovery", "A_H5", "F_H5", "recovery_reward"),
        ("A_H1_vs_A_H3_harvest", "A_H1", "A_H3", "harvest_reward"),
        ("A_H1_vs_A_H5_harvest", "A_H1", "A_H5", "harvest_reward"),
    ]
    secondary = []
    for name, ca, cb, metric in secondary_specs:
        a = np.asarray(seed_metric_vector(records, ca, metric), dtype=np.float64)
        b = np.asarray(seed_metric_vector(records, cb, metric), dtype=np.float64)
        mask = np.isfinite(a) & np.isfinite(b)
        eff = _paired_effect(a[mask], b[mask])
        secondary.append({
            "name": name, "condition_a": ca, "condition_b": cb, "metric": metric,
            "p_value": eff["exact_sign_flip_one_sided_greater_p"],
            "effect": eff,
        })
    holm_adjust(secondary)

    # Historical Stage 4 OD-LGS comparison (different unit type; descriptive)
    odlgs = {
        "source": "Stage 4 frozen results (32 scripted environment replications per distance per arm; not independent trained seeds)",
        "distance": 6,
        "arm": "RAW OD-LGS",
        "mean_total_return": STAGE4_ODLGS_RAW_TOTAL,
        "mean_recovery_return": STAGE4_ODLGS_RAW_RECOVERY,
        "mean_harvest_return": STAGE4_ODLGS_RAW_HARVEST,
        "discovery_count": "32/32",
        "comparison_note": "historical scripted baseline; no Stage 5 rerun; unit type differs from learned training seeds",
    }
    oracle_comparison = {
        "original_stage4_oracle_total": STAGE4_ORACLE_TOTAL,
        "original_stage4_oracle_harvest": 0.0,
        "new_harvest_oracle": {
            "id": oracle_ref["oracle_id"],
            "definition": oracle_ref["definition"],
            "mean_total_reward": oracle_ref["summary"]["total_reward"]["mean"],
            "mean_harvest_reward": oracle_ref["summary"]["harvest_reward"]["mean"],
            "mean_recovery_reward": oracle_ref["summary"]["recovery_reward"]["mean"],
            "mean_survival_reward": oracle_ref["summary"]["survival_reward"]["mean"],
            "mean_degradation_reward": oracle_ref["summary"]["degradation_reward"]["mean"],
            "mean_harvest_steps": oracle_ref["summary"]["harvest_steps"]["mean"],
        },
        "practical_margin_value": practical_margin,
    }

    return {
        "distance": int(distance),
        "n_complete_condition_seed_pairs": len(complete_pairs),
        "errors": errors,
        "per_condition": per_condition,
        "primary_gate_c_harvest_evaluation": primary_eval,
        "historical_total_return_gate_c": historical_total,
        "historical_total_return_by_condition": historical_total_by_condition,
        "ordered_primaries": ordered,
        "secondary_comparisons_holm": secondary,
        "odlgs_baseline": odlgs,
        "oracle_comparison": oracle_comparison,
    }


def main():
    d6 = analyze_distance(EVAL_DISTANCE_PRIMARY)
    d3_path_exists = any((RESULTS_DIR / "stage5_eval_records").glob("*/*_d3.json"))
    d3 = analyze_distance(EVAL_DISTANCE_SECONDARY) if d3_path_exists else None
    out = {
        "artifact": "STAGE5_STATISTICAL_ANALYSIS",
        "version": "1.0",
        "primary_distance": EVAL_DISTANCE_PRIMARY,
        "secondary_distance": EVAL_DISTANCE_SECONDARY,
        "statistical_procedure": {
            "n_seeds": N_SEEDS,
            "alpha": ALPHA,
            "bootstrap_n": BOOTSTRAP_N,
            "bootstrap_seed": BOOTSTRAP_SEED,
            "fixed_sequence_ordered_primaries": ORDERED_PRIMARIES,
        },
        "distance_6": d6,
        "distance_3": d3,
    }
    write_json(RESULTS_DIR / "stage5_stats" / "stage5_statistics.json", out)
    print(json.dumps({
        "distance_6_primary": {
            "n_complete_pairs": d6["n_complete_condition_seed_pairs"],
            "primary_seed_harvest": d6["primary_gate_c_harvest_evaluation"]["seed_mean_harvest_rewards"],
            "n_qualifying": d6["primary_gate_c_harvest_evaluation"]["n_qualifying"],
            "P1_pass": d6["primary_gate_c_harvest_evaluation"]["P1_pass"],
            "historical_total_qualifying": d6["historical_total_return_gate_c"]["n_qualifying"],
            "ordered_primaries": [(o["id"], o["pass"], o["p_value"]) for o in d6["ordered_primaries"]],
        },
        "distance_3_present": d3 is not None,
    }, indent=2))


if __name__ == "__main__":
    main()
