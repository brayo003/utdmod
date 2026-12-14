"""
phase13a_maps.py
================
Pre-registered resource-capacity maps for E1-E4.

All maps have exactly 1024.0 total initial capacity and initial resource.  Thus the
four spatial conditions differ in distribution, not in total resource endowment.
Each seed produces a distinct but comparable map; maps are identical across backends
for a given (environment, seed).

E1  uniform  : 32x32 cells, capacity jittered +/-20% around 1.0 and rescaled to 1024.
E2  patchy   : eight separated 4x4 patches, capacity 8.0 per patch cell; the whole
               patch set is shifted by a seed-dependent offset (no overlaps).
E3  dynamic  : initially identical to E2 at t=0; after step 60 each patch's capacity
               oscillates (0.6 +/- 0.4 of 8.0) with a seed-dependent phase.  Resource
               is always capped by current capacity; initial resource remains 1024.
E4  sparse   : 64 isolated cells on an 8x8 lattice (spacing 4), capacity 16.0,
               shifted by a seed-dependent offset.
"""
from __future__ import annotations

import hashlib
import math
from typing import List, Tuple

import numpy as np

import phase13a_common as P

Pos = Tuple[int, int]

# Eight non-overlapping 4x4 patch origins (upper-left corner), deliberately separated.
PATCH_ORIGINS: Tuple[Pos, ...] = (
    (3, 3), (14, 3), (25, 3),
    (3, 14),           (25, 14),
    (3, 25), (14, 25), (25, 25),
)


def _blank() -> np.ndarray:
    return np.zeros((P.GRID[1], P.GRID[0]), dtype=np.float64)


def _seed_rng(env_name: str, seed: int) -> np.random.RandomState:
    name_hash = int(hashlib.sha256(env_name.encode()).hexdigest()[:8], 16)
    return np.random.RandomState((int(seed) * 1000003 + name_hash) % (2 ** 32 - 1))


def _patch_offsets(seed: int) -> Tuple[int, int]:
    # Patches occupy x/y in 3..28; +/-1 shift preserves separation and bounds.
    return (int(seed) % 3 - 1, (int(seed) // 3) % 3 - 1)


def _shifted_origins(seed: int) -> Tuple[Pos, ...]:
    dx, dy = _patch_offsets(seed)
    return tuple((x + dx, y + dy) for x, y in PATCH_ORIGINS)


def uniform_capacity(seed: int) -> np.ndarray:
    rng = _seed_rng("E1_uniform", seed)
    cap = 1.0 * (0.8 + 0.4 * rng.rand(P.GRID[1], P.GRID[0]))
    cap *= P.TOTAL_INITIAL_RESOURCE / cap.sum()
    return cap


def patchy_capacity(seed: int) -> np.ndarray:
    cap = _blank()
    per_cell = P.TOTAL_INITIAL_RESOURCE / (len(PATCH_ORIGINS) * 16.0)
    for x0, y0 in _shifted_origins(seed):
        cap[y0:y0 + 4, x0:x0 + 4] = per_cell
    return cap


def sparse_capacity(seed: int) -> np.ndarray:
    cap = _blank()
    off = int(seed) % 4
    coords = tuple((c + off) % 32 for c in (2, 6, 10, 14, 18, 22, 26, 30))
    per_cell = P.TOTAL_INITIAL_RESOURCE / 64.0
    for y in coords:
        for x in coords:
            cap[y, x] = per_cell
    return cap


def capacity_at(env_name: str, t: int, seed: int) -> np.ndarray:
    """Current per-cell capacity.  Deterministic in (env_name, t, seed)."""
    if env_name == "E1_uniform":
        return uniform_capacity(seed)
    if env_name in ("E2_patchy", "E3_dynamic"):
        if env_name == "E2_patchy" or t < 60:
            return patchy_capacity(seed)
        cap = _blank()
        rng = _seed_rng("E3_phases", seed)
        phases = rng.uniform(0.0, 2.0 * math.pi, len(PATCH_ORIGINS))
        per_cell = P.TOTAL_INITIAL_RESOURCE / (len(PATCH_ORIGINS) * 16.0)
        for i, (x0, y0) in enumerate(_shifted_origins(seed)):
            factor = 0.6 + 0.4 * math.cos(2.0 * math.pi * (t - 60) / 240.0 + phases[i])
            factor = max(0.0, factor)
            cap[y0:y0 + 4, x0:x0 + 4] = per_cell * factor
        return cap
    if env_name == "E4_sparse":
        return sparse_capacity(seed)
    raise ValueError(env_name)


def initial_capacity(env_name: str, seed: int) -> np.ndarray:
    cap = capacity_at(env_name, 0, seed)
    total = float(cap.sum())
    if abs(total - P.TOTAL_INITIAL_RESOURCE) > 1e-9:
        raise AssertionError(f"{env_name}: initial capacity {total} != {P.TOTAL_INITIAL_RESOURCE}")
    return cap


def resource_bearing_cells(env_name: str, seed: int) -> np.ndarray:
    return initial_capacity(env_name, seed) > 0.0


def summarize_map(env_name: str, seed: int) -> dict:
    cap = initial_capacity(env_name, seed)
    nz = cap > 0
    return {
        "environment": env_name,
        "seed": int(seed),
        "total_initial_capacity": float(cap.sum()),
        "resource_bearing_cells": int(nz.sum()),
        "capacity_min_nonzero": float(cap[nz].min()) if nz.any() else 0.0,
        "capacity_max": float(cap.max()),
        "capacity_mean_all_cells": float(cap.mean()),
        "unique_capacity_count": int(len(set(np.round(cap[nz], 12)))),
    }


def all_map_summaries() -> List[dict]:
    return [summarize_map(e, s) for e in P.ENVIRONMENTS for s in P.SEEDS]
