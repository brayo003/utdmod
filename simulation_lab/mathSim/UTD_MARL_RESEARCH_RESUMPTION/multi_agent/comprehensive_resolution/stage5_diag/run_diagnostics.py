"""Stage 5 diagnostic investigations A-D (versioned, non-destructive).

Reconstructs raw Stage 5 evidence independently and runs four diagnostic
investigations without modifying original Stage 5 artifacts:
  A. Observation / information availability
  B. Policy utilization (all 64 checkpoints + raw trajectories)
  C. Reward and credit assignment (scripted controls + environment source)
  D. Learning and architecture (training records, normalization, PPO audit)

Outputs go to results/stage5_diag/.
"""
from __future__ import annotations

import glob
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

WORK = Path(__file__).resolve().parent.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, load_manifest, write_json, sha256_file  # noqa: E402
from preflight.scalar_observation_wrapper import (  # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
    transform_scalar_observation, transform_utd_observation,
)
from stage5.env_wrapper import (  # noqa: E402
    Stage5Episode, load_configs, load_snapshots_file,
    transform_utd_scrambled_full,
)
from stage5.receiver import ReceiverPolicy  # noqa: E402

OUT = RESULTS_DIR / "stage5_diag"
OUT.mkdir(parents=True, exist_ok=True)
CFG = load_configs()
FIELD_IDX = {"A": 0, "M": 1, "D": 3, "B": 4, "S": 6}  # snapshot field indices
NEIGH = ((0, -1), (0, 1), (-1, 0), (1, 0))  # N,S,W,E block order
ACTIONS = (MOVE_N, MOVE_S, MOVE_W, MOVE_E)


# --------------------------------------------------------------------------- helpers
def local_utd_obs(g: np.ndarray, res: np.ndarray, x: int, y: int) -> np.ndarray:
    h, w = res.shape
    parts = []
    for dx, dy in ((0, 0),) + NEIGH:
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            b = [g[FIELD_IDX[k], nx, ny] for k in ("A", "M", "D", "B", "S")]
            b.append(res[ny, nx] / 100.0)
            parts.append(np.array(b, dtype=np.float32))
        else:
            parts.append(np.zeros(6, dtype=np.float32))
    parts.append(np.array([x / (w - 1), y / (h - 1)], dtype=np.float32))
    return np.concatenate(parts).astype(np.float32)


def local_scalar_obs(P: np.ndarray, res: np.ndarray, x: int, y: int) -> np.ndarray:
    h, w = res.shape
    parts = []
    for dx, dy in ((0, 0),) + NEIGH:
        nx, ny = x + dx, y + dy
        if 0 <= nx < w and 0 <= ny < h:
            parts.append(np.array([P[ny, nx], res[ny, nx] / 100.0], dtype=np.float32))
        else:
            parts.append(np.zeros(2, dtype=np.float32))
    parts.append(np.array([x / (w - 1), y / (h - 1)], dtype=np.float32))
    return np.concatenate(parts).astype(np.float32)


def pad32(o: np.ndarray) -> np.ndarray:
    out = np.zeros(32, dtype=np.float32)
    out[:len(o)] = o
    return out


def probe_features(cond: str, o: np.ndarray) -> np.ndarray:
    """Observation features excluding normalized position (which leaks geometry in
    leave-one-config-out probes because targets cluster near grid centre)."""
    if cond == "SCALAR":
        return o[:10]  # 5 blocks x (P, resource); drop position at 10:12
    return o[:30]  # 5 blocks x 6; drop position at 30:32


def obs_for_condition(cond: str, g, res, P, x, y) -> np.ndarray:
    if cond == "UTD_RAW":
        return local_utd_obs(g, res, x, y)
    if cond == "SCALAR":
        return pad32(transform_scalar_observation(local_scalar_obs(P, res, x, y), "RAW"))
    if cond == "BLIND":
        raw = local_utd_obs(g, res, x, y)
        return transform_utd_observation(raw, "BLIND")
    if cond == "SCRAMBLED":
        raw = local_utd_obs(g, res, x, y)
        return transform_utd_scrambled_full(raw)
    raise ValueError(cond)


def ridge_fit(X: np.ndarray, Y: np.ndarray, alpha: float = 1.0):
    Xm = X.mean(0)
    Xs = X.std(0)
    Xs = np.where(Xs < 1e-12, 1.0, Xs)
    Xn = (X - Xm) / Xs
    # add bias
    Xb = np.hstack([Xn, np.ones((len(Xn), 1))])
    A = Xb.T @ Xb + alpha * np.eye(Xb.shape[1])
    A[-1, -1] -= alpha  # don't regularize bias
    W = np.linalg.solve(A, Xb.T @ Y)
    return Xm, Xs, W


def ridge_predict(model, X):
    Xm, Xs, W = model
    Xb = np.hstack([(X - Xm) / Xs, np.ones((len(X), 1))])
    return Xb @ W


