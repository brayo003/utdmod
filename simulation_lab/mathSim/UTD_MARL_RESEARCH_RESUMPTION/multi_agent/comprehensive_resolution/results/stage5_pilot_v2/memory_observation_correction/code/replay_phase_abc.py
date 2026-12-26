"""Phase A/B/C replay validation for the Stage 5 memory-observation correction.

Replays the frozen original Stage 5 A_H1 evaluation trajectories
(distance 6 and distance 3, all 8 independent seeds, all C1..C8 configs) from
frozen snapshots + logged actions.  On identical frozen states it evaluates:

  Phase A: candidate numerical memory representations over sampled full grid.
  Phase B: original Stage 5 preprocessing vs corrected memory preprocessing on
           the local observed cells (same frozen states).
  Phase C: target-readiness observability from the local observation.

No training is performed here.  This script writes intermediate raw results;
compile_phase_abc.py turns them into the required deliverables.
"""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[2]
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
if str(OUT.parent.parent) not in sys.path:  # results/stage5_pilot_v2 -> parent dir is results? keep OUT on path
    pass
if str(OUT) not in sys.path:
    sys.path.insert(0, str(OUT))

from code.common import (  # noqa: E402
    BLOCK_FIELDS, EXPERIMENT_SEEDS, FROZEN_LOG_EPS, FRAME_DIM, LOCAL_CELL_OFFSETS,
    MEMORY_OFFSET_IN_BLOCK, PRIMARY_REPRESENTATION, RANGE_MATCHED_EPS,
    RANGE_MATCHED_REPRESENTATION, SQRT_REPRESENTATION, STABLE_LOG1P_DENOM,
    corrected_memory_transform, frozen_log_f32, inverse_representation,
    inverse_stable_signed_log1p, stable_signed_log1p_f64,
)
from scipy.stats import rankdata  # noqa: E402

W = H = 32
DWELL = 400
HORIZON = 800
DT = 0.25
IMPULSE_MAG = 0.12
HARVEST_YIELD = 0.1
D_FLOOR = 1e-12
INITIAL_RESOURCE = 100.0
MOVE = {2: (0, -1), 3: (0, 1), 4: (1, 0), 5: (-1, 0)}
HARVEST = 0
STATE_STRIDE = 20

VALUE_BIN_EDGES = np.array([0.0, 1e-52, 1e-24, 1e-12, 1e-8, 1e-4, 1e-2,
                            0.03, 0.1, 1.0], dtype=np.float64)
VALUE_BIN_LABELS = [
    "0_to_1e-52", "1e-52_to_1e-24", "1e-24_to_1e-12", "1e-12_to_1e-8",
    "1e-8_to_1e-4", "1e-4_to_1e-2", "1e-2_to_0.03", "0.03_to_0.1",
    "0.1_to_1.0", "gt_1.0",
]
NBINS = len(VALUE_BIN_LABELS)

# Candidate representations evaluated on full-grid sampled memory values.
FULL_CANDIDATES = [
    "raw_float64_identity",
    "raw_float32_identity",
    "frozen_sign_log_f32_to_f32",
    "stable_signed_log1p_eps1e8_f32input_f32out",
    "stable_signed_log1p_eps1e8_f64_to_f64",
    PRIMARY_REPRESENTATION,
    RANGE_MATCHED_REPRESENTATION,
    SQRT_REPRESENTATION,
]
LOCAL_CANDIDATES = [PRIMARY_REPRESENTATION, RANGE_MATCHED_REPRESENTATION, SQRT_REPRESENTATION]
G: Dict[str, Any] = {}


def _init_worker():
    from preflight.common import init_production_backend
    init_production_backend()
    from accelerated_substrate import integrate_step_serial, pack_params
    from java_faithful_substrate import JParams
    from stage5.env_wrapper import sender_action
    G["integrate_step_serial"] = integrate_step_serial
    G["pack_params"] = pack_params
    G["sender_action"] = sender_action
    G["pv"] = pack_params(JParams())
    torch.set_num_threads(1)


def _spearman(a: np.ndarray, b: np.ndarray):
    if len(a) < 2:
        return None
    if np.all(a == a[0]) or np.all(b == b[0]):
        return None
    ra = rankdata(a, method="average")
    rb = rankdata(b, method="average")
    return _pearson(ra, rb)


def _pearson(a: np.ndarray, b: np.ndarray):
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if len(a) < 2:
        return None
    aa = a - a.mean()
    bb = b - b.mean()
    den = math.sqrt(float(np.dot(aa, aa) * np.dot(bb, bb)))
    if den <= 0.0:
        return None
    return float(np.dot(aa, bb) / den)


def _bin_index(absvals: np.ndarray) -> np.ndarray:
    return np.searchsorted(VALUE_BIN_EDGES[1:], np.abs(absvals), side="right")


