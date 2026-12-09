"""
stage1b_farmer_seeker.py  --  READ-ONLY Stage 1b: does the spatial arrangement of a
functioning memory field provide exploitable NAVIGATION information under matched
physical state?

Design (per user controls):
  FARMER PHASE (built ONCE per pair, then replayed identically into every condition):
    * agent 0 follows a fixed predetermined harvesting path (a fixed plus-shaped patch),
      dwelling a fixed number of steps per patch cell, then resting for a fixed cooldown.
    * agent 1 does NOT harvest (it Rests for the whole farmer phase).
    * The resulting substrate grid + resource array is SNAPSHOTTED. The snapshot is
      restored (deep-copied) into each condition env, so the PHYSICAL field is byte-
      identical across true / sham / obs-blind before the seeker phase.

  SEEKER PHASE (agent 1 only; agent 0 now Rests and cannot be harvested, so the
  physical field evolves independently of the seeker's choices and stays identical):
    * true      : seeker reads the genuine local A,M field (FaithfulMARLEnv, full obs).
    * sham      : seeker reads a per-episode marginal-preserving JOINT cell permutation
                  of the five substrate fields (ShamMARLEnv). Physics unchanged.
    * obs-blind : seeker ignores observations entirely (negative control), same RNG stream.
    * Identical: start position, decision rule, fallback RNG seed, task params, reward,
      substrate dynamics. Only the *presented arrangement* differs (true vs sham); the
      blind arm differs only by ignoring observations.

  SEEKER RULE (shared implementation):
    - REST if locally eligible and economically worth it: A<0.01 and M>0.333
      (0.3*M > 0.1 with the unchanged reward coefficients).
    - else move up the local observed M gradient (self + 4 neighbours).
    - else defer to a fixed per-run RNG fallback move (same stream in all conditions).
    The seeker NEVER harvests, so it cannot perturb the field.

  PRIMARY OUTCOMES: recovery eligibility encountered, recovery captured.
  SECONDARY: distance-to-patch / time-to-reach (navigation), total return, trajectory.
  Runs (not timesteps) are the unit; paired true/sham and true/blind; all runs reported.

Boundaries: substrate equations, memory thresholds, reward coefficients, frozen files
untouched. No PPO, no coefficient fitting, no Git ops. Scripted policy only.
Wall-clock bounded.

Env vars:
  STAGE1B_PROBE=1        -> only build one patch and print navigability diagnostics
  STAGE1B_PAIRS=8        -> number of independent pairs
  STAGE1B_DEADLINE_S=540 -> wall-clock cap
"""
import os

os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import json
import sys
import time

import numpy as np
import torch

RES = "/home/lenovo/Git/new_world/simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION"
BUNDLE = os.path.join(RES, "UTD_STAGE_C_CALIBRATION")
for p in (os.path.join(BUNDLE, "scripts"),
          os.path.join(BUNDLE, "scripts", "MARL_LEARNING"),
          os.path.join(RES, "accelerated_backend")):
    if p not in sys.path:
        sys.path.insert(0, p)

from stagec_backend import activate, limit_threads  # noqa: E402
from faithful_marl_env import (  # noqa: E402
    FaithfulMARLEnv, HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
)
from stagec_env import ShamMARLEnv  # noqa: E402

# ---------------------------------------------------------------- Stage 0 regime
GRID = (32, 32)
N_AGENTS = 2
IMPULSE = 0.12
YIELD = 0.1
REGEN = 0.02
MAX_STEPS = 4000          # headroom; phases set their own effective lengths

# recovery gates (read from env semantics; NOT changed here)
A_LOW = 0.01
M_REC = 0.1               # env recovery gate
ECON_M = 0.333            # 0.3*M > 0.1  -> economically rational to rest
# (seeker forgoes no harvest income, so this gate is conservative; documented)

# farmer phase
FARM_DWELL = 140          # steps dwelling on each patch cell
COOLDOWN = 160            # resting steps after building the patch
# seeker phase
SEEKER_STEPS = 900

# obs block order: self, N=(0,-1), S=(0,1), W=(-1,0), E=(1,0)
NEIGH = [(1, 0, -1, MOVE_N), (2, 0, 1, MOVE_S), (3, -1, 0, MOVE_W), (4, 1, 0, MOVE_E)]
MOVE_ACTIONS = [MOVE_N, MOVE_S, MOVE_E, MOVE_W]

