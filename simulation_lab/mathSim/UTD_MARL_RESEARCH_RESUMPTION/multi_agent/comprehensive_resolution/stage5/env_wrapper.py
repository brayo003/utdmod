"""Stage 5 environment wrapper, snapshots, and observation conditions.

This module does not modify the production environment.  It restores a frozen
pre-horizon snapshot (global step 400) and exposes only the observation channels
authorized for each registered Stage 5 condition.

Conditions (registered in manifests/stage5_execution_manifest.json):
    A_H1, A_H3, A_H5 : learned PPO, UTD RAW, history H=1/3/5
    B_H1             : learned PPO, scalar RAW (frozen scalar parameters), padded to 32
    C_H1, C_H5       : learned PPO, UTD BLIND (substrate fields removed), H=1/5
    E_H1             : learned PPO, spatially scrambled UTD RAW (full 5-field block
                       permutation), H=1
    F_H5             : learned PPO, UTD RAW, H=5 with temporal order shuffled in the
                       authorized history buffer
"""
from __future__ import annotations

from collections import deque
from typing import Any, Dict, Optional, Sequence, Tuple

import numpy as np

from preflight.common import MANIFESTS_DIR, RESULTS_DIR, init_production_backend, load_manifest
from preflight.scalar_field import ScalarField
from preflight.scalar_observation_wrapper import (
    HARVEST,
    REST,
    MOVE_N,
    MOVE_S,
    MOVE_W,
    MOVE_E,
    transform_scalar_observation,
    transform_utd_observation,
    scalar_observation_from_env,
)

DWELL = 400
HORIZON = 800
TOTAL_STEPS = 1200
OBS_DIM_UTD = 32
OBS_DIM_SCALAR_PADDED = 32
SCRAMBLE_PERM = (2, 0, 4, 1, 3)  # registered frozen permutation (same as Stage 4)

CONDITION_SPECS: Dict[str, Dict[str, Any]] = {
    "A_H1": {"substrate": "utd_raw", "H": 1, "shuffle_history": False, "condition_letter": "A"},
    "A_H3": {"substrate": "utd_raw", "H": 3, "shuffle_history": False, "condition_letter": "A"},
    "A_H5": {"substrate": "utd_raw", "H": 5, "shuffle_history": False, "condition_letter": "A"},
    "B_H1": {"substrate": "scalar_raw", "H": 1, "shuffle_history": False, "condition_letter": "B"},
    "C_H1": {"substrate": "utd_blind", "H": 1, "shuffle_history": False, "condition_letter": "C"},
    "C_H5": {"substrate": "utd_blind", "H": 5, "shuffle_history": False, "condition_letter": "C"},
    "E_H1": {"substrate": "utd_scrambled_full", "H": 1, "shuffle_history": False, "condition_letter": "E"},
    "F_H5": {"substrate": "utd_raw", "H": 5, "shuffle_history": True, "condition_letter": "F"},
}


def load_configs() -> Dict[str, Dict[str, Any]]:
    man = load_manifest("stage4_execution_manifest.json")
    return {c["id"]: c for c in man["configurations"]}


def step_towards(pos: Tuple[int, int], goal: Tuple[int, int]) -> int:
    x, y = int(pos[0]), int(pos[1])
    gx, gy = int(goal[0]), int(goal[1])
    if x < gx:
        return MOVE_E
    if x > gx:
        return MOVE_W
    if y < gy:
        return MOVE_S
    if y > gy:
        return MOVE_N
    return REST


def sender_action(step_index: int, sender_pos: Tuple[int, int], target: Tuple[int, int],
                  park: Tuple[int, int]) -> int:
    """Registered DwellThenLeave sender schedule (0-based global step)."""
    if step_index < DWELL:
        return HARVEST
    if tuple(sender_pos) != tuple(park):
        return step_towards(tuple(sender_pos), tuple(park))
    return REST


