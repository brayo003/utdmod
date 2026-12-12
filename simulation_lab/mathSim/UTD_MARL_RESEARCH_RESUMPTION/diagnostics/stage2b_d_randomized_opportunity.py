"""
stage2b_d_randomized_opportunity.py -- Stage 2b-D-A: randomized-patch opportunity validation.

READ-ONLY with respect to frozen sources and archived artifacts. This script only *measures* the
opportunity structure of the randomized-location task, to validate the design precondition for the
Stage 2b-D Gate-2 experiment (see STAGE2B_D_PREREGISTRATION.md §3). It trains nothing.

Because the frozen snapshot's perturbation is localised on an otherwise homogeneous base field
(structuralResistance = 0.5; A, M, D, B ≈ 0 far away), a randomized patch location is realised by
translating the localised patch window to a new centre. This preserves the substrate perturbation
exactly and moves the farmer+patch together, so position can no longer identify the target.

Checks:
  1. Detectability travels with the centre: the observation signal footprint (max Manhattan distance
     from the patch that still shows an eligible memory reading) is centre-invariant.
  2. Opportunity is centre-invariant: blind random-walk discovery at a given start distance matches
     the fixed-centre values from the design audit (0.79/0.60/0.51 at d = 2/4/6).

Usage:  python3 stage2b_d_randomized_opportunity.py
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

import stage2b_b_ppo as B

OUT = os.path.join(HERE, "stage2b_d_randomized_opportunity.json")
W, H = B.GRID
CENTER = B.CENTER
M_REC = B.M_REC
A_LOW = B.A_LOW
REC_COEF = B.RECOVERY_COEF
COORDS = [(x, y) for x in range(W) for y in range(H)]
R_WINDOW = 7  # radius of the localised perturbation copied with the patch


def _write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
    os.replace(tmp, path)


def translate_snapshot(snap, centre):
    """Return a new snapshot with the localised patch window moved from CENTER to centre."""
    cx, cy = centre
    ox, oy = CENTER
    base = snap["states"][(0, 0)]
    states = {p: base.copy() for p in COORDS}
    for dy in range(-R_WINDOW, R_WINDOW + 1):
        for dx in range(-R_WINDOW, R_WINDOW + 1):
            sx, sy = ox + dx, oy + dy
            tx, ty = cx + dx, cy + dy
            if 0 <= sx < W and 0 <= sy < H and 0 <= tx < W and 0 <= ty < H:
                states[(tx, ty)] = snap["states"][(sx, sy)].copy()
    resource = np.full((H, W), float(snap["resource"][0, 0]), dtype=np.float64)
    for dy in range(-R_WINDOW, R_WINDOW + 1):
        for dx in range(-R_WINDOW, R_WINDOW + 1):
            sx, sy = ox + dx, oy + dy
            tx, ty = cx + dx, cy + dy
            if 0 <= sx < W and 0 <= sy < H and 0 <= tx < W and 0 <= ty < H:
                resource[ty, tx] = snap["resource"][sy, sx]
    return {"states": states, "resource": resource}


def restore_at(env, snap2, centre, start, seed, ep_key):
    env.reset()
    env.grid = B.AccelGrid.from_states(env.grid.coords, env.grid.p,
                                       {p: st.copy() for p, st in snap2["states"].items()})
    env.resource = snap2["resource"].copy()
    env.pos = [tuple(centre), tuple(start)]
    env.t = 0
    env.last_records = []
    torch.manual_seed(B.ACTION_BASE + 10_000 * int(seed) + int(ep_key))
    return env._obs_all()


def memory_field(snap2):
    return np.array([[float(snap2["states"][(x, y)].memory) for x in range(W)]
                     for y in range(H)], dtype=np.float64)


def signal_footprint(snap2, centre):
    M = memory_field(snap2)
    local = M.copy()
    local[:-1, :] = np.maximum(local[:-1, :], M[1:, :])
    local[1:, :] = np.maximum(local[1:, :], M[:-1, :])
    local[:, :-1] = np.maximum(local[:, :-1], M[:, 1:])
    local[:, 1:] = np.maximum(local[:, 1:], M[:, :-1])
    cx, cy = centre
    ys, xs = np.mgrid[0:H, 0:W]
    manh = np.abs(xs - cx) + np.abs(ys - cy)
    vis = local >= M_REC
    return int(manh[vis].max()) if vis.any() else None, int(vis.sum())


def precompute_fields(snap2, centre):
    env = B.make_env(seed=0, max_steps=B.STEPS + 5)
    restore_at(env, snap2, centre, (0, 0), 0, 900)
    As = [np.array(env.grid.state_matrix()[B.F_ACT].T)]
    Ms = [np.array(env.grid.state_matrix()[B.F_MEM].T)]
    for _ in range(B.STEPS):
        env.step([B.REST, B.REST])
        As.append(np.array(env.grid.state_matrix()[B.F_ACT].T))
        Ms.append(np.array(env.grid.state_matrix()[B.F_MEM].T))
    return np.stack(As), np.stack(Ms)


def _move(pos, act, farmer):
    if act in B.MOVE_DELTA:
        x, y = pos
        dx, dy = B.MOVE_DELTA[act]
        nx = max(0, min(W - 1, x + dx))
        ny = max(0, min(H - 1, y + dy))
        if (nx, ny) == farmer:
            return pos
        return (nx, ny)
    return pos


def blind_discovery(As, Ms, centre, d, reps=200, rng_seed=99):
    cx, cy = centre
    patch = {(cx, cy - 1), (cx, cy + 1), (cx - 1, cy), (cx + 1, cy)}
    start = (min(W - 2, cx + d), cy)
    rng = np.random.default_rng(rng_seed)
    discs, recs = [], []
    for _ in range(reps):
        pos = tuple(start)
        disc = None
        rec = 0.0
        for s in range(B.STEPS):
            act = [B.REST, B.MOVE_N, B.MOVE_S, B.MOVE_E, B.MOVE_W][int(rng.integers(0, 5))]
            pos = _move(pos, act, (cx, cy))
            A = As[s + 1]
            M = Ms[s + 1]
            x, y = pos
            if A[y, x] < A_LOW and M[y, x] > M_REC:
                rec += REC_COEF * float(M[y, x])
            if disc is None and pos in patch:
                disc = s + 1
        discs.append(1 if disc is not None else 0)
        recs.append(rec)
    return float(np.mean(discs)), float(np.mean(recs))


def main():
    t0 = time.time()
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    snap, snap_h = B.build_snapshot()
    centres = [(16, 16), (12, 13), (20, 14), (13, 20), (19, 19)]  # away from edges
    payload = {"stage": "2b-D-A", "base_snapshot_hash": snap_h, "centres": {}, "wall_seconds": None}

    # 1. footprint invariance
    for c in centres:
        snap2 = translate_snapshot(snap, c)
        dmax, ncell = signal_footprint(snap2, c)
        payload["centres"][f"{c[0]},{c[1]}"] = {
            "signal_footprint_max_manhattan": dmax,
            "signal_footprint_n_cells": ncell,
            "blind": {},
        }

    # 2. opportunity invariance (blind discovery at d = 2,4,6 on each centre)
    for c in centres:
        snap2 = translate_snapshot(snap, c)
        As, Ms = precompute_fields(snap2, c)
        for d in (2, 4, 6):
            dr, rc = blind_discovery(As, Ms, c, d)
            payload["centres"][f"{c[0]},{c[1]}"]["blind"][str(d)] = {
                "discovery_rate": dr, "recovery_mean": rc}

    # summary
    fp = [v["signal_footprint_max_manhattan"] for v in payload["centres"].values()]
    disc = {str(d): [payload["centres"][k]["blind"][str(d)]["discovery_rate"]
                     for k in payload["centres"]] for d in (2, 4, 6)}
    payload["summary"] = {
        "footprint_max_manhattan_values": fp,
        "footprint_centre_invariant": bool(len(set(fp)) == 1),
        "blind_discovery_mean_by_d": {d: float(np.mean(v)) for d, v in disc.items()},
        "blind_discovery_std_by_d": {d: float(np.std(v)) for d, v in disc.items()},
    }
    payload["wall_seconds"] = round(time.time() - t0, 2)
    _write_json(OUT, payload)
    print(json.dumps(payload, indent=2))
    print(f"[stage2b-d-A] -> {OUT} ({payload['wall_seconds']}s)")


if __name__ == "__main__":
    main()
