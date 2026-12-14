"""
models/utd_adapter.py
=====================
Model C -- UTD substrate, connected through an adapter (check.txt §4 Model C, §3.2).

Requirements honoured:
  * uses the ACTUAL frozen implementation (`java_faithful_substrate.Grid`, optional `AccelGrid`);
  * preserves all field equations, coefficients, update order, numerical behaviour;
  * no UTD production modification (this file only wraps, never edits);
  * adapter validated against the frozen implementation (tests/test_utd_parity.py,
    tests/test_environment_equivalence.py -- bit-identical).

The adapter owns a `Grid` and re-expresses the production impulse interface
(`ext[(x,y)] += impulse_magnitude`, `ext_blocks[(x,y)] += 1`) that FaithfulMARLEnv feeds to
`Grid.integrate`.  Only HARVEST deposits (production semantics: impulse is action-gated,
independent of yield).
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

import cstig_common as C
from substrate_interface import ChannelSpec, Substrate

Pos = Tuple[int, int]

# The five observable UTD substrate fields, in PRODUCTION observation-block order.
UTD_CHANNELS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")


class UTDSubstrate(Substrate):
    name = "C_utd"

    def __init__(self, *, impulse_magnitude: float = C.IMPULSE, backend: str = "reference"):
        assert backend in ("reference", "accelerated"), backend
        self.impulse_magnitude = float(impulse_magnitude)
        self.backend = backend
        self.grid = None
        self._ext: Dict[Pos, float] = {}
        self._blocks: Dict[Pos, float] = {}

    # ---------------------------------------------------------------- lifecycle
    def reset(self, *, seed: int, grid_size: Tuple[int, int]) -> None:
        self._grid_size = (int(grid_size[0]), int(grid_size[1]))
        w, h = self._grid_size
        coords = [(x, z) for x in range(w) for z in range(h)]
        p = C.JParams()
        if self.backend == "accelerated":
            from accelerated_substrate import AccelGrid  # noqa: E402 (optional dependency)
            self.grid = AccelGrid(coords, p)
        else:
            self.grid = C.Grid(coords, p)
        self._ext = {}
        self._blocks = {}

    # ---------------------------------------------------------------- dynamics
    def deposit(self, agent_id: int, position: Pos, action: int, harvest_yield: float) -> None:
        if action == C.HARVEST:
            x, y = position
            self._ext[(x, y)] = self._ext.get((x, y), 0.0) + self.impulse_magnitude
            self._blocks[(x, y)] = self._blocks.get((x, y), 0.0) + 1.0

    def evolve(self) -> None:
        ext, blocks = self._ext, self._blocks
        self.grid.integrate(lambda pos: ext.get(pos, 0.0), lambda pos: blocks.get(pos, 0.0))
        self._ext = {}
        self._blocks = {}

    # ---------------------------------------------------------------- observation
    def channels(self) -> List[ChannelSpec]:
        return [
            ChannelSpec("activation", "UTD activation field A", 0.0, 4.0),
            ChannelSpec("memory", "UTD memory field M", 0.0, 2.0),
            ChannelSpec("fieldDepth", "UTD field depth D", 0.0, 2.0),
            ChannelSpec("baseline", "UTD regional baseline B", 0.0, 4.0),
            ChannelSpec("structuralResistance", "UTD structural resistance S", 0.0, 1.0),
        ]

    def value(self, x: int, y: int, channel: str) -> float:
        return float(getattr(self.grid.states[(x, y)], channel))

    def observe(self, position: Pos, radius: int = 1) -> np.ndarray:
        x, y = position
        parts = [self._cell_vector(x, y)]
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            w, h = self._grid_size
            parts.append(self._cell_vector(nx, ny) if (0 <= nx < w and 0 <= ny < h)
                         else np.zeros(len(UTD_CHANNELS), dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)

    # ---------------------------------------------------------------- Tier-2 hook
    def inhibition_fields(self, x: int, y: int) -> Tuple[float, float]:
        st = self.grid.states[(x, y)]
        return float(st.activation), float(st.fieldDepth)

    def memory_field(self) -> np.ndarray:
        return self.field_array("memory")

    # ---------------------------------------------------------------- introspection
    def get_state(self) -> dict:
        return {ch: self.field_array(ch).tolist() for ch in UTD_CHANNELS}

    def diagnostics(self) -> dict:
        m = self.field_array("memory")
        a = self.field_array("activation")
        return {
            "name": self.name,
            "field_count": len(UTD_CHANNELS),
            "memory_total": float(m.sum()),
            "memory_max": float(m.max()),
            "memory_mean": float(m.mean()),
            "activation_total": float(a.sum()),
            "nonzero_memory_cells": int(np.count_nonzero(m > C.GATE_M)),
        }
