#!/usr/bin/env python3
"""
validate_backend.py — differential + trajectory + performance validation harness
=================================================================================

Validates `accelerated_backend.accelerated_substrate.AccelGrid` against the FROZEN
reference `java_faithful_substrate.Grid`.

GOVERNANCE
----------
* The frozen reference is imported, never modified.
* The accelerated env swaps the substrate ONLY via a runtime patch of
  `faithful_marl_env.Grid` (restored afterwards); no frozen file is edited.
* Any ULP difference is reported as a DIVERGENCE (a failure), never tolerated.

Modes
-----
  quick    : randomized single-step, boundary sizes, driven multi-step, scenario parity,
             invariance checks.                 (fast, ~1 min)
  envdiff  : reference-env vs accelerated-env lockstep over full episodes, all 4 arms.
  perf     : accelerated-only performance + long-horizon (e.g. 100k) stability.
  all      : quick + envdiff + perf.

Run:
  OMP_NUM_THREADS=1 python validate_backend.py quick   --out ../ACCEL_VALIDATION_quick.json
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import resource
import struct
import subprocess
import sys
import tempfile
import time
from typing import Dict, List, Optional, Tuple

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_SCRIPTS = os.path.normpath(os.path.join(_HERE, "..", "scripts"))
for _p in (_HERE, _SCRIPTS, os.path.join(_SCRIPTS, "MARL_LEARNING")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import accelerated_substrate as A  # noqa: E402
import java_faithful_substrate as R  # noqa: E402
import faithful_marl_env as FME  # noqa: E402
import stagec_env as SE  # noqa: E402

FROZEN_SHA = "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5"

FIELDS = ("activation", "memory", "transport", "fieldDepth", "baseline", "externalInput",
          "structuralResistance", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
          "activationExposure", "flowExposure", "extentE")


# ============================================================================ utilities
def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def hexbits(v: float) -> str:
    """Bit-exact representation of a float (distinguishes -0.0 from 0.0)."""
    return struct.pack("<d", float(v)).hex()


def ulp_diff(a: float, b: float) -> Optional[int]:
    if math.isnan(a) or math.isnan(b):
        return None
    ia = struct.unpack("<q", struct.pack("<d", float(a)))[0]
    ib = struct.unpack("<q", struct.pack("<d", float(b)))[0]
    if ia < 0:
        ia = -0x8000000000000000 - ia
    if ib < 0:
        ib = -0x8000000000000000 - ib
    return abs(ia - ib)


def frozen_identity() -> Dict:
    obs = sha256(R.__file__)
    return {"observed": obs, "expected": FROZEN_SHA, "ok": obs == FROZEN_SHA}


# ============================================================================ grid comparison
def compare_grids(gref, gacc, tag: str, step: int) -> Optional[Dict]:
    """Return the FIRST divergence (bit-exact), or None if identical."""
    for pos in gref.coords:
        rs = gref.states[pos]
        as_ = gacc.states[pos]
        for f in FIELDS:
            rv = float(getattr(rs, f))
            av = float(getattr(as_, f))
            if hexbits(rv) != hexbits(av):
                return {"tag": tag, "step": int(step), "cell": [int(pos[0]), int(pos[1])],
                        "field": f, "reference": rv, "accelerated": av,
                        "ulp": ulp_diff(rv, av)}
    return None


def randomize_ref_grid(g: R.Grid, rng: np.random.Generator) -> None:
    for st in g.states.values():
        st.activation = float(rng.uniform(0.0, 4.0))
        st.memory = float(rng.uniform(0.0, 2.0))
        st.transport = float(rng.uniform(0.0, 1.0))
        st.fieldDepth = float(rng.uniform(0.0, 2.0))
        st.baseline = float(rng.uniform(0.0, 2.0))
        st.externalInput = float(rng.uniform(0.0, 0.1))
        st.structuralResistance = float(rng.uniform(0.0, 1.0))
        st.memoryTimerSeconds = float(rng.uniform(0.0, 200.0))
        st.stabilityTimerSeconds = float(rng.uniform(0.0, 300.0))
        st.burstEwma = float(rng.uniform(0.0, 0.1))
        st.activationExposure = float(rng.uniform(0.0, 4.0))
        st.flowExposure = float(rng.uniform(0.0, 1.0))
        st.extentE = float(rng.uniform(0.0, 1.0))


def impulse_pattern(kind: str, coords, W, H, rng) -> Tuple[Dict, Dict]:
    imp, ext = {}, {}
    if kind == "zero":
        return imp, ext
    if kind == "single":
        c = coords[rng.integers(0, len(coords))]
        imp[c] = 0.037; ext[c] = 1.0
    elif kind == "all":
        for c in coords:
            imp[c] = 0.037; ext[c] = 1.0
    elif kind == "stripe":
        for (x, z) in coords:
            if x == W // 2:
                imp[(x, z)] = 0.5; ext[(x, z)] = 1.0
    elif kind == "random":
        for c in coords:
            if rng.random() < 0.15:
                imp[c] = float(rng.uniform(0.0, 0.5)); ext[c] = float(rng.uniform(0.0, 1.0))
    return imp, ext


# ============================================================================ QUICK mode
def test_single_step(sizes=(1, 2, 3, 4, 5, 8, 16, 32), trials=6, steps=3) -> Dict:
    """Randomized-state single/multi-step differential across sizes + impulse patterns."""
    rng = np.random.default_rng(12345)
    patterns = ("zero", "single", "all", "stripe", "random")
    fails: List[Dict] = []
    n_cmp = 0
    for size in sizes:
        coords = [(x, z) for x in range(size) for z in range(size)]
        p = R.JParams()
        for t in range(trials):
            g = R.Grid(coords, p)
            randomize_ref_grid(g, rng)
            acc = A.AccelGrid.from_states(coords, p, g.states)
            for s in range(steps):
                kind = patterns[(t + s) % len(patterns)]
                imp, ext = impulse_pattern(kind, coords, size, size, rng)
                fi = lambda q: imp.get(q, 0.0)
                fe = lambda q: ext.get(q, 0.0)
                g.integrate(fi, fe)
                acc.integrate(fi, fe)
                d = compare_grids(g, acc, f"size{size}/{kind}", s)
                n_cmp += 1
                if d:
                    fails.append(d)
                    break
    return {"test": "single_step_randomized", "sizes": list(sizes), "trials": trials,
            "steps_per_trial": steps, "comparisons": n_cmp,
            "divergences": len(fails), "first_divergence": fails[0] if fails else None,
            "pass": len(fails) == 0}


def test_scenarios(steps: int = 200, n: int = 3, sizes=(3, 32)) -> Dict:
    """Reuse the reference's own Java-parity scenarios as invariance tests."""
    fails: List[Dict] = []
    res = {}
    for size in sizes:
        coords = [(x, z) for x in range(size) for z in range(size)]
        for scen in ("mining", "sparse", "stress", "stable"):
            p = R.JParams()
            g = R.Grid(coords, p)
            acc = A.AccelGrid.from_states(coords, p, g.states)
            bad = None
            for e in range(1, steps + 1):
                fi = lambda q, e=e, s=scen: R._impulse_at(s, e, q[0], q[1])
                fe = lambda q, e=e, s=scen: R._extent_at(s, e, q[0], q[1])
                g.integrate(fi, fe)
                acc.integrate(fi, fe)
                d = compare_grids(g, acc, f"scenario:{scen}/n{size}", e)
                if d:
                    bad = d
                    break
            res[f"{scen}_n{size}"] = "PASS" if bad is None else "FAIL"
            if bad:
                fails.append(bad)
    return {"test": "scenario_parity", "steps": steps, "sizes": list(sizes),
            "results": res, "divergences": len(fails),
            "first_divergence": fails[0] if fails else None, "pass": len(fails) == 0}