DEADLINE_S = float(os.environ.get("STAGE1B_DEADLINE_S", "540"))
PROBE_ONLY = os.environ.get("STAGE1B_PROBE", "0") == "1"

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stage1b_farmer_seeker.json")


# ---------------------------------------------------------------- env helpers
def make_env(kind, seed, sham_seed=None, max_steps=MAX_STEPS):
    common = dict(grid_size=GRID, n_agents=N_AGENTS, max_steps=max_steps,
                  impulse_magnitude=IMPULSE, resource_regen_rate=REGEN,
                  harvest_yield=YIELD)
    if kind == "sham":
        return ShamMARLEnv(sham_seed=sham_seed, obs_mode="full", seed=seed, **common)
    return FaithfulMARLEnv(obs_mode="full", seed=seed, **common)


def snapshot(env):
    return {
        "states": {pos: st.copy() for pos, st in env.grid.states.items()},
        "resource": env.resource.copy(),
    }


def restore(env, snap, positions):
    # AccelGrid keeps the authoritative state in `_src`; `grid.states` is only a mirror
    # that is overwritten on the next integrate. Restore through the real state store.
    GridCls = type(env.grid)
    if hasattr(GridCls, "from_states"):
        env.grid = GridCls.from_states(
            env.grid.coords, env.grid.p,
            {pos: st.copy() for pos, st in snap["states"].items()})
    else:
        for pos, st in snap["states"].items():
            env.grid.states[pos] = st.copy()
    env.resource = snap["resource"].copy()
    env.pos = [tuple(p) for p in positions]
    env.t = 0
    env.last_records = []
    return env._obs_all()


def states_equal(a, b):
    if set(a.keys()) != set(b.keys()):
        return False
    for pos in a:
        sa, sb = a[pos], b[pos]
        for f in ("activation", "memory", "transport", "fieldDepth", "baseline",
                  "externalInput", "structuralResistance", "memoryTimerSeconds",
                  "stabilityTimerSeconds", "burstEwma", "activationExposure",
                  "flowExposure", "extentE"):
            if getattr(sa, f) != getattr(sb, f):
                return False
    return True


# ---------------------------------------------------------------- farmer phase
def build_patch(center):
    """Predetermined plus-shaped harvest path, then cooldown. Returns (snapshot, patch_cells)."""
    cx, cy = center
    patch = [(cx, cy), (cx, cy - 1), (cx, cy + 1), (cx - 1, cy), (cx + 1, cy)]
    patch = [c for c in patch if 0 <= c[0] < GRID[0] and 0 <= c[1] < GRID[1]]

    env = make_env("true", seed=0, max_steps=MAX_STEPS)
    env.pos = [patch[0], (0, 0)]
    env.t = 0
    env._obs_all()

    for cell in patch:
        env.pos[0] = cell
        for _ in range(FARM_DWELL):
            env.step([HARVEST, REST])
    # cooldown: activation decays, memory persists
    for _ in range(COOLDOWN):
        env.step([REST, REST])

    return snapshot(env), patch


def patch_field(snap):
    h, w = GRID[1], GRID[0]
    A = np.zeros((h, w)); M = np.zeros((h, w))
    for (x, y), st in snap["states"].items():
        A[y, x] = st.activation
        M[y, x] = st.memory
    return A, M


def navigability(snap, patch):
    A, M = patch_field(snap)
    print("\n=== PATCH NAVIGABILITY ===")
    print(f"peak M={M.max():.4f}  peak A={A.max():.4f}")
    for r in range(6):
        row = []
        for c in range(-2, 3):
            x, y = patch[0][0] + c, patch[0][1] + r
            if 0 <= x < GRID[0] and 0 <= y < GRID[1]:
                row.append(f"M={M[y,x]:.3f}/A={A[y,x]:.3f}")
        if row:
            print(f"  y=+{r}: " + "  ".join(row))
    # detectability: distance at which local M still exceeds thresholds
    elig = ((A < A_LOW) & (M > M_REC)).sum()
    econ = ((A < A_LOW) & (M > ECON_M)).sum()
    print(f"recovery-eligible cells (A<{A_LOW} & M>{M_REC}): {elig}")
    print(f"economically-eligible cells (A<{A_LOW} & M>{ECON_M}): {econ}")
    # radial profile of M from patch center
    cx, cy = patch[0]
    for dist in range(0, 8):
        vals = []
        for (x, y) in snap["states"]:
            if max(abs(x - cx), abs(y - cy)) == dist:
                vals.append(M[y, x])
        if vals:
            print(f"  ring(cheb)={dist}: max M={max(vals):.4f}")
    print()
    return {"peakM": float(M.max()), "peakA": float(A.max()),
            "eligible_cells": int(elig), "econ_cells": int(econ)}