# =========================================================================== A
def investigate_A() -> Dict[str, Any]:
    out: Dict[str, Any] = {"field_indices_used": FIELD_IDX}
    # checkpoint normalizers for A_H1 (all 8 seeds)
    norms = {}
    for seed in range(951001, 951009):
        p = RESULTS_DIR / "stage5_checkpoints" / "A_H1" / f"seed{seed}.pt"
        ck = __import__("torch").load(p, map_location="cpu", weights_only=False)
        n = ck["normalizer"]
        mean = np.asarray(n["total"]) / max(1, n["count"])
        var = np.maximum(np.asarray(n["total_sq"]) / max(1, n["count"]) - mean ** 2, 0)
        std = np.sqrt(var)
        std = np.where(std < 1e-6, 1.0, std)
        norms[seed] = (mean, std)
    norm_mean = np.mean([v[0] for v in norms.values()], axis=0)
    norm_std = np.mean([v[1] for v in norms.values()], axis=0)
    out["A_H1_normalizer_mean_first_block"] = [float(x) for x in norm_mean[:6]]
    out["A_H1_normalizer_std_first_block"] = [float(x) for x in norm_std[:6]]
    out["A_H1_normalizer_pos_mean_std"] = {
        "mean": [float(x) for x in norm_mean[30:32]],
        "std": [float(x) for x in norm_std[30:32]],
    }

    for distance in (6, 3):
        snaps = load_snapshots_file(distance)
        # ---- gradient alignment at start for each field / condition
        grad_rows = []
        for cid in sorted(snaps):
            c = CFG[cid]
            tx, ty = map(int, c["target"])
            sx, sy = map(int, c[f"start_distance_{distance}"])
            g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
            ux = 0 if tx == sx else (1 if tx > sx else -1)
            uy = 0 if ty == sy else (1 if ty > sy else -1)
            # UTD fields raw gradient dot with target direction
            row = {"config": cid, "target": [tx, ty], "start": [sx, sy],
                   "distance": int(distance)}
            for name in ("A", "M", "D", "B", "S"):
                fi = FIELD_IDX[name]
                selfv = float(g[fi, sx, sy])
                vals = {}
                for (dx, dy), lab in zip(NEIGH, ("N", "S", "W", "E")):
                    vals[lab] = float(g[fi, sx + dx, sy + dy])
                # target-aligned neighbour and away neighbour
                aligned = None
                if uy < 0: aligned = vals["N"]
                elif uy > 0: aligned = vals["S"]
                elif ux < 0: aligned = vals["W"]
                elif ux > 0: aligned = vals["E"]
                # for diagonal target, both axis moves reduce; use max aligned diff
                diffs = {"N": vals["N"] - selfv, "S": vals["S"] - selfv,
                         "W": vals["W"] - selfv, "E": vals["E"] - selfv}
                best = max(diffs, key=diffs.get)
                target_dirs = []
                if uy < 0: target_dirs.append("N")
                if uy > 0: target_dirs.append("S")
                if ux < 0: target_dirs.append("W")
                if ux > 0: target_dirs.append("E")
                # raw local gradient dot with normalized target direction
                gx = (vals["E"] - vals["W"]) / 2.0
                gy = (vals["S"] - vals["N"]) / 2.0
                normu = np.hypot(ux, uy)
                dot = (gx * ux + gy * uy) / normu if normu > 0 else 0.0
                # normalized observation difference (using A_H1 checkpoint stats)
                o_self = local_utd_obs(g, res, sx, sy)
                o_n = local_utd_obs(g, res, sx, sy - 1)
                o_s = local_utd_obs(g, res, sx, sy + 1)
                o_w = local_utd_obs(g, res, sx - 1, sy)
                o_e = local_utd_obs(g, res, sx + 1, sy)
                def nrm(o):
                    return np.clip((o - norm_mean) / norm_std, -10, 10)
                ns, nn, nso, nw, ne = map(nrm, (o_self, o_n, o_s, o_w, o_e))
                # block index for field name (blocks 1..4 = N,S,W,E; 0=self)
                # compute normalized neighbour-self diffs for this field
                blk = {"N": 1, "S": 2, "W": 3, "E": 4}
                fidx_obs = {"A": 0, "M": 1, "D": 2, "B": 3, "S": 4}[name]
                ndiffs = {}
                for lab, no in zip(("N", "S", "W", "E"), (nn, nso, nw, ne)):
                    ndiffs[lab] = float(no[blk[lab] * 6 + fidx_obs] - ns[fidx_obs])
                row[name] = {
                    "self": selfv, "neighbours": vals, "diffs": diffs,
                    "best_neighbour": best, "best_is_target_dir": best in target_dirs,
                    "gradient_dot_target_unit": float(dot),
                    "normalized_diffs": ndiffs,
                    "normalized_best_neighbour": max(ndiffs, key=ndiffs.get),
                    "normalized_max_abs_diff": float(max(abs(v) for v in ndiffs.values())),
                    "raw_max_abs_diff": float(max(abs(v) for v in diffs.values())),
                }
            # scalar P raw and normalized using B_H1 checkpoint
            p_vals = {"self": float(P[sy, sx])}
            for (dx, dy), lab in zip(NEIGH, ("N", "S", "W", "E")):
                p_vals[lab] = float(P[sy + dy, sx + dx])
            pdiffs = {k: p_vals[k] - p_vals["self"] for k in ("N", "S", "W", "E")}
            # normalized scalar P gradient using B_H1 seed951001 normalizer
            bck = __import__("torch").load(RESULTS_DIR / "stage5_checkpoints" / "B_H1" / "seed951001.pt", map_location="cpu", weights_only=False)
            bn = bck["normalizer"]
            bmean = np.asarray(bn["total"]) / max(1, bn["count"])
            bvar = np.maximum(np.asarray(bn["total_sq"]) / max(1, bn["count"]) - bmean ** 2, 0)
            bstd = np.sqrt(bvar); bstd = np.where(bstd < 1e-6, 1.0, bstd)
            so = local_scalar_obs(P, res, sx, sy)
            son = pad32(so)
            sn = np.clip((son - bmean) / bstd, -10, 10)
            # blocks N,S,W,E start at indices 2,4,6,8 (P entries)
            pnorm = {"N": float(sn[2] - sn[0]), "S": float(sn[4] - sn[0]),
                     "W": float(sn[6] - sn[0]), "E": float(sn[8] - sn[0])}
            row["P"] = {
                "values": p_vals, "diffs": pdiffs,
                "best_neighbour": max(pdiffs, key=pdiffs.get),
                "raw_max_abs_diff": float(max(abs(v) for v in pdiffs.values())),
                "normalized_diffs": pnorm,
                "normalized_best_neighbour": max(pnorm, key=pnorm.get),
                "normalized_max_abs_diff": float(max(abs(v) for v in pnorm.values())),
            }
            grad_rows.append(row)
        out[f"start_gradients_d{distance}"] = grad_rows

        # ---- predictive information across all cells, leave-one-config-out ridge
        for cond in ("UTD_RAW", "SCALAR", "BLIND", "SCRAMBLED"):
            Xs, Ys, groups, meta = [], [], [], []
            for cid in sorted(snaps):
                c = CFG[cid]
                tx, ty = map(int, c["target"])
                g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
                for y in range(32):
                    for x in range(32):
                        if x == tx and y == ty:
                            continue
                        Xs.append(probe_features(cond, obs_for_condition(cond, g, res, P, x, y)))
                        Ys.append([tx - x, ty - y])
                        groups.append(cid)
                        meta.append((x, y, tx, ty))
            X = np.asarray(Xs, dtype=np.float64)
            Y = np.asarray(Ys, dtype=np.float64)
            groups = np.asarray(groups)
            meta = np.asarray(meta)
            pred = np.zeros_like(Y)
            for held in sorted(snaps):
                tr = groups != held
                te = groups == held
                model = ridge_fit(X[tr], Y[tr], alpha=10.0)
                pred[te] = ridge_predict(model, X[te])
            # metrics
            true_sign_x = np.sign(Y[:, 0]); true_sign_y = np.sign(Y[:, 1])
            pred_sign_x = np.sign(pred[:, 0]); pred_sign_y = np.sign(pred[:, 1])
            mask_x = true_sign_x != 0
            mask_y = true_sign_y != 0
            acc_x = float(np.mean(pred_sign_x[mask_x] == true_sign_x[mask_x]))
            acc_y = float(np.mean(pred_sign_y[mask_y] == true_sign_y[mask_y]))
            # move accuracy: predicted move reduces true manhattan distance
            correct = 0; total = 0
            for (dx, dy), (px, py) in zip(Y, pred):
                # predicted direction: axis with larger |pred|; ties -> x
                if abs(px) >= abs(py):
                    mdx, mdy = np.sign(px), 0
                else:
                    mdx, mdy = 0, np.sign(py)
                # move reduces manhattan if moving in sign of true delta along chosen axis
                if mdx != 0:
                    ok = (mdx == np.sign(dx)) and dx != 0
                else:
                    ok = (mdy == np.sign(dy)) and dy != 0
                correct += int(ok); total += 1
            # R^2
            ss_res = np.sum((Y - pred) ** 2, axis=0)
            ss_tot = np.sum((Y - Y.mean(0)) ** 2, axis=0)
            r2 = 1 - ss_res / np.maximum(ss_tot, 1e-12)
            # start-only metrics using held-out model predictions
            start_preds = []
            for cid in sorted(snaps):
                c = CFG[cid]
                tx, ty = map(int, c["target"])
                sx, sy = map(int, c[f"start_distance_{distance}"])
                g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
                tr = groups != cid
                model = ridge_fit(X[tr], Y[tr], alpha=10.0)
                o = probe_features(cond, obs_for_condition(cond, g, res, P, sx, sy))[None, :].astype(np.float64)
                p = ridge_predict(model, o)[0]
                start_preds.append({
                    "config": cid,
                    "true_delta": [int(tx - sx), int(ty - sy)],
                    "pred_delta": [float(p[0]), float(p[1])],
                    "correct_x": bool((p[0] > 0) == (tx > sx) if tx != sx else True),
                    "correct_y": bool((p[1] > 0) == (ty > sy) if ty != sy else True),
                })
            out[f"predictive_info_d{distance}_{cond}"] = {
                "n_cells": int(len(X)),
                "r2_dx": float(r2[0]), "r2_dy": float(r2[1]),
                "sign_accuracy_x": acc_x, "sign_accuracy_y": acc_y,
                "predicted_move_reduces_distance_accuracy": correct / total,
                "start_predictions": start_preds,
            }

        # ---- position-only confound probe (geometry leakage in leave-one-config-out)
        Xpos, Ypos, Gpos = [], [], []
        for cid in sorted(snaps):
            c = CFG[cid]; tx, ty = map(int, c["target"])
            for y in range(32):
                for x in range(32):
                    if x == tx and y == ty: continue
                    Xpos.append([x / 31.0, y / 31.0]); Ypos.append([tx - x, ty - y]); Gpos.append(cid)
        Xp = np.asarray(Xpos); Yp = np.asarray(Ypos); Gp = np.asarray(Gpos)
        Pp = np.zeros_like(Yp)
        for held in sorted(snaps):
            tr = Gp != held; te = Gp == held
            model = ridge_fit(Xp[tr], Yp[tr], alpha=10.0)
            Pp[te] = ridge_predict(model, Xp[te])
        out[f"predictive_info_d{distance}_POSITION_ONLY_CONFOUND"] = {
            "sign_accuracy_x": float(np.mean(np.sign(Pp[:, 0])[Yp[:, 0] != 0] == np.sign(Yp[:, 0])[Yp[:, 0] != 0])),
            "sign_accuracy_y": float(np.mean(np.sign(Pp[:, 1])[Yp[:, 1] != 0] == np.sign(Yp[:, 1])[Yp[:, 1] != 0])),
        }
        # ---- normalization effect on UTD_RAW predictive info using A_H1 normalizer
        cond = "UTD_RAW_NORM"
        Xs, Ys, groups = [], [], []
        for cid in sorted(snaps):
            c = CFG[cid]
            tx, ty = map(int, c["target"])
            g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
            for y in range(32):
                for x in range(32):
                    if x == tx and y == ty:
                        continue
                    o = local_utd_obs(g, res, x, y)
                    on = np.clip((o - norm_mean) / norm_std, -10, 10)[:30]
                    Xs.append(on); Ys.append([tx - x, ty - y]); groups.append(cid)
        X = np.asarray(Xs, dtype=np.float64); Y = np.asarray(Ys, dtype=np.float64)
        groups = np.asarray(groups)
        pred = np.zeros_like(Y)
        for held in sorted(snaps):
            tr = groups != held; te = groups == held
            model = ridge_fit(X[tr], Y[tr], alpha=10.0)
            pred[te] = ridge_predict(model, X[te])
        true_sign_x = np.sign(Y[:, 0]); true_sign_y = np.sign(Y[:, 1])
        mask_x = true_sign_x != 0; mask_y = true_sign_y != 0
        acc_x = float(np.mean(np.sign(pred[:, 0])[mask_x] == true_sign_x[mask_x]))
        acc_y = float(np.mean(np.sign(pred[:, 1])[mask_y] == true_sign_y[mask_y]))
        r2 = 1 - np.sum((Y - pred) ** 2, axis=0) / np.maximum(np.sum((Y - Y.mean(0)) ** 2, axis=0), 1e-12)
        out[f"predictive_info_d{distance}_{cond}"] = {
            "r2_dx": float(r2[0]), "r2_dy": float(r2[1]),
            "sign_accuracy_x": acc_x, "sign_accuracy_y": acc_y,
        }

        # ---- deployable local-gradient sign rule (no training): sign of A/P neighbour diff
        for cond in ("UTD_RAW", "SCALAR", "BLIND", "SCRAMBLED"):
            ok = tot = 0
            for cid in sorted(snaps):
                c = CFG[cid]; tx, ty = map(int, c["target"])
                g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
                for y in range(32):
                    for x in range(32):
                        if (x, y) == (tx, ty): continue
                        o = obs_for_condition(cond, g, res, P, x, y)
                        if cond == "SCALAR":
                            v = o[:10].reshape(5, 2)[:, 0]
                        else:
                            v = o[:30].reshape(5, 6)[:, 0]  # A field
                        gx = v[4] - v[3]; gy = v[2] - v[1]
                        dx = tx - x; dy = ty - y
                        okx = (np.sign(gx) == np.sign(dx)) if dx != 0 else True
                        oky = (np.sign(gy) == np.sign(dy)) if dy != 0 else True
                        ok += int(okx and oky); tot += 1
            out[f"gradient_sign_rule_d{distance}_{cond}"] = {"accuracy": ok / tot, "n_cells": tot}

        # ---- normalized gradient sign rule using checkpoint normalizers
        for tag, cond, ckcond, seeds in (
            ("UTD_RAW_A_H1_NORMALIZED", "UTD_RAW", "A_H1", (951001, 951002, 951003)),
            ("SCALAR_B_H1_NORMALIZED", "SCALAR", "B_H1", (951001, 951002, 951003)),
        ):
            accs = []
            for seed in seeds:
                ck = __import__("torch").load(RESULTS_DIR / "stage5_checkpoints" / ckcond / f"seed{seed}.pt", map_location="cpu", weights_only=False)
                n = ck["normalizer"]
                mean = np.asarray(n["total"]) / max(1, n["count"])
                var = np.maximum(np.asarray(n["total_sq"]) / max(1, n["count"]) - mean ** 2, 0)
                std = np.sqrt(var); std = np.where(std < 1e-6, 1.0, std)
                ok = tot = 0
                for cid in sorted(snaps):
                    c = CFG[cid]; tx, ty = map(int, c["target"])
                    g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
                    for y in range(32):
                        for x in range(32):
                            if (x, y) == (tx, ty): continue
                            o = obs_for_condition(cond, g, res, P, x, y)
                            on = np.clip((o - mean) / std, -10, 10)
                            if cond == "SCALAR":
                                v = np.array([on[0], on[2], on[4], on[6], on[8]])
                            else:
                                v = on[:30].reshape(5, 6)[:, 0]
                            gx = v[4] - v[3]; gy = v[2] - v[1]
                            dx = tx - x; dy = ty - y
                            okx = (np.sign(gx) == np.sign(dx)) if dx != 0 else True
                            oky = (np.sign(gy) == np.sign(dy)) if dy != 0 else True
                            ok += int(okx and oky); tot += 1
                accs.append(ok / tot)
            out[f"gradient_sign_rule_d{distance}_{tag}"] = {
                "accuracies": accs, "mean": float(np.mean(accs))}
        # ---- field-pooled normalization candidate (shared mean/std across 5 blocks per field)
        for tag, cond in (("UTD_RAW_FIELD_POOLED", "UTD_RAW"), ("SCALAR_FIELD_POOLED", "SCALAR")):
            ok = tot = 0
            # compute pooled stats per field across all cells using snapshot obs
            allobs = []
            for cid in sorted(snaps):
                g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
                for y in range(0, 32, 2):
                    for x in range(0, 32, 2):
                        allobs.append(obs_for_condition(cond, g, res, P, x, y))
            A = np.asarray(allobs, dtype=np.float64)
            if cond == "SCALAR":
                blocks = A[:, :10].reshape(-1, 5, 2)
                pooled_mean = blocks.mean(axis=(0, 1)); pooled_std = blocks.std(axis=(0, 1)); pooled_std[pooled_std < 1e-12] = 1.0
                for cid in sorted(snaps):
                    c = CFG[cid]; tx, ty = map(int, c["target"])
                    g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
                    for y in range(32):
                        for x in range(32):
                            if (x, y) == (tx, ty): continue
                            o = obs_for_condition(cond, g, res, P, x, y)
                            blocks = o[:10].reshape(5, 2)
                            v = (blocks[:, 0] - pooled_mean[0]) / pooled_std[0]
                            gx = v[4] - v[3]; gy = v[2] - v[1]
                            dx = tx - x; dy = ty - y
                            okx = (np.sign(gx) == np.sign(dx)) if dx != 0 else True
                            oky = (np.sign(gy) == np.sign(dy)) if dy != 0 else True
                            ok += int(okx and oky); tot += 1
            else:
                blocks = A[:, :30].reshape(-1, 5, 6)
                pooled_mean = blocks.mean(axis=(0, 1)); pooled_std = blocks.std(axis=(0, 1)); pooled_std[pooled_std < 1e-12] = 1.0
                for cid in sorted(snaps):
                    c = CFG[cid]; tx, ty = map(int, c["target"])
                    g = snaps[cid]["grid_state"]; res = snaps[cid]["resource"]; P = snaps[cid]["P"]
                    for y in range(32):
                        for x in range(32):
                            if (x, y) == (tx, ty): continue
                            o = obs_for_condition(cond, g, res, P, x, y)
                            blocks = o[:30].reshape(5, 6)
                            v = (blocks[:, 0] - pooled_mean[0]) / pooled_std[0]
                            gx = v[4] - v[3]; gy = v[2] - v[1]
                            dx = tx - x; dy = ty - y
                            okx = (np.sign(gx) == np.sign(dx)) if dx != 0 else True
                            oky = (np.sign(gy) == np.sign(dy)) if dy != 0 else True
                            ok += int(okx and oky); tot += 1
            out[f"gradient_sign_rule_d{distance}_{tag}"] = {"accuracy": ok / tot, "n_cells": tot}
    return out


