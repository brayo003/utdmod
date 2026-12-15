"""
Phase 14I configuration.

Imports production constants from the Phase 14 adapter. Defines Stage A–D
parameters, comparison baselines, and protected-path lists for manifest
integrity checks.

No production values are modified here.
"""
from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_MA = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_MA)
_PHASE14 = os.path.join(_MA, "phase14_autonomous_discovery")
_PHASE14G = os.path.join(_MA, "phase14g_temporally_correlated_exploration")
_PHASE14F = os.path.join(_MA, "phase14f_forensic_audit")
_PHASE14H = os.path.join(_MA, "phase14h_recurrent_autonomous_discovery")
_PHASE14GM = os.path.join(_MA, "phase14g_postmortem")
_PPO = os.path.join(
    _MA, "comparative_stigmergy", "phase12b_forensic_audit", "ppo_repair")

for _p in (_PHASE14, _PHASE14H, _PPO, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import phase14_env as E  # noqa: E402
import phase14h_config as H  # noqa: E402  (reuse architecture constants)

# ------------------------------------------------------------------ paths
PHASE14_DIR = _PHASE14
PHASE14G_DIR = _PHASE14G
PHASE14F_DIR = _PHASE14F
PHASE14H_DIR = _PHASE14H
PHASE14GM_DIR = _PHASE14GM
PPO_DIR = _PPO
PROJECT_ROOT = _ROOT
HERE = _HERE

# ------------------------------------------------------------------ production constants (read-only)
STEPS = int(E.STEPS)                # 800
GRID = tuple(E.GRID)
OBS_DIM = int(E.OBS_DIM)           # 32
N_ACTIONS = int(E.N_ACTIONS)       # 6
HARVEST = int(E.HARVEST)           # 0
REST = int(E.REST)                 # 1
GAIN_EPS = float(E.GAIN_EPS)       # 0.01

REWARD_RECOVERY = 0.3              # p12_common.py:50 — not redefined, cited
REWARD_SURVIVAL = 0.01
IMPULSE_PER_HARVEST = 0.12         # p12_common.py:45
ELIGIBILITY_A_THRESHOLD = 0.01    # sce_env.py:222
ELIGIBILITY_M_THRESHOLD = 0.1     # sce_env.py:222
MEMORY_FORMATION_THRESHOLD = 0.012 # java_faithful_substrate.py memoryFormationThreshold

# ------------------------------------------------------------------ experiment geometry
TRAIN_GEOMETRY = H.TRAIN_GEOMETRY   # "center_patch"
TRAIN_START = H.TRAIN_START         # ((16, 16),)
HELD_OUT_GEOMETRIES = H.HELD_OUT_GEOMETRIES

# ------------------------------------------------------------------ Stage A positive control
# 300 HARVEST then 150 REST, well above both empirical thresholds (~250 harvest, ~84 rest).
STAGE_A_HARVEST_STEPS = 300
STAGE_A_REST_STEPS = 150
STAGE_A_SEEDS = (0,)               # single seed; deterministic scripted schedule

# ------------------------------------------------------------------ architecture (reuse Phase 14H)
HIDDEN_DIM = H.HIDDEN_DIM          # 64
LSTM_LAYERS = H.LSTM_LAYERS        # 1
GAMMA = H.GAMMA                    # 0.995
LAM = H.LAM                        # 1.0
LEARNING_RATE = H.LEARNING_RATE    # 3e-4
CLIP_EPSILON = H.CLIP_EPSILON      # 0.2
ENTROPY_COEFF = H.ENTROPY_COEFF    # 0.01
VALUE_LOSS_WEIGHT = H.VALUE_LOSS_WEIGHT  # 1.0
GRAD_CLIP = H.GRAD_CLIP            # 0.5
PPO_EPOCHS = H.PPO_EPOCHS          # 4
CHECKPOINT_EVERY = H.CHECKPOINT_EVERY  # 8

# ------------------------------------------------------------------ Stage B sequence generation
STAGE_B_UPDATES = 40
STAGE_B_SEEDS = (0, 1, 2)
QUALIFYING_REST = 76               # confirmed threshold (Phase 14F)

# Approach B1: state-conditional REST bias
# Boost log-probability of REST by this additive amount when M > M_BOOST_THRESHOLD.
# Applied as logit addition before sampling; not used in the PPO ratio denominator.
B1_M_BOOST_THRESHOLD = 0.05       # M value above which REST is boosted
B1_LOGIT_BOOST = 2.0              # additive logit boost (~7.4× probability multiplier)
B1_ANNEAL_START_UPDATE = 20       # begin annealing at this update
B1_ANNEAL_END_UPDATE = 40         # fully removed by this update (boost=0)

# Approach B2: duration-parameterized actions
# Policy selects (action, duration) where duration ∈ {1, 8, 16, 32, 64, 128}.
# The environment executes the action for that many steps. Policy sees only
# the observation at the decision boundary (not at each intermediate step).
B2_DURATIONS = (1, 8, 16, 32, 64, 128)
B2_N_DURATIONS = len(B2_DURATIONS)
B2_GAMMA_EFF_PER_DUR = {
    d: float(GAMMA ** d) for d in B2_DURATIONS
}

# ------------------------------------------------------------------ Stage C credit analysis
# Uses real Phase 14G b1_sticky_095 recovery traces (293 events, verified).
# Path to raw trajectory data from Phase 14G.
PHASE14G_B1_STICKY_095_RAW = os.path.join(
    _PHASE14G, "results", "raw", "b1_sticky_095.json")
PHASE14G_TRACES_DIR = os.path.join(_PHASE14G, "results", "traces")

# Credit diagnostic parameters.
STAGE_C_LOOKBACK = 400             # steps before recovery to track advantage propagation
STAGE_C_EV_THRESHOLD = 0.0        # EV below this triggers "critic failure" flag

# ------------------------------------------------------------------ Stage D learning
STAGE_D_UPDATES = 40
STAGE_D_SEEDS = (0, 1, 2)
# Which Stage B approach to use as the exploration assistance in Stage D.
# Set at run time based on Stage B results (whichever generated qualifying sequences).
STAGE_D_EXPLORATION = "B1"        # default; override via run_phase14i.py --stage_d_exploration

# ------------------------------------------------------------------ evaluation
REST_BINS = H.REST_BINS
EVAL_CONDITIONS = H.EVAL_CONDITIONS

# ------------------------------------------------------------------ historical baselines
HISTORICAL = {
    "phase14_feedforward_ppo": {"mean_total": 59.31, "recovery": 0.0},
    "phase14g_final": {"mean_total": 34.67, "recovery": 0.0},
    "phase14h_recurrent_ppo": {
        "mean_total": 87.995, "recovery": 0.0,
        "note": "Collapsed to pure HARVEST at evaluation across all 3 seeds"},
    "local_harvest": {"mean_total": 87.9954, "recovery": 0.0},
    "phase12d_scripted_self_return": {
        "learned": False,
        "per_agent_gain_over_local": 35.98517872626584,
        "population_mean_gain_a": 45.581393201419274,
    },
}

# ------------------------------------------------------------------ result directories
RESULTS = os.path.join(_HERE, "results")
DIRS = {
    "raw": os.path.join(RESULTS, "raw"),
    "traces": os.path.join(RESULTS, "traces"),
    "checkpoints": os.path.join(RESULTS, "checkpoints"),
    "logs": os.path.join(RESULTS, "logs"),
    "evaluations": os.path.join(RESULTS, "evaluations"),
}

# ------------------------------------------------------------------ protected files
PRODUCTION_FILES = H.PRODUCTION_FILES  # inherits the same production path list
PHASE14_FILES = H.PHASE14_FILES
PHASE14G_SOURCE = H.PHASE14G_SOURCE
PHASE14F_FILES = H.PHASE14F_FILES

PHASE14H_SOURCE = (
    os.path.join(_PHASE14H, "phase14h_config.py"),
    os.path.join(_PHASE14H, "phase14h_architecture.py"),
    os.path.join(_PHASE14H, "phase14h_trainer.py"),
    os.path.join(_PHASE14H, "phase14h_evaluation.py"),
    os.path.join(_PHASE14H, "PHASE14H_REPORT.md"),
    os.path.join(_PHASE14H, "PHASE14H_SUMMARY.json"),
    os.path.join(_PHASE14H, "PHASE14H_MANIFEST.json"),
    os.path.join(_PHASE14H, "PHASE14H_DIAGNOSTICS.json"),
)

SOURCE_FILES = (
    "PHASE14I_PRELIMINARY_AUDIT.md",
    "phase14i_config.py",
    "phase14i_positive_control.py",
    "phase14i_sequence_generation.py",
    "phase14i_credit_analysis.py",
    "phase14i_learning.py",
    "phase14i_evaluation.py",
    "phase14i_tests.py",
    "run_phase14i.py",
)

PROHIBITIONS = (
    "no change to production UTD activation/memory/decay equations",
    "no change to production recovery eligibility conditions",
    "no change to production resource regeneration",
    "no change to production reward coefficients",
    "no special reward for depositing substrate",
    "no resting bonus",
    "no cooperation bonus",
    "no artificial activation-progress reward",
    "no modified recovery thresholds",
    "no manually prescribed dwell duration in learning stages",
    "no oracle action schedule in learning stages",
    "no sticky-action wrapper as the learned policy",
    "no claim of autonomous discovery from externally forced sequences",
)


def protected_paths():
    return (tuple(PRODUCTION_FILES) + tuple(PHASE14_FILES) +
            tuple(PHASE14G_SOURCE) + tuple(PHASE14F_FILES) + tuple(PHASE14H_SOURCE))
