"""
run_phase6_stageA_probe.py
==========================

PHASE 6 — Stage A: reconstruct the mobile-agent M accessibility problem from the
*unmodified* zero-divergence substrate (`java_faithful_substrate`).

Deterministic substrate -> every probe below is a single EXACT run (not a stochastic sample).

A mobile agent's only substrate coupling is the HARVEST impulse it deposits on its own cell:
    faithful_marl_env.step:  ext[(x,y)] += impulse_magnitude (=0.037)   [unconditional on yield]
This script measures, on the raw substrate:

  A1  impulse -> M accumulation at ONE cell (consecutive harvests).
  A2  persistence/decay after the agent LEAVES (rest epochs).
  A3  spatial spread (Manhattan rings) and the receiver's von-Neumann observation window.
  A4  intermittent / cheaper harvest cadences (every K epochs).
  A5  burst-EWMA behaviour vs the 0.04 ceiling.

Outputs (machine-readable): phase6_stageA_probe.json
"""

from __future__ import annotations

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from java_faithful_substrate import Grid, JParams  # noqa: E402

N = 5
CELL = (2, 2)
IMPULSE = 0.037          # == FaithfulMARLEnv.impulse_magnitude default
EXTENT_BLOCK = 1.0

# Detection levels used throughout Phase 6
LEVELS = [0.100, 0.050, 0.030, 0.010, 0.001, 1e-4, 1e-5]

p = JParams()


def _coords():
    return [(x, z) for x in range(N) for z in range(N)]


def _snap(grid):
    s = grid.states[CELL]
    return {"A": s.activation, "M": s.memory, "D": s.fieldDepth, "B": s.baseline,
            "S": s.structuralResistance, "memTimer": s.memoryTimerSeconds,
            "burst": s.burstEwma, "extent": s.extentE}


def _mn_window(grid, pos=CELL):
    """Receiver's actual observation window: own cell + 4 von-Neumann neighbours (M only)."""
    x, y = pos
    vals = []
    own = grid.states[(x, y)].memory
    vals.append(own)
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        nb = grid.states.get((x + dx, y + dy))
        vals.append(nb.memory if nb is not None else float("nan"))
    finite = [v for v in vals if not math.isnan(v)]
    return {"own": own,
            "neighbours": [v for v in vals[1:]],
            "window_max": max(finite),
            "window_mean": sum(finite) / len(finite)}


# ------------------------------------------------------------------------------------------------
# A1 — accumulation at one cell
# ------------------------------------------------------------------------------------------------
def a1_accumulation(epochs=800, record_at=None):
    record_at = record_at or [1, 2, 3, 5, 8, 10, 15, 20, 40, 80, 120, 200, 400, 800]
    grid = Grid(_coords(), p)
    hist = []
    for e in range(1, epochs + 1):
        grid.integrate(lambda pos: IMPULSE if pos == CELL else 0.0,
                       lambda pos: EXTENT_BLOCK if pos == CELL else 0.0)
        if e in record_at:
            hist.append(dict(epoch=e, **_snap(grid)))
    return {"impulse": IMPULSE, "record_at": record_at, "history": hist}


# ------------------------------------------------------------------------------------------------
# A2 — decay after the agent leaves
# ------------------------------------------------------------------------------------------------
def a2_decay(cond_epochs=200, rest_epochs=4000, record_at=None):
    record_at = record_at or [0, 1, 2, 5, 10, 20, 40, 80, 120, 200, 400, 800, 1600, 3200, 4000]
    grid = Grid(_coords(), p)
    for _ in range(cond_epochs):
        grid.integrate(lambda pos: IMPULSE if pos == CELL else 0.0,
                       lambda pos: EXTENT_BLOCK if pos == CELL else 0.0)
    hist = [dict(rest=0, **_snap(grid))]
    for r in range(1, rest_epochs + 1):
        grid.integrate(lambda pos: 0.0, lambda pos: 0.0)
        if r in record_at:
            hist.append(dict(rest=r, **_snap(grid)))
    return {"cond_epochs": cond_epochs, "history": hist}


# ------------------------------------------------------------------------------------------------
# A3 — spatial spread
# ------------------------------------------------------------------------------------------------
def a3_spatial(cond_epochs=200):
    grid = Grid(_coords(), p)
    for _ in range(cond_epochs):
        grid.integrate(lambda pos: IMPULSE if pos == CELL else 0.0,
                       lambda pos: EXTENT_BLOCK if pos == CELL else 0.0)
    # M by Manhattan ring distance from the conditioned cell
    rings = {}
    for (x, y), st in grid.states.items():
        d = abs(x - CELL[0]) + abs(y - CELL[1])
        rings.setdefault(d, []).append(st.memory)
    ring_summary = {d: {"n": len(v), "max": max(v), "mean": sum(v) / len(v)}
                    for d, v in sorted(rings.items())}
    # full M map
    m_map = {f"{x},{y}": grid.states[(x, y)].memory for x in range(N) for y in range(N)}
    # receiver window sitting ON the conditioned cell
    return {"cond_epochs": cond_epochs, "cell_M": grid.states[CELL].memory,
            "manhattan_rings": ring_summary, "m_map": m_map,
            "receiver_window_on_cell": _mn_window(grid, CELL)}