# =========================================================================== B
def investigate_B() -> Dict[str, Any]:
    import torch
    out: Dict[str, Any] = {}
    # 1) all 64 checkpoints: initial action probabilities, entropy, perturbation sensitivity
    ck_rows = []
    for cond in sorted({p.split(os.sep)[-2] for p in glob.glob(str(RESULTS_DIR / "stage5_checkpoints/*/*.pt"))}):
        for seed in range(951001, 951009):
            path = RESULTS_DIR / "stage5_checkpoints" / cond / f"seed{seed}.pt"
            policy, meta = ReceiverPolicy.load_checkpoint(path, seed=seed)
            obs_dim = policy.obs_dim
            for cid in sorted(CFG):
                # build episode just to get initial obs at distance 6
                ep = Stage5Episode(CFG[cid], 6, cond, load_snapshots_file(6)[cid],
                                   np.random.RandomState(0))
                obs = ep.observe()
                x = torch.tensor(policy.normalizer.normalize(obs), dtype=torch.float32)
                with torch.no_grad():
                    logits = policy.actor(x).numpy()
                    probs = np.exp(logits - logits.max()); probs /= probs.sum()
                a_det = int(np.argmax(logits))
                entropy = float(-(probs * np.log(probs + 1e-12)).sum())
                # perturbation 1: swap N and S blocks in every history frame
                H = int(meta.get("H", 1))
                raw = obs.reshape(H, 32).copy()
                for h in range(H):
                    blocks = raw[h, :30].reshape(5, 6).copy()
                    blocks[[1, 2]] = blocks[[2, 1]]
                    raw[h, :30] = blocks.reshape(-1)
                obs_swap = raw.reshape(-1)
                # perturbation 2: blind substrate fields (zero first 5 of each block)
                raw2 = obs.reshape(H, 32).copy()
                for h in range(H):
                    blocks = raw2[h, :30].reshape(5, 6).copy()
                    blocks[:, :5] = 0.0
                    raw2[h, :30] = blocks.reshape(-1)
                obs_blind = raw2.reshape(-1)
                def probs_of(o):
                    xn = torch.tensor(policy.normalizer.normalize(o), dtype=torch.float32)
                    with torch.no_grad():
                        lg = policy.actor(xn).numpy()
                        pp = np.exp(lg - lg.max()); pp /= pp.sum()
                    return pp, lg
                p_swap, l_swap = probs_of(obs_swap)
                p_blind, l_blind = probs_of(obs_blind)
                ck_rows.append({
                    "condition": cond, "seed": seed, "config": cid,
                    "action": a_det, "probs": [float(v) for v in probs],
                    "logits": [float(v) for v in logits],
                    "entropy": entropy,
                    "l1_change_swap_ns": float(np.abs(p_swap - probs).sum()),
                    "l1_change_blind": float(np.abs(p_blind - probs).sum()),
                    "action_flip_swap_ns": bool(int(np.argmax(l_swap)) != a_det),
                    "action_flip_blind": bool(int(np.argmax(l_blind)) != a_det),
                    "max_logit_change_swap_ns": float(np.max(np.abs(l_swap - logits))),
                    "max_logit_change_blind": float(np.max(np.abs(l_blind - logits))),
                })
    out["checkpoint_initial_responses"] = ck_rows
    # aggregate by condition
    agg = {}
    for cond in sorted({r["condition"] for r in ck_rows}):
        rs = [r for r in ck_rows if r["condition"] == cond]
        probs = np.array([r["probs"] for r in rs])
        acts = np.array([r["action"] for r in rs])
        agg[cond] = {
            "n": len(rs),
            "mean_initial_probs": [float(v) for v in probs.mean(0)],
            "initial_action_counts": {int(a): int((acts == a).sum()) for a in range(6)},
            "mean_entropy": float(np.mean([r["entropy"] for r in rs])),
            "mean_l1_swap_ns": float(np.mean([r["l1_change_swap_ns"] for r in rs])),
            "mean_l1_blind": float(np.mean([r["l1_change_blind"] for r in rs])),
            "action_flip_rate_swap_ns": float(np.mean([r["action_flip_swap_ns"] for r in rs])),
            "action_flip_rate_blind": float(np.mean([r["action_flip_blind"] for r in rs])),
            "mean_max_logit_change_swap_ns": float(np.mean([r["max_logit_change_swap_ns"] for r in rs])),
            "mean_max_logit_change_blind": float(np.mean([r["max_logit_change_blind"] for r in rs])),
        }
    out["checkpoint_aggregate_by_condition"] = agg

    # 2) raw trajectory analysis: movement toward target by distance bin & harvest locations
    cfgs = CFG
    traj = {}
    for distance in (6, 3):
        by_cond = {}
        for cond in sorted({p.split(os.sep)[-3] for p in glob.glob(str(RESULTS_DIR / f"stage5_eval_raw/*/seed*/d{distance}_*.npz"))}):
            episodes = []
            for p in sorted(glob.glob(str(RESULTS_DIR / f"stage5_eval_raw/{cond}/seed*/d{distance}_*.npz"))):
                parts = p.split(os.sep)
                seed = parts[-2]
                cid = parts[-1].split("_")[1].split(".")[0]
                c = cfgs[cid]
                target = np.array(c["target"]); start = np.array(c[f"start_distance_{distance}"])
                d = np.load(p)
                pos = d["receiver_positions"].astype(int)
                acts = d["actions"].astype(int)
                prev = np.vstack([start[None, :], pos[:-1]])
                dprev = np.abs(prev - target).sum(1)
                dpost = np.abs(pos - target).sum(1)
                moved = (pos != prev).any(1)
                at_target = (pos == target).all(1)
                usable = d["target_usable"]
                # action relative to target: toward/away/lateral for each movement action
                toward = away = lateral = 0
                for t in range(len(acts)):
                    if acts[t] < 2 or not moved[t]:
                        continue
                    if dpost[t] < dprev[t]: toward += 1
                    elif dpost[t] > dprev[t]: away += 1
                    else: lateral += 1
                # harvest locations relative to target
                hp = pos[acts == 0]
                if len(hp):
                    hdist = np.abs(hp - target).sum(1)
                    h_at_target = int((hdist == 0).sum())
                    h_min_dist = int(hdist.min())
                    h_mean_dist = float(hdist.mean())
                else:
                    h_at_target = 0; h_min_dist = None; h_mean_dist = None
                # action distribution by distance bins at decision time (pre-step dist)
                bins = defaultdict(lambda: np.zeros(6, dtype=int))
                for t in range(len(acts)):
                    dd = int(dprev[t])
                    b = "0" if dd == 0 else ("1-2" if dd <= 2 else ("3-6" if dd <= 6 else ">6"))
                    bins[b][acts[t]] += 1
                episodes.append({
                    "seed": seed, "config": cid,
                    "total": float(d["reward_total"].sum()),
                    "harvest": float(d["reward_harvest"].sum()),
                    "recovery": float(d["reward_recovery"].sum()),
                    "discovery": bool(np.any(at_target & usable)),
                    "at_target_steps": int(at_target.sum()),
                    "harvest_at_target_steps": int(((acts == 0) & at_target).sum()),
                    "harvest_at_target_reward": float(d["reward_harvest"][(acts == 0) & at_target].sum()),
                    "harvest_away_reward": float(d["reward_harvest"][~at_target].sum()),
                    "harvest_steps": int((acts == 0).sum()),
                    "moves_effective": int(moved.sum()),
                    "toward": toward, "away": away, "lateral": lateral,
                    "harvest_min_dist": h_min_dist,
                    "harvest_mean_dist": h_mean_dist,
                    "harvest_at_target_count": h_at_target,
                    "action_counts": np.bincount(acts, minlength=6).tolist(),
                    "action_by_dist": {k: v.tolist() for k, v in bins.items()},
                })
            by_cond[cond] = episodes
        traj[f"d{distance}"] = by_cond
    out["trajectory_analysis"] = traj
    return out


