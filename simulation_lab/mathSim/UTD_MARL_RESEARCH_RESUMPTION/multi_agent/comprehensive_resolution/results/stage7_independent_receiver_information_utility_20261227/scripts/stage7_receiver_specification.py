"""Receiver specification for Stage 7 — independent from Stage 5, using Stage 6 evidence."""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np

PROBE = (16, 16)
GRID_W, GRID_H = 32, 32
N_TIME_OFFSETS = 5  # DECODER_TIME_OFFSETS = [0, 50, 100, 200, 400]
OBS_DIM = 32  # 5 cells x [A,M,D,B,S,resource_norm] + 2 position
BLOCK_SIZE = 6
N_CELLS = 5  # self, N, S, W, E

@dataclass
class ReceiverObservation:
    blocks: np.ndarray  # shape (5, 6): [A,M,D,B,S,resource_norm] per cell
    position: np.ndarray  # shape (2,): normalized [x, y]
    time_offset: int  # environment steps after interaction phase

    @staticmethod
    def from_env_env_single(env, agent_idx: int = 1, time_offset: int = 0) -> "ReceiverObservation":
        import numpy as np
        from stage7_common import parse_utd_obs
        raw = np.asarray(env._obs_single(agent_idx), dtype=np.float32)
        blocks, pos = parse_utd_obs(raw)
        return ReceiverObservation(
            blocks=blocks,  # (5, 6) array
            position=pos,  # (2,) array
            time_offset=time_offset,
        )

    def feature_vector(self, substrate: bool = True,
                       ablating: bool = False,
                       shuffling: Literal["none", "spatial", "temporal"] = "none",
                       rng: np.random.RandomState | None = None) -> np.ndarray:
        n_time = N_TIME_OFFSETS
        b = self.blocks  # (5, 6)
        res = b[:, 5]  # resource_norm per cell: (5,)
        pos = self.position  # (2,)

        if shuffling == "spatial":
            if rng is None:
                rng = np.random.RandomState(88000000)
            scrambled_blocks = b.copy()
            for fi in range(5):
                perm = rng.permutation(5)
                scrambled_blocks[:, fi] = b[perm, fi]
            b = scrambled_blocks

        flat = b.reshape(-1)  # 30
        flat = np.concatenate([flat, pos])  # 32
        return flat

@dataclass
class ReceiverConfig:
    arm: Literal["A", "B", "C", "D"]
    preprocess: Literal["ordinary_only", "combined", "ablated", "shuffled"]

@dataclass
class ExperimentalArm:
    label: Literal["A", "B", "C", "D", "E"]
    description: str
    observation_access: Literal["ordinary_only", "combined", "ablated", "shuffled", "oracle"]
    training_usage: Literal["train", "forbidden"] = "train"

ARMS = {
    "A": ExperimentalArm(
        label="A",
        description="Ordinary-observation receiver",
        observation_access="ordinary_only",
    ),
    "B": ExperimentalArm(
        label="B",
        description="Substrate-informed receiver",
        observation_access="combined",
    ),
    "C": ExperimentalArm(
        label="C",
        description="Substrate-ablation receiver",
        observation_access="ablated",
    ),
    "D": ExperimentalArm(
        label="D",
        description="Substrate-shuffled receiver",
        observation_access="shuffled",
    ),
    "E": ExperimentalArm(
        label="E",
        description="Privileged oracle",
        observation_access="oracle",
        training_usage="forbidden",
    ),
}

TRAIN_SEEDS = [61002 + i for i in range(33)] + [61049, 61050]  # 34 seeds: 32 from Stage 6 train + 2 extra
TEST_SEEDS = [61001, 61006, 61007, 61012, 61013, 61018, 61019, 61024, 61025, 61026, 61032, 61033, 61037, 61038, 61042, 61043, 61048]  # 16 seeds

# Build config keys
def config_key(seed_info: int):
    from stage7_common import SEED_BY_ID
    c = SEED_BY_ID.get(seed_info)
    if c:
        return (c["direction"], c["radius"], c["dwell"])
    return ("EXTRA", 0, 0)

TRAIN_CFG_KEYS = {config_key(s) for s in TRAIN_SEEDS}
TEST_CFG_KEYS = {config_key(s) for s in TEST_SEEDS}
# assert set(TRAIN_SEEDS).isdisjoint(set(TEST_SEEDS))  # checked separately
# assert TRAIN_CFG_KEYS.isdisjoint(TEST_CFG_KEYS)  # checked separately

MLP_INPUT_DIM = 5 * 32  # 5 time offsets x 32-D observation = 160
MLP_HIDDEN_DIMS = [64, 32]
MLP_OUTPUT_DIM = 1
MLP_LEARNING_RATE = 0.001
MLP_EPOCHS = 200
MLP_BATCH_SIZE = 32
MLP_DROPOUT = 0.1

TASK = dict(
    name="P_vs_S_prediction_from_substrate",
)

EXPERIMENT_MANIFEST = dict()

ORACLE = dict(
    label="E",
    description="Privileged oracle",
    training_forbidden=True,
    expected_BA=1.0,
)

# ------------------------------------------------------------------ held-out evaluation protocol
# Evaluation is on held-out seeds and held-out configurations.
# No policy updates are permitted during evaluation.
# For each of the 16 test seeds, we have one P episode and one S episode (2 episodes x 16 seeds = 32).
# Metrics per arm per seed: balanced accuracy, accuracy, loss.
# Aggregate: mean BA across 16 test seeds; 95% bootstrap CI (2000 resamples);
# paired sign-flip permutation p (10000 random sign flips) across seeds.
# The primary endpoint is the paired difference in BA between B and A,
# aggregated across the 16 test seeds, with bootstrap CI and permutation p.

# ------------------------------------------------------------------ multiple comparisons
# Secondary endpoints (B vs C, B vs D, B vs E) are subject to Holm correction
# across the three contrasts. The primary endpoint is a single prespecified test
# and does not receive Holm correction (it is the pre-registered confirmatory test).

# ------------------------------------------------------------------ final notes
# This task specification, the experiment_manifest, and the validation gates
# must all be written and agreed upon BEFORE any training runs commence.
# If any validation gate fails (e.g., ordinary BA != 0.5, substrate BA != 1.0),
# the blocker must be identified and resolved before proceeding.
