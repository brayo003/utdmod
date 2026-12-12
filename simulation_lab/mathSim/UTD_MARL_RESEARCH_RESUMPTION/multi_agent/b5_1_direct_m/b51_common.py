"""
multi_agent/b5_1_direct_m/b51_common.py
=======================================
B5.1 (Direct-M Information Channel and Receiver-Learning Correction Experiment)
shared foundation: paths, registered constants, seed/RNG bases, atomic IO, hashing.

READ-ONLY w.r.t. every frozen source.  This package is **purely additive**; it imports
`ma_env`, `ma_sender`, `ma_runner`, `ma_receiver_train`, `stage2b_b_ppo`, `stagec_analysis`
and the accelerated substrate **read only**.  It never edits the substrate equations, the
numerics, Numba settings, the frozen B5 checkpoints, or the B5 campaign records.

Governing document: `check.txt` (CODEX TASK: B5.1 …).  Stage I only (audit / design /
additive implementation / unit tests / fidelity / positive-control / preflight).  **No
training and no confirmatory evaluation are run by this package under Stage I.**
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from typing import Optional

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))          # multi_agent/b5_1_direct_m
_MA = os.path.dirname(_HERE)                                # multi_agent
_RES = os.path.dirname(_MA)                                 # UTD_MARL_RESEARCH_RESUMPTION
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")
_RES_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")
_DIAG = os.path.join(_RES, "diagnostics")

for _p in (_ACC, _CAL_ML, _RES_SCRIPTS, _DIAG, _MA, _HERE, _CAL):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ma_env as ME  # noqa: E402
import ma_runner as R  # noqa: E402
import ma_sender as MS  # noqa: E402

# ---------------------------------------------------------------------------- registered constants
GRID = (32, 32)
N_AGENTS = 2
STEPS = 800                                   # frozen horizon (F.STEPS)

OBS_DIM = ME.OBS_DIM                          # 32
N_ACTIONS = ME.N_ACTIONS                      # 6 (HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W)

# Registered W2 succession-fertility coupling (prereg §D5-2)
W2 = {"kappa_cap": 0.5, "kappa_regen": 1.0, "M_ref": 0.05}

# Opportunity cell + receiver test start (frozen from B5 prereg §3, matched for comparability)
CENTER = (16, 16)
RECEIVER_START = (16, 20)

# Observation tensor layout (see ma_env._obs_single): 5 blocks of 6 + 2 position = 32.
#   block 0 = self (x,y); blocks 1..4 = von-Neumann neighbours in the order N, S, W, E
#   inside each 6-vector: [activation, memory(M), fieldDepth, baseline, structuralResistance, res_norm]
M_OBS_INDICES = (1, 7, 13, 19, 25)            # M channel per block (self, N, S, W, E)
POS_OBS_INDICES = (30, 31)

# Arm observation modes (both are existing `ma_env` modes; NO new obs encoding is introduced)
ARM_A_OBS_MODE = "full"                       # direct-M receiver: M present (b[1] of each block)
ARM_B_OBS_MODE = "resource_only"              # resource-only control: substrate fields zeroed
ARM_C_SCRAMBLE = True                         # Arm C = Arm A architecture + M-observation scramble

# ---------------------------------------------------------------------------- registered seeds
# Disjoint from B5's {500..505} (receiver training) and B5's {1000..1005} (evaluation).
TRAIN_SEEDS = [700, 701, 702, 703, 704, 705]          # 6 training seeds (per arm)
HELDOUT_SEEDS = [800, 801, 802]                       # learning-signal corroboration (never updated)
EVAL_SEEDS = [1100, 1101, 1102, 1103, 1104, 1105]     # 6 held-out evaluation seeds (independent)

# ---------------------------------------------------------------------------- registered budget
TRAIN_EPS = 300                                       # per arm (Direct-M and resource-only matched)
EVAL_EPISODES_PER_UNIT = 1                            # one episode per (seed, direction, condition)

# RNG bases (dedicated streams; disjoint from F.POLICY_INIT_BASE / TARGET_BASE=700000 / B5 bases)
B51_POLICY_INIT_BASE = 900000                         # Direct-M / resource-only receiver init
B51_TARGET_BASE = 910000                              # randomized deposit target during training
B51_NP_BASE = 920000                                  # numpy seed for training runs
B51_SCRAMBLE_SEED_BASE = 930000                       # M-observation scramble layout seed

OPPORTUNITY = [(x, y) for x in (8, 16, 24) for y in (8, 16, 24)]   # 9-cell lattice (frozen)

# ---------------------------------------------------------------------------- gates + thresholds
# Statistical / meaningful-effect thresholds (registered pre-outcome)
M_TV = 0.05                                           # meaningful behavioural effect (R1)
SYNTH_ALPHA = 0.05
G1_DEPOSIT_MIN = 1e-9                                 # ΔM at the opportunity (frozen anchor)
G2_RECV_OBS_MIN = 5.1489e-6                           # 3 × M_center_sd (frozen anchor)

HOLM_FAMILY = ("R1_behaviour", "R2_productive")       # registered endpoint family (m = 2)

# ---------------------------------------------------------------------------- multiplicity plan (Rev 2)
# The correction scope is EXPLICIT and is never inherited:
#   * Every contrast applies Holm–Bonferroni over the SAME named endpoint family
#     `HOLM_FAMILY` (the two registered endpoints, m = 2, alpha = 0.05).
#   * The family is applied WITHIN each contrast (per-contrast m = 2).  It is NOT pooled
#     across contrasts, so adding a contrast never silently widens a shared family.
#   * The `A_with` vs `A_m_ablation` (M-specific) and `A_with` vs `C_scramble` (spatial-M)
#     contrasts are registered members of `CONFIRMATORY_CONTRASTS` and each carries this
#     same explicitly-named family — they do not inherit an ambiguous correction scope.
HOLM_SCOPE = "per_contrast"
# tag -> (with_condition, control_condition, role)
CONFIRMATORY_CONTRASTS = {
    "R_Awith_vs_Awithout":  ("A_with", "A_without",    "sender_removal"),
    "R_Awith_vs_mablation": ("A_with", "A_m_ablation", "M_specific"),
    "R_Awith_vs_Cscramble": ("A_with", "C_scramble",   "spatial_M"),
}
# tag -> (with_condition, control_condition)   [secondary/descriptive; same named family]
SECONDARY_CONTRASTS = {
    "R_Awith_vs_nosender":     ("A_with", "A_no_sender"),
    "R_Cscramble_vs_Awithout": ("C_scramble", "A_without"),
    "R_Bwith_vs_Bwithout":     ("B_with", "B_without"),
}

# ---------------------------------------------------------------------------- confirmatory hierarchy (Rev 4)
# §13 fixed-sequence (hierarchical) gatekeeping over the confirmatory family {C1..C4}.  The
# order is PRESPECIFIED and data-independent, and each step is a SINGLE one-sided exact
# sign-flip test at the FULL alpha.  By the fixed-sequence property FWER over {C1..C4} <= alpha
# = 0.05, so the 6-seed exact-test floor (1/64 = 0.015625) stays usable with NO sample-size
# change.  Every other contrast is secondary/descriptive (per-contrast Holm, no confirmatory
# status).  Per-contrast Holm is NOT global FWER control.  See `MULTI_AGENT_B5_1_EXPERIMENT_SPEC.md`
# §13 for the registered procedure.
HIERARCHY_ALPHA = SYNTH_ALPHA
# (step, hypothesis tag, contrast tag, endpoint)   -- this tuple order IS the registered order
CONFIRMATORY_SEQUENCE = (
    ("C1", "M_specific_productive",  "R_Awith_vs_mablation", "R2"),
    ("C2", "M_specific_behavioural", "R_Awith_vs_mablation", "R1"),
    ("C3", "spatial_M_productive",   "R_Awith_vs_Cscramble", "R2"),
    ("C4", "spatial_M_behavioural",  "R_Awith_vs_Cscramble", "R1"),
)

DIRECTIONS = [("0->1", False), ("1->0", True)]        # (label, role_swap)


# ---------------------------------------------------------------------------- IO / hashing
def write_json_atomic(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str, allow_nan=True)
    os.replace(tmp, path)


def read_json(path: str) -> Optional[dict]:
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


def sha256_file(path: str) -> Optional[str]:
    if not path or not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def finite(x):
    """JSON-safe float (non-finite -> None)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