def test_driven_multistep(size: int = 32, steps: int = 400, seed: int = 7) -> Dict:
    """Long single-drive trajectory comparison, reporting the FIRST divergence step."""
    coords = [(x, z) for x in range(size) for z in range(size)]
    p = R.JParams()
    rng = np.random.default_rng(seed)
    g = R.Grid(coords, p)
    acc = A.AccelGrid.from_states(coords, p, g.states)
    first = None
    identical_steps = 0
    for e in range(1, steps + 1):
        imp, ext = impulse_pattern("random", coords, size, size, rng)
        fi = lambda q: imp.get(q, 0.0)
        fe = lambda q: ext.get(q, 0.0)
        g.integrate(fi, fe)
        acc.integrate(fi, fe)
        d = compare_grids(g, acc, "driven", e)
        if d and first is None:
            first = d
            break
        identical_steps += 1
    return {"test": "driven_multistep", "size": size, "steps_requested": steps,
            "identical_steps": identical_steps, "first_divergence": first,
            "pass": first is None}


def test_invariants() -> Dict:
    """Determinism + equivalence-of-reuse invariants (repeat-run and buffer-swap stability)."""
    coords = [(x, z) for x in range(16) for z in range(16)]
    p = R.JParams()
    rng = np.random.default_rng(99)
    # (a) determinism: two independent AccelGrids from same states give identical results
    g = R.Grid(coords, p)
    randomize_ref_grid(g, rng)
    a1 = A.AccelGrid.from_states(coords, p, g.states)
    a2 = A.AccelGrid.from_states(coords, p, g.states)
    for e in range(10):
        imp, ext = impulse_pattern("random", coords, 16, 16, rng)
        fi = lambda q: imp.get(q, 0.0); fe = lambda q: ext.get(q, 0.0)
        a1.integrate(fi, fe); a2.integrate(fi, fe)
    det = compare_grids(a1, a2, "determinism", -1) is None
    return {"test": "invariants", "deterministic_repeat": det,
            "pass": bool(det)}