# ------------------------------------------------------------------------------------------------
# A4 — intermittent cadence: one harvest every K epochs over a fixed horizon
# ------------------------------------------------------------------------------------------------
def a4_intermittent(horizon=400, ks=(1, 2, 3, 5, 10, 20, 50)):
    out = []
    for k in ks:
        grid = Grid(_coords(), p)
        n_harvests = 0
        for e in range(1, horizon + 1):
            fire = (e % k == 0)
            if fire:
                n_harvests += 1
            grid.integrate(lambda pos, fire=fire: IMPULSE if (fire and pos == CELL) else 0.0,
                           lambda pos, fire=fire: EXTENT_BLOCK if (fire and pos == CELL) else 0.0)
        out.append({"K": k, "horizon": horizon, "n_harvests": n_harvests,
                    "final_M": grid.states[CELL].memory,
                    "peak_burst": grid.states[CELL].burstEwma})
    return {"horizon": horizon, "cadence": out}


# ------------------------------------------------------------------------------------------------
# A5 — burst EWMA vs ceiling: one harvest every K epochs
# ------------------------------------------------------------------------------------------------
def a5_burst(k_values=(1, 2, 3, 5, 10), horizon=200):
    out = []
    for k in k_values:
        grid = Grid(_coords(), p)
        peak = 0.0
        for e in range(1, horizon + 1):
            fire = (e % k == 0)
            grid.integrate(lambda pos, fire=fire: IMPULSE if (fire and pos == CELL) else 0.0,
                           lambda pos, fire=fire: EXTENT_BLOCK if (fire and pos == CELL) else 0.0)
            peak = max(peak, grid.states[CELL].burstEwma)
        out.append({"K": k, "peak_burstEwma": peak,
                    "ceiling": p.sBurstRateThreshold,
                    "below_ceiling": peak < p.sBurstRateThreshold})
    return {"impulse": IMPULSE, "burst_ceiling": p.sBurstRateThreshold, "series": out}


def main():
    res = {
        "config": {"N": N, "cell": list(CELL), "impulse": IMPULSE, "extent_block": EXTENT_BLOCK,
                   "levels": LEVELS, "integration_dt_seconds": p.INTEGRATION_DT_SECONDS,
                   "burst_ceiling": p.sBurstRateThreshold,
                   "memory_formation_threshold": p.memoryFormationThreshold,
                   "memory_qualification_seconds": p.memoryQualificationSeconds,
                   "memory_formation_ramp_seconds": p.memoryFormationRampSeconds,
                   "memory_maximum": p.memoryMaximum},
        "A1_accumulation": a1_accumulation(),
        "A2_decay": a2_decay(),
        "A3_spatial": a3_spatial(),
        "A4_intermittent": a4_intermittent(),
        "A5_burst": a5_burst(),
    }
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "phase6_stageA_probe.json")
    with open(path, "w") as f:
        json.dump(res, f, indent=2)

    # console summary
    print("=" * 92)
    print("PHASE 6 STAGE A — mobile-agent M accessibility baseline (zero-divergence substrate)")
    print("=" * 92)
    print(f"impulse/harvest={IMPULSE}  burst ceiling={p.sBurstRateThreshold}  "
          f"M form threshold A>{p.memoryFormationThreshold}  M max={p.memoryMaximum}\n")
    print("A1  accumulation at ONE cell (consecutive harvests):")
    print(f"    {'epochs':>7} {'A':>11} {'M':>11} {'D':>11} {'burst':>10}")
    for h in res["A1_accumulation"]["history"]:
        print(f"    {h['epoch']:>7} {h['A']:>11.6f} {h['M']:>11.6f} {h['D']:>11.6f} {h['burst']:>10.6f}")
    print("\nA2  decay after agent leaves (conditioned 200 epochs):")
    print(f"    {'rest':>6} {'A':>11} {'M':>11} {'D':>11}")
    for h in res["A2_decay"]["history"]:
        print(f"    {h['rest']:>6} {h['A']:>11.6f} {h['M']:>11.6f} {h['D']:>11.6f}")
    print("\nA3  spatial spread after 200 epochs at one cell:")
    for d, s in res["A3_spatial"]["manhattan_rings"].items():
        print(f"    ring d={d}: n={s['n']}  M_max={s['max']:.8f}  M_mean={s['mean']:.8f}")
    print(f"    receiver von-Neumann window on cell: max={res['A3_spatial']['receiver_window_on_cell']['window_max']:.8f}")
    print("\nA4  intermittent cadence (one harvest every K epochs, horizon 400):")
    print(f"    {'K':>4} {'harvests':>9} {'final_M':>12}")
    for c in res["A4_intermittent"]["cadence"]:
        print(f"    {c['K']:>4} {c['n_harvests']:>9} {c['final_M']:>12.8f}")
    print("\nA5  peak burst EWMA vs ceiling:")
    for c in res["A5_burst"]["series"]:
        print(f"    K={c['K']:>3}  peak_burst={c['peak_burstEwma']:.5f}  below_ceiling={c['below_ceiling']}")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