def draw_target(seed: int, ep: int):
    """Deterministic randomized deposit target over the opportunity lattice.

    Dedicated RNG stream (B51_TARGET_BASE) so it is disjoint from B5's TARGET_BASE=700000.
    """
    rng = np.random.default_rng([B51_TARGET_BASE + int(seed), int(ep)])
    return OPPORTUNITY[int(rng.integers(0, len(OPPORTUNITY)))]


def scramble_seed_for(seed: int) -> int:
    return B51_SCRAMBLE_SEED_BASE + int(seed)


def train_seed_for(eval_seed: int) -> int:
    """Registered reading: eval seed 1100+i <-> trained policy 700+i (deterministic pairing)."""
    idx = (int(eval_seed) - EVAL_SEEDS[0]) % len(TRAIN_SEEDS)
    return TRAIN_SEEDS[idx]


# ---------------------------------------------------------------------------- protected hashes
# Frozen harness + substrate sources whose SHA-256 must remain unchanged across Stage I.
PROTECTED_SOURCES = {
    "faithful_marl_env.py": os.path.join(_CAL, "faithful_marl_env.py"),
    "java_faithful_substrate.py": os.path.join(_CAL, "java_faithful_substrate.py"),
    "phase8_stage3_env.py": os.path.join(_RES_SCRIPTS, "phase8_stage3_env.py"),
    "accelerated_substrate.py": os.path.join(_ACC, "accelerated_substrate.py"),
    "stagec_backend.py": os.path.join(_ACC, "stagec_backend.py"),
    "ppo_architecture.py": os.path.join(_CAL_ML, "ppo_architecture.py"),
    "stage2b_b_ppo.py": os.path.join(_DIAG, "stage2b_b_ppo.py"),
}

