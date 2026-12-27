"""Shared constants and helpers for Stage 5B.

Read-only w.r.t. all frozen production code.  All Stage 5B artifacts live under
results/stage5b_substrate_informed_consequential_action_20261227/.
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
COMP_DIR = EXPERIMENT_DIR.parents[1]
RES_ROOT = COMP_DIR.parents[1]
RAW_DIR = EXPERIMENT_DIR / "raw_results"
EPISODE_DIR = RAW_DIR / "episodes"
SCRIPTS_DIR = EXPERIMENT_DIR / "scripts"
TESTS_DIR = EXPERIMENT_DIR / "tests"

for _p in (str(COMP_DIR / "preflight"), str(RES_ROOT / "scripts"), str(RES_ROOT / "multi_agent"),
           str(RES_ROOT / "accelerated_backend")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

EXPERIMENT_ID = "stage5b_substrate_informed_consequential_action_20261227"
DATE = "2026-12-27"
GRID_W = 32
GRID_H = 32
PROBE = (16, 16)
N_AGENTS = 2
INITIAL_RESOURCE = 100.0

# Build the 48 seed configs deterministically (mirrors Stage 6 design)
DIRECTIONS = [("N", (0, -1)), ("NE", (1, -1)), ("E", (1, 0)), ("SE", (1, 1)),
    ("S", (0, 1)), ("SW", (-1, 1)), ("W", (-1, 0)), ("NW", (-1, -1))]
RADII = [2, 3, 4]
DWELLS = [200, 400]
SEED_START = 61001
SEED_END = 61050  # 50 seeds total

SEED_CONFIGS = []
seed = SEED_START
for d_idx, (dname, (dx, dy)) in enumerate(DIRECTIONS):
    for radius in RADII:
        for dwell in DWELLS:
            tx = PROBE[0] + dx * radius
            ty = PROBE[1] + dy * radius
            is_test = (radius == 2 and dwell == 200) or (radius == 4 and dwell == 400)
            SEED_CONFIGS.append({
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

SEED_BY_ID = {c["seed"]: c for c in SEED_CONFIGS}

# Partition per Stage 6 rule: per direction, test = (r=2,d=200) and (r=4,d=400); remaining 4 combos train.
TRAIN_CONFIGS = [c for c in SEED_CONFIGS if c["split"] == "train"]
TEST_CONFIGS = [c for c in SEED_CONFIGS if c["split"] == "test"]

_STAGE6_TRAIN_SEEDS = [c["seed"] for c in TRAIN_CONFIGS]  # 32 seeds
_STAGE6_TEST_SEEDS = [c["seed"] for c in TEST_CONFIGS]    # 16 seeds

# Stage 7 adds 2 extra seeds (61049, 61050) to train pool
_STAGE7_TRAIN_SEEDS = sorted(_STAGE6_TRAIN_SEEDS + [61049, 61050])  # 34 seeds
_STAGE7_TEST_SEEDS = sorted(_STAGE6_TEST_SEEDS)             # 16 seeds

TRAIN_SEEDS = _STAGE7_TRAIN_SEEDS
TEST_SEEDS = _STAGE7_TEST_SEEDS

def config_key(seed_info):
    if seed_info in SEED_BY_ID:
        c = SEED_BY_ID[seed_info]
        return (c["direction"], c["radius"], c["dwell"])
    else:
        return ("EXTRA", 0, 0)

TRAIN_CFG_KEYS = {config_key(s) for s in TRAIN_SEEDS}
TEST_CFG_KEYS = {config_key(s) for s in TEST_SEEDS}

assert set(TRAIN_SEEDS).isdisjoint(set(TEST_SEEDS)), "Train/test seed overlap!"
assert TRAIN_CFG_KEYS.isdisjoint(TEST_CFG_KEYS), "Train/test config overlap!"
assert len(TRAIN_SEEDS) == 34, f"Expected 34 train seeds, got {len(TRAIN_SEEDS)}"
assert len(TEST_SEEDS) == 16, f"Expected 16 test seeds, got {len(TEST_SEEDS)}"
print(f"Seed partition OK: train={len(TRAIN_SEEDS)}, test={len(TEST_SEEDS)}")

CONFIG_KEYS = {config_key(s) for s in TRAIN_SEEDS}

FOLLOW_OFFSETS = [0, 25, 50, 100, 200, 400]

CONDITIONS = ["P", "S", "N"]

def ensure_dirs():
    for d in (RAW_DIR, EPISODE_DIR, SCRIPTS_DIR, TESTS_DIR):
        d.mkdir(parents=True, exist_ok=True)

def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, sort_keys=True)
        f.write("\n")

def read_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()

def episode_path(seed, condition, raw_dir=None):
    base = Path(raw_dir) if raw_dir is not None else EPISODE_DIR
    return base / f"seed_{seed}_{condition}.npz"

def parse_utd_obs(obs):
    o = np.asarray(obs, dtype=np.float64)
    if o.shape != (32,):
        raise ValueError(f"expected 32-D observation, got {o.shape}")
    return o[:30].reshape(5, 6), o[30:32]

def local_observation_from_env(env, agent_idx=1):
    return np.asarray(env._obs_single(agent_idx), dtype=np.float32)

def substrate_features_from_obs(obs_times, time_indices=None):
    if time_indices is None:
        time_indices = list(range(len(obs_times)))
    out = []
    for ti in time_indices:
        blocks, _ = parse_utd_obs(obs_times[ti])
        out.append(blocks[:, :5].reshape(-1))
    return np.concatenate(out).astype(np.float64)

def ordinary_features_from_obs(obs_times, time_indices=None):
    if time_indices is None:
        time_indices = list(range(len(obs_times)))
    out = []
    for ti in time_indices:
        blocks, pos = parse_utd_obs(obs_times[ti])
        out.append(blocks[:, 5].reshape(-1))
        out.append(pos.reshape(-1))
    return np.concatenate(out).astype(np.float64)

def observation_sequence_from_episode(npz_path, decoder_offsets=None):
    if decoder_offsets is None:
        decoder_offsets = [0, 50, 100, 200, 400]
    data = np.load(npz_path)
    offsets = list(data["offsets"].astype(int))
    local_obs = data["local_obs"]
    obs_dict = {}
    for off in decoder_offsets:
        if off in offsets:
            idx = offsets.index(off)
            obs_dict[off] = local_obs[idx].copy()
        else:
            raise ValueError(f"offset {off} not found in episode offsets {offsets}")
    return obs_dict

def build_combined_feature_vector(obs_dict):
    features = []
    for t in [0, 50, 100, 200, 400]:
        obs = obs_dict[t]
        features.append(obs.copy())
    return np.concatenate(features)

def verify_train_test_split(train_seeds, test_seeds, train_cfg_keys, test_cfg_keys):
    assert set(train_seeds).isdisjoint(set(test_seeds)), "Seed overlap!"
    assert train_cfg_keys.isdisjoint(test_cfg_keys), "Config overlap!"
    return True

# Decoder temporal offsets used for feature extraction from episode observations
DECODER_TIME_OFFSETS = [0, 50, 100, 200, 400]

