"""
models/virtual_pheromone.py
===========================
Model A -- continuous spatial pheromone (the PRIMARY conventional stigmergy baseline).

Primary source (verified)
-------------------------
Heiko Hamann and Heinz Woern, "An Analytical and Spatial Model of Foraging in a Swarm of
Robots", Swarm Robotics (SAB 2006), LNCS 4433, pp. 43-55.
    * the pheromone is a continuous intensity laid on a fixed grid of patches;
    * the per-patch update is  i_{t+1} = (1 - e - d) i_t + d * sum_{n in N} (i_n - i_t),
      i.e. evaporation rate `e` + diffusion rate `d` over the von-Neumann neighbourhood N;
    * patches are stable / non-negative for a reasonable (e, d) choice.
This maps EXACTLY onto `_diffusion.diffuse_evaporate_step` with rho = e and D = d.

Two deposition variants (kept SEPARATE -- never merged; see check.txt decision #3)
----------------------------------------------------------------------------------
A1 (primary)  constant deposition, independent of solution quality:
                  Q_t(x) = q   if a successful harvest happened at x, else 0.
A2 (secondary) quality-dependent algorithmic reinforcement -- this is the ACO-style rule
                  (Dorigo & Stuetzle, "Ant Colony Optimization"), in which the reinforcement
                  magnitude scales with solution quality / yield.  Classical ACO reinforces
                  solution-construction components (graph edges) by solution quality; applying
                  it to a SPATIAL FIELD is an ADAPTATION and is labelled as such.  ACO is NOT
                  simply another name for a spatial pheromone.

Boundary / update order
-----------------------
Reflecting boundaries.  Deposition is buffered in `deposit()` and applied once, together with
the diffusion+evaporation of the NEXT tick, inside `evolve()` (the production convention).
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

import cstig_common as C
from substrate_interface import ChannelSpec, Substrate
from _diffusion import diffuse_evaporate_step, is_stable, stability_bound

Pos = Tuple[int, int]

VARIANTS = ("A1_constant", "A2_quality")


class VirtualPheromone(Substrate):
    name = "A_pheromone"

    def __init__(self, *, rho: float = 0.05, D: float = 0.20, q: float = 1.0,
                 variant: str = "A1_constant", yield_ref: float = C.HARVEST_YIELD):
        assert variant in VARIANTS, variant
        if not is_stable(rho, D):
            raise ValueError(
                f"unstable reals: D={D} exceeds (1-rho)/4={stability_bound(rho)}")
        self.rho = float(rho)
        self.D = float(D)
        self.q = float(q)
        self.variant = variant
        self.yield_ref = float(yield_ref)
        self.P = None
        self._pending = None

    # ---------------------------------------------------------------- lifecycle
    def reset(self, *, seed: int, grid_size: Tuple[int, int]) -> None:
        self._grid_size = (int(grid_size[0]), int(grid_size[1]))
        w, h = self._grid_size
        self.P = np.zeros((h, w), dtype=np.float64)
        self._pending = np.zeros((h, w), dtype=np.float64)

    # ---------------------------------------------------------------- dynamics
    def deposit(self, agent_id: int, position: Pos, action: int, harvest_yield: float) -> None:
        if action != C.HARVEST:
            return
        x, y = position
        if self.variant == "A1_constant":
            q = self.q
        else:  # A2: quality-dependent reinforcement (ACO-style; spatialised -> adaptation)
            q = self.q * min(1.0, float(harvest_yield) / self.yield_ref)
        self._pending[y, x] += q

    def evolve(self) -> None:
        self.P = diffuse_evaporate_step(self.P, self.rho, self.D, self._pending)
        self._pending = np.zeros_like(self.P)

    # ---------------------------------------------------------------- observation
    def channels(self) -> List[ChannelSpec]:
        return [ChannelSpec("pheromone", "continuous spatial pheromone P (Model A)", 0.0, 4.0)]

    def value(self, x: int, y: int, channel: str) -> float:
        return float(self.P[y, x])

    def observe(self, position: Pos, radius: int = 1) -> np.ndarray:
        x, y = position
        w, h = self._grid_size
        out = []
        for dx, dy in C.VON_NEUMANN:
            nx, ny = x + dx, y + dy
            out.append(self.P[ny, nx] if (0 <= nx < w and 0 <= ny < h) else 0.0)
        return np.array(out, dtype=np.float32)

    # ---------------------------------------------------------------- introspection
    def get_state(self) -> dict:
        return {"pheromone": self.P.tolist()}

    def diagnostics(self) -> dict:
        return {
            "name": self.name,
            "variant": self.variant,
            "rho": self.rho,
            "D": self.D,
            "stability_bound": stability_bound(self.rho),
            "stable": is_stable(self.rho, self.D),
            "mass_total": float(self.P.sum()),
            "max": float(self.P.max()),
            "mean": float(self.P.mean()),
            "nonzero_cells": int(np.count_nonzero(self.P > 1e-12)),
        }