# ---------------------------------------------------------------- seeker
def seeker_decision(obs, w, h):
    """Return an action, or None to defer to the RNG fallback move."""
    blocks = obs[:30].reshape(5, 6)
    A = blocks[:, 0]
    M = blocks[:, 1]
    # collect when locally eligible and economically worth resting
    if A[0] < A_LOW and M[0] > ECON_M:
        return REST
    # sitting on meaningful memory that is not yet cooled: rest to let A fall
    if M[0] > 0.15 and A[0] >= A_LOW:
        return REST
    # climb the local observed M gradient
    x = int(round(float(obs[30]) * (w - 1)))
    y = int(round(float(obs[31]) * (h - 1)))
    best_m = float(M[0])
    best_act = None
    for bidx, dx, dy, act in NEIGH:
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            if float(M[bidx]) > best_m + 1e-6:
                best_m = float(M[bidx])
                best_act = act
    return best_act  # None -> caller uses fallback


def run_seeker(kind, snap, start, seed, blind=False, sham_seed=None):
    env = make_env(kind if not blind else "true", seed=seed, sham_seed=sham_seed,
                   max_steps=MAX_STEPS)
    obs = restore(env, snap, positions=[start, start])
    env.pos = [start, start]

    rng = np.random.default_rng([seed, 7788])
    w, h = env.w, env.h

    rec_reward = 0.0
    rec_elig_steps = 0
    econ_steps = 0
    total_return = 0.0
    harvest_morans_proxy = None
    harvest_hist = np.zeros((h, w))
    rest_n = move_n = 0
    traj = []
    min_dist = float("inf")
    steps_to_reach = None
    reached = False

    for t in range(SEEKER_STEPS):
        fb = MOVE_ACTIONS[int(rng.integers(0, 4))]  # drawn every step to keep streams aligned
        if blind:
            act = fb
        else:
            act = seeker_decision(obs[1], w, h)
            if act is None:
                act = fb
        acts = [REST, act]  # agent 0 rests; only the seeker acts
        obs, rews, dones, _ = env.step(acts)

        sx, sy = env.pos[1]
        traj.append([int(sx), int(sy)])
        d = min(float(np.hypot(sx - px, sy - py)) for (px, py) in start_patch_global)
        if d < min_dist:
            min_dist = d
        if (not reached) and d == 0.0:
            reached = True
            steps_to_reach = t + 1

        for rec in env.last_records:
            total_return += float(rec["total"])
            if rec["agent"] == 1:
                rec_reward += float(rec["recovery"])
                if rec["recovery_eligible"]:
                    rec_elig_steps += 1
                if rec["A_here"] < A_LOW and rec["M_here"] > ECON_M:
                    econ_steps += 1
        if act == REST:
            rest_n += 1
        elif act != HARVEST:
            move_n += 1
        if dones[0]:
            break

    n = max(1, t + 1)
    return {
        "kind": "blind" if blind else kind,
        "seed": seed,
        "sham_seed": None if blind or kind != "sham" else sham_seed,
        "start": list(map(int, start)),
        "steps": n,
        "recovery_reward": rec_reward,
        "recovery_eligible_steps": rec_elig_steps,
        "econ_eligible_steps": econ_steps,
        "total_return": total_return,
        "reached_patch": bool(reached),
        "steps_to_reach": steps_to_reach,
        "min_distance": float(min_dist),
        "frac_rest": rest_n / n,
        "frac_move": move_n / n,
        "final_pos": [int(env.pos[1][0]), int(env.pos[1][1])],
        "trajectory": traj,
        "final_states": snapshot(env)["states"],
        "final_resource": env.resource.copy(),
    }


