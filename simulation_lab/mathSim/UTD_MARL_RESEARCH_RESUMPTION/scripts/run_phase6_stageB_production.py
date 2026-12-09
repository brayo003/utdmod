"""
run_phase6_stageB_production.py
===============================

PHASE 6 — Stage B: measure realistic mobile-agent trace PRODUCTION.

Uses the UNMODIFIED faithful MARL env (single agent; zero-divergence substrate).
Six prescribed mobile trajectories (the "what a mobile agent actually does" set):

  camp              always HARVEST at the start cell (maximally favourable conditioning)
  intermittent2     HARVEST on even steps, REST on odd
  patrol_dwell{d}   harvest d times, then MOVE in a rotating N,S,E,W walk to the next cell
  move_harvest_alt  alternate MOVE (rotating) and HARVEST
  random            uniform random action
  resource_greedy   HARVEST while the cell still has resource, else MOVE to the
                    neighbour with the most resource (mirrors what PPO/HARVESTing agents do)

Deterministic policies are run once (exact). `random` is run over SEEDS.

Metrics per trajectory: peak M anywhere, M at harvested cells, spatial footprint
(cells above each LEVEL), time-to-peak, steps above each LEVEL, M remaining at end.

Output: phase6_stageB_production.json
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402

W = H = 4
MAX_STEPS = 500
LEVELS = [0.100, 0.050, 0.030, 0.010, 0.001, 1e-4, 1e-5]
SEEDS = list(range(1, 9))
MOVE_CYCLE = [MOVE_N, MOVE_E, MOVE_S, MOVE_W]


# ------------------------------------------------------------------------------------------------
# Scripted single-agent policies (state -> action)
# ------------------------------------------------------------------------------------------------
def make_policy(name, dwell=10):
    if name == "camp":
        return lambda env, t: HARVEST
    if name == "intermittent2":
        return lambda env, t: HARVEST if t % 2 == 0 else REST
    if name == "move_harvest_alt":
        return lambda env, t: HARVEST if t % 2 == 0 else MOVE_CYCLE[(t // 2) % 4]
    if name == "random":
        return lambda env, t: int(np.random.randint(0, 6))
    if name == "resource_greedy":
        return _resource_greedy
    raise ValueError(name)


def _patrol(env, t, dwell):
    """Harvest dwell times at a cell, then move (rotating) to the next cell, repeat."""
    cell_idx = t // (dwell + 1)
    within = t % (dwell + 1)
    if within < dwell:
        return HARVEST
    return MOVE_CYCLE[cell_idx % 4]


def _resource_greedy(env, t):
    i = 0
    x, y = env.pos[i]
    if env.resource[y, x] > 1.0:
        return HARVEST
    # move toward the neighbour (von Neumann) with the most resource; stay if best is here
    best, best_a = env.resource[y, x], REST
    for a, (dx, dy) in ((MOVE_N, (0, -1)), (MOVE_S, (0, 1)), (MOVE_E, (1, 0)), (MOVE_W, (-1, 0))):
        nx, ny = max(0, min(W - 1, x + dx)), max(0, min(H - 1, y + dy))
        if env.resource[ny, nx] > best:
            best, best_a = env.resource[ny, nx], a
    return best_a


def run_trajectory(policy_name, seed=0, dwell=10, max_steps=MAX_STEPS, record_every=25):
    env = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=max_steps, seed=seed)
    env.reset()
    if policy_name.startswith("patrol_dwell"):
        pol = lambda e, t: _patrol(e, t, dwell)
    else:
        pol = make_policy(policy_name)

    m_here_hist = []          # M at agent's cell each step
    harvested = set()         # cells ever harvested
    peak_m = 0.0
    peak_step = 0
    steps_above = {lv: 0 for lv in LEVELS}
    window_max_hist = []
    for t in range(max_steps):
        a = pol(env, t)
        obs, rew, done, _ = env.step([a])
        st = env.grid.states[env.pos[0]]
        m_here = st.memory
        m_here_hist.append(m_here)
        if a == HARVEST:
            harvested.add(env.pos[0])
        if m_here > peak_m:
            peak_m, peak_step = m_here, t
        for lv in LEVELS:
            if m_here >= lv:
                steps_above[lv] += 1
        # receiver window max (own + 4 N)
        window_max_hist.append(max(
            env.grid.states.get(p, st).memory
            for p in [(env.pos[0][0], env.pos[0][1]),
                      (env.pos[0][0], env.pos[0][1] - 1), (env.pos[0][0], env.pos[0][1] + 1),
                      (env.pos[0][0] - 1, env.pos[0][1]), (env.pos[0][0] + 1, env.pos[0][1])]
            if p in env.grid.states))

    final_map = {f"{x},{y}": env.grid.states[(x, y)].memory for x in range(W) for y in range(H)}
    harvested_cells = sorted(f"{x},{y}" for (x, y) in harvested)
    harv_M = [env.grid.states[p].memory for p in harvested]
    footprint = {lv: sum(1 for v in final_map.values() if v >= lv) for lv in LEVELS}
    return {
        "policy": policy_name, "seed": seed, "max_steps": max_steps,
        "final_M_map": final_map,
        "max_cell_M": max(final_map.values()),
        "peak_M_here": peak_m, "peak_step": peak_step,
        "n_steps_above": steps_above,
        "harvested_cells": harvested_cells,
        "n_harvested_cells": len(harvested_cells),
        "mean_M_at_harvested_cells": float(np.mean(harv_M)) if harv_M else 0.0,
        "peak_M_at_harvested_cells": float(np.max(harv_M)) if harv_M else 0.0,
        "footprint_cells_above": footprint,
        "max_window_M_seen": float(np.max(window_max_hist)) if window_max_hist else 0.0,
        "mean_window_M": float(np.mean(window_max_hist)) if window_max_hist else 0.0,
        "M_here_tail_mean": float(np.mean(m_here_hist[-50:])) if m_here_hist else 0.0,
    }


def main():
    plan = [
        ("camp", {}),
        ("intermittent2", {}),
        ("patrol_dwell", {"dwell": 10}),
        ("patrol_dwell", {"dwell": 3}),
        ("move_harvest_alt", {}),
        ("resource_greedy", {}),
        ("random", {"seeds": SEEDS}),
    ]
    res = {"config": {"grid": [W, H], "max_steps": MAX_STEPS, "levels": LEVELS,
                      "seeds_random": SEEDS}, "trajectories": []}

    for name, kw in plan:
        seeds = kw.get("seeds", [0])
        dwell = kw.get("dwell", 10)
        label = name + (f"_dwell{dwell}" if name == "patrol_dwell" else "")
        for sd in seeds:
            r = run_trajectory(name, seed=sd, dwell=dwell)
            r["label"] = label
            res["trajectories"].append(r)

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "phase6_stageB_production.json")
    with open(path, "w") as f:
        json.dump(res, f, indent=2)

    print("=" * 100)
    print("PHASE 6 STAGE B — mobile-agent trace production (single agent, zero-divergence substrate)")
    print("=" * 100)
    print(f"{'trajectory':>22} {'peak_M_here':>12} {'max_cell_M':>11} {'meanM@harv':>11} "
          f"{'#harvcells':>11} {'win_max':>9} {'#cells>=0.03':>13} {'#cells>=1e-3':>13}")
    for r in res["trajectories"]:
        print(f"{r['label'] + ('.s'+str(r['seed']) if r['policy']=='random' else ''):>22} "
              f"{r['peak_M_here']:>12.6f} {r['max_cell_M']:>11.6f} "
              f"{r['mean_M_at_harvested_cells']:>11.6f} {r['n_harvested_cells']:>11} "
              f"{r['max_window_M_seen']:>9.5f} {r['footprint_cells_above'][0.03]:>13} "
              f"{r['footprint_cells_above'][1e-3]:>13}")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