def transform_utd_scrambled_full(obs: np.ndarray) -> np.ndarray:
    """Stage 5 spatial scramble: permute the five substrate fields across the five
    local blocks using the frozen permutation, preserving each field's marginal
    distribution across the five cells, resource values, and normalised position.
    """
    o = np.asarray(obs, dtype=np.float32).copy()
    if o.shape != (32,):
        raise ValueError(f"expected 32-dim observation, got {o.shape}")
    blocks = o[:30].reshape(5, 6).copy()
    out_blocks = blocks.copy()
    for field in range(5):  # A, M, D, B, S
        for b in range(5):
            out_blocks[b, field] = blocks[SCRAMBLE_PERM[b], field]
    out = o.copy()
    out[:30] = out_blocks.reshape(-1)
    return out


_MA_ENV_CACHE = None


def _get_ma_env():
    global _MA_ENV_CACHE
    if _MA_ENV_CACHE is None:
        _MA_ENV_CACHE = init_production_backend()
    return _MA_ENV_CACHE


def build_snapshot(config: Dict[str, Any], distance: int) -> Dict[str, Any]:
    """Run the deterministic pre-horizon sender dwell (global steps 1..400)."""
    ma_env = _get_ma_env()
    env = ma_env.make_ma_env("A", seed=0, max_steps=TOTAL_STEPS)
    env.reset()
    target = tuple(int(x) for x in config["target"])
    start = tuple(int(x) for x in config[f"start_distance_{distance}"])
    park = tuple(int(x) for x in config["park"])
    env.pos[0] = target
    env.pos[1] = start
    sf = ScalarField(env.h, env.w)
    for _ in range(DWELL):
        env.step([HARVEST, REST])
        sf.step([tuple(env.pos[0])])
    assert env.t == DWELL
    assert tuple(env.pos[0]) == target and tuple(env.pos[1]) == start
    return {
        "grid_state": env.grid.state_matrix().copy(),
        "resource": env.resource.copy(),
        "P": sf.P.copy(),
        "target": target,
        "start": start,
        "park": park,
        "distance": int(distance),
    }


def prepare_snapshots_file(distance: int = 6) -> Tuple[str, Dict[str, Any]]:
    """Build and save snapshots for C1..C8 at the registered distance."""
    configs = load_configs()
    arrays: Dict[str, np.ndarray] = {}
    meta: Dict[str, Any] = {"distance": int(distance), "configs": {}}
    for cid in sorted(configs):
        snap = build_snapshot(configs[cid], distance)
        arrays[f"{cid}_grid"] = snap["grid_state"]
        arrays[f"{cid}_resource"] = snap["resource"]
        arrays[f"{cid}_P"] = snap["P"]
        meta["configs"][cid] = {
            "target": list(snap["target"]),
            "start": list(snap["start"]),
            "park": list(snap["park"]),
            "grid_shape": list(snap["grid_state"].shape),
            "resource_at_target": float(snap["resource"][snap["target"][1], snap["target"][0]]),
            "P_at_target": float(snap["P"][snap["target"][1], snap["target"][0]]),
        }
    out = RESULTS_DIR / f"stage5_snapshots_d{distance}.npz"
    np.savez_compressed(out, **arrays)
    meta["file"] = str(out.relative_to(RESULTS_DIR.parent))
    return str(out), meta


def load_snapshots_file(distance: int = 6) -> Dict[str, Dict[str, np.ndarray]]:
    path = RESULTS_DIR / f"stage5_snapshots_d{distance}.npz"
    data = np.load(path)
    out: Dict[str, Dict[str, np.ndarray]] = {}
    for cid in [f"C{i}" for i in range(1, 9)]:
        out[cid] = {
            "grid_state": data[f"{cid}_grid"].copy(),
            "resource": data[f"{cid}_resource"].copy(),
            "P": data[f"{cid}_P"].copy(),
        }
    return out


