"""Observation-interface validation for UTD and matched scalar channels.

UTD production observation: 32-dim = five 6-entry blocks (self, N, S, W, E)
with fields (A, M, D, B, S, resource_norm), then normalised (x, y).

Scalar comparator observation: same five-cell local geometry and same resource
and position information, but one scalar channel P in place of the five UTD
substrate fields: five 2-entry blocks (P, resource_norm), then (x, y) -> 12-dim.
No target coordinate, sender position, or global field map enters either
deployable observation.
"""
from __future__ import annotations

import inspect
from typing import Dict, Sequence, Tuple

import numpy as np

from .common import SCRIPTS_DIR
from .scalar_field import DELTA, DIFFUSION, DECAY, ScalarField

# UTD observation constants (verified against scripts/observation_wrappers.py and ma_env.py)
UTD_OBS_DIM = 32
UTD_BLOCK_SIZE = 6
UTD_N_BLOCKS = 5
UTD_FIELD_INDEX = {"A": 0, "M": 1, "D": 2, "B": 3, "S": 4, "resource": 5}
UTD_ARMS = ("RAW", "LOG", "BLIND", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY", "SCRAMBLED")
UTD_SCRAMBLE_PERM = (2, 0, 4, 1, 3)  # output block b <- input block perm[b]

# Scalar comparator observation constants
SCALAR_OBS_DIM = 12
SCALAR_BLOCK_SIZE = 2
SCALAR_N_BLOCKS = 5
SCALAR_P_INDEX = 0
SCALAR_RESOURCE_INDEX = 1
SCALAR_ARMS = ("RAW", "LOG", "BLIND", "SCRAMBLED")
SCALAR_SCRAMBLE_PERM = UTD_SCRAMBLE_PERM

# Production action encoding (verified from faithful_marl_env.py)
HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W = 0, 1, 2, 3, 4, 5
NEIGHBOUR_ACTIONS = (MOVE_N, MOVE_S, MOVE_W, MOVE_E)  # blocks N,S,W,E


def log_transform(x: np.ndarray) -> np.ndarray:
    """T(x) = sign(x) * log10(1 + |x| / 1e-8) / 8, T(0)=0 (frozen transform)."""
    x = np.asarray(x, dtype=np.float64)
    return np.sign(x) * np.log10(1.0 + np.abs(x) / 1e-8) / 8.0


def transform_utd_observation(obs: np.ndarray, arm: str) -> np.ndarray:
    """All UTD observation arms, including SCRAMBLED; never mutates input."""
    if arm not in UTD_ARMS:
        raise ValueError(f"unknown UTD observation arm {arm!r}; expected one of {UTD_ARMS}")
    o = np.asarray(obs, dtype=np.float32).copy()
    if o.shape != (UTD_OBS_DIM,):
        raise ValueError(f"expected UTD observation shape ({UTD_OBS_DIM},), got {o.shape}")
    if arm == "RAW":
        return o
    if arm == "LOG":
        out = o.copy()
        for b in range(UTD_N_BLOCKS):
            start = b * UTD_BLOCK_SIZE
            out[start:start + 5] = log_transform(o[start:start + 5]).astype(np.float32)
        return out
    if arm == "SCRAMBLED":
        out = o.copy()
        for b in range(UTD_N_BLOCKS):
            src = UTD_SCRAMBLE_PERM[b]
            out[b * UTD_BLOCK_SIZE + UTD_FIELD_INDEX["M"]] = o[
                src * UTD_BLOCK_SIZE + UTD_FIELD_INDEX["M"]
            ]
        return out
    out = o.copy()
    for b in range(UTD_N_BLOCKS):
        start = b * UTD_BLOCK_SIZE
        if arm == "BLIND":
            out[start:start + 5] = 0.0
        else:
            keep = UTD_FIELD_INDEX[arm.split("_")[0]]
            for j in range(5):
                if j != keep:
                    out[start + j] = 0.0
    return out


def transform_scalar_observation(obs: np.ndarray, arm: str) -> np.ndarray:
    """Scalar observation arms with identical local geometry/scaling transforms."""
    if arm not in SCALAR_ARMS:
        raise ValueError(f"unknown scalar observation arm {arm!r}; expected one of {SCALAR_ARMS}")
    o = np.asarray(obs, dtype=np.float32).copy()
    if o.shape != (SCALAR_OBS_DIM,):
        raise ValueError(f"expected scalar observation shape ({SCALAR_OBS_DIM},), got {o.shape}")
    p_idx = [b * SCALAR_BLOCK_SIZE + SCALAR_P_INDEX for b in range(SCALAR_N_BLOCKS)]
    if arm == "RAW":
        return o
    out = o.copy()
    if arm == "LOG":
        for idx in p_idx:
            out[idx] = np.float32(log_transform(np.array([o[idx]]))[0])
        return out
    if arm == "BLIND":
        for idx in p_idx:
            out[idx] = 0.0
        return out
    # SCRAMBLED: fixed permutation of the five P cells; resource/position unchanged
    for b in range(SCALAR_N_BLOCKS):
        src = SCALAR_SCRAMBLE_PERM[b]
        out[b * SCALAR_BLOCK_SIZE + SCALAR_P_INDEX] = o[
            src * SCALAR_BLOCK_SIZE + SCALAR_P_INDEX
        ]
    return out


def scalar_observation_at(P: np.ndarray, resource: np.ndarray,
                          pos: Sequence[int], w: int, h: int,
                          initial_resource: float = 100.0) -> np.ndarray:
    """Build the 12-dim scalar local observation at `pos`.

    Reads only the self + N/S/W/E cells.  Out-of-bounds neighbours contribute
    zeros (matching production 5-cell boundary semantics).
    """
    x, y = int(pos[0]), int(pos[1])
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError("agent position outside grid")
    parts = []
    for dx, dy in ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)):
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            res_norm = float(resource[ny, nx]) / max(1.0, float(initial_resource))
            parts.append(np.array([float(P[ny, nx]), res_norm], dtype=np.float32))
        else:
            parts.append(np.zeros(SCALAR_BLOCK_SIZE, dtype=np.float32))
    parts.append(np.array([x / max(1, w - 1), y / max(1, h - 1)], dtype=np.float32))
    return np.concatenate(parts).astype(np.float32)


