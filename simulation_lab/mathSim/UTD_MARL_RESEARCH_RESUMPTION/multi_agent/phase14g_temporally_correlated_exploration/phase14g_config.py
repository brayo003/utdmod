"""
Phase 14G configuration: temporally correlated exploration on unchanged UTD.

Everything here is pre-registered before the campaign runs. The production
substrate, reward, observation layout and transition logic are imported from
the validated Phase 14 adapter and are not redefined.

Stages
  A  baseline reproduction of the Phase 14 UTD run (no exploration change)
  B1 sticky-action exploration (persistence of the previous action)
  B2 k-step action persistence (temporally extended actions, decision epochs)
  C  entropy pressure (stronger / annealed coefficient)
  D  combined exploration selected from B/C diagnostics
  E  frozen-policy scientific evaluation

Pre-registered selection rule (see SELECTION_RULE) is fixed before any
screening result is inspected.
"""
from __future__ import annotations

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_MA = os.path.dirname(_HERE)
_ROOT = os.path.dirname(_MA)
_PHASE14 = os.path.join(_MA, "phase14_autonomous_discovery")
_PHASE14F = os.path.join(_MA, "phase14f_forensic_audit")
_PPO = os.path.join(
    _MA, "comparative_stigmergy", "phase12b_forensic_audit", "ppo_repair")