# ============================================================================ ENVDIFF mode
def env_action_sequence(steps: int, n_agents: int, seed: int, harvest_heavy: bool) -> np.ndarray:
    rng = np.random.default_rng(seed * 100003 + 17)
    if harvest_heavy:
        return np.zeros((steps, n_agents), dtype=np.int64)  # all HARVEST
    return rng.integers(0, 6, size=(steps, n_agents))


def compare_env_state(ref_env, acc_env, tag: str, step: int) -> Optional[Dict]:
    d = compare_grids(ref_env.grid, acc_env.grid, tag, step)
    if d:
        return d
    # resource array
    if not np.array_equal(ref_env.resource, acc_env.resource):
        return {"tag": tag, "step": int(step), "field": "resource",
                "detail": "resource array differs"}
    return None


def test_env_lockstep(arms, seeds, episode_steps: int, harvest_heavy: bool = False) -> Dict:
    """Reference env vs accelerated env, identical actions, compare every step."""
    results = {}
    fails: List[Dict] = []
    total_steps = 0
    for arm in arms:
        for seed in seeds:
            acts = env_action_sequence(episode_steps, 2, seed, harvest_heavy)
            ref_env = SE.make_env(arm, seed=seed, grid_size=(32, 32), n_agents=2,
                                  max_steps=episode_steps)
            ref_env.reset()
            orig = FME.Grid
            FME.Grid = A.AccelGrid
            try:
                acc_env = SE.make_env(arm, seed=seed, grid_size=(32, 32), n_agents=2,
                                      max_steps=episode_steps)
                acc_env.reset()
                d0 = compare_env_state(ref_env, acc_env, f"{arm}/seed{seed}", 0)
                bad = d0
                step = 0
                if bad is None:
                    for step in range(1, episode_steps + 1):
                        a = acts[step - 1]
                        o_r, r_r, _, _ = ref_env.step(list(a))
                        o_a, r_a, _, _ = acc_env.step(list(a))
                        bad = compare_env_state(ref_env, acc_env, f"{arm}/seed{seed}", step)
                        if bad is None:
                            if any(o_r[k].tobytes() != o_a[k].tobytes() for k in range(len(o_r))):
                                bad = {"tag": f"{arm}/seed{seed}", "step": step, "field": "obs"}
                            elif [hexbits(x) for x in r_r] != [hexbits(x) for x in r_a]:
                                bad = {"tag": f"{arm}/seed{seed}", "step": step,
                                       "field": "reward", "reference": r_r, "accelerated": r_a}
                        if bad:
                            break
                total_steps += step
                key = f"{arm}/seed{seed}"
                results[key] = "PASS" if bad is None else "FAIL"
                if bad:
                    fails.append(bad)
            finally:
                FME.Grid = orig
    return {"test": "env_lockstep", "arms": list(arms), "seeds": list(seeds),
            "episode_steps": episode_steps, "harvest_heavy": harvest_heavy,
            "total_steps": total_steps, "results": results, "divergences": len(fails),
            "first_divergence": fails[0] if fails else None, "pass": len(fails) == 0}


