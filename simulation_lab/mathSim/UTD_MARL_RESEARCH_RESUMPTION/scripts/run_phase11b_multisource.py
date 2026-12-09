"""
run_phase11b_multisource.py
===========================

PHASE 11B — Natural Multi-Source Structure Generation (isolated N1 investigation).

Registered spec : ../PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md  (v1.1, pre-registered)
Depends on      : ../PHASE11A_EXISTING_FIELD_CHARACTERIZATION_REPORT.md (recommendation A)

QUESTION (Part 1)
-----------------
Can normal UTD substrate dynamics PRESERVE multiple independently conditioned spatial traces,
rather than collapsing them into one dominant hotspot?

Two SEPARATE hypotheses -> two separate verdicts (never merged):
  * 11B-1  structure preservation      = AC1 (multiple peaks) + AC3 (persistence)
  * 11B-2  neighbourhood non-redundancy = AC2 (same-M / different-neighbourhood)
  * AC4    physical validity (integrity reductions R-0 / R-1 / R-2)

APPARATUS (Part 3) — everything below is FROZEN and unchanged
  * substrate  : java_faithful_substrate (5 fields + 6 accumulators + transport), zero-divergence
  * grid       : 16x16 (single cells), interior row y=8 (diagonal P4 uses (5,5)&(11,11))
  * impulse    : FaithfulMARLEnv.step HARVEST path, impulse_magnitude = 0.037 (never varied)
  * readout    : OFF (raw field observed; no SCFR, no coupling)
  * conditioning: two agents HARVEST at their fixed site every step -> equal effort E=300/site
  * timeline   : concurrent T_c=300 + T_r=100 = 400 (16 windows) ; sequential C1 = 700 (28 windows)
  * window     : M-field dumped every dw=25 steps

RUNS (Part 8, <=5): P1,P2,P3,P4 (concurrent) + C1 (sequential).  One determinism re-execution of
P1 is used ONLY as an integrity check (identical trace; produces no new measurement).

OUTPUT: phase11b_multisource.json + phase11b_multisource.log  (written once at end-of-run)
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import FaithfulMARLEnv, HARVEST, REST  # noqa: E402
from phase10_scfr_env import Phase10SCFREnv, memory_gradient_field  # noqa: E402

try:
    from compare_parity import load as _load_parity_csv  # noqa: E402
except Exception:  # pragma: no cover
    _load_parity_csv = None

# --------------------------------------------------------------------------------------------------
# Frozen constants (Part 3 / Part 5 / Appendix) — MUST NOT be changed after execution begins
# --------------------------------------------------------------------------------------------------
W, H = 16, 16
T_C = 300                 # conditioning phase (steps)
T_R = 100                 # rest phase (steps)
T_CONCURRENT = T_C + T_R  # 400
T_SEQUENTIAL = 2 * T_C + T_R  # 700  (owner amendment D)
DW = 25                   # window stride (M-field dump)
IMPULSE = 0.037           # unchanged impulse magnitude

THETA_TRACE = 1e-3        # trace-occupancy threshold (reported)
THETA_OCC = 1e-6          # plume-occupancy threshold
THETA_PEAK = 1e-3         # minimum peak height
TOL_M_FRAC = 0.05         # tol_M = 0.05 * max(M_w)
TOL_H_FRAC = 0.10         # tol_h = max(0.10 * mean(g over occ), 5e-3)
TOL_H_FLOOR = 5e-3
K_PERSIST = 4             # consecutive stable windows required (AC3)

# Condition matrix (Part 4)
CONDITIONS = {
    "P1": {"sites": [(6, 8), (10, 8)], "layout": "horizontal", "chebyshev": 4, "euclidean": 4.00,
           "role": "primary", "sequential": False},
    "P2": {"sites": [(5, 8), (11, 8)], "layout": "horizontal", "chebyshev": 6, "euclidean": 6.00,
           "role": "primary", "sequential": False},
    "P3": {"sites": [(4, 8), (12, 8)], "layout": "horizontal", "chebyshev": 8, "euclidean": 8.00,
           "role": "primary", "sequential": False},
    "P4": {"sites": [(5, 5), (11, 11)], "layout": "diagonal", "chebyshev": 6, "euclidean": 8.49,
           "role": "orientation", "sequential": False},
    "C1": {"sites": [(5, 8), (11, 8)], "layout": "horizontal", "chebyshev": 6, "euclidean": 6.00,
           "role": "sequential_control", "sequential": True},
}

STATE_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                "transport", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                "activationExposure", "flowExposure", "extentE")


# --------------------------------------------------------------------------------------------------
# Small numerical helpers (scipy-free)
# --------------------------------------------------------------------------------------------------
def _rankdata(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(n, dtype=np.float64)
    ranks[order] = np.arange(1, n + 1, dtype=np.float64)
    s = x[order]
    i = 0
    while i < n:
        j = i
        while j + 1 < n and s[j + 1] == s[i]:
            j += 1
        if j > i:
            avg = (i + 1 + j + 1) / 2.0
            ranks[order[i:j + 1]] = avg
        i = j + 1
    return ranks


def _pearson(a, b) -> float:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if a.size < 2:
        return 0.0
    a = a - a.mean()
    b = b - b.mean()
    den = np.sqrt(float((a * a).sum()) * float((b * b).sum()))
    return float((a * b).sum() / den) if den > 0.0 else 0.0


def _spearman(a, b) -> float:
    return _pearson(_rankdata(a), _rankdata(b))


def _r2_on_rank(x_scores, y_vals, deg: int = 3) -> float:
    """R^2 of the cubic fit  y ~ rank(x)  (owner-specified redundancy residual)."""
    x_scores = np.asarray(x_scores, dtype=np.float64)
    y_vals = np.asarray(y_vals, dtype=np.float64)
    if x_scores.size < deg + 1:
        return 1.0
    rk = _rankdata(x_scores)
    coeffs = np.polyfit(rk, y_vals, deg)
    pred = np.polyval(coeffs, rk)
    ss_res = float(((y_vals - pred) ** 2).sum())
    ss_tot = float(((y_vals - y_vals.mean()) ** 2).sum())
    if ss_tot <= 0.0:
        return 1.0 if ss_res == 0.0 else 0.0
    return float(1.0 - ss_res / ss_tot)


def _line_cells(x0, y0, x1, y1):
    """Integer Bresenham cell path between two peaks."""
    cells = []
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx = 1 if x1 >= x0 else -1
    sy = 1 if y1 >= y0 else -1
    err = dx - dy
    x, y = x0, y0
    while True:
        cells.append((x, y))
        if x == x1 and y == y1:
            break
        e2 = 2 * err
        if e2 > -dy:
            err -= dy
            x += sx
        if e2 < dx:
            err += dx
            y += sy
    return cells


def peak_set(M: np.ndarray, theta_peak: float):
    """Strict local maxima: M>theta_peak and M >= all in-grid Moore neighbours."""
    peaks = []
    for y in range(H):
        for x in range(W):
            v = float(M[y, x])
            if v <= theta_peak:
                continue
            is_pk = True
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    ny, nx = y + dy, x + dx
                    if 0 <= ny < H and 0 <= nx < W and float(M[ny, nx]) > v:
                        is_pk = False
                        break
                if not is_pk:
                    break
            if is_pk:
                peaks.append({"M": v, "x": int(x), "y": int(y)})
    peaks.sort(key=lambda p: -p["M"])
    return peaks


def _chebyshev(p, q):
    return max(abs(p["x"] - q["x"]), abs(p["y"] - q["y"]))


def _euclidean(p, q):
    return float(np.hypot(p["x"] - q["x"], p["y"] - q["y"]))


def _interior(x, y):
    """Not on the perimeter and not within 1 cell of a wall."""
    return (2 <= x <= W - 3) and (2 <= y <= H - 3)


def analyze_window(M: np.ndarray, sites) -> dict:
    """All Part-5 measurements for a single M field."""
    mx = float(M.max())
    tol_M = TOL_M_FRAC * mx
    g = memory_gradient_field(M)
    occ_mask = M > THETA_OCC
    occ = np.argwhere(occ_mask)  # (row=y, col=x)
    occ_vals = M[occ_mask]
    occ_g = g[occ_mask]
    mean_g_occ = float(occ_g.mean()) if occ_g.size else 0.0
    tol_h = max(TOL_H_FRAC * mean_g_occ, TOL_H_FLOOR)

    out = {
        "M_max": mx,
        "M_sum": float(M.sum()),
        "n_occ": int(occ_mask.sum()),
        "n_trace": int((M > THETA_TRACE).sum()),
        "mean_g_occ": mean_g_occ,
        "tol_M": float(tol_M),
        "tol_h": float(tol_h),
    }

    # ---- peaks / comparability / saddle (AC1 terms) ----
    peaks = peak_set(M, THETA_PEAK)
    out["peaks"] = peaks
    out["n_peaks"] = len(peaks)
    r = None
    sep_cheb = sep_eucl = None
    saddle_ratio = None
    ac1_token = False
    if len(peaks) >= 2:
        p1, p2 = peaks[0], peaks[1]
        r = min(p1["M"], p2["M"]) / max(p1["M"], p2["M"]) if max(p1["M"], p2["M"]) > 0 else 0.0
        sep_cheb = _chebyshev(p1, p2)
        sep_eucl = _euclidean(p1, p2)
        line = _line_cells(p1["x"], p1["y"], p2["x"], p2["y"])
        saddle = min(float(M[y, x]) for (x, y) in line)
        saddle_ratio = saddle / min(p1["M"], p2["M"]) if min(p1["M"], p2["M"]) > 0 else 1.0
        ac1_token = bool(r >= 0.5 and sep_cheb >= 2 and saddle_ratio <= 0.5)
    out.update({
        "peak_ratio_r": r,
        "peak_sep_chebyshev": sep_cheb,
        "peak_sep_euclidean": sep_eucl,
        "saddle_ratio": saddle_ratio,
        "ac1_token": ac1_token,
    })

    # ---- same-M / different-neighbourhood pairs (AC2 terms) ----
    qualifying = []
    near = []
    max_dg = 0.0
    n = occ.shape[0]
    for i in range(n):
        yi, xi = int(occ[i, 0]), int(occ[i, 1])
        for j in range(i + 1, n):
            yj, xj = int(occ[j, 0]), int(occ[j, 1])
            if abs(float(M[yi, xi]) - float(M[yj, xj])) <= tol_M:
                dg = abs(float(g[yi, xi]) - float(g[yj, xj]))
                max_dg = max(max_dg, dg)
                rec = {
                    "a": [xi, yi], "b": [xj, yj],
                    "M_a": float(M[yi, xi]), "M_b": float(M[yj, xj]),
                    "g_a": float(g[yi, xi]), "g_b": float(g[yj, xj]),
                    "abs_dg": dg,
                }
                if dg >= tol_h:
                    qualifying.append(rec)
                elif dg >= 0.5 * tol_h:
                    near.append(rec)
    # source association + boundary survival for qualifying pairs
    for rec in qualifying:
        for key in ("a", "b"):
            cx, cy = rec[key]
            dA = float(np.hypot(cx - sites[0][0], cy - sites[0][1]))
            dB = float(np.hypot(cx - sites[1][0], cy - sites[1][1]))
            rec[f"dist_A_{key}"] = dA
            rec[f"dist_B_{key}"] = dB
            rec[f"source_{key}"] = "A" if dA < dB else ("B" if dB < dA else "tie")
        rec["both_interior"] = bool(_interior(*rec["a"]) and _interior(*rec["b"]))

    surv_pairs = [rec for rec in qualifying if rec["both_interior"]]
    out.update({
        "n_qualifying_pairs": len(qualifying),
        "n_near_pairs": len(near),
        "max_abs_dg": float(max_dg),
        "qualifying_pairs": qualifying[:40],
        "near_pairs": near[:40],
        "n_qualifying_pairs_interior": len(surv_pairs),
    })

    # ---- redundancy (spearman + cubic R^2 on rank(M)) ----
    if occ_vals.size >= 2:
        sp = _spearman(occ_vals, occ_g)
        r2 = _r2_on_rank(occ_vals, occ_g, deg=3)
    else:
        sp, r2 = 0.0, 1.0
    out["spearman_M_g"] = float(sp)
    out["r2_g_on_rankM_cubic"] = float(r2)
    out["frac_h_var_unexplained_by_M"] = float(max(0.0, 1.0 - r2))

    return out


# --------------------------------------------------------------------------------------------------
# Condition runner (two fixed sites, normal HARVEST impulse path, readout OFF)
# --------------------------------------------------------------------------------------------------
def _digest_array(a: np.ndarray) -> str:
    h = hashlib.sha256()
    for v in np.asarray(a, dtype=np.float64).ravel():
        h.update(f"{v:.17g}".encode())
    return h.hexdigest()


def _digest_state(states: dict) -> str:
    h = hashlib.sha256()
    for pos in sorted(states.keys()):
        st = states[pos]
        for f in STATE_FIELDS:
            h.update(f"{float(getattr(st, f)):.17g}".encode())
    return h.hexdigest()


def run_condition(cond_id: str, seed: int = 0) -> dict:
    cfg = CONDITIONS[cond_id]
    sites = cfg["sites"]
    T = T_SEQUENTIAL if cfg["sequential"] else T_CONCURRENT
    env = Phase10SCFREnv(grid_size=(W, H), n_agents=2, max_steps=T, seed=seed)  # scfr OFF
    env.reset()
    env.pos = [tuple(sites[0]), tuple(sites[1])]  # fixed sites (interior-row placement)

    def schedule(i: int):
        if not cfg["sequential"]:
            return [HARVEST, HARVEST] if i < T_C else [REST, REST]
        if i < T_C:              # A-formation
            return [HARVEST, REST]
        if i < 2 * T_C:          # B-formation
            return [REST, HARVEST]
        return [REST, REST]      # rest

    window_steps = list(range(DW, T + 1, DW))
    wt = set(window_steps)
    fields = []
    n_impulse_A = n_impulse_B = 0
    for step_i in range(T):
        acts = schedule(step_i)
        if acts[0] == HARVEST:
            n_impulse_A += 1
        if acts[1] == HARVEST:
            n_impulse_B += 1
        env.step(acts)
        if (step_i + 1) in wt:
            fields.append(env.real_M_field().copy())

    final_states = {p: st.copy() for p, st in env.grid.states.items()}
    digest = hashlib.sha256(
        ("|".join(_digest_array(M) for M in fields) + "|" + _digest_state(final_states)).encode()
    ).hexdigest()

    return {
        "cond_id": cond_id,
        "sites": [list(s) for s in sites],
        "layout": cfg["layout"],
        "chebyshev_theory": cfg["chebyshev"],
        "euclidean_theory": cfg["euclidean"],
        "role": cfg["role"],
        "T": T,
        "n_windows": len(fields),
        "window_steps": window_steps,
        "fields": fields,
        "final_states": final_states,
        "digest": digest,
        "n_impulse_A": n_impulse_A,
        "n_impulse_B": n_impulse_B,
        "peak_M_overall": float(max(M.max() for M in fields)),
    }


def phase_windows(cond_id: str) -> dict:
    """Map windows to formation / coexistence / decay (Part 6a)."""
    cfg = CONDITIONS[cond_id]
    if not cfg["sequential"]:
        return {
            "formation": list(range(1, 13)),      # windows ending in [0,300)
            "coexistence": [12],                  # end of conditioning (~T_c)
            "decay": list(range(13, 17)),         # rest [300,400]
        }
    return {
        "A_formation": list(range(1, 13)),        # [0,300)
        "B_formation": list(range(13, 25)),       # [300,600)
        "coexistence": [24],                      # end of conditioning (~2*T_c)
        "decay": list(range(25, 29)),             # rest [600,700]
    }


# --------------------------------------------------------------------------------------------------
# Integrity reductions (AC4)
# --------------------------------------------------------------------------------------------------
def r0_port_identity() -> dict:
    """Re-assert the frozen port's Java-reference parity from the stored trajectory CSVs."""
    here = os.path.dirname(os.path.abspath(__file__))
    ref_dir = os.path.join(here, "java_ref", "out")
    scenarios = ["mining", "sparse", "stress", "stable"]
    if _load_parity_csv is None:
        return {"status": "NOT RE-ASSERTED (loader unavailable)",
                "parity_report_ref": "parity_report.txt (0.000e+00)"}
    overall = 0.0
    per = {}
    for sc in scenarios:
        jp = os.path.join(ref_dir, f"java_traj_{sc}.csv")
        pp = os.path.join(here, f"py_traj_{sc}.csv")
        if not (os.path.exists(jp) and os.path.exists(pp)):
            per[sc] = "MISSING"
            continue
        j = _load_parity_csv(jp)
        p = _load_parity_csv(pp)
        if set(j) != set(p):
            per[sc] = "KEY_MISMATCH"
            continue
        md = 0.0
        for k in j:
            for a, b in zip(j[k], p[k]):
                md = max(md, abs(a - b))
        per[sc] = md
        overall = max(overall, md)
    return {
        "status": "PASS" if overall == 0.0 else "FAIL",
        "overall_max_abs_delta": overall,
        "per_scenario": per,
        "comparison": "python port vs java_ref/out (stored reference trajectories)",
    }


