"""Calibrate the matched scalar pheromone field on SENDER-ONLY data.

No receiver actions or receiver performance results are used here. The target profile is
the production UTD M field of the vacated D=400 single-cell trace at the first step the
recovery gate opens (A<0.01 and M>0.1), reproduced independently on the production env.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.dirname(HERE)
RES = os.path.join(WORK, "results")
os.makedirs(RES, exist_ok=True)
ROOT = "/home/lenovo/Git/new_world"
MA_DIR = os.path.join(
    ROOT, "simulation_lab/mathSim/UTD_MARL_RESEARCH_RESUMPTION/multi_agent"
)
sys.path.insert(0, MA_DIR)

import ma_env  # noqa: E402
from stagec_backend import activate, limit_threads  # noqa: E402

activate("accelerated")
limit_threads(1)

from faithful_marl_env import HARVEST, REST, MOVE_E  # noqa: E402

TARGET = (16, 16)
PARK_FAR = (31, 31)


def sender_only_profile(D=400):
    env = ma_env.make_ma_env("A", seed=0, max_steps=D + 2000)
    env.reset()
    env.pos = [TARGET, PARK_FAR]
    t_ready = None
    for t in range(D + 1500):
        if t < D:
            a_s = HARVEST
        elif t < D + 8:
            a_s = MOVE_E
        else:
            a_s = REST
        env.step([a_s, REST])
        st = env.grid.states[TARGET]
        if t >= D and st.activation < 0.01 and st.memory > 0.1:
            t_ready = t + 1
            break
    if t_ready is None:
        raise RuntimeError("sender-only D=400 trace never became eligible")
    M = np.zeros((env.h, env.w), dtype=np.float64)
    for y in range(env.h):
        for x in range(env.w):
            M[y, x] = env.grid.states[(x, y)].memory
    return t_ready, M


def scalar_field(T=485, delta=0.0035, d=0.002, decay=0.9998, D=400, leave=8):
    """Scalar pheromone field P. Deposition on HARVEST, 4-neighbour diffusion, decay."""
    W = H = 32
    P = np.zeros((H, W), dtype=np.float64)
    tx, ty = TARGET
    # sender schedule matching sender-only D=400 build/leave/rest
    actions = []
    for t in range(T):
        if t < D:
            actions.append("H")
        elif t < D + leave:
            actions.append("E")
        else:
            actions.append("R")
    for a in actions:
        # deposition at current target (sender stays at target for D, then moves east)
        # For simplicity track sender position on grid.
        pass
    P = np.zeros((H, W), dtype=np.float64)
    sx, sy = tx, ty
    for t in range(T):
        dep = 0.0
        if t < D:
            dep = delta
        # diffuse + decay
        up = np.zeros_like(P)
        down = np.zeros_like(P)
        left = np.zeros_like(P)
        right = np.zeros_like(P)
        up[1:, :] = P[:-1, :]
        down[:-1, :] = P[1:, :]
        left[:, 1:] = P[:, :-1]
        right[:, :-1] = P[:, 1:]
        P = decay * ((1.0 - 4.0 * d) * P + d * (up + down + left + right))
        P[sy, sx] += dep
        if D <= t < D + leave:
            sx = min(W - 1, sx + 1)
    return P


def main():
    t_ready, M = sender_only_profile(400)
    assert t_ready == 485, t_ready
    tx, ty = TARGET
    coords = []
    target_vals = []
    for y in range(32):
        for x in range(32):
            if abs(x - tx) + abs(y - ty) <= 6:
                coords.append((x, y))
                target_vals.append(float(M[y, x]))
    target_vals = np.array(target_vals)

    def residual(theta):
        delta, d = theta
        P = scalar_field(T=t_ready, delta=delta, d=d)
        pred = np.array([P[y, x] for (x, y) in coords])
        return pred - target_vals

    fit = least_squares(residual, x0=[0.0035, 0.002], bounds=([0.0, 0.0], [1.0, 0.25]),
                        method="trf", xtol=1e-12, ftol=1e-12, gtol=1e-12, max_nfev=200)
    delta, d = [float(x) for x in fit.x]
    P = scalar_field(T=t_ready, delta=delta, d=d)
    pred = np.array([P[y, x] for (x, y) in coords])
    resid = pred - target_vals
    rmse = float(np.sqrt(np.mean(resid ** 2)))
    ss_res = float(np.sum(resid ** 2))
    ss_tot = float(np.sum((target_vals - target_vals.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    corr = float(np.corrcoef(pred, target_vals)[0, 1])

    # radial profile summary for both fields
    radial = {}
    for r in range(0, 7):
        pts = [(x, y) for (x, y) in coords if abs(x - tx) + abs(y - ty) == r]
        if pts:
            radial[str(r)] = {
                "n": len(pts),
                "M_mean": float(np.mean([M[y, x] for (x, y) in pts])),
                "P_mean": float(np.mean([P[y, x] for (x, y) in pts])),
            }

    out = {
        "artifact": "SCALAR_PHEROMONE_CALIBRATION",
        "classification": "INDEPENDENT_REPRODUCTION / DESIGN PROPOSAL",
        "source_data": "SENDER-ONLY D=400 vacated single-cell trace at t_ready=485; no receiver actions or performance data",
        "t_ready": t_ready,
        "target": list(TARGET),
        "radius": 6,
        "n_cells": len(coords),
        "model": {
            "P_update": "P <- decay*((1-4d)P + d*(N+S+E+W)); then P[target] += delta on HARVEST steps",
            "boundary": "out-of-bounds neighbours contribute zero",
            "decay": 0.9998,
            "delta": delta,
            "d": d,
            "delta_initial_guess": 0.0035,
            "d_initial_guess": 0.002,
        },
        "fit": {
            "method": "scipy.optimize.least_squares, raw M least squares within Manhattan radius 6",
            "success": bool(fit.success),
            "message": str(fit.message),
            "nfev": int(fit.nfev),
            "rmse": rmse,
            "r2": r2,
            "pearson_r": corr,
            "max_abs_residual": float(np.max(np.abs(resid))),
        },
        "radial_profile": radial,
        "M_profile_radius6": {f"{x},{y}": float(M[y, x]) for (x, y) in coords},
        "P_profile_radius6": {f"{x},{y}": float(P[y, x]) for (x, y) in coords},
    }
    out_path = os.path.join(RES, "scalar_pheromone_calibration.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2, sort_keys=True)
    print(json.dumps({k: out[k] for k in ("model", "fit")}, indent=2))
    print("wrote", out_path)


if __name__ == "__main__":
    main()
