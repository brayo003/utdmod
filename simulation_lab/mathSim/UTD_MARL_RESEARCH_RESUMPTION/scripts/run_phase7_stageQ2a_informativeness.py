"""
run_phase7_stageQ2a_informativeness.py
======================================

PHASE 7 — Stage Q2a: is M informative about anything the agent VALUES?

Decisive either/or for the "reward-objective" question:

  * If the substrate's memory (M) at an agent's cell cannot change the agent's own
    REWARD under identical actions, then no reward objective (arbitrary or principled)
    can make M useful -> Outcome D is fundamental, not a reward-design problem.
  * If M DOES carry a causal, reward-relevant signal the other observables do not,
    then a principled objective could exist.

Method (FROZEN substrate; NO training; NO production-reward change):

  1. Sample real substrate states by running the realistic mobile trajectories (Phase-6
     Stage-B policies) on the unmodified faithful env; snapshot the whole grid + resources
     every SNAP_EVERY steps.
  2. For every (snapshot, probe-cell) pair run THREE branches that are IDENTICAL except
     for M (the causal control):
        intact      : the real memory (and its formation timer)
        m_ablation  : do(M := 0, memoryTimer := 0)   -- removes memory and its history
        sham        : M := 0.5*(0.5+0.5*sin(1.7x+2.3y))  (information-void pattern)
     Each branch applies the SAME action (HARVEST) at the probe cell for H steps.
  3. Measure the resulting per-step reward and the probe-cell future fields.

Causal effect of M  = Y_intact - Y_m_ablation   (paired, identical actions)
Specificity control = Y_intact - Y_sham

Also: observational incremental R^2 of M beyond [A,D,B,resource] for predicting the
intact outcome (is M REDUNDANT with the other observables?).

Output: phase7_stageQ2a_informativeness.json
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import FaithfulMARLEnv, HARVEST  # noqa: E402
from run_phase6_stageB_production import make_policy, _patrol, W, H  # noqa: E402

MAX_STEPS = 500
SNAP_EVERY = 25
H_STEPS = 8                       # probe horizon (2.0 s); < 40 so ablated M cannot re-form
DT_SECONDS = 0.25
RANDOM_SEEDS = [1, 2, 3, 4]

# The task-spec's realistic mobile set + the (stationary) trace-producing anchor.
RUN_PLAN = [
    ("camp", 0, 10), ("intermittent2", 0, 10),
    ("patrol_dwell", 0, 10), ("patrol_dwell", 0, 3),
    ("move_harvest_alt", 0, 10), ("resource_greedy", 0, 10),
    ("random", 1, 10), ("random", 2, 10), ("random", 3, 10), ("random", 4, 10),
]

M_BINS = [(0.0, 1e-9), (1e-9, 0.01), (0.01, 0.05), (0.05, 0.2), (0.2, 1e9)]


def sham_fn(pos):
    x, y = pos
    return 0.5 * (0.5 + 0.5 * math.sin(1.7 * x + 2.3 * y))


def make_pol(name, dwell):
    if name.startswith("patrol_dwell"):
        return lambda e, t: _patrol(e, t, dwell)
    return make_policy(name)


def collect_snapshots():
    snaps = []
    for name, seed, dwell in RUN_PLAN:
        env = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=MAX_STEPS, seed=seed)
        env.reset()
        pol = make_pol(name, dwell)
        label = name + (f"_dwell{dwell}" if name.startswith("patrol_dwell") else "") + f"#{seed}"
        for t in range(MAX_STEPS):
            env.step([pol(env, t)])
            if (t + 1) % SNAP_EVERY == 0:
                snaps.append({
                    "label": label, "t": t + 1,
                    "states": {p: st.copy() for p, st in env.grid.states.items()},
                    "resource": env.resource.copy(),
                })
    return snaps


def run_branch(snap, probe, m_mode, h_steps=H_STEPS):
    env = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=h_steps + 2)
    env.reset()
    env.grid.states = {p: st.copy() for p, st in snap["states"].items()}
    env.resource = snap["resource"].copy()
    env.pos = [probe]
    for p, st in env.grid.states.items():
        if m_mode == "zero":
            st.memory = 0.0
            st.memoryTimerSeconds = 0.0
        elif m_mode == "sham":
            st.memory = sham_fn(p)
    env.t = 0
    sum_reward = 0.0
    sum_recovery = 0.0
    rec_fired = 0
    for _ in range(h_steps):
        _, rew, _, _ = env.step([HARVEST])
        sum_reward += rew[0]
        sum_recovery += env.last_records[0]["recovery"]
        if env.last_records[0]["recovery_eligible"]:
            rec_fired += 1
    st = env.grid.states[probe]
    return {
        "resource": float(env.resource[probe[1], probe[0]]),
        "A": float(st.activation), "D": float(st.fieldDepth), "M": float(st.memory),
        "sum_reward": float(sum_reward), "sum_recovery": float(sum_recovery),
        "recovery_fired": int(rec_fired),
    }


def r2(X, y):
    """OLS R^2 with intercept."""
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=float)
    Xd = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(Xd, y, rcond=None)
    pred = Xd @ beta
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return 0.0 if ss_tot <= 0 else 1.0 - ss_res / ss_tot


def main():
    snaps = collect_snapshots()
    samples = []
    for snap in snaps:
        for x in range(W):
            for y in range(H):
                probe = (x, y)
                st = snap["states"][probe]
                rec = {
                    "A0": float(st.activation), "M0": float(st.memory),
                    "D0": float(st.fieldDepth), "B0": float(st.baseline),
                    "res0": float(snap["resource"][y, x]),
                    "label": snap["label"], "t": snap["t"], "probe": [x, y],
                }
                rec["intact"] = run_branch(snap, probe, "intact")
                rec["abl"] = run_branch(snap, probe, "zero")
                rec["sham"] = run_branch(snap, probe, "sham")
                samples.append(rec)

    def d(rec, branch, key):
        return rec["intact"][key] - rec[branch][key]

    # ---- Global causal effects (paired) ----
    def stats(vals):
        a = np.asarray(vals, dtype=float)
        return {"mean": float(a.mean()), "std": float(a.std()),
                "n": int(len(a)), "min": float(a.min()), "max": float(a.max())}

    glob = {}
    for key in ("resource", "A", "D", "M", "sum_reward", "sum_recovery"):
        glob[f"intact_minus_abl__{key}"] = stats([d(r, "abl", key) for r in samples])
        glob[f"intact_minus_sham__{key}"] = stats([d(r, "sham", key) for r in samples])

    # recovery-gate firing frequency
    glob["recovery_fired_intact"] = int(sum(r["intact"]["recovery_fired"] for r in samples))
    glob["recovery_fired_abl"] = int(sum(r["abl"]["recovery_fired"] for r in samples))

    # ---- M-binned causal effects ----
    def bin_of(m):
        for lo, hi in M_BINS:
            if lo <= m < hi:
                return f"[{lo:g},{hi:g})"
        return ">hi"

    binned = {}
    for lo, hi in M_BINS:
        key = f"[{lo:g},{hi:g})"
        sel = [r for r in samples if lo <= r["M0"] < hi]
        if not sel:
            binned[key] = {"n": 0}
            continue
        binned[key] = {
            "n": len(sel),
            "mean_M0": float(np.mean([r["M0"] for r in sel])),
            "dA_intact_abl": float(np.mean([d(r, "abl", "A") for r in sel])),
            "dD_intact_abl": float(np.mean([d(r, "abl", "D") for r in sel])),
            "dres_intact_abl": float(np.mean([d(r, "abl", "resource") for r in sel])),
            "dR_intact_abl": float(np.mean([d(r, "abl", "sum_reward") for r in sel])),
            "dR_intact_sham": float(np.mean([d(r, "sham", "sum_reward") for r in sel])),
            "dA_intact_sham": float(np.mean([d(r, "sham", "A") for r in sel])),
        }

    # ---- Observational incremental R^2 (is M redundant?) ----
    # Target: the INTACT future outcome; predictors: local fields (0 = without M, 1 = with M).
    def incremental(target_key, restrict_positive=False):
        sel = [r for r in samples if (r["M0"] > 0 if restrict_positive else True)]
        if len(sel) < 8:
            return None
        base = [[r["A0"], r["D0"], r["B0"], r["res0"]] for r in sel]
        full = [[r["A0"], r["D0"], r["B0"], r["res0"], r["M0"]] for r in sel]
        y = [r["intact"][target_key] for r in sel]
        r2b = r2(base, y)
        r2f = r2(full, y)
        return {"n": len(sel), "r2_base": r2b, "r2_full": r2f, "delta_r2": r2f - r2b}

    obs = {
        "predict_resource": incremental("resource"),
        "predict_A": incremental("A"),
        "predict_D": incremental("D"),
        "predict_reward": incremental("sum_reward"),
        "predict_reward_Mpos_only": incremental("sum_reward", restrict_positive=True),
    }

    out = {
        "config": {
            "grid": [W, H], "max_steps": MAX_STEPS, "snap_every": SNAP_EVERY,
            "h_steps": H_STEPS, "dt_seconds": DT_SECONDS, "random_seeds": RANDOM_SEEDS,
            "n_samples": len(samples), "run_plan": [list(r) for r in RUN_PLAN],
        },
        "global_causal_effects": glob,
        "m_binned_causal_effects": binned,
        "observational_incremental_r2": obs,
        "samples": samples,
    }

    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "phase7_stageQ2a_informativeness.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2)

    print("=" * 96)
    print("PHASE 7 STAGE Q2a — is M causally informative about what the agent values?")
    print(f"n_samples = {len(samples)}  (probe horizons = {H_STEPS} epochs, identical HARVEST actions)")
    print("=" * 96)
    print("\n[global paired causal effect: intact - m_ablation]")
    for key in ("resource", "A", "D", "M", "sum_reward"):
        s = glob[f"intact_minus_abl__{key}"]
        print(f"  d{key:<12} mean={s['mean']:+.6e}  std={s['std']:.3e}  min={s['min']:+.3e} max={s['max']:+.3e}")
    print("\n[global paired specificity control: intact - sham]")
    for key in ("resource", "A", "D", "sum_reward"):
        s = glob[f"intact_minus_sham__{key}"]
        print(f"  d{key:<12} mean={s['mean']:+.6e}  std={s['std']:.3e}")
    print("\n[M-binned causal effect on reward]")
    for key, v in binned.items():
        if v.get("n", 0):
            print(f"  M0 {key:>16}  n={v['n']:>4}  meanM={v['mean_M0']:.3e}  "
                  f"dA={v['dA_intact_abl']:+.3e}  dD={v['dD_intact_abl']:+.3e}  "
                  f"dR(abl)={v['dR_intact_abl']:+.3e}  dR(sham)={v['dR_intact_sham']:+.3e}")
    print("\n[observational incremental R^2 of M beyond A,D,B,resource]")
    for k, v in obs.items():
        if v:
            print(f"  {k:<26} n={v['n']:>4}  R2_base={v['r2_base']:.4f}  R2_full={v['r2_full']:.4f}  dR2={v['delta_r2']:+.5f}")
    print(f"\nrecovery-gate fired steps: intact={glob['recovery_fired_intact']}  ablated={glob['recovery_fired_abl']}")
    print(f"\nWrote {path}")


if __name__ == "__main__":
    main()
