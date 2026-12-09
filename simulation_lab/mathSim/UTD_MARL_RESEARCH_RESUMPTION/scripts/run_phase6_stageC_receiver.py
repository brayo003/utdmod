"""
run_phase6_stageC_receiver.py
=============================

PHASE 6 — Stage C: the receiver-accessibility window.

A trace is only useful if an INDEPENDENT receiver can encounter it while it is still
behaviourally relevant.  For each sender scenario we:

  1. run the sender's mobile trajectory (unmodified faithful env, single agent);
  2. decay the substrate for a rest interval R (the sender has left);
  3. measure, for a receiver placed on ANY cell, the M present in its ACTUAL observation
     window = own cell + 4 von-Neumann neighbours (the real `_obs_single` transform).

We distinguish:
  * physical persistence  : max M over cells.
  * adjacent-only access  : the M a receiver sees if it is NEXT TO (not on) the cell.
  * accessible footprint  : # cells whose receiver-window M clears each LEVEL.
  * accessibility lifetime: the rest interval at which the accessible window drops below LEVEL.

Deterministic substrate -> exact single runs.  Output: phase6_stageC_receiver.json
"""

from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402

W = H = 4
SEND_STEPS = 400
RESTS = [0, 40, 200, 800, 1600, 3200, 6400]
LEVELS = [0.100, 0.050, 0.030, 0.010, 0.001, 1e-4, 1e-5]
MOVE_CYCLE = [MOVE_N, MOVE_E, MOVE_S, MOVE_W]
VON_N = [(0, -1), (0, 1), (-1, 0), (1, 0)]


def _neigh(p):
    x, y = p
    return [(x + dx, y + dy) for dx, dy in VON_N]


def _window_M(grid, p):
    """Max M a receiver would see standing at p (own cell + 4 von-Neumann neighbours)."""
    vals = [grid.states[p].memory]
    for q in _neigh(p):
        if q in grid.states:
            vals.append(grid.states[q].memory)
    return max(vals)


def _adjacent_M(grid, p):
    """Max M seen ONLY in the 4 neighbours (receiver next to the trace, not on it)."""
    vals = [grid.states[q].memory for q in _neigh(p) if q in grid.states]
    return max(vals) if vals else 0.0


def _sender_policy(name):
    if name == "camp":
        return lambda e, t: HARVEST
    if name == "patrol_dwell10":
        return lambda e, t: HARVEST if (t % 11) < 10 else MOVE_CYCLE[(t // 11) % 4]
    if name == "move_harvest_alt":
        return lambda e, t: HARVEST if t % 2 == 0 else MOVE_CYCLE[(t // 2) % 4]
    if name == "resource_greedy":
        def pol(e, t):
            x, y = e.pos[0]
            if e.resource[y, x] > 1.0:
                return HARVEST
            best, ba = e.resource[y, x], REST
            for a, (dx, dy) in ((MOVE_N, (0, -1)), (MOVE_S, (0, 1)), (MOVE_E, (1, 0)), (MOVE_W, (-1, 0))):
                nx, ny = max(0, min(W - 1, x + dx)), max(0, min(H - 1, y + dy))
                if e.resource[ny, nx] > best:
                    best, ba = e.resource[ny, nx], a
            return ba
        return pol
    raise ValueError(name)


def run_sender(name):
    env = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=SEND_STEPS, seed=0)
    env.reset()
    pol = _sender_policy(name)
    for t in range(SEND_STEPS):
        env.step([pol(env, t)])
    return env


def analyse(grid, rest):
    cells = list(grid.states.keys())
    persist = max(grid.states[p].memory for p in cells)
    win = {p: _window_M(grid, p) for p in cells}
    adj = {p: _adjacent_M(grid, p) for p in cells}
    footprint = {lv: sum(1 for v in win.values() if v >= lv) for lv in LEVELS}
    return {
        "rest": rest,
        "persistence_max_cell_M": persist,
        "accessibility_max_window_M": max(win.values()),
        "adjacent_only_max_M": max(adj.values()),
        "accessible_footprint": footprint,
        "n_cells_window_ge_1e-3": footprint[1e-3],
        "n_cells_window_ge_0.03": footprint[0.03],
        "n_cells_window_ge_0.1": footprint[0.1],
        "n_cells_window_ge_1e-5": footprint[1e-5],
    }


def main():
    scenarios = ["camp", "patrol_dwell10", "move_harvest_alt", "resource_greedy"]
    res = {"config": {"grid": [W, H], "send_steps": SEND_STEPS, "rests": RESTS, "levels": LEVELS},
           "scenarios": {}}

    for name in scenarios:
        env = run_sender(name)
        series = []
        # decay in-place through the rest series (cumulative)
        prev = 0
        for rest in RESTS:
            for _ in range(rest - prev):
                env.step([REST])
            prev = rest
            series.append(analyse(env.grid, rest))
        res["scenarios"][name] = {"series": series}

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "phase6_stageC_receiver.json")
    with open(path, "w") as f:
        json.dump(res, f, indent=2)

    print("=" * 104)
    print("PHASE 6 STAGE C — receiver accessibility window (own cell + 4 von-Neumann neighbours)")
    print("=" * 104)
    for name in scenarios:
        print(f"\n[{name}] sender for {SEND_STEPS} steps, then rest:")
        print(f"  {'rest':>6} {'persist_max':>12} {'access_max':>11} {'adjacent_max':>13} "
              f"{'#win>=0.03':>11} {'#win>=1e-3':>11} {'#win>=1e-5':>11}")
        for s in res["scenarios"][name]["series"]:
            print(f"  {s['rest']:>6} {s['persistence_max_cell_M']:>12.8f} "
                  f"{s['accessibility_max_window_M']:>11.8f} {s['adjacent_only_max_M']:>13.8f} "
                  f"{s['n_cells_window_ge_0.03']:>11} {s['n_cells_window_ge_1e-3']:>11} "
                  f"{s['n_cells_window_ge_1e-5']:>11}")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
