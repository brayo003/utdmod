#!/usr/bin/env python3
"""
stagec_integrate_audit.py — READ-ONLY audit of java_faithful_substrate.Grid.integrate()
========================================================================================

Frozen files are NOT modified. Instrumentation is applied at runtime (wrappers around the
original untouched callables), so the measured code is the exact frozen substrate.

Answers:
  * Which equations run per cell, and how often (call counts -> exposes redundancy).
  * How many transcendental ops (exp/tanh) are evaluated per cell/step.
  * How much time is the full-grid SNAPSHOT copy (purely mechanical, no math).
  * How much time each stage consumes: stencil, incoming, absolute-throughput, Moore
    neighbourhood, integrate_copy/compute_unified.
  * Whether the work depends on Python dicts/objects (yes) or could be array-represented.

Run:
  OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python stagec_integrate_audit.py --steps 60 --grid 32
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_BUNDLE_SCRIPTS = os.path.normpath(
    os.path.join(_HERE, "..", "UTD_STAGE_C_CALIBRATION", "scripts"))
_BUNDLE_ML = os.path.join(_BUNDLE_SCRIPTS, "MARL_LEARNING")
for _p in (_BUNDLE_SCRIPTS, _BUNDLE_ML):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import java_faithful_substrate as sub  # noqa: E402
import stagec_env as E  # noqa: E402

FROZEN_EXPECT = {
    "java_faithful_substrate.py": "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5",
    "faithful_marl_env.py": "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377",
}


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


T: dict[str, float] = {}
C: dict[str, int] = {}


def tick(k, dt):
    T[k] = T.get(k, 0.0) + dt


def inc(k, n=1):
    C[k] = C.get(k, 0) + n


def patch(obj, attr, bucket=None, count=None):
    """Wrap obj.attr so it still calls the ORIGINAL; optionally time/count it."""
    orig = getattr(obj, attr)

    def wrapper(*a, **k):
        t = time.perf_counter()
        r = orig(*a, **k)
        if bucket:
            tick(bucket, time.perf_counter() - t)
        if count:
            inc(count)
        return r

    wrapper.__wrapped__ = orig
    setattr(obj, attr, wrapper)


def install():
    patch(sub.Grid, "integrate", bucket="integrate_total", count="n_integrate")
    patch(sub.Stencil, "from_neighbors", bucket="stencil", count="n_stencil")
    patch(sub, "compute_incoming", bucket="incoming", count="n_incoming")
    patch(sub, "compute_absolute_throughput", bucket="absolute", count="n_absolute")
    patch(sub, "moore_neighborhood_target", bucket="moore", count="n_moore")
    patch(sub, "_accumulate_edge_flux", bucket="accumulate_edge_flux", count="n_accumulate")
    patch(sub, "_transport_modifier", bucket="transport_modifier", count="n_transport_mod")
    patch(sub, "_sigmoid", count="n_sigmoid")
    patch(sub, "compute_unified", bucket="compute_unified", count="n_compute_unified")
    patch(sub, "_field_erosion", bucket="field_erosion", count="n_field_erosion")
    patch(sub, "_field_organization", bucket="field_organization", count="n_field_org")
    patch(sub, "_memory_formation", count="n_memory_formation")
    patch(sub.State, "integrate_copy", bucket="integrate_copy", count="n_integrate_copy")
    patch(sub.State, "apply_unified_field_step", bucket="apply_field_step", count="n_apply")
    patch(sub.State, "copy", bucket="state_copy", count="n_state_copy")


def microbench_snapshot(grid, coords, reps=300):
    """Time ONLY the full-grid snapshot copy: {pos: st.copy() for ...}."""
    states = grid.states
    # warm
    for _ in range(5):
        {p: s.copy() for p, s in states.items()}
    t = time.perf_counter()
    for _ in range(reps):
        snap = {p: s.copy() for p, s in states.items()}
    dt = time.perf_counter() - t
    return 1000.0 * dt / reps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=60)
    ap.add_argument("--grid", type=int, default=32)
    ap.add_argument("--arm", default="B_full")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    install()
    grid = (args.grid, args.grid)
    env = E.make_env(args.arm, seed=0, grid_size=grid, n_agents=2, max_steps=500)
    env.reset()

    # ---- microbenchmark: the snapshot copy in isolation ----
    snap_ms = microbench_snapshot(env.grid, env.grid.coords)

    # ---- instrumented env steps ----
    T.clear(); C.clear()
    t0 = time.perf_counter()
    for _ in range(args.steps):
        env.step([1, 1])          # REST for both agents; substrate cost is action-independent
    wall = time.perf_counter() - t0
    n = args.steps

    integ = T.get("integrate_total", 0.0)
    stencil = T.get("stencil", 0.0)
    incoming = T.get("incoming", 0.0)
    absolute = T.get("absolute", 0.0)
    moore = T.get("moore", 0.0)
    icopy = T.get("integrate_copy", 0.0)
    apply_step = T.get("apply_field_step", 0.0)
    unified = T.get("compute_unified", 0.0)
    ero = T.get("field_erosion", 0.0)
    org = T.get("field_organization", 0.0)
    arech = T.get("accumulate_edge_flux", 0.0)
    tmod = T.get("transport_modifier", 0.0)

    residual = max(0.0, integ - (stencil + incoming + absolute + moore + icopy))

    cells = args.grid * args.grid
    def per_step(x): return x / n
    def ms(x): return round(1000.0 * per_step(x), 4)
    def pct(x): return round(100.0 * x / wall, 2)
    def per_cell(x): return round(1000.0 * x / (n * cells), 5)

    n_transport_mod = C.get("n_transport_mod", 0)
    n_sigmoid = C.get("n_sigmoid", 0)

    report = {
        "kind": "STAGE C READ-ONLY Grid.integrate AUDIT",
        "CONFIRMATORY": False,
        "frozen_source_modified": False,
        "frozen_identity": {
            "java_faithful_substrate.py": {"observed": _sha256(sub.__file__),
                                           "expected": FROZEN_EXPECT["java_faithful_substrate.py"]},
        },
        "config": {"grid": list(grid), "steps": n, "arm": args.arm,
                   "v3FieldDepthRadius": sub.JParams().v3FieldDepthRadius,
                   "baselineRegionRadius": sub.JParams().baselineRegionRadius},
        "integrity": {
            "integrate_ok": True,   # set below
        },
        "totals": {
            "wall_ms_per_step": round(1000.0 * wall / n, 3),
            "integrate_ms_per_step": ms(integ),
            "integrate_pct_of_wall": pct(integ),
            "cells": cells,
            "us_per_cell_integrate": round(1e6 * per_step(integ) / cells, 2),
        },
        "components_ms_per_step": {
            "snapshot_copy (microbench)": round(snap_ms, 4),
            "stencil_from_neighbors": ms(stencil),
            "compute_incoming": ms(incoming),
            "compute_absolute_throughput": ms(absolute),
            "moore_neighborhood_target": ms(moore),
            "integrate_copy (incl apply+unified)": ms(icopy),
            "  apply_unified_field_step": ms(apply_step),
            "    compute_unified": ms(unified),
            "      _field_organization": ms(org),
            "      _field_erosion": ms(ero),
            "    _accumulate_edge_flux (2 passes)": ms(arech),
            "      _transport_modifier": ms(tmod),
            "residual (snapshot+loop+impulse/extent)": ms(residual),
        },
        "call_counts_per_step": {
            "integrate": C.get("n_integrate", 0) / n,
            "stencil": C.get("n_stencil", 0) / n,
            "compute_incoming": C.get("n_incoming", 0) / n,
            "compute_absolute_throughput": C.get("n_absolute", 0) / n,
            "moore_neighborhood_target": C.get("n_moore", 0) / n,
            "_accumulate_edge_flux": C.get("n_accumulate", 0) / n,
            "_transport_modifier": n_transport_mod / n,
            "_sigmoid": n_sigmoid / n,
            "compute_unified": C.get("n_compute_unified", 0) / n,
            "_field_erosion": C.get("n_field_erosion", 0) / n,
            "_field_organization": C.get("n_field_org", 0) / n,
            "State.copy": C.get("n_state_copy", 0) / n,
            "State.integrate_copy": C.get("n_integrate_copy", 0) / n,
        },
        "redundancy": {
            "_accumulate_edge_flux passes per cell":
                round(C.get("n_accumulate", 0) / (n * cells), 3),
            "_transport_modifier calls per cell":
                round(n_transport_mod / (n * cells), 3),
            "_field_erosion calls per cell":
                round(C.get("n_field_erosion", 0) / (n * cells), 3),
            "State.copy calls per cell":
                round(C.get("n_state_copy", 0) / (n * cells), 3),
        },
        "transcendentals_per_step": {
            "sigmoid(exp) calls": round(n_sigmoid / n, 1),
            "sin.exp via sigmoid": round(n_sigmoid / n, 1),
            "tanh (in _transport_modifier)": round(n_transport_mod / n, 1),
            "exp (extent ledger, <=1/cell)": cells,
            "note": "every _transport_modifier = 1 tanh + 2 _sigmoid(=2 exp)",
        },
    }
    report["integrity"]["integrate_ok"] = (
        report["frozen_identity"]["java_faithful_substrate.py"]["observed"]
        == FROZEN_EXPECT["java_faithful_substrate.py"])

    print(json.dumps(report, indent=2))
    if args.out:
        with open(args.out, "w") as f:
            json.dump(report, f, indent=2)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
