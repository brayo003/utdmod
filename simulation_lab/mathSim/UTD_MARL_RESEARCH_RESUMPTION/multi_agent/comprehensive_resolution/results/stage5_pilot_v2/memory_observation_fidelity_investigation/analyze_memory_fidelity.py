#!/usr/bin/env python3
"""Deterministic memory-observation fidelity analysis over frozen Stage 5 replay.

Read-only with respect to all protected evidence. Writes only inside this
investigation directory. Replays the frozen substrate from snapshots + logged
actions, and evaluates the actual observation/preprocessing pipelines from
source logic.
"""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import argparse
import gzip
import hashlib
import json
import math
import multiprocessing as mp
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

HERE = Path(__file__).resolve().parent
RES = HERE.parents[4]
WORK = RES / "multi_agent/comprehensive_resolution"
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

W = H = 32
DWELL = 400
HORIZON = 800
DT = 0.25
IMPULSE_MAG = 0.12
HARVEST_YIELD = 0.1
SCRAMBLE_PERM = (2, 0, 4, 1, 3)
MOVE = {2: (0, -1), 3: (0, 1), 4: (1, 0), 5: (-1, 0)}
HARVEST = 0
LOG_EPS = 1e-8
LOG_DIV = 8.0
LOG_CANCEL_THRESHOLD = np.float32(1e-8 * 2.0 ** -53)
# Exact analytic thresholds used only for in-memory candidate representation comparisons.
T_CANCEL_F64 = LOG_EPS * (2.0 ** -53)
F32_MIN_SUBNORMAL = 2.0 ** -149
F32_ROUND_TO_ZERO = 2.0 ** -150
X_STABLE_F32_OUT_ZERO = LOG_EPS * math.expm1(F32_ROUND_TO_ZERO * LOG_DIV * math.log(10.0))
COMPACT_LOG_FLOOR = 1e-130
COMPACT_LOG_DENOM = 130.0  # maps [1e-130, 1] to [1/130, 1]; zero maps to zero
D_FLOOR = 1e-12
STATE_STRIDE = 20
HIST_ORIG_BINS = np.array([
    -120, -90, -70, -53, -45, -40, -30, -24, -20, -15, -12, -9, -6, -3, -1, 0.5,
], dtype=np.float64)
HIST_T_BINS = np.array([
    -60, -30, -20, -15, -12, -9, -6, -3, -1, 0.0, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.2,
], dtype=np.float64)
G = {}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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


def _sender_action(t, sender_pos, target, park):
    return int(G["sender_action"](int(t), tuple(sender_pos), tuple(target), tuple(park)))


