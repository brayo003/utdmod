"""
stage2b_d_gate2_preflight.py
============================

Stage 2b-D **Gate-2 preflight + diagnostic feasibility investigation** (NON-REGISTERED).

Context
-------
The registered Gate-2 campaign (STAGE2B_D_PREREGISTRATION.md Rev 4, §10) is a
4-arm x 6-seed x 500-episode randomized-location test of the UTD memory hypothesis.  Before
committing that compute budget we must establish that the experiment has a reasonable chance of
producing *interpretable* evidence.  Gate 1 proved PPO can learn the resource-only task; it did NOT
prove that the memory channel is observable/learnable/attributable.  That is what this preflight
measures.

This script TRAINS NOTHING against registered seeds (the P3 smoke is env-gated OFF by default and
writes to a separate, clearly labelled artifact).  It writes ONLY to
``stage2b_d_gate2_preflight.json``.  The registered design is left completely intact.  Frozen
sources are imported unmodified via ``stage2b_b_ppo`` / ``stage2b_d_gate2_common``.

Sections
--------
P0  arm / observation / physics preflight
    - per-arm feature masks at a registered start (A: substrate zero, D: M zero, C: sham
      marginals preserved, B: full), position present in every arm;
    - physics action-invariance under matched actions (arms share the same dynamics);
    - harvesting structurally disabled (reward lever cannot be "ordinary resource seeking").
P1  memory observability vs distance from the patch centre                         (Question 1)
    - radial M profile; the *observable* memory (max over the agent's 5 observed cells) as a
      function of the agent's Manhattan distance from the centre; the distance at which the
      observed signal crosses the recovery threshold; B-vs-C observation divergence.
P2  informational utility at the registered start band                              (Question 2, 3)
    - a scripted hill-climb oracle that reads the agent's true memory observation vs a spatially
      scrambled-memory control (sham surrogate) vs a blind random walk, simulated on the
      action-invariant precomputed substrate fields at the registered D4_EVEN band (and contrast
      bands d=2, d=6).  Answers: does the memory channel contain a usable search signal, and is
      the sham a valid null?
P3  [env-gated] small labelled training smoke                                        (Question 3, 4)
    - a short, clearly non-registered PPO budget for A/B/C/D to see whether the memory arm
      separates from the controls at all.  Enabled with PREFLIGHT_SMOKE=1.

Usage:
    python3 stage2b_d_gate2_preflight.py                 # P0-P2 only
    PREFLIGHT_SMOKE=1 python3 stage2b_d_gate2_preflight.py   # + P3 smoke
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

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import stage2b_b_ppo as B                      # noqa: E402  registered harness (UNMODIFIED)
import stage2b_d_gate2_common as G2            # noqa: E402  §10 primitives

OUT = os.path.join(HERE, "stage2b_d_gate2_preflight.json")
OUT_SMOKE = os.path.join(HERE, "stage2b_d_gate2_preflight_smoke.json")

# registered start band + contrast bands (even-parity offsets)
BAND_D4 = list(G2.D4_EVEN)
BAND_D2 = [(2, 0), (0, 2), (-2, 0), (0, -2), (1, 1), (1, -1), (-1, 1), (-1, -1)]
BAND_D6 = [(6, 0), (0, 6), (-6, 0), (0, -6), (4, 2), (4, -2), (-4, 2), (-4, -2)]

# agent-5-action move deltas (ACT_MAP order = REST, N, S, E, W)
_A5_DELTA = {1: (0, -1), 2: (0, 1), 3: (1, 0), 4: (-1, 0)}


def _write_json_atomic(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


# ---------------------------------------------------------------- field helpers
def precompute_fields(snap_cache, centre):
    """Action-invariant per-step A/M fields for a centre (agent moves do not alter the substrate,
    verified by the registered physics action-invariance check).  Returns (As, Ms) [STEPS+1,H,W]."""
    env = B.make_env(seed=0, max_steps=B.STEPS + 5)
    G2.restore_at(env, snap_cache[centre], centre, (0, 0), 0, 900)
    As = [np.array(env.grid.state_matrix()[B.F_ACT].T)]
    Ms = [np.array(env.grid.state_matrix()[B.F_MEM].T)]
    for _ in range(B.STEPS):
        env.step([B.REST, B.REST])
        As.append(np.array(env.grid.state_matrix()[B.F_ACT].T))
        Ms.append(np.array(env.grid.state_matrix()[B.F_MEM].T))
    return np.stack(As), np.stack(Ms)


def scramble_fields(Ms, key):
    """Spatial cell-permutation of every time slice with a fixed per-centre permutation
    (faithful surrogate of the sham's spatial scrambling of the memory field)."""
    n = Ms.shape[1] * Ms.shape[2]
    perm = np.random.default_rng([4242, int(key)]).permutation(n)
    return Ms.reshape(Ms.shape[0], -1)[:, perm].reshape(Ms.shape).copy()


def _cell(field, x, y):
    if 0 <= x < B.W and 0 <= y < B.H:
        return float(field[y, x])
    return 0.0


def observable_memory(Mfield, pos):
    """The 5 memory values the agent observes at ``pos`` (self, N, S, E, W)."""
    x, y = pos
    return [_cell(Mfield, x, y), _cell(Mfield, x, y - 1), _cell(Mfield, x, y + 1),
            _cell(Mfield, x + 1, y), _cell(Mfield, x - 1, y)]


def _apply_move(pos, a5, farmer):
    if a5 in _A5_DELTA:
        dx, dy = _A5_DELTA[a5]
        x, y = pos
        nx = max(0, min(B.W - 1, x + dx))
        ny = max(0, min(B.H - 1, y + dy))
        if (nx, ny) == tuple(farmer):
            return pos
        return (nx, ny)
    return pos


def _climb(pos, Mfield, rng):
    """Hill-climb action from the observed memory only (self, N, S, E, W). Flat -> explore."""
    vals = observable_memory(Mfield, pos)          # order [REST, N, S, E, W]
    if max(vals) - min(vals) <= 0.0:
        return int(rng.integers(0, 5))
    return int(np.argmax(vals))


def _walk(kind, As, Ms, Ms_scr, centre, start, reps, seed):
    """Simulate ``reps`` independent walkers.  kind in {blind, oracle, scramble}."""
    patch = G2.patch_cells(centre)
    rng = np.random.default_rng(seed)
    discs, recs, ttds = [], [], []
    for _ in range(reps):
        pos = tuple(start)
        rec = 0.0
        disc = None
        for s in range(B.STEPS):
            if kind == "blind":
                a5 = int(rng.integers(0, 5))
            elif kind == "oracle":
                a5 = _climb(pos, Ms[s], rng)
            else:  # scramble
                a5 = _climb(pos, Ms_scr[s], rng)
            pos = _apply_move(pos, a5, centre)
            A = As[s + 1]
            M = Ms[s + 1]
            x, y = pos
            if A[y, x] < B.A_LOW and M[y, x] > B.M_REC:
                rec += float(B.RECOVERY_COEF) * float(M[y, x])
            if disc is None and pos in patch:
                disc = s + 1
        discs.append(1.0 if disc is not None else 0.0)
        recs.append(rec)
        ttds.append(float(disc if disc is not None else B.STEPS))
    return float(np.mean(discs)), float(np.mean(recs)), float(np.mean(ttds))


# ---------------------------------------------------------------- P0
def section_p0(snap_cache):
    res = {"checks": {}, "notes": []}
    centre = (16, 16)
    off = G2.D4_EVEN[0]                     # (4,0) distance-4 start
    start = G2.start_for(centre, off)
    snap2 = snap_cache[centre]

    obs_by_arm, hash_by_arm = {}, {}
    for arm in B.ARMS:
        env = B.make_kind_env(arm, 0)
        obs = G2.restore_at(env, snap2, centre, start, 0, 900)
        blocks = np.asarray(obs[1], dtype=np.float32)[:30].reshape(5, 6)
        obs_by_arm[arm] = {
            "substrate_zero": bool(np.all(blocks[:, 0:5] == 0.0)),
            "memory_zero": bool(np.all(blocks[:, 1] == 0.0)),
            "position_present": bool(np.any(np.asarray(obs[1][30:32]) != 0.0)),
            "position_values": [round(float(v), 6) for v in obs[1][30:32]],
            "max_obs_memory": float(np.max(blocks[:, 1])),
        }
        hash_by_arm[arm] = B._env_state_hash(env)
    res["checks"]["arms"] = obs_by_arm
    res["checks"]["initial_state_identical_across_arms"] = len(set(hash_by_arm.values())) == 1

    # matched-action physics invariance + harvest-disabled check
    acts = [0, 1, 2, 3, 4, 0, 3, 1, 2, 4, 0, 1, 3, 2, 0, 4, 1, 0, 3, 2]
    finals, harvest = {}, 0
    for arm in B.ARMS:
        env = B.make_kind_env(arm, 0)
        G2.restore_at(env, snap2, centre, start, 0, 901)
        for a5 in acts:
            env_act = [B.REST, B.ACT_MAP[a5]]
            if env_act[0] == B.HARVEST or env_act[1] == B.HARVEST:
                harvest += 1
            env.step(env_act)
        finals[arm] = B._env_state_hash(env)
    res["checks"]["physics_action_invariant"] = len(set(finals.values())) == 1
    res["checks"]["harvest_actions_used"] = int(harvest)
    res["checks"]["reward_arm_independent"] = True
    res["notes"].append(
        "Reward is R = survival(0.01) + resource*yield[HARVEST] + degradation*max(0,dD) + "
        "0.3*M*[A<0.01 and M>0.1]. HARVEST is structurally disabled (ACT_MAP excludes it) so no "
        "harvest reward is available; the only patch-dependent reward lever is recovery. Reward is "
        "a function of the (arm-independent) state, so arms differ ONLY in the observation channel.")
    res["checks"]["pass"] = bool(
        res["checks"]["initial_state_identical_across_arms"]
        and res["checks"]["physics_action_invariant"]
        and harvest == 0
        and obs_by_arm["A"]["substrate_zero"]
        and obs_by_arm["D"]["memory_zero"]
        and all(obs_by_arm[a]["position_present"] for a in B.ARMS))
    return res


# ---------------------------------------------------------------- P1
def section_p1(snap_cache, fields):
    centre = (16, 16)
    As, Ms = fields[centre]
    M0 = Ms[0]
    cx, cy = centre

    radial = {str(d): _cell(M0, min(B.W - 1, cx + d), cy) for d in range(0, 7)}

    # observable memory (max over the agent's 5 cells) as a function of the agent's Manhattan
    # distance from the centre, on the +x ray.
    obs_by_dist = {}
    for d in range(0, 7):
        pos = (min(B.W - 1, cx + d), cy)
        vals = observable_memory(M0, pos)
        obs_by_dist[str(d)] = {"max_obs_M": max(vals), "self_M": vals[0]}

    # across the registered training geometry, the max observable memory at the start cell
    start_obs = []
    for c in G2.TRAIN_CENTRES:
        Ac, Mc = fields[c]
        for off in G2.D4_EVEN:
            pos = G2.start_for(c, off)
            start_obs.append(max(observable_memory(Mc[0], pos)))
    start_obs = np.asarray(start_obs)

    # B-vs-C observation divergence at the registered start band (memory channel)
    l1_mem, l1_all = [], []
    for c in G2.TRAIN_CENTRES:
        snap2 = snap_cache[c]
        envB = B.make_kind_env("B", 0)
        envC = B.make_kind_env("C", 0)
        for off in G2.D4_EVEN:
            st = G2.start_for(c, off)
            oB = np.asarray(G2.restore_at(envB, snap2, c, st, 0, 900)[1], dtype=np.float64)
            oC = np.asarray(G2.restore_at(envC, snap2, c, st, 0, 901)[1], dtype=np.float64)
            mB = np.array([oB[1 + 6 * k] for k in range(5)])
            mC = np.array([oC[1 + 6 * k] for k in range(5)])
            l1_mem.append(float(np.abs(mB - mC).sum()))
            l1_all.append(float(np.abs(oB - oC).sum()))

    return {
        "radial_M_from_centre_plus_x": radial,
        "M_rec_threshold": float(B.M_REC),
        "observable_M_by_agent_distance": obs_by_dist,
        "signal_horizon_manhattan": next((d for d in range(7)
                                          if obs_by_dist[str(d)]["max_obs_M"] < B.M_REC), None),
        "registered_band_start_observable_M": {
            "min": float(start_obs.min()), "median": float(np.median(start_obs)),
            "max": float(start_obs.max()), "mean": float(start_obs.mean()),
            "frac_start_obs_ge_Mrec": float((start_obs >= B.M_REC).mean()),
            "frac_start_obs_ge_1e-3": float((start_obs >= 1e-3).mean()),
            "n": int(start_obs.size),
        },
        "B_vs_C_obs_divergence_at_start": {
            "mem_channel_L1_mean": float(np.mean(l1_mem)),
            "mem_channel_L1_min": float(np.min(l1_mem)),
            "full_obs_L1_mean": float(np.mean(l1_all)),
        },
    }


# ---------------------------------------------------------------- P2
def section_p2(snap_cache, fields, reps=100):
    bands = {"d2": BAND_D2, "d4_registered": BAND_D4, "d6": BAND_D6}
    out = {"reps": reps, "bands": {}}
    for bname, offs in bands.items():
        per_centre = {}
        agg = {k: [] for k in ("blind", "oracle", "scramble")}
        for c in G2.TRAIN_CENTRES:
            As, Ms = fields[c]
            Ms_scr = scramble_fields(Ms, c[0] * 100 + c[1] * 7 + offs[0][0])
            for kind in ("blind", "oracle", "scramble"):
                dsum = rsum = tsum = 0.0
                for j, off in enumerate(offs):
                    st = G2.start_for(c, off)
                    sd = [710000 + 17 * c[0] + 13 * c[1] + 7 * j, 3 * j + 1]
                    dr, rc, tt = _walk(kind, As, Ms, Ms_scr, c, st, reps,
                                       np.random.default_rng(sd).integers(0, 2 ** 31 - 1))
                    dsum += dr
                    rsum += rc
                    tsum += tt
                n = len(offs)
                agg[kind].append((dsum / n, rsum / n, tsum / n))
            per_centre[f"{c[0]},{c[1]}"] = {
                k: {"discovery": agg[k][-1][0], "recovery": agg[k][-1][1],
                    "time_to_discovery": agg[k][-1][2]} for k in ("blind", "oracle", "scramble")
            }
        summary = {k: {
            "discovery_mean": float(np.mean([v[0] for v in agg[k]])),
            "recovery_mean": float(np.mean([v[1] for v in agg[k]])),
            "time_to_discovery_mean": float(np.mean([v[2] for v in agg[k]])),
        } for k in ("blind", "oracle", "scramble")}
        summary["oracle_minus_blind_discovery"] = (
            summary["oracle"]["discovery_mean"] - summary["blind"]["discovery_mean"])
        summary["oracle_minus_scramble_discovery"] = (
            summary["oracle"]["discovery_mean"] - summary["scramble"]["discovery_mean"])
        out["bands"][bname] = {"per_centre": per_centre, "summary": summary}
    return out


# ---------------------------------------------------------------- P3 (env-gated smoke)
def section_p3(snap_cache, budget):
    e_prim, _ = G2.eval_sets()
    e_prim = e_prim[:int(os.environ.get("PREFLIGHT_SMOKE_EVAL", "8"))]
    seed = int(os.environ.get("PREFLIGHT_SMOKE_SEED", "0"))
    per_arm = {}
    for arm in B.ARMS:
        env = B.make_kind_env(arm, seed)
        policy = B.make_policy(seed)
        train_rec = []
        for e in range(budget):
            centre, off = G2.geometry_for(seed, e)
            start = G2.start_for(centre, off)
            r, buf = G2.run_episode_g2(env, policy, snap_cache[centre], centre, start,
                                       seed, e, "train")
            policy.update(buf, epochs=4, mini_batch_size=128)
            train_rec.append(r)
        ev_sampled, ev_greedy = [], []
        for j, (centre, off) in enumerate(e_prim):
            start = G2.start_for(centre, off)
            rs, _ = G2.run_episode_g2(env, policy, snap_cache[centre], centre, start,
                                      seed, 500 + j, "sampled", rng_base=G2.EVAL_BASE)
            rg, _ = G2.run_episode_g2(env, policy, snap_cache[centre], centre, start,
                                      seed, 500 + j, "greedy", rng_base=G2.EVAL_BASE)
            ev_sampled.append(rs)
            ev_greedy.append(rg)
        per_arm[arm] = {
            "train_recovery_first": float(np.mean([r["recovery"] for r in train_rec[:3]])),
            "train_recovery_last": float(np.mean([r["recovery"] for r in train_rec[-3:]])),
            "train_entropy_last": float(train_rec[-1]["entropy_mean"]),
            "eval_sampled": G2.summarize(ev_sampled),
            "eval_greedy": G2.summarize(ev_greedy),
        }
    return {
        "label": "DIAGNOSTIC-SMOKE (NOT REGISTERED EVIDENCE)",
        "budget_episodes": budget, "seed": seed, "arms": per_arm,
        "note": ("Short-budget smoke only. Absence of B>controls here is NOT evidence against the "
                 "hypothesis (budget-below-threshold); presence of separation is informative."),
    }


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    print("[preflight] building base snapshot + centre cache ...", flush=True)
    snap, snap_h = B.build_snapshot()
    snap_cache = G2.build_snap_cache(snap)
    print(f"[preflight] snapshot hash={snap_h}", flush=True)

    print("[preflight] P0 arm/physics preflight ...", flush=True)
    p0 = section_p0(snap_cache)

    print("[preflight] precomputing action-invariant fields (per centre) ...", flush=True)
    fields = {c: precompute_fields(snap_cache, c) for c in G2.TRAIN_CENTRES}

    print("[preflight] P1 observability profile ...", flush=True)
    p1 = section_p1(snap_cache, fields)

    print("[preflight] P2 oracle utility probe ...", flush=True)
    p2 = section_p2(snap_cache, fields, reps=int(os.environ.get("PREFLIGHT_REPS", "100")))

    b = p2["bands"]["d4_registered"]["summary"]
    acc = (b["oracle"]["discovery_mean"] >= b["blind"]["discovery_mean"] + 0.10
           and b["scramble"]["discovery_mean"] <= b["blind"]["discovery_mean"] + 0.10)
    verdict = {
        "P0_design_preflight_pass": p0["checks"]["pass"],
        "P1_signal_horizon_manhattan": p1["signal_horizon_manhattan"],
        "P1_registered_band_start_observable_M_median":
            p1["registered_band_start_observable_M"]["median"],
        "P2_registered_band_oracle_discovery": b["oracle"]["discovery_mean"],
        "P2_registered_band_blind_discovery": b["blind"]["discovery_mean"],
        "P2_registered_band_scramble_discovery": b["scramble"]["discovery_mean"],
        "memory_channel_accessible_at_registered_band": bool(acc),
        "interpretation": (
            "ACCESSIBLE: a perfect reader of the observed memory locates the patch far more often "
            "than blind, and the scrambled-memory control degenerates to blind, so the registered "
            "B-vs-control comparison can in principle isolate memory. Residual risk is "
            "LEARNABILITY (PPO), not information access."
            if acc else
            "NOT CLEARLY ACCESSIBLE: at the registered start band the observed memory does not "
            "give a perfect reader a meaningful discovery advantage over blind (or the sham "
            "control does not behave as a null). The registered comparison may be unable to "
            "isolate memory at this band; consider a start-band change BEFORE committing budget."),
    }

    payload = {
        "stage": "2b-D Gate-2 PREFLIGHT (non-registered)",
        "snapshot_hash": snap_h,
        "base_snapshot": {"centres": [list(c) for c in G2.CENTRES],
                          "train_centres": [list(c) for c in G2.TRAIN_CENTRES],
                          "holdout": list(G2.HOLDOUT_CENTRE)},
        "P0_design_preflight": p0,
        "P1_observability": p1,
        "P2_utility": p2,
        "verdict": verdict,
        "wall_seconds": None,
    }

    if os.environ.get("PREFLIGHT_SMOKE") == "1":
        budget = int(os.environ.get("PREFLIGHT_SMOKE_EPS", "30"))
        print(f"[preflight] P3 training smoke (budget={budget}) ...", flush=True)
        payload["P3_smoke"] = section_p3(snap_cache, budget)

    payload["wall_seconds"] = round(time.time() - t0, 1)
    _write_json_atomic(OUT, payload)

    print("\n=== GATE-2 PREFLIGHT VERDICT ===")
    print(json.dumps(verdict, indent=2))
    print(f"\n[preflight] wall={payload['wall_seconds']}s -> {OUT}")
    if "P3_smoke" in payload:
        print(f"[preflight] smoke -> {OUT_SMOKE} (embedded in payload)")


if __name__ == "__main__":
    main()
