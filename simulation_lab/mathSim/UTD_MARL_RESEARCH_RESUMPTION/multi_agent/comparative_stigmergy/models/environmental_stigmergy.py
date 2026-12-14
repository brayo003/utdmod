"""
models/environmental_stigmergy.py
=================================
Model B -- environmental stigmergy with an ATTRACTIVE and a REPULSIVE field.

STATUS: ADAPTED REFERENCE MODEL (the exact two-channel *fixed-cell* form below is NOT the
canonical published mechanism -- see the adaptation account).  It is labelled as an adapted
reference and MUST NOT be presented as a canonical implementation of any single paper.

Primary concept source (verified)
---------------------------------
David Payton, Mike Daily, Regina Estkowski, Mike Howard, Craig Lee, "Pheromone Robotics",
Autonomous Robots 11(3): 319-324, 2001 (HRL Laboratories).
    * virtual pheromones encode an ATTRACTION / REPULSION response driven by beacon intensity;
    * pheromones are relayed ROBOT-TO-ROBOT (they are tied to the robots, NOT to fixed
      locations), so the canonical mechanism is a mobile relay, not a static grid field;
    * Payton gives behavioural primitives, not a field PDE.

Adaptation account (explicit -- what is and is NOT from the source)
------------------------------------------------------------------
NOT from Payton: a fixed-cell grid field; a diffusion+evaporation PDE; a per-cell deposit rule.
FROM the field-discretisation literature: the evaporation + von-Neumann diffusion update is the
same convention used for Model A (Hamann & Woern 2006), so the two-field dynamics are
internally consistent.
ADAPTED HERE for the grid environment:
    * T+ ("attractor"): deposited at a successful-harvest cell -- the food/marker signal that
      should attract agents (Payton's "signalling the discovery").
    * T- ("repulsor"): deposited at every occupied/visited cell -- the dispersal / anti-crowding
      signal (Payton's repulsion used for spreading out).
    * Both fields share one evaporation rate rho and one diffusion rate D and evolve with the
      SAME explicit von-Neumann update as Model A (stability bound D <= (1-rho)/4).
    * Sensing/response is a POLICY concern, not a substrate concern: the substrate only exposes
      T+ / T- per cell.  The conventional response (documented, not enforced here) is gradient
      ASCENT on T+ and gradient DESCENT on T-.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np

import cstig_common as C
from substrate_interface import ChannelSpec, Substrate
from _diffusion import diffuse_evaporate_step, is_stable, stability_bound

Pos = Tuple[int, int]

CH_T_PLUS = "T_plus"
CH_T_MINUS = "T_minus"


class EnvironmentalStigmergy(Substrate):
    name = "B_stigmergy"
    is_adapted_reference = True

    def __init__(self, *, rho: float = 0.05, D: float = 0.20,
                 q_attract: float = 1.0, q_repel: float = 1.0):
        if not is_stable(rho, D):
            raise ValueError(
                f"unstable reals: D={D} exceeds (1-rho)/4={stability_bound(rho)}")
        self.rho = float(rho)
        self.D = float(D)
        self.q_attract = float(q_attract)
        self.q_repel = float(q_repel)
        self.Tp = None
        self.Tn = None
        self._pend_p = None
        self._pend_n = None

    # ---------------------------------------------------------------- lifecycle
    def reset(self, *, seed: int, grid_size: Tuple[int, int]) -> None:
        self._grid_size = (int(grid_size[0]), int(grid_size[1]))
        w, h = self._grid_size
        self.Tp = np.zeros((h, w), dtype=np.float64)
        self.Tn = np.zeros((h, w), dtype=np.float64)
        self._pend_p = np.zeros((h, w), dtype=np.float64)
        self._pend_n = np.zeros((h, w), dtype=np.float64)

    # ---------------------------------------------------------------- dynamics
    def deposit(self, agent_id: int, position: Pos, action: int, harvest_yield: float) -> None:
        x, y = position
        # T- : occupation / dispersal marker at the agent's cell (Payton-style repulsion).
        self._pend_n[y, x] += self.q_repel
        # T+ : attraction marker on a successful harvest.
        if action == C.HARVEST:
            self._pend_p[y, x] += self.q_attract

    def evolve(self) -> None:
        self.Tp = diffuse_evaporate_step(self.Tp, self.rho, self.D, self._pend_p)
        self.Tn = diffuse_evaporate_step(self.Tn, self.rho, self.D, self._pend_n)
        self._pend_p = np.zeros_like(self.Tp)
        self._pend_n = np.zeros_like(self.Tn)

    # ---------------------------------------------------------------- observation
    def channels(self) -> List[ChannelSpec]:
        return [
            ChannelSpec(CH_T_PLUS, "attractive field T+ (Model B, adapted reference)", 0.0, 4.0),
            ChannelSpec(CH_T_MINUS, "repulsive field T- (Model B, adapted reference)", 0.0, 4.0),
        ]

    def value(self, x: int, y: int, channel: str) -> float:
        if channel == CH_T_PLUS:
            return float(self.Tp[y, x])
        if channel == CH_T_MINUS:
            return float(self.Tn[y, x])
        raise KeyError(channel)

    def observe(self, position: Pos, radius: int = 1) -> np.ndarray:
        x, y = position
        w, h = self._grid_size
        out = []
        for dx, dy in C.VON_NEUMANN:
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                out.extend([float(self.Tp[ny, nx]), float(self.Tn[ny, nx])])
            else:
                out.extend([0.0, 0.0])
        return np.array(out, dtype=np.float32)

    # ---------------------------------------------------------------- introspection
    def get_state(self) -> dict:
        return {"T_plus": self.Tp.tolist(), "T_minus": self.Tn.tolist()}

    def diagnostics(self) -> dict:
        return {
            "name": self.name,
            "adapted_reference": self.is_adapted_reference,
            "rho": self.rho,
            "D": self.D,
            "stability_bound": stability_bound(self.rho),
            "stable": is_stable(self.rho, self.D),
            "T_plus_total": float(self.Tp.sum()),
            "T_minus_total": float(self.Tn.sum()),
            "T_plus_max": float(self.Tp.max()),
            "T_minus_max": float(self.Tn.max()),
            "nonzero_cells": int(np.count_nonzero(self.Tp + self.Tn > 1e-12)),
        }
