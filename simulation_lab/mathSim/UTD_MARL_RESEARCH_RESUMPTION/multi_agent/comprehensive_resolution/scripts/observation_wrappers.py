"""Isolated observation wrappers for the Stage 4 observation arms.

These wrappers act ONLY on the 32-dim production observation vector. They never receive
target coordinates, sender position, or global field maps. They do not modify the
production environment, substrate, or reward.
"""
from __future__ import annotations

import numpy as np

OBS_DIM = 32
N_BLOCKS = 5
BLOCK_SIZE = 6
FIELD_INDEX = {"A": 0, "M": 1, "D": 2, "B": 3, "S": 4}
ARMS = ("RAW", "LOG", "BLIND", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY")


def log_transform(x: np.ndarray) -> np.ndarray:
    """T(x) = sign(x) * log10(1 + |x|/1e-8) / 8, with T(0)=0."""
    x = np.asarray(x, dtype=np.float64)
    return np.sign(x) * np.log10(1.0 + np.abs(x) / 1e-8) / 8.0


def transform_observation(obs: np.ndarray, arm: str) -> np.ndarray:
    if arm not in ARMS:
        raise ValueError(f"unknown observation arm {arm!r}; expected one of {ARMS}")
    o = np.asarray(obs, dtype=np.float32).copy()
    if o.shape != (OBS_DIM,):
        raise ValueError(f"expected observation shape ({OBS_DIM},), got {o.shape}")

    # substrate blocks are the first 30 entries; 30:32 are normalised position
    if arm == "RAW":
        return o

    if arm == "LOG":
        out = o.copy()
        for b in range(N_BLOCKS):
            start = b * BLOCK_SIZE
            out[start:start + 5] = log_transform(o[start:start + 5]).astype(np.float32)
        return out

    # BLIND and *_ONLY zero selected substrate fields; keep res_norm and position.
    out = o.copy()
    for b in range(N_BLOCKS):
        start = b * BLOCK_SIZE
        if arm == "BLIND":
            out[start:start + 5] = 0.0
        else:
            keep = FIELD_INDEX[arm.split("_")[0]]
            for j in range(5):
                if j != keep:
                    out[start + j] = 0.0
    return out


def no_privileged_inputs() -> bool:
    """Static check: wrapper signature accepts only obs and arm."""
    import inspect
    sig = inspect.signature(transform_observation)
    return list(sig.parameters.keys()) == ["obs", "arm"]