def r1_single_source_reduction() -> dict:
    """Two-agent runner with site B inactive must bit-match a direct n_agents=1 run at site A.

    Exact terms (owner amendment C): seed=0, fresh reset, A=HARVEST on [0,T_c) then rest,
    B=REST always, one env.step per timestep, windows every dw=25, compared at matched windows
    over ALL cells and ALL state fields -> max|delta| must be 0.0.
    """
    siteA, siteB = (5, 8), (11, 8)
    T = T_CONCURRENT

    def schedule1(i):
        return HARVEST if i < T_C else REST

    # --- run 1: two agents, B inactive ---
    e2 = FaithfulMARLEnv(grid_size=(W, H), n_agents=2, max_steps=T, seed=0)
    e2.reset()
    e2.pos = [siteA, siteB]
    f2 = []
    ws = set(range(DW, T + 1, DW))
    for i in range(T):
        e2.step([schedule1(i), REST])
        if (i + 1) in ws:
            f2.append({p: st.copy() for p, st in e2.grid.states.items()})

    # --- run 2: single agent ---
    e1 = FaithfulMARLEnv(grid_size=(W, H), n_agents=1, max_steps=T, seed=0)
    e1.reset()
    e1.pos = [siteA]
    f1 = []
    for i in range(T):
        e1.step([schedule1(i)])
        if (i + 1) in ws:
            f1.append({p: st.copy() for p, st in e1.grid.states.items()})

    d_field = 0.0
    d_res = 0.0
    d_extra = 0.0
    n_cmp = 0
    for s1, s2 in zip(f1, f2):
        for pos in s1:
            a, b = s1[pos], s2[pos]
            for fl in STATE_FIELDS:
                d_field = max(d_field, abs(float(getattr(a, fl)) - float(getattr(b, fl))))
                n_cmp += 1
            d_extra = max(d_extra, abs(float(getattr(a, "externalInput")) - float(getattr(b, "externalInput"))))
        d_res = max(d_res, float(np.max(np.abs(e1.resource - e2.resource))))

    return {
        "status": "PASS" if (d_field == 0.0 and d_res == 0.0) else "FAIL",
        "max_field_delta": d_field,
        "max_resource_delta": d_res,
        "max_externalInput_delta": d_extra,
        "n_field_comparisons": n_cmp,
        "windows": len(f1),
    }


