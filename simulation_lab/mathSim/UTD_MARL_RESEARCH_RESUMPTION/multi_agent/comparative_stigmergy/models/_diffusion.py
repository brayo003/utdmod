"""
models/_diffusion.py
====================
Shared discretisation for the continuous-field conventional baselines (Models A and B).

Update convention (the von-Neumann "patch" formulation of Hamann & Woern 2006, used for the
spatial-pheromone baseline Model A, and reused verbatim for the adapted two-channel
environmental-stigmergy reference Model B):

        P_{t+1} = (1 - rho) * P_t + D * Lap(P_t) + Q_t

with
        Lap(P)[y, x] = sum_{n in N(x)} ( P[n] - P[y, x] )      (von Neumann, range 1)
        N(x)         = the 4 axis neighbours that exist
        reflecting boundaries: a missing neighbour contributes a ZERO difference
                               (Neumann BC -- implemented by edge-padding).

Explicit-update non-negativity / stability condition
----------------------------------------------------
Collecting the P_t[y, x] coefficient gives (1 - rho) - 4*D; every neighbour coefficient is
D >= 0.  The update is therefore a convex combination (hence non-negative for non-negative Q)
iff

        D <= (1 - rho) / 4 .

The familiar `D <= 0.25` bound is only the rho = 0 (diffusion-only) special case and is NOT
sufficient once evaporation is present.  tests/test_numerical_dynamics.py enforces this.
"""
from __future__ import annotations

import numpy as np


def von_neumann_laplacian(P: np.ndarray) -> np.ndarray:
    """sum_{n in N(x)} (P[n] - P[x]) with reflecting (Neumann) boundaries."""
    p = np.pad(P, 1, mode="edge")          # edge pad => missing neighbour => zero difference
    north = p[0:-2, 1:-1]
    south = p[2:, 1:-1]
    west = p[1:-1, 0:-2]
    east = p[1:-1, 2:]
    return (north + south + west + east) - 4.0 * P


def diffuse_evaporate_step(P: np.ndarray, rho: float, D: float,
                           pending: np.ndarray | None = None) -> np.ndarray:
    """One explicit tick of `P_{t+1} = (1-rho) P_t + D Lap(P_t) + Q_t`."""
    nxt = (1.0 - rho) * P + D * von_neumann_laplacian(P)
    if pending is not None:
        nxt = nxt + pending
    return nxt


def stability_bound(rho: float) -> float:
    """Largest D for which the explicit update stays a non-negative convex combination."""
    return (1.0 - rho) / 4.0


def is_stable(rho: float, D: float) -> bool:
    return D <= stability_bound(rho) + 1e-12
