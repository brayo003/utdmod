"""
Phase 14H configuration.

The production substrate, reward, observation layout and horizon are imported
from the Phase 14 adapter. This module does not redefine them. The only
experiment-level choices are the recurrent architecture, the on-policy
sequence update, and the logged entropy intervention.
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
_PPO = os.path.join(
    _MA, "comparative_stigmergy", "phase12b_forensic_audit", "ppo_repair")

for _p in (_PHASE14, _PPO, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import phase14_env as E  # noqa: E402

PHASE14_DIR = _PHASE14
PHASE14G_DIR = _PHASE14G
PHASE14F_DIR = _PHASE14F
PPO_DIR = _PPO
PROJECT_ROOT = _ROOT
HERE = _HERE

STEPS = int(E.STEPS)
GRID = tuple(E.GRID)
OBS_DIM = int(E.OBS_DIM)
N_ACTIONS = int(E.N_ACTIONS)
M_OBS = tuple(E.M_OBS)
SUBSTRATE_OBS = tuple(E.SUBSTRATE_OBS)
RESOURCE_OBS = tuple(E.RESOURCE_OBS)
POS_OBS = tuple(E.POS_OBS)

REWARD_RESOURCE = float(E.REWARD_RESOURCE)
REWARD_RECOVERY = float(E.REWARD_RECOVERY)
REWARD_SURVIVAL = float(E.REWARD_SURVIVAL)
REWARD_DEGRADATION = float(E.REWARD_DEGRADATION)
GAIN_EPS = float(E.GAIN_EPS)
INITIAL_RESOURCE = float(E.P.INITIAL_RESOURCE)

GAMMA = 0.995
LAM = 1.0
LEARNING_RATE = 3e-4
CLIP_EPSILON = 0.2
ENTROPY_COEFF = 0.01
# The repaired Phase 14 update stores value_coeff 0.5 and then applies
# unweighted MSE. The weight actually used is 1. See the pre-implementation audit.
VALUE_LOSS_WEIGHT = 1.0
GRAD_CLIP = 0.5
PPO_EPOCHS = 4
EPISODES_PER_UPDATE = 1
HIDDEN_DIM = 64
LSTM_LAYERS = 1
UPDATES = 40
SEEDS = (0, 1, 2)
CHECKPOINT_EVERY = 8

TRAIN_GEOMETRY = "center_patch"
TRAIN_START = ((16, 16),)
HELD_OUT_GEOMETRIES = tuple(E.HELD_OUT_GEOMETRIES)

# Logged intervention only. Not applied unless mean policy P(REST) >= 0.9
# on an update whose index is 1..10 inclusive.
ENTROPY_INTERVENTION_THRESHOLD = 0.9
ENTROPY_INTERVENTION_BY_UPDATE = 10
ENTROPY_INTERVENTION_VALUE = 0.05

SEQUENCE_MODE = "complete_episode"
EXTERNAL_PERSISTENCE = False

REST_BINS = (
    ("1-5", 1, 5), ("6-10", 6, 10), ("11-25", 11, 25),
    ("26-50", 26, 50), ("51-75", 51, 75), ("76-84", 76, 84),
    ("85-100", 85, 100), (">100", 101, 10 ** 9),
)
QUALIFYING_REST = 76

# Established Phase 14 / 14G observation views. Names on the left are the
# Phase 14H condition keys.
EVAL_CONDITIONS = (
    ("intact", "full", False),
    ("zeroed", "resource_only", False),
    ("permuted", "full", True),
    ("m_ablation", "m_ablation", False),
)

HISTORICAL = {
    "phase14_feedforward_ppo": {
        "mean_total": 59.31,
        "recovery": 0.0,
        "source": "phase14g_postmortem/PHASE14G_POSTMORTEM_REPORT.md section 6",
    },
    "phase14g_final": {
        "mean_total": 34.67,
        "recovery": 0.0,
        "source": "phase14g_postmortem/PHASE14G_POSTMORTEM_REPORT.md section 6.2",
    },
    "local_harvest_historical": {
        "mean_total_approximately": 88.00,
        "reported_prefix": 87.9954,
        "recovery": 0.0,
        "source": "Phase 14G evaluation, recomputed in this campaign on the same rule",
    },
    "phase12d_scripted_self_return": {
        "learned": False,
        "controller": "self_return",
        "geometry": "center_patch",
        "initial_resource": 100.0,
        "dwell": 500,
        "seed": 0,
        "per_agent_gain_over_local": 35.98517872626584,
        "record_id": "center_patch_R100_self_return_d500_w180_s0_supnone_st14-16_18-16",
        "population_mean_gain_agent_a": 45.581393201419274,
        "population_source": "phase12d_mutual_viability/PHASE12D_SUMMARY.json populations.self_return.mean_gain_A",
    },
}

PRODUCTION_FILES = (
    os.path.join(_ROOT, "scripts", "java_faithful_substrate.py"),
    os.path.join(_ROOT, "scripts", "faithful_marl_env.py"),
    os.path.join(_ROOT, "scripts", "phase8_stage3_env.py"),
    os.path.join(_MA, "self_conditioning_experiment", "sce_env.py"),
    os.path.join(_MA, "self_conditioning_experiment", "sce_common.py"),
    os.path.join(_MA, "ma_env.py"),
    os.path.join(_MA, "b5_1_direct_m", "b51_obs_adapter.py"),
    os.path.join(_MA, "phase12_substrate_economics", "p12_common.py"),
    os.path.join(_MA, "phase12d_mutual_viability", "harness.py"),
    os.path.join(_PPO, "ppo_architecture_repaired.py"),
)
PHASE14_FILES = (
    os.path.join(_PHASE14, "phase14_env.py"),
    os.path.join(_PHASE14, "credit.py"),
    os.path.join(_PHASE14, "ppo_trainer.py"),
    os.path.join(_PHASE14, "evaluation.py"),
    os.path.join(_PHASE14, "compare_baselines.py"),
    os.path.join(_PHASE14, "run_phase14.py"),
    os.path.join(_PHASE14, "PHASE14_SUMMARY.json"),
    os.path.join(_PHASE14, "PHASE14_REPORT.md"),
    os.path.join(_PHASE14, "PHASE14_MANIFEST.json"),
)
PHASE14G_SOURCE = (
    os.path.join(_PHASE14G, "phase14g_config.py"),
    os.path.join(_PHASE14G, "exploration.py"),
    os.path.join(_PHASE14G, "phase14g_trainer.py"),
    os.path.join(_PHASE14G, "phase14g_evaluation.py"),
    os.path.join(_PHASE14G, "phase14g_analysis.py"),
    os.path.join(_PHASE14G, "run_phase14g.py"),
)
PHASE14F_FILES = (
    os.path.join(_PHASE14F, "PHASE14F_SUMMARY.json"),
    os.path.join(_PHASE14F, "PHASE14F_REPORT.md"),
    os.path.join(_PHASE14F, "PHASE14F_MANIFEST.json"),
    os.path.join(_PHASE14F, "PHASE14F_DIAGNOSTICS.json"),
)
SOURCE_FILES = (
    "PHASE14H_PREIMPLEMENTATION_AUDIT.md",
    "phase14h_config.py",
    "phase14h_architecture.py",
    "phase14h_trainer.py",
    "phase14h_evaluation.py",
    "phase14h_tests.py",
    "run_phase14h.py",
)

RESULTS = os.path.join(_HERE, "results")
DIRS = {
    "raw": os.path.join(RESULTS, "raw"),
    "traces": os.path.join(RESULTS, "traces"),
    "checkpoints": os.path.join(RESULTS, "checkpoints"),
    "logs": os.path.join(RESULTS, "logs"),
    "evaluations": os.path.join(RESULTS, "evaluations"),
}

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
    "no manually prescribed dwell duration",
    "no oracle action schedule",
    "no hardcoded harvest-then-rest strategy",
    "no external sticky-action or k-step persistence wrapper",
    "no claim of recovery discovery from a policy that only rests",
    "no claim of cooperation from independent self-exploitation",
)


def protected_paths():
    return tuple(PRODUCTION_FILES) + tuple(PHASE14_FILES) + tuple(PHASE14G_SOURCE) + tuple(PHASE14F_FILES)