def r2_zero_impulse_noop() -> dict:
    """With ZERO impulses (all REST), the field must stay at the initial state."""
    e = FaithfulMARLEnv(grid_size=(W, H), n_agents=2, max_steps=120, seed=0)
    e.reset()
    e.pos = [(5, 8), (11, 8)]
    T = 120
    for _ in range(T):
        e.step([REST, REST])
    d = 0.0
    for pos, st in e.grid.states.items():
        ref = {"activation": 0.0, "memory": 0.0, "fieldDepth": 0.0, "baseline": 0.0,
               "transport": 0.0, "memoryTimerSeconds": 0.0, "stabilityTimerSeconds": 0.0,
               "burstEwma": 0.0, "activationExposure": 0.0, "flowExposure": 0.0,
               "extentE": 0.0, "structuralResistance": 0.5}
        for fl, v0 in ref.items():
            d = max(d, abs(float(getattr(st, fl)) - v0))
    return {"status": "PASS" if d == 0.0 else "FAIL", "max_delta_from_initial": d, "steps": T}


# --------------------------------------------------------------------------------------------------
def main():
    t_start = 0.0
    import time as _time
    t_start = _time.time()
    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    log("=" * 118)
    log("PHASE 11B — Natural Multi-Source Structure Generation (N1 isolation) — PRE-REGISTERED v1.1")
    log("=" * 118)

    out = {
        "protocol": "PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md",
        "protocol_version": "1.1",
        "config": {
            "grid": [W, H], "impulse_magnitude": IMPULSE,
            "T_c": T_C, "T_r": T_R, "T_concurrent": T_CONCURRENT, "T_sequential": T_SEQUENTIAL,
            "dw": DW, "theta_trace": THETA_TRACE, "theta_occ": THETA_OCC, "theta_peak": THETA_PEAK,
            "tol_M_frac_of_max": TOL_M_FRAC, "tol_h_frac_of_mean_g": TOL_H_FRAC,
            "tol_h_floor": TOL_H_FLOOR, "K_persist": K_PERSIST,
            "conditions": {k: {"sites": [list(s) for s in v["sites"]], "layout": v["layout"],
                               "chebyshev": v["chebyshev"], "euclidean": v["euclidean"],
                               "role": v["role"], "sequential": v["sequential"]}
                           for k, v in CONDITIONS.items()},
        },
    }

    # ==============================================================================================
    # INTEGRITY REDUCTIONS (must PASS before measurements are trusted)
    # ==============================================================================================
    log("\n[INTEGRITY] reductions R-0 / R-1 / R-2 ...")
    r0 = r0_port_identity()
    r1 = r1_single_source_reduction()
    r2 = r2_zero_impulse_noop()
    out["integrity"] = {"R0_port_identity": r0, "R1_single_source_reduction": r1,
                        "R2_zero_impulse_noop": r2}
    log(f"  R-0 port identity       : {r0['status']}  (overall max|delta|="
        f"{r0.get('overall_max_abs_delta', 'n/a')})")
    log(f"  R-1 single-source reduce: {r1['status']}  (max field delta={r1['max_field_delta']:.3e}, "
        f"res={r1['max_resource_delta']:.3e}, {r1['n_field_comparisons']} comparisons)")
    log(f"  R-2 zero-impulse no-op  : {r2['status']}  (max delta from initial={r2['max_delta_from_initial']:.3e})")

    integrity_ok = bool(r0["status"] == "PASS" and r1["status"] == "PASS" and r2["status"] == "PASS")
    if not integrity_ok:
        out["ABORTED"] = "INTEGRITY FAILURE — measurements not trusted"
        log("\n*** INTEGRITY FAILURE -> STOP, report, do not measure (AC4). ***")
        _write(out, log_lines)
        return

    # ==============================================================================================
    # PRODUCER RUNS  (P1-P4 concurrent + C1 sequential ; <=5 runs)
    # ==============================================================================================
    log("\n[RUNS] two-source concurrent P1-P4 + sequential C1 ...")
    conditions_out = {}
    for cid in ("P1", "P2", "P3", "P4", "C1"):
        t0 = _time.time()
        res = run_condition(cid)
        fields = res.pop("fields")
        final_states = res.pop("final_states")
        per_window = [analyze_window(M, CONDITIONS[cid]["sites"]) for M in fields]
        res["peak_M_window1"] = float(fields[0].max())
        res["M_maps"] = [[[float(fields[w][y, x]) for x in range(W)] for y in range(H)]
                         for w in range(len(fields))]
        res["per_window"] = per_window
        res["phase_windows"] = phase_windows(cid)
        conditions_out[cid] = res
        log(f"  {cid}: T={res['T']} windows={res['n_windows']} peak_M={res['peak_M_overall']:.5f} "
            f"impulses(A,B)=({res['n_impulse_A']},{res['n_impulse_B']}) digest={res['digest'][:12]} "
            f"[{_time.time()-t0:.1f}s]")

    # determinism re-execution (integrity-only; identical trace, no new measurement)
    rerun = run_condition("P1")
    determ_ok = bool(rerun["digest"] == conditions_out["P1"]["digest"])
    out["determinism_P1"] = {
        "digest_1": conditions_out["P1"]["digest"],
        "digest_2": rerun["digest"],
        "identical": determ_ok,
        "note": "integrity-only re-execution; identical trace; not a new producer run",
    }
    log(f"  determinism re-exec P1 : {'IDENTICAL' if determ_ok else 'DIVERGED'} "
        f"(digest {conditions_out['P1']['digest'][:12]})")

    # ==============================================================================================
    # ACCEPTANCE CRITERIA
    # ==============================================================================================
    log("\n[CRITERIA] evaluating AC1 / AC2 / AC3 (per window + final) ...")

    def evaluate(cid):
        c = conditions_out[cid]
        pw = c["per_window"]
        final = pw[-1]
        ph = c["phase_windows"]

        def phase_summary(name, wlist):
            idx = [w - 1 for w in wlist if 1 <= w <= len(pw)]
            toks = [pw[i] for i in idx]
            ac1_hits = [i for i in idx if pw[i]["ac1_token"]]
            ratios = [pw[i]["peak_ratio_r"] for i in idx if pw[i]["peak_ratio_r"] is not None]
            saddles = [pw[i]["saddle_ratio"] for i in idx if pw[i]["saddle_ratio"] is not None]
            return {
                "windows": wlist,
                "n_ac1_pass_windows": len(ac1_hits),
                "max_peak_ratio": max(ratios) if ratios else None,
                "min_saddle_ratio": min(saddles) if saddles else None,
                "max_n_peaks": max((pw[i]["n_peaks"] for i in idx), default=0),
                "ac1_present": bool(len(ac1_hits) > 0),
            }

        phases = {name: phase_summary(name, wl) for name, wl in ph.items()}

        # AC1: final window PASS + retained across-window confirmation
        ac1_final = bool(final["ac1_token"])
        ac1_any = bool(any(pw[i]["ac1_token"] for i in range(len(pw))))
        ac1_pass = bool(ac1_final and ac1_any)

        # AC3: persistence — 2-peak set (locations +-1, r>=0.5, saddle<=0.5) over >=K consecutive windows
        run_len = 0
        best_run = 0
        best_span = None
        cur_start = None
        prev_peaks = None
        for i in range(len(pw)):
            ok = pw[i]["ac1_token"]
            if ok and prev_peaks is not None:
                p11, p12 = pw[i]["peaks"][0], pw[i]["peaks"][1]
                loc_ok = (abs(p11["x"] - prev_peaks[0][0]) <= 1
                          and abs(p11["y"] - prev_peaks[0][1]) <= 1
                          and abs(p12["x"] - prev_peaks[1][0]) <= 1
                          and abs(p12["y"] - prev_peaks[1][1]) <= 1)
                ok = ok and loc_ok
            if ok:
                if run_len == 0:
                    cur_start = i + 1
                run_len += 1
                if run_len > best_run:
                    best_run = run_len
                    best_span = [cur_start, i + 1]
                prev_peaks = [(pw[i]["peaks"][0]["x"], pw[i]["peaks"][0]["y"]),
                              (pw[i]["peaks"][1]["x"], pw[i]["peaks"][1]["y"])]
            else:
                run_len = 0
                prev_peaks = None
        ac3_pass = bool(best_run >= K_PERSIST)

        # AC2: >=1 qualifying same-M pair AND R^2 < 0.90 (final window); per-window reported
        ac2_final = bool(final["n_qualifying_pairs"] >= 1 and final["r2_g_on_rankM_cubic"] < 0.90)
        ac2_any = bool(any(pw[i]["n_qualifying_pairs"] >= 1 for i in range(len(pw))))
        ac2_pass = ac2_final
        # robustness: does the result survive boundary exclusion + support multiple sources?
        surv = final["n_qualifying_pairs_interior"]
        srcs = set()
        for rec in final["qualifying_pairs"]:
            srcs.add(rec.get("source_a"))
            srcs.add(rec.get("source_b"))
        ac2_robust = {
            "n_qualifying_final": final["n_qualifying_pairs"],
            "n_near_final": final["n_near_pairs"],
            "max_abs_dg_final": final["max_abs_dg"],
            "n_qualifying_interior_final": surv,
            "sources_represented": sorted(str(s) for s in srcs),
            "survives_boundary_exclusion": bool(surv >= 1),
        }

        return {
            "per_window_summary": {
                "n_ac1_pass_windows": sum(1 for w in pw if w["ac1_token"]),
                "n_peaks_per_window": [w["n_peaks"] for w in pw],
                "peak_ratio_r_per_window": [w["peak_ratio_r"] for w in pw],
                "saddle_ratio_per_window": [w["saddle_ratio"] for w in pw],
                "spearman_per_window": [w["spearman_M_g"] for w in pw],
                "r2_per_window": [w["r2_g_on_rankM_cubic"] for w in pw],
                "n_qualifying_pairs_per_window": [w["n_qualifying_pairs"] for w in pw],
            },
            "phases": phases,
            "AC1": {"final_window_pass": ac1_final, "any_window_pass": ac1_any,
                    "final_n_peaks": final["n_peaks"], "final_peak_ratio": final["peak_ratio_r"],
                    "final_saddle_ratio": final["saddle_ratio"],
                    "final_sep_chebyshev": final["peak_sep_chebyshev"],
                    "final_sep_euclidean": final["peak_sep_euclidean"],
                    "pass": ac1_pass},
            "AC3": {"best_consecutive_windows": best_run, "span": best_span,
                    "K_persist": K_PERSIST, "pass": ac3_pass},
            "AC2": {"final_window_pass": ac2_final, "any_window_pass": ac2_any,
                    "final_spearman_M_g": final["spearman_M_g"],
                    "final_r2_g_on_rankM_cubic": final["r2_g_on_rankM_cubic"],
                    "final_frac_h_var_unexplained": final["frac_h_var_unexplained_by_M"],
                    "pass": ac2_pass, "robustness": ac2_robust},
        }

    results = {cid: evaluate(cid) for cid in CONDITIONS}

    # ==============================================================================================
    # VERDICTS — two SEPARATE hypotheses + physical validity
    # ==============================================================================================
    concurrent_ids = ["P1", "P2", "P3", "P4"]
    ac1_pass_any_primary = any(results[c]["AC1"]["pass"] for c in concurrent_ids)
    ac3_pass_any_primary = any(results[c]["AC3"]["pass"] for c in concurrent_ids)
    ac1_pass_all_primary = all(results[c]["AC1"]["pass"] for c in concurrent_ids)
    ac3_pass_all_primary = all(results[c]["AC3"]["pass"] for c in concurrent_ids)
    ac2_pass_any_primary = any(results[c]["AC2"]["pass"] for c in concurrent_ids)
    ac2_pass_all_primary = all(results[c]["AC2"]["pass"] for c in concurrent_ids)

    ac4_pass = bool(integrity_ok and determ_ok and IMPULSE == 0.037)

    verdict = {
        "AC4_physical_validity": {
            "pass": ac4_pass,
            "R0": r0["status"], "R1": r1["status"], "R2": r2["status"],
            "impulse_magnitude_unchanged": bool(IMPULSE == 0.037),
            "deterministic_digest_reproduced": determ_ok,
        },
        "HYPOTHESIS_11B1_structure_preservation": {
            "definition": "AC1 (multiple peaks) + AC3 (persistence)",
            "AC1_pass_any_concurrent": ac1_pass_any_primary,
            "AC1_pass_all_concurrent": ac1_pass_all_primary,
            "AC3_pass_any_concurrent": ac3_pass_any_primary,
            "AC3_pass_all_concurrent": ac3_pass_all_primary,
            "verdict": "PASS" if (ac1_pass_any_primary and ac3_pass_any_primary) else "FAIL",
        },
        "HYPOTHESIS_11B2_neighbourhood_non_redundancy": {
            "definition": "AC2 (same-M / different-neighbourhood)",
            "AC2_pass_any_concurrent": ac2_pass_any_primary,
            "AC2_pass_all_concurrent": ac2_pass_all_primary,
            "verdict": "PASS" if ac2_pass_any_primary else "FAIL",
        },
    }
    out["conditions"] = conditions_out
    out["results"] = results
    out["verdict"] = verdict

    # ==============================================================================================
    # CONSOLE REPORT
    # ==============================================================================================
    log("\n" + "=" * 118)
    log("PER-CONDITION RESULTS")
    log("=" * 118)
    log(f"{'cond':>5} {'role':>18} {'windows':>7} {'peakM':>9} {'nPk(fin)':>8} "
        f"{'r(fin)':>7} {'sad(fin)':>8} {'AC1pk':>5} {'AC1#':>4} {'AC3run':>6} "
        f"{'AC2pairs':>8} {'R2':>6}")
    for cid in CONDITIONS:
        r = results[cid]; c = conditions_out[cid]
        a1, a3, a2 = r["AC1"], r["AC3"], r["AC2"]
        log(f"{cid:>5} {CONDITIONS[cid]['role']:>18} {c['n_windows']:>7} "
            f"{c['peak_M_overall']:>9.5f} {a1['final_n_peaks']:>8} "
            f"{(a1['final_peak_ratio'] if a1['final_peak_ratio'] is not None else -1):>7.3f} "
            f"{(a1['final_saddle_ratio'] if a1['final_saddle_ratio'] is not None else -1):>8.3f} "
            f"{str(a1['pass']):>5} {r['per_window_summary']['n_ac1_pass_windows']:>4} "
            f"{a3['best_consecutive_windows']:>6} {a2['robustness']['n_qualifying_final']:>8} "
            f"{a2['final_r2_g_on_rankM_cubic']:>6.3f}")

    log("\n" + "=" * 118)
    log("VERDICTS (independent — NOT collapsed)")
    log("=" * 118)
    log(f"  AC4  physical validity                : {'PASS' if ac4_pass else 'FAIL'}")
    log(f"  11B-1 structure preservation (AC1+AC3): "
        f"{verdict['HYPOTHESIS_11B1_structure_preservation']['verdict']}")
    log(f"       AC1 pass(any concurrent)={ac1_pass_any_primary}  "
        f"AC3 pass(any concurrent)={ac3_pass_any_primary}")
    log(f"  11B-2 neighbourhood non-redundancy(AC2): "
        f"{verdict['HYPOTHESIS_11B2_neighbourhood_non_redundancy']['verdict']}")
    log(f"       AC2 pass(any concurrent)={ac2_pass_any_primary}")

    log("\n  Phase breakdown (formation / coexistence / decay):")
    for cid in CONDITIONS:
        ph = results[cid]["phases"]
        bits = [f"{name}={int(v['ac1_present'])}" for name, v in ph.items()]
        log(f"    {cid}: " + "  ".join(bits))

    log(f"\n  elapsed {_time.time() - t_start:.1f}s")
    _write(out, log_lines)


def _write(out: dict, log_lines):
    here = os.path.dirname(os.path.abspath(__file__))
    # JSON must not carry numpy types
    def _clean(o):
        if isinstance(o, dict):
            return {k: _clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [_clean(v) for v in o]
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        return o

    with open(os.path.join(here, "phase11b_multisource.json"), "w") as f:
        json.dump(_clean(out), f, indent=2)
    with open(os.path.join(here, "phase11b_multisource.log"), "w") as f:
        f.write("\n".join(log_lines) + "\n")
    print(f"\nWrote phase11b_multisource.json + phase11b_multisource.log")


if __name__ == "__main__":
    main()
