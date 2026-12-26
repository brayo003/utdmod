"""Frozen Stage 5 constants (registered in manifests/stage5_execution_manifest.json)."""
from __future__ import annotations

from typing import List

CONDITIONS: List[str] = [
    "A_H1", "A_H3", "A_H5", "B_H1", "C_H1", "C_H5", "E_H1", "F_H5",
]
PRIMARY_CONDITION = "A_H1"
TRAINING_SEEDS: List[int] = [951001, 951002, 951003, 951004,
                             951005, 951006, 951007, 951008]
TRAIN_EPISODES_PER_SEED = 24
TRAIN_DISTANCE_CYCLE = [6, 3, 6]
EVAL_DISTANCE_PRIMARY = 6
EVAL_DISTANCE_SECONDARY = 3
EVAL_SEED_BASE = 970000

PPO_CONFIG = {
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

# Preserved historical Stage 4 reference values
STAGE4_ORACLE_TOTAL = 156.22
STAGE4_ODLGS_RAW_TOTAL = 156.22
STAGE4_ODLGS_RAW_RECOVERY = 148.22
STAGE4_ODLGS_RAW_HARVEST = 0.0
GATE_C_TOTAL_FRACTION = 0.50
GATE_C_TOTAL_THRESHOLD = 78.11
GATE_C_TOTAL_SEEDS_REQUIRED = 4

# Stage 5 harvest-capable oracle reference (from pre-training calibration)
ORACLE_ID = "STAGE5_HARVEST_ORACLE_V1"
ORACLE_POLICY = {"name": "harvest_then_rest_k250",
                 "kind": "harvest_then_rest", "k": 250}
ORACLE_REF_HARVEST = 25.0
ORACLE_REF_TOTAL = 196.47007525674815
ORACLE_REF_RECOVERY = 163.4703892216176
PRACTICAL_MARGIN_FRACTION = 0.10
PRACTICAL_MARGIN = 2.5
QUALIFYING_SEEDS_REQUIRED = 7
N_SEEDS = 8
ALPHA = 0.05
BOOTSTRAP_SEED = 20261223
BOOTSTRAP_N = 10000

# Ordered primary comparisons (fixed-sequence gatekeeping)
ORDERED_PRIMARIES = [
    {"id": "P1", "name": "primary_harvest_A_H1",
     "description": "A_H1 harvest reward >= practical margin in >=7/8 seeds (exact binomial)"},
    {"id": "P2", "name": "retention_A_H5_gt_F_H5",
     "description": "A_H5 harvest reward > F_H5 temporal-shuffled control (paired sign-flip)"},
    {"id": "P3", "name": "utd_A_H1_gt_scalar_B_H1",
     "description": "A_H1 harvest reward > B_H1 scalar control (paired sign-flip)"},
]
