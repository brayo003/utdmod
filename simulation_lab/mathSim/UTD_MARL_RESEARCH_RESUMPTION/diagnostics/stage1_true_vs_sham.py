"""
stage1_true_vs_sham.py  --  READ-ONLY Stage 1: does spatial arrangement of the
functioning memory field provide an exploitable advantage beyond access to the
same field values?

Design (per review):
  * ONE policy implementation, used in BOTH conditions. Only the observation the
    policy reads differs:
        - true : actual spatial substrate observations (FaithfulMARLEnv, obs_mode=full)
        - sham : the SAME fields read through a per-episode marginal-preserving
                 JOINT cell permutation (ShamMARLEnv). Values/marginals and
                 cross-field relationships are preserved; the cell<->value
                 correspondence is destroyed.
  * Identical: initial substrate state, resource distribution, agent positions,
    task parameters, policy logic, no policy randomness, substrate dynamics and
    reward calculation. Only the presented arrangement changes.
  * Obs-blind CONTROL (fixed form-then-rest schedule) run under BOTH envs: because
    actions are identical, dynamics/reward must be byte-identical, proving the
    sham does not alter the environment.
  * Paired true/sham runs across layouts + sham permutations. Runs (not timesteps)
    are the experimental unit.
  * Regime: impulse=0.12, harvest_yield=0.1, regen=0.02 (Stage 0). No substrate or
    reward coefficient change. No PPO. Wall-clock bounded.

Usage: python stage1_true_vs_sham.py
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
    FaithfulMARLEnv, HARVEST, REST, MOVE_DELTA,
)
from stagec_env import ShamMARLEnv, GRID as STAGEC_GRID, morans_i  # noqa: E402

# ---------------------------------------------------------------- Stage 0 regime
GRID = (32, 32)
N_AGENTS = 2
MAX_STEPS = 500
IMPULSE = 0.12
YIELD = 0.1
REGEN = 0.02
DEADLINE_S = float(os.environ.get("STAGE1_DEADLINE_S", "540"))

# recovery gates (read from env semantics, NOT changed here)
A_LOW = 0.01
M_REC = 0.1
DISENGAGE_M = 0.12     # rest once observed self-memory exceeds this (builds above the 0.1 gate)
SEEK_M = 0.15          # move toward a neighbour only if it shows strong memory
SEEK_SELF_MAX = 0.05   # ...and only if self memory is still low

# neighbour block index (1..4 in obs) -> (dx, dy, move action)
# obs block order from _obs_single: self, (0,-1), (0,1), (-1,0), (1,0)
NEIGH = [(1, 0, -1, 2), (2, 0, 1, 3), (3, -1, 0, 5), (4, 1, 0, 4)]

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "stage1_true_vs_sham.json")


def make_env(kind, layout_seed, perm_seed):
    common = dict(grid_size=GRID, n_agents=N_AGENTS, max_steps=MAX_STEPS,
                  impulse_magnitude=IMPULSE, resource_regen_rate=REGEN,
                  harvest_yield=YIELD)
    if kind == "true":
        return FaithfulMARLEnv(obs_mode="full", seed=layout_seed, **common)
    return ShamMARLEnv(sham_seed=perm_seed, seed=layout_seed, **common)


def set_positions(env, positions):
    env.pos = [tuple(p) for p in positions]
    env.t = 0
    return env._obs_all()


# ---------------------------------------------------------------- the ONE policy
def policy(obs, w, h):
    blocks = obs[:30].reshape(5, 6)
    A = blocks[:, 0]
    M = blocks[:, 1]
    # 1) collect recovery if currently eligible at the (observed) self cell
    if A[0] < A_LOW and M[0] > M_REC:
        return REST
    # 2) disengage so activation can fall, once enough memory is observed at self
    if M[0] > DISENGAGE_M:
        return REST
    # 3) if self has little memory but a neighbour shows strong memory, seek it
    if M[0] < SEEK_SELF_MAX:
        x = int(round(float(obs[30]) * (w - 1)))
        y = int(round(float(obs[31]) * (h - 1)))
        best_m, best_a = -1.0, None
        for bidx, dx, dy, act in NEIGH:
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h:
                if M[bidx] > best_m:
                    best_m, best_a = M[bidx], act
        if best_a is not None and best_m > SEEK_M:
            return best_a
    # 4) otherwise build memory where we stand
    return HARVEST


def policy_oblivious(env, t):
    """Fixed form-then-rest schedule; ignores observations entirely."""
    return HARVEST if t < 120 else REST


# ---------------------------------------------------------------- one rollout
def run_rollout(kind, positions, layout_seed, perm_seed, oblivious=False):
    env = make_env(kind, layout_seed, perm_seed)
    obs = set_positions(env, positions)
    h, w = env.h, env.w

    harvest_hist = np.zeros((h, w), dtype=np.float64)
    action_counts = np.zeros(6, dtype=np.float64)
    recovery = 0.0
    total_return = 0.0
    yield_sum = 0.0
    rec_elig = 0
    harv_M_sum = 0.0
    harv_n = 0
    rest_n = 0
    move_n = 0
    per_agent_return = [0.0] * N_AGENTS
    per_agent_recovery = [0.0] * N_AGENTS
    final_maxM = 0.0
    obs_M_max = 0.0
    n_agent_steps = 0

    for t in range(MAX_STEPS):
        if oblivious:
            acts = [policy_oblivious(env, t) for _ in range(N_AGENTS)]
        else:
            acts = [policy(obs[i], w, h) for i in range(N_AGENTS)]
        obs, rews, dones, _ = env.step(acts)

        for i in range(N_AGENTS):
            action_counts[acts[i]] += 1.0
            if acts[i] == HARVEST:
                x, y = env.pos[i]
                harvest_hist[y, x] += 1.0
            if acts[i] == REST:
                rest_n += 1
            elif acts[i] != HARVEST:
                move_n += 1
        for rec in env.last_records:
            recovery += float(rec["recovery"])
            total_return += float(rec["total"])
            yield_sum += float(rec["yield"])
            per_agent_return[rec["agent"]] += float(rec["total"])
            per_agent_recovery[rec["agent"]] += float(rec["recovery"])
            if rec["recovery_eligible"]:
                rec_elig += 1
            if rec["action"] == HARVEST:
                harv_n += 1
                harv_M_sum += float(rec["M_here"])
            obs_M_max = max(obs_M_max, float(rec["M_here"]),
                            float(np.max(obs[rec["agent"]][1:30:6])))
            n_agent_steps += 1
        final_maxM = max(st.memory for st in env.grid.states.values())
        if dones[0]:
            break

    n = max(1, n_agent_steps)
    ent, hhi, nsites = _entropy_hhi(harvest_hist)
    return {
        "kind": kind, "oblivious": oblivious,
        "positions": [list(map(int, p)) for p in positions],
        "perm_seed": perm_seed if kind == "sham" else None,
        "steps": env.t,
        "total_return": total_return,
        "recovery_reward": recovery,
        "recovery_share_of_return": (recovery / total_return if total_return else 0.0),
        "recovery_eligible_agentsteps": rec_elig,
        "recovery_eligible_frac": rec_elig / n,
        "mean_M_at_harvest": (harv_M_sum / harv_n) if harv_n else 0.0,
        "final_maxM": final_maxM,
        "obs_M_max": obs_M_max,
        "harvest_morans_I": float(morans_i(harvest_hist)),
        "harvest_site_hhi": hhi,
        "harvest_site_entropy": ent,
        "harvest_sites_occupied": nsites,
        "frac_harvest": action_counts[HARVEST] / n,
        "frac_rest": action_counts[REST] / n,
        "frac_move": move_n / n,
        "per_agent_return": per_agent_return,
        "per_agent_recovery": per_agent_recovery,
    }


def _entropy_hhi(hist):
    flat = hist.ravel()
    tot = flat.sum()
    if tot <= 0:
        return float("nan"), float("nan"), 0
    p = flat / tot
    nz = p[p > 0]
    ent = float(-(nz * np.log(nz)).sum())
    return ent, float((p * p).sum()), int((flat > 0).sum())


# ---------------------------------------------------------------- stats
def signflip_p(d, one_sided_up=True):
    d = np.asarray(d, dtype=np.float64)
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
    sd = float(d.std(ddof=1)) if len(d) > 1 else 0.0
    return {
        "mean_delta": float(d.mean()),
        "sd_delta": sd,
        "n_pos": int((d > 0).sum()),
        "n": int(len(d)),
        "cohen_dz": float(d.mean() / sd) if sd > 0 else float("nan"),
        "signflip_p_one_sided_up": signflip_p(d, True),
        "signflip_p_two_sided": signflip_p(d, False),
    }


# ---------------------------------------------------------------- main
def make_layouts(k):
    coarse = [(x, y) for x in (5, 12, 19, 26) for y in (5, 12, 19, 26)]
    rng = np.random.default_rng(20260101)
    out = []
    for _ in range(k):
        idx = rng.choice(len(coarse), size=2, replace=False)
        out.append((coarse[idx[0]], coarse[idx[1]]))
    return out


def main():
    t0 = time.time()
    activate("accelerated")
    limit_threads(1)
    torch.set_num_threads(1)

    K = int(os.environ.get("STAGE1_K", "8"))
    PERMS = int(os.environ.get("STAGE1_PERMS", "2"))
    layouts = make_layouts(K)

    # ---- control: obs-blind schedule must be identical true vs sham ----
    print("[control] obs-blind form-then-rest under true vs sham env ...", flush=True)
    ctrl = {}
    for kind in ("true", "sham"):
        ctrl[kind] = run_rollout(kind, layouts[0], 0, 7100, oblivious=True)
    ctrl_delta = {
        "total_return_delta": ctrl["true"]["total_return"] - ctrl["sham"]["total_return"],
        "recovery_delta": ctrl["true"]["recovery_reward"] - ctrl["sham"]["recovery_reward"],
        "identical": (abs(ctrl["true"]["total_return"] - ctrl["sham"]["total_return"]) < 1e-12
                      and abs(ctrl["true"]["recovery_reward"]
                              - ctrl["sham"]["recovery_reward"]) < 1e-12),
    }
    print(f"  control identical (dynamics/reward unaffected by sham): "
          f"{ctrl_delta['identical']}  (return Δ={ctrl_delta['total_return_delta']:.3e}, "
          f"recovery Δ={ctrl_delta['recovery_delta']:.3e})", flush=True)

    # ---- paired true/sham runs ----
    pairs = []
    skipped = 0
    for k, layout in enumerate(layouts):
        if time.time() - t0 > DEADLINE_S:
            skipped += 1
            continue
        true_r = run_rollout("true", layout, k, None)
        for pj in range(PERMS):
            if time.time() - t0 > DEADLINE_S:
                skipped += 1
                continue
            sham_r = run_rollout("sham", layout, k, 50000 + k * 17 + pj)
            pairs.append({"layout": k, "perm": pj, "true": true_r, "sham": sham_r})

    metrics = ["total_return", "recovery_reward", "recovery_share_of_return",
               "recovery_eligible_agentsteps", "recovery_eligible_frac",
               "mean_M_at_harvest", "final_maxM", "obs_M_max",
               "harvest_morans_I", "harvest_site_hhi", "harvest_site_entropy",
               "frac_harvest", "frac_rest", "frac_move"]
    stats = {}
    for m in metrics:
        deltas = []
        for pr in pairs:
            tv = pr["true"][m]
            sv = pr["sham"][m]
            if m == "harvest_morans_I" and (np.isnan(tv) or np.isnan(sv)):
                continue
            deltas.append(tv - sv)
        stats[m] = paired_stats(deltas) if deltas else None

    payload = {
        "config": {"grid": GRID, "n_agents": N_AGENTS, "max_steps": MAX_STEPS,
                   "impulse": IMPULSE, "harvest_yield": YIELD, "regen": REGEN,
                   "A_low": A_LOW, "M_rec": M_REC, "disengage_M": DISENGAGE_M,
                   "seek_M": SEEK_M, "K_layouts": K, "perms_per_layout": PERMS,
                   "deadline_s": DEADLINE_S, "substrate_equations_frozen": True,
                   "reward_coefficients_frozen": True, "training": False},
        "control_oblivious": {"true": ctrl["true"], "sham": ctrl["sham"],
                              "delta": ctrl_delta},
        "n_pairs": len(pairs), "skipped_by_deadline": skipped,
        "wall_seconds": round(time.time() - t0, 1),
        "paired_stats_true_minus_sham": stats,
        "pairs": pairs,
    }
    with open(OUT + ".tmp", "w") as f:
        json.dump(payload, f, indent=2)
    os.replace(OUT + ".tmp", OUT)

    # ---- console ----
    print("\n=== PAIRED TRUE - SHAM (run-level units) ===")
    print(f"{'metric':<34}{'meanΔ':>12}{'sd':>10}{'n_pos':>7}{'dz':>8}{'p_up':>9}")
    for m in metrics:
        s = stats[m]
        if s is None:
            print(f"{m:<34}{'(all nan)':>12}")
            continue
        print(f"{m:<34}{s['mean_delta']:>12.4f}{s['sd_delta']:>10.4f}"
              f"{s['n_pos']:>4}/{s['n']:<2}{s['cohen_dz']:>8.2f}"
              f"{s['signflip_p_one_sided_up']:>9.3f}")

    # per-condition means
    print("\n=== CONDITION MEANS ===")
    print(f"{'metric':<34}{'true':>12}{'sham':>12}")
    for m in metrics:
        tv = [pr["true"][m] for pr in pairs if not (m == "harvest_morans_I"
                                                    and np.isnan(pr["true"][m]))]
        sv = [pr["sham"][m] for pr in pairs if not (m == "harvest_morans_I"
                                                    and np.isnan(pr["sham"][m]))]
        print(f"{m:<34}{np.nanmean(tv):>12.4f}{np.nanmean(sv):>12.4f}")

    print(f"\n[stage1] pairs={len(pairs)} skipped={skipped} "
          f"wall={payload['wall_seconds']}s -> {OUT}")


if __name__ == "__main__":
    main()
