#!/usr/bin/env python3
"""Per-trajectory deterministic replay and in-memory substrate audit (read-only)."""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")

import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

HERE = Path(__file__).resolve().parent
RES = HERE.parents[4]
WORK = RES / "multi_agent/comprehensive_resolution"
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from reconstruct_substrate import reconstruct_cell, JP

FIELD_NAMES = [
    "activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
    "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
    "activationExposure", "flowExposure", "extentE",
]
SHORT = ["A", "M", "T", "D", "B", "E", "S", "mt", "st", "bu", "ae", "fe", "ee"]
AUDIT_THRESHOLDS = {
    "activation": 0.012, "memory": 0.03, "transport": 1e-12, "fieldDepth": 0.05,
    "baseline": 1e-12, "externalInput": 1e-12, "structuralResistance": 1e-12,
    "memoryTimerSeconds": 10.0, "stabilityTimerSeconds": 120.0, "burstEwma": 0.04,
    "activationExposure": 1e-12, "flowExposure": 1e-12, "extentE": 1e-12,
}
NEGLIGIBLE = 1e-12
DWELL = 400
W = H = 32
DT = 0.25
IMPULSE_MAG = 0.12
HARVEST_YIELD = 0.1
SCRAMBLE_PERM = (2, 0, 4, 1, 3)
MOVE = {2: (0, -1), 3: (0, 1), 4: (1, 0), 5: (-1, 0)}
HARVEST = 0
MAX_RECON_EXTRA_PER_STEP = 2
LOG_CANCEL_THRESHOLD = np.float32(1e-8 * 2.0 ** -53)

# populated in worker initializer
_G = {}


def _init_worker():
    """Import the untouched production backend once per worker process."""
    from preflight.common import init_production_backend
    init_production_backend()
    from accelerated_substrate import integrate_step_serial, pack_params
    from java_faithful_substrate import JParams
    from stage5.env_wrapper import sender_action
    _G["integrate_step_serial"] = integrate_step_serial
    _G["pack_params"] = pack_params
    _G["sender_action"] = sender_action
    _G["pv"] = pack_params(JParams())


def _sender_action(t, sender_pos, target, park):
    return int(_G["sender_action"](int(t), tuple(sender_pos), tuple(target), tuple(park)))


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _series_runs(vals: np.ndarray):
    """Return (max_zero_run, max_nonzero_run) on a 1-D timeline."""
    z = (vals == 0.0)
    mz = mnz = 0
    cz = cnz = 0
    for b in z:
        if b:
            cz += 1; cnz = 0
        else:
            cnz += 1; cz = 0
        if cz > mz: mz = cz
        if cnz > mnz: mnz = cnz
    return int(mz), int(mnz)



def _build_privileged_obs(target, pos):
    x, y = int(pos[0]), int(pos[1])
    tx, ty = int(target[0]), int(target[1])
    dist = abs(tx - x) + abs(ty - y)
    out = np.zeros(32, dtype=np.float32)
    out[0] = (tx - x) / 31.0
    out[1] = (ty - y) / 31.0
    out[2] = dist / 62.0
    out[3] = x / 31.0
    out[4] = y / 31.0
    out[5] = 1.0
    return out


def _apply_blind(obs):
    out = np.asarray(obs, dtype=np.float32).copy()
    for b in range(5):
        out[b * 6:b * 6 + 5] = 0.0
    return out


def _apply_scramble_full(obs):
    o = np.asarray(obs, dtype=np.float32).copy()
    blocks = o[:30].reshape(5, 6).copy()
    out_blocks = blocks.copy()
    for field in range(5):
        for b in range(5):
            out_blocks[b, field] = blocks[SCRAMBLE_PERM[b], field]
    out = o.copy()
    out[:30] = out_blocks.reshape(-1)
    return out


def _obs_layout(condition):
    if condition in ("PRIVILEGED", "PRIVILEGED_BASELINE", "PRIVILEGED_NO_RECOVERY"):
        return "privileged"
    if condition in ("B_H1", "SCALAR"):
        return "scalar_raw"
    if condition in ("C_H1", "C_H5", "BLIND"):
        return "utd_blind"
    if condition in ("E_H1", "SCRAMBLED"):
        return "utd_scrambled_full"
    if condition in ("A_H1", "A_H3", "A_H5", "F_H5", "UTD_RAW"):
        return "utd_raw"
    if condition == "SCRAMBLED_RANDOM":
        return "utd_scrambled_random"
    return "unknown"


def _new_mech_acc():
    return {
        "reconstructed_condition_cell_steps": 0,
        "mechanism_term_abs_sum": 0.0, "mechanism_term_abs_max": 0.0,
        "expected_sum": 0.0, "expected_max_abs": 0.0, "expected_abs_sum": 0.0,
        "actual_sum": 0.0, "actual_max_abs": 0.0, "actual_abs_sum": 0.0,
        "discrepancy_sum": 0.0, "discrepancy_abs_sum": 0.0, "discrepancy_max_abs": 0.0,
        "equation_residual_max_abs": 0.0,
        "first_occurrence": None,
    }


def _mech_add(acc, step, cell, mech_term, expected, actual, eq_resid, extra=None):
    n = acc["reconstructed_condition_cell_steps"] + 1
    acc["reconstructed_condition_cell_steps"] = n
    disc = float(actual - expected)
    aterm = abs(float(mech_term))
    acc["mechanism_term_abs_sum"] += aterm
    acc["mechanism_term_abs_max"] = max(acc["mechanism_term_abs_max"], aterm)
    acc["expected_sum"] += float(expected)
    acc["expected_abs_sum"] += abs(float(expected))
    acc["expected_max_abs"] = max(acc["expected_max_abs"], abs(float(expected)))
    acc["actual_sum"] += float(actual)
    acc["actual_abs_sum"] += abs(float(actual))
    acc["actual_max_abs"] = max(acc["actual_max_abs"], abs(float(actual)))
    acc["discrepancy_sum"] += disc
    acc["discrepancy_abs_sum"] += abs(disc)
    acc["discrepancy_max_abs"] = max(acc["discrepancy_max_abs"], abs(disc))
    acc["equation_residual_max_abs"] = max(acc["equation_residual_max_abs"], abs(float(eq_resid)))
    if acc["first_occurrence"] is None:
        rec = {
            "step": int(step), "cell": [int(cell[0]), int(cell[1])],
            "mechanism_term": float(mech_term), "expected_derivative": float(expected),
            "actual_post_minus_pre": float(actual), "discrepancy_actual_minus_expected": disc,
            "equation_residual": float(eq_resid),
        }
        if extra:
            rec.update(extra)
        acc["first_occurrence"] = rec