# =========================================================================== C
def investigate_C() -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    # snapshot eligibility count and reward-relevant field stats
    snaps = load_snapshots_file(6)
    snap_stats = {}
    for cid in sorted(snaps):
        c = CFG[cid]
        tx, ty = map(int, c["target"]); sx, sy = map(int, c[f"start_distance_6"])
        g = snaps[cid]["grid_state"]
        A = g[0]; M = g[1]
        elig = (A < 0.01) & (M > 0.1)
        ys, xs = np.where(elig)
        snap_stats[cid] = {
            "n_cells_A_lt_0.01_and_M_gt_0.1": int(elig.sum()),
            "eligible_cells": [[int(x), int(y)] for x, y in zip(xs, ys)],
            "target_is_eligible": bool(elig[ty, tx]),
            "target_A": float(A[tx, ty]), "target_M": float(M[tx, ty]),
            "start_A": float(A[sx, sy]), "start_M": float(M[sx, sy]),
        }
    out["snapshot_recovery_eligibility"] = snap_stats

    # scripted strategies over C1-C8 d6 using original env dynamics
    def run_policy(policy: str, cid: str, distance: int = 6) -> Dict[str, Any]:
        c = CFG[cid]
        target = tuple(map(int, c["target"]))
        ep = Stage5Episode(c, distance, "C_H1", load_snapshots_file(distance)[cid],
                           np.random.RandomState(0))
        total = harvest = recovery = survival = degradation = 0.0
        harvest_at_target = harvest_away = 0.0
        harvest_steps = at_target_steps = discovery_step = eligible_step = None
        first_eligible = None
        harvest_count = 0
        for h in range(800):
            pos = tuple(ep.env.pos[1])
            if policy == "harvest_in_place":
                a = HARVEST
            elif policy == "rest_in_place":
                a = REST
            elif policy in ("oracle_rest", "oracle_harvest_k250", "oracle_harvest_always"):
                if pos != target:
                    x, y = pos; tx, ty = target
                    if x < tx: a = MOVE_E
                    elif x > tx: a = MOVE_W
                    elif y < ty: a = MOVE_S
                    elif y > ty: a = MOVE_N
                    else: a = REST
                else:
                    if policy == "oracle_rest":
                        a = REST
                    elif policy == "oracle_harvest_k250":
                        a = HARVEST if harvest_count < 250 else REST
                    else:
                        a = HARVEST
            else:
                raise ValueError(policy)
            r, info = ep.step(a)
            rec = info["record"]
            total += rec["total"]; harvest += rec["harvest"]; recovery += rec["recovery"]
            survival += rec["survival"]; degradation += rec["degradation"]
            if a == HARVEST:
                harvest_count += 1; harvest_steps = (harvest_steps or 0) + 1
                if info["at_target"]: harvest_at_target += rec["harvest"]
                else: harvest_away += rec["harvest"]
            if info["at_target"]:
                at_target_steps = (at_target_steps or 0) + 1
                if info["target_usable"] and discovery_step is None:
                    discovery_step = h + 1
            if info["target_usable"] and first_eligible is None:
                first_eligible = h + 1
        return {
            "config": cid, "policy": policy,
            "total": total, "harvest": harvest, "recovery": recovery,
            "survival": survival, "degradation": degradation,
            "harvest_at_target_reward": harvest_at_target,
            "harvest_away_reward": harvest_away,
            "harvest_steps": harvest_steps or 0,
            "at_target_steps": at_target_steps or 0,
            "first_discovery_step": discovery_step,
            "first_eligible_step": first_eligible,
        }

    policies = ["harvest_in_place", "rest_in_place", "oracle_rest",
                "oracle_harvest_k250", "oracle_harvest_always"]
    scripted = {}
    for pol in policies:
        rows = [run_policy(pol, cid) for cid in sorted(CFG)]
        scripted[pol] = {
            "per_config": rows,
            "means": {k: float(np.mean([r[k] for r in rows])) for k in
                      ("total", "harvest", "recovery", "survival", "degradation",
                       "harvest_at_target_reward", "harvest_away_reward", "harvest_steps",
                       "at_target_steps")},
        }
    out["scripted_reward_controls"] = scripted

    # Immediate reward comparison at start
    ep = Stage5Episode(CFG["C1"], 6, "C_H1", load_snapshots_file(6)["C1"],
                       np.random.RandomState(0))
    r_harvest, info_h = ep.step(HARVEST)
    ep2 = Stage5Episode(CFG["C1"], 6, "C_H1", load_snapshots_file(6)["C1"],
                        np.random.RandomState(0))
    r_move, info_m = ep2.step(MOVE_N)  # C1 target is north
    out["immediate_reward_comparison_C1_start"] = {
        "harvest_action_total": r_harvest, "harvest_components": info_h["record"],
        "move_toward_target_total": r_move, "move_components": info_m["record"],
    }
    return out


