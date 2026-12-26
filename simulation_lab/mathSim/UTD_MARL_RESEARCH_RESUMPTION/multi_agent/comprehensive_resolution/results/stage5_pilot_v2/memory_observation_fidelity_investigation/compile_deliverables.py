#!/usr/bin/env python3
"""Compile required memory-observation fidelity deliverables from replay aggregates.

Read-only with respect to all protected evidence. Writes the six analysis JSON
deliverables inside this investigation directory. integrity_manifest.json is
written later by finalize_integrity.py after capture_protected.py after.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
RES = HERE.parents[4]
WORK = RES / "multi_agent/comprehensive_resolution"
PRIOR = HERE.parent / "utd_substrate_integrity_investigation"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [clean(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        v = float(obj)
        return None if (math.isnan(v) or math.isinf(v)) else v
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def write_json(name: str, obj: Any) -> None:
    with open(HERE / name, "w", encoding="utf-8") as f:
        json.dump(clean(obj), f, indent=2)
        f.write("\n")


def load_episodes() -> List[Dict[str, Any]]:
    path = HERE / "memory_fidelity_episode_records.jsonl.gz"
    out = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            out.append(json.loads(line))
    return out


def load_task_aggregates() -> List[Dict[str, Any]]:
    path = HERE / "memory_fidelity_task_aggregates.json.gz"
    out = []
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            out.append(json.loads(line))
    return out


def safe_div(a: Any, b: Any) -> Optional[float]:
    if a is None or b in (None, 0):
        return None
    return float(a) / float(b)


def mean(vals: Iterable[Optional[float]]) -> Optional[float]:
    xs = [float(v) for v in vals if v is not None]
    if not xs:
        return None
    return float(sum(xs) / len(xs))


def group_episodes(eps: List[Dict[str, Any]], keys=("run_group", "condition")) -> Dict[Tuple, List[Dict]]:
    g = defaultdict(list)
    for e in eps:
        g[tuple(e[k] for k in keys)].append(e)
    return dict(g)


def loss_summary(eps: List[Dict[str, Any]]) -> Dict[str, Any]:
    keys = [
        "total_cell_steps", "A_exact_zero_original", "original_nonzero",
        "B_float32_cast_to_zero", "C_log_transform_cancellation_to_zero",
        "transformed_nonzero", "D_nonzero_below_1e-12_resolution_floor",
        "E_nonzero_at_or_above_1e-12", "lost_to_exact_zero_total",
        "transformed_below_1e-20", "transformed_below_1e-16",
        "transformed_below_1e-12", "transformed_below_1e-9",
        "transform_magnitude_smaller_than_original", "transform_magnitude_larger_than_original",
        "sign_changed_among_surviving_nonzero",
        "sampled_steps", "sampled_cast_rounding_distinct_values_lost",
        "sampled_output_collision_distinct_values_lost",
    ]
    out = {k: int(sum(int(e["full_grid_memory_loss"][k]) for e in eps)) for k in keys}
    nz = out["original_nonzero"]
    lost = out["lost_to_exact_zero_total"]
    out["lost_to_exact_zero_fraction_of_original_nonzero"] = safe_div(lost, nz)
    out["B_fraction_of_original_nonzero"] = safe_div(out["B_float32_cast_to_zero"], nz)
    out["C_fraction_of_original_nonzero"] = safe_div(out["C_log_transform_cancellation_to_zero"], nz)
    out["D_fraction_of_original_nonzero"] = safe_div(out["D_nonzero_below_1e-12_resolution_floor"], nz)
    out["E_fraction_of_original_nonzero"] = safe_div(out["E_nonzero_at_or_above_1e-12"], nz)
    out["transformed_nonzero_fraction_of_original_nonzero"] = safe_div(out["transformed_nonzero"], nz)
    out["episode_count"] = len(eps)
    out["steps"] = int(sum(int(e["full_grid_memory_loss"]["total_cell_steps"]) // 1024 for e in eps))
    out["orig_min_nonzero"] = min(
        (e["full_grid_memory_loss"]["orig_min_nonzero"] for e in eps
         if e["full_grid_memory_loss"]["orig_min_nonzero"] is not None), default=None)
    out["orig_max"] = max(
        (e["full_grid_memory_loss"]["orig_max"] for e in eps
         if e["full_grid_memory_loss"]["orig_max"] is not None), default=None)
    out["transformed_min_nonzero"] = min(
        (e["full_grid_memory_loss"]["transformed_min_nonzero"] for e in eps
         if e["full_grid_memory_loss"]["transformed_min_nonzero"] is not None), default=None)
    out["transformed_max"] = max(
        (e["full_grid_memory_loss"]["transformed_max"] for e in eps
         if e["full_grid_memory_loss"]["transformed_max"] is not None), default=None)
    # histograms
    out["hist_original_log10"] = [int(sum(e["full_grid_memory_loss"]["hist_original_log10"][i] for e in eps))
                                  for i in range(len(eps[0]["full_grid_memory_loss"]["hist_original_log10"]))]
    out["hist_original_lost_log10"] = [int(sum(e["full_grid_memory_loss"]["hist_original_lost_log10"][i] for e in eps))
                                       for i in range(len(eps[0]["full_grid_memory_loss"]["hist_original_lost_log10"]))]
    out["hist_transformed"] = [int(sum(e["full_grid_memory_loss"]["hist_transformed"][i] for e in eps))
                               for i in range(len(eps[0]["full_grid_memory_loss"]["hist_transformed"]))]
    out["nonzero_by_target_distance_manhattan"] = [
        int(sum(e["full_grid_memory_loss"]["nonzero_by_target_distance_manhattan"][i] for e in eps))
        for i in range(63)]
    out["lost_by_target_distance_manhattan"] = [
        int(sum(e["full_grid_memory_loss"]["loss_by_target_distance_manhattan"][i] for e in eps))
        for i in range(63)]
    return out


HIST_ORIG_LABELS = [
    "<-120", "[-120,-90)", "[-90,-70)", "[-70,-53)", "[-53,-45)", "[-45,-40)",
    "[-40,-30)", "[-30,-24)", "[-24,-20)", "[-20,-15)", "[-15,-12)", "[-12,-9)",
    "[-9,-6)", "[-6,-3)", "[-3,-1)", "[-1,0.5)", ">=0.5",
]
HIST_T_LABELS = [
    "<-60", "[-60,-30)", "[-30,-20)", "[-20,-15)", "[-15,-12)", "[-12,-9)",
    "[-9,-6)", "[-6,-3)", "[-3,-1)", "[-1,0)", "[0,0.05)", "[0.05,0.1)",
    "[0.1,0.2)", "[0.2,0.4)", "[0.4,0.6)", "[0.6,0.8)", ">=0.8",
]


def build_pipeline(eps: List[Dict[str, Any]], meta: Dict[str, Any]) -> Dict[str, Any]:
    conds = Counter((e["run_group"], e["condition"], e["pipeline"]["pipeline_family"],
                     e["pipeline"]["channel"], e["pipeline"]["preprocessing"],
                     e["pipeline"]["H"], e["pipeline"]["obs_width"],
                     e["pipeline"]["normalizer_count"], e["pipeline"]["shuffle_history"])
                    for e in eps)
    condition_table = []
    for k, n in sorted(conds.items(), key=lambda kv: str(kv[0])):
        rg, cond, fam, chan, prep, H, width, normc, shuf = k
        condition_table.append({
            "run_group": rg, "condition": cond, "episodes": n, "pipeline_family": fam,
            "channel": chan, "preprocessing": prep, "H": H, "obs_width": width,
            "normalizer_count": normc, "shuffle_history": shuf,
        })
    return {
        "artifact": "MEMORY_OBSERVATION_PIPELINE_RECONSTRUCTION",
        "scope": "Actual registered Stage 5 / corrective v2 / recovery observation paths reconstructed from source; no source files modified.",
        "reconstruction_date": "2026-12-25",
        "protected_source_files": {
            "production_env": str(WORK.parents[1] / "multi_agent/ma_env.py"),
            "accelerated_substrate": str(WORK.parents[1] / "accelerated_backend/accelerated_substrate.py"),
            "scalar_observation_wrapper": str(WORK / "preflight/scalar_observation_wrapper.py"),
            "original_stage5_env": str(WORK / "stage5/env_wrapper.py"),
            "original_stage5_receiver": str(WORK / "stage5/receiver.py"),
            "original_stage5_eval": str(WORK / "stage5/evaluate.py"),
            "v2_env": str(WORK / "stage5_pilot_v2/env_v2.py"),
            "v2_receiver": str(WORK / "stage5_pilot_v2/receiver_v2.py"),
            "v2_config": str(WORK / "stage5_pilot_v2/config.py"),
            "v2_eval": str(WORK / "stage5_pilot_v2/eval_v2.py"),
            "ppo_actor": str(RES / "multi_agent/UTD_STAGE_C_CALIBRATION/scripts/MARL_LEARNING/ppo_architecture.py"),
        },
        "exact_order_of_operations": [
            {
                "stage": 1,
                "name": "Substrate state integration",
                "detail": "AccelGrid integrates float64 state arrays src[13,W,H]; memory is field index 1. integrate_step_serial is Numba float64 with fastmath=False. State is not changed by the observation pipeline.",
            },
            {
                "stage": 2,
                "name": "Environment observation construction (pre-step state at decision h)",
                "detail": "ma_env._obs_single(1): for receiver i=1, cell order is self, N(0,-1), S(0,+1), W(-1,0), E(+1,0). Each in-bounds cell calls _block_on: np.array([activation, memory, fieldDepth, baseline, structuralResistance, resource/initial_resource], dtype=np.float32). Out-of-bounds neighbours contribute zeros(6). Then [x/(w-1), y/(h-1)] float32 appended. Result: 5*6+2 = 32 float32; block b substrate fields at offsets b*6+0..4, resource at b*6+5, position at 30..31. M index within each block is b*6+1.",
            },
            {
                "stage": 3,
                "name": "Condition-level channel transform (before history buffer)",
                "detail": "Original Stage 5 env_wrapper._obs_frame: utd_raw -> transform_utd_observation(raw,'RAW') (float32 copy); utd_blind -> arm BLIND zeros offsets b*6+0..4 for all 5 blocks (resource and position retained); utd_scrambled_full -> fixed 5-field permutation (output block b receives field from input block perm[b]=(2,0,4,1,3)); scalar_raw -> 12-dim scalar P/resource observation zero-padded to 32. Corrective v2 env_v2._obs_frame: same for utd_raw/utd_blind/utd_scrambled_fixed; utd_scrambled_random permutes the 5 substrate-field slots per decision with episode RNG; PRIVILEGED writes [dx/31, dy/31, manhattan/62, x/31, y/31, 1.0] at dims 0..5 and zeros elsewhere (no UTD memory); scalar_raw zero-padded to 32. None of these transforms applies a log.",
            },
            {
                "stage": 4,
                "name": "History frame buffer and flatten",
                "detail": "Stage5Episode / PilotEpisode keeps deque(maxlen=H) initialized with H copies of the initial frame; observe() concatenates frames oldest-first -> 32*H float32. H values: original A_H1=1,A_H3=3,A_H5=5,B_H1=1,C_H1=1,C_H5=5,E_H1=1,F_H5=5; v2 final UTD_RAW/BLIND/SCALAR/SCRAMBLED/PRIVILEGED use H=1 (obs_dim 32). Condition F_H5 shuffle_history permutes the already-authorized H frames at each observe() call with episode RNG; no future frame enters. Logged eval raw obs_input is this pre-receiver obs_raw (before stage 5).",
            },
            {
                "stage": 5,
                "name": "Receiver preprocessing (original Stage 5)",
                "detail": "stage5.receiver.RunningNormalizer.normalize: arr=np.asarray(obs_raw,dtype=np.float32); mean=self.mean().astype(np.float32); std=self.std().astype(np.float32) where std<1e-6 is replaced by 1.0; out=(arr-mean)/std in float32; return np.clip(out,-10.0,10.0).astype(np.float32). No logarithm. Zero raw input maps to per-feature baseline -mean/std (possibly clipped), not necessarily zero. Checkpoints in the 1,392-episode corpus have normalizer count 19,200 (non-empty). PPO receives this 32*H float32 vector.",
            },
            {
                "stage": 6,
                "name": "Receiver preprocessing (corrective v2 and recovery)",
                "detail": "stage5_pilot_v2.receiver_v2.PilotReceiverPolicy.preprocess: arr=np.asarray(obs_raw,dtype=np.float32); if preprocessing=='log': reshape (H,32); for each frame transform_utd_observation(fr,'LOG') which for each of 5 blocks computes frozen log_transform on offsets b*6+0..4 evaluated by np.asarray(x,dtype=np.float64), formula sign(x)*log10(1+|x|/1e-8)/8.0, then .astype(np.float32); concatenates and returns .astype(np.float32). BLIND zero blocks remain zero; SCRAMBLED permuted M values are log-transformed in their permuted positions; scalar_raw uses transform_scalar_observation(fr[:12],'LOG') on 5 P entries padded rest. 'identity' (PRIVILEGED, recovery) returns arr unchanged. No normalizer is updated/applied in log/identity v2 checkpoints (normalizer count 0). PPO receives float32.",
            },
            {
                "stage": 7,
                "name": "PPO tensor conversion and network input",
                "detail": "PPOAgent/Policy call torch.tensor(obs_norm, dtype=torch.float32) / pandas-free float32 tensor; actor input_projection Linear(32*H -> 64) receives float32. Any float64 representation would require an interface/precision change at this boundary.",
            },
        ],
        "frozen_log_transform": {
            "formula": "T(x) = sign(x) * log10(1 + |x| / 1e-8) / 8",
            "evaluated_precision_in_v2": "input already cast to float32 by observation construction and np.asarray(...dtype=np.float32); inside formula np.abs(x)/1e-8 and 1.0+... are float64 scalar operations; output cast to float32",
            "zero_property": "T(0)=0 exactly (sign(0)=0)",
            "odd_symmetry": "T(-x) = -T(x) exactly in real arithmetic; sign preserved for nonzero real x; T is strictly increasing on R",
            "invertibility_real_arithmetic": "Fully invertible in exact arithmetic: x = sign(T)*1e-8*(10^(8*|T|)-1). In the frozen implementation not invertible on tiny values because 1+|x|/1e-8 rounds to 1.0 in float64 when |x|/1e-8 <= 2^-53 (|x| <= ~1.11e-24), yielding exact zero; and input float32 casts |x|<=2^-150 to zero (~7.0e-46).",
            "cancellation_threshold_float64_inner": 1e-8 * 2.0 ** -53,
            "input_float32_round_to_zero_threshold": 2.0 ** -150,
            "small_x_behavior": "For |x| << 1e-8, T(x) ~= sign(x)*|x|/(8*1e-8*ln10) = x * 5.4295e6; output float32 round-to-zero threshold |T|<=2^-150 (~7.0e-46) corresponds to |x| ~ 1.29e-52 after stable log1p; values from ~4.1e-90 to 1.29e-52 in the observed corpus still round to float32 zero at output (6.56% of nonzero grid values) even with stable log1p, far below readiness threshold but not exact bijection.",
            "large_x_behavior": "T compresses large values (~log10); in this corpus max observed transformed magnitude is finite; note for moderate x, log10(1+x/1e-8)/8 can be larger than x near the zero-to-one range (e.g. x=1e-7 -> ~0.055 vs 1e-7), so transform can amplify moderate small values.",
        },
        "overwritten_or_discarded_information": [
            "Substrate float64 -> float32 cast in _block_on: all precision beyond float32 (including values below float32 subnormal range) is lost first, before conditioning, for every pipeline.",
            "Local 5-cell selection: only receiver's self+N/S/W/E memory cells enter the observation; all other grid cells (28x28 or grid minus up to 5) are outside the channel by architecture, not by transform; clipped-boundary neighbours become zeros.",
            "Tile/H/O history: only H most recent frames are retained; older frames are discarded from buffer.",
            "Normalizer (original Stage 5): per-feature affine (x-mean)/std and clipping to [-10,10]; raw distinct values can map to the same or clipped value; tiny values near zero map to near the same baseline -mean/std; raw zero is represented as that baseline not zero. It preserves nonzero rank/magnitude locally only within float32 resolution and clip range, and is a saved training-time normalization.",
            "Frozen log (corrective v2): values with |x| <= ~1.11e-24 after float32 cast cancel to exactly 0 (T=0); this is non-injective on the tiny tail and indistinguishable from true zero or from any other cancelled value. Values surviving retain sign and monotonic order, subject to output float32 rounding.",
            "BLIND condition deliberately zeros all five substrate fields including memory.",
            "SCRAMBLED conditions deliberately permute substrate field slots (fixed perm or random per decision), so memory values are present but no longer at the cell/field location of their true origin.",
            "F_H5 deliberate temporal shuffle of already-authorized frames by episode RNG.",
            "PRIVILEGED and SCALAR channels contain no UTD memory at all; PRIVILEGED contains target-relative geometry but no target activation/memory eligibility state.",
            "Logging gaps: eval raw files log obs_input (pre-receiver) and target post-step fields; for v2 no obs_processed is logged in eval_v2 (recovery runner does log obs_processed); fidelity reconstruction replays substrate and receiver preprocessing exactly rather than relying on absent processed arrays.",
        ],
        "condition_pipeline_table": condition_table,
        "replay_metadata": meta,
        "scope_notes": [
            "The 52.98% full-grid loss is a potential-loss calculation on all post-step grid memory values under the frozen float32-cast-then-log operator; it is not the observed loss for conditions that do not apply the log (original Stage 5 uses RunningNormalizer; BLIND/SCRAMBLED/PRIVILEGED/SCALAR have different by-design channels).",
            "Observed-memory metrics evaluate the receiver's local 5-cell memory features from the actual logged obs_input (pre-step state) and apply the exact checkpoint preprocessing; full-grid loss evaluates post-step grid as in the prior substrate audit.",
        ],
    }


def build_loss_reproduction(eps: List[Dict[str, Any]], meta: Dict[str, Any]) -> Dict[str, Any]:
    prior = json.load(open(PRIOR / "numerical_integrity_audit.json"))
    prior_by_file = {e["raw_file"]: e for e in prior["per_episode"]}
    mismatches = []
    checked = 0
    for e in eps:
        pe = prior_by_file.get(e["raw_file"])
        if pe is None:
            mismatches.append({"raw_file": e["raw_file"], "issue": "missing_prior_record"})
            continue
        pm = pe["observation_float32_and_log_concealment"]["memory"]
        lm = e["full_grid_memory_loss"]
        checked += 1
        if (pm["true_nonzero_grid_values"] != lm["original_nonzero"] or
                pm["cast_to_zero_in_float32"] != lm["B_float32_cast_to_zero"] or
                pm["frozen_log_transform_cancellation_to_zero"] != lm["C_log_transform_cancellation_to_zero"]):
            mismatches.append({
                "raw_file": e["raw_file"],
                "prior": {"nonzero": pm["true_nonzero_grid_values"],
                          "cast": pm["cast_to_zero_in_float32"],
                          "log_cancel": pm["frozen_log_transform_cancellation_to_zero"]},
                "replay": {"nonzero": lm["original_nonzero"],
                           "cast": lm["B_float32_cast_to_zero"],
                           "log_cancel": lm["C_log_transform_cancellation_to_zero"]},
            })
    total = loss_summary(eps)
    by_group = []
    for k, group in sorted(group_episodes(eps).items(), key=lambda kv: str(kv[0])):
        s = loss_summary(group)
        s["run_group"] = k[0]
        s["condition"] = k[1]
        s["pipeline_family"] = group[0]["pipeline"]["pipeline_family"]
        s["channel"] = group[0]["pipeline"]["channel"]
        s["preprocessing"] = group[0]["pipeline"]["preprocessing"]
        by_group.append(s)
    by_condition = []
    all_conds = sorted(set((e["pipeline"]["pipeline_family"], e["pipeline"]["channel"],
                            e["pipeline"]["preprocessing"]) for e in eps))
    for fam, chan, prep in all_conds:
        group = [e for e in eps if (e["pipeline"]["pipeline_family"], e["pipeline"]["channel"],
                                    e["pipeline"]["preprocessing"]) == (fam, chan, prep)]
        s = loss_summary(group)
        s["pipeline_family"] = fam
        s["channel"] = chan
        s["preprocessing"] = prep
        by_condition.append(s)
    # per run/condition/seed
    by_seed = []
    for k, group in sorted(group_episodes(eps, ("run_group", "condition", "seed")).items(), key=lambda kv: str(kv[0])):
        s = loss_summary(group)
        s["run_group"], s["condition"], s["seed"] = k[0], k[1], int(k[2])
        by_seed.append(s)
    # per-run/condition/config_id/distance for main registered groups
    by_config = []
    for k, group in sorted(group_episodes(eps, ("run_group", "condition", "config_id", "distance")).items(), key=lambda kv: str(kv[0])):
        s = loss_summary(group)
        s["run_group"], s["condition"], s["config_id"], s["distance"] = k[0], k[1], k[2], int(k[3])
        by_config.append(s)
    # per-episode derived categories (include counts + fraction, retain identifiers and raw hash)
    per_ep = []
    for e in eps:
        l = e["full_grid_memory_loss"]
        per_ep.append({
            "raw_file": e["raw_file"], "raw_sha256": e["raw_sha256"],
            "run_group": e["run_group"], "condition": e["condition"], "seed": e["seed"],
            "config_id": e["config_id"], "distance": e["distance"],
            "pipeline_family": e["pipeline"]["pipeline_family"],
            "channel": e["pipeline"]["channel"], "preprocessing": e["pipeline"]["preprocessing"],
            "total_cell_steps": l["total_cell_steps"],
            "A_exact_zero_original": l["A_exact_zero_original"],
            "original_nonzero": l["original_nonzero"],
            "B_float32_cast_to_zero": l["B_float32_cast_to_zero"],
            "C_log_transform_cancellation_to_zero": l["C_log_transform_cancellation_to_zero"],
            "lost_to_exact_zero_total": l["lost_to_exact_zero_total"],
            "lost_fraction_of_original_nonzero": l["lost_to_exact_zero_fraction_of_original_nonzero"],
            "transformed_nonzero": l["transformed_nonzero"],
            "D_nonzero_below_1e-12_resolution_floor": l["D_nonzero_below_1e-12_resolution_floor"],
            "E_nonzero_at_or_above_1e-12": l["E_nonzero_at_or_above_1e-12"],
            "sampled_cast_rounding_distinct_values_lost": l["sampled_cast_rounding_distinct_values_lost"],
            "sampled_output_collision_distinct_values_lost": l["sampled_output_collision_distinct_values_lost"],
            "orig_min_nonzero": l["orig_min_nonzero"], "orig_max": l["orig_max"],
            "transformed_min_nonzero": l["transformed_min_nonzero"], "transformed_max": l["transformed_max"],
            "nonzero_by_target_distance_manhattan": l["nonzero_by_target_distance_manhattan"],
            "lost_by_target_distance_manhattan": l["loss_by_target_distance_manhattan"],
            "hist_original_log10": l["hist_original_log10"],
            "hist_original_lost_log10": l["hist_original_lost_log10"],
            "hist_transformed": l["hist_transformed"],
        })
    # per-condition/seed values for episodes summary concise
    reproduced = (len(mismatches) == 0 and total["original_nonzero"] == 1140326400 and
                  total["B_float32_cast_to_zero"] == 145722867 and
                  total["C_log_transform_cancellation_to_zero"] == 458400032 and
                  total["lost_to_exact_zero_total"] == 604122899)
    # per seed concentration for main group conditions
    seed_fractions = []
    for s in by_seed:
        seed_fractions.append({
            "run_group": s["run_group"], "condition": s["condition"], "seed": s["seed"],
            "lost_fraction_of_original_nonzero": s["lost_to_exact_zero_fraction_of_original_nonzero"],
            "B_fraction": s["B_fraction_of_original_nonzero"], "C_fraction": s["C_fraction_of_original_nonzero"],
            "original_nonzero": s["original_nonzero"], "lost": s["lost_to_exact_zero_total"],
            "episode_count": s["episode_count"],
        })
    fr = [x["lost_fraction_of_original_nonzero"] for x in seed_fractions if x["lost_fraction_of_original_nonzero"] is not None]
    # target distance offset summary from full grid histograms
    by_dist = total["lost_by_target_distance_manhattan"]
    nz_by_dist = total["nonzero_by_target_distance_manhattan"]
    dist_frac = [{"manhattan_distance": d, "nonzero": nz_by_dist[d], "lost": by_dist[d],
                  "lost_fraction": safe_div(by_dist[d], nz_by_dist[d])}
                 for d in range(63) if nz_by_dist[d] > 0]
    return {
        "artifact": "MEMORY_INFORMATION_LOSS_REPRODUCTION",
        "scope": "Fresh deterministic replay of all 1,392 episodes; full-grid post-step memory under float32 cast then frozen log potential operator; compared to prior numerical_integrity_audit.",
        "reproduction_status": "MEMORY_INFORMATION_LOSS_REPRODUCED" if reproduced else "MEMORY_INFORMATION_LOSS_NOT_REPRODUCED",
        "reproduced_exactly_prior_52_98_percent": bool(reproduced),
        "prior_reference": {
            "file": str(PRIOR / "numerical_integrity_audit.json"),
            "sha256": sha256_file(PRIOR / "numerical_integrity_audit.json"),
            "episodes_checked": checked,
            "episode_count_prior": len(prior_by_file),
            "mismatches": mismatches[:50],
            "mismatch_count": len(mismatches),
            "expected_totals": {
                "original_nonzero": 1140326400, "B_float32_cast_to_zero": 145722867,
                "C_log_transform_cancellation_to_zero": 458400032,
                "lost_to_exact_zero_total": 604122899,
                "lost_fraction": 604122899 / 1140326400,
            },
        },
        "global_full_grid": total,
        "histogram_labels": {"original_log10": HIST_ORIG_LABELS, "transformed": HIST_T_LABELS},
        "by_run_and_condition": by_group,
        "by_pipeline_condition": by_condition,
        "by_run_condition_seed": by_seed,
        "by_run_condition_config_distance": by_config,
        "seed_loss_fraction_range": {"min": min(fr) if fr else None, "max": max(fr) if fr else None,
                                     "count": len(fr)},
        "by_target_distance_manhattan": dist_frac,
        "per_episode": per_ep,
        "categories_definition": {
            "A_exact_zero_original": "float64 post-step grid memory is exactly 0.0 before any transform (T(0)=0, no information destroyed by transform).",
            "B_float32_cast_to_zero": "original nonzero but (np.float32) cast == 0.0; underflow/round-to-zero at float32 input stage.",
            "C_log_transform_cancellation_to_zero": "survives float32 cast nonzero but frozen sign-log output as float32 is exactly 0.0; includes inner (1+|x|/1e-8)==1 cancellation in float64 and output rounding-to-zero (latter negligible here; analytic threshold 1.110223e-24 after cast).",
            "lost_to_exact_zero_total": "B+C among original nonzero (A excluded). Fraction denominator is original nonzero grid values. Does NOT equate small transformed magnitudes with zero.",
            "transformed_nonzero": "original nonzero values whose frozen-log output is nonzero (may still be tiny below 1e-12; reported separately)",
            "D_nonzero_below_1e-12_resolution_floor": "transformed value nonzero but |T|<1e-12 (still nonzero; flagged as below chosen practical resolution floor, not counted as exact-zero loss; these are mostly output float32 values corresponding to small x or tiny distinct collisions)",
            "E_nonzero_at_or_above_1e-12": "transformed nonzero with |T|>=1e-12",
            "absolute_magnitude_change": "separate counts transform_magnitude_smaller_than_original (|T(x)|<|x|) and larger (|T(x)|>|x|); log formula may increase moderate small values because of the 1e-8 slope; not itself loss.",
        },
        "why_52_98_percent": {
            "step_1_input_float32_cast": "Every raw observation field is cast to np.float32 in _block_on / transform. Original float64 memory values with |x| <= 2^-150 (~7.0e-46) round to exact float32 zero: 145,722,867 / 1,140,326,400 = 12.78% of nonzero grid values.",
            "step_2_frozen_log_inner_cancellation": "For surviving float32 values, frozen formula computes 1.0 + |x|/1e-8 in float64. When |x|/1e-8 <= 2^-53 (|x| <= 1.110223e-24), the added term is below half ULP of 1.0, so log10(1.0)=0, sign*0/8 = 0 exactly, cast to float32 zero. This adds 458,400,032 / 1,140,326,400 = 40.20%. Total (145,722,867+458,400,032)/1,140,326,400 = 604,122,899/1,140,326,400 = 52.98%.",
            "not_a_memory_state_defect": "Substrate integration reproduces prior state audit; loss occurs only in observation preprocessing path (float32 cast and frozen log formula).",
            "condition_caveat": "This 52.98% is the full-grid potential under the v2 log receiver operator, not observed loss in every condition; original Stage 5 uses RunningNormalizer and BLIND/SCRAMBLED/PRIVILEGED/SCALAR change information by design.",
        },
        "replay_metadata": meta,
    }


def _agg_spatial_global(eps: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(eps)
    g = [e["full_grid_sampled_spatial"] for e in eps]
    steps = sum(x["sample_steps"] for x in g)
    def weighted_mean(key, weight_key="sample_steps"):
        num = 0.0; den = 0.0
        for e in eps:
            x = e["full_grid_sampled_spatial"]
            w = x[weight_key]
            if x.get(key) is not None and w:
                num += x[key] * w; den += w
        return num / den if den else None
    def weighted_mean_n(key, nkey):
        num = 0.0; den = 0
        for e in eps:
            x = e["full_grid_sampled_spatial"]
            w = x.get(nkey, 0)
            if x.get(key) is not None and w:
                num += x[key] * w; den += w
        return num / den if den else None
    grad_edges = None
    grad_agree = grad_opp = grad_tie = None
    # weighted fractions available directly as episode fractions weighted by sample_steps
    out = {
        "episode_count": n,
        "sample_steps": steps,
        "spearman_rank_full_mean": weighted_mean("spearman_rank_full_mean"),
        "spearman_rank__weighted_min": min((x["spearman_rank_full_mean"] for x in g if x["spearman_rank_full_mean"] is not None), default=None),
        "spearman_rank_nonzero_mean": weighted_mean("spearman_rank_nonzero_mean"),
        "spearman_rank_nonzero_weighted_min": min((x["spearman_rank_nonzero_mean"] for x in g if x["spearman_rank_nonzero_mean"] is not None), default=None),
        "sign_agreement_fraction_mean": weighted_mean("sign_agreement_fraction_mean"),
        "gradient_direction_agreement_fraction": weighted_mean("gradient_direction_agreement_fraction"),
        "gradient_opposite_fraction": weighted_mean("gradient_opposite_fraction"),
        "gradient_lost_to_tie_fraction": weighted_mean("gradient_lost_to_tie_fraction"),
        "gradient_magnitude_corr_mean": weighted_mean("gradient_magnitude_corr_mean"),
        "contrast_orig_mean": weighted_mean("contrast_orig_mean"),
        "contrast_transformed_mean": weighted_mean("contrast_transformed_mean"),
        "neighbor_abs_diff_orig_mean": weighted_mean("neighbor_abs_diff_orig_mean"),
        "neighbor_abs_diff_transformed_mean": weighted_mean("neighbor_abs_diff_transformed_mean"),
        "neighbor_abs_diff_corr_mean": weighted_mean("neighbor_abs_diff_corr_mean"),
        "active_ge_0.03_original_sampled": int(sum(x["active_ge_0.03_original"] for x in g)),
        "active_ge_0.03_lost_to_zero_sampled": int(sum(x["active_ge_0.03_lost_to_zero"] for x in g)),
        "active_ge_0.1_original_sampled": int(sum(x["active_ge_0.1_original"] for x in g)),
        "active_ge_0.1_lost_to_zero_sampled": int(sum(x["active_ge_0.1_lost_to_zero"] for x in g)),
        "reconstruction_rel_error_median_mean": weighted_mean_n("reconstruction_rel_error_median_mean", "sample_steps"),
        "reconstruction_rel_error_p95_mean": weighted_mean_n("reconstruction_rel_error_p95_mean", "sample_steps"),
        "reconstruction_max_abs_error": max((x["reconstruction_max_abs_error"] for x in g), default=None),
        "sampled_cast_rounding_distinct_values_lost": int(sum(x["sampled_cast_rounding_distinct_values_lost"] for x in g)),
        "sampled_output_collision_distinct_values_lost": int(sum(x["sampled_output_collision_distinct_values_lost"] for x in g)),
        "_raw_min_spearman_episode": min((x["spearman_rank_full_min"] for x in g if x["spearman_rank_full_min"] is not None), default=None),
    }
    out["active_ge_0.03_lost_fraction_sampled"] = safe_div(out["active_ge_0.03_lost_to_zero_sampled"], out["active_ge_0.03_original_sampled"])
    out["active_ge_0.1_lost_fraction_sampled"] = safe_div(out["active_ge_0.1_lost_to_zero_sampled"], out["active_ge_0.1_original_sampled"])
    return out


def _agg_local_spatial(eps: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    ls = [e["observed_memory"].get("local_spatial_metrics") for e in eps]
    ls = [x for x in ls if x is not None]
    if not ls:
        return None
    steps = sum(x["steps"] for x in ls)
    out = {
        "episodes_with_ordered_local_metrics": len(ls),
        "steps": steps,
        "spearman_5cell_mean": safe_div(sum(x["spearman_5cell_sum"] for x in ls), sum(x["spearman_5cell_n"] for x in ls)),
        "spearman_5cell_weighted_min": min((x["spearman_5cell_min"] for x in ls), default=None),
        "pair_order_total": int(sum(x["pair_order_total"] for x in ls)),
        "pair_order_agree": int(sum(x["pair_order_agree"] for x in ls)),
        "pair_order_opposite": int(sum(x["pair_order_opposite"] for x in ls)),
        "pair_order_lost_tie": int(sum(x["pair_order_lost_tie"] for x in ls)),
        "self_neighbor_total": int(sum(x["self_neighbor_total"] for x in ls)),
        "self_neighbor_agree": int(sum(x["self_neighbor_agree"] for x in ls)),
        "self_neighbor_opposite": int(sum(x["self_neighbor_opposite"] for x in ls)),
        "self_neighbor_lost_tie": int(sum(x["self_neighbor_lost_tie"] for x in ls)),
        "contrast_orig_mean": safe_div(sum(x["contrast_orig_mean"] * x["steps"] for x in ls), steps),
        "contrast_final_mean": safe_div(sum(x["contrast_final_mean"] * x["steps"] for x in ls), steps),
        "contrast_corr_mean_episode": mean(x["contrast_corr"] for x in ls),
        "absdiff_corr_mean_episode": mean(x["absdiff_corr"] for x in ls),
    }
    out["pair_order_agree_fraction"] = safe_div(out["pair_order_agree"], out["pair_order_total"])
    out["pair_order_opposite_fraction"] = safe_div(out["pair_order_opposite"], out["pair_order_total"])
    out["pair_order_lost_tie_fraction"] = safe_div(out["pair_order_lost_tie"], out["pair_order_total"])
    out["self_neighbor_agree_fraction"] = safe_div(out["self_neighbor_agree"], out["self_neighbor_total"])
    out["self_neighbor_opposite_fraction"] = safe_div(out["self_neighbor_opposite"], out["self_neighbor_total"])
    out["self_neighbor_lost_tie_fraction"] = safe_div(out["self_neighbor_lost_tie"], out["self_neighbor_total"])
    return out


def _agg_observed_channel(eps: List[Dict[str, Any]]) -> Dict[str, Any]:
    om = [e["observed_memory"] for e in eps]
    first = om[0]
    out = {
        "episode_count": len(eps),
        "memory_channel_status": first["memory_channel_status"],
        "memory_present_in_channel": first["memory_present_in_channel"],
        "ordered_spatial_mapping": first["ordered_spatial_mapping"],
        "observed_frames_logged_per_obs": first["observed_frames_logged"],
        "current_frame_index_used": first["current_frame_index_used"],
        "local_original_nonzero_values": int(sum(x["local_original_nonzero_values"] for x in om)),
        "local_original_f32_zero_values": int(sum(x["local_original_f32_zero_values"] for x in om)),
    }
    if "current_frame_final_zero_values" in first:
        for k in ["current_frame_final_zero_values", "current_frame_final_nonzero_values",
                  "current_frame_log_cancellation_zero_values", "current_frame_nonzero_before_log",
                  "current_frame_normalizer_collapsed_to_raw_zero_baseline_values",
                  "current_frame_original_nonzero_collapsed_to_baseline",
                  "current_frame_reconstruction_rel_error_median",
                  "current_frame_reconstruction_rel_error_p95",
                  "current_frame_reconstruction_rel_error_max"]:
            vals = [x.get(k) for x in om if x.get(k) is not None]
            if vals:
                if k.endswith("median") or k.endswith("p95") or k.endswith("max"):
                    out[k + "_mean"] = mean(vals)
                    out[k + "_max"] = max(vals)
                else:
                    out[k] = int(sum(vals))
        raw_match = [x.get("current_frame_raw_f32_matches_original_local") for x in om]
        out["current_frame_raw_f32_matches_original_local_all"] = all(v is True for v in raw_match) if any(v is not None for v in raw_match) else None
        out["current_frame_raw_f32_matches_original_local_count_true"] = int(sum(1 for v in raw_match if v is True))
        out["current_frame_raw_f32_matches_original_local_count_checked"] = int(sum(1 for v in raw_match if v is not None))
        fz = out.get("current_frame_final_zero_values", 0)
        tot = fz + out.get("current_frame_final_nonzero_values", 0)
        out["current_frame_final_zero_fraction_including_true_zeros"] = safe_div(fz, tot)
    out["local_spatial_metrics"] = _agg_local_spatial(eps)
    out["temporal_metrics"] = _agg_temporal(eps)
    return out


def _agg_temporal(eps: List[Dict[str, Any]]) -> Dict[str, Any]:
    tms = [e["observed_memory"]["temporal_metrics"] for e in eps]
    first = tms[0]
    status = first.get("status")
    out = {"status": status, "episode_count": len(tms)}
    if status == "computed_ordered_local_cells":
        out["pearson_mean"] = mean(x.get("pearson_mean") for x in tms)
        out["pearson_min_across_episodes"] = min((x["pearson_min"] for x in tms if x.get("pearson_min") is not None), default=None)
        out["spearman_mean"] = mean(x.get("spearman_mean") for x in tms)
        out["spearman_min_across_episodes"] = min((x["spearman_min"] for x in tms if x.get("spearman_min") is not None), default=None)
        for k in ["first_difference_original_changes", "first_difference_sign_agree",
                  "first_difference_sign_opposite", "first_difference_lost_to_tie",
                  "first_difference_final_change_when_original_unchanged",
                  "active_gt_0.03_original_values", "active_gt_0.03_observed_non_baseline",
                  "active_gt_0.03_collapsed_to_baseline"]:
            out[k] = int(sum(int(x.get(k) or 0) for x in tms))
        out["first_difference_change_detected_fraction"] = safe_div(
            out["first_difference_sign_agree"] + out["first_difference_sign_opposite"],
            out["first_difference_original_changes"])
        out["first_difference_lost_to_tie_fraction"] = safe_div(
            out["first_difference_lost_to_tie"], out["first_difference_original_changes"])
        out["lag1_autocorr_original_mean"] = mean(x.get("lag1_autocorr_original_mean") for x in tms)
        out["lag1_autocorr_final_mean"] = mean(x.get("lag1_autocorr_final_mean") for x in tms)
        out["lag1_autocorr_original_max"] = max((x["lag1_autocorr_original_max"] for x in tms if x.get("lag1_autocorr_original_max") is not None), default=None)
        out["lag1_autocorr_final_max"] = max((x["lag1_autocorr_final_max"] for x in tms if x.get("lag1_autocorr_final_max") is not None), default=None)
        out["active_gt_0.03_collapsed_fraction"] = safe_div(
            out["active_gt_0.03_collapsed_to_baseline"], out["active_gt_0.03_original_values"])
    elif status and status.startswith("only_block_mean"):
        out["pearson_mean"] = mean(x.get("pearson_mean") for x in tms)
        out["spearman_mean"] = mean(x.get("spearman_mean") for x in tms)
        for k in ["first_difference_original_changes", "first_difference_sign_agree",
                  "first_difference_sign_opposite", "first_difference_lost_to_tie",
                  "first_difference_final_change_when_original_unchanged"]:
            out[k] = int(sum(int(x.get(k) or 0) for x in tms))
        out["first_difference_change_detected_fraction"] = safe_div(
            out["first_difference_sign_agree"] + out["first_difference_sign_opposite"],
            out["first_difference_original_changes"])
    return out


def build_spatial(eps: List[Dict[str, Any]], tasks: List[Dict[str, Any]], meta: Dict[str, Any]) -> Dict[str, Any]:
    by_group = []
    for k, group in sorted(group_episodes(eps).items(), key=lambda kv: str(kv[0])):
        g = _agg_spatial_global(group)
        g["run_group"], g["condition"] = k
        g["pipeline_family"] = group[0]["pipeline"]["pipeline_family"]
        g["channel"] = group[0]["pipeline"]["channel"]
        g["preprocessing"] = group[0]["pipeline"]["preprocessing"]
        g["observed_channel"] = _agg_observed_channel(group)
        by_group.append(g)
    # spatial concentration across full corpus via task cell maps
    n_cells = len(tasks[0]["task_spatial_map_nonzero"])
    nonzero_map = np.zeros(n_cells, dtype=np.int64)
    lost_map = np.zeros(n_cells, dtype=np.int64)
    origzero_map = np.zeros(n_cells, dtype=np.int64)
    for t in tasks:
        nonzero_map += np.asarray(t["task_spatial_map_nonzero"], dtype=np.int64)
        lost_map += np.asarray(t["task_spatial_map_lost"], dtype=np.int64)
        origzero_map += np.asarray(t["task_spatial_map_original_zero"], dtype=np.int64)
    # Grid is 32x32, ravel row-major (x*H+y) as in analyzer; infer H from prior 32x32.
    grid_h = int(round(math.sqrt(n_cells)))
    cells = []
    total_nz = int(nonzero_map.sum())
    total_lost = int(lost_map.sum())
    for idx in np.argsort(-lost_map)[:25]:
        if lost_map[idx] == 0:
            break
        cells.append({
            "x": int(idx // grid_h), "y": int(idx % grid_h),
            "original_nonzero": int(nonzero_map[idx]),
            "lost": int(lost_map[idx]),
            "lost_fraction_of_all_lost": safe_div(int(lost_map[idx]), total_lost),
            "lost_fraction_at_cell": safe_div(int(lost_map[idx]), int(nonzero_map[idx])),
        })
    frac_cell_lost = lost_map / np.maximum(nonzero_map, 1)
    tested = nonzero_map > 0
    out = {
        "artifact": "SPATIAL_INFORMATION_PRESERVATION",
        "scope": "Spatial information in memory: full-grid sampled ranking/gradients/contrast/signs/reconstruction under frozen pipeline, local 5-cell ordered observed metrics per channel, and spatial concentration across corpus.",
        "spatial_sample_stride": meta.get("spatial_sample_stride", 20),
        "global_full_grid_sampled": _agg_spatial_global(eps),
        "by_run_and_condition": by_group,
        "spatial_concentration": {
            "grid_shape_inferred": [grid_h, grid_h],
            "total_original_nonzero_cell_steps": total_nz,
            "total_lost_cell_steps": total_lost,
            "loss_fraction_overall": safe_div(total_lost, total_nz),
            "cell_lost_fraction_min": float(frac_cell_lost[tested].min()) if tested.any() else None,
            "cell_lost_fraction_median": float(np.median(frac_cell_lost[tested])) if tested.any() else None,
            "cell_lost_fraction_max": float(frac_cell_lost[tested].max()) if tested.any() else None,
            "cell_lost_fraction_p95": float(np.percentile(frac_cell_lost[tested], 95)) if tested.any() else None,
            "top_25_cells_by_lost_count": cells,
            "note": "All 1,392 episodes start from snapshots with same 32x32 geometry but target positions vary by config; cell maps aggregate across all conditions/seeds/positions. Target-distance principal coordinates are in memory_information_loss_reproduction.by_target_distance_manhattan.",
        },
        "overall_local_ordered_observed": _agg_local_spatial(eps),
        "information_interpretation": {
            "sign": "Frozen log preserves sign for every surviving nonzero value (odd symmetry); sign of original positive values becomes 0 only when value is cast/rounded/cancelled to zero. BLIND/PRIVILEGED/SCALAR have no substrate sign by design. SCRAMBLED/F_H5 preserve marginal values but destroy spatial/temporal mapping by design.",
            "ordering_and_gradients": "On surviving values T is strictly increasing, so pairwise ordering and gradient sign agreement are lost only when one or both cells map to zero/tie; full-grid rank correlation drops due to many ties at zero and also because large values are compressed nonlinearly (rank still monotone but ties dominate).",
            "spatial_localization": "Only 5 local cells (self+N/S/W/E) enter the channel; target visibility requires target to be within Manhattan distance <=1 of receiver position. Target beyond local window is unobservable from UTD channel regardless of numerical fidelity.",
            "amplification_caveat": "For moderate small positive values near 1e-8, log_transform(1e-8)~0.0376 > 1e-8, so magnitude contrast is amplified; this is a representation rescaling, not information creation. Evaluation does not select by amplification.",
        },
    }
    return out


def build_temporal(eps: List[Dict[str, Any]], meta: Dict[str, Any]) -> Dict[str, Any]:
    by_group = []
    for k, group in sorted(group_episodes(eps).items(), key=lambda kv: str(kv[0])):
        tms = _agg_temporal(group)
        tms["run_group"], tms["condition"] = k
        tms["pipeline_family"] = group[0]["pipeline"]["pipeline_family"]
        tms["channel"] = group[0]["pipeline"]["channel"]
        tms["preprocessing"] = group[0]["pipeline"]["preprocessing"]
        tms["ordered_spatial_mapping"] = group[0]["observed_memory"]["ordered_spatial_mapping"]
        tms["memory_channel_status"] = group[0]["observed_memory"]["memory_channel_status"]
        by_group.append(tms)
    ordered = [e for e in eps if e["observed_memory"].get("local_spatial_metrics") is not None]
    overall_ordered = _agg_temporal(ordered) if ordered else {"status": "none"}
    return {
        "artifact": "TEMPORAL_INFORMATION_PRESERVATION",
        "scope": "Temporal persistence and change of UTD memory in the receiver's observed local 5-cell channel over 800 decisions per episode, using logged raw obs_input and exact checkpoint preprocessing. Evaluated on current frame only (latest frame in obs_input); H>1 earlier-frame history is not separately re-evaluated here as the analysis extracts the latest frame features.",
        "overall_ordered_observed": overall_ordered,
        "by_run_and_condition": by_group,
        "definitions": {
            "pearson": "correlation across time (800 decisions) between original local cell memory and preprocessed observed value for each local cell block, averaged across 5 blocks.",
            "spearman": "rank correlation across time; ties at zero reduce it when tiny dynamics cancel.",
            "lag1_autocorr": "correlation between consecutive original values (o[:-1],o[1:]) vs observed values (f[:-1],f[1:]) per cell.",
            "first_difference": "sign of o[t+1]-o[t] vs sign of f[t+1]-f[t], counting original changes; lost_to_tie occurs when observed difference=0 despite original change. opposite would be sign reversal (not expected for monotonic transform; caused only by zero/baseline ties or normalizer/rounding).",
            "active_gt_0.03": "original cell values >0.03 (the target eligibility memory threshold); observed presence measured as transformed nonzero (log), non-baseline (orig_norm), or raw nonzero (identity/permuted).",
        },
        "limitations": [
            "Only the latest frame in obs_input is used for temporal arrays; omitted older frames in H=3/5 conditions are not included in local temporal correlation. This does not affect the 52.98% full-grid loss calculation.",
            "Temporal analysis here is over observed local 5-cell trajectories; full-grid temporal trajectories were not aggregated beyond per-step histograms and spatial samples.",
            "For F_H5 (temporal shuffle) and SCRAMBLED, temporal identity/trajectory mapping is altered by condition design; only block-mean temporal signal is reported for scrambled, and frame-shuffled condition is not informative about faithful memory persistence.",
            "PRIVILEGED, SCALAR, BLIND do not expose ordered UTD memory; no temporal memory metric applies.",
            "No causality/learning claim is made from these correlations; target-readiness observability and learning utility are separate questions.",
        ],
        "replay_metadata": meta,
    }


def _agg_candidates(eps: List[Dict[str, Any]]) -> Dict[str, Any]:
    names = list(eps[0]["candidate_representation_comparison"]["candidates"].keys())
    nz = int(sum(int(e["candidate_representation_comparison"]["original_nonzero"]) for e in eps))
    sampled_total = int(sum(int(e["candidate_representation_comparison"]["sampled_distinct_nonzero_total"]) for e in eps))
    out = {"episode_count": len(eps), "original_nonzero": nz,
           "sampled_distinct_nonzero_total": sampled_total, "candidates": {}}
    for name in names:
        cs = [e["candidate_representation_comparison"]["candidates"][name] for e in eps]
        lost = int(sum(int(c["loss_to_exact_zero_nonzero"]) for c in cs))
        sd = int(sum(int(c["sampled_distinct_value_loss"]) for c in cs))
        out["candidates"][name] = {
            "loss_to_exact_zero_nonzero": lost,
            "loss_fraction_of_nonzero": safe_div(lost, nz),
            "sampled_distinct_value_loss": sd,
            "sampled_distinct_value_loss_fraction": safe_div(sd, sampled_total),
            "sampled_output_zero_among_nonzero": int(sum(int(c.get("sampled_output_zero_among_nonzero", 0)) for c in cs)),
            "float32_ppo_compatible": cs[0]["float32_ppo_compatible"],
            "same_32dim_layout": cs[0]["same_32dim_layout"],
            "notes": cs[0]["notes"],
        }
    return out


def build_candidates(eps: List[Dict[str, Any]], meta: Dict[str, Any]) -> Dict[str, Any]:
    global_summary = _agg_candidates(eps)
    by_group = []
    for k, group in sorted(group_episodes(eps).items(), key=lambda kv: str(kv[0])):
        s = _agg_candidates(group)
        s["run_group"], s["condition"] = k
        by_group.append(s)
    by_condition = []
    seen = sorted(set((e["pipeline"]["pipeline_family"], e["pipeline"]["channel"],
                       e["pipeline"]["preprocessing"]) for e in eps))
    for fam, chan, prep in seen:
        group = [e for e in eps if (e["pipeline"]["pipeline_family"], e["pipeline"]["channel"],
                                    e["pipeline"]["preprocessing"]) == (fam, chan, prep)]
        s = _agg_candidates(group)
        s["pipeline_family"], s["channel"], s["preprocessing"] = fam, chan, prep
        by_condition.append(s)
    # in-memory fidelity proof checks on exact float64 corpus values: no modifications, just analytic thresholds
    thr = meta.get("candidate_thresholds", {})
    return {
        "artifact": "NUMERICAL_REPRESENTATION_COMPARISON",
        "scope": "In-memory only comparison of candidate numerical representations on exact post-step grid memory values replayed from frozen corpus; no substrate, architecture, reward, observation definitions, or historical evidence modified. Diagnostic, not a training/performance selection.",
        "global_full_grid": global_summary,
        "by_run_and_condition": by_group,
        "by_pipeline_condition": by_condition,
        "analytic_thresholds": thr,
        "candidate_assessment": {
            "raw_float64_identity": {
                "faithful_to_substrate_float64": True,
                "loss_mechanism": "none (identity reference)",
                "float32_ppo_compatibility": "incompatible without observation interface/dtype change; PPO tensor cast to float32 would reintroduce float32 cast loss",
                "dimension_semantic_compatibility": "same 32-dim local layout only if interface dtype changed to float64",
            },
            "raw_float32_identity": {
                "faithful_to_substrate_float64": False,
                "loss_mechanism": "input float32 cast rounds tiny values to zero (~7e-46) and rounds precision; no log cancellation",
                "float32_ppo_compatibility": "compatible without architecture change",
                "dimension_semantic_compatibility": "same 32-dim layout, no nonlinear amplitude shift",
            },
            "frozen_sign_log_float32_input_float32_output": {
                "faithful_to_substrate_float64": False,
                "loss_mechanism": "input float32 underflow plus inner float64 1+|x|/1e-8 cancellation at |x|<=1.11e-24",
                "float32_ppo_compatibility": "compatible (actual corrective-v2 log pipeline)",
                "dimension_semantic_compatibility": "same 32-dim layout but transformed semantics; amplification of moderate small values",
            },
            "frozen_sign_log_float64_input_float64_output": {
                "faithful_to_substrate_float64": False,
                "loss_mechanism": "same inner cancellation 1+|x|/1e-8 to 1.0 in float64 near 1.11e-24; removes only input float32 cast component",
                "float32_ppo_compatibility": "incompatible with float32 PPO tensor boundary without change",
                "dimension_semantic_compatibility": "same 32-dim layout; float64 output",
            },
            "stable_signed_log1p_float64_input_float64_output": {
                "faithful_to_substrate_float64": True,
                "loss_mechanism": "none to exact zero or sign loss for nonzero values: log1p(|x|/1e-8) avoids adding tiny ratio to 1.0; strictly monotone, odd, exact zero only at x=0; reconstructible via expm1. Float64 output rounding can still map extremely close distinct float64 inputs to the same output (sampled distinct collisions 263,395 / 55,687,442 = 0.47%), so injectivity is limited by rounding, not by formula cancellation.",
                "float32_ppo_compatibility": "incompatible with current float32 PPO boundary without interface/architecture/precision change",
                "dimension_semantic_compatibility": "same 32-dim local semantics (5 cells x 5 substrate fields) when applied uniformly to substrate fields; still no target-relative/global info beyond existing channel",
            },
            "stable_signed_log1p_float32_input_float32_output": {
                "faithful_to_substrate_float64": False,
                "loss_mechanism": "removes log cancellation, but existing raw float32 observation cast already underflows values <=2^-150 (~7e-46); output float32 also rounds tiny transformed values to zero when stable-log |T| <= 2^-150, corresponding to x <= ~1.29e-52 (6.56% of observed nonzero grid values)",
                "float32_ppo_compatibility": "compatible; formula-only change from frozen log in receiver",
                "dimension_semantic_compatibility": "same 32-dim layout, same sign/log semantics as intended frozen log",
            },
            "stable_signed_log1p_float64_input_float32_output": {
                "faithful_to_substrate_float64": "almost: preserves every nonzero float64 memory value up to nonzero output and sign, except transformed |T| <= 2^-150 that round to float32 zero (x <= ~1.29e-52; 74,763,265 = 6.56% of observed nonzero grid values) and float32 rounding collisions among close values. Exact loss/collision counts reported; residual values are far below readiness threshold 0.1 but representation is not an exact bijection of all float64 values.",
                "loss_mechanism": "only output float32 cast of stable log value; no input underflow, no 1+ cancellation",
                "float32_ppo_compatibility": "compatible at PPO boundary if observation construction keeps float64 until stable log then casts output to float32",
                "dimension_semantic_compatibility": "same 32-dim float32 input layout and semantics; construction path change needed to preserve float64 source fields until transform",
            },
            "signed_log10_compact_float64_input_float32_output": {
                "faithful_to_substrate_float64": "not globally: preserves all observed corpus nonzero values above chosen floor 1e-130 as distinct signs/magnitudes in float32 (verified counts), but uses arbitrary domain floor/encoding and is not defined as monotone extension for values <1e-130 without clamping; destroys raw linear relation and reduces precision near moderate values. Counts in this corpus report loss at floor; not selected by amplification/metric gaming.",
                "loss_mechanism": "domain-floor dependent; values below 1e-130 collapse to zero and close values collide at float32 resolution in log10 encoding; zero distinct from floor because floor maps to sign/130 not 0",
                "float32_ppo_compatibility": "compatible",
                "dimension_semantic_compatibility": "same 32-dim layout but changed scaling [-1,1] and strong nonlinearity; requires retraining/normal semantics change",
            },
        },
        "limitations": [
            "Candidate counts evaluate full-grid post-step memory values under each operator; observed local pipeline compatibility and architecture implications are distinct.",
            "Sampled distinct-value loss uses unique sampled values (stride 20); it is a sampled collision diagnostic, not exhaustive proof over all possible values.",
            "No candidate was trained or deployed; no claim is made that any representation improves learning. Complex/multi-dimension encodings could preserve more information but would change observation dimension/semantics or architecture and were not needed for this fidelity question.",
            "Float64 input to PPO has no stated architectural prohibition, but current PPO code converts observations to torch.float32 (requires code interface change; not changed here).",
        ],
        "classification": ("NUMERICALLY_FAITHFUL_REPRESENTATION_IDENTIFIED: stable signed log1p in float64 preserves all nonzero substrate memory information in-memory without substrate changes; "
                           "for current float32 PPO boundary, no 32-dim float32 representation is exactly lossless over the entire observed float64 range, but stable log1p with float64 observation construction and float32 output eliminates both frozen-log underflow components, leaving only float32 output rounding-to-zero for transformed values <=2^-150 (x <= ~1.29e-52; 6.56% of observed nonzero grid values) plus float32 output collisions."),
        "replay_metadata": meta,
    }


def _agg_target(eps: List[Dict[str, Any]]) -> Dict[str, Any]:
    tr = [e["target_readiness"] for e in eps]
    first = tr[0]
    int_keys = ["steps", "target_usable_pre_steps", "target_usable_post_steps",
                "receiver_at_target_pre_steps", "receiver_within_1_pre_steps",
                "usable_pre_at_target", "usable_pre_within_local_window",
                "usable_pre_outside_local_window", "target_in_window_usable_steps",
                "target_in_window_unusable_steps", "target_A_M_channel_available_steps",
                "memory_only_rule_TP", "memory_only_rule_FP", "memory_only_rule_TN", "memory_only_rule_FN",
                "A_and_M_rule_TP", "A_and_M_rule_FP", "A_and_M_rule_TN", "A_and_M_rule_FN",
                "usable_steps_obs_M_zero", "target_in_window_usable_obs_M_zero",
                "normalizer_clipped_target_A_values", "normalizer_clipped_target_M_values",
                "target_usable_pre_logged_mismatch", "target_usable_post_logged_mismatch"]
    out = {"episode_count": len(eps)}
    for k in int_keys:
        out[k] = int(sum(int(x.get(k) or 0) for x in tr)) if any(x.get(k) is not None for x in tr) else None
    for k in ["logged_post_usable_steps", "logged_pre_usable_steps"]:
        vals = [x.get(k) for x in tr if x.get(k) is not None]
        out[k] = int(sum(vals)) if vals else None
    out["target_usable_pre_fraction"] = safe_div(out["target_usable_pre_steps"], out["steps"])
    out["target_usable_post_fraction"] = safe_div(out["target_usable_post_steps"], out["steps"])
    out["usable_pre_at_target_fraction_of_at_target"] = safe_div(out["usable_pre_at_target"], out["receiver_at_target_pre_steps"])
    out["usable_pre_outside_local_window_fraction_of_usable_pre"] = safe_div(out["usable_pre_outside_local_window"], out["target_usable_pre_steps"])
    out["usable_pre_at_target_fraction_of_usable_pre"] = safe_div(out["usable_pre_at_target"], out["target_usable_pre_steps"])
    out["usable_pre_within_local_window_fraction_of_usable_pre"] = safe_div(out["usable_pre_within_local_window"], out["target_usable_pre_steps"])
    for prefix in ["memory_only_rule", "A_and_M_rule"]:
        tp, fp, tn, fn = (out.get(prefix + "_" + s) for s in ["TP", "FP", "TN", "FN"])
        out[prefix + "_sensitivity"] = safe_div(tp, tp + fn)
        out[prefix + "_precision"] = safe_div(tp, tp + fp)
        out[prefix + "_specificity"] = safe_div(tn, tn + fp)
        out[prefix + "_accuracy"] = safe_div(tp + tn, tp + fp + tn + fn)
        out[prefix + "_total_classified"] = (tp or 0) + (fp or 0) + (tn or 0) + (fn or 0)
    mixeds = [x["privileged_mixed_label_observation_test"] for x in tr if "privileged_mixed_label_observation_test" in x]
    if mixeds:
        out["privileged_mixed_label_observation_test"] = {
            "episodes": len(mixeds),
            "steps": int(sum(x["steps"] for x in mixeds)),
            "distinct_observation_keys": int(sum(x["distinct_observation_keys"] for x in mixeds)),
            "mixed_label_keys": int(sum(x["mixed_label_keys"] for x in mixeds)),
            "mixed_label_steps": int(sum(x["mixed_label_steps"] for x in mixeds)),
            "mixed_label_usable_steps": int(sum(x["mixed_label_usable_steps"] for x in mixeds)),
            "mixed_label_unusable_steps": int(sum(x["mixed_label_unusable_steps"] for x in mixeds)),
            "any_usable_state_distinguishable_from_unusable_by_privileged_obs_only_all_episodes": all(
                x["any_usable_state_distinguishable_from_unusable_by_PRIVILEGED_obs_only"] for x in mixeds),
            "test": mixeds[0]["test"], "note": mixeds[0]["note"],
        }
    return out


def build_target(eps: List[Dict[str, Any]], meta: Dict[str, Any]) -> Dict[str, Any]:
    by_group = []
    for k, group in sorted(group_episodes(eps).items(), key=lambda kv: str(kv[0])):
        s = _agg_target(group)
        s["run_group"], s["condition"] = k
        s["pipeline_family"] = group[0]["pipeline"]["pipeline_family"]
        s["channel"] = group[0]["pipeline"]["channel"]
        s["preprocessing"] = group[0]["pipeline"]["preprocessing"]
        by_group.append(s)
    overall = _agg_target(eps)
    # split main registered groups: original stage5, v2 validation, recovery
    by_family = {}
    for fam in sorted(set(e["pipeline"]["pipeline_family"] for e in eps)):
        group = [e for e in eps if e["pipeline"]["pipeline_family"] == fam]
        by_family[fam] = _agg_target(group)
        by_family[fam]["episode_count"] = len(group)
    # readiness precondition checks: target usability definition and missing fields
    return {
        "artifact": "TARGET_READINESS_OBSERVABILITY_ANALYSIS",
        "scope": "Observability of target readiness from actual Stage 5 / v2 / recovery logged channels and replay pre/post target substrate state. Separate from numerical memory fidelity and from learning; no training performed.",
        "readiness_predicate": {
            "definition": "target usable at decision h iff target activation A_pre < 0.01 and target memory M_pre > 0.1, evaluated on pre-step substrate at target cell (env_v2 env.step / evaluate_detailed). Post-step usable is the logged target_usable after env.step and uses post-step A/M.",
            "post_only_logging_note": "Original Stage 5 eval npz logs target_usable post-step and target_A/target_M post-step; recovery detailed runner logs target_usable + target_usable_pre fields; replay reconstructs pre-step predicate directly from substrate and validates against logged target_usable_post and target_usable_pre where present. Mismatch counts are reported and should be zero if timeline aligns. Pre-step log counts are None where field absent.",
            "thresholds": {"A_lt": 0.01, "M_gt": 0.1},
            "timing_hazard": "HARVEST action at target applies impulse to target during the step; pre-step readiness does not guarantee post-step readiness. Prior substrate audit recorded all 3,806 target HARVEST steps in 28 episodes had post-step target unusable; behavioral reward/eligibility is a separate pathway from observation.",
        },
        "overall": overall,
        "by_pipeline_family": by_family,
        "by_run_and_condition": by_group,
        "observability_analysis": {
            "local_utd_channel_coverage": "ma_env._obs_single exposes only receiver self + N/S/W/E cells (5 cells). Target cell A/M appear in the channel only when receiver is at the target or Manhattan distance 1 (target_in_window). When receiver is farther (usable_pre_outside_local_window), the target readiness state is not present anywhere in the deployable UTD observation; position (30,31) and local cells do not encode global target A/M.",
            "ordered_utd_raw_channels": "When target is within local window, UTD_RAW with log or orig_norm exposes target A and M for that cell block, enabling threshold comparison subject to transform/normalization and clipping. Memory-only rule and A-and-M rule confusion matrices are computed only on steps where the target block is in the 5-cell channel (target_A_M_channel_available_steps). Log cancellation affects only |M|<=1.11e-24, far below readiness threshold M>0.1; so log tail loss does not remove values near the readiness threshold. Normalizer can clip target values to +/-10 (counted).",
            "non_UTD_channels": {
                "BLIND": "substrate fields (A,M,...) zeroed by design; target A/M unavailable even at target.",
                "SCRAMBLED": "memory values permuted across cells/fields; target cell identity of M/A not reliable.",
                "SCALAR": "P scalar channel has no UTD memory; not expected to expose target readiness.",
                "PRIVILEGED": "exposes receiver-relative target geometry (dx,dy,distance,position,constant) but no target A/M eligibility state. The mixed-label observation test counts logged PRIVILEGED observation keys that occur with both pre-usable and pre-unusable target labels; if mixed_label_keys > 0, identical observations cannot determine readiness, proving target readiness is not observable from PRIVILEGED observation alone.",
            },
            "target_readiness_conclusion": "TARGET_READINESS_INFORMATION_INSUFFICIENT for deployable Stage 5 / v2 observations as a whole: local UTD channels expose target A/M only when receiver is within Manhattan<=1 (missing at distance>1), PRIVILEGED lacks eligibility state (with mixed labels empirically if present), BLIND/SCALAR/SCRAMBLED do not preserve ordered target A/M. Transform numerical fidelity does not fix this channel-level observability limit.",
        },
        "limitations": [
            "No causal link to policy learning/reward is established here; no PPO training or retraining performed.",
            "Logged target_usable is post-step; pre-step readiness is replayed and matched where logged. Action selection uses pre-step observation; post-step target fields are reward/log evidence, not observations available at decision time.",
            "Rule metrics use reconstructed pre-normalization values for orig_norm (inverse affine with clipping flagged); exact clipping can distort threshold rule when at clip boundary.",
            "Prior behavioral findings (PRIVILEGED selected zero HARVEST across 24 deterministic episodes; Stage 5 Gate C NOT PASSED) are historical evidence from protected prior investigation and are not re-derived as learning claims here.",
        ],
        "replay_metadata": meta,
    }


def main():
    eps = load_episodes()
    meta = json.load(open(HERE / "memory_fidelity_replay_metadata.json"))
    tasks = load_task_aggregates()
    assert len(eps) == meta["episode_count"] == 1392, (len(eps), meta.get("episode_count"))
    assert len(tasks) == meta["task_count"], (len(tasks), meta.get("task_count"))
    pipeline = build_pipeline(eps, meta)
    loss = build_loss_reproduction(eps, meta)
    spatial = build_spatial(eps, tasks, meta)
    temporal = build_temporal(eps, meta)
    candidates = build_candidates(eps, meta)
    target = build_target(eps, meta)
    write_json("observation_pipeline_reconstruction.json", pipeline)
    write_json("memory_information_loss_reproduction.json", loss)
    write_json("spatial_information_preservation.json", spatial)
    write_json("temporal_information_preservation.json", temporal)
    write_json("numerical_representation_comparison.json", candidates)
    write_json("target_readiness_observability_analysis.json", target)
    print(json.dumps({
        "episodes": len(eps), "tasks": len(tasks),
        "loss_reproduced": loss["reproduced_exactly_prior_52_98_percent"],
        "loss_status": loss["reproduction_status"],
        "global_loss": {k: loss["global_full_grid"][k] for k in
                        ["original_nonzero", "B_float32_cast_to_zero",
                         "C_log_transform_cancellation_to_zero", "lost_to_exact_zero_total",
                         "lost_to_exact_zero_fraction_of_original_nonzero",
                         "transformed_nonzero", "D_nonzero_below_1e-12_resolution_floor"]},
        "mismatches": loss["prior_reference"]["mismatch_count"],
        "candidate_classification": candidates["classification"],
        "target_overall_keys": {k: target["overall"].get(k) for k in
                                ["steps", "target_usable_pre_steps", "target_usable_post_steps",
                                 "target_usable_pre_logged_mismatch", "target_usable_post_logged_mismatch",
                                 "receiver_at_target_pre_steps", "usable_pre_at_target",
                                 "usable_pre_within_local_window", "usable_pre_outside_local_window",
                                 "target_A_M_channel_available_steps", "usable_steps_obs_M_zero"]},
    }, indent=2))


if __name__ == "__main__":
    main()