def candidate_transform(name: str, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Return (output array, inverse mapping callable data handled by _inverse_candidate)."""
    arr = np.asarray(x, dtype=np.float64)
    if name == "raw_float64_identity":
        return arr.copy(), arr.copy()
    if name == "raw_float32_identity":
        return arr.astype(np.float32).astype(np.float64), None
    if name == "frozen_sign_log_f32_to_f32":
        return frozen_log_f32(arr.astype(np.float32)).astype(np.float64), None
    if name == "stable_signed_log1p_eps1e8_f32input_f32out":
        a32 = arr.astype(np.float32).astype(np.float64)
        return (np.sign(a32) * np.log1p(np.abs(a32) / FROZEN_LOG_EPS) /
                STABLE_LOG1P_DENOM).astype(np.float32).astype(np.float64), None
    if name == "stable_signed_log1p_eps1e8_f64_to_f64":
        return stable_signed_log1p_f64(arr, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM), arr.copy()
    if name == PRIMARY_REPRESENTATION:
        return stable_signed_log1p_f64(arr, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM).astype(np.float32).astype(np.float64), None
    if name == RANGE_MATCHED_REPRESENTATION:
        return stable_signed_log1p_f64(arr, RANGE_MATCHED_EPS, STABLE_LOG1P_DENOM).astype(np.float32).astype(np.float64), None
    if name == SQRT_REPRESENTATION:
        base = stable_signed_log1p_f64(arr, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
        return (np.sign(base) * np.sqrt(np.abs(base))).astype(np.float32).astype(np.float64), None
    raise ValueError(name)


def inverse_candidate(name: str, out: np.ndarray) -> np.ndarray:
    t = np.asarray(out, dtype=np.float64)
    if name == "raw_float64_identity":
        return t.copy()
    if name == "raw_float32_identity":
        return t.copy()
    if name == "frozen_sign_log_f32_to_f32":
        return np.sign(t) * FROZEN_LOG_EPS * (np.power(10.0, np.abs(t) * 8.0) - 1.0)
    if name == "stable_signed_log1p_eps1e8_f32input_f32out":
        return inverse_stable_signed_log1p(t, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
    if name == "stable_signed_log1p_eps1e8_f64_to_f64":
        return inverse_stable_signed_log1p(t, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
    if name == PRIMARY_REPRESENTATION:
        return inverse_stable_signed_log1p(t, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
    if name == RANGE_MATCHED_REPRESENTATION:
        return inverse_stable_signed_log1p(t, RANGE_MATCHED_EPS, STABLE_LOG1P_DENOM)
    if name == SQRT_REPRESENTATION:
        sq = np.sign(t) * np.square(t)
        return inverse_stable_signed_log1p(sq, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
    raise ValueError(name)


def new_full_acc() -> Dict[str, Any]:
    acc = {}
    for c in FULL_CANDIDATES:
        acc[c] = {
            "sampled_states": 0,
            "original_nonzero_values": 0,
            "original_zero_values": 0,
            "exact_zero_lost_values": 0,
            "zero_to_nonzero_values": 0,
            "sign_changed_surviving_values": 0,
            "surviving_nonzero_values": 0,
            "value_bin_nonzero": [0] * NBINS,
            "value_bin_lost_zero": [0] * NBINS,
            "value_bin_sign_changed": [0] * NBINS,
            "active_ge_003_original": 0,
            "active_ge_003_lost": 0,
            "active_ge_01_original": 0,
            "active_ge_01_lost": 0,
            "distinct_original_nonzero_total": 0,
            "distinct_lost_total": 0,
            "distinct_zero_mapped_total": 0,
            "distinct_surviving_collisions_total": 0,
            "spearman_full_sum": 0.0, "spearman_full_n": 0, "spearman_full_min": 1.0,
            "spearman_surviving_sum": 0.0, "spearman_surviving_n": 0, "spearman_surviving_min": 1.0,
            "gradient_edges_nonflat": 0,
            "gradient_agree": 0, "gradient_opposite": 0, "gradient_lost_tie": 0,
            "gradient_magnitude_corr_sum": 0.0, "gradient_magnitude_corr_n": 0,
            "contrast_original_sum": 0.0, "contrast_output_sum": 0.0,
            "neighbor_abs_diff_original_sum": 0.0,
            "neighbor_abs_diff_output_sum": 0.0,
            "neighbor_abs_diff_corr_sum": 0.0, "neighbor_abs_diff_corr_n": 0,
            "rec_rel_mean_sum": 0.0, "rec_rel_median_sum": 0.0,
            "rec_rel_p95_sum": 0.0, "rec_rel_surviving_median_sum": 0.0,
            "rec_rel_n": 0,
        }
    return acc


def update_full_acc(acc: Dict[str, Any], m_flat: np.ndarray):
    m = np.asarray(m_flat, dtype=np.float64)
    nz = m != 0.0
    n_nz = int(np.count_nonzero(nz))
    n_zero = int(m.size - n_nz)
    m_grid = m.reshape(W, H)
    dx_o = np.diff(m_grid, axis=0)
    dy_o = np.diff(m_grid, axis=1)
    grad_o = np.concatenate([dx_o.ravel(), dy_o.ravel()])
    sign_grad_o = np.sign(grad_o)
    nz_grad = sign_grad_o != 0
    abs_grad_o = np.abs(grad_o)
    absdiff_o = abs_grad_o[nz_grad] if np.any(nz_grad) else abs_grad_o
    u_m = np.unique(m[nz]) if n_nz else np.array([], dtype=np.float64)
    bin_idx = _bin_index(m[nz]) if n_nz else np.array([], dtype=np.int64)
    bin_counts = np.bincount(bin_idx, minlength=NBINS) if n_nz else np.zeros(NBINS, dtype=np.int64)
    act003 = nz & (np.abs(m) >= 0.03)
    act01 = nz & (np.abs(m) >= 0.1)

    for name in FULL_CANDIDATES:
        a = acc[name]
        out, _ = candidate_transform(name, m)
        out_nz = out != 0.0
        lost = nz & ~out_nz
        zero_to_nz = (~nz) & out_nz
        surv = nz & out_nz
        sign_changed = surv & (np.sign(out) != np.sign(m))
        a["sampled_states"] += 1
        a["original_nonzero_values"] += n_nz
        a["original_zero_values"] += n_zero
        a["exact_zero_lost_values"] += int(np.count_nonzero(lost))
        a["zero_to_nonzero_values"] += int(np.count_nonzero(zero_to_nz))
        a["surviving_nonzero_values"] += int(np.count_nonzero(surv))
        a["sign_changed_surviving_values"] += int(np.count_nonzero(sign_changed))
        if n_nz:
            a["value_bin_nonzero"] = [int(x) + int(y) for x, y in zip(a["value_bin_nonzero"], bin_counts)]
            lost_bins = np.bincount(bin_idx[lost[nz]], minlength=NBINS)
            a["value_bin_lost_zero"] = [int(x) + int(y) for x, y in zip(a["value_bin_lost_zero"], lost_bins)]
            sc_bins = np.bincount(bin_idx[sign_changed[nz]], minlength=NBINS)
            a["value_bin_sign_changed"] = [int(x) + int(y) for x, y in zip(a["value_bin_sign_changed"], sc_bins)]
        a["active_ge_003_original"] += int(np.count_nonzero(act003))
        a["active_ge_003_lost"] += int(np.count_nonzero(act003 & lost))
        a["active_ge_01_original"] += int(np.count_nonzero(act01))
        a["active_ge_01_lost"] += int(np.count_nonzero(act01 & lost))
        # Distinct-value diagnostics within this sampled state.
        if len(u_m) >= 2:
            u_out, _ = candidate_transform(name, u_m)
            u_zero = int(np.count_nonzero(u_out == 0.0))
            u_out_nz = u_out[u_out != 0.0]
            n_unique = int(len(np.unique(u_out_nz)))
            a["distinct_original_nonzero_total"] += int(len(u_m))
            a["distinct_lost_total"] += int(len(u_m) - n_unique)
            a["distinct_zero_mapped_total"] += u_zero
            a["distinct_surviving_collisions_total"] += int(len(u_out_nz) - n_unique)
        # Reconstruction error.
        inv = inverse_candidate(name, out)
        if n_nz:
            rel = np.abs(inv[nz] - m[nz]) / np.abs(m[nz])
            a["rec_rel_mean_sum"] += float(np.mean(rel))
            a["rec_rel_median_sum"] += float(np.median(rel))
            a["rec_rel_p95_sum"] += float(np.percentile(rel, 95))
            a["rec_rel_n"] += 1
            if np.any(surv):
                rels = np.abs(inv[surv] - m[surv]) / np.abs(m[surv])
                a["rec_rel_surviving_median_sum"] += float(np.median(rels))
        # Spatial ranks/gradients/contrast.
        sp_full = _spearman(m, out)
        if sp_full is not None:
            a["spearman_full_sum"] += sp_full
            a["spearman_full_n"] += 1
            a["spearman_full_min"] = min(a["spearman_full_min"], sp_full)
        if int(np.count_nonzero(out_nz)) >= 2:
            sp_surv = _spearman(m[out_nz], out[out_nz])
            if sp_surv is not None:
                a["spearman_surviving_sum"] += sp_surv
                a["spearman_surviving_n"] += 1
                a["spearman_surviving_min"] = min(a["spearman_surviving_min"], sp_surv)
        out_grid = out.reshape(W, H)
        dx_t = np.diff(out_grid, axis=0)
        dy_t = np.diff(out_grid, axis=1)
        grad_t = np.concatenate([dx_t.ravel(), dy_t.ravel()])
        sign_grad_t = np.sign(grad_t)
        agree = int(np.count_nonzero(nz_grad & (sign_grad_t == sign_grad_o)))
        opposite = int(np.count_nonzero(nz_grad & (sign_grad_t == -sign_grad_o)))
        tie = int(np.count_nonzero(nz_grad & (sign_grad_t == 0)))
        a["gradient_edges_nonflat"] += int(np.count_nonzero(nz_grad))
        a["gradient_agree"] += agree
        a["gradient_opposite"] += opposite
        a["gradient_lost_tie"] += tie
        gm = _pearson(abs_grad_o, np.abs(grad_t))
        if gm is not None:
            a["gradient_magnitude_corr_sum"] += gm
            a["gradient_magnitude_corr_n"] += 1
        a["contrast_original_sum"] += float(m_grid.max() - m_grid.min())
        a["contrast_output_sum"] += float(out_grid.max() - out_grid.min())
        a["neighbor_abs_diff_original_sum"] += float(np.mean(abs_grad_o))
        a["neighbor_abs_diff_output_sum"] += float(np.mean(np.abs(grad_t)))
        ndc = _pearson(abs_grad_o, np.abs(grad_t))
        if ndc is not None:
            a["neighbor_abs_diff_corr_sum"] += ndc
            a["neighbor_abs_diff_corr_n"] += 1


def local_metrics(exact: np.ndarray, out: np.ndarray, pipeline: str,
                  norm_mean5: np.ndarray = None, norm_std5: np.ndarray = None) -> Dict[str, Any]:
    exact = np.asarray(exact, dtype=np.float64)
    out = np.asarray(out, dtype=np.float64)
    nz = exact != 0.0
    out_nz = out != 0.0
    lost = nz & ~out_nz
    zero_to_nz = (~nz) & out_nz
    surv = nz & out_nz
    sign_changed = surv & (np.sign(out) != np.sign(exact))
    bin_idx = _bin_index(exact[nz]) if np.any(nz) else np.array([], dtype=np.int64)
    bin_counts = np.bincount(bin_idx, minlength=NBINS) if np.any(nz) else np.zeros(NBINS, dtype=np.int64)
    lost_bins = np.bincount(bin_idx[lost[nz]], minlength=NBINS) if np.any(nz) else np.zeros(NBINS, dtype=np.int64)
    sc_bins = np.bincount(bin_idx[sign_changed[nz]], minlength=NBINS) if np.any(nz) else np.zeros(NBINS, dtype=np.int64)
    res: Dict[str, Any] = {
        "pipeline": pipeline,
        "steps": int(exact.shape[0]),
        "local_values": int(exact.size),
        "original_nonzero_values": int(np.count_nonzero(nz)),
        "original_zero_values": int(np.count_nonzero(~nz)),
        "original_nonzero_f32_input_zero": int(np.count_nonzero(nz & (exact.astype(np.float32) == 0.0))),
        "output_nonzero_on_original_nonzero": int(np.count_nonzero(surv)),
        "exact_zero_lost_values": int(np.count_nonzero(lost)),
        "zero_to_nonzero_values": int(np.count_nonzero(zero_to_nz)),
        "sign_changed_surviving_values": int(np.count_nonzero(sign_changed)),
        "value_bin_nonzero": [int(x) for x in bin_counts],
        "value_bin_lost_zero": [int(x) for x in lost_bins],
        "value_bin_sign_changed": [int(x) for x in sc_bins],
        "active_ge_003_original": int(np.count_nonzero(nz & (np.abs(exact) >= 0.03))),
        "active_ge_003_lost": int(np.count_nonzero(nz & (np.abs(exact) >= 0.03) & lost)),
        "active_ge_01_original": int(np.count_nonzero(nz & (np.abs(exact) >= 0.1))),
        "active_ge_01_lost": int(np.count_nonzero(nz & (np.abs(exact) >= 0.1) & lost)),
        "spearman_5cell_sum": 0.0, "spearman_5cell_n": 0,
        "pair_total": 0, "pair_agree": 0, "pair_opposite": 0, "pair_lost_tie": 0,
        "self_neighbor_total": 0, "self_neighbor_agree": 0,
        "self_neighbor_opposite": 0, "self_neighbor_lost_tie": 0,
        "contrast_original_sum": 0.0, "contrast_output_sum": 0.0,
        "temporal_pearson_sum": 0.0, "temporal_pearson_n": 0,
        "temporal_spearman_sum": 0.0, "temporal_spearman_n": 0,
        "firstdiff_total": 0, "firstdiff_agree": 0,
        "firstdiff_opposite": 0, "firstdiff_lost_tie": 0,
        "rec_rel_median": None, "rec_rel_p95": None,
        "rec_rel_surviving_median": None, "rec_rel_surviving_p95": None,
        "normalizer_clipped_values": int(np.count_nonzero(np.abs(out) >= 10.0 - 1e-6)) if norm_mean5 is not None else None,
    }
    # Local 5-cell Spearman per step (average ranks).
    r_exact = rankdata(exact, axis=1, method="average")
    r_out = rankdata(out, axis=1, method="average")
    re = r_exact - r_exact.mean(axis=1, keepdims=True)
    ro = r_out - r_out.mean(axis=1, keepdims=True)
    den = np.sqrt(np.sum(re * re, axis=1) * np.sum(ro * ro, axis=1))
    ok = den > 0
    if np.any(ok):
        corr = np.sum(re * ro, axis=1)[ok] / den[ok]
        res["spearman_5cell_sum"] = float(np.sum(corr))
        res["spearman_5cell_n"] = int(np.count_nonzero(ok))
    # Cross-cell pair ordering.
    pairs = [(i, j) for i in range(5) for j in range(i + 1, 5)]
    de = np.stack([exact[:, i] - exact[:, j] for i, j in pairs], axis=1)
    do = np.stack([out[:, i] - out[:, j] for i, j in pairs], axis=1)
    valid = de != 0.0
    so = np.sign(do)
    se = np.sign(de)
    res["pair_total"] = int(np.count_nonzero(valid))
    res["pair_agree"] = int(np.count_nonzero(valid & (so == se)))
    res["pair_opposite"] = int(np.count_nonzero(valid & (so == -se)))
    res["pair_lost_tie"] = int(np.count_nonzero(valid & (so == 0.0)))
    # Self-vs-neighbour ordering.
    dse = exact[:, 0:1] - exact[:, 1:]
    dso = out[:, 0:1] - out[:, 1:]
    validn = dse != 0.0
    res["self_neighbor_total"] = int(np.count_nonzero(validn))
    res["self_neighbor_agree"] = int(np.count_nonzero(validn & (np.sign(dso) == np.sign(dse))))
    res["self_neighbor_opposite"] = int(np.count_nonzero(validn & (np.sign(dso) == -np.sign(dse))))
    res["self_neighbor_lost_tie"] = int(np.count_nonzero(validn & (np.sign(dso) == 0.0)))
    res["contrast_original_sum"] = float(np.sum(exact.max(axis=1) - exact.min(axis=1)))
    res["contrast_output_sum"] = float(np.sum(out.max(axis=1) - out.min(axis=1)))
    # Temporal correlation per cell and first-difference signs.
    for j in range(5):
        x = exact[:, j]
        y = out[:, j]
        p = _pearson(x, y)
        if p is not None:
            res["temporal_pearson_sum"] += p
            res["temporal_pearson_n"] += 1
        s = _spearman(x, y)
        if s is not None:
            res["temporal_spearman_sum"] += s
            res["temporal_spearman_n"] += 1
        dx = np.diff(x)
        dy = np.diff(y)
        v = dx != 0.0
        res["firstdiff_total"] += int(np.count_nonzero(v))
        res["firstdiff_agree"] += int(np.count_nonzero(v & (np.sign(dy) == np.sign(dx))))
        res["firstdiff_opposite"] += int(np.count_nonzero(v & (np.sign(dy) == -np.sign(dx))))
        res["firstdiff_lost_tie"] += int(np.count_nonzero(v & (np.sign(dy) == 0.0)))
    # Reconstruction error.
    if norm_mean5 is not None and norm_std5 is not None:
        rec = out * norm_std5[None, :] + norm_mean5[None, :]
    elif pipeline in ("original_running_normalizer", "raw_float64_identity"):
        rec = out
    else:
        rec = inverse_representation(out, pipeline)
    if np.any(nz):
        rel = np.abs(rec[nz] - exact[nz]) / np.abs(exact[nz])
        res["rec_rel_median"] = float(np.median(rel))
        res["rec_rel_p95"] = float(np.percentile(rel, 95))
        if np.any(surv):
            rels = np.abs(rec[surv] - exact[surv]) / np.abs(exact[surv])
            res["rec_rel_surviving_median"] = float(np.median(rels))
            res["rec_rel_surviving_p95"] = float(np.percentile(rels, 95))
    return res


def merge_local(acc: Dict[str, Any], m: Dict[str, Any]):
    """Accumulate additive local metrics."""
    for k, v in m.items():
        if k == "pipeline":
            continue
        if k in ("steps", "local_values"):
            acc[k] = int(acc.get(k, 0)) + int(v)
            continue
        if k in ("rec_rel_median", "rec_rel_p95",
                 "rec_rel_surviving_median", "rec_rel_surviving_p95"):
            continue
        if k == "normalizer_clipped_values":
            if v is not None:
                acc[k] = int(acc.get(k, 0)) + int(v)
            continue
        if isinstance(v, list):
            acc.setdefault(k, [0] * len(v))
            acc[k] = [int(a) + int(b) for a, b in zip(acc[k], v)]
        elif isinstance(v, bool):
            acc[k] = acc.get(k, 0) + int(v)
        elif isinstance(v, int):
            acc[k] = int(acc.get(k, 0)) + int(v)
        elif isinstance(v, float):
            acc[k] = float(acc.get(k, 0.0)) + float(v)
        else:
            acc.setdefault(k, 0)
    return acc


def finalize_local(acc: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(acc)
    out["spearman_5cell_mean"] = (acc.get("spearman_5cell_sum", 0.0) /
                                  acc["spearman_5cell_n"]) if acc.get("spearman_5cell_n") else None
    out["temporal_pearson_mean"] = (acc.get("temporal_pearson_sum", 0.0) /
                                    acc["temporal_pearson_n"]) if acc.get("temporal_pearson_n") else None
    out["temporal_spearman_mean"] = (acc.get("temporal_spearman_sum", 0.0) /
                                     acc["temporal_spearman_n"]) if acc.get("temporal_spearman_n") else None
    return out


def new_obs_acc() -> Dict[str, int]:
    return {
        "steps": 0,
        "pre_usable_steps": 0,
        "pre_usable_in_window_steps": 0,
        "pre_usable_outside_window_steps": 0,
        "pre_usable_at_target_steps": 0,
        "receiver_at_target_pre_steps": 0,
        "within_local_window_pre_steps": 0,
        "target_in_window_steps": 0,
        "target_in_window_usable_steps": 0,
        "target_in_window_unusable_steps": 0,
        "target_in_window_usable_obs_M_zero_original": 0,
        "target_in_window_usable_obs_M_zero_corrected": 0,
        "normalizer_clipped_target_A_values": 0,
        "normalizer_clipped_target_M_values": 0,
        # confusion counts for rules when target in local window
        "exact_ceiling_TP": 0, "exact_ceiling_FP": 0, "exact_ceiling_TN": 0, "exact_ceiling_FN": 0,
        "corrected_AM_TP": 0, "corrected_AM_FP": 0, "corrected_AM_TN": 0, "corrected_AM_FN": 0,
        "corrected_M_only_TP": 0, "corrected_M_only_FP": 0, "corrected_M_only_TN": 0, "corrected_M_only_FN": 0,
        "original_AM_TP": 0, "original_AM_FP": 0, "original_AM_TN": 0, "original_AM_FN": 0,
        "original_M_only_TP": 0, "original_M_only_FP": 0, "original_M_only_TN": 0, "original_M_only_FN": 0,
        "corrected_vs_original_M_rule_disagreements": 0,
        "corrected_vs_original_M_rule_disagreement_usable": 0,
    }


def add_confusion(acc: Dict[str, int], prefix: str, pred: bool, label: bool):
    if pred and label:
        acc[prefix + "_TP"] += 1
    elif pred and not label:
        acc[prefix + "_FP"] += 1
    elif (not pred) and (not label):
        acc[prefix + "_TN"] += 1
    else:
        acc[prefix + "_FN"] += 1


def target_block_index(pos_r, target):
    rx, ry = int(pos_r[0]), int(pos_r[1])
    tx, ty = int(target[0]), int(target[1])
    for b, (dx, dy) in enumerate(LOCAL_CELL_OFFSETS):
        if rx + dx == tx and ry + dy == ty:
            return b
    return None


def process_item(item: Dict[str, Any], mean_norm: np.ndarray, std_norm: np.ndarray,
                 carry: Dict[str, Any]):
    """Replay one episode and accumulate metrics into carry."""
    cid = item["config_id"]
    distance = int(item["distance"])
    raw_path = Path(item["raw_path"])
    snap_path = Path(item["snapshot_path"])
    raw = np.load(raw_path)
    snap = np.load(snap_path)
    actions = raw["actions"].astype(np.int64)
    logged_obs = raw["obs_input"] if "obs_input" in raw.files else None
    logged_post_pos = raw["receiver_positions"] if "receiver_positions" in raw.files else None
    logged_target_usable = raw["target_usable"] if "target_usable" in raw.files else None
    target = tuple(int(v) for v in item["target"])
    start = tuple(int(v) for v in item["start"])
    park = tuple(int(v) for v in item["park"])
    src = snap[f"{cid}_grid"].astype(np.float64).copy()
    dst = np.empty_like(src)
    res = snap[f"{cid}_resource"].astype(np.float64).copy()
    pos = [list(target), list(start)]
    imp = np.zeros((W, H), dtype=np.float64)
    ext = np.zeros((W, H), dtype=np.float64)
    pv = G["pv"]
    integrate = G["integrate_step_serial"]
    sender_action = G["sender_action"]

    exact_M = np.zeros((HORIZON, 5), dtype=np.float64)
    exact_A = np.zeros((HORIZON, 5), dtype=np.float64)
    raw_frames = np.zeros((HORIZON, 32), dtype=np.float32)
    corr_M_by_cand = {c: np.zeros((HORIZON, 5), dtype=np.float32) for c in LOCAL_CANDIDATES}
    orig_norm_M = np.zeros((HORIZON, 5), dtype=np.float32)
    orig_norm_A = np.zeros((HORIZON, 5), dtype=np.float32)
    # precomputed target block index and pre-usable for Phase C
    in_window_steps = []
    replay_obs_mismatch = 0
    replay_pos_mismatch = 0
    replay_post_usable_mismatch = 0
    replay_target_state_mismatch = 0

    for h in range(HORIZON):
        t = DWELL + h
        rx, ry = int(pos[1][0]), int(pos[1][1])
        # exact local M/A in fixed block order self,N,S,W,E
        for b, (dx, dy) in enumerate(LOCAL_CELL_OFFSETS):
            cx, cy = rx + dx, ry + dy
            if 0 <= cx < W and 0 <= cy < H:
                exact_M[h, b] = src[1, cx, cy]
                exact_A[h, b] = src[0, cx, cy]
        # Build the original 32-dim raw observation from the exact frozen state.
        parts = []
        for dx, dy in LOCAL_CELL_OFFSETS:
            cx, cy = rx + dx, ry + dy
            if 0 <= cx < W and 0 <= cy < H:
                parts.append(np.array([
                    src[0, cx, cy], src[1, cx, cy], src[3, cx, cy],
                    src[4, cx, cy], src[6, cx, cy],
                    res[cy, cx] / max(1.0, INITIAL_RESOURCE),
                ], dtype=np.float32))
            else:
                parts.append(np.zeros(6, dtype=np.float32))
        parts.append(np.array([rx / max(1, W - 1), ry / max(1, H - 1)], dtype=np.float32))
        frame = np.concatenate(parts).astype(np.float32)
        raw_frames[h] = frame
        if logged_obs is not None:
            if not np.array_equal(frame, logged_obs[h].astype(np.float32)):
                replay_obs_mismatch += 1
        # original normalization of all features
        norm_frame = np.clip((frame - mean_norm) / std_norm, -10.0, 10.0).astype(np.float32)
        for b in range(5):
            orig_norm_M[h, b] = norm_frame[b * 6 + MEMORY_OFFSET_IN_BLOCK]
            orig_norm_A[h, b] = norm_frame[b * 6 + 0]
        for c in LOCAL_CANDIDATES:
            corr_M_by_cand[c][h] = corrected_memory_transform(exact_M[h], c)

        # Phase C pre-step state labels/features
        tx, ty = target
        pre_target_A = float(src[0, tx, ty])
        pre_target_M = float(src[1, tx, ty])
        pre_usable = bool(pre_target_A < 0.01 and pre_target_M > 0.1)
        manhattan = abs(rx - tx) + abs(ry - ty)
        b_t = target_block_index((rx, ry), target)
        oa = carry["obs"]
        oa["steps"] += 1
        if pre_usable:
            oa["pre_usable_steps"] += 1
            if manhattan <= 1:
                oa["pre_usable_in_window_steps"] += 1
            else:
                oa["pre_usable_outside_window_steps"] += 1
            if (rx, ry) == (tx, ty):
                oa["pre_usable_at_target_steps"] += 1
        if (rx, ry) == (tx, ty):
            oa["receiver_at_target_pre_steps"] += 1
        if manhattan <= 1:
            oa["within_local_window_pre_steps"] += 1
        if b_t is not None and b_t < 5:
            oa["target_in_window_steps"] += 1
            if pre_usable:
                oa["target_in_window_usable_steps"] += 1
            else:
                oa["target_in_window_unusable_steps"] += 1
            label = pre_usable
            # exact ceiling rule
            add_confusion(oa, "exact_ceiling", bool(pre_target_A < 0.01 and pre_target_M > 0.1), label)
            # corrected M (primary representation) and original-normalized A
            a_idx = b_t * 6 + 0
            m_idx = b_t * 6 + MEMORY_OFFSET_IN_BLOCK
            m_out_corr = float(corr_M_by_cand[PRIMARY_REPRESENTATION][h, b_t])
            m_est_corr = float(inverse_representation(np.asarray([m_out_corr], dtype=np.float64), PRIMARY_REPRESENTATION)[0])
            m_rule_corr = m_est_corr > 0.1
            a_out = float(norm_frame[a_idx])
            a_est = a_out * float(std_norm[a_idx]) + float(mean_norm[a_idx])
            a_rule = a_est < 0.01
            if abs(a_out) >= 10.0 - 1e-6:
                oa["normalizer_clipped_target_A_values"] += 1
            if abs(norm_frame[m_idx]) >= 10.0 - 1e-6:
                oa["normalizer_clipped_target_M_values"] += 1
            add_confusion(oa, "corrected_AM", bool(m_rule_corr and a_rule), label)
            add_confusion(oa, "corrected_M_only", m_rule_corr, label)
            # original pipeline M/A reconstruction rule
            m_norm = float(norm_frame[m_idx])
            m_est_orig = m_norm * float(std_norm[m_idx]) + float(mean_norm[m_idx])
            m_rule_orig = m_est_orig > 0.1
            add_confusion(oa, "original_AM", bool(m_rule_orig and a_rule), label)
            add_confusion(oa, "original_M_only", m_rule_orig, label)
            if m_rule_orig != m_rule_corr:
                oa["corrected_vs_original_M_rule_disagreements"] += 1
                if pre_usable:
                    oa["corrected_vs_original_M_rule_disagreement_usable"] += 1
            if pre_usable and m_out_corr == 0.0:
                oa["target_in_window_usable_obs_M_zero_corrected"] += 1
            if pre_usable and m_norm == 0.0:
                oa["target_in_window_usable_obs_M_zero_original"] += 1

        # Phase A sampled full-grid memory candidate evaluation (pre-step state)
        if h % STATE_STRIDE == 0:
            update_full_acc(carry["full_grid"], src[1].ravel())

        # Execute the logged receiver action exactly as production Stage 5.
        a_s = int(sender_action(t, tuple(pos[0]), target, park))
        a_r = int(actions[h])
        proposed = []
        for i, a in enumerate((a_s, a_r)):
            x, y = pos[i]
            if a in MOVE:
                dx, dy = MOVE[a]
                proposed.append((max(0, min(W - 1, x + dx)), max(0, min(H - 1, y + dy))))
            else:
                proposed.append((x, y))
        counts = {}
        for q in proposed:
            counts[q] = counts.get(q, 0) + 1
        for i in range(2):
            if counts[proposed[i]] == 1:
                pos[i] = list(proposed[i])
        post_pos_r = (int(pos[1][0]), int(pos[1][1]))
        if logged_post_pos is not None:
            lp = logged_post_pos[h]
            if int(lp[0]) != post_pos_r[0] or int(lp[1]) != post_pos_r[1]:
                replay_pos_mismatch += 1
        imp.fill(0.0)
        ext.fill(0.0)
        for i, a in enumerate((a_s, a_r)):
            if a == HARVEST:
                x, y = pos[i]
                yv = min(HARVEST_YIELD, float(res[y, x]))
                res[y, x] -= yv
                imp[x, y] += IMPULSE_MAG
                ext[x, y] += 1.0
        integrate(src, dst, imp, ext, W, H, pv)
        src, dst = dst, src
        res = np.minimum(INITIAL_RESOURCE, res + 0.02 / (1.0 + src[0].T + src[3].T))
        # post-step replay checks
        post_usable = bool(src[0, tx, ty] < 0.01 and src[1, tx, ty] > 0.1)
        if logged_target_usable is not None:
            if bool(logged_target_usable[h]) != post_usable:
                replay_post_usable_mismatch += 1
        # logged target post state (raw eval record stores target_usable only; validate target_A/M if present)
        if "target_A" in raw.files:
            if abs(float(raw["target_A"][h]) - float(src[0, tx, ty])) > 1e-6:
                replay_target_state_mismatch += 1
        if "target_M" in raw.files:
            if abs(float(raw["target_M"][h]) - float(src[1, tx, ty])) > 1e-6:
                replay_target_state_mismatch += 1

    carry["replay"]["episodes"] += 1
    carry["replay"]["replay_obs_mismatch_steps"] += replay_obs_mismatch
    carry["replay"]["replay_pos_mismatch_steps"] += replay_pos_mismatch
    carry["replay"]["replay_post_usable_mismatch_steps"] += replay_post_usable_mismatch
    carry["replay"]["replay_target_state_mismatch_steps"] += replay_target_state_mismatch

    # ---- Phase B local pipeline metrics on identical frozen states ----
    m_indices = [b * 6 + MEMORY_OFFSET_IN_BLOCK for b in range(5)]
    # Original Stage 5 RunningNormalizer path (all fields normalized)
    orig_metrics = local_metrics(exact_M, orig_norm_M, "original_running_normalizer",
                                 mean_norm[m_indices], std_norm[m_indices])
    # Corrected candidates: non-M unchanged; M is corrected representation
    cand_metrics = {}
    for c in LOCAL_CANDIDATES:
        cand_metrics[c] = local_metrics(exact_M, corr_M_by_cand[c], c)
    # Exact float64 reference for M (not deployable in float32 interface)
    ref_metrics = local_metrics(exact_M, exact_M, "raw_float64_identity")

    # We store per-episode metrics for later grouping.
    rec = {
        "seed": int(item["seed"]),
        "distance": distance,
        "config_id": cid,
        "replay_obs_mismatch_steps": replay_obs_mismatch,
        "replay_pos_mismatch_steps": replay_pos_mismatch,
        "replay_post_usable_mismatch_steps": replay_post_usable_mismatch,
        "replay_target_state_mismatch_steps": replay_target_state_mismatch,
        "local_metrics": {"original_running_normalizer": orig_metrics,
                          "raw_float64_identity": ref_metrics,
                          **cand_metrics},
    }
    carry["local_episodes"].append(rec)


def worker(task):
    seed, distance, items = task
    torch.set_num_threads(1)
    ckpt_path = WORK / "results/stage5_checkpoints/A_H1" / f"seed{seed}.pt"
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    nd = ck["normalizer"]
    dim = int(nd["dim"])
    count = int(nd["count"])
    total = np.asarray(nd["total"], dtype=np.float64)
    total_sq = np.asarray(nd["total_sq"], dtype=np.float64)
    if count == 0:
        mean = np.zeros(dim, dtype=np.float32)
        std = np.ones(dim, dtype=np.float32)
    else:
        m64 = total / count
        var = np.maximum(total_sq / count - m64 * m64, 0.0)
        s64 = np.sqrt(var)
        s64 = np.where(s64 < 1e-6, 1.0, s64)
        mean = m64.astype(np.float32)
        std = s64.astype(np.float32)
    carry = {
        "seed": int(seed), "distance": int(distance),
        "full_grid": new_full_acc(),
        "obs": new_obs_acc(),
        "replay": {"episodes": 0, "replay_obs_mismatch_steps": 0,
                   "replay_pos_mismatch_steps": 0,
                   "replay_post_usable_mismatch_steps": 0,
                   "replay_target_state_mismatch_steps": 0},
        "local_episodes": [],
    }
    for it in items:
        it = dict(it)
        it["seed"] = int(seed)
        process_item(it, mean, std, carry)
    return {"seed": int(seed), "distance": int(distance),
            "full_grid": carry["full_grid"], "obs": carry["obs"],
            "replay": carry["replay"], "local_episodes": carry["local_episodes"],
            "checkpoint": str(ckpt_path.relative_to(WORK))}


def build_tasks():
    m4 = json.load(open(WORK / "manifests/stage4_execution_manifest.json"))
    cfgs = {c["id"]: c for c in m4["configurations"]}
    tasks = []
    for seed in EXPERIMENT_SEEDS:
        # Use the original Stage 5 training seed set for frozen original states.
        s = seed - 2000  # 953001 -> 951001
        if s not in (951001, 951002, 951003, 951004, 951005, 951006, 951007, 951008):
            raise RuntimeError(s)
        for distance in (6, 3):
            items = []
            for cid in [f"C{i}" for i in range(1, 9)]:
                rawp = WORK / "results/stage5_eval_raw/A_H1" / f"seed{s}" / f"d{distance}_{cid}.npz"
                snap = WORK / f"results/stage5_snapshots_d{distance}.npz"
                cfg = cfgs[cid]
                items.append({
                    "config_id": cid, "distance": distance, "seed": s,
                    "snapshot_path": str(snap), "raw_path": str(rawp),
                    "target": cfg["target"],
                    "start": cfg[f"start_distance_{distance}"],
                    "park": cfg["park"],
                })
            tasks.append((s, distance, items))
    return tasks


def merge_full_grid(dst, src):
    for c in FULL_CANDIDATES:
        for k, v in src[c].items():
            if isinstance(v, list):
                dst[c][k] = [int(a) + int(b) for a, b in zip(dst[c][k], v)]
            elif isinstance(v, int):
                dst[c][k] += int(v)
            elif isinstance(v, float):
                if k.endswith("_min"):
                    dst[c][k] = min(dst[c][k], float(v))
                else:
                    dst[c][k] += float(v)


def merge_obs(dst, src):
    for k, v in src.items():
        dst[k] = dst.get(k, 0) + int(v)


def main():
    t0 = time.time()
    tasks = build_tasks()
    workers = min(4, mp.cpu_count())
    print(f"Replay tasks: {len(tasks)}, workers={workers}", flush=True)
    results = []
    with mp.Pool(processes=workers, initializer=_init_worker) as pool:
        for i, res in enumerate(pool.imap_unordered(worker, tasks)):
            print(f"  completed task {i+1}/{len(tasks)} seed={res['seed']} d={res['distance']} "
                  f"replay_mismatch={res['replay']} elapsed={time.time()-t0:.1f}s", flush=True)
            results.append(res)
    results.sort(key=lambda r: (-r["distance"], r["seed"]))
    full_total = new_full_acc()
    obs_total = new_obs_acc()
    replay_total = {"episodes": 0, "replay_obs_mismatch_steps": 0,
                    "replay_pos_mismatch_steps": 0,
                    "replay_post_usable_mismatch_steps": 0,
                    "replay_target_state_mismatch_steps": 0}
    # local aggregation: per pipeline, per seed/distance/overall
    local_episodes = []
    for r in results:
        merge_full_grid(full_total, r["full_grid"])
        merge_obs(obs_total, r["obs"])
        for k in replay_total:
            replay_total[k] += int(r["replay"][k])
        local_episodes.extend(r["local_episodes"])
    # aggregate local metrics across episodes for each pipeline and grouping
    def agg_local(filter_fn):
        accs = {}
        for ep in local_episodes:
            if not filter_fn(ep):
                continue
            for pname, m in ep["local_metrics"].items():
                accs.setdefault(pname, {})
                merge_local(accs[pname], m)
        return {p: finalize_local(a) for p, a in accs.items()}

    per_seed = {}
    for s in sorted({ep["seed"] for ep in local_episodes}):
        per_seed[str(s)] = agg_local(lambda ep, s=s: ep["seed"] == s)
    per_distance = {}
    for d in (6, 3):
        per_distance[str(d)] = agg_local(lambda ep, d=d: ep["distance"] == d)
    local_overall = agg_local(lambda ep: True)
    # setup metadata/candidate definitions
    meta = {
        "phase": "Phase A/B/C frozen-state replay validation (pre-training)",
        "source_evidence": "original Stage 5 A_H1 deterministic evaluation raw trajectories "
                           "(results/stage5_eval_raw/A_H1/seed951001..951008, d6 & d3, C1..C8)",
        "seeds_original_stage5": [951001, 951002, 951003, 951004,
                                  951005, 951006, 951007, 951008],
        "distances": [6, 3],
        "episodes_replayed": len(local_episodes),
        "steps_replayed": len(local_episodes) * HORIZON,
        "state_stride_full_grid": STATE_STRIDE,
        "sampled_full_grid_states": full_total[PRIMARY_REPRESENTATION]["sampled_states"],
        "wall_seconds": time.time() - t0,
        "replay_validation": replay_total,
        "candidates": FULL_CANDIDATES,
        "local_candidates": LOCAL_CANDIDATES,
        "value_bin_labels": VALUE_BIN_LABELS,
        "primary_candidate": PRIMARY_REPRESENTATION,
        "range_matched_candidate": RANGE_MATCHED_REPRESENTATION,
        "sqrt_candidate": SQRT_REPRESENTATION,
        "original_normalizer": "original Stage 5 RunningNormalizer per-feature mean/std + clip [-10,10]",
    }
    out = {
        "meta": meta,
        "full_grid": full_total,
        "observability": obs_total,
        "local_overall": local_overall,
        "local_per_seed": per_seed,
        "local_per_distance": per_distance,
        "local_episodes": local_episodes,
    }
    dst = OUT / "raw" / "phase_abc_raw.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote {dst} ({dst.stat().st_size} bytes) in {time.time()-t0:.1f}s", flush=True)
    # concise console summary
    print("REPLAY:", replay_total)
    for c in FULL_CANDIDATES:
        m = full_total[c]
        nz = max(1, m["original_nonzero_values"])
        dist = max(1, m["distinct_original_nonzero_total"])
        print(f"CAND {c}: zero_loss={m['exact_zero_lost_values']}/{nz} "
              f"({m['exact_zero_lost_values']/nz:.6f}) "
              f"distinct_loss={m['distinct_lost_total']}/{dist} "
              f"({m['distinct_lost_total']/dist:.6f}) "
              f"sign_changed={m['sign_changed_surviving_values']} "
              f"spearman={m['spearman_full_sum']/max(1,m['spearman_full_n']):.5f}")
    print("OBS:", json.dumps(obs_total, indent=None))


if __name__ == "__main__":
    main()