# B5 additive modules that B5.1 must not modify (they encode the historical B5 configuration).
PROTECTED_B5_MODULES = {
    "ma_env.py": os.path.join(_MA, "ma_env.py"),
    "ma_sender.py": os.path.join(_MA, "ma_sender.py"),
    "ma_runner.py": os.path.join(_MA, "ma_runner.py"),
    "ma_receiver_train.py": os.path.join(_MA, "ma_receiver_train.py"),
    "ma_campaign.py": os.path.join(_MA, "ma_campaign.py"),
    "ma_verify.py": os.path.join(_MA, "ma_verify.py"),
    "ma_b5_preflight.py": os.path.join(_MA, "ma_b5_preflight.py"),
}

# Frozen B5 artifacts (records/checkpoints) that must not be modified or overwritten.
PROTECTED_B5_ARTIFACTS = {
    "stage_b5_campaign.json": os.path.join(_MA, "stage_b5_campaign.json"),
    "multi_agent_decision.json": os.path.join(_MA, "multi_agent_decision.json"),
    "stage_b5_thresholds.json": os.path.join(_MA, "stage_b5_thresholds.json"),
    "stage_b5_greedy_companion.json": os.path.join(_MA, "stage_b5_greedy_companion.json"),
    "stage_b5_receiver_learning.json": os.path.join(_MA, "stage_b5_receiver_learning.json"),
    "pb_seed500.pt": os.path.join(_MA, "receiver_train_runs", "pb_seed500.pt"),
    "ctr_seed500.pt": os.path.join(_MA, "receiver_train_runs", "ctr_seed500.pt"),
}


def protected_hash_manifest() -> dict:
    """SHA-256 of every protected source, B5 module, and B5 artifact (for before/after compare)."""
    groups = {
        "frozen_sources": PROTECTED_SOURCES,
        "b5_modules": PROTECTED_B5_MODULES,
        "b5_artifacts": PROTECTED_B5_ARTIFACTS,
    }
    out = {}
    for gname, group in groups.items():
        out[gname] = {}
        for name, path in group.items():
            out[gname][name] = {"path": path, "sha256": sha256_file(path),
                                "exists": os.path.exists(path)}
    return out


# ---------------------------------------------------------------------------- output layout
def out_dir(name: str) -> str:
    p = os.path.join(_HERE, name)
    os.makedirs(p, exist_ok=True)
    return p
