"""
interfaces/substrate_interface.py
=================================
Common `Substrate` contract shared by Models A/B/C/D (Phase 12A, check.txt §6).

Invariants (enforced by tests/test_interfaces.py):
  * identical method contract for every backend;
  * deterministic behaviour where the underlying model is deterministic;
  * explicit RNG objects where stochasticity exists;
  * consistent (x, y) coordinate convention matching production (MOVE_DELTA);
  * documented boundary conditions + explicit update order;
  * NO reward calculation inside the substrate;
  * NO agent-policy logic inside the substrate;
  * NO direct agent-to-agent communication through the interface.

The environment decides when agents act and when the substrate evolves; the substrate only
implements its environmental dynamics.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np

Pos = Tuple[int, int]


@dataclass(frozen=True)
class ChannelSpec:
    """One observable substrate channel exposed by a backend."""
    name: str
    description: str
    lo: float = 0.0             # nominal lower bound (for capacity-controlled normalisation)
    hi: float = 1.0             # nominal upper bound
    origin: str = "substrate"  # "substrate" | "task" (resource) | "position"


class Substrate(ABC):
    """Abstract environmental substrate.  See module docstring for invariants."""

    name: str = "abstract"

    # ---------------------------------------------------------------- lifecycle
    @abstractmethod
    def reset(self, *, seed: int, grid_size: Tuple[int, int]) -> None:
        """(Re)initialise to a deterministic initial field."""

    # ---------------------------------------------------------------- dynamics
    @abstractmethod
    def deposit(self, agent_id: int, position: Pos, action: int, harvest_yield: float) -> None:
        """Record an agent action as a (possible) environmental modification.

        The substrate decides whether the action deposits anything; the environment has
        already resolved movement/collision and resource depletion before calling this.
        """

    @abstractmethod
    def evolve(self) -> None:
        """Advance the substrate dynamics exactly one tick (deposition already applied)."""

    # ---------------------------------------------------------------- observation
    @abstractmethod
    def channels(self) -> List[ChannelSpec]:
        """Ordered list of this substrate's own observable channels."""

    @abstractmethod
    def value(self, x: int, y: int, channel: str) -> float:
        """Value of `channel` at cell (x, y)."""

    @abstractmethod
    def observe(self, position: Pos, radius: int = 1) -> np.ndarray:
        """Native local observation: concatenated channel vectors over the cell neighbourhood."""

    # ---------------------------------------------------------------- introspection
    @abstractmethod
    def get_state(self) -> dict:
        """Full field snapshot (read-only).  Must be JSON-serialisable for manifests."""

    @abstractmethod
    def diagnostics(self) -> dict:
        """Magnitudes / spread / persistence-style summary used by Stage-1 characterization."""

    # ---------------------------------------------------------------- shared helpers
    def field_array(self, channel: str) -> np.ndarray:
        """(H, W) float64 array for `channel` (default generic implementation)."""
        w, h = self._grid_size
        out = np.empty((h, w), dtype=np.float64)
        for y in range(h):
            for x in range(w):
                out[y, x] = self.value(x, y, channel)
        return out

    def _cell_vector(self, x: int, y: int) -> np.ndarray:
        return np.array([self.value(x, y, c.name) for c in self.channels()], dtype=np.float32)

    # set by reset()
    _grid_size: Tuple[int, int] = (0, 0)

    # Optional hook for Tier-2 (UTD-native) regen inhibition.  Backends that do not carry
    # activation/fieldDepth must NOT be used in Tier 2; they raise here.
    def inhibition_fields(self, x: int, y: int) -> Tuple[float, float]:
        raise NotImplementedError(
            f"{self.name}: Tier-2 regen inhibition requires UTD activation/fieldDepth fields")
