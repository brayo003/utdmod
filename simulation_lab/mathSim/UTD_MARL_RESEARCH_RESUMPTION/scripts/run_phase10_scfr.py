"""
run_phase10_scfr.py
===================

PHASE 10 — Structure-Coupled Readout Validation (SCFR).

Registered spec: PHASE10_STRUCTURE_COUPLED_READOUT_SPEC.md
Harness        : phase10_scfr_env.py  (isolated, default-OFF, lambda=0 == frozen)

QUESTION
--------
Can the EXISTING substrate's spatial structure influence an independent receiver's outcome
through a NON-REDUNDANT, causally identifiable readout — aggregate-neutral, no new channel,
no substrate change?

DESIGN (producer -> receiver, identical to Stage 3)
---------------------------------------------------
  Producer : patrol_dwell10 on the PRIMARY grid (16x16), coupling OFF, 500 steps => a DEEP
             hand-off snapshot (substrate states + resource depletion), IDENTICAL across all
             receiver conditions.
  Receiver : a frozen SCRIPTED memoryless policy (no training) over 250 steps, started from a
             fixed pre-registered set of 16 cells.  Only the READOUT changes between conditions.

PRIMARY CONTRAST (aggregate-neutral, SCFR-B)
  I = intact_B       (structure readout, real M)
  A = pablation_B    (structure term removed => G = g(M_c) = frozen separable MAG)
  N = pnull_permute  (multiset preserved, layout destroyed), per permutation seed
  (I vs A differ ONLY by the N1 term lambda*g*(h - hbar_g); same M field, same locations.)

OUTPUT: phase10_scfr.json   (+ console)
"""

from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402
from phase10_scfr_env import (  # noqa: E402
    Phase10SCFREnv, g_saturating, memory_gradient_field, scfr_weight,
    verify_baseline_equivalence_phase10,
)

# ------------------------------------------------------------------------------------------------
# Configuration (pre-registered)
# ------------------------------------------------------------------------------------------------
W = H = 16                       # PRIMARY experimental grid
PRODUCER_STEPS = 500             # established Phase-6 Stage-B producer length
RECEIVER_STEPS = 250
KAPPA_CAP = 1.0
KAPPA_REGEN = 1.0
M_REF = 0.05
LAMBDA_PRIMARY = 1.0
LAMBDA_SWEEP = [0.25, 0.5, 1.0]
PERM_SEEDS = [1, 2, 3, 4, 5, 6, 7, 8]
POLICIES = ["random", "resource_greedy", "myopic_dwell"]
PRODUCER_DWELL = 10

# Fixed, M-independent 16 start cells (a 4x4 lattice spanning the grid).
START_X = [0, 5, 10, 15]
START_Y = [0, 5, 10, 15]
START_CELLS = [(x, y) for x in START_X for y in START_Y]

# Pilot mode (env var) to bound cost before the full run.
PILOT = os.environ.get("PHASE10_PILOT", "0") == "1"
if PILOT:
    PERM_SEEDS = [1, 2]
    POLICIES = ["resource_greedy"]
    START_CELLS = START_CELLS[:4]
    RECEIVER_STEPS = 120

# Primary-contrast-first mode (env var): run ONLY intact_B / pablation_B / pnull x seeds,
# all 3 policies, the registered 16 starts and 250-step duration, paired.  No lambda sweep,
# no auxiliary controls.  Used for the pre-registered decision gate.
PRIMARY_ONLY = os.environ.get("PHASE10_MODE", "full") == "primary"

MOVE_CYCLE = [MOVE_N, MOVE_E, MOVE_S, MOVE_W]


# ------------------------------------------------------------------------------------------------
# Producer (established trace-producer, grid-agnostic)
# ------------------------------------------------------------------------------------------------
def _patrol(t: int, dwell: int = PRODUCER_DWELL):
    cell_idx = t // (dwell + 1)
    within = t % (dwell + 1)
    return HARVEST if within < dwell else MOVE_CYCLE[cell_idx % 4]