def _finalize_mech(acc):
    n = acc["reconstructed_condition_cell_steps"]
    if n == 0:
        return {
            "status": "condition_not_satisfied_in_reconstructed_cells",
            "reconstructed_condition_cell_steps": 0,
            "first_occurrence": None,
        }
    return {
        "status": "condition_satisfied_and_reconstructed",
        "reconstructed_condition_cell_steps": n,
        "mechanism_term_abs_mean": acc["mechanism_term_abs_sum"] / n,
        "mechanism_term_abs_max": acc["mechanism_term_abs_max"],
        "expected_derivative_mean": acc["expected_sum"] / n,
        "expected_abs_mean": acc["expected_abs_sum"] / n,
        "expected_max_abs": acc["expected_max_abs"],
        "actual_delta_mean": acc["actual_sum"] / n,
        "actual_abs_mean": acc["actual_abs_sum"] / n,
        "actual_max_abs": acc["actual_max_abs"],
        "discrepancy_mean": acc["discrepancy_sum"] / n,
        "discrepancy_abs_mean": acc["discrepancy_abs_sum"] / n,
        "discrepancy_max_abs": acc["discrepancy_max_abs"],
        "equation_residual_max_abs": acc["equation_residual_max_abs"],
        "first_occurrence": acc["first_occurrence"],
    }



def _build_receiver_obs(src, res, pos):
    """Rebuild the 32-dim receiver observation from replay state exactly as faithful_marl_env._obs_single/_block."""
    x, y = int(pos[0]), int(pos[1])
    out = np.zeros(32, dtype=np.float32)
    cells = ((x, y), (x, y - 1), (x, y + 1), (x - 1, y), (x + 1, y))
    for b, (cx, cy) in enumerate(cells):
        if 0 <= cx < W and 0 <= cy < H:
            base = b * 6
            out[base + 0] = np.float32(float(src[0, cx, cy]))  # activation
            out[base + 1] = np.float32(float(src[1, cx, cy]))  # memory
            out[base + 2] = np.float32(float(src[3, cx, cy]))  # fieldDepth
            out[base + 3] = np.float32(float(src[4, cx, cy]))  # baseline
            out[base + 4] = np.float32(float(src[6, cx, cy]))  # structuralResistance
            out[base + 5] = np.float32(float(res[cy, cx]) / 100.0)  # normalized resource
    out[30] = np.float32(x / 31.0)
    out[31] = np.float32(y / 31.0)
    return out


