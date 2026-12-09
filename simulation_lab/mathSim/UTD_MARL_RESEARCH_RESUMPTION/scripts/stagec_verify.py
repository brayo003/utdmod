"""
stagec_verify.py
================

Stage C harness MECHANICS verification (pre-batch gate). Runs the fast, decisive
checks that must pass before the long calibration/confirmatory batch is launched:

  V1  Sham construction gate at the frozen 32x32 grid:
        - P1 exact marginal preservation (sorted value vector identical per field);
        - Moran's I signed-excess disruption gate (closure memo Rev 2, defect 3);
        - regime handling for flat / no-structure fields.
  V2  Determinism / reproducible replay: identical (arm, run_seed, config) yields
        byte-identical run-level action distributions.
  V3  Randomized within-pair A/B assignment: deterministic from a recorded seed,
        independent per pair, and marginally balanced.

This script does NOT run the calibration or confirmatory study. It writes a JSON
report and prints it. It touches no frozen source.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
sys.path.insert(0, os.path.normpath(os.path.join(_HERE, "..", "..", "MARL_LEARNING")))

from stagec_env import (  # noqa: E402
    ARMS, ARM_OBS_MODE, BUDGET_STEPS, GRID, MAX_STEPS, N_AGENTS, make_env,
    sham_construction_report, SHAM_FIELD_NAMES,
)
from stagec_harness import assignment_vector, evaluate_run, pair_assignment, train_run  # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _hash_block():
    return {
        "stagec_env.py": sha256(os.path.join(_HERE, "stagec_env.py")),
        "stagec_harness.py": sha256(os.path.join(_HERE, "stagec_harness.py")),
        "faithful_marl_env.py": sha256(os.path.join(_HERE, "faithful_marl_env.py")),
        "java_faithful_substrate.py": sha256(os.path.join(_HERE, "java_faithful_substrate.py")),
        "ppo_architecture.py": sha256(os.path.normpath(
            os.path.join(_HERE, "..", "..", "MARL_LEARNING", "ppo_architecture.py"))),
    }


# ----------------------------------------------------------------- V1: sham gate @ 32x32
def v1_sham_gate(n_perm=500, checkpoints=(30, 150, 500)):
    """Evaluate the preregistered gate at several within-episode checkpoints.

    The gate must be evaluated when the substrate fields actually carry spatial
    structure; early in an episode activation/memory may not yet have developed.
    A single episode is driven deterministically (both agents HARVEST each step).
    """
    t0 = time.time()
    env = make_env("S_sham", seed=0, grid_size=GRID)
    env.reset()
    out = {"checkpoints": {}, "field_names": list(SHAM_FIELD_NAMES)}
    stepped = 0
    for cp in sorted(checkpoints):
        for _ in range(cp - stepped):
            env.step([0, 0])  # HARVEST, deterministic
        stepped = cp
        rep = sham_construction_report(env, n_perm=n_perm)
        out["checkpoints"][f"t{cp}"] = rep
    # the gate is judged at the final (most-developed) checkpoint
    out["gate_summary"] = out["checkpoints"][f"t{max(checkpoints)}"]
    out["elapsed_s"] = round(time.time() - t0, 2)
    return out


# ----------------------------------------------------------------- V2: determinism
def v2_determinism(grid=GRID, max_steps=50, seed=0):
    kw = dict(budget_steps=max_steps, grid_size=grid, max_steps=max_steps)
    a1, _ = train_run("B_full", run_seed=seed, **kw)
    r1 = evaluate_run(a1, "B_full", eval_seed=1000, eval_episodes=1,
                      grid_size=grid, max_steps=max_steps)
    a2, _ = train_run("B_full", run_seed=seed, **kw)
    r2 = evaluate_run(a2, "B_full", eval_seed=1000, eval_episodes=1,
                      grid_size=grid, max_steps=max_steps)
    return {
        "P_sampled_run1": r1["P_sampled"],
        "reproducible": bool(r1["P_sampled"] == r2["P_sampled"]
                             and r1["P_greedy"] == r2["P_greedy"]),
    }


# ----------------------------------------------------------------- V3: randomization
def v3_randomization(n_pairs=128, seed=20261209):
    z1 = assignment_vector(n_pairs, seed)
    z2 = assignment_vector(n_pairs, seed)
    z_other = assignment_vector(n_pairs, seed + 1)
    frac_pos = float(np.mean([1 if z > 0 else 0 for z in z1]))
    return {
        "deterministic_from_seed": bool(z1 == z2),
        "changes_with_seed": bool(z1 != z_other),
        "n_pairs": n_pairs,
        "frac_positive": frac_pos,
        "balanced_within_0.10": abs(frac_pos - 0.5) <= 0.10,
        "first16": z1[:16],
    }


if __name__ == "__main__":
    out = {"hashes": _hash_block(), "config": {
        "GRID": list(GRID), "N_AGENTS": N_AGENTS, "MAX_STEPS": MAX_STEPS,
        "BUDGET_STEPS": BUDGET_STEPS, "ARMS": list(ARMS)}}
    out["V1_sham_gate_32"] = v1_sham_gate()
    out["V3_randomization"] = v3_randomization()
    out["V2_determinism"] = v2_determinism()
    out["V2_determinism"]["grid"] = list(GRID)
    print(json.dumps(out, indent=2, default=str))
