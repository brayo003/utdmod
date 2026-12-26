"""Constants and numerical representations for the Stage 5 memory-observation correction experiment.

Isolated experimental code.  The original Stage 5 modules are imported read-only
and are never modified by this package.
"""
from __future__ import annotations

import math
from typing import Dict, Tuple

import numpy as np

# New experimental run configuration (registered before any training in this task).
EXPERIMENT_ID = "stage5_memory_observation_correction_v1"
EXPERIMENT_VERSION = "1.0"
EXPERIMENT_DATE = "2026-12-25"

HERE = __import__("pathlib").Path(__file__).resolve().parent
OUT_ROOT = HERE.parent
WORK = OUT_ROOT.parents[2]  # .../multi_agent/comprehensive_resolution
RESEARCH_ROOT = OUT_ROOT.parents[4]
RESULTS_ROOT = WORK / "results"

# Original Stage 5 constants (preserved, not redefined).
TRAIN_EPISODES_PER_SEED = 24
TRAIN_DISTANCE_CYCLE = [6, 3, 6]
TRAIN_CONFIG_IDS = [f"C{i}" for i in range(1, 9)]
VALIDATION_CONFIG_IDS = [f"C{i}v" for i in range(1, 9)]
EVAL_DISTANCE_PRIMARY = 6

# Independent matched training seeds for this experiment.  Disjoint from
# original Stage 5 training seeds 951001..951008, pilot v2 seeds 952001..,
# original evaluation base 970000, and pilot v2 evaluation seeds.
EXPERIMENT_SEEDS = [953001, 953002, 953003, 953004,
                    953005, 953006, 953007, 953008]
ARM_SEEDS = {seed: seed for seed in EXPERIMENT_SEEDS}
EVAL_SEED_BASE = 971000  # original C1..C8 deterministic evaluation configs
EVAL_VALIDATION_SEED_BASE = 972000  # held-out C1v..C8v evaluation configs

# Observation layout of the original Stage 5 UTD_RAW frame.
FRAME_DIM = 32
BLOCK_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")
MEMORY_OFFSET_IN_BLOCK = 1
LOCAL_CELL_OFFSETS = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))  # self,N,S,W,E
M_INDICES_H1 = tuple(b * 6 + MEMORY_OFFSET_IN_BLOCK for b in range(5))
NON_M_INDICES_H1 = tuple(i for i in range(FRAME_DIM) if i not in M_INDICES_H1)

# Original frozen sign-log formula (the intended numerical operator, float32 input).
FROZEN_LOG_EPS = 1e-8
FROZEN_LOG_DIV = 8.0
# Stable signed log10(1 + |x|/eps)/8 = sign*log1p(|x|/eps)/(8 ln 10).
STABLE_LOG1P_DENOM = FROZEN_LOG_DIV * math.log(10.0)
# Range-matched alternative scaling: eps chosen near the float32 zero boundary
# so nonzero float64 memory values in the observed corpus map above 2^-149.
RANGE_MATCHED_EPS = 2.0 ** -153

PRIMARY_REPRESENTATION = "stable_signed_log1p_eps1e8_f64_to_f32"
RANGE_MATCHED_REPRESENTATION = "stable_signed_log1p_eps2^-153_f64_to_f32"
SQRT_REPRESENTATION = "signed_sqrt_log1p_eps1e8_f64_to_f32"


def stable_signed_log1p_f64(x: np.ndarray, eps: float = FROZEN_LOG_EPS,
                            denom: float = STABLE_LOG1P_DENOM) -> np.ndarray:
    """Stable odd monotone signed log1p evaluated in float64, no 1+tiny cancellation."""
    arr = np.asarray(x, dtype=np.float64)
    return np.sign(arr) * np.log1p(np.abs(arr) / float(eps)) / float(denom)


def inverse_stable_signed_log1p(t: np.ndarray, eps: float = FROZEN_LOG_EPS,
                                denom: float = STABLE_LOG1P_DENOM) -> np.ndarray:
    """Exact real inverse of stable_signed_log1p_f64."""
    arr = np.asarray(t, dtype=np.float64)
    return np.sign(arr) * float(eps) * np.expm1(np.abs(arr) * float(denom))


def corrected_memory_transform(x: np.ndarray, representation: str = PRIMARY_REPRESENTATION) -> np.ndarray:
    """Return the corrected float32 memory observation for exact float64 memory x."""
    arr = np.asarray(x, dtype=np.float64)
    if representation == PRIMARY_REPRESENTATION:
        return stable_signed_log1p_f64(arr, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM).astype(np.float32)
    if representation == RANGE_MATCHED_REPRESENTATION:
        return stable_signed_log1p_f64(arr, RANGE_MATCHED_EPS, STABLE_LOG1P_DENOM).astype(np.float32)
    if representation == SQRT_REPRESENTATION:
        base = stable_signed_log1p_f64(arr, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
        return (np.sign(base) * np.sqrt(np.abs(base))).astype(np.float32)
    raise ValueError(f"unknown representation {representation!r}")


def frozen_log_f32(x32: np.ndarray) -> np.ndarray:
    """Actual frozen sign-log operator: float64 formula after float32 input cast, cast to f32."""
    arr32 = np.asarray(x32, dtype=np.float32)
    arr = arr32.astype(np.float64)
    out = np.sign(arr) * np.log10(1.0 + np.abs(arr) / FROZEN_LOG_EPS) / FROZEN_LOG_DIV
    return out.astype(np.float32)


def stable_log1p_from_f32(x32: np.ndarray) -> np.ndarray:
    arr = np.asarray(x32, dtype=np.float32).astype(np.float64)
    return (np.sign(arr) * np.log1p(np.abs(arr) / FROZEN_LOG_EPS) / STABLE_LOG1P_DENOM).astype(np.float32)


def inverse_representation(t: np.ndarray, representation: str) -> np.ndarray:
    arr = np.asarray(t, dtype=np.float64)
    if representation == PRIMARY_REPRESENTATION:
        return inverse_stable_signed_log1p(arr, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
    if representation == RANGE_MATCHED_REPRESENTATION:
        return inverse_stable_signed_log1p(arr, RANGE_MATCHED_EPS, STABLE_LOG1P_DENOM)
    if representation == SQRT_REPRESENTATION:
        sq = np.sign(arr) * np.square(arr)  # undo sqrt
        return inverse_stable_signed_log1p(sq, FROZEN_LOG_EPS, STABLE_LOG1P_DENOM)
    raise ValueError(representation)
