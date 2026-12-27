"""Constants and helpers for the Stage 5 receiver usability-information intervention.

All code lives inside this isolated experiment directory.  Existing Stage 5
modules are imported read-only and are never modified.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

EXPERIMENT_ID = "stage5_receiver_usability_information_intervention_20261227"
EXPERIMENT_VERSION = "1.0"
EXPERIMENT_DATE = "2026-12-27"

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[1]  # .../multi_agent/comprehensive_resolution
RESULTS_ROOT = WORK / "results"

# Matched independent training seeds, disjoint from historical Stage 5/pilot seeds.
EXPERIMENT_SEEDS: List[int] = [955001, 955002, 955003, 955004, 955005]
TRAIN_EPISODES_PER_SEED = 24
TRAIN_DISTANCE_CYCLE = [6, 3, 6]
TRAIN_CONFIG_IDS: List[str] = [f"C{i}" for i in range(1, 9)]
VALIDATION_CONFIG_IDS: List[str] = [f"C{i}v" for i in range(1, 9)]
HORIZON = 800
BASE_OBS_DIM = 32
EXTRA_FEATURE_DIM = 1

CONDITION_ORDER = [
    "A_CURRENT",
    "B_USABILITY_INFORMATION",
    "C_SHUFFLED_USABILITY_CONTROL",
    "D_PRIVILEGED_REFERENCE",
]

CONDITIONS: Dict[str, Dict[str, Any]] = {
    "A_CURRENT": {
        "short": "A",
        "role": "CURRENT unmodified observation control",
        "base_pilot_condition": "UTD_RAW",
        "channel": "utd_raw",
        "preprocessing": "log",
        "observation_mode": "current",
        "obs_dim": 32,
        "description": "Existing UTD_RAW 32-d local observation, corrected log preprocessing, H=1",
    },
    "B_USABILITY_INFORMATION": {
        "short": "B",
        "role": "USABILITY-INFORMATION intervention",
        "base_pilot_condition": "UTD_RAW",
        "channel": "utd_raw_plus_prestep_usability",
        "preprocessing": "log",
        "observation_mode": "usability_information",
        "obs_dim": 33,
        "description": "Existing 32-d UTD_RAW observation plus one pre-decision target-usability bit",
    },
    "C_SHUFFLED_USABILITY_CONTROL": {
        "short": "C",
        "role": "SHUFFLED-USABILITY-CONTROL",
        "base_pilot_condition": "UTD_RAW",
        "channel": "utd_raw_plus_shuffled_usability",
        "preprocessing": "log",
        "observation_mode": "shuffled_usability_control",
        "obs_dim": 33,
        "description": "Existing 32-d UTD_RAW observation plus deterministic shuffled Bernoulli usability control bit",
    },
    "D_PRIVILEGED_REFERENCE": {
        "short": "D",
        "role": "PRIVILEGED-REFERENCE reproducing existing privileged implementation/access",
        "base_pilot_condition": "PRIVILEGED",
        "channel": "privileged",
        "preprocessing": "identity",
        "observation_mode": "privileged_reference",
        "obs_dim": 32,
        "description": "Existing pilot-v2 PRIVILEGED 32-d observation and identity preprocessing",
    },
}

REWARD_MODE = "target_harvest_shaped"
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
PPO_DIR = WORK.parent / "UTD_STAGE_C_CALIBRATION" / "scripts" / "MARL_LEARNING"

TARGET_USABLE_RULE = "pre_or_post_step target A < 0.01 and target M > 0.1"
PRIMARY_OUTCOME = "harvest_at_usable_target_reward_per_episode"
C_MARGINAL_FILE = OUT / "c_marginal_preflight.json"


def is_target_usable(A: float, M: float) -> bool:
    """Frozen recovery-eligibility predicate applied to the target cell."""
    return bool(float(A) < 0.01 and float(M) > 0.1)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(Path(path), "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, obj: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def load_c_marginal() -> Dict[str, Any]:
    if not C_MARGINAL_FILE.exists():
        raise FileNotFoundError(
            f"C marginal preflight file missing: {C_MARGINAL_FILE}; run preflight first")
    return json.loads(C_MARGINAL_FILE.read_text(encoding="utf-8"))


def c_stream_seed(split: str, training_seed: int, config_id: str, distance: int) -> int:
    """Deterministic C stream seed from split, training seed, config and distance."""
    payload = (
        f"{EXPERIMENT_ID}|C_SHUFFLED_USABILITY|{split}|{int(training_seed)}|"
        f"{config_id}|{int(distance)}"
    )
    digest = hashlib.sha256(payload.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], byteorder="big", signed=False)


def make_c_stream(p: float, split: str, training_seed: int, config_id: str,
                  distance: int, horizon: int = HORIZON) -> np.ndarray:
    """Reproducible shuffled Bernoulli stream preserving a fixed marginal rate.

    Exactly ``round(p * horizon)`` ones are placed in a deterministic shuffled
    order.  The stream depends only on the pre-registered marginal ``p`` and
    the key (split, seed, config, distance); it never reads environment state,
    policy actions, or reward.
    """
    p = float(p)
    if not (0.0 <= p <= 1.0):
        raise ValueError(f"marginal p out of range: {p}")
    rng = np.random.RandomState(c_stream_seed(split, training_seed, config_id, distance))
    k = int(round(p * int(horizon)))
    bits = np.zeros(int(horizon), dtype=np.float32)
    bits[:k] = 1.0
    rng.shuffle(bits)
    return bits


def derived_c_seed_registry() -> List[Dict[str, Any]]:
    rows = []
    for split, ids, dists in (
        ("train", TRAIN_CONFIG_IDS, [3, 6]),
        ("validation", VALIDATION_CONFIG_IDS, [6]),
    ):
        for seed in EXPERIMENT_SEEDS:
            for cid in ids:
                for dist in dists:
                    rows.append({
                        "split": split, "training_seed": int(seed),
                        "config_id": cid, "distance": int(dist),
                        "stream_seed": c_stream_seed(split, seed, cid, dist),
                    })
    return rows