def process_group(task: Dict[str, Any]) -> List[Dict[str, Any]]:
    dataset = task["dataset"]
    condition = task["condition"]
    seed = task["seed"]
    results = []
    snap_cache = {}
    for item in task["items"]:
        cid = item["config_id"]; dist = int(item["distance"])
        snap_path = Path(item["snapshot_path"])
        skey = str(snap_path) + "|" + cid
        if skey not in snap_cache:
            data = np.load(snap_path)
            snap_cache[skey] = (data[f"{cid}_grid"].astype(np.float64).copy(),
                                data[f"{cid}_resource"].astype(np.float64).copy())
        init_grid, init_resource = snap_cache[skey]
        raw_path = Path(item["raw_path"])
        raw = np.load(raw_path)
        actions = raw["actions"].astype(np.int64)
        if "receiver_positions" in raw.files:
            raw_recv_pos = raw["receiver_positions"]
        elif "post_pos_receiver" in raw.files:
            raw_recv_pos = raw["post_pos_receiver"]
        else:
            raw_recv_pos = None
        raw_send_pos = raw["sender_positions"] if "sender_positions" in raw.files else None
        target = tuple(int(v) for v in item["target"])
        start = tuple(int(v) for v in item["start"])
        park = tuple(int(v) for v in item["park"])

        src = init_grid.copy()
        dst = np.empty_like(src)
        res = init_resource.copy()
        pos = [list(target), list(start)]  # sender, receiver
        imp = np.zeros((W, H), dtype=np.float64)
        ext = np.zeros((W, H), dtype=np.float64)
        pv = _G["pv"]
        step_integrate = _G["integrate_step_serial"]

        # ---- streaming accumulators ------------------------------------------------
        gstat = []
        gmin = [float(src[fi].min()) for fi in range(13)]
        gmax = [float(src[fi].max()) for fi in range(13)]
        gsum = [0.0] * 13
        gsumsq = [0.0] * 13
        gzero = [0] * 13
        gneg = [0] * 13
        gbelow = [0] * 13
        gnonfinite = [0] * 13
        gclamp = [0] * 13
        gtrans = [0] * 13
        ganynz = [np.zeros((W, H), dtype=bool) for _ in range(13)]
        gprevzero = []
        gzrun = []
        gnzrun = []
        gmaxzr = []
        gmaxnzr = []
        thresholds = [AUDIT_THRESHOLDS[n] for n in FIELD_NAMES]
        clamped = [True, True, False, True, True, False, True, False, False, False, False, False, False]
        upper = [4.0, 4.0, None, 4.0, 4.0, None, 1.0, None, None, None, None, None, None]
        for fi in range(13):
            arr = src[fi]
            zero = (arr == 0.0)
            gprevzero.append(zero.copy())
            gzrun.append(zero.astype(np.int32).copy())
            gnzrun.append((~zero).astype(np.int32).copy())
            gmaxzr.append(zero.astype(np.int32).copy())
            gmaxnzr.append((~zero).astype(np.int32).copy())
            ganynz[fi] |= (~zero)
            init_f = {
                "min": float(arr.min()), "max": float(arr.max()),
                "mean": float(arr.mean()), "sd": float(arr.std()),
            }
            gstat.append({"initial_grid": init_f, "initial_target": float(arr[target[0], target[1]])})

        target_pre = np.zeros((13, 800), dtype=np.float64)
        target_post = np.zeros((13, 800), dtype=np.float64)
        grid_mean_post = np.zeros((13, 800), dtype=np.float64)
        target_imp_mask = np.zeros(800, dtype=bool)
        receiver_pos_series = np.zeros((800, 2), dtype=np.int64)
        sender_pos_series = np.zeros((800, 2), dtype=np.int64)
        action_series = actions.copy()

        off_imp_count = 0
        off_imp_delta_sum = np.zeros(13, dtype=np.float64)
        off_imp_delta_abs_sum = np.zeros(13, dtype=np.float64)
        off_imp_delta_maxabs = np.zeros(13, dtype=np.float64)
        on_imp_count = 0
        on_imp_delta_sum = np.zeros(13, dtype=np.float64)
        on_imp_delta_abs_sum = np.zeros(13, dtype=np.float64)
        on_imp_delta_maxabs = np.zeros(13, dtype=np.float64)
        target_lag1_count = 0
        target_lag1_delta_sum = np.zeros(13, dtype=np.float64)
        target_lag1_delta_abs_max = np.zeros(13, dtype=np.float64)

        # reconstruction target + extra cells
        recon_max_resid = [0.0] * 13
        recon_steps_gt_tol = [0] * 13
        recon_nan = 0
        recon_extra_cells = 0
        recon_extra_max_resid = 0.0
        target_term_series = {k: np.zeros(800, dtype=np.float64) for k in [
            "dA", "activation_input_drive", "activation_transport_drive", "activation_dissipation",
            "dM", "memory_gate", "memory_timer_new", "memory_formation_term",
            "memory_formation_raw", "memory_saturation_term", "memory_forgetting_term",
            "memory_anti_diffusion_term", "memory_diffusion_term",
            "dD", "depth_ledger", "depth_growth_factor", "depth_decay", "depth_diffusion",
            "dB", "baseline_local_drive", "baseline_regional_pull", "baseline_decay",
            "dS", "stability_gate", "stability_timer_new", "stability_stable",
            "organization_build", "resistance_recenter", "impulse_loss", "rate_loss",
            "coherence_gate", "effective_external", "incoming", "actLap", "memLap", "depLap",
            "disorder", "organization", "extent_e_new", "activation_exposure_new",
            "flow_exposure_new", "burst_ewma_new"
        ]}

        mech = {
            "external_impulse_to_activation": _new_mech_acc(),
            "memory_gate_qualification": _new_mech_acc(),
            "memory_formation_drive": _new_mech_acc(),
            "stability_gate_qualification": _new_mech_acc(),
            "stability_structural_build": _new_mech_acc(),
            "depth_ledger_drive": _new_mech_acc(),
            "baseline_local_drive": _new_mech_acc(),
        }

        # activation events accumulators
        event_names = [
            "external_input_positive", "preA_ge_memoryFormationThreshold",
            "post_memoryTimer_ge_10", "post_memoryTimer_gt_10_gate_positive",
            "post_memoryTimer_ge_15_gate_full", "memory_timer_reset",
            "memory_formation_drive_positive",
            "stable_A_range", "stable_M_min", "stable_D_min", "stable_burst_lt_0p04",
            "stability_predicate_all", "post_stabilityTimer_ge_120",
            "post_stabilityTimer_gt_120_gate_positive", "post_stabilityTimer_ge_300_gate_full",
            "structural_organization_build_positive", "effective_external_blocked_by_S",
            "burst_ewma_ge_0p04", "transport_positive", "extent_positive",
        ]
        events = {k: {"cell_steps": 0, "steps_with_condition": 0,
                      "first_step": None, "first_cell": None, "last_step": None}
                  for k in event_names}

        # diagnostic maxima for blocking
        diag = {
            "max_preA": 0.0, "max_preM": 0.0, "max_preD": 0.0, "max_preB": 0.0,
            "min_preA": float("inf"), "max_new_burst": 0.0, "min_new_burst": float("inf"),
            "max_post_memoryTimer": 0.0, "max_post_stabilityTimer": 0.0,
            "max_memory_gate": 0.0, "max_stability_gate": 0.0,
            "max_S_on_external_cells": 0.0, "min_effective_external_factor": 1.0,
            "max_activation_exposure": 0.0, "max_flow_exposure": 0.0, "max_extentE": 0.0,
        }

        # raw log comparison accumulators
        raw_fields = {k: {"n": 0, "sum_abs": 0.0, "max_abs": 0.0, "exact_cast": 0,
                          "logged": False} for k in ["target_A", "target_M", "target_D",
                                                     "target_B", "target_S", "target_resource"]}
        for k in raw_fields:
            raw_fields[k]["logged"] = (k in raw.files) or ((k + "_post") in raw.files)
        pos_mismatch_receiver = 0
        pos_mismatch_sender = 0

        # observation float32 underflow counters (true nonzero -> float32 zero)
        obs_underflow = {n: 0 for n in ["activation", "memory", "fieldDepth", "baseline", "structuralResistance"]}
        obs_log_cancel = {n: 0 for n in obs_underflow}
        obs_nonzero = {n: 0 for n in obs_underflow}
        obs_indices = [0, 1, 3, 4, 6]
        obs_input_logged = "obs_input" in raw.files
        obs_raw_arr = raw["obs_input"] if obs_input_logged else None
        obs_layout = _obs_layout(condition)
        obs_width = int(obs_raw_arr.shape[1]) if (obs_input_logged and obs_raw_arr.ndim == 2) else None
        if not obs_input_logged:
            obs_replay_status = "not_logged"
        elif obs_layout == "scalar_raw":
            obs_replay_status = "not_applicable_scalar_P_field_observation_not_part_of_13_field_substrate_grid"
        elif obs_width != 32:
            obs_replay_status = f"not_checked_history_observation_width_{obs_width}_H_gt_1"
        else:
            obs_replay_status = "pending"
        obs_replay = {"layout": obs_layout, "logged_width": obs_width, "status": obs_replay_status,
                      "steps_checked": 0, "exact_vector_steps": 0, "max_abs_error": 0.0,
                      "sum_abs_error": 0.0, "element_count": 0, "elements_exact": 0,
                      "random_scramble_multiset_match_steps": 0,
                      "random_scramble_position_match_steps": 0}
        raw_pre_fields = {k: {"n": 0, "sum_abs": 0.0, "max_abs": 0.0, "exact_cast": 0,
                              "logged": (k + "_pre") in raw.files}
                          for k in ("target_A", "target_M", "target_D", "target_B", "target_S")}
        sender_actions_logged = "sender_actions" in raw.files
        sender_action_mismatches = 0
        pre_pos_recv_logged = "pre_pos_receiver" in raw.files
        post_pos_recv_logged = "post_pos_receiver" in raw.files
        pre_pos_send_logged = "pre_pos_sender" in raw.files
        post_pos_send_logged = "post_pos_sender" in raw.files
        pos_pre_recv_mismatch = pos_post_recv_mismatch = 0
        pos_pre_send_mismatch = pos_post_send_mismatch = 0

        for h in range(800):
            step_no = h + 1
            t = DWELL + h
            pre_src = src
            a_s, a_r = _sender_action(t, tuple(pos[0]), target, park), int(actions[h])
            if sender_actions_logged:
                if int(a_s) != int(raw["sender_actions"][h]):
                    sender_action_mismatches += 1
            if pre_pos_recv_logged:
                if pos[1][0] != int(raw["pre_pos_receiver"][h, 0]) or pos[1][1] != int(raw["pre_pos_receiver"][h, 1]):
                    pos_pre_recv_mismatch += 1
            if pre_pos_send_logged:
                if pos[0][0] != int(raw["pre_pos_sender"][h, 0]) or pos[0][1] != int(raw["pre_pos_sender"][h, 1]):
                    pos_pre_send_mismatch += 1
            if obs_input_logged and obs_width == 32 and obs_layout != "scalar_raw":
                if obs_layout == "privileged":
                    built_obs = _build_privileged_obs(target, pos[1])
                else:
                    built_obs = _build_receiver_obs(pre_src, res, pos[1])
                    if obs_layout == "utd_blind":
                        built_obs = _apply_blind(built_obs)
                    elif obs_layout == "utd_scrambled_full":
                        built_obs = _apply_scramble_full(built_obs)
                logged_obs = np.asarray(obs_raw_arr[h], dtype=np.float32)
                if obs_layout == "utd_scrambled_random":
                    # per-decision random block permutation: verify exact block multiset + position retention
                    b_blocks = np.sort(built_obs[:30].reshape(5, 6), axis=0)
                    l_blocks = np.sort(logged_obs[:30].reshape(5, 6), axis=0)
                    if np.array_equal(b_blocks, l_blocks):
                        obs_replay["random_scramble_multiset_match_steps"] += 1
                    if np.array_equal(built_obs[30:], logged_obs[30:]):
                        obs_replay["random_scramble_position_match_steps"] += 1
                    obs_replay["steps_checked"] += 1
                else:
                    adiff = np.abs(built_obs.astype(np.float64) - logged_obs.astype(np.float64))
                    ma = float(adiff.max()) if adiff.size else 0.0
                    obs_replay["steps_checked"] += 1
                    obs_replay["max_abs_error"] = max(obs_replay["max_abs_error"], ma)
                    obs_replay["sum_abs_error"] += float(adiff.sum())
                    obs_replay["element_count"] += int(adiff.size)
                    obs_replay["elements_exact"] += int(np.count_nonzero(built_obs == logged_obs))
                    if np.array_equal(built_obs, logged_obs):
                        obs_replay["exact_vector_steps"] += 1

            # movement (exact ma_env collision rule)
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
            if post_pos_recv_logged:
                if pos[1][0] != int(raw["post_pos_receiver"][h, 0]) or pos[1][1] != int(raw["post_pos_receiver"][h, 1]):
                    pos_post_recv_mismatch += 1
            if post_pos_send_logged:
                if pos[0][0] != int(raw["post_pos_sender"][h, 0]) or pos[0][1] != int(raw["post_pos_sender"][h, 1]):
                    pos_post_send_mismatch += 1
            imp.fill(0.0); ext.fill(0.0)
            harvest_cells = []
            for i, a in enumerate((a_s, a_r)):
                if a == HARVEST:
                    x, y = pos[i]
                    yv = min(HARVEST_YIELD, float(res[y, x]))
                    res[y, x] -= yv
                    imp[x, y] += IMPULSE_MAG
                    ext[x, y] += 1.0
                    harvest_cells.append((x, y))

            receiver_pos_series[h] = pos[1]
            sender_pos_series[h] = pos[0]

            # pre-state features and post-step integrand
            step_integrate(pre_src, dst, imp, ext, W, H, pv)
            src, dst = dst, src
            res = np.minimum(100.0, res + 0.02 / (1.0 + src[0].T + src[3].T))

            # raw/log comparisons
            post_arr = src
            for idx, k in enumerate(["target_A", "target_M", "target_D", "target_B", "target_S"]):
                fi = [0, 1, 3, 4, 6][idx]
                if k in raw.files:
                    rkey = k
                elif (k + "_post") in raw.files:
                    rkey = k + "_post"
                else:
                    rkey = None
                if rkey is not None:
                    truev = float(post_arr[fi, target[0], target[1]])
                    logged = float(raw[rkey][h])
                    err = abs(truev - logged)
                    rf = raw_fields[k]
                    rf["logged"] = True
                    rf["n"] += 1; rf["sum_abs"] += err; rf["max_abs"] = max(rf["max_abs"], err)
                    raw_dtype = raw[rkey].dtype
                    if raw_dtype == np.float32:
                        rf["exact_cast"] += int(np.float32(truev) == raw[rkey][h])
                    else:
                        rf["exact_cast"] += int(truev == float(raw[rkey][h]))
                if (k + "_pre") in raw.files:
                    truev_pre = float(pre_src[fi, target[0], target[1]])
                    logged_pre = float(raw[k + "_pre"][h])
                    err_pre = abs(truev_pre - logged_pre)
                    rpf = raw_pre_fields[k]
                    rpf["n"] += 1; rpf["sum_abs"] += err_pre; rpf["max_abs"] = max(rpf["max_abs"], err_pre)
                    pre_dtype = raw[k + "_pre"].dtype
                    if pre_dtype == np.float32:
                        rpf["exact_cast"] += int(np.float32(truev_pre) == raw[k + "_pre"][h])
                    else:
                        rpf["exact_cast"] += int(truev_pre == float(raw[k + "_pre"][h]))
            if "target_resource" in raw.files:
                truev = float(res[target[1], target[0]]); logged = float(raw["target_resource"][h])
                err = abs(truev - logged); rf = raw_fields["target_resource"]
                rf["n"] += 1; rf["sum_abs"] += err; rf["max_abs"] = max(rf["max_abs"], err)
                res_dtype = raw["target_resource"].dtype
                if res_dtype == np.float32:
                    rf["exact_cast"] += int(np.float32(truev) == raw["target_resource"][h])
                else:
                    rf["exact_cast"] += int(truev == float(raw["target_resource"][h]))
            if raw_recv_pos is not None:
                if (pos[1][0] != int(raw_recv_pos[h, 0])) or (pos[1][1] != int(raw_recv_pos[h, 1])):
                    pos_mismatch_receiver += 1
            if raw_send_pos is not None:
                if (pos[0][0] != int(raw_send_pos[h, 0])) or (pos[0][1] != int(raw_send_pos[h, 1])):
                    pos_mismatch_sender += 1

            # observation float32 underflow check on full grid
            for fi, n in zip(obs_indices, ["activation", "memory", "fieldDepth", "baseline", "structuralResistance"]):
                a = src[fi]
                nz = a != 0.0
                af = a.astype(np.float32)
                obs_nonzero[n] += int(np.count_nonzero(nz))
                obs_underflow[n] += int(np.count_nonzero(nz & (af == 0.0)))
                obs_log_cancel[n] += int(np.count_nonzero(nz & (af != 0.0) & (af <= LOG_CANCEL_THRESHOLD)))

            # target series
            target_pre[:, h] = pre_src[:, target[0], target[1]]
            target_post[:, h] = post_arr[:, target[0], target[1]]
            target_imp_mask[h] = (imp[target[0], target[1]] > 0.0)

            # impulse perturbation statistics
            on_delta = post_arr[:, target[0], target[1]] - pre_src[:, target[0], target[1]]
            if target_imp_mask[h]:
                on_imp_count += 1
                on_imp_delta_sum += on_delta
                on_imp_delta_abs_sum += np.abs(on_delta)
                on_imp_delta_maxabs = np.maximum(on_imp_delta_maxabs, np.abs(on_delta))
            # off-target impulse cells (deduplicate cell; each cell gets sum impulse and delta)
            if off_imp_count >= 0 and (imp > 0).any():
                for (cx, cy) in np.argwhere(imp > 0):
                    if (int(cx), int(cy)) == target:
                        continue
                    dlt = post_arr[:, int(cx), int(cy)] - pre_src[:, int(cx), int(cy)]
                    off_imp_count += 1
                    off_imp_delta_sum += dlt
                    off_imp_delta_abs_sum += np.abs(dlt)
                    off_imp_delta_maxabs = np.maximum(off_imp_delta_maxabs, np.abs(dlt))
            if h > 0 and target_imp_mask[h - 1]:
                lag_delta = post_arr[:, target[0], target[1]] - pre_src[:, target[0], target[1]]
                target_lag1_count += 1
                target_lag1_delta_sum += lag_delta
                target_lag1_delta_abs_max = np.maximum(target_lag1_delta_abs_max, np.abs(lag_delta))

            # ---- activation condition indicators (vectorized on grid) ----------------
            preA = pre_src[0]; preM = pre_src[1]; preD = pre_src[3]; preB = pre_src[4]
            preS = pre_src[6]; preMT = pre_src[7]; preST = pre_src[8]
            postA = post_arr[0]; postM = post_arr[1]; postD = post_arr[3]
            postS = post_arr[6]; postMT = post_arr[7]; postST = post_arr[8]
            newBurst = post_arr[9]
            ext_pos = imp > 0.0

            diag["max_preA"] = max(diag["max_preA"], float(preA.max()))
            diag["max_preM"] = max(diag["max_preM"], float(preM.max()))
            diag["max_preD"] = max(diag["max_preD"], float(preD.max()))
            diag["max_preB"] = max(diag["max_preB"], float(preB.max()))
            diag["min_preA"] = min(diag["min_preA"], float(preA.min()))
            diag["max_new_burst"] = max(diag["max_new_burst"], float(newBurst.max()))
            diag["min_new_burst"] = min(diag["min_new_burst"], float(newBurst.min()))
            diag["max_post_memoryTimer"] = max(diag["max_post_memoryTimer"], float(postMT.max()))
            diag["max_post_stabilityTimer"] = max(diag["max_post_stabilityTimer"], float(postST.max()))
            diag["max_activation_exposure"] = max(diag["max_activation_exposure"], float(post_arr[10].max()))
            diag["max_flow_exposure"] = max(diag["max_flow_exposure"], float(post_arr[11].max()))
            diag["max_extentE"] = max(diag["max_extentE"], float(post_arr[12].max()))

            conds = {}
            conds["external_input_positive"] = ext_pos
            conds["preA_ge_memoryFormationThreshold"] = preA >= 0.012
            conds["post_memoryTimer_ge_10"] = postMT >= 10.0
            conds["post_memoryTimer_gt_10_gate_positive"] = postMT > 10.0
            conds["post_memoryTimer_ge_15_gate_full"] = postMT >= 15.0
            conds["memory_timer_reset"] = (preA < 0.012) & (preMT > 0.0)
            mem_gate_mask = postMT > 10.0
            conds["memory_formation_drive_positive"] = (preA > 0.012) & mem_gate_mask & (preM < 2.0)
            sA = (preA >= 0.08) & (preA <= 1.0)
            sM = preM >= 0.03
            sD = preD >= 0.05
            sBu = newBurst < 0.04
            stable_mask = sA & sM & sD & sBu
            conds["stable_A_range"] = sA
            conds["stable_M_min"] = sM
            conds["stable_D_min"] = sD
            conds["stable_burst_lt_0p04"] = sBu
            conds["stability_predicate_all"] = stable_mask
            conds["post_stabilityTimer_ge_120"] = postST >= 120.0
            conds["post_stabilityTimer_gt_120_gate_positive"] = postST > 120.0
            conds["post_stabilityTimer_ge_300_gate_full"] = postST >= 300.0
            stab_gate_mask = postST > 120.0
            org_mask = min_positive = (preM > 0.0) & (preD > 0.0)
            conds["structural_organization_build_positive"] = (stab_gate_mask & org_mask & (preS < 1.0))
            blocked_mask = ext_pos & (preS > 0.0)
            conds["effective_external_blocked_by_S"] = blocked_mask
            conds["burst_ewma_ge_0p04"] = newBurst >= 0.04
            conds["transport_positive"] = post_arr[2] > 0.0
            conds["extent_positive"] = post_arr[12] > 0.0

            if ext_pos.any():
                diag["max_S_on_external_cells"] = max(diag["max_S_on_external_cells"], float(preS[ext_pos].max()))
                diag["min_effective_external_factor"] = min(
                    diag["min_effective_external_factor"], float((1.0 - 0.6 * preS[ext_pos]).min()))
            mg = np.clip((postMT - 10.0) / 5.0, 0.0, 1.0)
            mg = np.where(postMT >= 10.0, mg, 0.0)
            diag["max_memory_gate"] = max(diag["max_memory_gate"], float(mg.max()))
            diag["max_stability_gate"] = max(
                diag["max_stability_gate"],
                float(np.where(postST >= 120.0, np.clip((postST - 120.0) / 180.0, 0.0, 1.0), 0.0).max()))

            first_cond_cells = {}
            for name, mask in conds.items():
                cnt = int(np.count_nonzero(mask))
                if cnt:
                    ev = events[name]
                    ev["cell_steps"] += cnt
                    ev["steps_with_condition"] += 1
                    ev["last_step"] = step_no
                    if ev["first_step"] is None:
                        idx = np.argwhere(mask)[0]
                        ev["first_step"] = step_no
                        ev["first_cell"] = [int(idx[0]), int(idx[1])]
                        first_cond_cells[name] = (int(idx[0]), int(idx[1]))

            # ---- target reconstruction -----------------------------------------------
            pred, terms = reconstruct_cell(
                pre_src, W, H, target[0], target[1],
                float(imp[target[0], target[1]]), float(ext[target[0], target[1]]))
            # equation residual: predicted post vs actual backend post
            for fi, n in enumerate(FIELD_NAMES):
                resd = abs(float(pred[n]) - float(post_arr[fi, target[0], target[1]]))
                if not math.isfinite(resd):
                    recon_nan += 1
                if resd > recon_max_resid[fi]:
                    recon_max_resid[fi] = resd
                if resd > 1e-12:
                    recon_steps_gt_tol[fi] += 1
            eq_target_resid_by_field = {
                "activation": abs(float(pred["activation"]) - float(post_arr[0, target[0], target[1]])),
                "memory": abs(float(pred["memory"]) - float(post_arr[1, target[0], target[1]])),
                "fieldDepth": abs(float(pred["fieldDepth"]) - float(post_arr[3, target[0], target[1]])),
                "baseline": abs(float(pred["baseline"]) - float(post_arr[4, target[0], target[1]])),
                "structuralResistance": abs(float(pred["structuralResistance"]) - float(post_arr[6, target[0], target[1]])),
            }
            for key in target_term_series:
                if key == "stability_stable":
                    target_term_series[key][h] = 1.0 if terms.get("stability_stable_predicate") else 0.0
                else:
                    target_term_series[key][h] = float(terms.get(key, 0.0))

            # mech responses at target if condition true
            pre_t = pre_src[:, target[0], target[1]]
            post_t = post_arr[:, target[0], target[1]]
            if ext_pos[target[0], target[1]]:
                _mech_add(mech["external_impulse_to_activation"], step_no, target,
                          terms["activation_input_drive"], terms["dA"],
                          post_t[0] - pre_t[0], eq_target_resid_by_field["activation"],
                          {"condition": "externalInput>0 at target", "input_drive": terms["activation_input_drive"]})
            if (preA[target[0], target[1]] >= 0.012) and (postMT[target[0], target[1]] >= 10.0):
                _mech_add(mech["memory_gate_qualification"], step_no, target,
                          terms["memory_formation_term"], terms["dM"], post_t[1] - pre_t[1],
                          eq_target_resid_by_field["memory"],
                          {"condition": "preA>=0.012 and post memoryTimerSeconds>=10 at target",
                           "memory_gate": terms["memory_gate"], "memoryTimerSeconds": terms["memory_timer_new"]})
            if (preA[target[0], target[1]] > 0.012) and (postMT[target[0], target[1]] > 10.0) and (pre_t[1] < 2.0):
                _mech_add(mech["memory_formation_drive"], step_no, target,
                          terms["memory_saturation_term"], terms["dM"], post_t[1] - pre_t[1],
                          eq_target_resid_by_field["memory"],
                          {"condition": "preA>0.012, memoryGate>0, preM<2 at target",
                           "formation_term": terms["memory_formation_term"]})
            if postST[target[0], target[1]] > 120.0:
                _mech_add(mech["stability_gate_qualification"], step_no, target,
                          terms["organization_build"], terms["dS"], post_t[6] - pre_t[6],
                          eq_target_resid_by_field["structuralResistance"],
                          {"condition": "post stabilityTimerSeconds>120 at target",
                           "stability_gate": terms["stability_gate"]})
                if terms["organization_build"] > 0:
                    _mech_add(mech["stability_structural_build"], step_no, target,
                              terms["organization_build"], terms["dS"], post_t[6] - pre_t[6],
                              eq_target_resid_by_field["structuralResistance"],
                              {"condition": "stabilityGate>0 and organization_build>0 at target"})
            if terms["depth_ledger"] * terms["depth_growth_factor"] > 0.0:
                _mech_add(mech["depth_ledger_drive"], step_no, target,
                          terms["depth_ledger"] * terms["depth_growth_factor"], terms["dD"],
                          post_t[3] - pre_t[3], eq_target_resid_by_field["fieldDepth"],
                          {"condition": "depth_ledger*growth_factor>0 at target"})
            if terms["baseline_local_drive"] > 0.0:
                _mech_add(mech["baseline_local_drive"], step_no, target,
                          terms["baseline_local_drive"], terms["dB"], post_t[4] - pre_t[4],
                          eq_target_resid_by_field["baseline"],
                          {"condition": "baseline_local_drive>0 at target"})

            # ---- extra reconstructed condition cells (capped) ------------------------
            candidates = []
            if (imp > 0).any():
                for cx, cy in np.argwhere(imp > 0):
                    if (int(cx), int(cy)) != target:
                        candidates.append((int(cx), int(cy)))
            for key in ["post_stabilityTimer_gt_120_gate_positive",
                        "post_memoryTimer_gt_10_gate_positive",
                        "memory_formation_drive_positive"]:
                if key in first_cond_cells:
                    c = first_cond_cells[key]
                    if c != target:
                        candidates.append(c)
            for fi in (8, 7):
                if len(candidates) >= MAX_RECON_EXTRA_PER_STEP:
                    break
            # also add active gate cells if none
            if len(candidates) < MAX_RECON_EXTRA_PER_STEP:
                mask_extra = (postST > 120.0) | (postMT > 10.0)
                if mask_extra.any():
                    for cx, cy in np.argwhere(mask_extra)[:MAX_RECON_EXTRA_PER_STEP * 2]:
                        c = (int(cx), int(cy))
                        if c != target and c not in candidates:
                            candidates.append(c)
            seen = set()
            selected = []
            for c in candidates:
                if c in seen or c == target:
                    continue
                seen.add(c); selected.append(c)
                if len(selected) >= MAX_RECON_EXTRA_PER_STEP:
                    break
            for (cx, cy) in selected:
                pred_x, terms_x = reconstruct_cell(
                    pre_src, W, H, cx, cy, float(imp[cx, cy]), float(ext[cx, cy]))
                ex_max = 0.0
                for fi, n in enumerate(FIELD_NAMES):
                    rr = abs(float(pred_x[n]) - float(post_arr[fi, cx, cy]))
                    if not math.isfinite(rr):
                        recon_nan += 1
                    ex_max = max(ex_max, rr)
                    if fi in (0, 1, 3, 4, 6):
                        pass
                recon_extra_cells += 1
                recon_extra_max_resid = max(recon_extra_max_resid, ex_max)
                pv_t = pre_src[:, cx, cy]; po_t = post_arr[:, cx, cy]
                if imp[cx, cy] > 0:
                    _mech_add(mech["external_impulse_to_activation"], step_no, (cx, cy),
                              terms_x["activation_input_drive"], terms_x["dA"],
                              po_t[0] - pv_t[0],
                              abs(float(pred_x["activation"]) - float(po_t[0])),
                              {"condition": "externalInput>0 at reconstructed off-target/target cell",
                               "input_drive": terms_x["activation_input_drive"]})
                if (pre_src[0, cx, cy] >= 0.012) and (post_arr[7, cx, cy] >= 10.0):
                    _mech_add(mech["memory_gate_qualification"], step_no, (cx, cy),
                              terms_x["memory_formation_term"], terms_x["dM"],
                              po_t[1] - pv_t[1],
                              abs(float(pred_x["memory"]) - float(po_t[1])),
                              {"condition": "preA>=0.012 and post memoryTimerSeconds>=10",
                               "memory_gate": terms_x["memory_gate"]})
                if (pre_src[0, cx, cy] > 0.012) and (post_arr[7, cx, cy] > 10.0) and (pv_t[1] < 2.0):
                    _mech_add(mech["memory_formation_drive"], step_no, (cx, cy),
                              terms_x["memory_saturation_term"], terms_x["dM"],
                              po_t[1] - pv_t[1],
                              abs(float(pred_x["memory"]) - float(po_t[1])),
                              {"condition": "preA>0.012, memoryGate>0, preM<2",
                               "formation_term": terms_x["memory_formation_term"]})
                if post_arr[8, cx, cy] > 120.0:
                    _mech_add(mech["stability_gate_qualification"], step_no, (cx, cy),
                              terms_x["organization_build"], terms_x["dS"],
                              po_t[6] - pv_t[6],
                              abs(float(pred_x["structuralResistance"]) - float(po_t[6])),
                              {"condition": "post stabilityTimerSeconds>120"})
                    if terms_x["organization_build"] > 0:
                        _mech_add(mech["stability_structural_build"], step_no, (cx, cy),
                                  terms_x["organization_build"], terms_x["dS"],
                                  po_t[6] - pv_t[6],
                                  abs(float(pred_x["structuralResistance"]) - float(po_t[6])),
                                  {"condition": "stabilityGate>0 and organization_build>0"})
                if terms_x["depth_ledger"] * terms_x["depth_growth_factor"] > 0.0:
                    _mech_add(mech["depth_ledger_drive"], step_no, (cx, cy),
                              terms_x["depth_ledger"] * terms_x["depth_growth_factor"], terms_x["dD"],
                              po_t[3] - pv_t[3],
                              abs(float(pred_x["fieldDepth"]) - float(po_t[3])),
                              {"condition": "depth_ledger*growth_factor>0"})
                if terms_x["baseline_local_drive"] > 0.0:
                    _mech_add(mech["baseline_local_drive"], step_no, (cx, cy),
                              terms_x["baseline_local_drive"], terms_x["dB"],
                              po_t[4] - pv_t[4],
                              abs(float(pred_x["baseline"]) - float(po_t[4])),
                              {"condition": "baseline_local_drive>0"})

            # ---- grid streaming field statistics ------------------------------------
            for fi in range(13):
                arr = post_arr[fi]
                mi = float(arr.min()); ma = float(arr.max())
                if mi < gmin[fi]: gmin[fi] = mi
                if ma > gmax[fi]: gmax[fi] = ma
                gsum[fi] += float(arr.sum())
                gsumsq[fi] += float(np.square(arr).sum())
                gzero[fi] += int(np.count_nonzero(arr == 0.0))
                gneg[fi] += int(np.count_nonzero(np.abs(arr) < NEGLIGIBLE))
                gbelow[fi] += int(np.count_nonzero(arr < thresholds[fi]))
                gnonfinite[fi] += int(np.count_nonzero(~np.isfinite(arr)))
                if clamped[fi]:
                    gclamp[fi] += int(np.count_nonzero((arr <= 0.0) | (arr >= upper[fi])))
                grid_mean_post[fi, h] = float(arr.mean())
                zero = (arr == 0.0)
                gtrans[fi] += int(np.count_nonzero(zero != gprevzero[fi]))
                gprevzero[fi] = zero
                zrun = np.where(zero, gzrun[fi] + 1, 0)
                nzrun = np.where(zero, 0, gnzrun[fi] + 1)
                gzrun[fi] = zrun; gnzrun[fi] = nzrun
                np.maximum(gmaxzr[fi], zrun, out=gmaxzr[fi])
                np.maximum(gmaxnzr[fi], nzrun, out=gmaxnzr[fi])
                ganynz[fi] |= (~zero)

        # ---- finalize episode record ------------------------------------------------
        if obs_layout == "utd_scrambled_random" and obs_replay["steps_checked"] == 800:
            obs_replay["status"] = (
                "multiset_and_position_retained_all_steps"
                if obs_replay["random_scramble_multiset_match_steps"] == 800
                and obs_replay["random_scramble_position_match_steps"] == 800
                else "random_scramble_mismatch")
        elif obs_replay["status"] == "pending":
            obs_replay["status"] = (
                "verified_exact_all_steps" if obs_replay["steps_checked"] == 800
                and obs_replay["exact_vector_steps"] == 800
                else "mismatch")
        total_cells = 800 * W * H
        fields_out = {}
        for fi, name in enumerate(FIELD_NAMES):
            arr_n = total_cells
            mean = gsum[fi] / arr_n
            var = max(0.0, gsumsq[fi] / arr_n - mean * mean)
            tpost = target_post[fi]
            tpre = target_pre[fi]
            tseries = np.concatenate(([gstat[fi]["initial_target"]], tpost))
            tz, tnz = _series_runs(tseries)
            tzero_n = int(np.count_nonzero(tpost == 0.0))
            tneg_n = int(np.count_nonzero(np.abs(tpost) < NEGLIGIBLE))
            tbelow_n = int(np.count_nonzero(tpost < thresholds[fi]))
            fnz = int(np.count_nonzero(tpost != 0.0))
            first_nz = int(np.argmax(tpost != 0.0) + 1) if fnz else None
            tail_after = None
            if target_imp_mask.any():
                last_i = int(np.where(target_imp_mask)[0][-1])
                vals_after = tpost[last_i + 1:]
                v_at = float(tpost[last_i])
                if len(vals_after):
                    tail_after = {
                        "steps_after_last_target_impulse": int(len(vals_after)),
                        "value_at_last_target_impulse_post_step": v_at,
                        "final_target_value": float(tpost[-1]),
                        "net_change_after_last_impulse": float(tpost[-1] - v_at),
                        "min_after_last_impulse": float(vals_after.min()),
                        "max_after_last_impulse": float(vals_after.max()),
                        "max_drop_after_last_impulse": float(min(0.0, float(vals_after.min()) - v_at)),
                        "max_rise_after_last_impulse": float(max(0.0, float(vals_after.max()) - v_at)),
                    }
                else:
                    tail_after = {"steps_after_last_target_impulse": 0,
                                  "value_at_last_target_impulse_post_step": v_at,
                                  "notes": "last target impulse occurred on final step; no post-impulse observations"}
            # global tail after last receiver harvest action
            h_actions = np.where(action_series == HARVEST)[0]
            global_tail = None
            if len(h_actions):
                li = int(h_actions[-1])
                gm = grid_mean_post[fi]
                after = gm[li + 1:]
                global_tail = {
                    "last_harvest_step": li + 1,
                    "steps_after_last_harvest": int(len(after)),
                    "grid_mean_at_last_harvest_post": float(gm[li]),
                    "final_grid_mean": float(gm[-1]),
                    "net_grid_mean_change_after_last_harvest": float(gm[-1] - gm[li]),
                }
            clamp_hits_target = int(np.count_nonzero((tpost <= 0.0) | (tpost >= upper[fi]))) if clamped[fi] else None
            fields_out[name] = {
                "symbol": SHORT[fi],
                "audit_threshold": thresholds[fi],
                "initial_grid": gstat[fi]["initial_grid"],
                "initial_target": gstat[fi]["initial_target"],
                "grid": {
                    "min": float(gmin[fi]),
                    "max": float(gmax[fi]),
                    "mean": float(mean),
                    "sd": float(math.sqrt(var)),
                    "final_mean": float(grid_mean_post[fi, -1]),
                    "exact_zero_fraction": gzero[fi] / arr_n,
                    "negligible_fraction_lt_1e-12": gneg[fi] / arr_n,
                    "below_threshold_fraction": gbelow[fi] / arr_n,
                    "zero_transitions": int(gtrans[fi]),
                    "max_zero_run_steps": int(gmaxzr[fi].max()),
                    "max_nonzero_run_steps": int(gmaxnzr[fi].max()),
                    "ever_nonzero_cells": int(ganynz[fi].sum()),
                    "boundary_hits_fraction": (gclamp[fi] / arr_n) if clamped[fi] else None,
                    "nonfinite_count": int(gnonfinite[fi]),
                },
                "target": {
                    "initial": float(gstat[fi]["initial_target"]),
                    "final": float(tpost[-1]),
                    "min": float(tpost.min()), "max": float(tpost.max()),
                    "mean": float(tpost.mean()), "sd": float(tpost.std()),
                    "exact_zero_fraction": tzero_n / 800.0,
                    "negligible_fraction_lt_1e-12": tneg_n / 800.0,
                    "below_threshold_fraction": tbelow_n / 800.0,
                    "zero_transitions": int(np.count_nonzero((tpost[1:] == 0.0) != (tpost[:-1] == 0.0))) +
                                       int((tseries[1] == 0.0) != (tseries[0] == 0.0)),
                    "max_zero_run_steps": int(tz), "max_nonzero_run_steps": int(tnz),
                    "first_nonzero_step": first_nz,
                    "boundary_hits_fraction": (clamp_hits_target / 800.0) if clamped[fi] else None,
                    "nonfinite_count": int(np.count_nonzero(~np.isfinite(tpost))),
                },
                "perturbation": {
                    "target_impulse_steps": int(on_imp_count),
                    "target_impulse_mean_delta": float(on_imp_delta_sum[fi] / on_imp_count) if on_imp_count else None,
                    "target_impulse_mean_abs_delta": float(on_imp_delta_abs_sum[fi] / on_imp_count) if on_imp_count else None,
                    "target_impulse_max_abs_delta": float(on_imp_delta_maxabs[fi]) if on_imp_count else None,
                    "off_target_impulse_cell_steps": int(off_imp_count),
                    "off_target_impulse_mean_delta": float(off_imp_delta_sum[fi] / off_imp_count) if off_imp_count else None,
                    "off_target_impulse_mean_abs_delta": float(off_imp_delta_abs_sum[fi] / off_imp_count) if off_imp_count else None,
                    "off_target_impulse_max_abs_delta": float(off_imp_delta_maxabs[fi]) if off_imp_count else None,
                    "target_lag1_after_impulse_steps": int(target_lag1_count),
                    "target_lag1_mean_delta": float(target_lag1_delta_sum[fi] / target_lag1_count) if target_lag1_count else None,
                    "target_lag1_max_abs_delta": float(target_lag1_delta_abs_max[fi]) if target_lag1_count else None,
                    "post_last_target_impulse": tail_after,
                    "post_last_harvest_global": global_tail,
                },
            }
        record = {
            "dataset": dataset, "run_group": task.get("run_group", dataset),
            "evidence_tier": task.get("evidence_tier"),
            "condition": condition, "seed": int(seed),
            "config_id": cid, "distance": dist,
            "target": [int(target[0]), int(target[1])],
            "start": [int(start[0]), int(start[1])],
            "park": [int(park[0]), int(park[1])],
            "raw_file": item["raw_file_rel"],
            "raw_sha256": item.get("raw_sha256"),
            "snapshot_file": item["snapshot_rel"],
            "snapshot_key": cid,
            "steps_audited": 800,
            "timeline": "snapshot pre-horizon t=0 (global step 400 post-dwell) + 800 post-action steps (global 401..1200)",
            "actions": {
                "harvest_steps_receiver": int(np.count_nonzero(action_series == HARVEST)),
                "action_counts_receiver": {str(a): int(np.count_nonzero(action_series == a)) for a in range(6)},
                "target_impulse_steps": int(on_imp_count),
                "off_target_impulse_cell_steps": int(off_imp_count),
                "receiver_harvest_actions": int(np.count_nonzero(action_series == HARVEST)),
            },
            "fields": fields_out,
            "activation_events": events,
            "activation_diagnostics": diag,
            "activation_responses": {k: _finalize_mech(v) for k, v in mech.items()},
            "reconstruction": {
                "target_steps_reconstructed": 800,
                "target_max_abs_residual_by_field": {n: recon_max_resid[i] for i, n in enumerate(FIELD_NAMES)},
                "target_steps_residual_gt_1e-12_by_field": {n: recon_steps_gt_tol[i] for i, n in enumerate(FIELD_NAMES)},
                "extra_cells_reconstructed": int(recon_extra_cells),
                "extra_cells_max_abs_residual": float(recon_extra_max_resid),
                "nonfinite_reconstruction_values": int(recon_nan),
                "target_terms_summary": {
                    "max_memory_gate": float(target_term_series["memory_gate"].max()),
                    "max_memory_formation_term": float(np.abs(target_term_series["memory_formation_term"]).max()),
                    "max_stability_gate": float(target_term_series["stability_gate"].max()),
                    "max_organization_build": float(np.abs(target_term_series["organization_build"]).max()),
                    "max_coherence_gate": float(target_term_series["coherence_gate"].max()),
                    "max_effective_external": float(target_term_series["effective_external"].max()),
                    "min_effective_external_when_positive": float(
                        target_term_series["effective_external"][target_term_series["effective_external"] > 0].min())
                        if np.any(target_term_series["effective_external"] > 0) else None,
                    "max_resistance_recenter": float(np.abs(target_term_series["resistance_recenter"]).max()),
                    "max_impulse_loss": float(target_term_series["impulse_loss"].max()),
                    "max_rate_loss": float(target_term_series["rate_loss"].max()),
                },
            },
            "numerical_comparison": {
                "raw_target_fields": raw_fields,
                "raw_pre_target_fields": raw_pre_fields,
                "observation_replay": obs_replay,
                "sender_actions_logged": sender_actions_logged,
                "sender_action_mismatch_steps": int(sender_action_mismatches) if sender_actions_logged else None,
                "raw_position_logged": {
                    "pre_pos_receiver": pre_pos_recv_logged, "post_pos_receiver": post_pos_recv_logged,
                    "pre_pos_sender": pre_pos_send_logged, "post_pos_sender": post_pos_send_logged},
                "position_mismatch_steps_optional": {
                    "pre_pos_receiver": int(pos_pre_recv_mismatch) if pre_pos_recv_logged else None,
                    "post_pos_receiver": int(pos_post_recv_mismatch) if post_pos_recv_logged else None,
                    "pre_pos_sender": int(pos_pre_send_mismatch) if pre_pos_send_logged else None,
                    "post_pos_sender": int(pos_post_send_mismatch) if post_pos_send_logged else None,
                },
                "receiver_position_mismatch_steps": int(pos_mismatch_receiver),
                "sender_position_mismatch_steps": int(pos_mismatch_sender) if raw_send_pos is not None else None,
                "sender_positions_logged": raw_send_pos is not None,
                "observation_float32_underflow": {
                    n: {"true_nonzero_grid_values": int(obs_nonzero[n]),
                        "cast_to_zero_in_float32": int(obs_underflow[n]),
                        "fraction_true_nonzero_lost_to_zero": (obs_underflow[n] / obs_nonzero[n]) if obs_nonzero[n] else None,
                        "frozen_log_transform_cancellation_to_zero": int(obs_log_cancel[n]),
                        "fraction_true_nonzero_lost_to_zero_after_f32_then_log": (
                            (obs_underflow[n] + obs_log_cancel[n]) / obs_nonzero[n]) if obs_nonzero[n] else None,
                        "note": "Every observation arm casts raw obs to float32 before any transform; frozen log_transform then evaluates log10(1+|x|/1e-8)/8 in float64 and rounds to zero for float32 x <= 1.110223e-24."}
                    for n in obs_underflow
                },
            },
        }
        results.append(record)
    return results





