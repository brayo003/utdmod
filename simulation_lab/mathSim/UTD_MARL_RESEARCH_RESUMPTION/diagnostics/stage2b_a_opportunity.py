"""
stage2b_a_opportunity.py  --  Stage 2b-A: Opportunity calibration (READ-ONLY).

Pre-registration: STAGE2B_A_PREREGISTRATION.md  (criteria fixed before execution).

Question: can a seeker REACH the existing farmer-generated memory patch (plus-shape
centred at (16,16)) within a range of starting distances and horizons, under three
policies -- random, observation-blind serpentine, and the Stage 1b scripted policy?

Because the seeker never harvests and the farmer only rests (blocking the patch centre),
the substrate field evolves independently of the seeker's actions. The field time series
is therefore precomputed ONCE with zero impulse; every policy is then evaluated exactly
from lookups. A real-env equivalence check validates the lookup model for one scripted run.

Boundaries: frozen equations/env/reward untouched; no training; no Git; wall <= 600 s.
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import json
import math
import sys
import time

import numpy as np
import torch

RES = "/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION"
BUNDLE = os.path.join(RES, "UTD_STAGE_C_CALIBRATION")
for _p in (os.path.join(BUNDLE, "scripts"),
           os.path.join(BUNDLE, "scripts", "MARL_LEARNING"),
           os.path.join(RES, "accelerated_backend")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from stagec_backend import activate, limit_threads  # noqa: E402
from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
)
from accelerated_substrate import AccelGrid, F_ACT, F_MEM  # noqa: E402

# ---------------------------------------------------------------- fixed config
GRID = (32, 32)
W, H = GRID
N_AGENTS = 2
IMPULSE = 0.12
YIELD = 0.1
REGEN = 0.02
FARM_DWELL = 140
COOLDOWN = 160
CENTER = (16, 16)

A_LOW = 0.01
M_REC = 0.1
ECON_M = 0.333

HMAX = 800
DISTANCES = [4, 6, 8, 10, 14]
HORIZONS = [300, 500, 800]

RANDOM_REPS = 10
SCRIPTED_REPS = 10
BLIND_REPS = 1

# criteria (frozen)
C1_SCRIPTED = 0.90
C2_RANDOM = 0.50
C3_BLIND = 0.50

MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}
MOVE_ACTIONS = [MOVE_N, MOVE_S, MOVE_E, MOVE_W]
NEIGH = [(0, -1, MOVE_N), (0, 1, MOVE_S), (-1, 0, MOVE_W), (1, 0, MOVE_E)]
FARMER = CENTER

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stage2b_a_opportunity.json")
DEADLINE_S = float(os.environ.get("STAGE2B_A_DEADLINE_S", "580"))


# ---------------------------------------------------------------- env helpers
def make_env(seed=0, max_steps=HMAX + 50):
    return FaithfulMARLEnv(grid_size=GRID, n_agents=N_AGENTS, max_steps=max_steps,
                           impulse_magnitude=IMPULSE, resource_regen_rate=REGEN,
                           harvest_yield=YIELD, obs_mode="full", seed=seed)


def build_snapshot(seed=0):
    """Identical farmer phase to Stage 1b / Stage 2a: plus-shaped patch at (16,16)."""
    cx, cy = CENTER
    patch = [(cx, cy), (cx, cy - 1), (cx, cy + 1), (cx - 1, cy), (cx + 1, cy)]
    patch = [c for c in patch if 0 <= c[0] < W and 0 <= c[1] < H]
    env = make_env(seed=seed, max_steps=4000)
    env.pos = [patch[0], (0, 0)]
    env.t = 0
    env._obs_all()
    for cell in patch:
        env.pos[0] = cell
        for _ in range(FARM_DWELL):
            env.step([HARVEST, REST])
    for _ in range(COOLDOWN):
        env.step([REST, REST])
    snap = {"states": {p: st.copy() for p, st in env.grid.states.items()},
            "resource": env.resource.copy()}
    return snap, patch


def restore(env, snap, positions):
    env.reset()
    env.grid = AccelGrid.from_states(
        env.grid.coords, env.grid.p,
        {p: st.copy() for p, st in snap["states"].items()})
    env.resource = snap["resource"].copy()
    env.pos = [tuple(p) for p in positions]
    env.t = 0
    env.last_records = []
    return env._obs_all()


def field_am(env):
    sm = env.grid.state_matrix()  # (13, W, H) indexed [field, x, y]
    A = np.array(sm[F_ACT].T)     # (H, W) indexed [y, x]
    M = np.array(sm[F_MEM].T)
    return A, M


def precompute_fields(snap):
    """Field is action-independent (no harvest, farmer rests). Record A,M at t=0..HMAX."""
    env = make_env(max_steps=HMAX + 50)
    restore(env, snap, positions=[FARMER, (0, 0)])
    A0, M0 = field_am(env)
    As, Ms = [A0], [M0]
    for _ in range(HMAX):
        env.step([REST, REST])
        A, M = field_am(env)
        As.append(A)
        Ms.append(M)
    return np.stack(As), np.stack(Ms)  # (T+1, H, W)


# ---------------------------------------------------------------- policies
def apply_move(pos, act):
    if act in MOVE_DELTA:
        x, y = pos
        dx, dy = MOVE_DELTA[act]
        nx = max(0, min(W - 1, x + dx))
        ny = max(0, min(H - 1, y + dy))
        if (nx, ny) == FARMER:  # collision with resting farmer -> stay
            return pos
        return (nx, ny)
    return pos  # REST / anything else


def scripted_action_fields(A, M, x, y):
    A0, M0 = float(A[y, x]), float(M[y, x])
    if A0 < A_LOW and M0 > ECON_M:
        return REST
    if M0 > 0.15 and A0 >= A_LOW:
        return REST
    best_m = M0
    best_act = None
    for dx, dy, act in NEIGH:
        nx, ny = x + dx, y + dy
        if 0 <= nx < W and 0 <= ny < H:
            if float(M[ny, nx]) > best_m + 1e-6:
                best_m = float(M[ny, nx])
                best_act = act
    return best_act  # None -> fallback


def scripted_action_obs(obs, w, h):
    """Exact reproduction of Stage 1b seeker_decision (for the equivalence check)."""
    blocks = obs[:30].reshape(5, 6)
    A = blocks[:, 0]
    M = blocks[:, 1]
    if A[0] < A_LOW and M[0] > ECON_M:
        return REST
    if M[0] > 0.15 and A[0] >= A_LOW:
        return REST
    x = int(round(float(obs[30]) * (w - 1)))
    y = int(round(float(obs[31]) * (h - 1)))
    best_m = float(M[0])
    best_act = None
    for bidx, dx, dy, act in [(1, 0, -1, MOVE_N), (2, 0, 1, MOVE_S),
                              (3, -1, 0, MOVE_W), (4, 1, 0, MOVE_E)]:
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            if float(M[bidx]) > best_m + 1e-6:
                best_m = float(M[bidx])
                best_act = act
    return best_act


def blind_next(pos, hdir, vdir):
    x, y = pos
    nx = x + hdir
    if 0 <= nx < W and (nx, y) != FARMER:
        return (nx, y), hdir, vdir
    for vd in (vdir, -vdir):
        ny = y + vd
        if 0 <= ny < H and (x, ny) != FARMER:
            return (x, ny), -hdir, vd
    return pos, hdir, vdir


def simulate(policy, start, fields, arm_cells, rng_seed):
    """Return first-discovery step (1-based) or None, plus trajectory length."""
    As, Ms = fields
    pos = tuple(start)
    hdir, vdir = 1, 1
    rng = np.random.default_rng(rng_seed)
    first = None
    for s in range(HMAX):
        if policy == "random":
            act = [REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W][int(rng.integers(0, 5))]
            pos = apply_move(pos, act)
        elif policy == "blind":
            pos, hdir, vdir = blind_next(pos, hdir, vdir)
        else:  # scripted
            fb = MOVE_ACTIONS[int(rng.integers(0, 4))]
            A = As[s]
            M = Ms[s]
            act = scripted_action_fields(A, M, pos[0], pos[1])
            if act is None:
                act = fb
            pos = apply_move(pos, act)
        if first is None and pos in arm_cells:
            first = s + 1
    return first


def real_scripted_trajectory(snap, start, rng_seed, steps):
    env = make_env(max_steps=steps + 10)
    obs = restore(env, snap, positions=[FARMER, start])
    rng = np.random.default_rng(rng_seed)
    traj = [tuple(start)]
    for _ in range(steps):
        fb = MOVE_ACTIONS[int(rng.integers(0, 4))]
        act = scripted_action_obs(obs[1], env.w, env.h)
        if act is None:
            act = fb
        obs, _, _, _ = env.step([REST, act])
        traj.append(tuple(env.pos[1]))
    return traj


# ---------------------------------------------------------------- starts
def make_starts(center, D):
    dirs = [(0, -1), (1, -1), (1, 0), (1, 1),
            (0, 1), (-1, 1), (-1, 0), (-1, -1)]
    patch = {center, (center[0], center[1] - 1), (center[0], center[1] + 1),
             (center[0] - 1, center[1]), (center[0] + 1, center[1])}
    out = []
    seen = set()
    for dx, dy in dirs:
        n = math.hypot(dx, dy)
        sx = int(round(center[0] + D * dx / n))
        sy = int(round(center[1] + D * dy / n))
        sx = max(0, min(W - 1, sx))
        sy = max(0, min(H - 1, sy))
        p = (sx, sy)
        if p in patch or p in seen:
            continue
        seen.add(p)
        out.append(p)
    return out


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)

    snap, patch = build_snapshot()
    arm_cells = {patch[1], patch[2], patch[3], patch[4]}
    fields = precompute_fields(snap)
    As, Ms = fields
    nav = {
        "peakM": float(Ms[0].max()), "peakA": float(As[0].max()),
        "eligible_cells": int(((As[0] < A_LOW) & (Ms[0] > M_REC)).sum()),
        "econ_cells": int(((As[0] < A_LOW) & (Ms[0] > ECON_M)).sum()),
        "peakM_at_H300": float(Ms[min(300, HMAX)].max()),
        "peakM_at_H800": float(Ms[HMAX].max()),
    }

    # ---- equivalence check: lookup vs real env, one scripted run ----
    v_start = make_starts(CENTER, 8)[0]
    v_seed = [8, 0, 0, 7]
    sim_traj = []
    pos = v_start
    rng = np.random.default_rng(v_seed)
    As_, Ms_ = fields
    sim_traj.append(tuple(pos))
    for s in range(300):
        fb = MOVE_ACTIONS[int(rng.integers(0, 4))]
        act = scripted_action_fields(As_[s], Ms_[s], pos[0], pos[1])
        if act is None:
            act = fb
        pos = apply_move(pos, act)
        sim_traj.append(tuple(pos))
    real_traj = real_scripted_trajectory(snap, v_start, v_seed, 300)
    mismatch = sum(1 for a, b in zip(sim_traj, real_traj) if a != b)
    equivalence = {
        "start": list(v_start), "steps_compared": len(real_traj),
        "position_mismatches": int(mismatch),
        "equivalent": bool(mismatch == 0),
    }

    # ---- sweep ----
    per_config = []
    per_start = []
    for D in DISTANCES:
        starts = make_starts(CENTER, D)
        for si, start in enumerate(starts):
            # random reps
            rand_first = []
            for r in range(RANDOM_REPS):
                rand_first.append(simulate("random", start, fields, arm_cells,
                                           [D, si, r, 1]))
            # blind (deterministic; rep 0)
            blind_first = [simulate("blind", start, fields, arm_cells, [D, si, 0, 2])]
            # scripted reps
            scr_first = []
            for r in range(SCRIPTED_REPS):
                scr_first.append(simulate("scripted", start, fields, arm_cells,
                                          [D, si, r, 3]))
            per_start.append({
                "D": D, "start_index": si, "start": list(start),
                "random_first": rand_first, "blind_first": blind_first,
                "scripted_first": scr_first,
            })

        # aggregate per (D,H,policy)
        ss = [p for p in per_start if p["D"] == D]
        for Hh in HORIZONS:
            row = {"D": D, "H": Hh}
            for pol, key in (("random", "random_first"),
                             ("blind", "blind_first"),
                             ("scripted", "scripted_first")):
                vals = [ft for p in ss for ft in p[key]]
                firsts = [ft for ft in vals if ft is not None and ft <= Hh]
                n = len(vals)
                row[pol] = {
                    "n_runs": n,
                    "n_discovered": len(firsts),
                    "rate": (len(firsts) / n) if n else None,
                    "median_first_step": float(np.median(firsts)) if firsts else None,
                    "mean_first_step": float(np.mean(firsts)) if firsts else None,
                }
            c1 = row["scripted"]["rate"] is not None and row["scripted"]["rate"] >= C1_SCRIPTED
            c2 = row["random"]["rate"] is not None and row["random"]["rate"] >= C2_RANDOM
            c3 = row["blind"]["rate"] is not None and row["blind"]["rate"] >= C3_BLIND
            row["criteria"] = {"C1_scripted": bool(c1), "C2_random": bool(c2),
                               "C3_blind": bool(c3), "valid": bool(c1 and c2 and c3)}
            per_config.append(row)

    # ---- selection: largest D, then smallest H, among valid ----
    valid = [r for r in per_config if r["criteria"]["valid"]]
    selection = None
    if valid:
        maxD = max(r["D"] for r in valid)
        cand = [r for r in valid if r["D"] == maxD]
        minH = min(r["H"] for r in cand)
        sel = [r for r in cand if r["H"] == minH][0]
        selection = {"selected": {"D": sel["D"], "H": sel["H"]},
                     "config": sel, "rule": "largest D, then smallest H"}
    outcome = "OPPORTUNITY-VALID" if valid else "FAILED (no opportunity-valid config)"

    payload = {
        "config": {
            "grid": GRID, "center": list(CENTER), "patch": [list(c) for c in patch],
            "arm_cells": [list(c) for c in sorted(arm_cells)],
            "impulse": IMPULSE, "harvest_yield": YIELD, "regen": REGEN,
            "farm_dwell": FARM_DWELL, "cooldown": COOLDOWN,
            "distances": DISTANCES, "horizons": HORIZONS,
            "random_reps": RANDOM_REPS, "scripted_reps": SCRIPTED_REPS,
            "blind_reps": BLIND_REPS,
            "criteria": {"C1_scripted_ge": C1_SCRIPTED, "C2_random_ge": C2_RANDOM,
                         "C3_blind_ge": C3_BLIND},
            "frozen_equations": True, "training": False, "hyperparameter_tuning": False,
        },
        "wall_seconds": round(time.time() - t0, 1),
        "nav": nav,
        "lookup_equivalence_check": equivalence,
        "per_config": per_config,
        "per_start": per_start,
        "outcome": outcome,
        "selection": selection,
    }
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(payload, f, indent=2)
    os.replace(tmp, OUT)

    # ---- console ----
    print(f"\n[stage2b-a] wall={payload['wall_seconds']}s -> {OUT}")
    print(f"nav peakM={nav['peakM']:.4f} eligible={nav['eligible_cells']} econ={nav['econ_cells']}")
    print(f"lookup equivalence: {equivalence}")
    print(f"\n{'D':>3} {'H':>4} | {'rand':>14} {'blind':>10} {'scripted':>14} | valid")
    for r in per_config:
        def fmt(p):
            return f"{p['rate']:.2f}({p['n_discovered']}/{p['n_runs']})"
        print(f"{r['D']:>3} {r['H']:>4} | {fmt(r['random']):>14} {fmt(r['blind']):>10}"
              f" {fmt(r['scripted']):>14} | {r['criteria']['valid']}")
    print(f"\nOUTCOME: {outcome}")
    if selection:
        print(f"SELECTED: D={selection['selected']['D']} H={selection['selected']['H']}")


if __name__ == "__main__":
    main()
