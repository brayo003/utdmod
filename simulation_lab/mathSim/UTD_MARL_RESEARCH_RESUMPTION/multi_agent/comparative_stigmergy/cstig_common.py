"""
cstig_common.py
===============
PHASE 12A -- Comparative Stigmergic Substrate Benchmark.  Shared foundation.

READ-ONLY w.r.t. every frozen production source.  This package imports the frozen
production environment (`faithful_marl_env`, `java_faithful_substrate`, `phase8_stage3_env`)
and the accelerated backend **read only**.  It never edits substrate equations, numerics,
the production reward, the observation interface, or any frozen artifact.

Isolation dir: multi_agent/comparative_stigmergy/   (sibling of phase12_substrate_economics/).

Two environment tiers (see README / literature/model_formulations.md):
  Tier 1 "common"      -- identical harness, neutral regen (substrate-independent), common task
                          reward.  Used for A/B/C/D substrate comparison.
  Tier 2 "utd_native"  -- preserves production UTD regen inhibition + reward semantics.  UTD only.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))            # .../multi_agent/comparative_stigmergy
_MA = os.path.dirname(_HERE)                                  # .../multi_agent
_RES = os.path.dirname(_MA)                                   # .../UTD_MARL_RESEARCH_RESUMPTION
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")
_RES_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")

# Most-general-last so _CAL wins resolution (byte-identical copies of faithful_marl_env /
# java_faithful_substrate live in both; the frozen harness resolves them from _CAL).
# Package subdirs are added too so the leaf modules import flat (no package-name collisions).
for _p in (_ACC, _CAL_ML, _RES_SCRIPTS, _CAL, _MA, _HERE,
           os.path.join(_HERE, "interfaces"),
           os.path.join(_HERE, "models"),
           os.path.join(_HERE, "environment")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ---------------------------------------------------------------------------- production (frozen)
from faithful_marl_env import (     # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA, OBS_MODES,
)
from java_faithful_substrate import Grid, JParams, State  # noqa: E402
from phase8_stage3_env import Stage3Env, g_saturating     # noqa: E402

N_ACTIONS = 6
ACTIONS = (HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W)

# ---------------------------------------------------------------------------- production constants
# Registered multi-agent production config (mirrors ma_env.make_ma_env defaults).
GRID = (32, 32)
STEPS = 800
OBS_DIM = 6 + 6 * 4 + 2                     # 32: [self, N, S, W, E] blocks of 6 + 2 position
IMPULSE = 0.12                              # impulse_magnitude
HARVEST_YIELD = 0.1
REGEN = 0.02                                # resource_regen_rate
INITIAL_RESOURCE = 100.0
REWARD_RESOURCE = 1.0
REWARD_RECOVERY = 0.3
REWARD_SURVIVAL = 0.01
REWARD_DEGRADATION = -0.5
GATE_A = 0.01                               # recovery eligibility: activation < GATE_A
GATE_M = 0.1                                # recovery eligibility: memory   > GATE_M
CENTER = (16, 16)
RECEIVER_START = (16, 20)

# Capacity-controlled observation geometry.
VON_NEUMANN = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))   # centre + 4 neighbours
N_SAMPLED_CELLS = len(VON_NEUMANN)          # 5
CHANNELS_PER_CELL = 6                       # resource + 5 substrate slots (per approved spec)
CC_OBS_DIM = N_SAMPLED_CELLS * CHANNELS_PER_CELL + 2        # = 32

# ---------------------------------------------------------------------------- frozen source integrity
FROZEN_SOURCES: Dict[str, str] = {
    "faithful_marl_env": os.path.join(_RES_SCRIPTS, "faithful_marl_env.py"),
    "java_faithful_substrate": os.path.join(_RES_SCRIPTS, "java_faithful_substrate.py"),
    "phase8_stage3_env": os.path.join(_RES_SCRIPTS, "phase8_stage3_env.py"),
    "ma_env": os.path.join(_MA, "ma_env.py"),
    "accelerated_substrate": os.path.join(_ACC, "accelerated_substrate.py"),
}


def sha256_file(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def verify_sources() -> Dict[str, str]:
    """Return {name: sha256} for each frozen source (records the revision we build against)."""
    return {name: sha256_file(p) for name, p in FROZEN_SOURCES.items()}


# ---------------------------------------------------------------------------- io helpers
RESULTS_DIR = os.path.join(_HERE, "results")
REPORTS_DIR = os.path.join(_HERE, "reports")


def out_path(name: str, subdir: str = "results") -> str:
    base = RESULTS_DIR if subdir == "results" else REPORTS_DIR
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, name)


def write_json_atomic(name: str, obj, subdir: str = "results") -> str:
    path = out_path(name, subdir)
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(obj, f, indent=2, sort_keys=True)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return path


def read_json(name: str, subdir: str = "results"):
    with open(out_path(name, subdir)) as f:
        return json.load(f)


# ---------------------------------------------------------------------------- small util
def move_toward(cur: Tuple[int, int], target: Tuple[int, int]) -> int:
    """One von-Neumann step toward `target` (deterministic; x first, then y)."""
    cx, cy = cur
    tx, ty = target
    if cx != tx:
        return MOVE_E if tx > cx else MOVE_W
    if cy != ty:
        return MOVE_S if ty > cy else MOVE_N
    return REST


def allclose_bit(a: np.ndarray, b: np.ndarray) -> Tuple[float, bool]:
    """Return (max|delta|, bit_identical) for two float arrays."""
    d = float(np.max(np.abs(np.asarray(a, np.float64) - np.asarray(b, np.float64)))) \
        if np.size(a) else 0.0
    return d, (d == 0.0)
