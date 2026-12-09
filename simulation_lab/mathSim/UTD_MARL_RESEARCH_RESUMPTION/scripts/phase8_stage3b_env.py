"""
phase8_stage3b_env.py
=====================

PHASE 8 — Stage 3B: SPATIAL-INFORMATION SPECIFICITY harness.

Isolated extension of `Stage3Env` (Phase 8 Stage 3).  It adds coupling-input modes that apply
a SPATIAL TRANSFORMATION to the M field delivered to the ecological coupling (M_eff) ONLY.

The transformation is applied at READ TIME, inside the harness resource step (env step 5).
It NEVER writes to `grid.states[..]`; the frozen substrate (`java_faithful_substrate.Grid`) is
untouched.  No substrate equation / coefficient / threshold / gate is modified.  No impulse-model
change.  Default OFF (memory_coupling="off") => bit-identical to `FaithfulMARLEnv` (AC-V).

Modes (single read-time transform of the coupling input):
  real               -> M_eff = real substrate M                              (INTACT)
  zero               -> M_eff = 0                                             (M-ABLATION)
  uniform            -> M_eff = mean(M) everywhere                           (UNIFORM-MAGNITUDE)
  uniform_magnitude  -> alias of `uniform` (named per the Stage-3B spec control F)
  resource_matched   -> alias of `uniform` (Stage-3 resource-matched control G; verified identical)
  shuffle            -> FIXED permutation of real M (legacy Stage-3 sham construction)
  permute            -> deterministic seeded permutation of real M (Stage-3B control D)
  rotate90/180/270   -> dihedral rotation of the M grid                        (control E)
  reflect_h/reflect_v/reflect_d1/reflect_d2 -> reflections of the M grid       (control E)

Property: every permutation / rotation / reflection is a BIJECTION on the 4x4 cell set, so it
preserves the exact M-value multiset and hence sum(g(M_eff)) and sum(M_eff) EXACTLY.  Only the
SPATIAL PLACEMENT changes -- a clean spatial-information control.  `uniform` does NOT preserve
sum(g) (Jensen: g is concave), which is exactly why it is a distinct magnitude/location control.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, MOVE_DELTA,
)
from phase8_stage3_env import Stage3Env, g_saturating, verify_baseline_equivalence_stage3  # noqa: E402

# All Stage-3 modes PLUS the Stage-3B spatial transforms.
STAGE3B_INPUTS = (
    "real", "zero", "uniform", "uniform_magnitude", "resource_matched", "shuffle",
    "permute", "rotate90", "rotate180", "rotate270",
    "reflect_h", "reflect_v", "reflect_d1", "reflect_d2",
)
# Modes whose M_eff is a BIJECTION of the real M (multiset & sum(g) preserved exactly).
ISOMETRIC_MODES = ("shuffle", "permute", "rotate90", "rotate180", "rotate270",
                   "reflect_h", "reflect_v", "reflect_d1", "reflect_d2")
# Legacy Phase-8 Stage-3 coupling-input aliases (used to reproduce Stage 3 bit-for-bit).
LEGACY_ALIAS = {"intact": "real", "m_ablation": "zero"}


def apply_transform(real: np.ndarray, mode: str, seed: int = 1) -> np.ndarray:
    """Return M_eff = transform(real).  Pure function; `real` is never mutated.

    real : (H, W) array of substrate memory.
    """
    real = np.asarray(real, dtype=np.float64)
    if mode == "real":
        return real.copy()
    if mode == "zero":
        return np.zeros_like(real)
    if mode in ("uniform", "uniform_magnitude", "resource_matched"):
        return np.full_like(real, float(real.mean()))
    if mode in ("shuffle", "permute"):
        rng = np.random.RandomState(int(seed))
        idx = rng.permutation(real.size)
        return real.flatten()[idx].reshape(real.shape)
    if mode == "rotate90":
        return np.rot90(real, 1).copy()
    if mode == "rotate180":
        return np.rot90(real, 2).copy()
    if mode == "rotate270":
        return np.rot90(real, 3).copy()
    if mode == "reflect_h":
        return real[:, ::-1].copy()
    if mode == "reflect_v":
        return real[::-1, :].copy()
    if mode == "reflect_d1":
        return real.T.copy()
    if mode == "reflect_d2":
        return np.fliplr(real.T).copy()
    raise ValueError(f"unknown stage3b mode: {mode!r}")


class Stage3BEnv(Stage3Env):
    """Stage3Env whose coupling input is a read-time spatial transform of M_eff."""

    def __init__(self, *args, stage3b_input: str = "real", **kwargs):
        kwargs.pop("coupling_input", None)          # bypass Stage3Env's input assert
        super().__init__(*args, coupling_input="real", **kwargs)
        assert stage3b_input in STAGE3B_INPUTS, stage3b_input
        self.stage3b_input = str(stage3b_input)

    def coupling_M_field(self) -> np.ndarray:
        return apply_transform(self.real_M_field(), self.stage3b_input,
                               self.coupling_shuffle_seed)


# ------------------------------------------------------------------------------------------------
SUBSTRATE_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                    "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                    "activationExposure", "flowExposure", "extentE")


def substrate_snapshot(env: FaithfulMARLEnv) -> np.ndarray:
    """Flatten ALL 11 substrate fields for every cell, in a fixed (x,y) order.

    This is the full integration state (five fields + six timers/exposures), not just M."""
    vals = []
    for x in range(env.w):
        for y in range(env.h):
            st = env.grid.states[(x, y)]
            vals.extend([getattr(st, f) for f in SUBSTRATE_FIELDS])
    return np.array(vals, dtype=np.float64)


def verify_baseline_equivalence_stage3b(n_steps: int = 300, seed: int = 12345) -> dict:
    """AC-V: with the coupling OFF, and with coupling ON at kappa=0 for EVERY mode, Stage3BEnv
    must reproduce FaithfulMARLEnv bit-for-bit on reward, resource, and all 11 substrate fields."""
    rng = np.random.RandomState(seed)
    actions = [int(rng.randint(0, 6)) for _ in range(n_steps)]

    def new_env(mode, kappas=(0.0, 0.0)):
        return Stage3BEnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0,
                          memory_coupling="succession_fertility", stage3b_input=mode,
                          coupling_kappa_cap=kappas[0], coupling_kappa_regen=kappas[1],
                          coupling_M_ref=0.05)

    off_env = Stage3BEnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)  # all off
    per_mode = {}
    for mode in STAGE3B_INPUTS:
        base = FaithfulMARLEnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0)
        test = new_env(mode, (0.0, 0.0))
        base.reset(); test.reset()
        mf = mr = mres = 0.0
        for t in range(n_steps):
            _, rb, _, _ = base.step([actions[t]])
            _, rt, _, _ = test.step([actions[t]])
            mr = max(mr, abs(rb[0] - rt[0]))
            mres = max(mres, float(np.max(np.abs(base.resource - test.resource))))
            mf = max(mf, float(np.max(np.abs(substrate_snapshot(base) - substrate_snapshot(test)))))
        per_mode[mode] = {"max_field_diff": mf, "max_reward_diff": mr, "max_resource_diff": mres,
                          "bit_identical": (mf == 0.0 and mr == 0.0 and mres == 0.0)}
    return {"n_steps": n_steps,
            "stage3_reference": verify_baseline_equivalence_stage3(),
            "per_mode_kappa0": per_mode,
            "all_modes_bit_identical": all(v["bit_identical"] for v in per_mode.values())}


def substrate_invariance_probe(n_steps: int = 200, seed: int = 7,
                               kappas=(1.0, 1.0)) -> dict:
    """THE substrate-integrity proof (owner requirement): feed an IDENTICAL, externally fixed
    action sequence under every coupling mode with the coupling ON and kappa>0, and check that the
    substrate trajectory is byte-identical across modes.

    The substrate integrates only impulse/extent (functions of the actions), so it must be
    completely independent of the ecological coupling.  Any deviation would prove the transform
    mutated substrate state.  We compare all 5 fields + 6 integration-state accumulators."""
    rng = np.random.RandomState(seed)
    actions = [int(rng.randint(0, 6)) for _ in range(n_steps)]
    traj = {}
    for mode in STAGE3B_INPUTS:
        env = Stage3BEnv(grid_size=(4, 4), n_agents=1, max_steps=n_steps, seed=0,
                         memory_coupling="succession_fertility", stage3b_input=mode,
                         coupling_kappa_cap=kappas[0], coupling_kappa_regen=kappas[1],
                         coupling_M_ref=0.05, coupling_shuffle_seed=3)
        env.reset()
        snaps = []
        for t in range(n_steps):
            env.step([actions[t]])
            snaps.append(substrate_snapshot(env))
        traj[mode] = np.stack(snaps)
    ref = traj["real"]
    per_mode = {}
    for mode, arr in traj.items():
        per_mode[mode] = {"max_substrate_state_diff_vs_intact": float(np.max(np.abs(arr - ref)))}
    return {"n_steps": n_steps, "n_fields": len(SUBSTRATE_FIELDS),
            "per_mode": per_mode,
            "all_identical_to_intact": all(v["max_substrate_state_diff_vs_intact"] == 0.0
                                           for v in per_mode.values())}


def transform_property_check(real_M: np.ndarray, m_ref: float = 0.05,
                             perm_seeds=(1, 2, 3, 4, 5, 6, 7, 8)) -> dict:
    """Numeric proof of what each transform preserves / destroys.

    For every mode: multiset equality (sorted M_eff == sorted real M), total-M equality,
    sum(g(M_eff)) equality, and grid-difference (how far M_eff moved from the real layout)."""
    real = np.asarray(real_M, dtype=np.float64)
    multiset = np.sort(real.ravel())
    g_intact = float(g_saturating(real, m_ref).sum())
    rows = {}
    for mode in STAGE3B_INPUTS:
        seeds = perm_seeds if mode in ("shuffle", "permute") else (0,)
        entries = []
        for sd in seeds:
            meff = apply_transform(real, mode, seed=sd)
            multiset_ok = bool(np.allclose(np.sort(meff.ravel()), multiset, rtol=0, atol=0))
            total_ok = bool(abs(float(meff.sum()) - float(real.sum())) <= 1e-15 * max(1.0, abs(real.sum())))
            gsum = float(g_saturating(meff, m_ref).sum())
            entries.append({
                "seed": int(sd),
                "sum_M_eff": float(meff.sum()),
                "sum_g_M_eff": gsum,
                "multiset_preserved": multiset_ok,
                "total_M_preserved": total_ok,
                "sum_g_preserved": bool(abs(gsum - g_intact) <= 1e-12 * max(1.0, g_intact)),
                "layout_L1_distance": float(np.abs(meff - real).sum()),
                "is_isometry": multiset_ok,
            })
        rows[mode] = entries
    return {"real_sum_M": float(real.sum()), "real_sum_g": g_intact, "n_cells": int(real.size),
            "modes": rows}


if __name__ == "__main__":
    print(verify_baseline_equivalence_stage3b())
    print(substrate_invariance_probe())