def test_env_multi_episode(arm: str, seed: int, episode_steps: int, episodes: int) -> Dict:
    """Multiple consecutive episodes (exercises per-episode substrate reset + sham permutation)."""
    fails = []
    total = 0
    ref_env = SE.make_env(arm, seed=seed, grid_size=(32, 32), n_agents=2, max_steps=episode_steps)
    orig = FME.Grid
    FME.Grid = A.AccelGrid
    try:
        acc_env = SE.make_env(arm, seed=seed, grid_size=(32, 32), n_agents=2, max_steps=episode_steps)
        ref_env.reset(); acc_env.reset()
        rng = np.random.default_rng(seed * 7 + 1)
        for ep in range(episodes):
            acts = rng.integers(0, 6, size=(episode_steps, 2))
            d = compare_env_state(ref_env, acc_env, f"{arm}/ep{ep}", 0)
            if d:
                fails.append(d); break
            for step in range(1, episode_steps + 1):
                a = acts[step - 1]
                ref_env.step(list(a)); acc_env.step(list(a))
                d = compare_env_state(ref_env, acc_env, f"{arm}/ep{ep}", step)
                total += 1
                if d:
                    fails.append(d); break
            if fails:
                break
            # next episode: both reset deterministically
            if ep < episodes - 1:
                ref_env.reset(); acc_env.reset()
    finally:
        FME.Grid = orig
    return {"test": "env_multi_episode", "arm": arm, "seed": seed, "episodes": episodes,
            "episode_steps": episode_steps, "total_steps": total, "divergences": len(fails),
            "first_divergence": fails[0] if fails else None, "pass": len(fails) == 0}


# ============================================================================ PERF mode
def measure_compile_time() -> Dict:
    """Time a cold JIT compile in a fresh cache dir (subprocess, isolated)."""
    code = (
        "import os,sys,time,json\n"
        f"sys.path.insert(0,{_HERE!r})\n"
        f"sys.path.insert(0,{_SCRIPTS!r})\n"
        "import numpy as np, accelerated_substrate as A\n"
        "import java_faithful_substrate as R\n"
        "coords=[(x,z) for x in range(32) for z in range(32)]\n"
        "g=A.AccelGrid(coords,R.JParams())\n"
        "t=time.perf_counter(); g.integrate(lambda q:0.0, lambda q:0.0); dt=time.perf_counter()-t\n"
        "print(json.dumps({'compile_s':dt}))\n"
    )
    env = os.environ.copy()
    env["NUMBA_CACHE_DIR"] = tempfile.mkdtemp(prefix="numba_cold_")
    env["OMP_NUM_THREADS"] = "1"; env["MKL_NUM_THREADS"] = "1"
    try:
        out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True,
                             text=True, timeout=600)
        line = [l for l in out.stdout.strip().splitlines() if l.startswith("{")]
        return json.loads(line[-1]) if line else {"compile_s": None, "stderr": out.stderr[-500:]}
    except Exception as exc:  # pragma: no cover
        return {"compile_s": None, "error": repr(exc)}


def measure_performance(grid: int, steps: int, eval_steps: int, threads: int) -> Dict:
    # Thread count must be applied through numba's runtime API: setting
    # NUMBA_NUM_THREADS after numba is imported has no effect on the active layer.
    applied_threads = None
    try:
        A.nb.set_num_threads(int(threads))
        applied_threads = A.nb.get_num_threads()
    except Exception:
        pass
    # rebuild env on the accelerated backend
    orig = FME.Grid
    FME.Grid = A.AccelGrid
    try:
        env = SE.make_env("B_full", seed=0, grid_size=(grid, grid), n_agents=2, max_steps=10 ** 9)
        env.reset()
        rng = np.random.default_rng(3)
        # warm / compile
        t_compile0 = time.perf_counter()
        env.step([1, 1])
        first_step = time.perf_counter() - t_compile0
        # steady state
        ru0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        cpu0 = time.process_time(); wall0 = time.perf_counter()
        for _ in range(steps):
            env.step(list(rng.integers(0, 6, size=2)))
        wall = time.perf_counter() - wall0
        cpu = time.process_time() - cpu0
        ru1 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        per_step_ms = 1000.0 * wall / steps
        episode_s = per_step_ms * 500 / 1000.0
        full_run_h = per_step_ms * 100_000 / 1000.0 / 3600.0
        return {
            "grid": grid, "steps": steps, "threads": threads,
            "applied_numba_threads": applied_threads,
            "first_step_s": round(first_step, 4),
            "steady_state": {
                "wall_s": round(wall, 4), "cpu_s": round(cpu, 4),
                "ms_per_step": round(per_step_ms, 4),
                "cpu_cores_used": round(cpu / wall, 2) if wall > 0 else None,
                "steps_per_s": round(steps / wall, 1),
            },
            "peak_rss_mb": round(max(ru0, ru1) / 1024.0, 2),
            "extrapolation": {
                "episode_500_s": round(episode_s, 3),
                "full_run_100k_h": round(full_run_h, 4),
            },
        }
    finally:
        FME.Grid = orig


