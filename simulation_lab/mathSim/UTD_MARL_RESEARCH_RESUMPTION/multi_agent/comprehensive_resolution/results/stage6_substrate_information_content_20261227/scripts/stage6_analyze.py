"""Stage 6 analysis: production, persistence, decoder information/controls/verdicts.

Recomputes every reported aggregate from raw episode npz records under raw_results/.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from stage6_common import (
    EXPERIMENT_DIR, RAW_DIR, EPISODE_DIR, DATE, PROBE, GRID_W, GRID_H,
    SEED_CONFIGS, SEED_BY_ID, TRAIN_SEEDS, TEST_SEEDS, CONDITIONS,
    FOLLOW_OFFSETS, DECODER_TIME_OFFSETS, STATE_ATTRS, STATE_INDEX,
    OBS_FIELDS, PRODUCED_STATE_FIELDS, DIAGNOSTIC_FIELDS,
    substrate_features_from_obs, ordinary_features_from_obs, sha256_file,
    write_json, read_json,
)
from stage6_analysis_lib import (
    paired_mean_ci, signflip_permutation_p, paired_contrast, holm_adjust,
    fit_predict, classification_metrics, grouped_bootstrap_ci,
    grouped_bootstrap_delta, per_seed_balanced_accuracy, paired_seed_diff_contrast,
    label_permutation_test, make_model, RNG_SEED, N_BOOT,
)


# =====================================================================================
# Loading raw episodes
# =====================================================================================
def load_episodes() -> Tuple[Dict[Tuple[int, str], Dict[str, Any]], Dict[str, Any]]:
    expected = [(c["seed"], cond) for c in SEED_CONFIGS for cond in CONDITIONS]
    episodes: Dict[Tuple[int, str], Dict[str, Any]] = {}
    missing: List[Dict[str, Any]] = []
    for seed, cond in expected:
        npz_path = EPISODE_DIR / f"seed_{seed}_{cond}.npz"
        meta_path = EPISODE_DIR / f"seed_{seed}_{cond}.json"
        if not npz_path.exists() or not meta_path.exists():
            missing.append({"seed": seed, "condition": cond, "reason": "missing npz or metadata"})
            continue
        meta = read_json(meta_path)
        actual_hash = sha256_file(npz_path)
        if actual_hash != meta.get("raw_sha256"):
            missing.append({"seed": seed, "condition": cond,
                            "reason": "raw sha256 mismatch vs metadata"})
            continue
        data = np.load(npz_path)
        rec = {
            "seed": seed, "condition": cond, "meta": meta, "path": str(npz_path),
            "init_state": data["init_state"], "init_resource": data["init_resource"],
            "init_local_obs": data["init_local_obs"],
            "states": data["states"], "resources": data["resources"],
            "local_obs": data["local_obs"], "t_values": data["t_values"],
            "offsets": data["offsets"], "field_names": [str(x) for x in data["field_names"]],
        }
        if list(rec["offsets"].astype(int)) != FOLLOW_OFFSETS:
            missing.append({"seed": seed, "condition": cond, "reason": "unexpected offsets"})
            continue
        episodes[(seed, cond)] = rec
    run_log_path = RAW_DIR / "run_log.json"
    run_log = read_json(run_log_path) if run_log_path.exists() else {}
    load_info = {
        "expected_episodes": len(expected),
        "loaded_episodes": len(episodes),
        "missing_or_failed": missing,
        "run_log_attempted": run_log.get("attempted_episodes"),
        "run_log_completed": run_log.get("completed_episodes"),
        "run_log_failed": run_log.get("failed_episodes"),
        "backend": run_log.get("backend", {}),
    }
    return episodes, load_info


def _state_grid(state: np.ndarray, field: str) -> np.ndarray:
    """Return (H,W) array with [y,x] indexing from (13,X,Z) state arrays."""
    return np.asarray(state[STATE_INDEX[field], :, :], dtype=np.float64).T


def _target_val(state: np.ndarray, field: str, target: Tuple[int, int]) -> float:
    return float(state[STATE_INDEX[field], int(target[0]), int(target[1])])


def _grid_stats(state: np.ndarray, target: Tuple[int, int]) -> Dict[str, Dict[str, float]]:
    out = {}
    for name in STATE_ATTRS:
        g = _state_grid(state, name)
        out[name] = {
            "sum": float(g.sum()),
            "mean": float(g.mean()),
            "max": float(g.max()),
            "min": float(g.min()),
            "nonzero_count": int(np.sum(np.abs(g) > 1e-12)),
            "target_cell": _target_val(state, name, target),
        }
    return out


def _extent_counts(state: np.ndarray, field: str,
                   thresholds: Sequence[float] = (1e-6, 1e-4, 1e-2, 0.1)) -> Dict[str, int]:
    g = _state_grid(state, field)
    return {str(th): int(np.sum(g > th)) for th in thresholds}


def _radial_profile(state: np.ndarray, field: str, target: Tuple[int, int],
                    max_dist: int = 10) -> List[Dict[str, Any]]:
    g = _state_grid(state, field)
    tx, ty = int(target[0]), int(target[1])
    rows = []
    for radius in range(max_dist + 1):
        vals = []
        for y in range(max(0, ty - radius), min(GRID_H, ty + radius + 1)):
            for x in range(max(0, tx - radius), min(GRID_W, tx + radius + 1)):
                if max(abs(x - tx), abs(y - ty)) == radius:
                    vals.append(float(g[y, x]))
        rows.append({
            "chebyshev_radius": radius,
            "n_cells": len(vals),
            "mean": float(np.mean(vals)) if vals else None,
            "max": float(np.max(vals)) if vals else None,
            "sum": float(np.sum(vals)) if vals else None,
        })
    return rows


# =====================================================================================
# Production
# =====================================================================================
def analyze_production(episodes: Dict[Tuple[int, str], Dict[str, Any]],
                       load_info: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    seed_rows = []
    primary_by_cond: Dict[str, List[float]] = {c: [] for c in CONDITIONS}
    field_cell: Dict[str, Dict[str, List[float]]] = {
        f: {c: [] for c in CONDITIONS} for f in STATE_ATTRS
    }
    field_sum: Dict[str, Dict[str, List[float]]] = {
        f: {c: [] for c in CONDITIONS} for f in PRODUCED_STATE_FIELDS + DIAGNOSTIC_FIELDS
    }
    extent_M: Dict[str, List[Dict[str, int]]] = {c: [] for c in CONDITIONS}
    max_change: Dict[str, List[float]] = {c: [] for c in CONDITIONS}
    radial_M: Dict[str, List[List[Dict[str, Any]]]] = {c: [] for c in CONDITIONS}
    radial_A: Dict[str, List[List[Dict[str, Any]]]] = {c: [] for c in CONDITIONS}
    complete_seeds = []

    for cfg in SEED_CONFIGS:
        seed = cfg["seed"]
        if not all((seed, c) in episodes for c in CONDITIONS):
            continue
        complete_seeds.append(seed)
        target = tuple(cfg["target"])
        for cond in CONDITIONS:
            rec = episodes[(seed, cond)]
            state = rec["states"][0]  # offset 0
            init_state = rec["init_state"]
            stats = _grid_stats(state, target)
            change = float(np.max(np.abs(state - init_state)))
            max_change[cond].append(change)
            primary_by_cond[cond].append(_target_val(state, "memory", target))
            for f in STATE_ATTRS:
                field_cell[f][cond].append(_target_val(state, f, target))
            for f in PRODUCED_STATE_FIELDS + DIAGNOSTIC_FIELDS:
                field_sum[f][cond].append(stats[f]["sum"])
            extent_M[cond].append(_extent_counts(state, "memory"))
            radial_M[cond].append(_radial_profile(state, "memory", target))
            radial_A[cond].append(_radial_profile(state, "activation", target))
            seed_rows.append({
                "seed": seed, "condition": cond, "split": cfg["split"],
                "direction": cfg["direction"], "radius": cfg["radius"], "dwell": cfg["dwell"],
                "target": list(target),
                "M_target_offset0": _target_val(state, "memory", target),
                "A_target_offset0": _target_val(state, "activation", target),
                "D_target_offset0": _target_val(state, "fieldDepth", target),
                "B_target_offset0": _target_val(state, "baseline", target),
                "S_target_offset0": _target_val(state, "structuralResistance", target),
                "M_sum_offset0": stats["memory"]["sum"],
                "A_sum_offset0": stats["activation"]["sum"],
                "max_abs_state_change_from_initial": change,
                "extent_M_gt_1e-2": _extent_counts(state, "memory")["0.01"],
            })

    n = len(complete_seeds)
    primary_PN = paired_contrast(primary_by_cond["P"], primary_by_cond["N"],
                                 "P_minus_N_M_target_offset0")
    primary_PS = paired_contrast(primary_by_cond["P"], primary_by_cond["S"],
                                 "P_minus_S_M_target_offset0")
    primary_SN = paired_contrast(primary_by_cond["S"], primary_by_cond["N"],
                                 "S_minus_N_M_target_offset0")

    field_results = {}
    holm_p_N = []
    field_order = PRODUCED_STATE_FIELDS
    raw_p = []
    for f in field_order:
        pn = paired_contrast(field_cell[f]["P"], field_cell[f]["N"], f"P_minus_N_{f}_target")
        ps = paired_contrast(field_cell[f]["P"], field_cell[f]["S"], f"P_minus_S_{f}_target")
        raw_p.append(pn["permutation"]["p_one_sided_positive"])
        field_results[f] = {
            "P_mean_target": float(np.mean(field_cell[f]["P"])),
            "N_mean_target": float(np.mean(field_cell[f]["N"])),
            "S_mean_target": float(np.mean(field_cell[f]["S"])),
            "P_minus_N": pn,
            "P_minus_S": ps,
        }
    adj = holm_adjust(raw_p)
    for f, ap in zip(field_order, adj):
        field_results[f]["P_minus_N"]["p_one_sided_holm_5fields"] = ap

    grid_sum_results = {}
    for f in PRODUCED_STATE_FIELDS:
        grid_sum_results[f] = {
            "P_mean_sum": float(np.mean(field_sum[f]["P"])),
            "N_mean_sum": float(np.mean(field_sum[f]["N"])),
            "S_mean_sum": float(np.mean(field_sum[f]["S"])),
            "P_minus_N": paired_contrast(field_sum[f]["P"], field_sum[f]["N"], f"P_minus_N_{f}_gridsum"),
            "P_minus_S": paired_contrast(field_sum[f]["P"], field_sum[f]["S"], f"P_minus_S_{f}_gridsum"),
        }

    def _mean_extent(cond, th):
        return float(np.mean([x[th] for x in extent_M[cond]]))

    extent_results = {
        cond: {
            "mean_cells_above": {th: _mean_extent(cond, th) for th in ("1e-06", "0.0001", "0.01", "0.1")},
            "seed_values": extent_M[cond],
        } for cond in CONDITIONS
    }
    extent_primary = []
    for r in radial_M["P"]:
        # radius 1 mean across seeds later
        pass
    radial_summary = {}
    for cond in CONDITIONS:
        rows = []
        for rad in range(len(radial_M[cond][0])):
            mvals = [x[rad]["mean"] for x in radial_M[cond]]
            avals = [x[rad]["mean"] for x in radial_A[cond]]
            rows.append({
                "chebyshev_radius": rad,
                "M_mean_across_seeds": float(np.mean(mvals)) if mvals else None,
                "M_max_across_seeds_of_mean": float(np.max(mvals)) if mvals else None,
                "A_mean_across_seeds": float(np.mean(avals)) if avals else None,
            })
        radial_summary[cond] = rows

    diagnostic_results = {
        f: {
            "P_mean_target": float(np.mean(field_cell[f]["P"])),
            "N_mean_target": float(np.mean(field_cell[f]["N"])),
            "S_mean_target": float(np.mean(field_cell[f]["S"])),
            "P_minus_N_perm_p_one_sided": paired_contrast(
                field_cell[f]["P"], field_cell[f]["N"], f"P_minus_N_{f}")["permutation"]["p_one_sided_positive"],
        }
        for f in DIAGNOSTIC_FIELDS
    }

    max_change_summary = {
        cond: {
            "mean": float(np.mean(max_change[cond])) if max_change[cond] else None,
            "max": float(np.max(max_change[cond])) if max_change[cond] else None,
            "min": float(np.min(max_change[cond])) if max_change[cond] else None,
            "n_positive": int(sum(1 for x in max_change[cond] if x > 1e-9)),
        } for cond in CONDITIONS
    }

    # decision rule from manifest
    no_background_trace = (
        max_change_summary["N"]["max"] is not None and max_change_summary["N"]["max"] <= 1e-9 and
        max_change_summary["S"]["max"] is not None and max_change_summary["S"]["max"] <= 1e-9
    )
    est = bool(
        n > 0 and primary_PN["ci_low"] > 0 and
        primary_PN["permutation"]["p_one_sided_positive"] < 0.01 and
        primary_PN["proportion_positive"] >= 0.90 and
        primary_PS["ci_low"] > 0 and
        primary_PS["permutation"]["p_one_sided_positive"] < 0.01 and
        no_background_trace
    )
    failed = bool(
        n == 0 or primary_PN["mean"] <= 0 or primary_PN["ci_high"] <= 0 or
        primary_PN["permutation"]["p_one_sided_positive"] >= 0.05 or
        primary_PN["proportion_positive"] < 0.5 or primary_PS["mean"] <= 0 or
        primary_PS["ci_high"] <= 0
    )
    if est:
        verdict = "INTERACTION_TRACE_PRODUCTION_ESTABLISHED"
    elif failed:
        verdict = "INTERACTION_TRACE_PRODUCTION_NOT_ESTABLISHED"
    else:
        verdict = "PRODUCTION_INCONCLUSIVE"

    results = {
        "artifact": "stage6_production_results",
        "date": DATE,
        "conditions": CONDITIONS,
        "loaded": load_info,
        "complete_seed_triples": len(complete_seeds),
        "primary_endpoint": "M at interaction cell immediately after interaction (offset 0), P vs N paired by seed",
        "primary_M_target_offset0": {
            "P_mean": float(np.mean(primary_by_cond["P"])),
            "N_mean": float(np.mean(primary_by_cond["N"])),
            "S_mean": float(np.mean(primary_by_cond["S"])),
            "P_minus_N": primary_PN,
            "P_minus_S": primary_PS,
            "S_minus_N": primary_SN,
        },
        "produced_fields_target_offset0": field_results,
        "grid_sum_fields": grid_sum_results,
        "spatial_extent_M": extent_results,
        "radial_profiles": radial_summary,
        "diagnostic_fields_target_offset0": diagnostic_results,
        "max_abs_state_change_from_initial": max_change_summary,
        "seed_records": seed_rows,
        "verdict": verdict,
        "verdict_rule": "experiment_manifest.json primary_endpoints_and_decision_rules.production",
    }
    return results, {"complete_seed_triples": n, "missing": load_info["missing_or_failed"]}


# =====================================================================================
# Persistence
# =====================================================================================
def analyze_persistence(episodes: Dict[Tuple[int, str], Dict[str, Any]],
                        load_info: Dict[str, Any]) -> Dict[str, Any]:
    offsets = list(FOLLOW_OFFSETS)
    fields_series: Dict[str, Dict[str, List[np.ndarray]]] = {
        cond: {f: [] for f in ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")}
        for cond in CONDITIONS
    }
    resource_target_series: Dict[str, List[np.ndarray]] = {c: [] for c in CONDITIONS}
    extent_series: Dict[str, List[np.ndarray]] = {c: [] for c in CONDITIONS}
    grid_sum_M_series: Dict[str, List[np.ndarray]] = {c: [] for c in CONDITIONS}
    seed_rows = []

    for cfg in SEED_CONFIGS:
        seed = cfg["seed"]
        if not all((seed, c) in episodes for c in CONDITIONS):
            continue
        target = tuple(cfg["target"])
        for cond in CONDITIONS:
            rec = episodes[(seed, cond)]
            states = rec["states"]
            resources = rec["resources"]
            for f in fields_series[cond]:
                fields_series[cond][f].append(np.array([_target_val(states[i], f, target)
                                                        for i in range(len(states))], dtype=np.float64))
            resource_target_series[cond].append(np.array(
                [float(resources[i, target[1], target[0]]) for i in range(len(states))], dtype=np.float64))
            extent_series[cond].append(np.array(
                [_extent_counts(states[i], "memory")["0.01"] for i in range(len(states))], dtype=np.int64))
            grid_sum_M_series[cond].append(np.array(
                [_grid_stats(states[i], target)["memory"]["sum"] for i in range(len(states))], dtype=np.float64))
            mser = fields_series[cond]["memory"][-1]
            retention = mser / mser[0] if mser[0] > 0 else np.full_like(mser, np.nan)
            seed_rows.append({
                "seed": seed, "condition": cond, "split": cfg["split"], "target": list(target),
                "M_target_series": [float(x) for x in mser],
                "A_target_series": [float(x) for x in fields_series[cond]["activation"][-1]],
                "D_target_series": [float(x) for x in fields_series[cond]["fieldDepth"][-1]],
                "B_target_series": [float(x) for x in fields_series[cond]["baseline"][-1]],
                "S_target_series": [float(x) for x in fields_series[cond]["structuralResistance"][-1]],
                "resource_target_series": [float(x) for x in resource_target_series[cond][-1]],
                "extent_M_gt_1e-2_series": [int(x) for x in extent_series[cond][-1]],
                "grid_sum_M_series": [float(x) for x in grid_sum_M_series[cond][-1]],
                "M_retention_series": [float(x) for x in retention],
            })

    def _mean_series(cond, field):
        arr = np.stack(fields_series[cond][field], axis=0)
        return arr.mean(axis=0), arr.std(axis=0, ddof=1) if arr.shape[0] > 1 else np.zeros(arr.shape[1])

    by_offset = []
    for oi, off in enumerate(offsets):
        mP = [x[oi] for x in fields_series["P"]["memory"]]
        mN = [x[oi] for x in fields_series["N"]["memory"]]
        mS = [x[oi] for x in fields_series["S"]["memory"]]
        by_offset.append({
            "offset_steps": int(off),
            "seconds_after_interaction": float(off * 0.25),
            "M_target_P_mean": float(np.mean(mP)),
            "M_target_N_mean": float(np.mean(mN)),
            "M_target_S_mean": float(np.mean(mS)),
            "P_minus_N": paired_contrast(mP, mN, f"P_minus_N_M_target_offset{off}"),
            "P_minus_S": paired_contrast(mP, mS, f"P_minus_S_M_target_offset{off}"),
            "grid_sum_M_P_mean": float(np.mean([x[oi] for x in grid_sum_M_series["P"]])),
            "extent_M_gt_1e-2_P_mean": float(np.mean([x[oi] for x in extent_series["P"]])),
            "A_target_P_mean": float(np.mean([x[oi] for x in fields_series["P"]["activation"]])),
            "S_target_P_mean": float(np.mean([x[oi] for x in fields_series["P"]["structuralResistance"]])),
            "resource_target_P_mean": float(np.mean([x[oi] for x in resource_target_series["P"]])),
            "resource_target_S_mean": float(np.mean([x[oi] for x in resource_target_series["S"]])),
            "resource_target_N_mean": float(np.mean([x[oi] for x in resource_target_series["N"]])),
        })

    final_idx = offsets.index(400)
    mP_final = [x[final_idx] for x in fields_series["P"]["memory"]]
    mN_final = [x[final_idx] for x in fields_series["N"]["memory"]]
    mS_final = [x[final_idx] for x in fields_series["S"]["memory"]]
    final_PN = paired_contrast(mP_final, mN_final, "P_minus_N_M_target_offset400")
    final_PS = paired_contrast(mP_final, mS_final, "P_minus_S_M_target_offset400")
    retention_final = [float(r["M_retention_series"][final_idx]) for r in seed_rows if r["condition"] == "P"]
    retention_mean = float(np.mean(retention_final))

    # mean memory retention curve and log-linear decay fit
    mP_arr = np.stack(fields_series["P"]["memory"], axis=0)
    ratios = mP_arr / np.where(mP_arr[:, :1] > 0, mP_arr[:, :1], np.nan)
    ratio_curve = []
    for oi, off in enumerate(offsets):
        vals = ratios[:, oi]
        vals = vals[np.isfinite(vals)]
        ratio_curve.append({"offset_steps": int(off), "mean_ratio": float(vals.mean()) if len(vals) else None,
                            "sd_ratio": float(vals.std(ddof=1)) if len(vals) > 1 else None})
    log_ratios = []
    for oi, off in enumerate(offsets[1:], start=1):
        vals = ratios[:, oi]
        vals = vals[np.isfinite(vals) & (vals > 0)]
        if len(vals):
            log_ratios.append((off, float(np.log(vals).mean())))
    if len(log_ratios) >= 2:
        xs = np.array([x for x, _ in log_ratios], dtype=float)
        ys = np.array([y for _, y in log_ratios], dtype=float)
        slope, intercept = np.polyfit(xs, ys, 1)
        pred = slope * xs + intercept
        ss_res = float(np.sum((ys - pred) ** 2))
        ss_tot = float(np.sum((ys - ys.mean()) ** 2))
        r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else None
        decay_fit = {
            "model": "mean log(M_target(t)/M_target(0)) linear in steps after interaction",
            "slope_per_step": float(slope), "slope_per_second": float(slope * 4.0),
            "intercept": float(intercept), "r2": r2,
            "implied_half_life_steps": float(math.log(0.5) / slope) if slope < 0 else None,
            "points": [{"offset_steps": x, "mean_log_ratio": y} for x, y in log_ratios],
        }
    else:
        decay_fit = {"model": "insufficient points", "points": []}

    # decision rule from manifest
    supported = bool(
        final_PN["ci_low"] > 0 and
        final_PN["permutation"]["p_one_sided_positive"] < 0.01 and
        final_PN["proportion_positive"] >= 0.90 and
        retention_mean >= 0.10
    )
    not_supported = bool(
        final_PN["mean"] <= 0 or final_PN["ci_high"] <= 0 or
        final_PN["permutation"]["p_one_sided_positive"] >= 0.05 or
        final_PN["proportion_positive"] < 0.5 or retention_mean < 0.10
    )
    if supported:
        persistence_verdict = "PERSISTENCE_SUPPORTED"
    elif not_supported:
        persistence_verdict = "PERSISTENCE_NOT_SUPPORTED"
    else:
        persistence_verdict = "PERSISTENCE_INCONCLUSIVE"

    mean_M_curves = {cond: {
        "mean": [float(x) for x in _mean_series(cond, "memory")[0]],
        "sd": [float(x) for x in _mean_series(cond, "memory")[1]],
        "offsets": offsets,
    } for cond in CONDITIONS}
    mean_S_curves = {cond: {
        "mean": [float(x) for x in _mean_series(cond, "structuralResistance")[0]],
        "offsets": offsets,
    } for cond in CONDITIONS}

    return {
        "artifact": "stage6_persistence_results",
        "date": DATE,
        "loaded": load_info,
        "offsets_steps": offsets,
        "primary_endpoint": "M at interaction cell at final follow-up offset +400 steps, P vs N; retention relative offset 0",
        "final_offset400": {
            "P_mean": float(np.mean(mP_final)), "N_mean": float(np.mean(mN_final)),
            "S_mean": float(np.mean(mS_final)),
            "P_minus_N": final_PN, "P_minus_S": final_PS,
            "mean_retention_ratio_P": retention_mean,
            "retention_ratio_values_P": retention_final,
        },
        "by_offset": by_offset,
        "mean_M_target_curves": mean_M_curves,
        "mean_S_target_curves": mean_S_curves,
        "mean_retention_curve": ratio_curve,
        "decay_fit": decay_fit,
        "seed_records": seed_rows,
        "persistence_verdict": persistence_verdict,
        "verdict_rule": "experiment_manifest.json primary_endpoints_and_decision_rules.persistence",
    }


# =====================================================================================
# Dataset construction + decoders
# =====================================================================================
def _obs_for_times(rec: Dict[str, Any]) -> List[np.ndarray]:
    offs = list(rec["offsets"].astype(int))
    idxs = [offs.index(o) for o in DECODER_TIME_OFFSETS]
    return [rec["local_obs"][i] for i in idxs]


def build_dataset(episodes: Dict[Tuple[int, str], Dict[str, Any]],
                  target: str = "T1") -> Dict[str, Any]:
    if target == "T1":
        conds = ["P", "S"]
        seeds = [c["seed"] for c in SEED_CONFIGS]
        labels_fn = lambda seed, cond: 1 if cond == "P" else 0
    elif target == "T2":
        conds = ["P"]
        seeds = [c["seed"] for c in SEED_CONFIGS]
        labels_fn = lambda seed, cond: 1 if SEED_BY_ID[seed]["dwell"] == 400 else 0
    elif target == "T3":
        conds = ["P"]
        seeds = [c["seed"] for c in SEED_CONFIGS
                 if SEED_BY_ID[c["seed"]]["direction"] in ("E", "W", "N", "S")]
        labels_fn = lambda seed, cond: 1 if SEED_BY_ID[seed]["direction"] in ("E", "W") else 0
    else:
        raise ValueError(target)

    rows = []
    for seed in seeds:
        cfg = SEED_BY_ID[seed]
        for cond in conds:
            rec = episodes[(seed, cond)]
            obs_times = _obs_for_times(rec)
            create_time = np.arange(len(DECODER_TIME_OFFSETS), dtype=np.float64)
            x_sub = substrate_features_from_obs(obs_times)
            x_ord = ordinary_features_from_obs(obs_times)
            rows.append({
                "episode_id": f"seed{seed}_{cond}",
                "seed": seed, "condition": cond, "split": cfg["split"],
                "target_condition": cond,
                "direction": cfg["direction"], "radius": cfg["radius"], "dwell": cfg["dwell"],
                "y": int(labels_fn(seed, cond)),
                "x_ordinary": x_ord.astype(np.float64),
                "x_substrate": x_sub.astype(np.float64),
                "x_combined": np.concatenate([x_ord, x_sub]).astype(np.float64),
                "observation_times": list(DECODER_TIME_OFFSETS),
            })
    rows.sort(key=lambda r: (r["seed"], r["condition"]))
    train = [r for r in rows if r["split"] == "train"]
    test = [r for r in rows if r["split"] == "test"]
    return {
        "target": target, "rows": rows, "train": train, "test": test,
        "seeds_train": sorted({r["seed"] for r in train}),
        "seeds_test": sorted({r["seed"] for r in test}),
    }


def _feature_spec() -> Dict[str, Any]:
    ord_names, sub_names = [], []
    cells = ["self", "N", "S", "W", "E"]
    for t in DECODER_TIME_OFFSETS:
        for c in cells:
            ord_names.append(f"resource_norm_t{t}_cell_{c}")
        ord_names.extend([f"pos_x_t{t}", f"pos_y_t{t}"])
    for t in DECODER_TIME_OFFSETS:
        for c in cells:
            for f in ["A", "M", "D", "B", "S"]:
                sub_names.append(f"{f}_t{t}_cell_{c}")
    return {"ordinary_names": ord_names, "substrate_names": sub_names,
            "ordinary_dim": len(ord_names), "substrate_dim": len(sub_names),
            "time_offsets": list(DECODER_TIME_OFFSETS), "cell_order": cells}


def _make_pred_records(proba: np.ndarray, rows: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [
        {"episode_id": r["episode_id"], "seed": int(r["seed"]), "condition": r["condition"],
         "split": r["split"], "y_true": int(r["y"]), "prob_P": float(p)}
        for r, p in zip(rows, proba)
    ]


def _eval_predictions(pred_records: Sequence[Dict[str, Any]], bootstrap_metrics: Sequence[str]) -> Dict[str, Any]:
    y = [r["y_true"] for r in pred_records]
    p = [r["prob_P"] for r in pred_records]
    metrics = classification_metrics(y, p)
    cies = {}
    for m in bootstrap_metrics:
        cies[m] = grouped_bootstrap_ci(pred_records, m)
    return {"metrics": metrics, "bootstrap_95ci": cies, "predictions": list(pred_records)}


def _fit_eval(name: str, X_tr: np.ndarray, y_tr: np.ndarray, X_te: np.ndarray,
              rows_te: Sequence[Dict[str, Any]], bootstrap_metrics: Sequence[str]) -> Tuple[Dict[str, Any], Any]:
    proba, model = fit_predict(name, X_tr, y_tr, X_te)
    preds = _make_pred_records(proba, rows_te)
    return _eval_predictions(preds, bootstrap_metrics), model


def _permute_spatial_substrate(ds_rows: Sequence[Dict[str, Any]],
                               feature_spec: Dict[str, Any]) -> Dict[str, np.ndarray]:
    """Permute the 5 spatial cells independently per field and time slice, per episode."""
    n_times = len(DECODER_TIME_OFFSETS)
    n_cells = 5
    n_fields = 5
    out = {}
    for r in ds_rows:
        arr = r["x_substrate"].reshape(n_times, n_cells, n_fields).copy()
        seed_int = 88000000 + int(r["seed"]) * 10 + (0 if r["condition"] == "P" else 1)
        rng = np.random.RandomState(seed_int)
        scrambled = np.empty_like(arr)
        for ti in range(n_times):
            for fi in range(n_fields):
                perm = rng.permutation(n_cells)
                scrambled[ti, :, fi] = arr[ti, perm, fi]
        out[r["episode_id"]] = scrambled.reshape(-1)
    return out


def _permute_temporal_substrate(ds_rows: Sequence[Dict[str, Any]],
                                feature_spec: Dict[str, Any]) -> Dict[str, np.ndarray]:
    """Permute the 5 observation time slices per episode (same permutation across all cells/fields)."""
    n_times = len(DECODER_TIME_OFFSETS)
    out = {}
    for r in ds_rows:
        arr = r["x_substrate"].reshape(n_times, -1).copy()
        seed_int = 99000000 + int(r["seed"]) * 10 + (0 if r["condition"] == "P" else 1)
        rng = np.random.RandomState(seed_int)
        perm = rng.permutation(n_times)
        out[r["episode_id"]] = arr[perm, :].reshape(-1)
    return out


def _stack(rows: Sequence[Dict[str, Any]], key: str) -> np.ndarray:
    return np.stack([r[key] for r in rows], axis=0)


def analyze_decoders(episodes: Dict[Tuple[int, str], Dict[str, Any]],
                     load_info: Dict[str, Any]) -> Dict[str, Any]:
    feature_spec = _feature_spec()
    main = build_dataset(episodes, "T1")
    train_rows, test_rows = main["train"], main["test"]
    y_train = np.array([r["y"] for r in train_rows], dtype=int)
    y_test = np.array([r["y"] for r in test_rows], dtype=int)
    seeds_train = sorted({r["seed"] for r in train_rows})
    seeds_test = sorted({r["seed"] for r in test_rows})
    # Explicit leakage check: disjoint seeds and configs.
    assert set(seeds_train).isdisjoint(set(seeds_test))
    train_cfg_keys = {(SEED_BY_ID[s]["direction"], SEED_BY_ID[s]["radius"], SEED_BY_ID[s]["dwell"]) for s in seeds_train}
    test_cfg_keys = {(SEED_BY_ID[s]["direction"], SEED_BY_ID[s]["radius"], SEED_BY_ID[s]["dwell"]) for s in seeds_test}
    config_overlap = sorted(list(train_cfg_keys & test_cfg_keys))

    X_ord_tr, X_ord_te = _stack(train_rows, "x_ordinary"), _stack(test_rows, "x_ordinary")
    X_sub_tr, X_sub_te = _stack(train_rows, "x_substrate"), _stack(test_rows, "x_substrate")
    X_comb_tr = np.concatenate([X_ord_tr, X_sub_tr], axis=1)
    X_comb_te = np.concatenate([X_ord_te, X_sub_te], axis=1)

    # Save derived T1 dataset explicitly for reproducibility / tests.
    ds_path = RAW_DIR / "dataset_T1.npz"
    np.savez_compressed(
        ds_path,
        X_ordinary_train=X_ord_tr, X_substrate_train=X_sub_tr, X_combined_train=X_comb_tr,
        y_train=y_train, seeds_train=np.asarray(seeds_train, dtype=np.int64),
        conditions_train=np.asarray([r["condition"] for r in train_rows]),
        episode_ids_train=np.asarray([r["episode_id"] for r in train_rows]),
        X_ordinary_test=X_ord_te, X_substrate_test=X_sub_te, X_combined_test=X_comb_te,
        y_test=y_test, seeds_test=np.asarray(seeds_test, dtype=np.int64),
        conditions_test=np.asarray([r["condition"] for r in test_rows]),
        episode_ids_test=np.asarray([r["episode_id"] for r in test_rows]),
        time_offsets=np.asarray(DECODER_TIME_OFFSETS, dtype=np.int64),
    )

    boot_metrics = ["balanced_accuracy", "auc", "log_loss"]
    all_results: Dict[str, Any] = {}
    all_predictions: Dict[str, List[Dict[str, Any]]] = {}
    models_cache: Dict[str, Any] = {}

    # Primary logistic decoder A/B/C
    for fs, Xtr, Xte in [("A_ordinary_only", X_ord_tr, X_ord_te),
                         ("B_substrate_only", X_sub_tr, X_sub_te),
                         ("C_ordinary_plus_substrate", X_comb_tr, X_comb_te)]:
        res, model = _fit_eval("logistic", Xtr, y_train, Xte, test_rows, boot_metrics)
        all_results[f"T1_logistic_{fs}"] = res
        all_predictions[f"T1_logistic_{fs}"] = res["predictions"]
        models_cache[fs] = model

    # Secondary models on A/B/C
    for mname in ("decision_tree", "random_forest"):
        for fs, Xtr, Xte in [("A_ordinary_only", X_ord_tr, X_ord_te),
                             ("B_substrate_only", X_sub_tr, X_sub_te),
                             ("C_ordinary_plus_substrate", X_comb_tr, X_comb_te)]:
            res, _ = _fit_eval(mname, Xtr, y_train, Xte, test_rows, ["balanced_accuracy"])
            all_results[f"T1_{mname}_{fs}"] = res
            all_predictions[f"T1_{mname}_{fs}"] = res["predictions"]

    # Matched substrate-control D (replace substrate with matched S control for each test episode)
    sub_by_episode = {eid: X_sub_te[i] for i, eid in enumerate([r["episode_id"] for r in test_rows])}
    test_seed_by_ep = {r["seed"]: r for r in test_rows}
    X_sub_control_S = np.stack([sub_by_episode[f"seed{r['seed']}_S"] for r in test_rows], axis=0)
    X_comb_D_S = np.concatenate([X_ord_te, X_sub_control_S], axis=1)
    for model_key, mname in [("C_ordinary_plus_substrate", "logistic"),
                             ("C_ordinary_plus_substrate", "decision_tree"),
                             ("C_ordinary_plus_substrate", "random_forest")]:
        pass
    # Logistic C model applied to matched S control features
    proba_D_S = models_cache["C_ordinary_plus_substrate"].predict_proba(X_comb_D_S)[:, 1]
    pred_D_S = _make_pred_records(proba_D_S, test_rows)
    all_results["T1_D_matched_S_substrate_control_C_model"] = _eval_predictions(pred_D_S, boot_metrics)
    all_predictions["T1_D_matched_S_substrate_control_C_model"] = pred_D_S

    # Matched background N substrate control: need N test episodes loaded in raw
    X_sub_control_N_rows = []
    for r in test_rows:
        recN = episodes[(r["seed"], "N")]
        obsN = _obs_for_times(recN)
        xN = substrate_features_from_obs(obsN)
        X_sub_control_N_rows.append(xN)
    X_sub_control_N = np.stack(X_sub_control_N_rows, axis=0)
    X_comb_D_N = np.concatenate([X_ord_te, X_sub_control_N], axis=1)
    proba_D_N = models_cache["C_ordinary_plus_substrate"].predict_proba(X_comb_D_N)[:, 1]
    pred_D_N = _make_pred_records(proba_D_N, test_rows)
    all_results["T1_D_matched_N_background_C_model"] = _eval_predictions(pred_D_N, boot_metrics)
    all_predictions["T1_D_matched_N_background_C_model"] = pred_D_N
    # B substrate model applied to N background substrate
    proba_B_on_N = models_cache["B_substrate_only"].predict_proba(X_sub_control_N)[:, 1]
    pred_B_on_N = _make_pred_records(proba_B_on_N, test_rows)
    all_results["T1_B_substrate_model_on_N_background"] = _eval_predictions(pred_B_on_N, boot_metrics)
    all_predictions["T1_B_substrate_model_on_N_background"] = pred_B_on_N

    # Ablation controls
    # 1) retrain with substrate zeroed in train/test
    X_comb_abl_tr = np.concatenate([X_ord_tr, np.zeros_like(X_sub_tr)], axis=1)
    X_comb_abl_te = np.concatenate([X_ord_te, np.zeros_like(X_sub_te)], axis=1)
    res_abl, model_abl = _fit_eval("logistic", X_comb_abl_tr, y_train, X_comb_abl_te, test_rows, boot_metrics)
    all_results["T1_C_ablation_retrained_zero_substrate"] = res_abl
    all_predictions["T1_C_ablation_retrained_zero_substrate"] = res_abl["predictions"]
    # 2) post-hoc test-time zeroing under C-trained model
    proba_abl_post = models_cache["C_ordinary_plus_substrate"].predict_proba(X_comb_abl_te)[:, 1]
    pred_abl_post = _make_pred_records(proba_abl_post, test_rows)
    all_results["T1_C_ablation_posthoc_test_zero_substrate"] = _eval_predictions(pred_abl_post, boot_metrics)
    all_predictions["T1_C_ablation_posthoc_test_zero_substrate"] = pred_abl_post

    # Spatial and temporal scrambling (retrain and evaluate both B substrate-only and C combined)
    spatial_train = _permute_spatial_substrate(train_rows, feature_spec)
    spatial_test = _permute_spatial_substrate(test_rows, feature_spec)
    X_sub_sp_tr = np.stack([spatial_train[r["episode_id"]] for r in train_rows], axis=0)
    X_sub_sp_te = np.stack([spatial_test[r["episode_id"]] for r in test_rows], axis=0)
    for tag, Xtr, Xte in [
        ("B_substrate_only", X_sub_sp_tr, X_sub_sp_te),
        ("C_ordinary_plus_substrate",
         np.concatenate([X_ord_tr, X_sub_sp_tr], axis=1),
         np.concatenate([X_ord_te, X_sub_sp_te], axis=1)),
    ]:
        res, _ = _fit_eval("logistic", Xtr, y_train, Xte, test_rows, boot_metrics)
        all_results[f"T1_spatial_scrambled_{tag}"] = res
        all_predictions[f"T1_spatial_scrambled_{tag}"] = res["predictions"]

    temporal_train = _permute_temporal_substrate(train_rows, feature_spec)
    temporal_test = _permute_temporal_substrate(test_rows, feature_spec)
    X_sub_tmp_tr = np.stack([temporal_train[r["episode_id"]] for r in train_rows], axis=0)
    X_sub_tmp_te = np.stack([temporal_test[r["episode_id"]] for r in test_rows], axis=0)
    for tag, Xtr, Xte in [
        ("B_substrate_only", X_sub_tmp_tr, X_sub_tmp_te),
        ("C_ordinary_plus_substrate",
         np.concatenate([X_ord_tr, X_sub_tmp_tr], axis=1),
         np.concatenate([X_ord_te, X_sub_tmp_te], axis=1)),
    ]:
        res, _ = _fit_eval("logistic", Xtr, y_train, Xte, test_rows, boot_metrics)
        all_results[f"T1_temporal_scrambled_{tag}"] = res
        all_predictions[f"T1_temporal_scrambled_{tag}"] = res["predictions"]

    # Secondary exploratory targets T2/T3
    secondary = {}
    for target in ("T2", "T3"):
        ds = build_dataset(episodes, target)
        tr, te = ds["train"], ds["test"]
        ytr = np.array([r["y"] for r in tr], dtype=int)
        yte = np.array([r["y"] for r in te], dtype=int)
        sec_tr_seeds = sorted({r["seed"] for r in tr})
        sec_te_seeds = sorted({r["seed"] for r in te})
        assert set(sec_tr_seeds).isdisjoint(set(sec_te_seeds))
        Xo_tr, Xo_te = _stack(tr, "x_ordinary"), _stack(te, "x_ordinary")
        Xs_tr, Xs_te = _stack(tr, "x_substrate"), _stack(te, "x_substrate")
        Xc_tr = np.concatenate([Xo_tr, Xs_tr], axis=1)
        Xc_te = np.concatenate([Xo_te, Xs_te], axis=1)
        sec_results = {}
        for fs, Xtr, Xte in [("A_ordinary_only", Xo_tr, Xo_te),
                             ("B_substrate_only", Xs_tr, Xs_te),
                             ("C_ordinary_plus_substrate", Xc_tr, Xc_te)]:
            res, _ = _fit_eval("logistic", Xtr, ytr, Xte, te, ["balanced_accuracy", "auc", "log_loss"])
            sec_results[f"logistic_{fs}"] = res
            all_predictions[f"{target}_logistic_{fs}"] = res["predictions"]
        secondary[target] = {
            "definition": ("dwell=400 vs dwell=200 among P episodes" if target == "T2"
                           else "horizontal(E/W) vs vertical(N/S) among P episodes; diagonals excluded"),
            "n_train": len(tr), "n_test": len(te),
            "class_balance_train": {"0": int(np.sum(ytr == 0)), "1": int(np.sum(ytr == 1))},
            "class_balance_test": {"0": int(np.sum(yte == 0)), "1": int(np.sum(yte == 1))},
            "models": sec_results,
            "exploratory": True,
        }

    # Label permutation nulls for primary B and C logistic
    perm_results = {
        "B_substrate_only": label_permutation_test(X_sub_tr, y_train, X_sub_te, y_test,
                                                   "logistic", n_perm=200, seed=RNG_SEED),
        "C_ordinary_plus_substrate": label_permutation_test(X_comb_tr, y_train, X_comb_te, y_test,
                                                            "logistic", n_perm=200, seed=RNG_SEED + 1),
    }

    # ------------- Verdicts + statistical analysis -------------
    A = all_results["T1_logistic_A_ordinary_only"]
    B = all_results["T1_logistic_B_substrate_only"]
    C = all_results["T1_logistic_C_ordinary_plus_substrate"]
    D_S = all_results["T1_D_matched_S_substrate_control_C_model"]
    D_N = all_results["T1_D_matched_N_background_C_model"]
    B_on_N = all_results["T1_B_substrate_model_on_N_background"]
    Abl = all_results["T1_C_ablation_retrained_zero_substrate"]
    C_sp = all_results["T1_spatial_scrambled_C_ordinary_plus_substrate"]
    C_tmp = all_results["T1_temporal_scrambled_C_ordinary_plus_substrate"]
    B_sp = all_results["T1_spatial_scrambled_B_substrate_only"]
    B_tmp = all_results["T1_temporal_scrambled_B_substrate_only"]

    # primary contrasts
    inc_delta_boot = grouped_bootstrap_delta(C["predictions"], A["predictions"],
                                             "balanced_accuracy", N_BOOT, RNG_SEED + 101)
    inc_delta_seed = paired_seed_diff_contrast(C["predictions"], A["predictions"], "C_minus_A")
    inc_logloss_boot = grouped_bootstrap_delta(C["predictions"], A["predictions"],
                                               "log_loss", N_BOOT, RNG_SEED + 102)
    sp_delta_boot = grouped_bootstrap_delta(C["predictions"], C_sp["predictions"],
                                            "balanced_accuracy", N_BOOT, RNG_SEED + 103)
    sp_delta_seed = paired_seed_diff_contrast(C["predictions"], C_sp["predictions"], "C_minus_C_spatial")
    tmp_delta_boot = grouped_bootstrap_delta(C["predictions"], C_tmp["predictions"],
                                             "balanced_accuracy", N_BOOT, RNG_SEED + 104)
    tmp_delta_seed = paired_seed_diff_contrast(C["predictions"], C_tmp["predictions"], "C_minus_C_temporal")
    sp_delta_B_boot = grouped_bootstrap_delta(B["predictions"], B_sp["predictions"],
                                              "balanced_accuracy", N_BOOT, RNG_SEED + 105)
    tmp_delta_B_boot = grouped_bootstrap_delta(B["predictions"], B_tmp["predictions"],
                                               "balanced_accuracy", N_BOOT, RNG_SEED + 106)
    # Holm over the two structural scramble contrasts (C model)
    raw_sp_p = sp_delta_seed["permutation"]["p_one_sided_positive"]
    raw_tmp_p = tmp_delta_seed["permutation"]["p_one_sided_positive"]
    holm_sp, holm_tmp = holm_adjust([raw_sp_p, raw_tmp_p])

    # Information verdict
    info_BA = B["metrics"]["balanced_accuracy"]
    info_ci = B["bootstrap_95ci"]["balanced_accuracy"]
    info_perm_p = perm_results["B_substrate_only"]["p_value_balanced_accuracy"]
    bg_ok = bool(D_S["metrics"]["balanced_accuracy"] <= 0.5 + 1.0 / 16.0 + 1e-9 and
                 B_on_N["metrics"]["balanced_accuracy"] <= 0.5 + 1.0 / 16.0 + 1e-9)
    info_est = bool(info_BA > 0.5 and info_ci["ci_low"] > 0.5 and info_perm_p < 0.05 and bg_ok)
    info_not = bool(info_BA <= 0.5 or info_ci["ci_high"] <= 0.5 or info_perm_p >= 0.05)
    info_verdict = ("SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED" if info_est else
                    "SUBSTRATE_INFORMATION_CONTENT_NOT_ESTABLISHED" if info_not else
                    "INFORMATION_CONTENT_INCONCLUSIVE")

    # Incremental verdict
    delta_ba = inc_delta_boot["delta"]
    inc_perm_p = inc_delta_seed["permutation"]["p_one_sided_positive"]
    inc_label_perm_p = perm_results["C_ordinary_plus_substrate"]["p_value_balanced_accuracy"]
    abl_delta = grouped_bootstrap_delta(C["predictions"], Abl["predictions"],
                                        "balanced_accuracy", N_BOOT, RNG_SEED + 107)
    ablation_ok = bool(Abl["metrics"]["balanced_accuracy"] <= A["metrics"]["balanced_accuracy"] + 0.05 + 1e-9)
    controls_ok = bool(D_S["metrics"]["balanced_accuracy"] <= 0.5 + 1.0 / 16.0 + 1e-9 and
                       D_N["metrics"]["balanced_accuracy"] <= 0.5 + 1.0 / 16.0 + 1e-9)
    inc_est = bool(delta_ba > 0 and inc_delta_boot["ci_low"] > 0 and inc_perm_p < 0.05 and
                   inc_label_perm_p < 0.05 and ablation_ok and controls_ok)
    inc_not = bool(delta_ba <= 0 or inc_delta_boot["ci_high"] <= 0 or inc_perm_p >= 0.05)
    inc_verdict = ("INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED" if inc_est else
                   "INCREMENTAL_SUBSTRATE_INFORMATION_NOT_ESTABLISHED" if inc_not else
                   "INCREMENTAL_INFORMATION_INCONCLUSIVE")

    # Structural verdict
    # requires positive drop, bootstrap CI lower >0, Holm p<0.05, ablation confirms trace dependence
    sp_ok = bool(sp_delta_boot["delta"] > 0 and sp_delta_boot["ci_low"] > 0 and holm_sp < 0.05 and ablation_ok)
    tmp_ok = bool(tmp_delta_boot["delta"] > 0 and tmp_delta_boot["ci_low"] > 0 and holm_tmp < 0.05 and ablation_ok)
    struct_est = bool(sp_ok or tmp_ok)
    struct_not = bool(
        (sp_delta_boot["delta"] <= 0 or sp_delta_boot["ci_high"] <= 0 or holm_sp >= 0.05) and
        (tmp_delta_boot["delta"] <= 0 or tmp_delta_boot["ci_high"] <= 0 or holm_tmp >= 0.05)
    )
    struct_verdict = ("SUBSTRATE_STRUCTURE_CONTRIBUTION_ESTABLISHED" if struct_est else
                      "SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED" if struct_not else
                      "STRUCTURAL_ATTRIBUTION_INCONCLUSIVE")

    verdicts = {
        "production": None,  # filled by driver from production results
        "information_content": info_verdict,
        "incremental_information": inc_verdict,
        "structural_attribution": struct_verdict,
        "behavioural_utility": "NOT_TESTED",
        "information_criteria": {
            "B_balanced_accuracy": info_BA, "B_ba_ci_low": info_ci["ci_low"],
            "B_ba_ci_high": info_ci["ci_high"], "B_perm_p": info_perm_p,
            "matched_S_control_BA": D_S["metrics"]["balanced_accuracy"],
            "B_on_N_background_BA": B_on_N["metrics"]["balanced_accuracy"],
            "background_ok": bg_ok, "established": info_est, "not_established": info_not,
        },
        "incremental_criteria": {
            "delta_BA_C_minus_A": delta_ba,
            "delta_BA_95ci": [inc_delta_boot["ci_low"], inc_delta_boot["ci_high"]],
            "delta_BA_seed_signflip_p_one_sided": inc_perm_p,
            "delta_BA_label_perm_p": inc_label_perm_p,
            "delta_logloss_boot": inc_logloss_boot,
            "ablation_BA": Abl["metrics"]["balanced_accuracy"],
            "A_BA": A["metrics"]["balanced_accuracy"],
            "C_BA": C["metrics"]["balanced_accuracy"],
            "ablation_delta_C_minus_ablated": ablation_ok,
            "matched_S_control_BA": D_S["metrics"]["balanced_accuracy"],
            "matched_N_background_BA": D_N["metrics"]["balanced_accuracy"],
            "controls_ok": controls_ok, "established": inc_est, "not_established": inc_not,
        },
        "structural_criteria": {
            "spatial_delta_BA_C_minus_Cspatial": sp_delta_boot,
            "spatial_seed_signflip_p_one_sided": raw_sp_p,
            "spatial_holm_p": holm_sp,
            "temporal_delta_BA_C_minus_Ctemporal": tmp_delta_boot,
            "temporal_seed_signflip_p_one_sided": raw_tmp_p,
            "temporal_holm_p": holm_tmp,
            "spatial_delta_B": sp_delta_B_boot,
            "temporal_delta_B": tmp_delta_B_boot,
            "spatial_ok": sp_ok, "temporal_ok": tmp_ok,
            "established": struct_est, "not_established": struct_not,
        },
    }

    dataset_manifest = {
        "artifact": "stage6_dataset_manifest",
        "date": DATE,
        "primary_target": {
            "name": "T1_substrate_input_presence",
            "labels": {"1": "P (substrate impulse+extent present during matched HARVEST dwell)",
                       "0": "S (matched HARVEST dwell, substrate impulse withheld)"},
            "n_episodes": len(main["rows"]),
            "n_train_episodes": len(train_rows), "n_test_episodes": len(test_rows),
            "n_train_seeds": len(seeds_train), "n_test_seeds": len(seeds_test),
            "train_seeds": seeds_train, "test_seeds": seeds_test,
            "train_class_counts": {"0": int(np.sum(y_train == 0)), "1": int(np.sum(y_train == 1))},
            "test_class_counts": {"0": int(np.sum(y_test == 0)), "1": int(np.sum(y_test == 1))},
            "seed_overlap": sorted(set(seeds_train) & set(seeds_test)),
            "config_overlap": config_overlap,
            "leakage_prevention": [
                "split by independent seed/config, not by observation/time",
                "all 5 snapshots of an episode remain in the same split",
                "StandardScaler fit only on training episodes",
                "hyperparameters fixed in experiment_manifest before data analysis",
            ],
        },
        "feature_construction": {
            **feature_spec,
            "ordinary": "local 32-D production observation resource_norm channel at self,N,S,W,E + "
                        "position, at offsets 0,50,100,200,400 after interaction (35 values)",
            "substrate": "local production observation A,M,D,B,S at self,N,S,W,E at same 5 offsets (125 values)",
            "combined": "ordinary || substrate",
        },
        "raw_episode_evidence": load_info,
        "derived_dataset_file": str(ds_path.relative_to(EXPERIMENT_DIR)),
        "derived_dataset_sha256": sha256_file(ds_path),
        "secondary_exploratory_targets": {
            "T2_dwell_duration_among_P": secondary["T2"]["definition"],
            "T3_direction_axis_among_P": secondary["T3"]["definition"],
        },
    }

    decoder_results = {
        "artifact": "stage6_decoder_results",
        "date": DATE,
        "primary_target": "T1_substrate_input_presence (P=1 vs S=0)",
        "primary_model": "L2 logistic regression (C=1.0, balanced, StandardScaler train-only)",
        "train_episode_ids": [r["episode_id"] for r in train_rows],
        "test_episode_ids": [r["episode_id"] for r in test_rows],
        "results": all_results,
        "stepped_down_or_secondary_note": "A=ordinary only, B=substrate only, C=ordinary+substrate, D=matched control substrate input; secondary tree/RF models reported as exploratory; primary inference uses logistic.",
        "secondary_exploratory_targets": secondary,
        "verdicts": {
            "information_content": info_verdict,
            "incremental_information": inc_verdict,
            "structural_attribution": struct_verdict,
            "behavioural_utility": "NOT_TESTED",
        },
    }

    ablation_results = {
        "artifact": "stage6_ablation_results",
        "date": DATE,
        "control": "C1 substrate ablation: zero all 125 substrate features; retrain/evaluate primary logistic on combined feature layout; plus post-hoc test-time zeroing under C-trained model.",
        "retrained_zero_substrate": Abl,
        "posthoc_test_time_zero_substrate": all_results["T1_C_ablation_posthoc_test_zero_substrate"],
        "baseline_A_ordinary_only": A,
        "baseline_C_combined": C,
        "contrasts": {
            "C_minus_retrained_ablation": abl_delta,
            "A_minus_retrained_ablation": grouped_bootstrap_delta(A["predictions"], Abl["predictions"],
                                                                  "balanced_accuracy", N_BOOT, RNG_SEED + 108),
        },
        "interpretation": "Ablation preserves ordinary observations while removing substrate features; "
                          "elimination of performance confirms dependence on substrate observations.",
    }

    scrambling_results = {
        "artifact": "stage6_scrambling_results",
        "date": DATE,
        "spatial_scrambling": {
            "description": "Per episode, time slice and field, randomly permute the 5 local spatial cells "
                           "(self,N,S,W,E); preserves per-field per-time value multiset, destroys spatial arrangement.",
            "results": {
                "C_combined": C_sp,
                "B_substrate_only": B_sp,
            },
            "delta_C_minus_C_spatial": sp_delta_boot,
            "seed_level_contrast": sp_delta_seed,
            "holm_p": holm_sp,
            "valid": True,
            "validity_note": "Local observation has 5 spatial cells; permutation applied consistently to train and test episodes; retrained decoder pipeline.",
        },
        "temporal_scrambling": {
            "description": "Per episode, randomly permute the 5 ordered observation time slices of substrate features "
                           "jointly across cells/fields; preserves per-time-slice feature multisets, destroys temporal order.",
            "results": {
                "C_combined": C_tmp,
                "B_substrate_only": B_tmp,
            },
            "delta_C_minus_C_temporal": tmp_delta_boot,
            "seed_level_contrast": tmp_delta_seed,
            "holm_p": holm_tmp,
            "valid": True,
            "validity_note": "Dataset contains 5 ordered follow-up snapshots (offsets 0,50,100,200,400); temporal "
                             "permutation is therefore valid. It would be invalid on a single-snapshot dataset.",
        },
        "verdict_structural_attribution": struct_verdict,
    }

    # permutation results (strip huge arrays? keep in raw_results separate too)
    perm_json = {
        "artifact": "stage6_permutation_results",
        "date": DATE,
        "method": "200 episode-level training-label permutations preserving class counts; retrain primary "
                  "logistic; evaluate on unpermuted held-out test episodes; empirical p=(1+#null>=obs)/(nperm+1).",
        "primary_T1": perm_results,
        "criteria": {
            "B_info_perm_p": info_perm_p,
            "C_incremental_perm_p": inc_label_perm_p,
        },
        "null_distributions_saved_in": "raw_results/permutation_null_distributions.json",
    }
    write_json(RAW_DIR / "permutation_null_distributions.json", {
        "T1_B_substrate_only": perm_results["B_substrate_only"],
        "T1_C_ordinary_plus_substrate": perm_results["C_ordinary_plus_substrate"],
    })

    # raw predictions saved for recomputation
    write_json(RAW_DIR / "decoder_predictions.json", all_predictions)

    statistical_analysis = {
        "artifact": "stage6_statistical_analysis",
        "date": DATE,
        "unit_of_analysis": "seed (48 independent seed configurations; 32 train / 16 held-out test); "
                            "P/S/N episodes matched within seed",
        "sample_sizes": {
            "planned_episodes": 144, "loaded_episodes": load_info["loaded_episodes"],
            "missing_or_failed": load_info["missing_or_failed"],
            "complete_seed_triples": len([1 for c in SEED_CONFIGS
                                          if all((c["seed"], k) in episodes for k in CONDITIONS)]),
            "T1_train_episodes": len(train_rows), "T1_test_episodes": len(test_rows),
            "T1_train_seeds": len(seeds_train), "T1_test_seeds": len(seeds_test),
        },
        "primary_contrasts": {
            "production_M_target_offset0_P_minus_N": None,  # filled by driver
            "production_M_target_offset0_P_minus_S": None,
            "information_B_BA": info_BA,
            "incremental_C_minus_A_BA": inc_delta_boot,
            "structural_C_minus_C_spatial_BA": sp_delta_boot,
            "structural_C_minus_C_temporal_BA": tmp_delta_boot,
        },
        "decoder_verdict_criteria": verdicts,
        "multiple_comparison_corrections": {
            "production_5_produced_fields_Holm": None,  # filled by driver from production results
            "structural_two_scrambles_Holm": {"spatial": holm_sp, "temporal": holm_tmp},
        },
        "failed_runs_and_missing": load_info["missing_or_failed"],
        "exploratory_analyses": [
            "decision_tree and random_forest models for T1",
            "secondary exploratory targets T2 (dwell duration among P) and T3 (direction axis among P)",
            "radial profiles, diagnostic field dynamics, resource/substrate coupling traces",
        ],
        "confirmatory_analyses": [
            "T1 primary logistic A/B/C/D comparisons and all four verdict families",
        ],
        "notes": "All p-values from paired sign-flip/permutation or label permutation; CIs are bootstrap over "
                 "independent seeds. Full per-episode predictions and null distributions are preserved in raw_results/.",
    }

    return {
        "dataset_manifest": dataset_manifest,
        "decoder_results": decoder_results,
        "ablation_results": ablation_results,
        "scrambling_results": scrambling_results,
        "permutation_results": perm_json,
        "statistical_analysis": statistical_analysis,
        "verdicts_decoder": verdicts,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw-dir", type=str, default=str(RAW_DIR))
    args = ap.parse_args()
    episodes, load_info = load_episodes()
    production, prod_summary = analyze_production(episodes, load_info)
    persistence = analyze_persistence(episodes, load_info)
    dec = analyze_decoders(episodes, load_info)

    prod_verdict = production["verdict"]
    # Fill production verdict into decoder/statistical verdict maps.
    dec["decoder_results"]["verdicts"]["production"] = prod_verdict
    dec["statistical_analysis"]["decoder_verdict_criteria"]["production"] = prod_verdict
    dec["statistical_analysis"]["primary_contrasts"]["production_M_target_offset0_P_minus_N"] = \
        production["primary_M_target_offset0"]["P_minus_N"]
    dec["statistical_analysis"]["primary_contrasts"]["production_M_target_offset0_P_minus_S"] = \
        production["primary_M_target_offset0"]["P_minus_S"]
    dec["statistical_analysis"]["multiple_comparison_corrections"]["production_5_produced_fields_Holm"] = {
        f: production["produced_fields_target_offset0"][f]["P_minus_N"]["p_one_sided_holm_5fields"]
        for f in PRODUCED_STATE_FIELDS
    }

    write_json(EXPERIMENT_DIR / "production_results.json", production)
    write_json(EXPERIMENT_DIR / "persistence_results.json", persistence)
    write_json(EXPERIMENT_DIR / "dataset_manifest.json", dec["dataset_manifest"])
    write_json(EXPERIMENT_DIR / "decoder_results.json", dec["decoder_results"])
    write_json(EXPERIMENT_DIR / "ablation_results.json", dec["ablation_results"])
    write_json(EXPERIMENT_DIR / "scrambling_results.json", dec["scrambling_results"])
    write_json(EXPERIMENT_DIR / "permutation_results.json", dec["permutation_results"])
    write_json(EXPERIMENT_DIR / "statistical_analysis.json", dec["statistical_analysis"])

    print("production verdict:", prod_verdict)
    print("persistence verdict:", persistence["persistence_verdict"])
    print("information verdict:", dec["verdicts_decoder"]["information_content"])
    print("incremental verdict:", dec["verdicts_decoder"]["incremental_information"])
    print("structural verdict:", dec["verdicts_decoder"]["structural_attribution"])
    print("tests:", {k: v["metrics"]["balanced_accuracy"] for k, v in dec["decoder_results"]["results"].items()
                     if "balanced_accuracy" in v["metrics"]})


if __name__ == "__main__":
    main()