def run_producer(steps: int = PRODUCER_STEPS) -> dict:
    env = Phase10SCFREnv(grid_size=(W, H), n_agents=1, max_steps=steps, seed=0)   # readout OFF
    env.reset()
    peak_M = 0.0
    for t in range(steps):
        env.step([_patrol(t)])
        peak_M = max(peak_M, float(env.real_M_field().max()))
    mf = env.real_M_field()
    hy, hx = np.unravel_index(int(np.argmax(mf)), mf.shape)
    return {
        "states": {p: st.copy() for p, st in env.grid.states.items()},
        "resource": env.resource.copy(),
        "M_field": mf,
        "peak_M": float(peak_M),
        "handoff_M_max": float(mf.max()),
        "handoff_resource_total": float(env.resource.sum()),
        "hotspot": (int(hx), int(hy)),
    }


# ------------------------------------------------------------------------------------------------
# Grid-agnostic scripted receivers (frozen; no training)
# ------------------------------------------------------------------------------------------------
def _neighbors(env, x, y):
    w, h = env.w, env.h
    for a, (dx, dy) in ((MOVE_N, (0, -1)), (MOVE_S, (0, 1)), (MOVE_E, (1, 0)), (MOVE_W, (-1, 0))):
        nx, ny = max(0, min(w - 1, x + dx)), max(0, min(h - 1, y + dy))
        yield a, nx, ny


def _resource_greedy(env, t):
    """greedy-harvest: harvest if the current cell holds > 1 unit, else move to the richest
    von-Neumann neighbour (Stage-3 primary receiver semantics, grid-agnostic)."""
    x, y = env.pos[0]
    if env.resource[y, x] > 1.0:
        return HARVEST
    best, best_a = env.resource[y, x], REST
    for a, nx, ny in _neighbors(env, x, y):
        if env.resource[ny, nx] > best:
            best, best_a = env.resource[ny, nx], a
    return best_a


def _myopic_dwell(env, t):
    """dwell-then-harvest: harvest while the cell still holds >= one harvest unit, else move to
    the richest von-Neumann neighbour (Stage-3 secondary receiver semantics, grid-agnostic)."""
    x, y = env.pos[0]
    if env.resource[y, x] >= env.harvest_yield:
        return HARVEST
    best, best_a = env.resource[y, x], REST
    for a, nx, ny in _neighbors(env, x, y):
        if env.resource[ny, nx] > best:
            best, best_a = env.resource[ny, nx], a
    return best_a


def make_receiver(name):
    if name == "random":
        return lambda env, t: int(np.random.randint(0, 6))
    if name == "resource_greedy":
        return _resource_greedy
    if name == "myopic_dwell":
        return _myopic_dwell
    raise ValueError(name)


# ------------------------------------------------------------------------------------------------
# Readout conditions
# ------------------------------------------------------------------------------------------------
def _ro(active, variant="B", lam=0.0, mode="intact", perm_seed=1, fresh=False):
    return {"active": active, "variant": variant, "lam": lam, "mode": mode,
            "perm_seed": perm_seed, "fresh": fresh}


def build_readouts(lam_primary=LAMBDA_PRIMARY):
    r = {
        "intact_B":    _ro(True, "B", lam_primary, "intact"),
        "pablation_B": _ro(True, "B", lam_primary, "pablation_mean"),
        "uniform_B":   _ro(True, "B", lam_primary, "uniform"),
        "zero_B":      _ro(True, "B", lam_primary, "zero"),
        "intact_A":    _ro(True, "A", lam_primary, "intact"),
        "lam0_B":      _ro(True, "B", 0.0, "intact"),
        # descriptive control: receiver on a PRISTINE world (no producer hand-off).
        "fresh":       _ro(True, "B", lam_primary, "intact", fresh=True),
    }
    for s in PERM_SEEDS:
        r[f"pnull_s{s}"] = _ro(True, "B", lam_primary, "pnull_permute", perm_seed=s)
    return r


