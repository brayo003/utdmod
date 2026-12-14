"""
p12_common.py
=============
PHASE 12 — Substrate Interaction Economics and Viability Audit.  Shared foundation.

ADDITIVE and READ-ONLY w.r.t. every frozen production source.  This package imports the
frozen production env (`ma_env`, `phase8_stage3_env`, `faithful_marl_env`,
`java_faithful_substrate`), the already-frozen SCE audit env (`sce_env`), and the
accelerated backend **read only**.  It never edits the substrate equations, the numerics,
the production reward, the observation interface, or any frozen artifact.

Isolation dir: multi_agent/phase12_substrate_economics/  (sibling of self_conditioning_experiment/).
"""
from __future__ import annotations

import json
import os
import sys
from typing import Optional, Sequence

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))          # .../multi_agent/phase12_substrate_economics
_MA = os.path.dirname(_HERE)                                # .../multi_agent
_RES = os.path.dirname(_MA)                                 # .../UTD_MARL_RESEARCH_RESUMPTION
_SCE = os.path.join(_MA, "self_conditioning_experiment")    # frozen SCE audit env (read-only)
for _p in (_SCE, _HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import sce_common as S                     # noqa: E402  (installs sys.path, activates backend)
import sce_env as SE                       # noqa: E402  (make_sce_env)
import ma_env as ME                        # noqa: E402
from faithful_marl_env import (            # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)

# ---------------------------------------------------------------------------- registered constants
# Production multi-agent configuration (exact values used by sce_env.make_sce_env / ma_env).
GRID = tuple(S.GRID)                       # (32, 32)
STEPS = int(S.STEPS)                       # 800
N_AGENTS = int(S.N_AGENTS)                 # 2
OBS_DIM = int(S.OBS_DIM)                   # 32
IMPULSE = 0.12                             # impulse_magnitude deposited per HARVEST
HARVEST_YIELD = 0.1                        # per-step harvest cap
REGEN = 0.02                               # resource_regen_rate
INITIAL_RESOURCE = 100.0                   # default initial standing resource per cell
REWARD_RESOURCE = 1.0
REWARD_RECOVERY = 0.3
REWARD_SURVIVAL = 0.01
REWARD_DEGRADATION = -0.5
GATE_A = 0.01                              # recovery eligibility: A < 0.01
GATE_M = 0.1                               # recovery eligibility: M > 0.1

CENTER = tuple(S.CENTER)                   # (16, 16) sender start / opportunity cell
RECEIVER_START = (16, 20)                  # registered receiver test start (b51_common)

# W2 succession-fertility coupling (registered B5.1 config; sce_env default)
W2 = dict(S.W2)                            # {kappa_cap:0.5, kappa_regen:1.0, M_ref:0.05}

# Actions
A_HARVEST, A_REST, A_N, A_S, A_E, A_W = HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W


# ---------------------------------------------------------------------------- source integrity
def verify_sources(strict: bool = False) -> dict:
    """SHA-256 of every registered frozen source vs the PREFLIGHT manifest (from sce_common)."""
    return S.verify_sources(strict=strict)


def sha256_file(path: str) -> Optional[str]:
    return S.sha256_file(path)


write_json_atomic = S.write_json_atomic
read_json = S.read_json
sha256_bytes = S.sha256_bytes


def out_dir(*parts: str) -> str:
    p = os.path.join(_HERE, *parts)
    os.makedirs(p, exist_ok=True)
    return p


# ---------------------------------------------------------------------------- env construction
def make_env(condition: str = "BASELINE", *,
             initial_resource: float = INITIAL_RESOURCE,
             coupling: bool = True,
             suppress: Sequence[int] = (),
             grid_size=GRID, steps: int = STEPS, seed: int = 0):
    """Frozen multi-agent env (SCE baseline arithmetic) with an optional initial-resource override.

    `initial_resource` is a HARNESS initial condition (not a substrate coefficient); it is an
    explicitly permitted Phase-D dimension.  The override is applied before `reset()`.
    """
    env = SE.make_sce_env(condition, seed=seed, grid_size=grid_size, max_steps=steps,
                          suppress_agents=tuple(suppress), coupling=coupling)
    if float(initial_resource) != INITIAL_RESOURCE:
        env.initial_resource = float(initial_resource)
        env.reset()
    return env


# ---------------------------------------------------------------------------- field readers
def state_at(env, pos):
    return env.grid.states[pos]


def m_field(env) -> np.ndarray:
    w, h = env.w, env.h
    return np.array([[env.grid.states[(x, y)].memory for x in range(w)] for y in range(h)],
                    dtype=np.float64)


def a_field(env) -> np.ndarray:
    w, h = env.w, env.h
    return np.array([[env.grid.states[(x, y)].activation for x in range(w)] for y in range(h)],
                    dtype=np.float64)


def move_toward(cur, target):
    """One step (action) from `cur` toward `target` in the von-Neumann metric."""
    cx, cy = cur
    tx, ty = target
    if cy > ty:
        return MOVE_N
    if cy < ty:
        return MOVE_S
    if cx > tx:
        return MOVE_W
    if cx < tx:
        return MOVE_E
    return REST


# ---------------------------------------------------------------------------- episode runner
def run_episode(sender_fn, receiver_fn, *, condition: str = "BASELINE",
                initial_resource: float = INITIAL_RESOURCE, coupling: bool = True,
                suppress: Sequence[int] = (), steps: int = STEPS,
                sender_start=CENTER, receiver_start=RECEIVER_START,
                record_positions=None, record_every: int = 1) -> dict:
    """Run one frozen 2-agent episode under scripted policies.

    `sender_fn(t, pos, env) -> action`  for agent 0
    `receiver_fn(t, pos, env) -> action` for agent 1
    Returns aggregate per-agent reward components + sampled field readings.
    """
    env = make_env(condition, initial_resource=initial_resource, coupling=coupling,
                   suppress=suppress, steps=steps)
    env.pos = [tuple(sender_start), tuple(receiver_start)]
    rec_positions = list(record_positions or [])
    traces = {p: {"M": [], "A": []} for p in rec_positions}

    agg = {0: {"total": 0.0, "harvest": 0.0, "recovery": 0.0, "survival": 0.0,
               "degradation": 0.0, "harvest_steps": 0, "eligible_steps": 0,
               "move_steps": 0, "rest_steps": 0, "yield": 0.0},
           1: {"total": 0.0, "harvest": 0.0, "recovery": 0.0, "survival": 0.0,
               "degradation": 0.0, "harvest_steps": 0, "eligible_steps": 0,
               "move_steps": 0, "rest_steps": 0, "yield": 0.0}}
    pos_hist = {0: [], 1: []}
    res_min = float("inf")

    for t in range(steps):
        a0 = int(sender_fn(t, env.pos[0], env))
        a1 = int(receiver_fn(t, env.pos[1], env))
        _, rewards, _, _ = env.step([a0, a1])
        recs = env.last_records
        for i, a in enumerate((a0, a1)):
            r = recs[i]
            agg[i]["total"] += r["total"]
            agg[i]["harvest"] += r["harvest"]
            agg[i]["recovery"] += r["recovery"]
            agg[i]["survival"] += r["survival"]
            agg[i]["degradation"] += r["degradation"]
            agg[i]["yield"] += r["yield"]
            if r["harvest"] > 0.0 or a == HARVEST:
                agg[i]["harvest_steps"] += 1
            if r["recovery_eligible"]:
                agg[i]["eligible_steps"] += 1
            if a in MOVE_DELTA:
                agg[i]["move_steps"] += 1
            elif a == REST:
                agg[i]["rest_steps"] += 1
            pos_hist[i].append((r["x"], r["y"]))
        res_min = min(res_min, float(env.resource.min()))
        if rec_positions and (t % record_every == 0):
            for p in rec_positions:
                st = env.grid.states[p]
                traces[p]["M"].append(round(float(st.memory), 10))
                traces[p]["A"].append(round(float(st.activation), 10))

    out = {"steps": steps, "condition": condition, "coupling": bool(coupling),
           "initial_resource": float(initial_resource), "suppress": list(suppress),
           "agents": agg, "res_min": res_min,
           "field_peaks": {"M_max": float(m_field(env).max()), "A_max": float(a_field(env).max())},
           "final_M_center": float(env.grid.states[CENTER].memory)}
    if rec_positions:
        out["traces"] = traces
    if pos_hist[1]:
        out["receiver_final_pos"] = list(pos_hist[1][-1])
        out["sender_final_pos"] = list(pos_hist[0][-1])
    return out