def scalar_observation_from_env(env, agent_idx: int, field: ScalarField) -> np.ndarray:
    """Local scalar observation using the production env's geometry and resource."""
    return scalar_observation_at(field.P, env.resource, env.pos[agent_idx],
                                 env.w, env.h, env.initial_resource)


def parse_utd_observation(obs: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (blocks[5,6], position[2]) from a UTD observation; no env access."""
    o = np.asarray(obs, dtype=np.float32)
    if o.shape != (UTD_OBS_DIM,):
        raise ValueError(f"expected UTD observation shape ({UTD_OBS_DIM},), got {o.shape}")
    blocks = o[:30].reshape(UTD_N_BLOCKS, UTD_BLOCK_SIZE)
    position = o[30:32]
    return blocks, position


def local_m_values(obs: np.ndarray) -> np.ndarray:
    """M channel of the five-cell block in production order (self,N,S,W,E)."""
    blocks, _ = parse_utd_observation(obs)
    return blocks[:, UTD_FIELD_INDEX["M"]].astype(np.float64)


class LocalMGradientController:
    """Deployable local reader using only the five-cell observation block.

    Rule (frozen): if max observed M < 1e-3, HARVEST in place; else ascend the
    observed M gradient toward the highest neighbour, latch at a local maximum,
    then REST.  No target, sender, or global field access.
    """

    def __init__(self, threshold: float = 1e-3, eps: float = 1e-12):
        self.threshold = float(threshold)
        self.eps = float(eps)
        self.latched = False

    def reset(self) -> None:
        self.latched = False

    def act(self, obs: np.ndarray) -> int:
        m = local_m_values(obs)
        if float(np.max(m)) < self.threshold:
            return HARVEST
        if self.latched:
            return REST
        diffs = m[1:] - m[0]
        best = int(np.argmax(diffs))
        if float(diffs[best]) > self.eps:
            return NEIGHBOUR_ACTIONS[best]
        self.latched = True
        return REST


def no_privileged_inputs() -> bool:
    """Static signature check: deployable transforms accept only obs and arm."""
    ok = True
    for fn in (transform_utd_observation, transform_scalar_observation):
        sig = inspect.signature(fn)
        ok = ok and list(sig.parameters.keys()) == ["obs", "arm"]
    return ok