# ------------------------------------------------------------------------------------------------
def run_receiver(prod, start, policy, readout, steps=RECEIVER_STEPS) -> dict:
    env = Phase10SCFREnv(grid_size=(W, H), n_agents=1, max_steps=steps, seed=0,
                         scfr_active=readout["active"], scfr_variant=readout["variant"],
                         scfr_lambda=readout["lam"], scfr_mode=readout["mode"],
                         scfr_kappa_cap=KAPPA_CAP, scfr_kappa_regen=KAPPA_REGEN,
                         scfr_M_ref=M_REF, scfr_perm_seed=readout["perm_seed"])
    env.reset()
    if prod is not None:
        env.grid.states = {p: st.copy() for p, st in prod["states"].items()}
        env.resource = prod["resource"].copy()
    env.pos = [start]
    env.t = 0
    np.random.seed(0)
    pol = make_receiver(policy)
    reward = 0.0
    harvested = 0.0
    res_start = float(env.resource.sum())
    for t in range(steps):
        a = pol(env, t)
        _, rew, _, _ = env.step([a])
        reward += rew[0]
        if a == HARVEST:
            harvested += env.last_records[0]["yield"]
    return {"reward": float(reward), "harvest": float(harvested),
            "res_start": res_start, "res_end": float(env.resource.sum())}


def run_condition(prod, policy, readout, starts=START_CELLS) -> dict:
    use_prod = None if readout.get("fresh", False) else prod
    runs = [run_receiver(use_prod, pos, policy, readout) for pos in starts]
    rew = np.array([r["reward"] for r in runs], dtype=float)
    harv = np.array([r["harvest"] for r in runs], dtype=float)
    return {"reward": rew.tolist(), "harvest": harv.tolist(),
            "reward_mean": float(rew.mean()), "harvest_mean": float(harv.mean()),
            "res_start_mean": float(np.mean([r["res_start"] for r in runs])),
            "res_end_mean": float(np.mean([r["res_end"] for r in runs]))}


# ------------------------------------------------------------------------------------------------
def ci95(x):
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return {"mean": float(x.mean()) if n else 0.0, "std": 0.0, "lo": float(x.mean()) if n else 0.0,
                "hi": float(x.mean()) if n else 0.0, "n": n}
    m = float(x.mean()); s = float(x.std(ddof=1)); se = s / np.sqrt(n)
    return {"mean": m, "std": s, "lo": m - 1.96 * se, "hi": m + 1.96 * se, "n": n}


def paired(base, ctrl):
    b = np.asarray(base["reward"], dtype=float)
    c = np.asarray(ctrl["reward"], dtype=float)
    d = b - c
    out = ci95(d)
    out["n_pos"] = int(np.sum(d > 0)); out["n_neg"] = int(np.sum(d < 0)); out["n_zero"] = int(np.sum(d == 0))
    out["excludes_zero"] = bool(out["lo"] > 0.0 or out["hi"] < 0.0)
    return out


# ------------------------------------------------------------------------------------------------
def structure_witnesses(M):
    g = g_saturating(M, M_REF)
    h = memory_gradient_field(M)
    sg = float(g.sum())
    hbar = float((g * h).sum() / sg) if sg > 0.0 else 0.0
    return {
        "M_max": float(M.max()), "sum_M": float(M.sum()), "sum_g": sg,
        "sum_h": float(h.sum()), "sum_g_h": float((g * h).sum()),
        "hbar_g": hbar, "h_max": float(h.max()),
        "n_h_gt_0": int((h > 1e-12).sum()), "n_M_gt_0": int((M > 1e-12).sum()),
        "sum_lap_M_abs": float(np.abs(
            (np.roll(M, 1, 0) + np.roll(M, -1, 0) + np.roll(M, 1, 1) + np.roll(M, -1, 1)
             - 4.0 * M) / 4.0).sum()),
    }


