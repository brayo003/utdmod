"""Shared constants and helpers for Stage 6 substrate information experiment.

Read-only w.r.t. all frozen production code.  All Stage 6 artifacts live under
results/stage6_substrate_information_content_20261227/.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

EXPERIMENT_DIR = Path(__file__).resolve().parent.parent
COMP_DIR = EXPERIMENT_DIR.parents[1]                 # .../comprehensive_resolution
RES_ROOT = COMP_DIR.parents[1]                       # .../UTD_MARL_RESEARCH_RESUMPTION
RAW_DIR = EXPERIMENT_DIR / "raw_results"
EPISODE_DIR = RAW_DIR / "episodes"
SCRIPTS_DIR = EXPERIMENT_DIR / "scripts"
TESTS_DIR = EXPERIMENT_DIR / "tests"

# Make production imports resolve exactly as the frozen Stage 5 preflight does.
for _p in (str(COMP_DIR), str(RES_ROOT / "scripts"), str(RES_ROOT / "multi_agent"),
           str(RES_ROOT / "accelerated_backend")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# ------------------------------------------------------------------ experiment design
EXPERIMENT_ID = "stage6_substrate_information_content_20261227"
DATE = "2026-12-27"
GRID_W = 32
GRID_H = 32
PROBE = (16, 16)
N_AGENTS = 2
INITIAL_RESOURCE = 100.0
HARVEST_YIELD = 0.1
IMPULSE_MAGNITUDE = 0.12
RESOURCE_REGEN_RATE = 0.02

# 8 cardinal/diagonal directions x 3 radii x 2 dwell durations = 48 independent seed configs.
DIRECTIONS: List[Tuple[str, Tuple[int, int]]] = [
    ("N", (0, -1)), ("NE", (1, -1)), ("E", (1, 0)), ("SE", (1, 1)),
    ("S", (0, 1)), ("SW", (-1, 1)), ("W", (-1, 0)), ("NW", (-1, -1)),
]
RADII = [2, 3, 4]
DWELLS = [200, 400]
SEED_START = 61001

# follow-up snapshot offsets (environment steps after the interaction phase ends)
FOLLOW_OFFSETS = [0, 25, 50, 100, 200, 400]
DECODER_TIME_OFFSETS = [0, 50, 100, 200, 400]

# Local production observation ordering (ma_env._obs_single): self, N, S, W, E.
LOCAL_CELLS = [(0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)]
OBS_FIELDS = ["activation", "memory", "fieldDepth", "baseline", "structuralResistance"]
# Observable substrate channel order matches preflight/scalar_observation_wrapper.py
OBS_FIELD_INDEX = {name: i for i, name in enumerate(OBS_FIELDS)}
STATE_ATTRS = [
    "activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
    "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
    "activationExposure", "flowExposure", "extentE",
]
STATE_INDEX = {name: i for i, name in enumerate(STATE_ATTRS)}
PRODUCED_STATE_FIELDS = ["activation", "memory", "fieldDepth", "baseline", "structuralResistance"]
DIAGNOSTIC_FIELDS = ["transport", "externalInput", "memoryTimerSeconds", "stabilityTimerSeconds",
                     "burstEwma", "activationExposure", "flowExposure", "extentE"]

CONDITIONS = ["P", "S", "N"]
CONDITION_DESCRIPTIONS = {
    "P": "interaction present: agent0 HARVEST at target for dwell steps; substrate impulse+extent delivered",
    "S": "matched control interaction: agent0 HARVEST at target for dwell steps; substrate impulse withheld via suppress_agents=(0,); resource depletion occurs",
    "N": "interaction absent: agent0 REST at target for dwell steps; no resource depletion and no substrate input",
}

TRAIN_TEST_SPLIT_RULE = (
    "Per direction, held-out test configurations are (radius=2,dwell=200) and "
    "(radius=4,dwell=400); all other (radius,dwell) combinations are training. "
    "Test seeds/configs are never used for fitting or feature scaling."
)


def build_seed_configs() -> List[Dict[str, Any]]:
    """Deterministic enumeration of the 48 independent seed configurations."""
    configs: List[Dict[str, Any]] = []
    seed = SEED_START
    for d_idx, (dname, (dx, dy)) in enumerate(DIRECTIONS):
        for radius in RADII:
            for dwell in DWELLS:
                tx = PROBE[0] + dx * radius
                ty = PROBE[1] + dy * radius
                is_test = (radius == 2 and dwell == 200) or (radius == 4 and dwell == 400)
                configs.append({
                    "seed": seed,
                    "direction_index": d_idx,
                    "direction": dname,
                    "direction_vector": [dx, dy],
                    "radius": radius,
                    "dwell": dwell,
                    "target": [tx, ty],
                    "probe": list(PROBE),
                    "split": "test" if is_test else "train",
                })
                seed += 1
    return configs


SEED_CONFIGS = build_seed_configs()
SEED_BY_ID = {c["seed"]: c for c in SEED_CONFIGS}
TRAIN_SEEDS = [c["seed"] for c in SEED_CONFIGS if c["split"] == "train"]
TEST_SEEDS = [c["seed"] for c in SEED_CONFIGS if c["split"] == "test"]


# ------------------------------------------------------------------ IO helpers
def ensure_dirs() -> None:
    for d in (RAW_DIR, EPISODE_DIR, SCRIPTS_DIR, TESTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def _json_default(o: Any):
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"not JSON serializable: {type(o)!r}")


def write_json(path: os.PathLike | str, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, sort_keys=True, default=_json_default)
        f.write("\n")


def read_json(path: os.PathLike | str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path: os.PathLike | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def episode_path(seed: int, condition: str, raw_dir: Path | None = None) -> Path:
    base = Path(raw_dir) if raw_dir is not None else EPISODE_DIR
    return base / f"seed_{seed}_{condition}.npz"


# ------------------------------------------------------------------ observation helpers
def parse_utd_obs(obs: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Parse production 32-D observation into blocks[5,6] and position[2]."""
    o = np.asarray(obs, dtype=np.float64)
    if o.shape != (32,):
        raise ValueError(f"expected 32-D observation, got {o.shape}")
    return o[:30].reshape(5, 6), o[30:32]


def local_observation_from_env(env, agent_idx: int = 1) -> np.ndarray:
    """Read the frozen production receiver-local observation without modifying env."""
    return np.asarray(env._obs_single(agent_idx), dtype=np.float32)


def substrate_features_from_obs(obs_times: Sequence[np.ndarray],
                               time_indices: Sequence[int] | None = None) -> np.ndarray:
    """Flatten A,M,D,B,S over 5 local cells for selected observation times."""
    if time_indices is None:
        time_indices = list(range(len(obs_times)))
    out = []
    for ti in time_indices:
        blocks, _ = parse_utd_obs(obs_times[ti])
        out.append(blocks[:, :5].reshape(-1))  # cell-major: self,N,S,W,E x fields
    return np.concatenate(out).astype(np.float64)


def ordinary_features_from_obs(obs_times: Sequence[np.ndarray],
                               time_indices: Sequence[int] | None = None) -> np.ndarray:
    """Flatten local resource_norm over 5 cells + normalised probe position."""
    if time_indices is None:
        time_indices = list(range(len(obs_times)))
    out = []
    for ti in time_indices:
        blocks, pos = parse_utd_obs(obs_times[ti])
        out.append(blocks[:, 5].reshape(-1))
        out.append(pos.reshape(-1))
    return np.concatenate(out).astype(np.float64)