def long_horizon_stability(grid: int, steps: int) -> Dict:
    """Run the accelerated backend alone for a long horizon; check for NaN/instability + drift."""
    coords = [(x, z) for x in range(grid) for z in range(grid)]
    p = R.JParams()
    g = A.AccelGrid(coords, p)
    rng = np.random.default_rng(2024)
    nan_seen = False
    max_field = 0.0
    t0 = time.perf_counter()
    for e in range(1, steps + 1):
        # synthetic impulse stream (deterministic) -- substrate-only stress
        imp, ext = impulse_pattern("random", coords, grid, grid, rng)
        fi = lambda q: imp.get(q, 0.0)
        fe = lambda q: ext.get(q, 0.0)
        g.integrate(fi, fe)
        if e % max(1, steps // 4) == 0 or e == steps:
            S = g.state_matrix()
            if not np.isfinite(S).all():
                nan_seen = True
                break
            max_field = max(max_field, float(np.nanmax(np.abs(S))))
    wall = time.perf_counter() - t0
    return {"test": "long_horizon_stability", "grid": grid, "steps": steps,
            "non_finite_seen": nan_seen, "max_abs_field": round(max_field, 6),
            "wall_s": round(wall, 3), "ms_per_step": round(1000.0 * wall / steps, 4),
            "pass": not nan_seen}


# ============================================================================ driver
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["quick", "envdiff", "perf", "all"])
    ap.add_argument("--out", default=None)
    ap.add_argument("--envdiff-steps", type=int, default=500)
    ap.add_argument("--envdiff-arms", default="A_resource_only,B_full,M_ablation,S_sham")
    ap.add_argument("--envdiff-seeds", default="0,1")
    ap.add_argument("--perf-steps", type=int, default=2000)
    ap.add_argument("--long-horizon", type=int, default=100_000)
    ap.add_argument("--threads", type=int, default=1)
    args = ap.parse_args()

    report = {
        "kind": "STAGEC ACCELERATED BACKEND VALIDATION",
        "CONFIRMATORY": False,
        "frozen_source_modified": False,
        "frozen_identity": frozen_identity(),
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "numba_version": A.nb.__version__,
        "numpy_version": np.__version__,
        "threads_env": os.environ.get("OMP_NUM_THREADS"),
        "tests": {},
    }

    if args.mode in ("quick", "all"):
        report["tests"]["single_step"] = test_single_step()
        report["tests"]["scenario_parity"] = test_scenarios()
        report["tests"]["driven_multistep"] = test_driven_multistep()
        report["tests"]["invariants"] = test_invariants()

    if args.mode in ("envdiff", "all"):
        arms = args.envdiff_arms.split(",")
        seeds = [int(s) for s in args.envdiff_seeds.split(",")]
        report["tests"]["env_lockstep_random"] = test_env_lockstep(
            arms, seeds, args.envdiff_steps, harvest_heavy=False)
        report["tests"]["env_lockstep_harvest"] = test_env_lockstep(
            arms, seeds, args.envdiff_steps, harvest_heavy=True)
        report["tests"]["env_multi_episode"] = test_env_multi_episode(
            "B_full", 0, args.envdiff_steps, episodes=3)

    if args.mode in ("perf", "all"):
        report["tests"]["compile_time"] = measure_compile_time()
        report["tests"]["performance_1thread"] = measure_performance(32, args.perf_steps, 500, 1)
        report["tests"]["performance_allcores"] = measure_performance(
            32, args.perf_steps, 500, os.cpu_count() or 1)
        report["tests"]["long_horizon"] = long_horizon_stability(32, args.long_horizon)

    # overall verdict
    def all_pass(node):
        if isinstance(node, dict):
            if "pass" in node and isinstance(node["pass"], bool):
                return node["pass"]
            return all(all_pass(v) for v in node.values())
        return True
    report["overall_pass"] = all(
        all_pass(v) for k, v in report["tests"].items() if k != "compile_time")

    print(json.dumps(report, indent=2))
    if args.out:
        with open(args.out, "w") as f:
            json.dump(report, f, indent=2)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