def build_tasks():
    tasks = []
    m4 = json.load(open(WORK / "manifests/stage4_execution_manifest.json"))
    cfgs = {c["id"]: c for c in m4["configurations"]}
    base = WORK / "results/stage5_eval_raw"
    for cond_dir in sorted(base.iterdir()):
        if not cond_dir.is_dir():
            continue
        condition = cond_dir.name
        for seed_dir in sorted(cond_dir.iterdir()):
            if not seed_dir.is_dir():
                continue
            seed = int(seed_dir.name.replace("seed", ""))
            items = []
            for rawp in sorted(seed_dir.glob("*.npz")):
                stem = rawp.stem
                dist_s, cid = stem.split("_")
                dist = int(dist_s[1:])
                cfg = cfgs[cid]
                snap = WORK / f"results/stage5_snapshots_d{dist}.npz"
                items.append({
                    "config_id": cid, "distance": dist,
                    "snapshot_path": str(snap),
                    "snapshot_rel": str(snap.relative_to(WORK)),
                    "raw_path": str(rawp),
                    "raw_file_rel": str(rawp.relative_to(WORK)),
                    "target": cfg["target"],
                    "start": cfg[f"start_distance_{dist}"],
                    "park": cfg["park"],
                })
            tasks.append({"dataset": "original_stage5_eval", "run_group": "original_stage5_eval",
                          "evidence_tier": "registered_original_stage5", "condition": condition,
                          "seed": seed, "items": items})
    meta = json.load(open(WORK / "results/stage5_pilot_v2/validation_snapshots_metadata.json"))["configs"]
    validation_roots = [
        ("results/stage5_pilot_v2/final_pilot3/eval_raw", "corrective_pilot_final_pilot3_validation",
         "corrective_pilot_final_pilot3_validation", "registered_corrective_pilot_final"),
        ("results/stage5_pilot_v2/recovery_incentive_isolation/eval_raw", "recovery_incentive_isolation",
         "recovery_incentive_isolation", "diagnostic_recovery_isolation"),
        ("results/stage5_pilot_v2/exploratory_48ep/eval_raw", "exploratory_48ep", "exploratory_48ep", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_48ep_v2/eval_raw", "exploratory_48ep_v2", "exploratory_48ep_v2", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_learning/eval_raw", "exploratory_learning", "exploratory_learning", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping/eval_raw", "exploratory_shaping", "exploratory_shaping", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_c01/eval_raw", "exploratory_shaping_c01", "exploratory_shaping_c01", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c0.1/eval_raw", "exploratory_shaping_strength_c0.1", "exploratory_shaping_strength_c0.1", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c0.25/eval_raw", "exploratory_shaping_strength_c0.25", "exploratory_shaping_strength_c0.25", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c0.5/eval_raw", "exploratory_shaping_strength_c0.5", "exploratory_shaping_strength_c0.5", "exploratory"),
        ("results/stage5_pilot_v2/exploratory_shaping_strength/c1.0/eval_raw", "exploratory_shaping_strength_c1.0", "exploratory_shaping_strength_c1.0", "exploratory"),
    ]
    for rel_root, dataset, run_group, tier in validation_roots:
        root = WORK / rel_root
        if not root.exists():
            continue
        for cond_dir in sorted(root.iterdir()):
            if not cond_dir.is_dir():
                continue
            condition = cond_dir.name
            for seed_dir in sorted(cond_dir.iterdir()):
                if not seed_dir.is_dir():
                    continue
                seed = int(seed_dir.name.replace("seed", ""))
                items = []
                for rawp in sorted(seed_dir.glob("*.npz")):
                    stem = rawp.stem
                    parts = stem.split("_")
                    dist = int(parts[1][1:])
                    cid = parts[2]
                    cfg = meta[cid]
                    snap = WORK / f"results/stage5_pilot_v2/validation_snapshots_d{dist}.npz"
                    items.append({
                        "config_id": cid, "distance": dist,
                        "snapshot_path": str(snap),
                        "snapshot_rel": str(snap.relative_to(WORK)),
                        "raw_path": str(rawp),
                        "raw_file_rel": str(rawp.relative_to(WORK)),
                        "target": cfg["target"],
                        "start": cfg[f"start_distance_{dist}"],
                        "park": cfg["park"],
                    })
                tasks.append({"dataset": dataset, "run_group": run_group,
                              "evidence_tier": tier, "condition": condition,
                              "seed": seed, "items": items})
    return tasks


def checkpoint_path(t):
    rg = t["run_group"]; cond = t["condition"]; seed = t["seed"]
    if rg == "original_stage5_eval":
        return WORK / "results/stage5_checkpoints" / cond / f"seed{seed}.pt"
    if rg == "corrective_pilot_final_pilot3_validation":
        return WORK / "results/stage5_pilot_v2/final_pilot3/checkpoints" / cond / f"seed{seed}.pt"
    if rg == "recovery_incentive_isolation":
        return WORK / "results/stage5_pilot_v2/recovery_incentive_isolation/runs" / cond / "checkpoints/PRIVILEGED" / f"seed{seed}.pt"
    if rg.startswith("exploratory_shaping_strength_"):
        tag = rg.split("_")[-1]
        root = WORK / "results/stage5_pilot_v2/exploratory_shaping_strength" / tag
    else:
        root = WORK / "results/stage5_pilot_v2" / rg
    return root / "checkpoints" / cond / f"seed{seed}.pt"


def load_pipeline_spec(t):
    rg = t["run_group"]; cond = t["condition"]
    if rg == "original_stage5_eval":
        H = 1 if cond in ("A_H1", "B_H1", "C_H1", "E_H1") else 5
        if cond == "A_H3":
            H = 3
        if cond in ("B_H1", "C_H1", "C_H5"):
            chan = "utd_blind" if cond.startswith("C") else "scalar_raw"
        elif cond == "E_H1":
            chan = "utd_scrambled_fixed"
        elif cond == "F_H5":
            chan = "utd_raw"
        else:
            chan = "utd_raw"
        return {
            "pipeline_family": "original_stage5_receiver_normalizer",
            "channel": chan, "preprocessing": "orig_norm", "H": H,
            "shuffle_history": cond == "F_H5",
            "full_obs_width": 32 * H,
        }
    ck_path = checkpoint_path(t)
    import torch
    ck = torch.load(ck_path, map_location="cpu", weights_only=False)
    chan = ck.get("channel")
    prep = ck.get("preprocessing")
    if rg == "recovery_incentive_isolation":
        chan = "privileged"; prep = "identity"
    if chan is None:
        chan = "utd_raw"; prep = "identity"
    if prep is None:
        prep = "identity"
    H = int(ck.get("obs_dim", 32)) // 32
    return {
        "pipeline_family": "corrective_pilot_v2" if rg != "recovery_incentive_isolation" else "recovery_privileged_control",
        "channel": chan, "preprocessing": prep, "H": H,
        "shuffle_history": False,
        "full_obs_width": int(ck.get("obs_dim", 32)),
    }


def load_normalizer_arrays(t):
    import torch
    ck = torch.load(checkpoint_path(t), map_location="cpu", weights_only=False)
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
    return mean, std, count


def frozen_log_np(x64):
    """Frozen T(x)=sign(x)*log10(1+|x|/1e-8)/8, evaluated in float64."""
    x = np.asarray(x64, dtype=np.float64)
    return np.sign(x) * np.log10(1.0 + np.abs(x) / LOG_EPS) / LOG_DIV


def frozen_log_on_obs_f32(x32):
    arr = np.asarray(x32, dtype=np.float32)
    out = np.sign(arr.astype(np.float64)) * np.log10(1.0 + np.abs(arr.astype(np.float64)) / LOG_EPS) / LOG_DIV
    return out.astype(np.float32)


def local_cells(pos):
    x, y = int(pos[0]), int(pos[1])
    return ((x, y), (x, y - 1), (x, y + 1), (x - 1, y), (x + 1, y))


def local_m_values_from_grid(src, pos):
    vals = np.zeros(5, dtype=np.float64)
    for b, (cx, cy) in enumerate(local_cells(pos)):
        if 0 <= cx < W and 0 <= cy < H:
            vals[b] = float(src[1, cx, cy])
    return vals


def local_a_values_from_grid(src, pos):
    vals = np.zeros(5, dtype=np.float64)
    for b, (cx, cy) in enumerate(local_cells(pos)):
        if 0 <= cx < W and 0 <= cy < H:
            vals[b] = float(src[0, cx, cy])
    return vals


def target_cell_block(pos, target):
    for b, (cx, cy) in enumerate(local_cells(pos)):
        if (cx, cy) == (int(target[0]), int(target[1])):
            return b
    return None


def spearman_rank_corr(a, b):
    if len(a) < 2:
        return float("nan")
    if np.all(a == a[0]) or np.all(b == b[0]):
        return float("nan")
    ra = np.argsort(np.argsort(a, kind="mergesort"), kind="mergesort").astype(np.float64)
    rb = np.argsort(np.argsort(b, kind="mergesort"), kind="mergesort").astype(np.float64)
    ra -= ra.mean(); rb -= rb.mean()
    den = math.sqrt(float(np.dot(ra, ra) * np.dot(rb, rb)))
    return float(np.dot(ra, rb) / den) if den > 0 else float("nan")


def _corr(a, b):
    a = np.asarray(a, dtype=np.float64); b = np.asarray(b, dtype=np.float64)
    if len(a) < 2 or np.all(a == a[0]) or np.all(b == b[0]):
        return None
    aa = a - a.mean(); bb = b - b.mean()
    den = math.sqrt(float(np.dot(aa, aa) * np.dot(bb, bb)))
    return float(np.dot(aa, bb) / den) if den > 0 else None


def _rankdata(x):
    """Average ranks with ties for 1-D array; avoids scipy dependency."""
    x = np.asarray(x, dtype=np.float64)
    order = np.argsort(x, kind="mergesort")
    xs = x[order]
    ranks = np.empty(len(x), dtype=np.float64)
    i = 0
    while i < len(x):
        j = i + 1
        while j < len(x) and xs[j] == xs[i]:
            j += 1
        ranks[order[i:j]] = 0.5 * (i + j - 1) + 1.0
        i = j
    return ranks


def _spearman(a, b):
    return _corr(_rankdata(a), _rankdata(b))


def _inverse_frozen_log(t):
    t = np.asarray(t, dtype=np.float64)
    out = np.zeros_like(t)
    nz = t != 0
    out[nz] = np.sign(t[nz]) * LOG_EPS * (np.power(10.0, np.abs(t[nz]) * LOG_DIV) - 1.0)
    return out


def process_task(task):
    dataset = task["dataset"]; rg = task["run_group"]; condition = task["condition"]; seed = task["seed"]
    spec = load_pipeline_spec(task)
    chan = spec["channel"]; prep = spec["preprocessing"]; Hst = int(spec["H"])
    mean_arr = std_arr = None
    if prep == "orig_norm":
        mean_arr, std_arr, norm_count = load_normalizer_arrays(task)
    else:
        norm_count = None

    # Determine memory-channel semantics and whether ordered spatial mapping exists.
    if chan in ("scalar_raw",):
        memory_channel_status = "absent_scalar_P_channel_has_no_UTD_memory"
        memory_ordered = False; memory_present = False
    elif chan == "privileged":
        memory_channel_status = "absent_privileged_target_relative_channel_has_no_UTD_memory"
        memory_ordered = False; memory_present = False
    elif chan == "utd_blind":
        memory_channel_status = "UTD_memory_channel_zeroed_by_design_blind_control"
        memory_ordered = False; memory_present = True  # original local memory exists but channel zeroed
    elif chan in ("utd_scrambled_fixed", "utd_scrambled_random"):
        memory_channel_status = "UTD_memory_values_present_but_spatial_block_mapping_permuted_by_design"
        memory_ordered = False; memory_present = True
    else:
        memory_channel_status = "UTD_memory_channel_present_ordered_local_5_cells"
        memory_ordered = True; memory_present = True
    if spec["shuffle_history"]:
        memory_ordered = False
        memory_channel_status = "UTD_memory_channel_present_but_history_frames_shuffled_by_design"

    task_episodes = []
    task_cell_nonzero = np.zeros((W, H), dtype=np.int64)
    task_cell_lost = np.zeros((W, H), dtype=np.int64)
    task_cell_orig_zero = np.zeros((W, H), dtype=np.int64)
    task_hist_orig = np.zeros(len(HIST_ORIG_BINS) + 1, dtype=np.int64)
    task_hist_orig_lost = np.zeros(len(HIST_ORIG_BINS) + 1, dtype=np.int64)
    task_hist_t = np.zeros(len(HIST_T_BINS) + 1, dtype=np.int64)
    task_loss_by_target_distance = np.zeros(63, dtype=np.int64)
    task_nonzero_by_target_distance = np.zeros(63, dtype=np.int64)
    task_global = {
        "steps_processed": 0, "total_cell_steps": 0,
        "original_zero": 0, "original_nonzero": 0,
        "cast_to_zero": 0, "log_cancel": 0,
        "transformed_nonzero": 0, "d_below_floor": 0, "e_survive": 0,
        "transformed_below_1e_20": 0, "transformed_below_1e_16": 0,
        "transformed_below_1e_12": 0, "transformed_below_1e_9": 0,
        "orig_min_nonzero": None, "orig_max": None,
        "t_min_nonzero": None, "t_max": None,
        "transform_smaller_count": 0, "transform_larger_count": 0,
        "sign_changed_surviving": 0,
        "cast_rounding_distinct_lost_sampled": 0,
        "output_collision_distinct_lost_sampled": 0,
        "sampled_steps": 0,
        # candidate representation exact per-cell counts
        "cand_frozen_log64_zero": 0,
        "cand_stable_f32out_f64in_zero": 0,
        "cand_stable_f32out_f32in_zero": 0,
        "cand_compact_f32_zero": 0,
        # candidate representation sampled distinct-value collision counts
        "cand_sampled_raw_f32_coll": 0,
        "cand_sampled_frozen_log32_coll": 0,
        "cand_sampled_frozen_log64_coll": 0,
        "cand_sampled_stable64_coll": 0,
        "cand_sampled_stable32_f64in_coll": 0,
        "cand_sampled_stable32_f64in_zero": 0,
        "cand_sampled_stable32_f32in_coll": 0,
        "cand_sampled_stable32_f32in_zero": 0,
        "cand_sampled_compact32_coll": 0,
        "cand_sampled_compact32_zero": 0,
        "cand_sampled_distinct_nonzero_total": 0,
    }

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
        raw = np.load(item["raw_path"])
        raw_file = raw
        actions = raw_file["actions"].astype(np.int64)
        target = tuple(int(v) for v in item["target"])
        start = tuple(int(v) for v in item["start"])
        park = tuple(int(v) for v in item["park"])
        src = init_grid.copy(); dst = np.empty_like(src)
        res = init_resource.copy()
        pos = [list(target), list(start)]
        imp = np.zeros((W, H), dtype=np.float64)
        ext = np.zeros((W, H), dtype=np.float64)
        pv = G["pv"]; step_integrate = G["integrate_step_serial"]
        obs_logged = "obs_input" in raw_file.files
        obs_arr = raw_file["obs_input"] if obs_logged else None
        target_grid_x = target[0]; target_grid_y = target[1]
        xx, yy = np.meshgrid(np.arange(W), np.arange(H), indexing="ij")
        target_dist_grid = (np.abs(xx - target_grid_x) + np.abs(yy - target_grid_y)).ravel()

        # raw memory feature extraction setup
        if obs_logged:
            width = int(obs_arr.shape[1])
            nframes = width // 32
            frames = np.asarray(obs_arr, dtype=np.float32).reshape(HORIZON, nframes, 32)
            raw_mem_blocks = np.stack([frames[:, :, b * 6 + 1] for b in range(5)], axis=2)  # (800, nframes, 5)
            raw_A_blocks = np.stack([frames[:, :, b * 6 + 0] for b in range(5)], axis=2)
        else:
            nframes = 0
            raw_mem_blocks = raw_A_blocks = None

        # per-episode streaming)
        ep_global = {k: (0 if isinstance(v, int) else v) for k, v in task_global.items()}
        ep_global["orig_min_nonzero"] = None
        ep_global["orig_max"] = None
        ep_global["t_min_nonzero"] = None
        ep_global["t_max"] = None
        ep_global["cast_rounding_distinct_lost_sampled"] = 0
        ep_global["output_collision_distinct_lost_sampled"] = 0
        ep_global["sampled_steps"] = 0

        # full-grid sampled spatial accumulators
        sp = {
            "sample_steps": 0,
            "spearman_full_sum": 0.0, "spearman_full_min": 1.0,
            "spearman_nonzero_sum": 0.0, "spearman_nonzero_min": 1.0,
            "sign_agree_sum": 0.0,
            "grad_agree_sum": 0.0, "grad_opposite_sum": 0.0, "grad_lost_tie_sum": 0.0,
            "grad_edges_sum": 0.0, "grad_corr_sum": 0.0, "grad_corr_n": 0,
            "contrast_orig_sum": 0.0, "contrast_t_sum": 0.0,
            "neighbor_abs_diff_orig_sum": 0.0, "neighbor_abs_diff_t_sum": 0.0,
            "neighbor_abs_diff_corr_sum": 0.0, "neighbor_abs_diff_corr_n": 0,
            "active003_orig_sum": 0, "active003_lost_sum": 0,
            "active01_orig_sum": 0, "active01_lost_sum": 0,
            "rec_rel_median_sum": 0.0, "rec_rel_p95_sum": 0.0, "rec_abs_max": 0.0,
            "rec_rel_n": 0,
            "cast_rounding_distinct_lost_sum": 0, "output_collision_distinct_lost_sum": 0,
        }

        # local observed/temporal arrays for current frame (ordered conditions)
        orig_local_M = np.zeros((HORIZON, 5), dtype=np.float64)
        orig_local_A = np.zeros((HORIZON, 5), dtype=np.float64)
        raw_obs_mem_current = np.zeros((HORIZON, 5), dtype=np.float32) if obs_logged else None
        final_obs_mem_current = np.zeros((HORIZON, 5), dtype=np.float32) if obs_logged else None
        final_obs_A_current = np.zeros((HORIZON, 5), dtype=np.float32) if obs_logged else None

        pre_usable_hist = np.zeros(HORIZON, dtype=bool)
        pre_at_target_hist = np.zeros(HORIZON, dtype=bool)
        pre_in_window_hist = np.zeros(HORIZON, dtype=bool)
        # target readiness counters
        tr = {
            "steps": 0,
            "target_usable_pre_steps": 0, "target_usable_post_steps": 0,
            "logged_post_usable_steps": int(np.count_nonzero(raw_file["target_usable"])) if "target_usable" in raw_file.files else None,
            "logged_pre_usable_steps": int(np.count_nonzero(raw_file["target_usable_pre"])) if "target_usable_pre" in raw_file.files else None,
            "target_usable_post_logged_mismatch": 0,
            "target_usable_pre_logged_mismatch": 0,
            "receiver_at_target_pre_steps": 0, "receiver_within_1_pre_steps": 0,
            "usable_pre_at_target": 0, "usable_pre_within_local_window": 0,
            "usable_pre_outside_local_window": 0,
            "target_in_window_usable_steps": 0, "target_in_window_unusable_steps": 0,
            "target_A_M_channel_available_steps": 0,
            "memory_only_rule_TP": 0, "memory_only_rule_FP": 0, "memory_only_rule_TN": 0, "memory_only_rule_FN": 0,
            "A_and_M_rule_TP": 0, "A_and_M_rule_FP": 0, "A_and_M_rule_TN": 0, "A_and_M_rule_FN": 0,
            "usable_steps_obs_M_zero": 0,
            "target_in_window_usable_obs_M_zero": 0,
            "normalizer_clipped_target_A_values": 0, "normalizer_clipped_target_M_values": 0,
        }

        # target distance / hist per-episode arrays
        ep_loss_dist = np.zeros(63, dtype=np.int64)
        ep_nonzero_dist = np.zeros(63, dtype=np.int64)
        ep_hist_orig = np.zeros(len(HIST_ORIG_BINS) + 1, dtype=np.int64)
        ep_hist_orig_lost = np.zeros(len(HIST_ORIG_BINS) + 1, dtype=np.int64)
        ep_hist_t = np.zeros(len(HIST_T_BINS) + 1, dtype=np.int64)

        # temporal change accumulator arrays for ordered/local channel
        temporal_blocks = np.zeros((5, HORIZON), dtype=np.float64) if memory_present and obs_logged else None
        final_blocks = np.zeros((5, HORIZON), dtype=np.float64) if memory_present and obs_logged else None
        orig_blocks = np.zeros((5, HORIZON), dtype=np.float64) if memory_present and obs_logged else None

        for h in range(HORIZON):
            step_no = h + 1
            t = DWELL + h
            pre_src = src
            # pre-step local original memory/activation for observation at this decision
            om = local_m_values_from_grid(pre_src, pos[1])
            oa = local_a_values_from_grid(pre_src, pos[1])
            orig_local_M[h] = om
            orig_local_A[h] = oa
            pre_target = pre_src[:, target[0], target[1]]
            pre_usable = bool(pre_target[0] < 0.01 and pre_target[1] > 0.1)
            pre_at_target = tuple(pos[1]) == target
            pre_dist = abs(int(pos[1][0]) - target[0]) + abs(int(pos[1][1]) - target[1])
            pre_in_window = pre_dist <= 1
            pre_usable_hist[h] = pre_usable
            pre_at_target_hist[h] = pre_at_target
            pre_in_window_hist[h] = pre_in_window
            if "target_usable_pre" in raw_file.files:
                if bool(raw_file["target_usable_pre"][h]) != pre_usable:
                    tr["target_usable_pre_logged_mismatch"] += 1
            tr["steps"] += 1
            if pre_usable: tr["target_usable_pre_steps"] += 1
            if pre_at_target: tr["receiver_at_target_pre_steps"] += 1
            if pre_in_window: tr["receiver_within_1_pre_steps"] += 1
            if pre_usable and pre_at_target: tr["usable_pre_at_target"] += 1
            if pre_usable and pre_in_window: tr["usable_pre_within_local_window"] += 1
            if pre_usable and not pre_in_window: tr["usable_pre_outside_local_window"] += 1
            if pre_in_window:
                if pre_usable: tr["target_in_window_usable_steps"] += 1
                else: tr["target_in_window_unusable_steps"] += 1

            # current observation features from logged obs_input (latest frame)
            if obs_logged:
                cur_frame = nframes - 1
                raw_m = raw_mem_blocks[h, cur_frame, :].copy()
                raw_a = raw_A_blocks[h, cur_frame, :].copy()
                raw_obs_mem_current[h] = raw_m
                if memory_present:
                    if prep == "orig_norm":
                        # exact original receiver normalization for latest-frame feature positions
                        feat_indices = [cur_frame * 32 + b * 6 + 1 for b in range(5)]
                        mean_v = mean_arr[feat_indices]; std_v = std_arr[feat_indices]
                        fm = np.clip((raw_m.astype(np.float32) - mean_v.astype(np.float32)) /
                                     std_v.astype(np.float32), -10.0, 10.0).astype(np.float32)
                        fa_idx = [cur_frame * 32 + b * 6 + 0 for b in range(5)]
                        fa = np.clip((raw_a.astype(np.float32) - mean_arr[fa_idx].astype(np.float32)) /
                                     std_arr[fa_idx].astype(np.float32), -10.0, 10.0).astype(np.float32)
                    elif prep == "identity":
                        fm = raw_m.copy(); fa = raw_a.copy()
                    elif prep == "log":
                        if chan == "scalar_raw":
                            fm = np.zeros(5, dtype=np.float32); fa = np.zeros(5, dtype=np.float32)
                        elif chan == "privileged":
                            fm = raw_m.copy(); fa = raw_a.copy()
                        else:
                            fm = frozen_log_on_obs_f32(raw_m)
                            fa = frozen_log_on_obs_f32(raw_a)
                    else:
                        fm = raw_m.copy(); fa = raw_a.copy()
                    final_obs_mem_current[h] = fm
                    final_obs_A_current[h] = fa
                    if temporal_blocks is not None:
                        orig_blocks[:, h] = om
                        final_blocks[:, h] = fm
                # target readiness classification for target-in-local-window / ordered UTD A,M channel
                if pre_in_window and memory_ordered and memory_present and prep in ("log", "orig_norm", "identity") and chan in ("utd_raw",):
                    b = target_cell_block(pos[1], target)
                    if b is not None and b < 5:
                        tr["target_A_M_channel_available_steps"] += 1
                        m_obs = float(final_obs_mem_current[h, b])
                        a_obs = float(final_obs_A_current[h, b])
                        if prep == "log":
                            m_thr = float(frozen_log_on_obs_f32(np.array([0.1], dtype=np.float32))[0])
                            a_thr = float(frozen_log_on_obs_f32(np.array([0.01], dtype=np.float32))[0])
                            m_rule = m_obs > m_thr
                            a_rule = a_obs < a_thr
                        elif prep == "orig_norm":
                            fi_m = cur_frame * 32 + b * 6 + 1
                            fi_a = cur_frame * 32 + b * 6 + 0
                            # reconstruct approximate pre-normalization raw value; clipping is counted.
                            if abs(m_obs) >= 10.0 - 1e-6: tr["normalizer_clipped_target_M_values"] += 1
                            if abs(a_obs) >= 10.0 - 1e-6: tr["normalizer_clipped_target_A_values"] += 1
                            m_rec = m_obs * float(std_arr[fi_m]) + float(mean_arr[fi_m])
                            a_rec = a_obs * float(std_arr[fi_a]) + float(mean_arr[fi_a])
                            m_rule = m_rec > 0.1
                            a_rule = a_rec < 0.01
                        else:
                            m_rule = m_obs > 0.1; a_rule = a_obs < 0.01
                        label = pre_usable
                        if m_rule and label: tr["memory_only_rule_TP"] += 1
                        elif m_rule and not label: tr["memory_only_rule_FP"] += 1
                        elif (not m_rule) and (not label): tr["memory_only_rule_TN"] += 1
                        else: tr["memory_only_rule_FN"] += 1
                        combined = bool(m_rule and a_rule)
                        if combined and label: tr["A_and_M_rule_TP"] += 1
                        elif combined and not label: tr["A_and_M_rule_FP"] += 1
                        elif (not combined) and (not label): tr["A_and_M_rule_TN"] += 1
                        else: tr["A_and_M_rule_FN"] += 1
                        if pre_usable and m_obs == 0.0:
                            tr["target_in_window_usable_obs_M_zero"] += 1
                if pre_usable and memory_present and prep == "log" and memory_ordered:
                    if np.all(final_obs_mem_current[h] == 0.0):
                        tr["usable_steps_obs_M_zero"] += 1

            # movement exact
            a_s = _sender_action(t, tuple(pos[0]), target, park)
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
            imp.fill(0.0); ext.fill(0.0)
            for i, a in enumerate((a_s, a_r)):
                if a == HARVEST:
                    x, y = pos[i]
                    yv = min(HARVEST_YIELD, float(res[y, x]))
                    res[y, x] -= yv
                    imp[x, y] += IMPULSE_MAG
                    ext[x, y] += 1.0
            step_integrate(pre_src, dst, imp, ext, W, H, pv)
            src, dst = dst, src
            res = np.minimum(100.0, res + 0.02 / (1.0 + src[0].T + src[3].T))

            # post-step stats / validation
            post_target = src[:, target[0], target[1]]
            post_usable = bool(post_target[0] < 0.01 and post_target[1] > 0.1)
            if post_usable: tr["target_usable_post_steps"] += 1
            if "target_usable" in raw_file.files:
                if bool(raw_file["target_usable"][h]) != post_usable:
                    tr["target_usable_post_logged_mismatch"] += 1

            # full-grid memory loss/categories for post-state
            m_grid = src[1]
            m_flat = m_grid.ravel()
            nz = m_flat != 0.0
            n_nonzero = int(np.count_nonzero(nz))
            n_zero = int(m_flat.size - n_nonzero)
            m32 = m_flat.astype(np.float32)
            cast_zero_mask = nz & (m32 == 0.0)
            n_cast_zero = int(np.count_nonzero(cast_zero_mask))
            nz32 = nz & ~cast_zero_mask
            t_full = np.zeros_like(m_flat, dtype=np.float32)
            t_vals = frozen_log_on_obs_f32(m32[nz32])
            t_full[nz32] = t_vals
            n_t_nonzero = int(np.count_nonzero(t_full != 0.0))
            n_log_cancel = int(np.count_nonzero(nz32 & (t_full == 0.0)))
            n_lost = n_cast_zero + n_log_cancel
            t_nonzero = t_full[t_full != 0.0].astype(np.float64)
            n_d_floor = int(np.count_nonzero(np.abs(t_nonzero) < D_FLOOR))
            n_e_survive = n_t_nonzero - n_d_floor
            lost_mask = nz & (t_full == 0.0)
            # Exact candidate-representation count diagnostics (cheap threshold masks; analytic identities
            # for the monotonic transforms; sampled distinct-value tests below use actual math).
            m_abs = np.abs(m_flat)
            cand_counts = [
                ("cand_frozen_log64_zero", int(np.count_nonzero(nz & (m_abs <= T_CANCEL_F64)))),
                ("cand_stable_f32out_f64in_zero", int(np.count_nonzero(nz & (m_abs <= X_STABLE_F32_OUT_ZERO)))),
                ("cand_stable_f32out_f32in_zero", int(n_cast_zero + np.count_nonzero(nz32 & (m32 <= np.float32(X_STABLE_F32_OUT_ZERO))))),
                ("cand_compact_f32_zero", int(np.count_nonzero(nz & (m_abs <= COMPACT_LOG_FLOOR)))),
            ]
            # accumulate counts
            for key, val in [("total_cell_steps", m_flat.size), ("original_zero", n_zero),
                             ("original_nonzero", n_nonzero), ("cast_to_zero", n_cast_zero),
                             ("log_cancel", n_log_cancel), ("transformed_nonzero", n_t_nonzero),
                             ("d_below_floor", n_d_floor), ("e_survive", n_e_survive)]:
                ep_global[key] += int(val); task_global[key] += int(val)
            for key, val in cand_counts:
                ep_global[key] += int(val); task_global[key] += int(val)
            ep_global["steps_processed"] += 1; task_global["steps_processed"] += 1
            for thr_key, thr in [("transformed_below_1e_20", 1e-20), ("transformed_below_1e_16", 1e-16),
                                 ("transformed_below_1e_12", 1e-12), ("transformed_below_1e_9", 1e-9)]:
                cnt = int(np.count_nonzero((t_full != 0.0) & (np.abs(t_full.astype(np.float64)) < thr)))
                ep_global[thr_key] += cnt; task_global[thr_key] += cnt
            if n_nonzero:
                omin = float(m_flat[nz].min()); omax = float(m_flat.max())
                ep_global["orig_min_nonzero"] = omin if ep_global["orig_min_nonzero"] is None else min(ep_global["orig_min_nonzero"], omin)
                ep_global["orig_max"] = omax if ep_global["orig_max"] is None else max(ep_global["orig_max"], omax)
                task_global["orig_min_nonzero"] = omin if task_global["orig_min_nonzero"] is None else min(task_global["orig_min_nonzero"], omin)
                task_global["orig_max"] = omax if task_global["orig_max"] is None else max(task_global["orig_max"], omax)
            if n_t_nonzero:
                tmin = float(t_nonzero.min()); tmax = float(t_nonzero.max())
                ep_global["t_min_nonzero"] = tmin if ep_global["t_min_nonzero"] is None else min(ep_global["t_min_nonzero"], tmin)
                ep_global["t_max"] = tmax if ep_global["t_max"] is None else max(ep_global["t_max"], tmax)
                task_global["t_min_nonzero"] = tmin if task_global["t_min_nonzero"] is None else min(task_global["t_min_nonzero"], tmin)
                task_global["t_max"] = tmax if task_global["t_max"] is None else max(task_global["t_max"], tmax)
                nz_t_idx = np.nonzero(t_full != 0.0)[0]
                m_at_t = m_flat[nz_t_idx]
                smaller = int(np.count_nonzero(np.abs(t_full[nz_t_idx].astype(np.float64)) < np.abs(m_at_t)))
                larger = int(np.count_nonzero(np.abs(t_full[nz_t_idx].astype(np.float64)) > np.abs(m_at_t)))
                ep_global["transform_smaller_count"] += smaller; ep_global["transform_larger_count"] += larger
                task_global["transform_smaller_count"] += smaller; task_global["transform_larger_count"] += larger
                # sign changed among surviving nonzero (sign of original vs transformed)
                sc = int(np.count_nonzero(np.sign(m_at_t) != np.sign(t_full[nz_t_idx])))
                ep_global["sign_changed_surviving"] += sc; task_global["sign_changed_surviving"] += sc

            # workspace maps
            ep_mask = nz.reshape(W, H); lost_grid = lost_mask.reshape(W, H)
            zero_grid = (~nz).reshape(W, H)
            task_cell_nonzero += ep_mask; task_cell_lost += lost_grid; task_cell_orig_zero += zero_grid
            dist_bins = target_dist_grid
            ep_nonzero_dist += np.bincount(dist_bins[nz], minlength=63)
            ep_loss_dist += np.bincount(dist_bins[lost_mask], minlength=63)
            task_nonzero_by_target_distance += np.bincount(dist_bins[nz], minlength=63)
            task_loss_by_target_distance += np.bincount(dist_bins[lost_mask], minlength=63)
            # value histograms (all steps; bincount; original log10 bins)
            if n_nonzero:
                logm = np.log10(m_flat[nz])
                bi = np.searchsorted(HIST_ORIG_BINS, logm, side="right")
                hc = np.bincount(bi, minlength=len(HIST_ORIG_BINS) + 1)
                ep_hist_orig += hc; task_hist_orig += hc
                if lost_mask.any():
                    logml = np.log10(m_flat[lost_mask])
                    bil = np.searchsorted(HIST_ORIG_BINS, logml, side="right")
                    hcl = np.bincount(bil, minlength=len(HIST_ORIG_BINS) + 1)
                    ep_hist_orig_lost += hcl; task_hist_orig_lost += hcl
            if n_t_nonzero:
                bt = np.searchsorted(HIST_T_BINS, t_nonzero, side="right")
                hct = np.bincount(bt, minlength=len(HIST_T_BINS) + 1)
                ep_hist_t += hct; task_hist_t += hct

            # sampled spatial/full-grid metrics
            if h % STATE_STRIDE == 0:
                sp["sample_steps"] += 1
                ep_global["sampled_steps"] += 1; task_global["sampled_steps"] += 1
                mr = _rankdata(m_flat); tr_rank = _rankdata(t_full.astype(np.float64))
                sp_full = _corr(mr, tr_rank)
                if sp_full is not None:
                    sp["spearman_full_sum"] += sp_full; sp["spearman_full_min"] = min(sp["spearman_full_min"], sp_full)
                nz_idx = np.nonzero(t_full != 0.0)[0]
                if len(nz_idx) >= 2:
                    sp_nz = _corr(_rankdata(m_flat[nz_idx]), _rankdata(t_full[nz_idx].astype(np.float64)))
                    if sp_nz is not None:
                        sp["spearman_nonzero_sum"] += sp_nz; sp["spearman_nonzero_min"] = min(sp["spearman_nonzero_min"], sp_nz)
                # sign agreement: positive original => transformed >0 (lost zeros counted as mismatch)
                sp["sign_agree_sum"] += float(np.count_nonzero(t_full > 0.0)) / float(n_nonzero) if n_nonzero else 1.0
                m2 = m_grid
                t2 = t_full.reshape(W, H)
                # cardinial neighbour gradients
                dx_o = np.diff(m2, axis=0); dy_o = np.diff(m2, axis=1)
                dx_t = np.diff(t2.astype(np.float64), axis=0); dy_t = np.diff(t2.astype(np.float64), axis=1)
                go = np.concatenate([dx_o.ravel(), dy_o.ravel()])
                gt = np.concatenate([dx_t.ravel(), dy_t.ravel()])
                sper = np.sign(go); sptr = np.sign(gt)
                nz_grad = sper != 0
                n_edges = go.size
                agree = int(np.count_nonzero(nz_grad & (sptr == sper)))
                opposite = int(np.count_nonzero(nz_grad & (sptr == -sper)))
                lost_tie = int(np.count_nonzero(nz_grad & (sptr == 0)))
                sp["grad_agree_sum"] += agree; sp["grad_opposite_sum"] += opposite
                sp["grad_lost_tie_sum"] += lost_tie; sp["grad_edges_sum"] += n_edges
                gcorr = _corr(go, gt)
                if gcorr is not None:
                    sp["grad_corr_sum"] += gcorr; sp["grad_corr_n"] += 1
                # spatial contrast and local differences
                sp["contrast_orig_sum"] += float(m2.max() - m2.min())
                sp["contrast_t_sum"] += float(t2.max() - t2.min())
                abs_o = np.concatenate([np.abs(dx_o).ravel(), np.abs(dy_o).ravel()])
                abs_t = np.concatenate([np.abs(dx_t).ravel(), np.abs(dy_t).ravel()])
                sp["neighbor_abs_diff_orig_sum"] += float(abs_o.mean())
                sp["neighbor_abs_diff_t_sum"] += float(abs_t.mean())
                ndcorr = _corr(abs_o, abs_t)
                if ndcorr is not None:
                    sp["neighbor_abs_diff_corr_sum"] += ndcorr; sp["neighbor_abs_diff_corr_n"] += 1
                for thr, key_o, key_l in [(0.03, "active003_orig_sum", "active003_lost_sum"),
                                          (0.1, "active01_orig_sum", "active01_lost_sum")]:
                    act = m_flat >= thr
                    sp[key_o] += int(np.count_nonzero(act))
                    sp[key_l] += int(np.count_nonzero(act & lost_mask))
                # reconstruction error for surviving/lost cells
                rec = _inverse_frozen_log(t_full.astype(np.float64))
                rel = np.zeros_like(m_flat, dtype=np.float64)
                rel[nz] = np.abs(rec[nz] - m_flat[nz]) / m_flat[nz]
                if n_nonzero:
                    sp["rec_rel_median_sum"] += float(np.median(rel[nz]))
                    sp["rec_rel_p95_sum"] += float(np.percentile(rel[nz], 95))
                    sp["rec_abs_max"] = max(sp["rec_abs_max"], float(np.max(np.abs(rec - m_flat))))
                    sp["rec_rel_n"] += 1
                # distinct-value collision diagnostics on sampled steps
                u_m = np.unique(m_flat[nz]) if n_nonzero else np.array([], dtype=np.float64)
                if len(u_m) >= 2:
                    u_m32 = u_m.astype(np.float32)
                    n_dist_cast = len(u_m) - len(np.unique(u_m32))
                    t_u = frozen_log_on_obs_f32(u_m32)
                    n_dist_out = len(np.unique(t_u[t_u != 0.0]))
                    # only count collisions among values that remain nonzero-after-output; lost already counted
                    n_out_coll = int(np.count_nonzero(t_u != 0.0)) - n_dist_out
                    sp["cast_rounding_distinct_lost_sum"] += max(0, int(n_dist_cast))
                    sp["output_collision_distinct_lost_sum"] += max(0, int(n_out_coll))
                    ep_global["cast_rounding_distinct_lost_sampled"] += max(0, int(n_dist_cast))
                    ep_global["output_collision_distinct_lost_sampled"] += max(0, int(n_out_coll))
                    task_global["cast_rounding_distinct_lost_sampled"] += max(0, int(n_dist_cast))
                    task_global["output_collision_distinct_lost_sampled"] += max(0, int(n_out_coll))
                    # Candidate distinct-value diagnostics on the same sampled unique values.
                    # Metric: number of distinct input nonzero values not represented as distinct
                    # nonzero output values (zero-mapped values and nonzero collisions both count).
                    n_dist = len(u_m)
                    def _distinct_loss(out_arr):
                        arr = np.asarray(out_arr)
                        out_nz = arr[arr != 0.0]
                        return max(0, int(n_dist - len(np.unique(out_nz))))
                    # raw float32 (input-cast identity)
                    raw32_loss_coll = _distinct_loss(u_m32)
                    # frozen log formula, float32 input -> float32 output (actual v2)
                    tf32_from32 = frozen_log_on_obs_f32(u_m32)
                    f32_coll = _distinct_loss(tf32_from32)
                    # frozen log formula, float64 in/out
                    tf64 = np.sign(u_m) * np.log10(1.0 + np.abs(u_m) / LOG_EPS) / LOG_DIV
                    f64_coll = _distinct_loss(tf64)
                    # stable log1p, float64 in/out
                    sf64 = np.sign(u_m) * np.log1p(np.abs(u_m) / LOG_EPS) / (LOG_DIV * math.log(10.0))
                    s64_coll = _distinct_loss(sf64)
                    # stable log1p, float64 input -> float32 output
                    sf32_from64 = sf64.astype(np.float32)
                    s32_64_zero = int(np.count_nonzero((u_m != 0.0) & (sf32_from64 == 0.0)))
                    s32_64_coll = _distinct_loss(sf32_from64)
                    # stable log1p, float32 input -> float32 output
                    sf32_from32 = (np.sign(u_m32.astype(np.float64)) *
                                   np.log1p(np.abs(u_m32.astype(np.float64)) / LOG_EPS) /
                                   (LOG_DIV * math.log(10.0))).astype(np.float32)
                    s32_32_zero = int(np.count_nonzero((u_m != 0.0) & (sf32_from32 == 0.0)))
                    s32_32_coll = _distinct_loss(sf32_from32)
                    # signed log10 compact float32 (corpus-range encoding; zero distinct)
                    cp64 = np.sign(u_m) * (np.log10(np.maximum(np.abs(u_m), COMPACT_LOG_FLOOR)) + COMPACT_LOG_DENOM) / COMPACT_LOG_DENOM
                    cp64[u_m == 0.0] = 0.0
                    cp32 = cp64.astype(np.float32)
                    cp32_zero = int(np.count_nonzero((u_m != 0.0) & (cp32 == 0.0)))
                    cp32_coll = _distinct_loss(cp32)
                    cand_sampled = [
                        ("cand_sampled_raw_f32_coll", int(raw32_loss_coll)),
                        ("cand_sampled_frozen_log32_coll", int(f32_coll)),
                        ("cand_sampled_frozen_log64_coll", int(f64_coll)),
                        ("cand_sampled_stable64_coll", int(s64_coll)),
                        ("cand_sampled_stable32_f64in_coll", int(s32_64_coll)),
                        ("cand_sampled_stable32_f64in_zero", int(s32_64_zero)),
                        ("cand_sampled_stable32_f32in_coll", int(s32_32_coll)),
                        ("cand_sampled_stable32_f32in_zero", int(s32_32_zero)),
                        ("cand_sampled_compact32_coll", int(cp32_coll)),
                        ("cand_sampled_compact32_zero", int(cp32_zero)),
                        ("cand_sampled_distinct_nonzero_total", int(n_dist)),
                    ]
                    for key, val in cand_sampled:
                        ep_global[key] += val; task_global[key] += val

        # resize temporal arrays from (5,HORIZON) already filled
        # compute local spatial + temporal metrics
        obs_metrics = {
            "memory_channel_status": memory_channel_status,
            "memory_present_in_channel": bool(memory_present),
            "ordered_spatial_mapping": bool(memory_ordered),
            "observed_frames_logged": int(nframes),
            "current_frame_index_used": int(nframes - 1) if nframes else None,
            "local_original_nonzero_values": int(np.count_nonzero(orig_local_M)),
            "local_original_f32_zero_values": int(np.count_nonzero((orig_local_M != 0.0) & (orig_local_M.astype(np.float32) == 0.0))),
        }
        if obs_logged and memory_present:
            # observed memory features all frames? current frame summary
            fm_all = final_obs_mem_current
            obs_metrics["current_frame_final_zero_values"] = int(np.count_nonzero(fm_all == 0.0))
            obs_metrics["current_frame_final_nonzero_values"] = int(np.count_nonzero(fm_all != 0.0))
            obs_metrics["current_frame_final_min"] = float(np.min(fm_all))
            obs_metrics["current_frame_final_max"] = float(np.max(fm_all))
            obs_metrics["current_frame_final_mean"] = float(np.mean(fm_all))
            if memory_ordered and prep != "identity":
                obs_metrics["current_frame_raw_f32_matches_original_local"] = bool(
                    np.array_equal(raw_obs_mem_current.astype(np.float64), orig_local_M.astype(np.float32).astype(np.float64)))
            else:
                obs_metrics["current_frame_raw_f32_matches_original_local"] = None
            if prep == "log":
                raw_nz = raw_obs_mem_current != 0.0
                obs_metrics["current_frame_log_cancellation_zero_values"] = int(np.count_nonzero(raw_nz & (fm_all == 0.0)))
                obs_metrics["current_frame_nonzero_before_log"] = int(np.count_nonzero(raw_nz))
                # reconstruction of original local M from final log
                rec = _inverse_frozen_log(fm_all.astype(np.float64))
                rel = np.zeros_like(orig_local_M, dtype=np.float64)
                nzoo = orig_local_M > 0.0
                rel[nzoo] = np.abs(rec[nzoo] - orig_local_M[nzoo]) / orig_local_M[nzoo]
                if np.any(nzoo):
                    obs_metrics["current_frame_reconstruction_rel_error_median"] = float(np.median(rel[nzoo]))
                    obs_metrics["current_frame_reconstruction_rel_error_p95"] = float(np.percentile(rel[nzoo], 95))
                    obs_metrics["current_frame_reconstruction_rel_error_max"] = float(np.max(rel[nzoo]))
            elif prep == "orig_norm":
                # baseline normalized value corresponding to raw zero per block feature
                cur = nframes - 1
                base_vals = []
                for b in range(5):
                    fi = cur * 32 + b * 6 + 1
                    base_vals.append(np.float32(np.clip((np.float32(0.0) - mean_arr[fi].astype(np.float32)) /
                                                        std_arr[fi].astype(np.float32), -10.0, 10.0)))
                base_vals = np.array(base_vals, dtype=np.float32)
                collapsed = fm_all == base_vals[None, :]
                obs_metrics["current_frame_normalizer_collapsed_to_raw_zero_baseline_values"] = int(np.count_nonzero(collapsed))
                if memory_ordered:
                    obs_metrics["current_frame_original_nonzero_collapsed_to_baseline"] = int(
                        np.count_nonzero((orig_local_M != 0.0) & collapsed))
                else:
                    obs_metrics["current_frame_original_nonzero_collapsed_to_baseline"] = None
            # local spatial metrics (valid only ordered mapping)
            spatial_summary = None
            if memory_ordered:
                sp_loc = {
                    "steps": HORIZON,
                    "spearman_5cell_sum": 0.0, "spearman_5cell_n": 0, "spearman_5cell_min": 1.0,
                    "pair_order_total": 0, "pair_order_agree": 0, "pair_order_opposite": 0, "pair_order_lost_tie": 0,
                    "self_neighbor_total": 0, "self_neighbor_agree": 0, "self_neighbor_opposite": 0, "self_neighbor_lost_tie": 0,
                    "contrast_orig_sum": 0.0, "contrast_final_sum": 0.0,
                    "contrast_corr": None, "absdiff_corr": None,
                }
                contrast_o = np.zeros(HORIZON); contrast_f = np.zeros(HORIZON)
                absdiff_o = np.zeros(HORIZON); absdiff_f = np.zeros(HORIZON)
                for h in range(HORIZON):
                    o5 = orig_local_M[h]; f5 = final_obs_mem_current[h].astype(np.float64)
                    sr = _spearman(o5, f5)
                    if sr is not None:
                        sp_loc["spearman_5cell_sum"] += sr; sp_loc["spearman_5cell_n"] += 1
                        sp_loc["spearman_5cell_min"] = min(sp_loc["spearman_5cell_min"], sr)
                    # pairwise ordering across 5 cells
                    for i in range(5):
                        for j in range(i + 1, 5):
                            do = np.sign(o5[i] - o5[j])
                            if do == 0: continue
                            sp_loc["pair_order_total"] += 1
                            df = np.sign(f5[i] - f5[j])
                            if df == do: sp_loc["pair_order_agree"] += 1
                            elif df == -do: sp_loc["pair_order_opposite"] += 1
                            else: sp_loc["pair_order_lost_tie"] += 1
                    # self vs neighbours
                    for b in range(1, 5):
                        do = np.sign(o5[b] - o5[0])
                        if do == 0: continue
                        sp_loc["self_neighbor_total"] += 1
                        df = np.sign(f5[b] - f5[0])
                        if df == do: sp_loc["self_neighbor_agree"] += 1
                        elif df == -do: sp_loc["self_neighbor_opposite"] += 1
                        else: sp_loc["self_neighbor_lost_tie"] += 1
                    contrast_o[h] = o5.max() - o5.min(); contrast_f[h] = f5.max() - f5.min()
                    absdiff_o[h] = np.mean(np.abs(o5[1:] - o5[0])); absdiff_f[h] = np.mean(np.abs(f5[1:] - f5[0]))
                sp_loc["contrast_orig_mean"] = float(contrast_o.mean())
                sp_loc["contrast_final_mean"] = float(contrast_f.mean())
                sp_loc["contrast_corr"] = _corr(contrast_o, contrast_f)
                sp_loc["absdiff_corr"] = _corr(absdiff_o, absdiff_f)
                spatial_summary = sp_loc
            obs_metrics["local_spatial_metrics"] = spatial_summary

            # temporal metrics
            temp_summary = {"status": "computed"}
            if memory_ordered:
                pearson_list = []; spearman_list = []; lag_o_list = []; lag_f_list = []
                n_orig_changes = n_agree = n_opposite = n_lost_tie = n_final_change_when_orig_same = 0
                active_total = active_observed = active_collapsed_baseline = 0
                for b in range(5):
                    o = orig_local_M[:, b]; f = final_obs_mem_current[:, b].astype(np.float64)
                    pc = _corr(o, f)
                    if pc is not None: pearson_list.append(pc)
                    sc = _spearman(o, f)
                    if sc is not None: spearman_list.append(sc)
                    lo = _corr(o[:-1], o[1:]); lf = _corr(f[:-1], f[1:])
                    if lo is not None: lag_o_list.append(lo)
                    if lf is not None: lag_f_list.append(lf)
                    do = np.diff(o); df = np.diff(f)
                    so = np.sign(do); sf = np.sign(df)
                    ch = so != 0
                    n_orig_changes += int(np.count_nonzero(ch))
                    n_agree += int(np.count_nonzero(ch & (sf == so)))
                    n_opposite += int(np.count_nonzero(ch & (sf == -so)))
                    n_lost_tie += int(np.count_nonzero(ch & (sf == 0)))
                    n_final_change_when_orig_same += int(np.count_nonzero((so == 0) & (sf != 0)))
                    act = o > 0.03
                    active_total += int(np.count_nonzero(act))
                    if prep == "log":
                        active_observed += int(np.count_nonzero(act & (f != 0.0)))
                    elif prep == "orig_norm":
                        # observed if not exactly baseline (computed below simpler: nonzero change from baseline)
                        cur = nframes - 1
                        fi = cur * 32 + b * 6 + 1
                        base = float(np.clip((np.float32(0.0) - mean_arr[fi].astype(np.float32)) /
                                             std_arr[fi].astype(np.float32), -10.0, 10.0))
                        active_observed += int(np.count_nonzero(act & (f != base)))
                        active_collapsed_baseline += int(np.count_nonzero(act & (f == base)))
                    else:
                        active_observed += int(np.count_nonzero(act))
                temp_summary = {
                    "status": "computed_ordered_local_cells",
                    "field": "UTD memory",
                    "pearson_mean": float(np.mean(pearson_list)) if pearson_list else None,
                    "pearson_min": float(np.min(pearson_list)) if pearson_list else None,
                    "spearman_mean": float(np.mean(spearman_list)) if spearman_list else None,
                    "spearman_min": float(np.min(spearman_list)) if spearman_list else None,
                    "first_difference_original_changes": n_orig_changes,
                    "first_difference_sign_agree": n_agree,
                    "first_difference_sign_opposite": n_opposite,
                    "first_difference_lost_to_tie": n_lost_tie,
                    "first_difference_change_detected_fraction": (n_agree + n_opposite) / n_orig_changes if n_orig_changes else None,
                    "first_difference_final_change_when_original_unchanged": n_final_change_when_orig_same,
                    "lag1_autocorr_original_mean": float(np.mean(lag_o_list)) if lag_o_list else None,
                    "lag1_autocorr_final_mean": float(np.mean(lag_f_list)) if lag_f_list else None,
                    "lag1_autocorr_original_max": float(np.max(lag_o_list)) if lag_o_list else None,
                    "lag1_autocorr_final_max": float(np.max(lag_f_list)) if lag_f_list else None,
                    "active_gt_0.03_original_values": active_total,
                    "active_gt_0.03_observed_non_baseline": active_observed,
                    "active_gt_0.03_collapsed_to_baseline": active_collapsed_baseline,
                }
            else:
                # shuffled/permuted channel: permutation-invariant block-mean temporal signal
                if memory_ordered is False and chan in ("utd_scrambled_fixed", "utd_scrambled_random"):
                    omean = orig_local_M.mean(axis=1)
                    fmean = final_obs_mem_current.astype(np.float64).mean(axis=1)
                    so = np.sign(np.diff(omean)); sf = np.sign(np.diff(fmean))
                    ch = so != 0
                    temp_summary = {
                        "status": "only_block_mean_temporal_signal_measured_spatial_correspondence_permuted_by_design",
                        "pearson_mean": _corr(omean, fmean),
                        "spearman_mean": _spearman(omean, fmean),
                        "first_difference_original_changes": int(np.count_nonzero(ch)),
                        "first_difference_sign_agree": int(np.count_nonzero(ch & (sf == so))),
                        "first_difference_sign_opposite": int(np.count_nonzero(ch & (sf == -so))),
                        "first_difference_lost_to_tie": int(np.count_nonzero(ch & (sf == 0))),
                        "first_difference_change_detected_fraction": float(np.count_nonzero(ch & (sf == so)) / np.count_nonzero(ch)) if np.count_nonzero(ch) else None,
                        "first_difference_final_change_when_original_unchanged": int(np.count_nonzero((so == 0) & (sf != 0))),
                    }
                else:
                    temp_summary = {
                        "status": "temporal_order_not_defined_by_condition_design",
                        "reason": memory_channel_status,
                    }
            obs_metrics["temporal_metrics"] = temp_summary
        else:
            obs_metrics["local_spatial_metrics"] = None
            obs_metrics["temporal_metrics"] = {
                "status": "not_applicable_channel_has_no_ordered_UTD_memory",
                "reason": memory_channel_status,
            }

        # PRIVILEGED mixed-label observation test (using actual logged obs_input keys)
        privileged_mixed = None
        if obs_logged and chan == "privileged":
            key_stats = {}
            for h in range(HORIZON):
                key = tuple(np.asarray(obs_arr[h, :6], dtype=np.float32).tobytes())
                st = key_stats.setdefault(key, {"n": 0, "usable": 0, "unusable": 0,
                                               "usable_at_target": 0, "usable_in_window": 0})
                st["n"] += 1
                if pre_usable_hist[h]:
                    st["usable"] += 1
                    if pre_at_target_hist[h]:
                        st["usable_at_target"] += 1
                    if pre_in_window_hist[h]:
                        st["usable_in_window"] += 1
                else:
                    st["unusable"] += 1
            mixed_keys = [s for s in key_stats.values() if s["usable"] > 0 and s["unusable"] > 0]
            privileged_mixed = {
                "test": "identical_logged_PRIVILEGED_observation_distinct_pre_target_readiness_labels",
                "note": "PRIVILEGED observation contains receiver-relative target dx,dy,distance,receiver x,y,constant; no target A/M eligibility state.",
                "steps": HORIZON,
                "distinct_observation_keys": len(key_stats),
                "mixed_label_keys": len(mixed_keys),
                "mixed_label_steps": int(sum(s["n"] for s in mixed_keys)),
                "mixed_label_usable_steps": int(sum(s["usable"] for s in mixed_keys)),
                "mixed_label_unusable_steps": int(sum(s["unusable"] for s in mixed_keys)),
                "mixed_label_steps_at_target": int(sum(s["usable_at_target"] + s["unusable"] for s in mixed_keys
                                                      if s["usable_at_target"] > 0)),
                "any_usable_state_distinguishable_from_unusable_by_PRIVILEGED_obs_only": len(mixed_keys) == 0,
            }

        # target readiness summary + post-validation
        tr_out = dict(tr)
        if privileged_mixed is not None:
            tr_out["privileged_mixed_label_observation_test"] = privileged_mixed

        ep_record = {
            "dataset": dataset, "run_group": rg, "evidence_tier": task.get("evidence_tier"),
            "condition": condition, "seed": int(seed), "config_id": cid, "distance": dist,
            "target": [int(target[0]), int(target[1])], "start": [int(start[0]), int(start[1])],
            "park": [int(park[0]), int(park[1])],
            "raw_file": item["raw_file_rel"], "raw_sha256": sha256(Path(item["raw_path"])),
            "snapshot_file": item["snapshot_rel"],
            "pipeline": {
                "pipeline_family": spec["pipeline_family"], "channel": chan,
                "preprocessing": prep, "H": Hst, "obs_width": int(spec["full_obs_width"]),
                "normalizer_count": norm_count, "shuffle_history": bool(spec["shuffle_history"]),
            },
            "full_grid_memory_loss": {
                "total_cell_steps": int(ep_global["total_cell_steps"]),
                "A_exact_zero_original": int(ep_global["original_zero"]),
                "original_nonzero": int(ep_global["original_nonzero"]),
                "B_float32_cast_to_zero": int(ep_global["cast_to_zero"]),
                "C_log_transform_cancellation_to_zero": int(ep_global["log_cancel"]),
                "transformed_nonzero": int(ep_global["transformed_nonzero"]),
                "D_nonzero_below_1e-12_resolution_floor": int(ep_global["d_below_floor"]),
                "E_nonzero_at_or_above_1e-12": int(ep_global["e_survive"]),
                "lost_to_exact_zero_total": int(ep_global["cast_to_zero"] + ep_global["log_cancel"]),
                "lost_to_exact_zero_fraction_of_original_nonzero": (
                    (ep_global["cast_to_zero"] + ep_global["log_cancel"]) / ep_global["original_nonzero"]
                    if ep_global["original_nonzero"] else None),
                "transformed_below_1e-20": int(ep_global["transformed_below_1e_20"]),
                "transformed_below_1e-16": int(ep_global["transformed_below_1e_16"]),
                "transformed_below_1e-12": int(ep_global["transformed_below_1e_12"]),
                "transformed_below_1e-9": int(ep_global["transformed_below_1e_9"]),
                "orig_min_nonzero": ep_global["orig_min_nonzero"], "orig_max": ep_global["orig_max"],
                "transformed_min_nonzero": ep_global["t_min_nonzero"], "transformed_max": ep_global["t_max"],
                "transform_magnitude_smaller_than_original": int(ep_global["transform_smaller_count"]),
                "transform_magnitude_larger_than_original": int(ep_global["transform_larger_count"]),
                "sign_changed_among_surviving_nonzero": int(ep_global["sign_changed_surviving"]),
                "sampled_steps": int(ep_global["sampled_steps"]),
                "sampled_cast_rounding_distinct_values_lost": int(ep_global["cast_rounding_distinct_lost_sampled"]),
                "sampled_output_collision_distinct_values_lost": int(ep_global["output_collision_distinct_lost_sampled"]),
                "hist_original_log10": [int(x) for x in ep_hist_orig],
                "hist_original_lost_log10": [int(x) for x in ep_hist_orig_lost],
                "hist_transformed": [int(x) for x in ep_hist_t],
                "loss_by_target_distance_manhattan": [int(x) for x in ep_loss_dist],
                "nonzero_by_target_distance_manhattan": [int(x) for x in ep_nonzero_dist],
            },
            "full_grid_sampled_spatial": {
                "sample_stride": STATE_STRIDE, "sample_steps": int(sp["sample_steps"]),
                "spearman_rank_full_mean": sp["spearman_full_sum"] / sp["sample_steps"] if sp["sample_steps"] else None,
                "spearman_rank_full_min": sp["spearman_full_min"],
                "spearman_rank_nonzero_mean": sp["spearman_nonzero_sum"] / sp["sample_steps"] if sp["sample_steps"] else None,
                "spearman_rank_nonzero_min": sp["spearman_nonzero_min"],
                "sign_agreement_fraction_mean": sp["sign_agree_sum"] / sp["sample_steps"] if sp["sample_steps"] else None,
                "gradient_direction_agreement_fraction": sp["grad_agree_sum"] / sp["grad_edges_sum"] if sp["grad_edges_sum"] else None,
                "gradient_opposite_fraction": sp["grad_opposite_sum"] / sp["grad_edges_sum"] if sp["grad_edges_sum"] else None,
                "gradient_lost_to_tie_fraction": sp["grad_lost_tie_sum"] / sp["grad_edges_sum"] if sp["grad_edges_sum"] else None,
                "gradient_magnitude_corr_mean": sp["grad_corr_sum"] / sp["grad_corr_n"] if sp["grad_corr_n"] else None,
                "contrast_orig_mean": sp["contrast_orig_sum"] / sp["sample_steps"] if sp["sample_steps"] else None,
                "contrast_transformed_mean": sp["contrast_t_sum"] / sp["sample_steps"] if sp["sample_steps"] else None,
                "neighbor_abs_diff_orig_mean": sp["neighbor_abs_diff_orig_sum"] / sp["sample_steps"] if sp["sample_steps"] else None,
                "neighbor_abs_diff_transformed_mean": sp["neighbor_abs_diff_t_sum"] / sp["sample_steps"] if sp["sample_steps"] else None,
                "neighbor_abs_diff_corr_mean": sp["neighbor_abs_diff_corr_sum"] / sp["neighbor_abs_diff_corr_n"] if sp["neighbor_abs_diff_corr_n"] else None,
                "active_ge_0.03_original": int(sp["active003_orig_sum"]),
                "active_ge_0.03_lost_to_zero": int(sp["active003_lost_sum"]),
                "active_ge_0.1_original": int(sp["active01_orig_sum"]),
                "active_ge_0.1_lost_to_zero": int(sp["active01_lost_sum"]),
                "reconstruction_rel_error_median_mean": sp["rec_rel_median_sum"] / sp["rec_rel_n"] if sp["rec_rel_n"] else None,
                "reconstruction_rel_error_p95_mean": sp["rec_rel_p95_sum"] / sp["rec_rel_n"] if sp["rec_rel_n"] else None,
                "reconstruction_max_abs_error": sp["rec_abs_max"],
                "sampled_cast_rounding_distinct_values_lost": int(sp["cast_rounding_distinct_lost_sum"]),
                "sampled_output_collision_distinct_values_lost": int(sp["output_collision_distinct_lost_sum"]),
            },
            "candidate_representation_comparison": {
                "scope": "in-memory diagnostic on post-step full-grid memory values; no files/code/substrate changed",
                "original_nonzero": int(ep_global["original_nonzero"]),
                "sampled_distinct_nonzero_total": int(ep_global["cand_sampled_distinct_nonzero_total"]),
                "candidates": {
                    "raw_float64_identity": {
                        "loss_to_exact_zero_nonzero": 0,
                        "loss_fraction_of_nonzero": 0.0,
                        "sampled_distinct_value_loss": 0,
                        "float32_ppo_compatible": False,
                        "same_32dim_layout": True,
                        "notes": "reference equal to stored float64 substrate state; requires float64 observation interface",
                    },
                    "raw_float32_identity": {
                        "loss_to_exact_zero_nonzero": int(ep_global["cast_to_zero"]),
                        "loss_fraction_of_nonzero": (ep_global["cast_to_zero"] / ep_global["original_nonzero"]) if ep_global["original_nonzero"] else None,
                        "sampled_distinct_value_loss": int(ep_global["cand_sampled_raw_f32_coll"]),
                        "float32_ppo_compatible": True,
                        "same_32dim_layout": True,
                        "notes": "observation construction already casts to float32; no log; subnormal/underflow and rounding near tiny tail",
                    },
                    "frozen_sign_log_float32_input_float32_output": {
                        "loss_to_exact_zero_nonzero": int(ep_global["cast_to_zero"] + ep_global["log_cancel"]),
                        "loss_fraction_of_nonzero": ((ep_global["cast_to_zero"] + ep_global["log_cancel"]) / ep_global["original_nonzero"]) if ep_global["original_nonzero"] else None,
                        "loss_cast_component": int(ep_global["cast_to_zero"]),
                        "loss_log_cancellation_component": int(ep_global["log_cancel"]),
                        "sampled_distinct_value_loss": int(ep_global["cand_sampled_frozen_log32_coll"]),
                        "float32_ppo_compatible": True,
                        "same_32dim_layout": True,
                        "notes": "actual corrective-v2 log pipeline; frozen formula 1+|x|/1e-8 cancels to 1 in float64 near 1e-24",
                    },
                    "frozen_sign_log_float64_input_float64_output": {
                        "loss_to_exact_zero_nonzero": int(ep_global["cand_frozen_log64_zero"]),
                        "loss_fraction_of_nonzero": (ep_global["cand_frozen_log64_zero"] / ep_global["original_nonzero"]) if ep_global["original_nonzero"] else None,
                        "sampled_distinct_value_loss": int(ep_global["cand_sampled_frozen_log64_coll"]),
                        "float32_ppo_compatible": False,
                        "same_32dim_layout": True,
                        "notes": "removes input-cast underflow but same frozen formula still cancels tiny values to exact zero",
                    },
                    "stable_signed_log1p_float64_input_float64_output": {
                        "loss_to_exact_zero_nonzero": 0,
                        "loss_fraction_of_nonzero": 0.0,
                        "sampled_distinct_value_loss": int(ep_global["cand_sampled_stable64_coll"]),
                        "float32_ppo_compatible": False,
                        "same_32dim_layout": True,
                        "notes": "log1p/expm1 monotonic numerically stable formula; preserves all nonzero float64 values and sign; requires float64 observation interface",
                    },
                    "stable_signed_log1p_float32_input_float32_output": {
                        "loss_to_exact_zero_nonzero": int(ep_global["cand_stable_f32out_f32in_zero"]),
                        "loss_fraction_of_nonzero": (ep_global["cand_stable_f32out_f32in_zero"] / ep_global["original_nonzero"]) if ep_global["original_nonzero"] else None,
                        "sampled_distinct_value_loss": int(ep_global["cand_sampled_stable32_f32in_coll"]),
                        "sampled_output_zero_among_nonzero": int(ep_global["cand_sampled_stable32_f32in_zero"]),
                        "float32_ppo_compatible": True,
                        "same_32dim_layout": True,
                        "notes": "formula-only fix on current float32 raw observation; residual loss equals existing input float32 cast underflow; no log cancellation",
                    },
                    "stable_signed_log1p_float64_input_float32_output": {
                        "loss_to_exact_zero_nonzero": int(ep_global["cand_stable_f32out_f64in_zero"]),
                        "loss_fraction_of_nonzero": (ep_global["cand_stable_f32out_f64in_zero"] / ep_global["original_nonzero"]) if ep_global["original_nonzero"] else None,
                        "sampled_distinct_value_loss": int(ep_global["cand_sampled_stable32_f64in_coll"]),
                        "sampled_output_zero_among_nonzero": int(ep_global["cand_sampled_stable32_f64in_zero"]),
                        "float32_ppo_compatible": True,
                        "same_32dim_layout": True,
                        "notes": "float64 observation construction + stable log1p, output cast to float32 for existing PPO; only transformed values below float32 subnormal range underflow",
                    },
                    "signed_log10_compact_float64_input_float32_output": {
                        "loss_to_exact_zero_nonzero": int(ep_global["cand_compact_f32_zero"]),
                        "loss_fraction_of_nonzero": (ep_global["cand_compact_f32_zero"] / ep_global["original_nonzero"]) if ep_global["original_nonzero"] else None,
                        "sampled_distinct_value_loss": int(ep_global["cand_sampled_compact32_coll"]),
                        "sampled_output_zero_among_nonzero": int(ep_global["cand_sampled_compact32_zero"]),
                        "float32_ppo_compatible": True,
                        "same_32dim_layout": True,
                        "notes": "corpus-range log10 mapping [1e-130,1]->[1/130,1] with zero distinct; non-uniform amplification and reduced precision near moderate values; domain-floor dependent",
                    },
                },
            },
            "observed_memory": obs_metrics,
            "target_readiness": tr_out,
        }
        task_episodes.append(ep_record)

    return {
        "task": {"dataset": dataset, "run_group": rg, "evidence_tier": task.get("evidence_tier"),
                 "condition": condition, "seed": int(seed)},
        "episodes": task_episodes,
        "task_global_memory": task_global,
        "task_spatial_map_nonzero": task_cell_nonzero.ravel().astype(np.int64).tolist(),
        "task_spatial_map_lost": task_cell_lost.ravel().astype(np.int64).tolist(),
        "task_spatial_map_original_zero": task_cell_orig_zero.ravel().astype(np.int64).tolist(),
        "task_hist_original_log10": [int(x) for x in task_hist_orig],
        "task_hist_original_lost_log10": [int(x) for x in task_hist_orig_lost],
        "task_hist_transformed": [int(x) for x in task_hist_t],
        "task_loss_by_target_distance": [int(x) for x in task_loss_by_target_distance],
        "task_nonzero_by_target_distance": [int(x) for x in task_nonzero_by_target_distance],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--task-limit", type=int, default=0)
    ap.add_argument("--output-prefix", type=str, default="memory_fidelity")
    args = ap.parse_args()
    tasks = build_tasks()
    if args.task_limit:
        tasks = tasks[:args.task_limit]
    t0 = time.time()
    print(f"[memory_fidelity] tasks={len(tasks)} episodes={sum(len(t['items']) for t in tasks)} workers={args.workers}", flush=True)
    out_jsonl = HERE / f"{args.output_prefix}_episode_records.jsonl.gz"
    out_tasks = HERE / f"{args.output_prefix}_task_aggregates.json.gz"
    n_eps = 0
    task_records = []
    with gzip.open(out_jsonl, "wt", encoding="utf-8") as f:
        with mp.Pool(processes=args.workers, initializer=_init_worker) as pool:
            for i, rec in enumerate(pool.imap_unordered(process_task, tasks, chunksize=1), 1):
                task_records.append(rec)
                for ep in rec["episodes"]:
                    f.write(json.dumps(ep, separators=(",", ":")) + "\n")
                    n_eps += 1
                if i % 2 == 0 or i == len(tasks):
                    print(f"[memory_fidelity] tasks {i}/{len(tasks)} episodes={n_eps} elapsed={time.time()-t0:.1f}s", flush=True)
    # deterministic task order
    task_records.sort(key=lambda r: (r["task"]["run_group"], r["task"]["condition"], r["task"]["seed"]))
    with gzip.open(out_tasks, "wt", encoding="utf-8") as f:
        for rec in task_records:
            f.write(json.dumps(rec, separators=(",", ":")) + "\n")
    meta = {
        "artifact": "MEMORY_OBSERVATION_FIDELITY_REPLAY_METADATA",
        "task_count": len(tasks),
        "episode_count": n_eps,
        "workers": args.workers,
        "elapsed_seconds": time.time() - t0,
        "episode_records_file": out_jsonl.name,
        "episode_records_sha256": sha256(out_jsonl),
        "task_aggregates_file": out_tasks.name,
        "task_aggregates_sha256": sha256(out_tasks),
        "backend": "accelerated_substrate.integrate_step_serial (frozen reference parity previously verified bit-exact)",
        "timeline": "snapshot post-dwell t=0 + 800 post-action steps; full-grid loss evaluated on post-step memory; observed local features evaluated on logged pre-step observation inputs",
        "log_transform_constants": {"eps": LOG_EPS, "divisor": LOG_DIV, "base": 10,
                                    "expanded_formula": "sign(x)*log10(1+|x|/1e-8)/8"},
        "candidate_thresholds": {
            "T_CANCEL_F64": T_CANCEL_F64,
            "F32_MIN_SUBNORMAL": F32_MIN_SUBNORMAL,
            "F32_ROUND_TO_ZERO": F32_ROUND_TO_ZERO,
            "X_STABLE_F32_OUT_ZERO": X_STABLE_F32_OUT_ZERO,
            "COMPACT_LOG_FLOOR": COMPACT_LOG_FLOOR,
            "COMPACT_LOG_DENOM": COMPACT_LOG_DENOM,
        },
        "D_resolution_floor_transformed_units": D_FLOOR,
        "spatial_sample_stride": STATE_STRIDE,
    }
    with open(HERE / f"{args.output_prefix}_replay_metadata.json", "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2), flush=True)


if __name__ == "__main__":
    main()
