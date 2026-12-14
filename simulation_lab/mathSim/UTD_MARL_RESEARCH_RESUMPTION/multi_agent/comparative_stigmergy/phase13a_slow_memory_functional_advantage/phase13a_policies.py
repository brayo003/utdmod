"""
phase13a_policies.py
====================
Four deterministic diagnostic policies (P1-P4) over the common observation interface.

Observation layout
------------------
  [0:25]    local resource fraction, 5x5 row-major (dy outer, dx inner)
  [25:50]   local substrate trace, same layout (D = structural zeros)
  [50:75]   per-agent last-visit age, same layout
  [75]      trace mask (1 for A1/A2/B/C, 0 for D)
  [76:79]   x, y, t (normalised)

The policies do not inspect backend identity.  They see only this vector.  D's
trace channel is a structural zero, so D+P4 is the cheap per-cell last-visit
timestamp baseline.  Every other policy uses the trace channel as well as task
information; no policy is hardcoded to recognise UTD's M variable.
"""
from __future__ import annotations

from typing import Tuple

import numpy as np

import cstig_common as C
import phase13a_common as P

N = len(P.WINDOW_OFFSETS)
CENTER = P.WINDOW_OFFSETS.index((0, 0))


def unpack(obs: np.ndarray):
    r = np.asarray(obs[:N], dtype=np.float64).reshape(5, 5)
    t = np.asarray(obs[N:2 * N], dtype=np.float64).reshape(5, 5)
    a = np.asarray(obs[2 * N:3 * N], dtype=np.float64).reshape(5, 5)
    mask = float(obs[3 * N])
    return r, t, a, mask


def _dist_grid() -> np.ndarray:
    d = np.zeros((5, 5), dtype=np.float64)
    for i, (dx, dy) in enumerate(P.WINDOW_OFFSETS):
        d[i // 5, i % 5] = max(abs(dx), abs(dy))
    return d


DIST = _dist_grid()


def _argmax_target(score: np.ndarray) -> Tuple[int, int]:
    # deterministic row-major tie-break; offset is relative to the agent
    idx = int(np.argmax(score.reshape(-1)))
    return P.WINDOW_OFFSETS[idx]


def _explore_target(score: np.ndarray, obs: np.ndarray) -> Tuple[int, int]:
    """Avoid the no-resource centre deadlock and add a slow compass sweep.

    The sweep is a property of the policy, identical for every backend.  It is not
    a substrate signal and is present in every ablation arm.
    """
    t = int(round(float(obs[3 * N + 3]) * max(1, P.HORIZON - 1)))
    dirs = ((0, -1), (1, 0), (0, 1), (-1, 0))   # N, E, S, W
    dx, dy = dirs[(t // 40) % 4]
    compass = np.zeros((5, 5), dtype=np.float64)
    for i, (ox, oy) in enumerate(P.WINDOW_OFFSETS):
        if (ox, oy) == (0, 0):
            continue
        # positive bias in the sweep direction, zero behind
        compass[i // 5, i % 5] = 0.15 if (ox * dx + oy * dy) > 0 else 0.0
    s = score.copy()
    s[2, 2] = -1e9
    s += compass
    return _argmax_target(s)


def _move_or_harvest(target: Tuple[int, int], r: np.ndarray) -> int:
    if target == (0, 0):
        return C.HARVEST if r[2, 2] >= P.HARVEST_MIN_FRACTION else C.REST
    return C.move_toward((0, 0), target)


def _action_toward(target: Tuple[int, int]) -> int:
    if target == (0, 0):
        return C.REST
    return C.move_toward((0, 0), target)


def p1_substrate_selection(obs: np.ndarray) -> int:
    r, t, a, mask = unpack(obs)
    pr = P.POLICY_PARAMS["P1_substrate_selection"]
    if float(r.max()) < P.HARVEST_MIN_FRACTION:
        return _action_toward(_explore_target(-pr["distance_weight"] * DIST / 4.0, obs))
    score = r + pr["trace_weight"] * t - pr["distance_weight"] * DIST / 4.0
    return _move_or_harvest(_argmax_target(score), r)


def p2_depletion_aware(obs: np.ndarray) -> int:
    r, t, a, mask = unpack(obs)
    pr = P.POLICY_PARAMS["P2_depletion_aware"]
    if r[2, 2] >= P.MEANINGFUL_FRACTION:
        return C.HARVEST
    if float(r.max()) < P.HARVEST_MIN_FRACTION:
        return _action_toward(_explore_target(-pr["trace_penalty"] * t
                                              - pr["distance_weight"] * DIST / 4.0, obs))
    score = r - pr["trace_penalty"] * t - pr["distance_weight"] * DIST / 4.0
    target = _argmax_target(score)
    if target == (0, 0):
        return C.REST
    return _action_toward(target)


def p3_explore_revisit(obs: np.ndarray) -> int:
    r, t, a, mask = unpack(obs)
    pr = P.POLICY_PARAMS["P3_explore_revisit"]
    if r[2, 2] >= P.MEANINGFUL_FRACTION:
        return C.HARVEST
    if float(r.max()) >= P.MEANINGFUL_FRACTION:
        # exploit the best visible resource; trace breaks ties
        score = 2.0 * r + 0.1 * t - pr["distance_weight"] * DIST / 4.0
        return _action_toward(_argmax_target(score))
    # nothing useful visible: explore away from strong traces and toward old cells
    score = (-pr["trace_penalty"] * t + pr["age_weight"] * a
             - pr["distance_weight"] * DIST / 4.0)
    return _action_toward(_explore_target(score, obs))


def p4_memory_revisitation(obs: np.ndarray) -> int:
    r, t, a, mask = unpack(obs)
    pr = P.POLICY_PARAMS["P4_memory_revisitation"]
    if r[2, 2] >= P.MEANINGFUL_FRACTION:
        return C.HARVEST

    age_steps = a * P.AGE_CAP
    # A candidate is eligible only if it has recovered resource, has not been
    # visited too recently, and its substrate trace has decayed below the floor.
    # For D (mask=0) the trace test is empty, leaving the pure timestamp baseline.
    trace_ok = (t <= pr["trace_floor"]) | (mask < 0.5)
    eligible = (r >= P.MEANINGFUL_FRACTION) & (age_steps >= pr["wait_steps"]) & trace_ok
    if bool(eligible.any()):
        score = np.where(eligible, r - pr["distance_weight"] * DIST / 4.0, -1e9)
        target = _argmax_target(score)
        if target == (0, 0):
            return C.HARVEST
        return _action_toward(target)

    # No eligible revisit: explore toward old, low-trace cells.
    score = (a - pr["explore_trace_penalty"] * t
             - pr["distance_weight"] * DIST / 4.0)
    return _action_toward(_explore_target(score, obs))


POLICY_FUNCS = {
    "P1_substrate_selection": p1_substrate_selection,
    "P2_depletion_aware": p2_depletion_aware,
    "P3_explore_revisit": p3_explore_revisit,
    "P4_memory_revisitation": p4_memory_revisitation,
}


def act(policy: str, obs: np.ndarray) -> int:
    return int(POLICY_FUNCS[policy](obs))
