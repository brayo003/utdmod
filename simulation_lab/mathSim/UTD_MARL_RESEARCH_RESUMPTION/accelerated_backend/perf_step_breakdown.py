#!/usr/bin/env python3
"""
perf_step_breakdown.py — complete-step timing: reference vs accelerated + where the time goes
=============================================================================================

Answers the specific requirement: MEASURE THE COMPLETE ACCELERATED STEP before extrapolating
the speedup. The reported ~120x/133x apply to two transport kernels, not the whole simulation.

Measures, at 32x32 / n_agents=2 / B_full:
  * reference  env.step  ms/step   (frozen java_faithful_substrate.Grid, unmodified)
  * accelerated env.step ms/step   (runtime patch of faithful_marl_env.Grid only)
  * accelerated breakdown: JIT kernels | state-mirror sync | rest of env.step
Nothing here is used by Stage C; this is a measurement artifact only.

Run:
  python perf_step_breakdown.py --ref-steps 40 --acc-steps 3000 --out ../ACCEL_STEP_BREAKDOWN.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS = os.path.normpath(os.path.join(_HERE, "..", "scripts"))
for _p in (_HERE, _SCRIPTS):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import accelerated_substrate as A  # noqa: E402
import java_faithful_substrate as R  # noqa: E402
import faithful_marl_env as FME  # noqa: E402
import stagec_env as SE  # noqa: E402


def time_env_step(env, steps: int, seed: int) -> float:
    rng = np.random.default_rng(seed)
    env.step([1, 1])  # warm / compile / cache-load
    t0 = time.perf_counter()
    for _ in range(steps):
        env.step(list(rng.integers(0, 6, size=2)))
    return 1000.0 * (time.perf_counter() - t0) / steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref-steps", type=int, default=40)
    ap.add_argument("--acc-steps", type=int, default=3000)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    # --- reference (frozen, untouched) ------------------------------------------------------
    ref_env = SE.make_env("B_full", seed=0, grid_size=(32, 32), n_agents=2, max_steps=10 ** 9)
    ref_env.reset()
    ref_ms = time_env_step(ref_env, args.ref_steps, seed=0)

    # --- accelerated (runtime patch only) ---------------------------------------------------
    orig = FME.Grid
    FME.Grid = A.AccelGrid
    try:
        acc_env = SE.make_env("B_full", seed=0, grid_size=(32, 32), n_agents=2, max_steps=10 ** 9)
        acc_env.reset()
        acc_ms = time_env_step(acc_env, args.acc_steps, seed=0)
    finally:
        FME.Grid = orig

    # --- accelerated substrate-only breakdown -----------------------------------------------
    coords = [(x, z) for x in range(32) for z in range(32)]
    p = R.JParams()
    g = A.AccelGrid(coords, p)
    pv = g._pv
    W = H = 32
    rng = np.random.default_rng(1)
    imp = np.zeros((W, H)); ext = np.zeros((W, H))
    for (x, z) in coords:
        if rng.random() < 0.15:
            imp[x, z] = float(rng.uniform(0, 0.5)); ext[x, z] = float(rng.uniform(0, 1))
    A.integrate_step(g._src, g._dst, imp, ext, W, H, pv)  # compile / cache-load

    n = args.acc_steps
    t0 = time.perf_counter()
    for _ in range(n):
        A.integrate_step(g._src, g._dst, imp, ext, W, H, pv)
        g._src, g._dst = g._dst, g._src
    kernel_ms = 1000.0 * (time.perf_counter() - t0) / n

    t0 = time.perf_counter()
    for _ in range(n):
        g._sync_to_states(g._src)
    sync_ms = 1000.0 * (time.perf_counter() - t0) / n

    report = {
        "grid": 32,
        "n_agents": 2,
        "arm": "B_full",
        "reference_ms_per_step": round(ref_ms, 3),
        "accelerated_ms_per_step": round(acc_ms, 3),
        "speedup_full_step_x": round(ref_ms / acc_ms, 2),
        "accelerated_breakdown_ms_per_step": {
            "jit_kernels_integrate_step": round(kernel_ms, 4),
            "state_mirror_sync_to_states": round(sync_ms, 4),
            "rest_of_env_step": round(acc_ms - kernel_ms - sync_ms, 3),
        },
        "reference_steps_timed": args.ref_steps,
        "accelerated_steps_timed": args.acc_steps,
    }
    print(json.dumps(report, indent=2))
    if args.out:
        with open(args.out, "w") as f:
            json.dump(report, f, indent=2)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
