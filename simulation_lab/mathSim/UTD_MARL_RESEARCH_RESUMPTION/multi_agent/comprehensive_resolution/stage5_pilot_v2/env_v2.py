"""Versioned corrective-pilot episode wrapper.

Reuses the frozen production environment and original snapshot restore/sender
schedule, while adding only the two versioned pilot interventions:
  V2-I1 target-only harvest reward (reward only; dynamics unchanged)
  V2-I2 corrected observation preprocessing is applied in receiver_v2 (log transform)
The observation *channel* construction here matches the registered Stage 5
conditions, plus two diagnostic controls (per-decision random spatial scramble
and privileged target-delta observation).
"""
from __future__ import annotations

from collections import deque
from typing import Any, Dict, Optional, Sequence, Tuple

import numpy as np

from preflight.common import RESULTS_DIR
from preflight.scalar_field import ScalarField
from preflight.scalar_observation_wrapper import (
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
    scalar_observation_from_env, transform_scalar_observation,
    transform_utd_observation,
)
from stage5.env_wrapper import (
    DWELL, HORIZON, TOTAL_STEPS, _get_ma_env, restore_env,
    sender_action, transform_utd_scrambled_full,
)
from .config import CONDITIONS, PILOT_ROOT, REWARD_MODES, TARGET_SHAPING_COEFF, VALIDATION_CONFIG_IDS


def load_validation_snapshots(distance: int) -> Dict[str, Dict[str, np.ndarray]]:
    path = PILOT_ROOT / f"validation_snapshots_d{int(distance)}.npz"
    data = np.load(path)
    out: Dict[str, Dict[str, np.ndarray]] = {}
    for cid in VALIDATION_CONFIG_IDS:
        out[cid] = {
            "grid_state": data[f"{cid}_grid"].copy(),
            "resource": data[f"{cid}_resource"].copy(),
            "P": data[f"{cid}_P"].copy(),
        }
    return out


def scramble_blocks_random(raw: np.ndarray, rng: np.random.RandomState) -> np.ndarray:
    """Per-decision random permutation of the five local blocks (including self).

    Preserves the marginal multiset of each field across the five local cells and
    resource/position, but destroys the fixed spatial correspondence between
    blocks and directions (a stronger control than the registered fixed scramble).
    """
    o = np.asarray(raw, dtype=np.float32).copy()
    blocks = o[:30].reshape(5, 6).copy()
    perm = rng.permutation(5)
    out_blocks = blocks[perm]
    out = o.copy()
    out[:30] = out_blocks.reshape(-1)
    return out


