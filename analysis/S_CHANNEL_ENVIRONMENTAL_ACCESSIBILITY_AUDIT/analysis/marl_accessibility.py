#!/usr/bin/env python3
"""
marl_accessibility.py
=====================
§8 — MARL accessibility separation.

Uses the verbatim Python MARL single-cell step (py_step from the prior reference
harness) to ask whether the six-action MARL family can reach the S stability
conjunction, given:
  * the only A-raising action is HARVEST, which injects a FLAT 0.042 impulse
    (no rate multiplier);
  * MOVEMENT and REST inject NO substrate impulse in the Python env;
  * init_structural = 0.0 (Java starts at 0.5).

READ-ONLY. No production file touched.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
RESULTS = AUDIT / "results"
RESULTS.mkdir(parents=True, exist_ok=True)

REF_HARNESS = Path(
    "/home/lenovo/Git/new_world/analysis/S_CHANNEL_REFERENCE_AUDIT/harness"
)
sys.path.insert(0, str(REF_HARNESS))
from S_REFERENCE_TESTS import py_step, State, P  # noqa: E402

DT = 0.25
BURST_T = P.sBurstRateThreshold
A_MIN, A_MAX = P.sStableActivationMin, P.sStableActivationMax
M_MIN, D_MIN = P.sStableMemoryMin, P.sStableDepthMin


def run(inputs, init=None, collect=False):
    s = init if init is not None else State(S=P.sNeutral * 0.0)  # MARL init S=0.0
    rows = []
    for t, ext in enumerate(inputs):
        s, d = py_step(s, ext)
        if collect:
            rows.append({"t": t, "A": s.A, "M": s.M, "D": s.D, "S": s.S,
                         "burst": s.burst, "stab_timer": s.stab_timer,
                         "stable": d["stable"], "gate": d["stability_gate"]})
    return s, rows


def duty_cycle(period, magnitude=0.042, n=6000):
    return [magnitude if (k % period == 0) else 0.0 for k in range(n)]


def main():
    out = {
        "python_init_structural": 0.0,
        "java_init_structural": 0.5,
        "python_memoryFormationThreshold": P.memoryFormationThreshold,
        "harvest_impulse_magnitude": 0.042,
        "burst_threshold": BURST_T,
        "marl_type": {},
    }

    # 1. S recenter-only: no input at all. Does S drift to neutral?
    s0, rows0 = run([0.0] * 2000, collect=True)
    out["marl_type"]["idle"] = {
        "S_start": 0.0, "S_final": s0.S,
        "note": "S rises 0 -> 0.5 purely by recenter; not S formation.",
    }

    # 2. MARL duty cycles: harvest every `period` steps.
    dc = {}
    for period in [1, 2, 3, 4, 5, 8, 10, 20, 40]:
        imps = duty_cycle(period)
        s, rows = run(imps, collect=True)
        dc[f"harvest_every_{period}_steps"] = {
            "burst_max": max(r["burst"] for r in rows),
            "burst_final": s.burst,
            "A_max": max(r["A"] for r in rows),
            "A_final": s.A,
            "stable_fraction": sum(r["stable"] for r in rows) / len(rows),
            "stab_timer_max_s": max(r["stab_timer"] for r in rows),
            "gate_max": max(r["gate"] for r in rows),
            "S_max": max(r["S"] for r in rows),
            "S_final": s.S,
        }
    out["marl_type"]["harvest_duty_cycles"] = dc

    # 3. bound: any constant per-step impulse (impossible with the 6-action set
    #    unless harvesting every step) — the perfect continuous disturbance.
    s, rows = run([0.042] * 6000, collect=True)
    out["marl_type"]["harvest_every_step_constant"] = {
        "burst_final": s.burst, "A_final": s.A,
        "stable_fraction": sum(r["stable"] for r in rows) / len(rows),
        "stab_timer_max_s": max(r["stab_timer"] for r in rows),
        "S_max": max(r["S"] for r in rows), "S_final": s.S,
    }

    # 4. movement/rest no-impulse confirmation
    out["marl_type"]["movement_and_rest_impulse"] = {
        "MOVEMENT_substrate_input": 0.0,
        "REST_substrate_input": 0.0,
        "note": "In utd_marl_env, only HARVEST mutates chunk.external_input.",
    }

    with open(RESULTS / "marl_accessibility.json", "w") as f:
        json.dump(out, f, indent=2)

    print("=== MARL ===")
    print("idle S_final:", out["marl_type"]["idle"]["S_final"])
    for k, v in dc.items():
        print(f"  {k}: stable_frac={v['stable_fraction']:.4f} "
              f"stab_max={v['stab_timer_max_s']:.2f}s burst_max={v['burst_max']:.4f} "
              f"A_max={v['A_max']:.4f} S_max={v['S_max']:.4f}")
    c = out["marl_type"]["harvest_every_step_constant"]
    print(f"  harvest_every_step: stable_frac={c['stable_fraction']:.4f} "
          f"burst={c['burst_final']:.4f} A={c['A_final']:.4f} S_max={c['S_max']:.4f}")
    print("=== DONE ===")


if __name__ == "__main__":
    main()
