"""
models/no_substrate.py
======================
Model D -- No-substrate baseline (check.txt §4 Model D).

An environment in which agents have NO persistent shared environmental trace.  This is the
independent-agent control.  It retains the same task, resources, movement, actions and reward
conditions (those live in the harness, not here); the substrate simply stores nothing.

deposit() and evolve() are no-ops; every observation channel is empty/zero.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

from substrate_interface import ChannelSpec, Substrate

Pos = Tuple[int, int]


class NoSubstrate(Substrate):
    name = "D_none"

    def reset(self, *, seed: int, grid_size: Tuple[int, int]) -> None:
        self._grid_size = (int(grid_size[0]), int(grid_size[1]))

    def deposit(self, agent_id: int, position: Pos, action: int, harvest_yield: float) -> None:
        return None

    def evolve(self) -> None:
        return None

    def channels(self) -> List[ChannelSpec]:
        return []

    def value(self, x: int, y: int, channel: str) -> float:
        return 0.0

    def observe(self, position: Pos, radius: int = 1) -> np.ndarray:
        return np.zeros(0, dtype=np.float32)

    def get_state(self) -> dict:
        return {"fields": {}}

    def diagnostics(self) -> dict:
        return {"name": self.name, "field_count": 0,
                "memory_total": 0.0, "memory_max": 0.0, "memory_mean": 0.0,
                "activation_total": 0.0, "nonzero_memory_cells": 0}