# =========================================================================== D
def investigate_D() -> Dict[str, Any]:
    import torch
    out: Dict[str, Any] = {}
    # training records
    recs = []
    for p in sorted(glob.glob(str(RESULTS_DIR / "stage5_training/records/*/seed*.json"))):
        recs.append(json.load(open(p)))
    by_cond = defaultdict(list)
    for r in recs:
        by_cond[r["condition"]].append(r)
    summary = {}
    for cond in sorted(by_cond):
        rs = by_cond[cond]
        first_eps = []; last_eps = []; curve = []
        for r in rs:
            eps = r["episodes"]
            first_eps.append(eps[0]["metrics"])
            last_eps.append(eps[-1]["metrics"])
            curve.append({
                "seed": r["training_seed"],
                "total": [e["metrics"]["total_reward"] for e in eps],
                "harvest": [e["metrics"]["harvest_reward"] for e in eps],
                "at_target_steps": [e["metrics"]["at_target_steps"] for e in eps],
                "discovered": [e["metrics"]["discovered"] for e in eps],
                "harvest_steps": [e["metrics"]["harvest_steps"] for e in eps],
                "entropy": [e["update"]["entropy"] if e.get("update") else None for e in eps],
                "actor_loss": [e["update"]["actor_loss"] if e.get("update") else None for e in eps],
                "critic_loss": [e["update"]["critic_loss"] if e.get("update") else None for e in eps],
                "action_counts_last": [int(eps[-1]["action_counts"].get(str(a), eps[-1]["action_counts"].get(a, 0))) for a in range(6)],
            })
        summary[cond] = {
            "n_seeds": len(rs),
            "mean_first_episode": {k: float(np.mean([e[k] for e in first_eps])) for k in
                                   ("total_reward", "harvest_reward", "at_target_steps", "harvest_steps")},
            "mean_last_episode": {k: float(np.mean([e[k] for e in last_eps])) for k in
                                  ("total_reward", "harvest_reward", "at_target_steps", "harvest_steps")},
            "last_action_counts_mean": np.mean([c["action_counts_last"] for c in curve], axis=0).tolist(),
            "last_entropy_mean": float(np.mean([c["entropy"][-1] for c in curve if c["entropy"][-1] is not None])),
            "first_entropy_mean": float(np.mean([c["entropy"][0] for c in curve if c["entropy"][0] is not None])),
            "curves": curve,
        }
    out["training_summary_by_condition"] = summary

    # normalizer / clipping diagnostics from checkpoints and raw episodes
    norm_rows = []
    for cond in sorted(by_cond):
        for seed in range(951001, 951009):
            path = RESULTS_DIR / "stage5_checkpoints" / cond / f"seed{seed}.pt"
            ck = torch.load(path, map_location="cpu", weights_only=False)
            n = ck["normalizer"]
            mean = np.asarray(n["total"]) / max(1, n["count"])
            var = np.maximum(np.asarray(n["total_sq"]) / max(1, n["count"]) - mean ** 2, 0)
            std = np.sqrt(var)
            std_eff = np.where(std < 1e-6, 1.0, std)
            # apply to first raw episode obs at d6 C1
            d = np.load(RESULTS_DIR / "stage5_eval_raw" / cond / f"seed{seed}" / "d6_C1.npz")
            obs = d["obs_input"].astype(np.float64)
            normed = np.clip((obs - mean) / std_eff, -10, 10)
            clip_frac = float(np.mean(np.abs(normed) >= 9.999))
            # fraction of features with near-zero std (<1e-6)
            flat = int(np.sum(std < 1e-6))
            norm_rows.append({
                "condition": cond, "seed": seed, "clip_fraction_C1": clip_frac,
                "n_zero_std_features": flat,
                "n_features": int(ck["obs_dim"]),
                "mean_std_nonzero": float(np.mean(std[std >= 1e-6])) if np.any(std >= 1e-6) else 0.0,
            })
    out["normalization_diagnostics"] = norm_rows
    return out


def main():
    print("Running Investigation A...", flush=True)
    A = investigate_A(); write_json(OUT / "investigation_A_observation.json", A)
    print("Running Investigation B...", flush=True)
    B = investigate_B(); write_json(OUT / "investigation_B_policy.json", B)
    print("Running Investigation C...", flush=True)
    C = investigate_C(); write_json(OUT / "investigation_C_reward.json", C)
    print("Running Investigation D...", flush=True)
    D = investigate_D(); write_json(OUT / "investigation_D_learning.json", D)
    print("done", flush=True)


if __name__ == "__main__":
    main()