def aggregate_witness(readout, M):
    G = scfr_weight(M, readout["variant"], readout["lam"], readout["mode"], M_REF, readout["perm_seed"])
    return {"sum_G": float(G.sum()), "G_max": float(G.max()),
            "cap_bound_max": float(100.0 * (1.0 + KAPPA_CAP * G.max()))}


# ------------------------------------------------------------------------------------------------
def substrate_invariance_probe(readout_a, readout_b, steps=40, seed=7):
    """AC-2: the readout must NOT perturb substrate evolution.  Same actions, two readouts."""
    rng = np.random.RandomState(seed)
    actions = [int(rng.randint(0, 6)) for _ in range(steps)]
    ea = Phase10SCFREnv(grid_size=(W, H), n_agents=1, max_steps=steps, seed=0, **{
        "scfr_active": readout_a["active"], "scfr_variant": readout_a["variant"],
        "scfr_lambda": readout_a["lam"], "scfr_mode": readout_a["mode"],
        "scfr_perm_seed": readout_a["perm_seed"]})
    eb = Phase10SCFREnv(grid_size=(W, H), n_agents=1, max_steps=steps, seed=0, **{
        "scfr_active": readout_b["active"], "scfr_variant": readout_b["variant"],
        "scfr_lambda": readout_b["lam"], "scfr_mode": readout_b["mode"],
        "scfr_perm_seed": readout_b["perm_seed"]})
    ea.reset(); eb.reset()
    d_field = d_res = 0.0
    fields = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
              "memoryTransport", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
              "activationExposure", "flowExposure", "extentE")
    for t in range(steps):
        ea.step([actions[t]]); eb.step([actions[t]])
        d_res = max(d_res, float(np.max(np.abs(ea.resource - eb.resource))))
        for pos in ea.grid.states:
            sa, sb = ea.grid.states[pos], eb.grid.states[pos]
            for f in ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                      "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                      "activationExposure", "flowExposure", "extentE"):
                d_field = max(d_field, abs(getattr(sa, f) - getattr(sb, f)))
    return {"max_substrate_field_diff": d_field, "max_resource_diff": d_res,
            "substrate_identical": bool(d_field == 0.0)}


