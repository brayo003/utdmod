"""
phase13a_common.py
==================
Shared constants, paths, IO and integrity helpers for Phase 13A.

Phase 13A is isolated under this directory.  It imports the frozen production
substrate implementations and the validated Phase 12A adapters read-only.  It does
not modify production physics, coefficients, reward equations, or Phase 12A/12B
results.

Pre-registration
----------------
Every constant in `PREREGISTRATION` below is fixed before the main fixed-policy run.
The config is written to `config/phase13a_config.json` and hashed by the manifest.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from typing import Dict, Iterable, List, Optional, Sequence

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)                       # .../comparative_stigmergy
_PHASE = _HERE
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

# Importing cstig_common sets up the frozen production paths exactly as Phase 12A did.
import cstig_common as C                              # noqa: E402

# ----------------------------------------------------------------------------- output dirs
CONFIG_DIR = os.path.join(_PHASE, "config")
RESULTS_DIR = os.path.join(_PHASE, "results")
TRAJ_DIR = os.path.join(_PHASE, "trajectories")
LOGS_DIR = os.path.join(_PHASE, "logs")
REPORTS_DIR = os.path.join(_PHASE, "reports")
for _d in (CONFIG_DIR, RESULTS_DIR, TRAJ_DIR, LOGS_DIR, REPORTS_DIR):
    os.makedirs(_d, exist_ok=True)

# ----------------------------------------------------------------------------- experiment constants
GRID = (32, 32)
N_AGENTS = 2
HORIZON = 600
HARVEST_YIELD = 0.10
REWARD_RESOURCE = 1.0
REWARD_SURVIVAL = 0.01
TOTAL_INITIAL_RESOURCE = 120.0

BACKENDS = ("A1", "A2", "B", "C", "D")
BACKEND_LABEL = {
    "A1": "A1 - virtual pheromone, constant deposition",
    "A2": "A2 - virtual pheromone, quality-dependent deposition",
    "B": "B - attractive/repulsive environmental stigmergy (adapted reference)",
    "C": "C - UTD frozen production substrate",
    "D": "D - no environmental substrate (independent-agent control)",
}
SUBSTRATE_NAME = {
    "A1": "A_pheromone",
    "A2": "A_pheromone",
    "B": "B_stigmergy",
    "C": "C_utd",
    "D": "D_none",
}
# The single common scalar substrate-memory channel exposed to every policy.
# This is a deliberate capacity control: one scalar per cell for every backend, so
# UTD is not given extra policy-visible dimensionality.
TRACE_CHANNEL = {
    "A1": "pheromone",
    "A2": "pheromone",
    "B": "T_plus",
    "C": "memory",
    "D": None,
}
# Observation saturation, fixed by the separate pre-main pilot in
# `calibrate_observation.py` and stored in config/trace_calibration.json.
# It places each backend's scalar trace on a comparable 0..1 dynamic range without
# changing the underlying substrate.  D's channel is structurally zero.
TRACE_SAT = {
    "A1": 0.7105975606665138,
    "A2": 0.72410157187888,
    "B": 0.7105975606665138,
    "C": 0.013797798115746492,
    "D": 1.0,
}
MASK_VALUE = {b: (0.0 if b == "D" else 1.0) for b in BACKENDS}

# ----------------------------------------------------------------------------- environments
ENVIRONMENTS = ("E1_uniform", "E2_patchy", "E3_dynamic", "E4_sparse")
ENV_LABEL = {
    "E1_uniform": "E1 - approximately uniform resource distribution",
    "E2_patchy": "E2 - separated resource patches",
    "E3_dynamic": "E3 - temporally dynamic patch productivity",
    "E4_sparse": "E4 - sparse isolated resource cells",
}
# Initial capacity maps all carry exactly 1024.0 units.
ENV_CAP_MAX = {"E1_uniform": 1.0, "E2_patchy": 8.0, "E3_dynamic": 8.0, "E4_sparse": 16.0}
ENV_STARTS = {
    "E1_uniform": ((8, 16), (23, 16)),
    "E2_patchy": ((8, 16), (24, 16)),    # central corridor between patches
    "E3_dynamic": ((8, 16), (24, 16)),
    "E4_sparse": ((2, 2), (31, 31)),
}

# ----------------------------------------------------------------------------- regeneration
# Rate is a FRACTION OF LOCAL CELL CAPACITY per step.  R1 is exactly zero.
REGEN_RATES = {
    "R1_none": 0.0,
    "R2_slow": 0.0005,
    "R3_intermediate": 0.002,
    "R4_rapid": 0.008,
}
REGEN_LABEL = {
    "R1_none": "R1 - no regeneration",
    "R2_slow": "R2 - slow (0.0005 capacity/step; ~2000-step refill)",
    "R3_intermediate": "R3 - intermediate (0.002 capacity/step; ~500-step refill)",
    "R4_rapid": "R4 - rapid (0.008 capacity/step; ~125-step refill)",
}

# ----------------------------------------------------------------------------- policies
POLICIES = ("P1_substrate_selection", "P2_depletion_aware",
            "P3_explore_revisit", "P4_memory_revisitation")
POLICY_LABEL = {
    "P1_substrate_selection": "P1 - substrate-aware resource selection",
    "P2_depletion_aware": "P2 - depletion-aware revisitation",
    "P3_explore_revisit": "P3 - exploration versus revisitation",
    "P4_memory_revisitation": "P4 - memory-guided revisitation (timestamp baseline for D)",
}
POLICY_PARAMS = {
    "P1_substrate_selection": {"trace_weight": 0.80, "distance_weight": 0.15},
    "P2_depletion_aware": {"trace_penalty": 1.20, "distance_weight": 0.20},
    "P3_explore_revisit": {"trace_penalty": 0.80, "age_weight": 0.30,
                            "distance_weight": 0.10},
    "P4_memory_revisitation": {"wait_steps": 60, "trace_floor": 0.03,
                                "distance_weight": 0.10, "explore_trace_penalty": 0.8},
}
HARVEST_MIN_FRACTION = 0.05       # harvest if local resource fraction >= 0.05
MEANINGFUL_FRACTION = 0.20        # "resource is back" threshold used by policies
PREMISE_THRESHOLDS = (0.25, 0.50, 0.75)   # premature-revisit sensitivity thresholds

# ----------------------------------------------------------------------------- observation
WINDOW_RADIUS = 2                 # 5x5 local window
WINDOW_OFFSETS = tuple((dx, dy) for dy in range(-WINDOW_RADIUS, WINDOW_RADIUS + 1)
                       for dx in range(-WINDOW_RADIUS, WINDOW_RADIUS + 1))
OBS_DIM = len(WINDOW_OFFSETS) * 3 + 4   # R, T, age + mask, x, y, t
AGE_CAP = 120.0                   # age is min(steps, 120)/120; unvisited = 1.0

# ----------------------------------------------------------------------------- seeds / design
SEEDS = tuple(range(13001, 13013))        # 12 pre-registered paired seeds
ABLATION_SEEDS = SEEDS[:6]
MAIN_POLICY_BACKENDS = BACKENDS
PRIMARY_OUTCOME = "total_harvest"
PRACTICAL_EFFECT_ABS = 6.0                # 6 resource units over a 600-step episode
PRACTICAL_EFFECT_REL = 0.10               # or >=10% of D mean, whichever is larger
ALPHA = 0.05
BOOTSTRAP_RESAMPLES = 20000

PREREGISTRATION = {
    "phase": "13A",
    "grid": list(GRID),
    "n_agents": N_AGENTS,
    "horizon": HORIZON,
    "harvest_yield": HARVEST_YIELD,
    "total_initial_resource": TOTAL_INITIAL_RESOURCE,
    "common_reward": "survival 0.01 per agent-step + 1.0 * harvested yield; no substrate term",
    "movement_cost": 0.0,
    "collision_rule": "simultaneous; any contested destination -> all proposers stay",
    "backends": list(BACKENDS),
    "trace_channel": TRACE_CHANNEL,
    "trace_saturation": TRACE_SAT,
    "trace_calibration": "pre-main pilot calibrate_observation.py; config/trace_calibration.json",
    "environments": list(ENVIRONMENTS),
    "regen_rates_fraction_of_capacity_per_step": REGEN_RATES,
    "policies": list(POLICIES),
    "policy_params": POLICY_PARAMS,
    "harvest_min_fraction": HARVEST_MIN_FRACTION,
    "meaningful_fraction": MEANINGFUL_FRACTION,
    "premature_revisit_thresholds": list(PREMISE_THRESHOLDS),
    "seeds": list(SEEDS),
    "primary_outcome": PRIMARY_OUTCOME,
    "practical_effect_abs": PRACTICAL_EFFECT_ABS,
    "practical_effect_rel": PRACTICAL_EFFECT_REL,
    "alpha": ALPHA,
    "bootstrap_resamples": BOOTSTRAP_RESAMPLES,
    "practical_significance_rule": (
        "paired mean advantage must be >= max(6.0 resource units, 10% of D mean) "
        "and its 95% paired bootstrap CI must exclude zero"),
    "unit_of_analysis": "episode (one backend x environment x regeneration x policy x seed)",
    "kill_tests": [
        "C must beat D under the same policy and pairing (memory usefulness)",
        "C must beat A1 under the same policy and pairing (durability over volatile pheromone)",
        "C must beat the cheap explicit-memory baseline D+P4 (UTD-as-substrate necessity)",
    ],
    "ablation_conditions": ["intact", "zero", "permute", "uniform"],
    "ablation_subset": {
        "environments": ["E2_patchy", "E3_dynamic"],
        "regen": ["R2_slow", "R4_rapid"],
        "policies": ["P2_depletion_aware", "P4_memory_revisitation"],
        "backends": ["A1", "A2", "B", "C"],
        "seeds": list(ABLATION_SEEDS),
    },
    "ppo_gate": {
        "authorized": False,
        "conditions": [
            "at least one substrate-aware policy shows a measurable task effect",
            "effect reproducible across independent seeds",
            "plausible mechanism",
            "not explained by reward leakage or observation asymmetry",
            "meets practical significance rule",
            "repaired PPO passes interface/checkpoint tests",
        ],
    },
}

# ----------------------------------------------------------------------------- io
def json_default(o):
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def atomic_json(path: str, obj) -> str:
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, sort_keys=True, default=json_default)
    os.replace(tmp, path)
    return path


def write_result(name: str, obj) -> str:
    return atomic_json(os.path.join(RESULTS_DIR, name), obj)


def write_config() -> str:
    return atomic_json(os.path.join(CONFIG_DIR, "phase13a_config.json"), PREREGISTRATION)


def log(script: str, message: str) -> None:
    path = os.path.join(LOGS_DIR, f"{script}.log")
    with open(path, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {message}\n")


def sha256_file(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def manifest_for(root: str, rel_paths: Optional[Iterable[str]] = None) -> dict:
    files = []
    if rel_paths is None:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for fn in sorted(filenames):
                p = os.path.join(dirpath, fn)
                files.append(os.path.relpath(p, root))
    else:
        files = list(rel_paths)
    out = []
    for rel in sorted(files):
        p = os.path.join(root, rel)
        if not os.path.isfile(p):
            continue
        out.append({"path": rel, "bytes": os.path.getsize(p), "sha256": sha256_file(p)})
    return {"root": root, "file_count": len(out), "files": out}