class PilotEpisode:
    """One 800-step receiver-horizon episode under a versioned pilot condition."""

    def __init__(self, config: Dict[str, Any], distance: int, condition: str,
                 snapshot: Dict[str, np.ndarray], rng: np.random.RandomState,
                 reward_mode: str = "target_harvest_only"):
        if condition not in CONDITIONS:
            raise ValueError(f"unknown pilot condition {condition!r}")
        if reward_mode not in REWARD_MODES:
            raise ValueError(f"unknown reward_mode {reward_mode!r}")
        self.condition = condition
        self.spec = CONDITIONS[condition]
        self.channel = self.spec["channel"]
        self.preprocessing = self.spec["preprocessing"]
        self.H = int(self.spec["H"])
        self.reward_mode = reward_mode
        self.config = config
        self.distance = int(distance)
        self.target = tuple(int(x) for x in config["target"])
        self.start = tuple(int(x) for x in config[f"start_distance_{distance}"])
        self.park = tuple(int(x) for x in config["park"])
        self.rng = rng

        ma_env = _get_ma_env()
        self.env = ma_env.make_ma_env("A", seed=0, max_steps=TOTAL_STEPS)
        restore_env(self.env, snapshot, self.target, self.start)
        self.sf = ScalarField(self.env.h, self.env.w) if self.channel == "scalar_raw" else None
        if self.sf is not None:
            self.sf.P = snapshot["P"].copy()

        self._frames: deque = deque(maxlen=self.H)
        first = self._obs_frame()
        for _ in range(self.H):
            self._frames.append(first.copy())
        self.steps = 0
        self.last_info: Dict[str, Any] = {}

    def _obs_frame(self) -> np.ndarray:
        if self.channel == "scalar_raw":
            o12 = scalar_observation_from_env(self.env, 1, self.sf)
            o12 = transform_scalar_observation(o12, "RAW")
            out = np.zeros(32, dtype=np.float32)
            out[:len(o12)] = o12
            return out
        if self.channel == "privileged":
            x, y = self.env.pos[1]
            tx, ty = self.target
            dist = abs(tx - x) + abs(ty - y)
            out = np.zeros(32, dtype=np.float32)
            out[0] = (tx - x) / 31.0
            out[1] = (ty - y) / 31.0
            out[2] = dist / 62.0
            out[3] = x / 31.0
            out[4] = y / 31.0
            out[5] = 1.0
            return out
        raw = np.asarray(self.env._obs_single(1), dtype=np.float32)
        if self.channel == "utd_raw":
            return transform_utd_observation(raw, "RAW")
        if self.channel == "utd_blind":
            return transform_utd_observation(raw, "BLIND")
        if self.channel == "utd_scrambled_fixed":
            return transform_utd_scrambled_full(raw)
        if self.channel == "utd_scrambled_random":
            return scramble_blocks_random(raw, self.rng)
        raise RuntimeError(f"unhandled channel {self.channel!r}")

    def observe(self) -> np.ndarray:
        return np.concatenate(list(self._frames)).astype(np.float32)

    @property
    def obs_dim(self) -> int:
        return 32 * self.H

    def step(self, a_receiver: int) -> Tuple[float, Dict[str, Any]]:
        pre_pos_s = tuple(self.env.pos[0])
        pre_pos_r = tuple(self.env.pos[1])
        a_sender = sender_action(self.env.t, pre_pos_s, self.target, self.park)
        pre_target_state = self.env.grid.states[self.target]
        pre_target = (float(pre_target_state.activation), float(pre_target_state.memory),
                      float(pre_target_state.fieldDepth), float(pre_target_state.baseline),
                      float(pre_target_state.structuralResistance))
        self.env.step([int(a_sender), int(a_receiver)])
        post_pos_s = tuple(self.env.pos[0])
        post_pos_r = tuple(self.env.pos[1])
        if self.sf is not None:
            harvest_positions = []
            if a_sender == HARVEST:
                harvest_positions.append(post_pos_s)
            if int(a_receiver) == HARVEST:
                harvest_positions.append(post_pos_r)
            self.sf.step(harvest_positions)
        rec_r = next(r for r in self.env.last_records if int(r["agent"]) == 1)
        at_target = bool(post_pos_r == self.target)
        # V2-I1: target-only harvest reward; all other reward terms/dynamics unchanged.
        harvest_original = float(rec_r["harvest"])
        harvest_credited = harvest_original if (self.reward_mode == "original" or at_target) else 0.0
        corrected_total = float(rec_r["total"]) - harvest_original + harvest_credited
        # V2-I3: potential-based target-approach shaping (environment reward only).
        pre_dist = abs(pre_pos_r[0] - self.target[0]) + abs(pre_pos_r[1] - self.target[1])
        post_dist = abs(post_pos_r[0] - self.target[0]) + abs(post_pos_r[1] - self.target[1])
        shaping = float(TARGET_SHAPING_COEFF) * float(pre_dist - post_dist)
        if self.reward_mode != "target_harvest_shaped":
            shaping = 0.0
        corrected_total += shaping
        self._frames.append(self._obs_frame())
        self.steps += 1
        post_target_state = self.env.grid.states[self.target]
        post_target = (float(post_target_state.activation), float(post_target_state.memory),
                       float(post_target_state.fieldDepth), float(post_target_state.baseline),
                       float(post_target_state.structuralResistance))
        self.last_info = {
            "pre_pos_r": pre_pos_r,
            "post_pos_r": post_pos_r,
            "pre_pos_s": pre_pos_s,
            "post_pos_s": post_pos_s,
            "sender_action": int(a_sender),
            "receiver_action": int(a_receiver),
            "record": rec_r,
            "reward_original": float(rec_r["total"]),
            "reward_corrected": float(corrected_total),
            "harvest_original": harvest_original,
            "harvest_credited": float(harvest_credited),
            "shaping_reward": float(shaping),
            "target_pre": pre_target,
            "target_post": post_target,
            "target_usable": bool(post_target[0] < 0.01 and post_target[1] > 0.1),
            "at_target": at_target,
        }
        reward = float(rec_r["total"]) if self.reward_mode == "original" else float(corrected_total)
        return reward, self.last_info

    def target_state(self) -> Tuple[float, ...]:
        st = self.env.grid.states[self.target]
        return (float(st.activation), float(st.memory), float(st.fieldDepth),
                float(st.baseline), float(st.structuralResistance))

    def target_resource(self) -> float:
        return float(self.env.resource[self.target[1], self.target[0]])