def restore_env(env, snap: Dict[str, Any], target: Tuple[int, int],
                start: Tuple[int, int]) -> None:
    """Restore env to the exact post-dwell (pre-horizon) state."""
    env.reset()
    env.grid._src = snap["grid_state"].copy()
    env.grid._dst = env.grid._src.copy()
    env.grid._sync_to_states(env.grid._src)
    env.resource = snap["resource"].copy()
    env.pos[0] = tuple(int(x) for x in target)
    env.pos[1] = tuple(int(x) for x in start)
    env.t = DWELL
    env.last_records = []
    env._private_grids = None
    env._shadow_grid = None


class Stage5Episode:
    """One receiver-horizon episode (800 steps) under a registered condition."""

    def __init__(self, config: Dict[str, Any], distance: int, condition: str,
                 snapshot: Dict[str, np.ndarray], rng: np.random.RandomState):
        if condition not in CONDITION_SPECS:
            raise ValueError(f"unknown condition {condition!r}")
        self.condition = condition
        self.spec = CONDITION_SPECS[condition]
        self.config = config
        self.distance = int(distance)
        self.target = tuple(int(x) for x in config["target"])
        self.start = tuple(int(x) for x in config[f"start_distance_{distance}"])
        self.park = tuple(int(x) for x in config["park"])
        self.rng = rng
        self.H = int(self.spec["H"])
        self.shuffle_history = bool(self.spec["shuffle_history"])
        self.substrate = self.spec["substrate"]

        ma_env = _get_ma_env()
        self.env = ma_env.make_ma_env("A", seed=0, max_steps=TOTAL_STEPS)
        restore_env(self.env, snapshot, self.target, self.start)
        self.sf = ScalarField(self.env.h, self.env.w) if self.substrate == "scalar_raw" else None
        if self.sf is not None:
            self.sf.P = snapshot["P"].copy()

        self._frames: deque = deque(maxlen=self.H)
        first = self._obs_frame()
        for _ in range(self.H):
            self._frames.append(first.copy())
        self.steps = 0
        self.last_info: Dict[str, Any] = {}

    # ---------------------------------------------------------------- observation
    def _obs_frame(self) -> np.ndarray:
        if self.substrate == "scalar_raw":
            o12 = scalar_observation_from_env(self.env, 1, self.sf)
            o12 = transform_scalar_observation(o12, "RAW")
            out = np.zeros(OBS_DIM_SCALAR_PADDED, dtype=np.float32)
            out[:len(o12)] = o12
            return out
        raw = np.asarray(self.env._obs_single(1), dtype=np.float32)
        if self.substrate == "utd_raw":
            return transform_utd_observation(raw, "RAW")
        if self.substrate == "utd_blind":
            return transform_utd_observation(raw, "BLIND")
        if self.substrate == "utd_scrambled_full":
            return transform_utd_scrambled_full(raw)
        raise RuntimeError(f"unhandled substrate {self.substrate!r}")

    def observe(self) -> np.ndarray:
        """Flattened authorized observation input (H frames, oldest first).

        For the temporal-shuffle condition F only the already-authorized history
        buffer is permuted; no future observation can enter the buffer.
        """
        frames = list(self._frames)
        if self.shuffle_history:
            order = self.rng.permutation(len(frames))
            frames = [frames[i] for i in order]
        return np.concatenate(frames).astype(np.float32)

    @property
    def obs_dim(self) -> int:
        return OBS_DIM_UTD * self.H

    # ---------------------------------------------------------------- step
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
        # Append the post-step observation (used by the NEXT decision only).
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
            "target_pre": pre_target,
            "target_post": post_target,
            "target_usable": bool(post_target[0] < 0.01 and post_target[1] > 0.1),
            "at_target": bool(post_pos_r == self.target),
        }
        return float(rec_r["total"]), self.last_info

    def target_state(self) -> Tuple[float, ...]:
        st = self.env.grid.states[self.target]
        return (float(st.activation), float(st.memory), float(st.fieldDepth),
                float(st.baseline), float(st.structuralResistance))

    def target_resource(self) -> float:
        return float(self.env.resource[self.target[1], self.target[0]])