# ---------------------------------------------------------------- stats
def signflip_p(d, one_sided_up=True):
    d = np.asarray(d, dtype=np.float64)
    if len(d) == 0:
        return float("nan")
    obs = d.mean()
    n = len(d)
    stats = []
    for mask in range(1 << n):
        signs = np.array([1.0 if (mask >> i) & 1 else -1.0 for i in range(n)])
        stats.append((signs * d).mean())
    stats = np.asarray(stats)
    if one_sided_up:
        return float((stats >= obs - 1e-12).mean())
    return float((np.abs(stats) >= abs(obs) - 1e-12).mean())


def paired_stats(deltas):
    d = np.asarray(deltas, dtype=np.float64)
    if len(d) == 0:
        return None
    sd = float(d.std(ddof=1)) if len(d) > 1 else 0.0
    return {
        "mean_delta": float(d.mean()),
        "sd_delta": sd,
        "n_pos": int((d > 0).sum()),
        "n": int(len(d)),
        "cohen_dz": float(d.mean() / sd) if sd > 0 else float("nan"),
        "signflip_p_one_sided_up": signflip_p(d, True),
    }


# ---------------------------------------------------------------- layouts
start_patch_global = []  # set per pair (used inside run_seeker for distance)


def make_pair_specs(k):
    rng = np.random.default_rng(20260202)
    centers = [(x, y) for x in (10, 16, 22) for y in (10, 16, 22)]
    specs = []
    for _ in range(k):
        idx = int(rng.integers(len(centers)))
        center = centers[idx]
        # start at a far corner region relative to patch center (fixed, same both conds)
        sx = 2 if center[0] >= 16 else GRID[0] - 3
        sy = 2 if center[1] >= 16 else GRID[1] - 3
        start = (sx, sy)
        specs.append({"center": center, "start": start})
    return specs


