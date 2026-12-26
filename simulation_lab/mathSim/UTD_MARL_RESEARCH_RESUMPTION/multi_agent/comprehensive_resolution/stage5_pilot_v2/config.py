"""Versioned Stage 5 corrective pilot configuration (v2.0).

This module is additive.  It does not modify original Stage 5 code, results,
substrate equations, historical coefficients, or protected evidence.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

WORK = Path(__file__).resolve().parent.parent
RESULTS_DIR = WORK / "results"
PILOT_ROOT = RESULTS_DIR / "stage5_pilot_v2"
PILOT_VERSION = "stage5_pilot_v2.1"
PILOT_DATE = "2026-12-23"

# Independent pilot training seeds (distinct from original Stage 5 951001..951008)
PILOT_SEEDS: List[int] = [952001, 952002, 952003]
TRAIN_CONFIG_IDS: List[str] = [f"C{i}" for i in range(1, 9)]
VALIDATION_CONFIG_IDS: List[str] = [f"C{i}v" for i in range(1, 9)]
TRAIN_DISTANCE_CYCLE = [6, 3, 6]
HORIZON = 800
DWELL = 400
TOTAL_STEPS = 1200

PPO_CONFIG: Dict[str, Any] = {
    "hidden_dim": 64,
    "n_actions": 6,
    "lr": 3e-4,
    "gamma": 0.99,
    "lam": 0.95,
    "clip_epsilon": 0.2,
    "entropy_coeff": 0.01,
    "value_coeff": 0.5,
    "grad_clip": 0.5,
    "epochs": 4,
    "mini_batch_size": 128,
    "advantage_estimator": "gae",
}

# Corrective intervention registry (versioned, traceable)
INTERVENTIONS: List[Dict[str, Any]] = [
    {
        "id": "V2-I1",
        "name": "target_only_harvest_reward",
        "factor": "reward",
        "original": "harvest reward 0.1 per HARVEST action at any cell",
        "corrected": "harvest reward credited only when receiver post-step position == target; "
                     "survival, degradation and recovery terms and all environment dynamics unchanged",
        "reason": "Original reward makes off-target HARVEST a dominant local optimum (80.0 reward "
                  "for 800 in-place harvests vs 8.0 survival), while all original Stage 5 "
                  "conditions earned harvest away from target and A_H1 achieved 0/64 discovery.",
        "expected_effect": "Eliminates off-target harvest reward local optimum; preserves intended "
                           "Gate C target exploitation objective.",
    },
    {
        "id": "V2-I2",
        "name": "log_preprocessing_no_per_block_normalizer",
        "factor": "observation_preprocessing",
        "original": "per-feature (per block x field) running mean/std normalization in float32",
        "corrected": "frozen monotonic sign-log transform T(x)=sign(x)*log10(1+|x|/1e-8)/8 "
                     "applied per substrate field; resource and position retained; no per-block "
                     "mean subtraction; identity scaler",
        "reason": "Per-block running statistics inject block-specific offsets/bias and float32 "
                  "mean subtraction cancels tiny UTD fields; local gradient direction accuracy "
                  "collapses from 1.00 (raw UTD A field) to ~0.33 after original normalization.",
        "expected_effect": "Preserves local spatial gradient direction and relative magnitude "
                           "for all substrate fields without privileged information.",
    },
    {
        "id": "V2-I3",
        "name": "target_distance_potential_shaping",
        "factor": "reward_credit_assignment",
        "original": "no dense target-approach signal; survival 0.01 everywhere and target-only "
                    "harvest/recovery only after reaching target",
        "corrected": "add potential-based shaping r_shape = c*(d_pre - d_post), c=0.10, where d is "
                     "Manhattan distance from receiver to target (target coordinate is environment "
                     "reward state only, never an observation input)",
        "reason": "Pilot 2 exploratory run under V2-I1+V2-I2: PRIVILEGED, UTD_RAW, SCALAR and BLIND "
                  "all failed to learn (0/8 validation discoveries; target-only reward ~8.00), "
                  "because the sparse target-only reward gives no dense credit for approaching "
                  "the target within the 24-episode PPO budget. This is a credit-assignment "
                  "blocker, not evidence about observation information.",
        "expected_effect": "Provides dense target-approach credit while preserving target-only "
                           "harvest reward; should enable learning for conditions whose observation "
                           "contains target direction (PRIVILEGED, UTD_RAW, SCALAR) and not for "
                           "BLIND/SCRAMBLED controls. UTD advantage is still tested via matched "
                           "controls on held-out validation configs.",
    },
]

# Dense potential-shaping coefficient (V2-I3); used only by reward modes that include shaping.
TARGET_SHAPING_COEFF = 0.10

CONDITIONS: Dict[str, Dict[str, Any]] = {
    "UTD_RAW": {"channel": "utd_raw", "preprocessing": "log", "H": 1,
                "description": "UTD raw fields, corrected log preprocessing, target-only harvest reward"},
    "SCALAR": {"channel": "scalar_raw", "preprocessing": "log", "H": 1,
               "description": "Scalar P raw channel, corrected log preprocessing, target-only harvest reward"},
    "BLIND": {"channel": "utd_blind", "preprocessing": "log", "H": 1,
              "description": "UTD substrate fields zeroed (resource+position retained), corrected reward"},
    "SCRAMBLED": {"channel": "utd_scrambled_fixed", "preprocessing": "log", "H": 1,
                  "description": "Registered fixed spatial block permutation, corrected reward"},
    "SCRAMBLED_RANDOM": {"channel": "utd_scrambled_random", "preprocessing": "log", "H": 1,
                         "description": "Per-decision random spatial block permutation control, corrected reward"},
    "PRIVILEGED": {"channel": "privileged", "preprocessing": "identity", "H": 1,
                   "description": "Diagnostic control: target delta + distance explicitly supplied"},
    "UTD_RAW_ORIG_NORM": {"channel": "utd_raw", "preprocessing": "orig_norm", "H": 1,
                          "description": "Isolation control: corrected reward, original per-feature normalizer"},
    "SCALAR_ORIG_NORM": {"channel": "scalar_raw", "preprocessing": "orig_norm", "H": 1,
                         "description": "Isolation control: corrected reward, original scalar per-feature normalizer"},
}

REWARD_MODES = ("original", "target_harvest_only", "target_harvest_shaped")


def validation_configs_from_train(train_configs: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Construct held-out validation configs by central reflection (x,y)->(31-x,31-y).

    Distances are preserved; target/start/park coordinates are new and were never
    used in training or configuration selection.
    """
    out: Dict[str, Dict[str, Any]] = {}
    for cid in sorted(train_configs):
        c = train_configs[cid]
        def refl(p):
            return [31 - int(p[0]), 31 - int(p[1])]
        out[cid + "v"] = {
            "id": cid + "v",
            "source_config": cid,
            "transform": "central_reflection_x_y_to_31_minus",
            "target": refl(c["target"]),
            "start_distance_6": refl(c["start_distance_6"]),
            "start_distance_3": refl(c["start_distance_3"]),
            "park": refl(c["park"]),
        }
    return out
