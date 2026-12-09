"""
run_phase7_stageQ1_dwell.py
===========================

PHASE 7 — Stage Q1: mobile-agent DWELL-TIME / gate-satisfiability audit.

Motivation. Phase 6 established that mobile agents produce ~0 M. The memory-formation
gate in the (FROZEN) substrate requires the cell's previous-A to stay >= memoryFormation
Threshold (0.012) for memoryQualificationSeconds (10.0 s) CONTINUOUSLY (40 epochs at
dt = 0.25 s); any interruption resets memoryTimerSeconds to 0. So the behavioural question
is empirical: how long do realistic policies actually dwell on a single cell?

This script measures the per-agent dwell-time series (consecutive epochs at one cell) for a
controlled set of realistic policies on the UNMODIFIED faithful env, and reports the
gate-hit rate (fraction of visits whose dwell reaches the 10 s requirement).

No training. No substrate change. Deterministic policies run once (exact); `random` is run
over multiple independent seeds.

Output: phase7_stageQ1_dwell.json
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import FaithfulMARLEnv, HARVEST  # noqa: E402
# Reuse the exact Stage-B policy definitions (no duplication, no drift).
from run_phase6_stageB_production import make_policy, _patrol, W, H  # noqa: E402

MAX_STEPS = 500
DT_SECONDS = 0.25
GATE_EPOCHS = 40          # 10.0 s / 0.25 s — the memoryQualification requirement
GATE_SECONDS = GATE_EPOCHS * DT_SECONDS
RANDOM_SEEDS = list(range(1, 9))


def run_dwell(policy_name: str, seed: int = 0, dwell: int = 10, max_steps: int = MAX_STEPS):
    """Run one single-agent trajectory; return the dwell-length distribution + M produced."""
    env = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=max_steps, seed=seed)
    env.reset()
    if policy_name.startswith("patrol_dwell"):
        pol = lambda e, t: _patrol(e, t, dwell)
    else:
        pol = make_policy(policy_name)

    pos_hist = []
    peak_m = 0.0
    m_hist = []
    for t in range(max_steps):
        a = pol(env, t)
        env.step([a])
        pos_hist.append(env.pos[0])
        m = env.grid.states[env.pos[0]].memory
        m_hist.append(m)
        if m > peak_m:
            peak_m = m

    # Dwell runs = maximal runs of identical consecutive positions.
    dwells = []
    run = 1
    for k in range(1, len(pos_hist)):
        if pos_hist[k] == pos_hist[k - 1]:
            run += 1
        else:
            dwells.append(run)
            run = 1
    dwells.append(run)

    dw = np.array(dwells, dtype=float)
    gate_hits = int(np.sum(dw >= GATE_EPOCHS))
    return {
        "policy": policy_name,
        "seed": seed,
        "max_steps": max_steps,
        "dwell_lengths": [int(v) for v in dwells],
        "n_visits": int(len(dwells)),
        "max_dwell_epochs": int(dw.max()) if len(dw) else 0,
        "max_dwell_seconds": float(dw.max() * DT_SECONDS) if len(dw) else 0.0,
        "mean_dwell_epochs": float(dw.mean()) if len(dw) else 0.0,
        "median_dwell_epochs": float(np.median(dw)) if len(dw) else 0.0,
        "gate_hits": gate_hits,
        "gate_hit_rate": float(gate_hits / len(dwells)) if dwells else 0.0,
        "time_in_gate_dwells": int(dw[dw >= GATE_EPOCHS].sum()),
        "time_fraction_in_gate_dwells": float(dw[dw >= GATE_EPOCHS].sum() / max_steps),
        "peak_M": float(peak_m),
        "final_M_here": float(m_hist[-1]),
    }


def main():
    plan = [
        ("camp", {}),
        ("intermittent2", {}),
        ("patrol_dwell", {"dwell": 10}),
        ("patrol_dwell", {"dwell": 3}),
        ("move_harvest_alt", {}),
        ("resource_greedy", {}),
        ("random", {"seeds": RANDOM_SEEDS}),
    ]
    out = {
        "config": {
            "grid": [W, H], "max_steps": MAX_STEPS, "dt_seconds": DT_SECONDS,
            "gate_epochs": GATE_EPOCHS, "gate_seconds": GATE_SECONDS,
            "random_seeds": RANDOM_SEEDS,
        },
        "runs": [],
        "summary": [],
    }

    for name, kw in plan:
        seeds = kw.get("seeds", [0])
        dwell = kw.get("dwell", 10)
        label = name + (f"_dwell{dwell}" if name == "patrol_dwell" else "")
        per = []
        for sd in seeds:
            r = run_dwell(name, seed=sd, dwell=dwell)
            r["label"] = label
            out["runs"].append(r)
            per.append(r)
        # summary across seeds
        rates = [r["gate_hit_rate"] for r in per]
        maxd = [r["max_dwell_epochs"] for r in per]
        peaks = [r["peak_M"] for r in per]
        out["summary"].append({
            "label": label, "n_seeds": len(per),
            "gate_hit_rate_mean": float(np.mean(rates)),
            "gate_hit_rate_std": float(np.std(rates)),
            "max_dwell_epochs_mean": float(np.mean(maxd)),
            "max_dwell_epochs_max": int(np.max(maxd)),
            "peak_M_mean": float(np.mean(peaks)),
            "peak_M_max": float(np.max(peaks)),
            "gate_satisfiable": bool(np.max(rates) > 0.0),
        })

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "phase7_stageQ1_dwell.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)

    print("=" * 104)
    print("PHASE 7 STAGE Q1 — dwell-time / memory-gate satisfiability (single agent, frozen substrate)")
    print(f"gate requires >= {GATE_EPOCHS} epochs ({GATE_SECONDS:.1f} s) continuous occupancy per cell")
    print("=" * 104)
    print(f"{'policy':>22} {'#seeds':>6} {'max_dwell_ep':>13} {'max_dwell_s':>12} "
          f"{'gate_hit_rate':>14} {'time_frac_in_gate':>17} {'peak_M':>10}")
    for name, kw in plan:
        label = name + (f"_dwell{kw['dwell']}" if name == "patrol_dwell" else "")
        s = next(x for x in out["summary"] if x["label"] == label)
        # max_dwell_s / time_frac are per-run; show the max over seeds
        runs = [r for r in out["runs"] if r["label"] == label]
        mds = max(r["max_dwell_seconds"] for r in runs)
        tf = max(r["time_fraction_in_gate_dwells"] for r in runs)
        print(f"{label:>22} {s['n_seeds']:>6} {s['max_dwell_epochs_max']:>13} {mds:>12.2f} "
              f"{s['gate_hit_rate_mean']:>14.4f} {tf:>17.4f} {s['peak_M_max']:>10.5f}")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
