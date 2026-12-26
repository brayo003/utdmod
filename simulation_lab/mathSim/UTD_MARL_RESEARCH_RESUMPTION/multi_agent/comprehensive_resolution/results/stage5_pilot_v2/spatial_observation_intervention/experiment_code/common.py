"""Constants and observation-transform helpers for the Stage 5 Spatial
Observation Intervention experiment.

All code lives inside this isolated experiment directory.  Original Stage 5
modules are imported read-only and are never modified.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, Sequence, Tuple

import numpy as np

EXPERIMENT_ID = "stage5_spatial_observation_intervention_v1"
EXPERIMENT_VERSION = "1.0"
EXPERIMENT_DATE = "2026-12-26"

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[2]  # .../multi_agent/comprehensive_resolution
RESEARCH_ROOT = OUT.parents[4]
RESULTS_ROOT = WORK / "results"

# Original Stage 5 constants (preserved, NOT redefined).
TRAIN_EPISODES_PER_SEED = 24
TRAIN_DISTANCE_CYCLE = [6, 3, 6]
TRAIN_CONFIG_IDS = [f"C{i}" for i in range(1, 9)]
VALIDATION_CONFIG_IDS = [f"C{i}v" for i in range(1, 9)]
HORIZON = 800
FRAME_DIM = 32

# Independent matched seeds for this experiment.  Disjoint from original
# Stage 5 seeds 951001..951008, pilot 952001.., memory-correction 953001..,
# original eval base 970000, memory-correction 971000/972000.
EXPERIMENT_SEEDS = [954001, 954002, 954003, 954004,
                    954005, 954006, 954007, 954008]
EVAL_SEED_BASE = 973000           # original C1..C8 configurations
EVAL_VALIDATION_SEED_BASE = 974000  # held-out C1v..C8v configurations

ARM_A = "ARM_A_ORIGINAL_FIVE_CELL"
ARM_B = "ARM_B_DIRECTIONAL_FIELD"
ARMS = [ARM_A, ARM_B]

# Directional/field-based intervention (Arm B): 5 substrate fields x 4 cardinal
# neighbour contrasts appended to the original 32-dim frame.
DIR_FIELDS: Tuple[str, ...] = ("A", "M", "D", "B", "S")
DIR_FIELD_INDICES: Tuple[int, ...] = (0, 1, 2, 3, 4)
DIRECTIONS: Tuple[str, ...] = ("N", "S", "W", "E")
# Block order in the original frame is (self, N, S, W, E).
DIR_BLOCK_INDICES: Tuple[int, ...] = (1, 2, 3, 4)
DIR_OFFSETS: Tuple[Tuple[int, int], ...] = ((0, -1), (0, 1), (-1, 0), (1, 0))
DIR_DIM = len(DIR_FIELDS) * len(DIRECTIONS)  # 20
OBS_DIM_B = FRAME_DIM + DIR_DIM              # 52

FROZEN_LOG_EPS = 1e-8
FROZEN_LOG_DIV = 8.0

# Reward coefficients / sensor geometry preserved (for documentation checks).
REWARD_COEFFICIENTS = {
    "reward_resource": 1.0,
    "reward_degradation": -0.5,
    "reward_recovery": 0.3,
    "reward_survival": 0.01,
    "harvest_yield": 0.1,
}
TARGET_USABLE_RULE = "A < 0.01 and M > 0.1 (pre-step target state)"
GATE_C_ORACLE_TOTAL = 196.47
GATE_C_THRESHOLD = 98.24
GATE_C_SEEDS_REQUIRED = 4


def frozen_sign_log(values: np.ndarray) -> np.ndarray:
    """Frozen Stage 5 sign-log operator applied to signed differences.

    T(x) = sign(x) * log10(1 + |x| / 1e-8) / 8, evaluated in float64 and
    returned as float32.  Monotone odd transform: preserves sign and relative
    ordering while compressing large field magnitudes.
    """
    arr = np.asarray(values, dtype=np.float64)
    out = np.sign(arr) * np.log10(1.0 + np.abs(arr) / FROZEN_LOG_EPS) / FROZEN_LOG_DIV
    return out.astype(np.float32)


def directional_contrast_features(frame32: np.ndarray) -> np.ndarray:
    """Compute the 20 directional contrast features from a raw 32-dim frame.

    The frame is the original UTD local construction: five 6-entry blocks
    (self, N, S, W, E), each block holding (A, M, D, B, S, resource_norm),
    followed by normalised (x, y) position.  For each substrate field f in
    (A, M, D, B, S) and each cardinal direction d in (N, S, W, E), the feature
    is frozen_sign_log(neighbour_value[f] - self_value[f]).  Only the current
    frame's 5-cell local fields are read; resource, position, global state,
    target coordinates and target-readiness labels are never accessed.

    Ordering is field-major, direction-minor:
        [A/N, A/S, A/W, A/E, M/N, ..., S/E]  (20 features).
    """
    arr = np.asarray(frame32, dtype=np.float32)
    if arr.shape != (FRAME_DIM,):
        raise ValueError(f"expected ({FRAME_DIM},) frame, got {arr.shape}")
    blocks = arr[:30].reshape(5, 6)
    out = np.empty((len(DIR_FIELD_INDICES), len(DIRECTIONS)), dtype=np.float32)
    for i, fi in enumerate(DIR_FIELD_INDICES):
        self_val = np.float64(blocks[0, fi])
        for j, bi in enumerate(DIR_BLOCK_INDICES):
            diff = np.float64(blocks[bi, fi]) - self_val
            out[i, j] = frozen_sign_log(np.asarray([diff], dtype=np.float64))[0]
    return out.reshape(DIR_DIM).astype(np.float32)


def directional_features_batch(frames32: np.ndarray) -> np.ndarray:
    """Vectorised directional contrast features for frames shape (N, 32)."""
    arr = np.asarray(frames32, dtype=np.float32)
    if arr.ndim != 2 or arr.shape[1] != FRAME_DIM:
        raise ValueError(f"expected (N, {FRAME_DIM}), got {arr.shape}")
    n = arr.shape[0]
    blocks = arr[:, :30].reshape(n, 5, 6)
    out = np.empty((n, len(DIR_FIELD_INDICES), len(DIRECTIONS)), dtype=np.float32)
    for i, fi in enumerate(DIR_FIELD_INDICES):
        self_val = blocks[:, 0, fi].astype(np.float64)
        for j, bi in enumerate(DIR_BLOCK_INDICES):
            diff = blocks[:, bi, fi].astype(np.float64) - self_val
            out[:, i, j] = frozen_sign_log(diff)
    return out.reshape(n, DIR_DIM)


def directional_feature_names() -> Tuple[str, ...]:
    return tuple(f"d_{field}_{direction}" for field in DIR_FIELDS for direction in DIRECTIONS)


def observation_layout() -> Dict[str, object]:
    names = []
    block_names = ("self", "N", "S", "W", "E")
    field_names = ("A", "M", "D", "B", "S", "resource")
    for b in block_names:
        for f in field_names:
            names.append(f"{b}_{f}")
    names.extend(("pos_x", "pos_y"))
    names.extend(directional_feature_names())
    return {
        "arm_a_dim": FRAME_DIM,
        "arm_b_dim": OBS_DIM_B,
        "arm_a_feature_names": names[:FRAME_DIM],
        "arm_b_original_prefix_feature_names": names[:FRAME_DIM],
        "new_directional_feature_names": list(directional_feature_names()),
        "feature_names_full": names,
    }
