"""
environment/observation_adapter.py
==================================
Observation adapters for the comparative benchmark (check.txt decision #2, AS CORRECTED).

Two modes
---------
1. Capacity-controlled (CC), fixed OBS_DIM = 5*6 + 2 = 32:
       one COMMON TASK channel (normalised resource) + FIVE SUBSTRATE SLOTS per sampled cell.
   The six channels per cell are NOT six interchangeable substrate channels; slot 1..5 are a
   fixed budget into which each substrate maps its own physical variables, and unused slots are
   STRUCTURAL ZEROS with an explicit mask (see `slot_mask`).  An agent must be able to tell an
   absent channel from a physically measured zero -- the mask is the documented semantics.

       channel 0            : resource (task)     -- every model
       substrate slot 1     : UTD activation      | A pheromone P | B T+        | D zero
       substrate slot 2     : UTD memory          | A zero        | B T-        | D zero
       substrate slot 3     : UTD field depth     | A zero        | B zero      | D zero
       substrate slot 4     : UTD baseline        | A zero        | B zero      | D zero
       substrate slot 5     : UTD structural res. | A zero        | B zero      | D zero

2. Native: each substrate's OWN natural representation (`substrate.observe`) concatenated with
   per-cell normalised resource and the normalised position.  Dimensions DIFFER by model and the
   adapter is explicit about them; a shared policy must not silently force them into one
   architecture without this documented adapter.
"""
from __future__ import annotations

from typing import List, Tuple

import numpy as np

import cstig_common as C

# slot index (1..5) -> channel name for each substrate, or None for a structural zero.
SLOTS = {
    "C_utd": ("activation", "memory", "fieldDepth", "baseline", "structuralResistance"),
    "A_pheromone": ("pheromone", None, None, None, None),
    "B_stigmergy": ("T_plus", "T_minus", None, None, None),
    "D_none": (None, None, None, None, None),
}


def slot_mask(substrate_name: str) -> Tuple[bool, ...]:
    """Per-slot occupancy: True = a real substrate channel, False = structural zero.

    A False slot is exactly 0.0 BY CONSTRUCTION and carries no measurement -- it must be masked
    or ignored, never interpreted as a measured zero.
    """
    return tuple(ch is not None for ch in SLOTS[substrate_name])


def describe_capacity_controlled() -> dict:
    return {
        "obs_dim": C.CC_OBS_DIM,
        "sampled_cells": [list(off) for off in C.VON_NEUMANN],
        "channel_0": "resource (task, normalised)",
        "substrate_slots": 5,
        "per_model_slots": {k: list(v) for k, v in SLOTS.items()},
        "per_model_mask": {k: list(slot_mask(k)) for k in SLOTS},
        "note": "resource channel is FIRST; slots 1..5 follow. Structural zeros carry a mask.",
    }


def _resource_norm(env, nx: int, ny: int) -> float:
    return float(env.resource[ny, nx]) / max(1.0, float(env.initial_resource))


def cc_observe(env, i: int) -> np.ndarray:
    """Capacity-controlled observation for agent `i`: 5 cells * 6 channels + 2 position = 32."""
    x, y = env.pos[i]
    w, h = env._grid_size
    name = env.substrate.name
    slots = SLOTS[name]
    parts: List[float] = []
    for dx, dy in C.VON_NEUMANN:
        nx, ny = x + dx, y + dy
        inside = (0 <= nx < w and 0 <= ny < h)
        parts.append(_resource_norm(env, nx, ny) if inside else 0.0)
        for ch in slots:
            if ch is None:
                parts.append(0.0)
            else:
                parts.append(float(env.substrate.value(nx, ny, ch)) if inside else 0.0)
    parts.append(x / max(1, w - 1))
    parts.append(y / max(1, h - 1))
    return np.array(parts, dtype=np.float32)


def native_observe(env, i: int) -> np.ndarray:
    """Each substrate's own representation + per-cell resource + position (dims vary)."""
    x, y = env.pos[i]
    w, h = env._grid_size
    res = [(_resource_norm(env, x + dx, y + dy)
            if (0 <= x + dx < w and 0 <= y + dy < h) else 0.0)
           for dx, dy in C.VON_NEUMANN]
    parts = [np.array(res, dtype=np.float32), env.substrate.observe((x, y))]
    parts.append(np.array([x / max(1, w - 1), y / max(1, h - 1)], dtype=np.float32))
    return np.concatenate(parts).astype(np.float32)


# number of channels each substrate natively exposes per cell.
_NATIVE_CHANNELS = {"C_utd": 5, "A_pheromone": 1, "B_stigmergy": 2, "D_none": 0}


def native_dim(substrate_name: str) -> int:
    """Native observation dimension: 5 resource + 5*native_channels + 2 position."""
    n = _NATIVE_CHANNELS[substrate_name]
    return len(C.VON_NEUMANN) + len(C.VON_NEUMANN) * n + 2