# ------------------------------------------------------------------------------------------------
def main():
    out = {"config": {
        "grid": [W, H], "producer_steps": PRODUCER_STEPS, "receiver_steps": RECEIVER_STEPS,
        "kappa_cap": KAPPA_CAP, "kappa_regen": KAPPA_REGEN, "M_ref": M_REF,
        "lambda_primary": LAMBDA_PRIMARY, "lambda_sweep": LAMBDA_SWEEP,
        "perm_seeds": PERM_SEEDS, "policies": POLICIES,
        "start_cells": [list(c) for c in START_CELLS], "pilot": PILOT,
        "mode": "primary" if PRIMARY_ONLY else "full",
        "note": "Substrate frozen; SCFR readout on the receiver segment only; hand-off identical "
                "across conditions.",
    }}

    # ---- AC-0: reduction / baseline equivalence ----
    out["ac0"] = verify_baseline_equivalence_phase10()

    # ---- producer + structure witnesses ----
    prod = run_producer()
    M = prod["M_field"]
    out["producer"] = {
        "peak_M": prod["peak_M"], "handoff_M_max": prod["handoff_M_max"],
        "hotspot": list(prod["hotspot"]),
        "handoff_resource_total": prod["handoff_resource_total"],
        "pristine_resource_total": float(100.0 * W * H),
        "M_map": [[float(M[y, x]) for x in range(W)] for y in range(H)],
    }
    out["structure_witnesses"] = {"intact": structure_witnesses(M)}
    for s in PERM_SEEDS:
        Mp = M.flatten()[np.random.RandomState(s).permutation(M.size)].reshape(M.shape)
        out["structure_witnesses"][f"pnull_s{s}"] = structure_witnesses(Mp)

    readouts = build_readouts()

    # ---- AC-1: aggregate fertility neutrality (at the hand-off snapshot) ----
    ac1 = {"sum_g_intact": structure_witnesses(M)["sum_g"], "per_readout": {}}
    for name, ro in readouts.items():
        if ro.get("fresh", False):
            continue
        w = aggregate_witness(ro, M)
        w["sum_G_minus_sum_g"] = w["sum_G"] - ac1["sum_g_intact"]
        w["sum_G_A_minus_sum_g"] = None
        if ro["variant"] == "B" and ro["mode"] == "intact":
            GA = scfr_weight(M, "A", ro["lam"], ro["mode"], M_REF)
            w["sum_G_A"] = float(GA.sum())
            w["sum_G_A_minus_sum_g"] = float(GA.sum()) - ac1["sum_g_intact"]
        ac1["per_readout"][name] = w
    neutral_names = ["intact_B", "pablation_B"] + [f"pnull_s{s}" for s in PERM_SEEDS]
    max_dev = max(abs(ac1["per_readout"][n]["sum_G_minus_sum_g"]) for n in neutral_names)
    ac1["max_abs_dev_sumG_from_sumg"] = float(max_dev)
    ac1["neutral_within_1e-12"] = bool(max_dev <= 1e-12)
    out["ac1_aggregate_neutrality"] = ac1

    # ---- AC-2: substrate invariance (readout must not perturb the substrate) ----
    out["ac2_substrate_invariance"] = {
        "intact_vs_pablation": substrate_invariance_probe(readouts["intact_B"], readouts["pablation_B"]),
        "intact_vs_zero": substrate_invariance_probe(readouts["intact_B"], readouts["zero_B"]),
    }

    # ---- receiver condition matrix ----
    # Primary-first: only intact_B / pablation_B / pnull x seeds (no auxiliary controls).
    if PRIMARY_ONLY:
        cond_names = ["intact_B", "pablation_B"] + [f"pnull_s{s}" for s in PERM_SEEDS]
        aux_names = []
    else:
        cond_names = ["intact_B", "pablation_B", "uniform_B", "zero_B", "intact_A", "lam0_B"]
        cond_names += [f"pnull_s{s}" for s in PERM_SEEDS]
        aux_names = ["fresh"]
    out["conditions"] = {}
    for policy in POLICIES:
        out["conditions"][policy] = {}
        for name in cond_names + aux_names:
            t0 = time.time()
            out["conditions"][policy][name] = run_condition(prod, policy, readouts[name])
            print(f"  [{policy}] {name:<14} done in {time.time()-t0:6.1f}s "
                  f"(reward_mean={out['conditions'][policy][name]['reward_mean']:.4f})",
                  flush=True)

    # ---- lambda sweep for intact_B (descriptive; skipped in primary-first mode) ----
    out["lambda_sweep"] = {}
    if not PRIMARY_ONLY:
        for policy in POLICIES:
            out["lambda_sweep"][policy] = {}
            for lam in LAMBDA_SWEEP:
                ro = _ro(True, "B", lam, "intact")
                out["lambda_sweep"][policy][lam] = run_condition(prod, policy, ro)

    # ---- contrasts & acceptance ----
    def get(policy, name):
        return out["conditions"][policy][name]

    contrasts = {}
    for policy in POLICIES:
        I = get(policy, "intact_B")
        A = get(policy, "pablation_B")
        c = {
            "intact_minus_pablation": paired(I, A),      # PRIMARY structure-term ablation (AC-4/5)
        }
        if "uniform_B" in out["conditions"][policy]:
            c["intact_minus_uniform"] = paired(I, get(policy, "uniform_B"))
            c["intact_minus_zero"] = paired(I, get(policy, "zero_B"))
            c["intact_minus_fresh"] = paired(I, get(policy, "fresh"))
            c["intactA_minus_pablation"] = paired(get(policy, "intact_A"), A)
            c["lam0B_minus_pablation"] = paired(get(policy, "lam0_B"), A)  # OFF => should be 0
        # arrangement (P-null) contrasts, per seed
        c["intact_minus_pnull"] = {s: paired(I, get(policy, f"pnull_s{s}")) for s in PERM_SEEDS}
        contrasts[policy] = c

    # pooled across policies for the primary contrast
    pooled_I = []; pooled_A = []
    for policy in POLICIES:
        pooled_I += out["conditions"][policy]["intact_B"]["reward"]
        pooled_A += out["conditions"][policy]["pablation_B"]["reward"]
    pooled = ci95(np.asarray(pooled_I) - np.asarray(pooled_A))
    pooled["excludes_zero"] = bool(pooled["lo"] > 0.0 or pooled["hi"] < 0.0)
    contrasts["pooled_intact_minus_pablation"] = pooled

    # ---- AC-6: resource accounting ----
    acct = {"per_policy": {}}
    for policy in POLICIES:
        rows = {}
        for name in cond_names + aux_names:
            cc = get(policy, name)
            rows[name] = {
                "res_start_mean": cc["res_start_mean"], "res_end_mean": cc["res_end_mean"],
                "harvest_mean": cc["harvest_mean"],
                "regen_inflow_mean": cc["res_end_mean"] - cc["res_start_mean"] + cc["harvest_mean"],
            }
        acct["per_policy"][policy] = rows
    out["ac6_resource_accounting"] = acct

    # ---- acceptance block ----
    def sign_stable(seeds_contrasts):
        means = [seeds_contrasts[s]["mean"] for s in PERM_SEEDS]
        return bool(all(m > 1e-12 for m in means) or all(m < -1e-12 for m in means))

    ac = {"per_policy": {}}
    for policy in POLICIES:
        c = contrasts[policy]
        prim = c["intact_minus_pablation"]
        arr = c["intact_minus_pnull"]
        arr_means = [arr[s]["mean"] for s in PERM_SEEDS]
        entry = {
            "AC4_intact_minus_pablation": prim,
            "AC4_excludes_zero": prim["excludes_zero"],
            "arrangement_intact_minus_pnull_means": arr_means,
            "arrangement_sign_stable": sign_stable(arr),
        }
        if "lam0B_minus_pablation" in c:
            lam0 = c["lam0B_minus_pablation"]
            entry["AC5_lam0B_minus_pablation_absmax"] = float(max(abs(lam0["lo"]), abs(lam0["hi"])))
            entry["AC5_effect_vanishes_at_lambda0"] = bool(
                lam0["excludes_zero"] is False and abs(lam0["mean"]) <= 1e-12)
        else:
            entry["AC5_effect_vanishes_at_lambda0"] = None   # not run in primary-first mode
        ac["per_policy"][policy] = entry
    ac["pooled"] = {
        "intact_minus_pablation": contrasts["pooled_intact_minus_pablation"],
        "excludes_zero": contrasts["pooled_intact_minus_pablation"]["excludes_zero"],
    }
    out["acceptance"] = ac

    # ---- AC-3 + AC-7 verdict summary ----
    out["verdict"] = {
        "AC0_reduction_bit_identical": bool(
            out["ac0"]["off_vs_faithful"]["bit_identical"]
            and out["ac0"]["lambda0_B_vs_stage3"]["bit_identical"]
            and out["ac0"]["lambda0_A_vs_stage3"]["bit_identical"]),
        "AC1_aggregate_neutrality_1e-12": ac1["neutral_within_1e-12"],
        "AC2_substrate_identical": bool(
            out["ac2_substrate_invariance"]["intact_vs_pablation"]["substrate_identical"]
            and out["ac2_substrate_invariance"]["intact_vs_zero"]["substrate_identical"]),
        "AC3_structural_witness_present": bool(
            out["structure_witnesses"]["intact"]["sum_g_h"] > 0.0
            and out["structure_witnesses"]["intact"]["n_h_gt_0"] > 0),
        "AC4_structure_effect_present_pooled": ac["pooled"]["excludes_zero"],
        "AC7_SCFR_A_reported": True,
    }

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "phase10_scfr.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)

    # ---- console ----
    print("=" * 118)
    print("PHASE 10 — Structure-Coupled Readout (SCFR) validation")
    print("=" * 118)
    a0 = out["ac0"]
    print(f"AC-0 reduction: off==faithful {a0['off_vs_faithful']['bit_identical']} | "
          f"lam0_B==stage3 {a0['lambda0_B_vs_stage3']['bit_identical']} | "
          f"lam0_A==stage3 {a0['lambda0_A_vs_stage3']['bit_identical']}")
    sw = out["structure_witnesses"]["intact"]
    print(f"Producer@{W}x{H}: peak_M={prod['peak_M']:.5f} handoff_M_max={prod['handoff_M_max']:.5f} "
          f"hotspot={prod['hotspot']} | structure: sum_g={sw['sum_g']:.5f} sum_g_h={sw['sum_g_h']:.5f} "
          f"hbar_g={sw['hbar_g']:.5f} h_max={sw['h_max']:.5f} n_M>0={sw['n_M_gt_0']}")
    print(f"AC-1 aggregate neutrality (<=1e-12): {ac1['neutral_within_1e-12']} "
          f"(max|sumG - sumg| = {ac1['max_abs_dev_sumG_from_sumg']:.3e}); "
          f"sum_G_A - sum_g = {ac1['per_readout']['intact_B']['sum_G_A_minus_sum_g']:.6f} (SCFR-A, reported)")
    print(f"AC-2 substrate invariance: "
          f"{out['verdict']['AC2_substrate_identical']} "
          f"(max|dField|={out['ac2_substrate_invariance']['intact_vs_pablation']['max_substrate_field_diff']:.3e})")
    print("-" * 118)
    print(f"{'policy':>15} {'cond':>14} {'reward_mean':>12} {'harvest_mean':>12}")
    for policy in POLICIES:
        for name in cond_names + aux_names:
            cc = get(policy, name)
            print(f"{policy:>15} {name:>14} {cc['reward_mean']:>12.4f} {cc['harvest_mean']:>12.4f}")
    print("-" * 118)
    print("PRIMARY CONTRAST  intact_B - pablation_B  (structure-term ablation; AC-4):")
    for policy in POLICIES:
        p = contrasts[policy]["intact_minus_pablation"]
        print(f"  {policy:>15}: mean={p['mean']:+.5f} std={p['std']:.5f} CI=[{p['lo']:+.5f},{p['hi']:+.5f}] "
              f"pos={p['n_pos']}/{p['n']} excludes0={p['excludes_zero']}")
    pl = contrasts["pooled_intact_minus_pablation"]
    print(f"  {'POOLED':>15}: mean={pl['mean']:+.5f} CI=[{pl['lo']:+.5f},{pl['hi']:+.5f}] "
          f"excludes0={pl['excludes_zero']}")
    print("\nARRANGEMENT CONTRAST  intact_B - pnull_s  (per permutation seed):")
    for policy in POLICIES:
        means = [contrasts[policy]['intact_minus_pnull'][s]['mean'] for s in PERM_SEEDS]
        print(f"  {policy:>15}: " + " ".join(f"{m:+.4f}" for m in means) +
              f"  sign_stable={out['acceptance']['per_policy'][policy]['arrangement_sign_stable']}")
    if contrasts[POLICIES[0]].get("lam0B_minus_pablation") is not None:
        print("\nLAMBDA-0 COLLAPSE (AC-5)  lam0_B - pablation_B  (structure operator OFF => 0):")
        for policy in POLICIES:
            c = contrasts[policy]["lam0B_minus_pablation"]
            print(f"  {policy:>15}: mean={c['mean']:+.3e} CI=[{c['lo']:+.2e},{c['hi']:+.2e}]")
    else:
        print("\nLAMBDA-0 COLLAPSE (AC-5): not run in primary-first mode.")
    print("\nVERDICT FLAGS:")
    for k, v in out["verdict"].items():
        print(f"  {k}: {v}")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