# ---------------------------------------------------------------- main
def main():
    global start_patch_global
    t0 = time.time()
    activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)

    if PROBE_ONLY:
        snap, patch = build_patch((16, 16))
        nav = navigability(snap, patch)
        print(f"[probe] wall={time.time()-t0:.1f}s")
        with open(os.path.join(HERE, "stage1b_probe.json"), "w") as f:
            json.dump({"nav": nav, "patch": patch}, f, indent=2)
        return

    K = int(os.environ.get("STAGE1B_PAIRS", "8"))
    specs = make_pair_specs(K)

    pairs = []
    skipped = 0
    for k, spec in enumerate(specs):
        if time.time() - t0 > DEADLINE_S:
            skipped += 1
            continue
        center, start = spec["center"], spec["start"]
        snap, patch = build_patch(center)
        start_patch_global = patch
        nav = navigability(snap, patch) if k == 0 else None

        # matched-state control: restore into true + sham and assert byte-identical physics
        e_t = make_env("true", seed=k, max_steps=MAX_STEPS)
        restore(e_t, snap, [start, start])
        e_s = make_env("sham", seed=k, sham_seed=90000 + k, max_steps=MAX_STEPS)
        restore(e_s, snap, [start, start])
        matched = states_equal(snap["states"], e_s.grid.states) and \
            np.array_equal(snap["resource"], e_s.resource)

        true_r = run_seeker("true", snap, start, seed=k)
        if time.time() - t0 > DEADLINE_S:
            skipped += 1
            break
        sham_r = run_seeker("sham", snap, start, seed=k, sham_seed=90000 + k)
        if time.time() - t0 > DEADLINE_S:
            skipped += 1
            break
        blind_r = run_seeker("blind", snap, start, seed=k, blind=True)

        # physics must stay identical across conditions (seeker never harvests)
        phys_true_vs_sham = states_equal(true_r["final_states"], sham_r["final_states"]) \
            and np.array_equal(true_r["final_resource"], sham_r["final_resource"])
        phys_true_vs_blind = states_equal(true_r["final_states"], blind_r["final_states"]) \
            and np.array_equal(true_r["final_resource"], blind_r["final_resource"])

        for r in (true_r, sham_r, blind_r):
            r.pop("final_states", None)
            r.pop("final_resource", None)
        pairs.append({
            "pair": k, "center": list(center), "start": list(start),
            "patch": [list(c) for c in patch],
            "matched_initial_state": bool(matched),
            "physics_identical_true_vs_sham": bool(phys_true_vs_sham),
            "physics_identical_true_vs_blind": bool(phys_true_vs_blind),
            "true": true_r, "sham": sham_r, "blind": blind_r,
        })

    metrics = ["recovery_reward", "recovery_eligible_steps", "econ_eligible_steps",
               "reached_patch", "steps_to_reach", "min_distance",
               "total_return", "frac_move", "frac_rest"]

    def compute(cond_a, cond_b):
        out = {}
        for m in metrics:
            deltas = []
            for pr in pairs:
                a = pr[cond_a][m]
                b = pr[cond_b][m]
                if a is None or b is None:
                    continue
                deltas.append(float(a) - float(b))
            out[m] = paired_stats(deltas)
        return out

    def reach_rate(cond):
        vals = [pr[cond]["reached_patch"] for pr in pairs]
        return float(np.mean(vals)) if vals else float("nan")

    payload = {
        "config": {"grid": GRID, "n_agents": N_AGENTS, "impulse": IMPULSE,
                   "harvest_yield": YIELD, "regen": REGEN, "A_low": A_LOW,
                   "M_rec": M_REC, "econ_M": ECON_M, "farm_dwell": FARM_DWELL,
                   "cooldown": COOLDOWN, "seeker_steps": SEEKER_STEPS,
                   "pairs": K, "deadline_s": DEADLINE_S,
                   "substrate_equations_frozen": True,
                   "reward_coefficients_frozen": True, "training": False},
        "n_pairs": len(pairs), "skipped_by_deadline": skipped,
        "wall_seconds": round(time.time() - t0, 1),
        "reach_rate": {"true": reach_rate("true"), "sham": reach_rate("sham"),
                       "blind": reach_rate("blind")},
        "paired_true_minus_sham": compute("true", "sham"),
        "paired_true_minus_blind": compute("true", "blind"),
        "pairs": pairs,
    }
    with open(OUT + ".tmp", "w") as f:
        json.dump(payload, f, indent=2)
    os.replace(OUT + ".tmp", OUT)

    # ---- console report ----
    print(f"\n[stage1b] pairs={len(pairs)} skipped={skipped} "
          f"wall={payload['wall_seconds']}s -> {OUT}")
    print(f"matched initial state all pairs: "
          f"{all(pr['matched_initial_state'] for pr in pairs)}")
    print(f"physics identical (true vs sham) all pairs: "
          f"{all(pr['physics_identical_true_vs_sham'] for pr in pairs)}")
    print(f"physics identical (true vs blind) all pairs: "
          f"{all(pr['physics_identical_true_vs_blind'] for pr in pairs)}")
    print(f"\nreach rate: true={payload['reach_rate']['true']:.2f} "
          f"sham={payload['reach_rate']['sham']:.2f} blind={payload['reach_rate']['blind']:.2f}")

    def show(title, stats):
        print(f"\n=== PAIRED {title} (run-level units) ===")
        print(f"{'metric':<28}{'meanΔ':>12}{'sd':>10}{'n_pos':>8}{'dz':>8}{'p_up':>9}")
        for m in metrics:
            s = stats[m]
            if s is None:
                print(f"{m:<28}{'(no non-null pairs)':>12}")
                continue
            print(f"{m:<28}{s['mean_delta']:>12.4f}{s['sd_delta']:>10.4f}"
                  f"{s['n_pos']:>4}/{s['n']:<3}{s['cohen_dz']:>8.2f}"
                  f"{s['signflip_p_one_sided_up']:>9.3f}")

    show("TRUE - SHAM", payload["paired_true_minus_sham"])
    show("TRUE - BLIND", payload["paired_true_minus_blind"])

    print("\n=== CONDITION MEANS ===")
    print(f"{'metric':<28}{'true':>10}{'sham':>10}{'blind':>10}")
    for m in metrics:
        def mean(c):
            v = [pr[c][m] for pr in pairs if pr[c][m] is not None]
            return float(np.mean(v)) if v else float("nan")
        print(f"{m:<28}{mean('true'):>10.3f}{mean('sham'):>10.3f}{mean('blind'):>10.3f}")


if __name__ == "__main__":
    main()
