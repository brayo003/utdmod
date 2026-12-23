"""Matched handover wrapper for Protocol B (four-generation substrate inheritance).

The wrapper does NOT modify the production environment. It changes only:
  * which agent is active in each generation (expired agent parked far and forced REST),
  * spawn position of the new agent (matched across arms),
  * at handover, optionally resets ALL 13 substrate state fields to the blank production
    state in the RESET arm, while leaving every other state component matched.

Resource treatment is explicit and matched: the caller chooses `reset_resource` for BOTH
arms; it is never applied to only one arm.
"""
from __future__ import annotations

import numpy as np

from accelerated_substrate import AccelGrid
from faithful_marl_env import HARVEST, REST

BLANK_S = 0.5
STATE_ATTRS = (
    "activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
    "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
    "activationExposure", "flowExposure", "extentE",
)


def blank_substrate_grid(env):
    """Return a fresh blank production substrate grid (all 13 fields at initial state)."""
    return AccelGrid(list(env.grid.coords), env.grid.p)


def snapshot_handover_state(env) -> dict:
    """Record the handover-relevant state for matching tests (all 13 substrate fields)."""
    state = {}
    for p, st in env.grid.states.items():
        state[p] = {name: float(getattr(st, name)) for name in STATE_ATTRS}
    return {
        "substrate": state,
        "resource": env.resource.copy(),
        "pos": [tuple(p) for p in env.pos],
        "t": int(env.t),
        "last_records": list(getattr(env, "last_records", [])),
    }


def apply_handover(env, arm: str, reset_resource: bool, active_idx: int = 0,
                   parked_idx: int = 1, spawn_pos=(16, 16), park_pos=(31, 31)):
    """Apply a handover. arm in {'inherit','reset'}.

    Both arms: same resource treatment (`reset_resource` applies to BOTH or NEITHER),
    same spawn/park positions, same step budget and reward accounting.
    Only 'reset' replaces the substrate grid with the blank production grid.
    """
    if arm not in ("inherit", "reset"):
        raise ValueError("arm must be 'inherit' or 'reset'")
    env.t = 0
    env.pos[active_idx] = tuple(spawn_pos)
    env.pos[parked_idx] = tuple(park_pos)
    if hasattr(env, "last_records"):
        env.last_records = []
    if reset_resource:
        env.resource = np.full((env.h, env.w), float(env.initial_resource), dtype=np.float64)
    if arm == "reset":
        env.grid = blank_substrate_grid(env)
    return env


def run_generation(env, active_idx: int, action_fn, steps: int):
    """Run one generation with real env.step; parked agent forced REST."""
    parked_idx = 1 - active_idx
    total = 0.0
    recovery = 0.0
    harvest = 0.0
    for _ in range(steps):
        a = int(action_fn(env, active_idx))
        acts = [REST, REST]
        acts[active_idx] = a
        env.step(acts)
        rec = [r for r in env.last_records if r["agent"] == active_idx][0]
        total += float(rec["total"])
        recovery += float(rec["recovery"])
        harvest += float(rec["harvest"])
    return {"total": total, "recovery": recovery, "harvest": harvest}
