#!/usr/bin/env python3
"""
stagec_numba_feasibility.py — READ-ONLY feasibility probe (NO frozen files modified)
====================================================================================

Question this file answers, with measurement rather than assumption:

    Can the frozen substrate's DOMINANT hot kernel — `_accumulate_edge_flux`
    (which carries every `_transport_modifier`: 1 tanh + 2 exp each, ~47.6k
    transcendentals per environment step) — be re-expressed on contiguous
    float64 arrays and JIT-compiled with Numba, and does it remain
    BIT-IDENTICAL to the frozen `java_faithful_substrate` reference?

Method
------
  * The frozen modules are IMPORTED, never patched or written.
  * A populated 32x32 grid is produced by running the real env for N steps.
  * Ground truth = per-cell results of the frozen `sub._accumulate_edge_flux`.
  * Candidate    = Numba njit re-implementation on float64 arrays
                   (fastmath disabled; exact neighbour iteration order).
  * We compare EXACT equality, max abs/rel diff, and count differing cells.
  * We time the frozen Python kernel vs the JIT kernel (same work).

This is a FEASIBILITY probe for ONE kernel, not the full accelerated backend.
It is deliberately self-contained so it can be deleted without side effects.

Run:
  OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python stagec_numba_feasibility.py \
      --steps 60 --grid 32 --reps 20 --out ../PERF_NUMBA_FEASIBILITY.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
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

import java_faithful_substrate as sub  # noqa: E402  (FROZEN, unmodified)
import stagec_env as E  # noqa: E402

FROZEN_SHA = "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5"

import numba as nb  # noqa: E402


# ============================================================================ candidate Numba kernel
# Faithful scalar port of sub._transport_modifier (operation order preserved).
@nb.njit(cache=True, fastmath=False)
def _transport_modifier_n(activation, memory, depth, baseline,
                          n_act, n_mem, n_dep, n_bas, depth_effect_k):
    local_state = activation + 0.35 * memory + 0.20 * depth + 0.15 * baseline
    neighbor_state = n_act + 0.35 * n_mem + 0.20 * n_dep + 0.15 * n_bas
    state_compatibility = 1.0 + 0.20 * math.tanh(neighbor_state - local_state)
    local_energy = 1.0 / (1.0 + math.exp(-local_state))
    neighbor_energy = 1.0 / (1.0 + math.exp(-neighbor_state))
    depth_scale = max(1e-6, depth_effect_k)
    depth_feedback = min(1.0, depth / (depth + depth_scale))
    state_term = (0.20 + 0.20 * local_energy + 0.20 * neighbor_energy
                  + 0.10 * state_compatibility - 0.08 * depth_feedback)
    return max(0.10, min(1.20, state_term))


# Faithful port of sub._accumulate_edge_flux over a 2D float64 grid.
# Boundaries handled with bounds checks == frozen `states.get(...) is None`.
@nb.njit(cache=True, fastmath=False)
def _accumulate_edge_flux_n(act, mem, dep, bas, absolute,
                            v3FieldDepthRadius, v3FieldDepthEffectK,
                            v2MemoryInfluence, v2MemoryEffectK,
                            v3DistanceDecay, v3DepthGradientGain):
    W = act.shape[0]
    H = act.shape[1]
    out = np.zeros((W, H), np.float64)
    max_r = 1 + int(math.floor(v3FieldDepthRadius))
    for xi in range(W):
        for zi in range(H):
            A = act[xi, zi]
            M = mem[xi, zi]
            C = dep[xi, zi]
            B = bas[xi, zi]
            accum = 0.0
            for dz in range(-max_r, max_r + 1):
                for dx in range(-max_r, max_r + 1):
                    if dx == 0 and dz == 0:
                        continue
                    distance = math.hypot(dx, dz)
                    if distance > max_r:
                        continue
                    xj = xi + dx
                    zj = zi + dz
                    if xj < 0 or xj >= W or zj < 0 or zj >= H:
                        continue
                    nA = act[xj, zj]
                    nM = mem[xj, zj]
                    nC = dep[xj, zj]
                    nB = bas[xj, zj]

                    source_radius = 1 + int(math.floor(
                        v3FieldDepthRadius * nC / (nC + v3FieldDepthEffectK)))
                    dest_radius = 1 + int(math.floor(
                        v3FieldDepthRadius * C / (C + v3FieldDepthEffectK)))
                    mutual_radius = min(source_radius, dest_radius)
                    if distance > mutual_radius:
                        continue

                    neighbor_stim = nA / (1.0 + nA)
                    neighbor_stim *= (1.0 + v2MemoryInfluence * (nM / (nM + v2MemoryEffectK)))
                    local_stim = A / (1.0 + A)
                    local_stim *= (1.0 + v2MemoryInfluence * (M / (M + v2MemoryEffectK)))

                    if v3DistanceDecay > 0.0:
                        weight = math.exp(-distance / v3DistanceDecay)
                    else:
                        weight = 1.0 / (1.0 + distance)

                    depth_diff_from = max(0.0, nC - C)
                    depth_diff_to = max(0.0, C - nC)
                    gradient_boost = 1.0 + v3DepthGradientGain * (
                        depth_diff_from + depth_diff_to) * 0.5

                    sm = _transport_modifier_n(A, M, C, B, nA, nM, nC, nB, v3FieldDepthEffectK)
                    smr = _transport_modifier_n(nA, nM, nC, nB, A, M, C, B, v3FieldDepthEffectK)
                    sym = (sm + smr) * 0.5

                    k_ij = neighbor_stim * weight * gradient_boost * sym
                    k_ji = local_stim * weight * gradient_boost * sym
                    conductance = (k_ij + k_ji) * 0.5
                    flux = conductance * (nA - A)
                    accum += abs(flux) if absolute else flux
            out[xi, zi] = accum
    return out


# ============================================================================ helpers
def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def extract_arrays(grid, size):
    """Build [W,H] float64 arrays from the frozen Dict[Pos,State] grid."""
    W = H = size
    act = np.zeros((W, H), np.float64)
    mem = np.zeros((W, H), np.float64)
    dep = np.zeros((W, H), np.float64)
    bas = np.zeros((W, H), np.float64)
    for (x, z), st in grid.states.items():
        act[x, z] = st.activation
        mem[x, z] = st.memory
        dep[x, z] = st.fieldDepth
        bas[x, z] = st.baseline
    return act, mem, dep, bas


def reference_flux(grid, absolute):
    """Per-cell ground truth using the FROZEN function (dict lookup)."""
    lookup = grid.states.get
    p = grid.p
    W = H = max(x for x, _ in grid.coords) + 1
    out = np.zeros((W, H), np.float64)
    for pos in grid.coords:
        out[pos[0], pos[1]] = sub._accumulate_edge_flux(
            pos, grid.states[pos], p, lookup, absolute)
    return out


def compare(ref, cand):
    diff = np.abs(ref - cand)
    denom = np.maximum(np.abs(ref), 1e-300)
    with np.errstate(invalid="ignore"):
        rel = diff / denom
    exact = int(np.sum(ref == cand))
    total = ref.size
    # ULP distance where both are finite & nonzero
    finite = np.isfinite(ref) & np.isfinite(cand)
    max_ulp = 0.0
    if np.any(finite):
        ulp = diff / np.spacing(np.maximum(np.abs(ref), np.spacing(1.0)))
        max_ulp = float(np.nanmax(ulp[finite]))
    return {
        "cells": int(total),
        "bit_identical": bool(np.array_equal(ref, cand)),
        "exact_equal_cells": exact,
        "differing_cells": int(total - exact),
        "max_abs_diff": float(np.max(diff)) if total else 0.0,
        "max_rel_diff": float(np.nanmax(rel[finite])) if np.any(finite) else 0.0,
        "max_ulp_diff": max_ulp,
    }


def time_reference(grid, absolute, reps):
    lookup = grid.states.get
    p = grid.p
    coords = grid.coords
    # warm
    for pos in coords:
        sub._accumulate_edge_flux(pos, grid.states[pos], p, lookup, absolute)
    t = time.perf_counter()
    for _ in range(reps):
        for pos in coords:
            sub._accumulate_edge_flux(pos, grid.states[pos], p, lookup, absolute)
    return (time.perf_counter() - t) / reps


def time_jit(act, mem, dep, bas, absolute, p, reps):
    args = (act, mem, dep, bas, absolute, p.v3FieldDepthRadius, p.v3FieldDepthEffectK,
            p.v2MemoryInfluence, p.v2MemoryEffectK, p.v3DistanceDecay, p.v3DepthGradientGain)
    _accumulate_edge_flux_n(*args)  # compile
    t = time.perf_counter()
    for _ in range(reps):
        _accumulate_edge_flux_n(*args)
    return (time.perf_counter() - t) / reps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=60)
    ap.add_argument("--grid", type=int, default=32)
    ap.add_argument("--arm", default="B_full")
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    env = E.make_env(args.arm, seed=0, grid_size=(args.grid, args.grid),
                     n_agents=2, max_steps=500)
    env.reset()
    for _ in range(args.steps):
        env.step([1, 1])
    grid = env.grid
    p = grid.p

    act, mem, dep, bas = extract_arrays(grid, args.grid)

    results = {}
    for absolute in (False, True):
        ref = reference_flux(grid, absolute)
        cand = _accumulate_edge_flux_n(
            act, mem, dep, bas, absolute, p.v3FieldDepthRadius, p.v3FieldDepthEffectK,
            p.v2MemoryInfluence, p.v2MemoryEffectK, p.v3DistanceDecay, p.v3DepthGradientGain)
        cmp = compare(ref, cand)
        t_ref = time_reference(grid, absolute, args.reps)
        t_jit = time_jit(act, mem, dep, bas, absolute, p, args.reps)
        cmp.update({
            "kernel": "compute_absolute_throughput" if absolute else "compute_incoming",
            "reference_ms_per_grid": round(1000.0 * t_ref, 4),
            "jit_ms_per_grid": round(1000.0 * t_jit, 4),
            "speedup_x": round(t_ref / t_jit, 2) if t_jit > 0 else None,
        })
        results["absolute" if absolute else "signed"] = cmp

    report = {
        "kind": "STAGE C READ-ONLY Numba FEASIBILITY PROBE (single kernel)",
        "CONFIRMATORY": False,
        "frozen_source_modified": False,
        "frozen_identity": {
            "java_faithful_substrate.py": {
                "observed": _sha256(sub.__file__),
                "expected": FROZEN_SHA,
                "ok": _sha256(sub.__file__) == FROZEN_SHA,
            }
        },
        "numba_version": nb.__version__,
        "tbb_or_np_version": np.__version__,
        "config": {"grid": args.grid, "steps": args.steps, "reps": args.reps,
                   "arm": args.arm, "fastmath": False,
                   "v3FieldDepthRadius": p.v3FieldDepthRadius},
        "kernel_results": results,
        "interpretation": {
            "bit_identical_both": all(r["bit_identical"] for r in results.values()),
            "note": ("A single kernel cannot make the full step bit-identical; this probes "
                     "whether scalar float64 math in Numba reproduces the frozen libm/",
                     "CPython math results exactly on real substrate state."),
        },
    }

    print(json.dumps(report, indent=2))
    if args.out:
        with open(args.out, "w") as f:
            json.dump(report, f, indent=2)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