for _p in (_PHASE14, _PPO, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import phase14_env as E  # noqa: E402

PHASE14_DIR = _PHASE14
PHASE14F_DIR = _PHASE14F
PPO_DIR = _PPO
PROJECT_ROOT = _ROOT

# ----------------------------------------------------------------- production
STEPS = int(E.STEPS)
GRID = tuple(E.GRID)
OBS_DIM = int(E.OBS_DIM)
N_ACTIONS = int(E.N_ACTIONS)
M_OBS = tuple(E.M_OBS)
SUBSTRATE_OBS = tuple(E.SUBSTRATE_OBS)
RESOURCE_OBS = tuple(E.RESOURCE_OBS)
POS_OBS = tuple(E.POS_OBS)

# Reward coefficients as read from the production modules by phase14_env.
REWARD_RESOURCE = float(E.REWARD_RESOURCE)
REWARD_RECOVERY = float(E.REWARD_RECOVERY)
REWARD_SURVIVAL = float(E.REWARD_SURVIVAL)
REWARD_DEGRADATION = float(E.REWARD_DEGRADATION)
GAIN_EPS = float(E.GAIN_EPS)
INITIAL_RESOURCE = float(E.P.INITIAL_RESOURCE)

# Phase 14 credit selection (fitted to the real 500-step delay, retention floor 5%).
GAMMA = 0.995
LAM = 1.0
GAMMA_NOTE = (
    "gamma=0.995, lambda=1.0 were selected in Phase 14 from real production "
    "reward traces (gamma^500=0.0816 >= 0.05 retention floor; minimum "
    "discounted self-return gap 0.911). Phase 14G does not re-tune them: it "
    "changes exploration only."
)

TRAIN_GEOMETRY = "center_patch"
TRAIN_START = ((16, 16),)
HELD_OUT_GEOMETRIES = tuple(E.HELD_OUT_GEOMETRIES)
TWO_AGENT_GEOMETRY = "center_patch"

# ----------------------------------------------------------------- budgets
SCREENING_UPDATES = 16          # stage B/C screening, seed 0
FINAL_UPDATES = 40              # stage D and replication seeds
BASELINE_UPDATES = 40           # original Phase 14 budget
EPISODES_PER_UPDATE = 1
CHECKPOINT_EVERY = 8
TWO_AGENT_UPDATES = 20

SCREENING_SEED = 0
FINAL_SEEDS = (0, 1, 2)
TWO_AGENT_SEEDS = (0, 1)

ENTROPY_BASELINE = 0.01

# ----------------------------------------------------------------- arms
# Every arm keeps the production transition, reward and observation logic.
# Only the exploration/action-selection layer and the entropy coefficient differ.
ARMS = {
    "baseline": {
        "family": "A", "label": "Phase 14 reproduction",
        "updates": BASELINE_UPDATES, "sticky_p": 0.0, "k": 1,
        "entropy_coeff": ENTROPY_BASELINE, "entropy_final": None,
        "description": "Original Phase 14 configuration, original trainer, seed 0.",
        "use_original_trainer": True,
    },
    "b1_sticky_085": {
        "family": "B1", "label": "Sticky actions p=0.85",
        "updates": SCREENING_UPDATES, "sticky_p": 0.85, "k": 1,
        "entropy_coeff": ENTROPY_BASELINE, "entropy_final": None,
        "description": "At each step repeat the previous action with probability 0.85.",
    },
    "b1_sticky_095": {
        "family": "B1", "label": "Sticky actions p=0.95",
        "updates": SCREENING_UPDATES, "sticky_p": 0.95, "k": 1,
        "entropy_coeff": ENTROPY_BASELINE, "entropy_final": None,
        "description": "At each step repeat the previous action with probability 0.95.",
    },
    "b2_persist_16": {
        "family": "B2", "label": "16-step action persistence",
        "updates": SCREENING_UPDATES, "sticky_p": 0.0, "k": 16,
        "entropy_coeff": ENTROPY_BASELINE, "entropy_final": None,
        "description": (
            "Each policy decision is executed for 16 environment steps. The "
            "PPO buffer is decision-level: segment reward is discounted by "
            "gamma^j within the segment and GAE uses gamma_eff=gamma^16."),
    },
    "b2_persist_64": {
        "family": "B2", "label": "64-step action persistence",
        "updates": SCREENING_UPDATES, "sticky_p": 0.0, "k": 64,
        "entropy_coeff": ENTROPY_BASELINE, "entropy_final": None,
        "description": (
            "Each policy decision is executed for 64 environment steps. "
            "Decision-level PPO with gamma_eff=gamma^64."),
    },
    "c_entropy_005": {
        "family": "C", "label": "Stronger entropy coefficient 0.05",
        "updates": SCREENING_UPDATES, "sticky_p": 0.0, "k": 1,
        "entropy_coeff": 0.05, "entropy_final": None,
        "description": "Entropy bonus raised from 0.01 to 0.05; no persistence.",
    },
    "c_entropy_annealed": {
        "family": "C", "label": "Annealed entropy 0.05 -> 0.005",
        "updates": SCREENING_UPDATES, "sticky_p": 0.0, "k": 1,
        "entropy_coeff": 0.05, "entropy_final": 0.005,
        "description": (
            "Entropy bonus starts at 0.05 and anneals linearly to 0.005 over "
            "the first 80% of updates; no persistence."),
    },
}

# Stage D candidates are instantiated only after screening, under the fixed rule.
COMBINED_CANDIDATES = {
    "temporal_best": {"sticky_p": 0.85, "k": 16, "entropy_coeff": ENTROPY_BASELINE},
    "temporal_strong": {"sticky_p": 0.95, "k": 16, "entropy_coeff": ENTROPY_BASELINE},
    "temporal_entropy": {"sticky_p": 0.85, "k": 16, "entropy_coeff": 0.03},
}

SELECTION_RULE = (
    "Screening arms (B1, B2, C) are trained for 16 updates, seed 0, and scored "
    "before any combined arm is trained. An arm is eligible for combination "
    "only if its training diagnostics contain at least one recovery reward "
    "event, or (if none does) if it increases the number of >=76-step REST "
    "sequences relative to baseline. Among eligible arms, prefer the one with "
    "the highest autonomous (no forced persistence, k=1) evaluation recovery "
    "in 3 episodes; break ties by lower mean total reward variance, then by "
    "fewer simultaneous mechanisms. The combined arm adds persistence or "
    "entropy only when the corresponding screening arm was eligible and did "
    "not collapse policy entropy. The final configuration is then trained for "
    "40 updates with seeds 0,1,2. Held-out layouts are never used for "
    "selection."
)

# ----------------------------------------------------------------- evaluation
EVAL_VIEWS = (
    ("intact", "full", False),
    ("zeroed_substrate", "resource_only", False),
    ("permuted_substrate", "full", True),
    ("m_ablation", "m_ablation", False),
)
EVAL_STOCHASTIC_EPISODES = 2
EVAL_DETERMINISTIC_EPISODES = 1

REST_BINS = (
    ("1-5", 1, 5), ("6-10", 6, 10), ("11-25", 11, 25),
    ("26-50", 26, 50), ("51-75", 51, 75), ("76-84", 76, 84),
    ("85-100", 85, 100), (">100", 101, 10 ** 9),
)
QUALIFYING_REST = 76          # first eligibility observed at 76 rests (Phase 14F audit)
PROFITABLE_MEMORY = 1.0 / 3.0  # recovery 0.3*M beats harvest 0.1

# ----------------------------------------------------------------- integrity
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
PHASE14F_FILES = (
    os.path.join(_PHASE14F, "PHASE14F_SUMMARY.json"),
    os.path.join(_PHASE14F, "PHASE14F_REPORT.md"),
    os.path.join(_PHASE14F, "PHASE14F_MANIFEST.json"),
    os.path.join(_PHASE14F, "PHASE14F_DIAGNOSTICS.json"),
)
SOURCE_FILES = (
    "phase14g_config.py", "exploration.py", "phase14g_trainer.py",
    "phase14g_evaluation.py", "phase14g_analysis.py", "run_phase14g.py",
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
    "no change to production UTD activation/M/decay equations",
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
    "no hardcoded harvest-then-rest strategy in any learned policy",
    "no claim of recovery discovery from a policy that only rests",
    "no claim of cooperation from independent self-exploitation",
)


def arm_cfg(name: str) -> dict:
    cfg = dict(ARMS[name])
    cfg["name"] = name
    return cfg


def combined_cfg(name: str = "d_combined", **overrides) -> dict:
    base = dict(COMBINED_CANDIDATES["temporal_best"])
    base.update(overrides)
    cfg = {
        "name": name, "family": "D", "label": "Combined exploration",
        "updates": FINAL_UPDATES, "entropy_final": None,
        "description": (
            "Combined exploration selected by the pre-registered rule: "
            "sticky-action persistence of the policy choice plus k-step "
            "execution."),
    }
    cfg.update(base)
    cfg["combined_from"] = dict(COMBINED_CANDIDATES["temporal_best"])
    cfg.update(overrides)
    return cfg
