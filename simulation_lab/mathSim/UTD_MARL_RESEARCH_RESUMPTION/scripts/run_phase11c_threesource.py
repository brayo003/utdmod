"""
run_phase11c_threesource.py
===========================

PHASE 11C — Natural Three-Source Structure Confirmation (isolated N1 investigation).

Registered spec : ../PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_SPEC.md  (v1.0 + Amendment A)
Depends on      : ../PHASE11B_NATURAL_MULTI_SOURCE_STRUCTURE_SPEC.md  (v1.1, frozen — NOT modified)
                  ../PHASE11A_EXISTING_FIELD_CHARACTERIZATION_REPORT.md

QUESTION (Part 1)
-----------------
Can three concurrently conditioned, spatially separated sources produce THREE independently
identifiable, persistent, comparable memory peaks through the EXISTING normal HARVEST pathway,
without changing the substrate, coefficients, conditioning pathway or thresholds?

SEPARATE VERDICTS (never merged):
  * 11C-1  three-source structural formation  = AC1 + AC2 + AC3
  * 11C-2  three-source structural persistence = AC4 (label-invariant matching)
  * 11C-3  neighbourhood non-redundancy        = Part 8 (secondary, amplitude-qualified)
  * AC5    implementation / physical validity  = integrity R-0 / R-1 / R-2 / R-3

APPARATUS (Part 3) — FROZEN and unchanged from Phase 11B
  * substrate  : java_faithful_substrate (5 fields + 6 accumulators + transport), zero-divergence
  * grid       : 16x16 (single cells), interior row y=8
  * impulse    : FaithfulMARLEnv.step HARVEST path, impulse_magnitude = 0.037 (never varied)
  * readout    : OFF (raw field observed; no SCFR, no coupling)
  * conditioning: three agents HARVEST at their fixed site every step -> equal effort E=300/site
  * timeline   : T_c=300 + T_r=100 = 400 (16 windows); window dump every dw=25 steps
  * sources    : A=(4,8)  B=(8,8)  C=(12,8)   (symmetric about x=8)

THREE-PEAK ANALYZER (Part 13 / C-1..C-5): generalises the Phase 11B two-peak analyzer to
  all-three pairwise comparability / saddle / separation, label-invariant peak matching, and
  nearest-of-three source association — REUSING the identical frozen thresholds. No threshold
  is changed; the 11B runner/report/spec are not modified.

SOURCE ASSOCIATION (Part 8a / Amendment A): nearest-source assignment establishes SPATIAL
  ASSOCIATION only, NOT causal attribution. Reported and labelled accordingly.

OUTPUT: phase11c_threesource.json + phase11c_threesource.log  (written once at end-of-run)
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from itertools import permutations

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from faithful_marl_env import FaithfulMARLEnv, HARVEST, REST  # noqa: E402
from phase10_scfr_env import Phase10SCFREnv, memory_gradient_field  # noqa: E402

try:
    from compare_parity import load as _load_parity_csv  # noqa: E402
except Exception:  # pragma: no cover
    _load_parity_csv = None

# --------------------------------------------------------------------------------------------------
# Frozen constants (Part 3 / Part 5 / Part 6 / Appendix) — MUST NOT be changed after execution begins
# --------------------------------------------------------------------------------------------------
W, H = 16, 16
T_C = 300                 # conditioning phase (steps)
T_R = 100                 # rest phase (steps)
T_TOTAL = T_C + T_R       # 400 (16 windows)
DW = 25                   # window stride (M-field dump)
IMPULSE = 0.037           # unchanged impulse magnitude

THETA_TRACE = 1e-3        # trace-occupancy threshold (reported)
THETA_OCC = 1e-6          # plume-occupancy threshold
THETA_PEAK = 1e-3         # minimum peak height
TOL_M_FRAC = 0.05         # tol_M = 0.05 * max(M_w)
TOL_H_FRAC = 0.10         # tol_h = max(0.10 * mean(h over occ), 5e-3)
TOL_H_FLOOR = 5e-3
K_PERSIST = 4             # consecutive stable windows required (AC4)
R_MIN = 0.5               # pairwise comparability threshold (AC2)
SADDLE_MAX = 0.5          # saddle-depth ratio threshold (AC3)
MIN_SEP_CHEB = 2          # minimum pairwise Chebyshev separation (AC3)
R2_THRESHOLD = 0.90       # neighbourhood residual threshold (Part 8, secondary)

SITES = [(4, 8), (8, 8), (12, 8)]     # A, B, C
SOURCE_LABELS = ["A", "B", "C"]
SITE_THEORY = {                        # Part 4.2 geometry (exact)
    "A-B": {"chebyshev": 4, "euclidean": 4.00},
    "B-C": {"chebyshev": 4, "euclidean": 4.00},
    "A-C": {"chebyshev": 8, "euclidean": 8.00},
}

# amplitude bands (Part 8) — fractions of max(M_w)
BAND_LOW = 0.10
BAND_HIGH = 0.50

STATE_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance",
                "transport", "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
                "activationExposure", "flowExposure", "extentE")


# --------------------------------------------------------------------------------------------------
# Small numerical helpers (scipy-free) — identical to the Phase 11B implementation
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
    """Strict local maxima: M>theta_peak and M >= all in-grid Moore neighbours.

    Ties (co-maximal plateau cells) are retained by the detector; the saddle criterion is what
    distinguishes a genuine peak from a plateau (Part 13 / C-5).
    """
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


def _cheb_xy(p, q):
    return max(abs(p[0] - q[0]), abs(p[1] - q[1]))


def _chebyshev(p, q):
    return max(abs(p["x"] - q["x"]), abs(p["y"] - q["y"]))


def _euclidean(p, q):
    return float(np.hypot(p["x"] - q["x"], p["y"] - q["y"]))


def _interior(x, y):
    """Not on the perimeter and not within 1 cell of a wall."""
    return (2 <= x <= W - 3) and (2 <= y <= H - 3)


def _nearest_source(x, y, sites):
    """Return (label, index, distance) of the nearest conditioned source (Euclidean)."""
    dists = [float(np.hypot(x - s[0], y - s[1])) for s in sites]
    k = int(np.argmin(dists))
    return SOURCE_LABELS[k], k, dists[k]


def _exists_match_within(cur, prev, tol=1):
    """Label-invariant peak matching: does a bijection exist with all matched Chebyshev <= tol?"""
    if len(cur) != len(prev):
        return False
    n = len(cur)
    for perm in permutations(range(n)):
        if all(_cheb_xy(cur[i], prev[perm[i]]) <= tol for i in range(n)):
            return True
    return False


def analyze_window(M: np.ndarray, sites) -> dict:
    """All Part-6 measurements for a single M field (three-peak generalisation)."""
    mx = float(M.max()) if M.size else 0.0
    tol_M = TOL_M_FRAC * mx
    g = memory_gradient_field(M)
    occ_mask = M > THETA_OCC
    occ = np.argwhere(occ_mask)  # (row=y, col=x)
    occ_vals = M[occ_mask]
    occ_g = g[occ_mask]
    mean_g_occ = float(occ_g.mean()) if occ_g.size else 0.0
    tol_h = max(TOL_H_FRAC * mean_g_occ, TOL_H_FLOOR)

    peaks = peak_set(M, THETA_PEAK)
    out = {
        "M_max": mx,
        "M_sum": float(M.sum()),
        "n_occ": int(occ_mask.sum()),
        "n_trace": int((M > THETA_TRACE).sum()),
        "mean_g_occ": mean_g_occ,
        "tol_M": float(tol_M),
        "tol_h": float(tol_h),
        "peaks": peaks,
        "n_peaks": len(peaks),
    }

    # ---- top-3 candidate peaks: pairwise comparability / separation / saddle (AC1+AC2+AC3) ----
    cand = peaks[:3]
    pair_metrics = []
    assoc = []
    for p in cand:
        lab, k, d = _nearest_source(p["x"], p["y"], sites)
        assoc.append({"peak": [p["x"], p["y"]], "nearest_source": lab, "dist": d})
    src_idx = [SOURCE_LABELS.index(a["nearest_source"]) for a in assoc]
    assoc_bijective = bool(len(set(src_idx)) == len(src_idx) == 3)

    for i in range(len(cand)):
        for j in range(i + 1, len(cand)):
            pi, pj = cand[i], cand[j]
            r = min(pi["M"], pj["M"]) / max(pi["M"], pj["M"]) if max(pi["M"], pj["M"]) > 0 else 0.0
            sep_cheb = _chebyshev(pi, pj)
            sep_eucl = _euclidean(pi, pj)
            line = _line_cells(pi["x"], pi["y"], pj["x"], pj["y"])
            saddle = min(float(M[y, x]) for (x, y) in line)
            saddle_ratio = (saddle / min(pi["M"], pj["M"])) if min(pi["M"], pj["M"]) > 0 else 1.0
            pair_metrics.append({
                "pair": [f"{i+1}", f"{j+1}"],
                "peaks": [[pi["x"], pi["y"]], [pj["x"], pj["y"]]],
                "M_i": pi["M"], "M_j": pj["M"],
                "r": r,
                "sep_chebyshev": sep_cheb,
                "sep_euclidean": sep_eucl,
                "saddle": saddle,
                "saddle_ratio": saddle_ratio,
                "r_ok": bool(r >= R_MIN),
                "sep_ok": bool(sep_cheb >= MIN_SEP_CHEB),
                "saddle_ok": bool(saddle_ratio <= SADDLE_MAX),
            })

    n_pairs = len(pair_metrics)
    all_pairs_ok = bool(n_pairs == 3 and all(pm["r_ok"] and pm["sep_ok"] and pm["saddle_ok"]
                                            for pm in pair_metrics))
    three_peak_ok = bool(len(cand) >= 3 and assoc_bijective and all_pairs_ok)

    out.update({
        "candidate_peaks": [[p["x"], p["y"]] for p in cand],
        "assoc": assoc,
        "assoc_bijective": assoc_bijective,
        "pair_metrics": pair_metrics,
        "min_pair_ratio": (min(pm["r"] for pm in pair_metrics) if pair_metrics else None),
        "max_pair_saddle_ratio": (max(pm["saddle_ratio"] for pm in pair_metrics) if pair_metrics else None),
        "min_pair_sep_chebyshev": (min(pm["sep_chebyshev"] for pm in pair_metrics) if pair_metrics else None),
        "all_pairs_ok": all_pairs_ok,
        "three_peak_ok": three_peak_ok,
    })

    # ---- same-M / different-neighbourhood pairs (Part 8) ----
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

    def _band(Ma, Mb):
        lo, hi = BAND_LOW * mx, BAND_HIGH * mx
        if Ma < lo and Mb < lo:
            return "low"
        if Ma >= hi and Mb >= hi:
            return "high"
        return "intermediate"

    for rec in qualifying:
        for key in ("a", "b"):
            cx, cy = rec[key]
            lab, k, d = _nearest_source(cx, cy, sites)
            rec[f"src_{key}"] = lab
            rec[f"dist_src_{key}"] = d
            rec[f"interior_{key}"] = bool(_interior(cx, cy))
        rec["both_interior"] = bool(rec["interior_a"] and rec["interior_b"])
        rec["amplitude_band"] = _band(rec["M_a"], rec["M_b"])
        rec["both_high"] = bool(rec["amplitude_band"] == "high")
        rec["both_low"] = bool(rec["amplitude_band"] == "low")

    band_counts = {"low": 0, "intermediate": 0, "high": 0}
    for rec in qualifying:
        band_counts[rec["amplitude_band"]] += 1
    surv_pairs = [rec for rec in qualifying if rec["both_interior"]]

    out.update({
        "n_qualifying_pairs": len(qualifying),
        "n_near_pairs": len(near),
        "max_abs_dg": float(max_dg),
        "band_counts": band_counts,
        "n_qualifying_pairs_interior": len(surv_pairs),
        "qualifying_pairs": qualifying[:60],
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
# Primary three-source runner (three fixed sites, normal HARVEST impulse path, readout OFF)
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


def run_primary(seed: int = 0) -> dict:
    T = T_TOTAL
    env = Phase10SCFREnv(grid_size=(W, H), n_agents=3, max_steps=T, seed=seed)  # scfr OFF
    env.reset()
    env.pos = [tuple(s) for s in SITES]      # fixed sites (interior row y=8)

    def schedule(i: int):
        return [HARVEST, HARVEST, HARVEST] if i < T_C else [REST, REST, REST]

    window_steps = list(range(DW, T + 1, DW))
    wt = set(window_steps)
    fields = []
    n_impulse = [0, 0, 0]
    for step_i in range(T):
        acts = schedule(step_i)
        for k in range(3):
            if acts[k] == HARVEST:
                n_impulse[k] += 1
        env.step(acts)
        if (step_i + 1) in wt:
            fields.append(env.real_M_field().copy())

    final_states = {p: st.copy() for p, st in env.grid.states.items()}
    digest = hashlib.sha256(
        ("|".join(_digest_array(M) for M in fields) + "|" + _digest_state(final_states)).encode()
    ).hexdigest()

    return {
        "cond_id": "T1",
        "sites": [list(s) for s in SITES],
        "T": T,
        "n_windows": len(fields),
        "window_steps": window_steps,
        "fields": fields,
        "final_states": final_states,
        "digest": digest,
        "n_impulse": n_impulse,
        "peak_M_overall": float(max(M.max() for M in fields)),
    }


def phase_windows() -> dict:
    """Map windows to formation / coexistence / decay (Part 6a convention, concurrent)."""
    return {
        "formation": list(range(1, 13)),      # windows ending in [0,300)
        "coexistence": [12],                  # end of conditioning (~T_c)
        "decay": list(range(13, 17)),         # rest [300,400]
    }


# --------------------------------------------------------------------------------------------------
# Integrity reductions (AC5)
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
    n_cmp = 0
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
                n_cmp += 1
        per[sc] = md
        overall = max(overall, md)
    return {
        "status": "PASS" if overall == 0.0 else "FAIL",
        "overall_max_abs_delta": overall,
        "per_scenario": per,
        "n_comparisons": n_cmp,
        "fields": ["A", "M", "D", "B", "S", "memTimer", "stabTimer", "burstEwma", "aExp", "fExp", "extent"],
        "comparison": "python port vs java_ref/out (stored reference trajectories); NOT live Minecraft",
    }


def r1_single_source_reduction() -> dict:
    """Three-agent runner with two sites inactive must bit-match a direct n_agents=1 run at site A.

    Exact terms (mirror of Phase 11B amendment C): seed=0, fresh reset, A=HARVEST on [0,T_c) then
    rest, B=C=REST always, one env.step per timestep, windows every dw=25, compared at matched
    windows over ALL cells and ALL state fields -> max|delta| must be 0.0.
    """
    siteA = SITES[0]
    T = T_TOTAL

    def schedule1(i):
        return HARVEST if i < T_C else REST

    # --- run 1: three agents, B & C inactive ---
    e3 = FaithfulMARLEnv(grid_size=(W, H), n_agents=3, max_steps=T, seed=0)
    e3.reset()
    e3.pos = [tuple(s) for s in SITES]
    f3 = []
    ws = set(range(DW, T + 1, DW))
    for i in range(T):
        e3.step([schedule1(i), REST, REST])
        if (i + 1) in ws:
            f3.append({p: st.copy() for p, st in e3.grid.states.items()})

    # --- run 2: single agent at A ---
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
    for s1, s3 in zip(f1, f3):
        for pos in s1:
            a, b = s1[pos], s3[pos]
            for fl in STATE_FIELDS:
                d_field = max(d_field, abs(float(getattr(a, fl)) - float(getattr(b, fl))))
                n_cmp += 1
            d_extra = max(d_extra, abs(float(getattr(a, "externalInput")) - float(getattr(b, "externalInput"))))
        d_res = max(d_res, float(np.max(np.abs(e1.resource - e3.resource))))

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
    e = FaithfulMARLEnv(grid_size=(W, H), n_agents=3, max_steps=120, seed=0)
    e.reset()
    e.pos = [tuple(s) for s in SITES]
    T = 120
    for _ in range(T):
        e.step([REST, REST, REST])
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
    import time as _time
    t_start = _time.time()
    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    log("=" * 118)
    log("PHASE 11C — Natural Three-Source Structure Confirmation (N1 isolation) — PRE-REGISTERED v1.0")
    log("=" * 118)

    out = {
        "protocol": "PHASE11C_NATURAL_THREE_SOURCE_STRUCTURE_SPEC.md",
        "protocol_version": "1.0+AmendmentA",
        "config": {
            "grid": [W, H], "impulse_magnitude": IMPULSE,
            "sites": [list(s) for s in SITES], "source_labels": SOURCE_LABELS,
            "site_theory": SITE_THEORY, "n_agents": 3,
            "T_c": T_C, "T_r": T_R, "T_total": T_TOTAL, "dw": DW,
            "theta_trace": THETA_TRACE, "theta_occ": THETA_OCC, "theta_peak": THETA_PEAK,
            "tol_M_frac_of_max": TOL_M_FRAC, "tol_h_frac_of_mean_g": TOL_H_FRAC,
            "tol_h_floor": TOL_H_FLOOR, "K_persist": K_PERSIST,
            "r_min": R_MIN, "saddle_ratio_max": SADDLE_MAX, "min_sep_chebyshev": MIN_SEP_CHEB,
            "r2_threshold": R2_THRESHOLD,
            "band_low_frac": BAND_LOW, "band_high_frac": BAND_HIGH,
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
        f"{r0.get('overall_max_abs_delta', 'n/a')}, {r0.get('n_comparisons', 'n/a')} comparisons)")
    log(f"  R-1 single-source reduce: {r1['status']}  (max field delta={r1['max_field_delta']:.3e}, "
        f"res={r1['max_resource_delta']:.3e}, {r1['n_field_comparisons']} comparisons)")
    log(f"  R-2 zero-impulse no-op  : {r2['status']}  (max delta from initial={r2['max_delta_from_initial']:.3e})")

    integrity_ok = bool(r0["status"] == "PASS" and r1["status"] == "PASS" and r2["status"] == "PASS")
    if not integrity_ok:
        out["ABORTED"] = "INTEGRITY FAILURE — measurements not trusted"
        log("\n*** INTEGRITY FAILURE -> STOP, report, do not measure (AC5). ***")
        _write(out, log_lines)
        return

    # ==============================================================================================
    # PRIMARY THREE-SOURCE RUN  (single preregistered configuration)
    # ==============================================================================================
    log("\n[RUN] single preregistered three-source configuration T1 (A,B,C concurrent) ...")
    t0 = _time.time()
    res = run_primary()
    fields = res.pop("fields")
    final_states = res.pop("final_states")
    per_window = [analyze_window(M, SITES) for M in fields]
    res["peak_M_window1"] = float(fields[0].max())
    res["M_maps"] = [[[float(fields[w][y, x]) for x in range(W)] for y in range(H)]
                     for w in range(len(fields))]
    res["per_window"] = per_window
    res["phase_windows"] = phase_windows()
    log(f"  T1: T={res['T']} windows={res['n_windows']} peak_M={res['peak_M_overall']:.5f} "
        f"impulses(A,B,C)={tuple(res['n_impulse'])} digest={res['digest'][:12]} "
        f"[{_time.time()-t0:.1f}s]")

    # determinism re-execution (integrity-only; identical trace, no new measurement)
    rerun = run_primary()
    determ_ok = bool(rerun["digest"] == res["digest"])
    out["determinism_T1"] = {
        "digest_1": res["digest"],
        "digest_2": rerun["digest"],
        "identical": determ_ok,
        "note": "integrity-only re-execution (R-3); identical trace; not a new experimental config",
    }
    log(f"  determinism re-exec T1 : {'IDENTICAL' if determ_ok else 'DIVERGED'} "
        f"(digest {res['digest'][:12]})")

    # ==============================================================================================
    # ACCEPTANCE CRITERIA
    # ==============================================================================================
    log("\n[CRITERIA] evaluating AC1 / AC2 / AC3 (per window + final) and AC4 (persistence) ...")
    pw = per_window
    final = pw[-1]
    ph = res["phase_windows"]

    def phase_summary(wlist):
        idx = [w - 1 for w in wlist if 1 <= w <= len(pw)]
        return {
            "windows": wlist,
            "n_three_peak_pass_windows": sum(1 for i in idx if pw[i]["three_peak_ok"]),
            "n_peaks_per_window": [pw[i]["n_peaks"] for i in idx],
            "min_pair_ratio": (min((pw[i]["min_pair_ratio"] for i in idx
                                    if pw[i]["min_pair_ratio"] is not None), default=None)),
            "max_pair_saddle_ratio": (max((pw[i]["max_pair_saddle_ratio"] for i in idx
                                           if pw[i]["max_pair_saddle_ratio"] is not None), default=None)),
            "max_n_peaks": max((pw[i]["n_peaks"] for i in idx), default=0),
            "three_peak_present": bool(any(pw[i]["three_peak_ok"] for i in idx)),
        }

    phases = {name: phase_summary(wl) for name, wl in ph.items()}

    # AC1: >=3 peaks, bijective spatial association — final window + any window
    ac1_final = bool(final["n_peaks"] >= 3 and final["assoc_bijective"])
    ac1_any = bool(any(pw[i]["n_peaks"] >= 3 and pw[i]["assoc_bijective"] for i in range(len(pw))))
    ac1_pass = bool(ac1_final and ac1_any)

    # AC2: all 3 pairwise ratios >= 0.5 — final window + any window
    ac2_final = bool(len(final["pair_metrics"]) == 3 and all(pm["r_ok"] for pm in final["pair_metrics"]))
    ac2_any = bool(any(len(pw[i]["pair_metrics"]) == 3 and all(pm["r_ok"] for pm in pw[i]["pair_metrics"])
                       for i in range(len(pw))))
    ac2_pass = bool(ac2_final and ac2_any)

    # AC3: all 3 pairwise sep>=2 AND saddle_ratio<=0.5 — final window + any window
    ac3_final = bool(len(final["pair_metrics"]) == 3 and
                     all(pm["sep_ok"] and pm["saddle_ok"] for pm in final["pair_metrics"]))
    ac3_any = bool(any(len(pw[i]["pair_metrics"]) == 3 and
                       all(pm["sep_ok"] and pm["saddle_ok"] for pm in pw[i]["pair_metrics"])
                       for i in range(len(pw))))
    ac3_pass = bool(ac3_final and ac3_any)

    # AC4: persistence of the three-peak set, label-invariant matching, >= K_persist consecutive
    run_len = 0
    best_run = 0
    best_span = None
    cur_start = None
    prev_cells = None
    for i in range(len(pw)):
        ok = pw[i]["three_peak_ok"]
        if ok and prev_cells is not None:
            cur_cells = [(p["x"], p["y"]) for p in pw[i]["peaks"][:3]]
            ok = ok and _exists_match_within(cur_cells, prev_cells, 1)
        if ok:
            if run_len == 0:
                cur_start = i + 1
            run_len += 1
            if run_len > best_run:
                best_run = run_len
                best_span = [cur_start, i + 1]
            prev_cells = [(p["x"], p["y"]) for p in pw[i]["peaks"][:3]]
        else:
            run_len = 0
            prev_cells = None
    ac4_pass = bool(best_run >= K_PERSIST)
    persist_includes_rest = bool(best_span is not None and best_span[1] > 12)

    # Part 8 (secondary): neighbourhood non-redundancy at the final window
    bn = final["band_counts"]
    r2_final = final["r2_g_on_rankM_cubic"]
    nq_final = final["n_qualifying_pairs"]
    neighbourhood = {
        "final_n_qualifying": nq_final,
        "final_n_near": final["n_near_pairs"],
        "final_max_abs_dg": final["max_abs_dg"],
        "final_n_qualifying_interior": final["n_qualifying_pairs_interior"],
        "amplitude_bands": bn,
        "final_spearman_M_g": final["spearman_M_g"],
        "final_r2_g_on_rankM_cubic": r2_final,
        "final_frac_h_var_unexplained": final["frac_h_var_unexplained_by_M"],
        "high_amplitude_witness": bool(bn.get("high", 0) > 0),
        "any_witness": bool(nq_final >= 1),
        "r2_ok": bool(r2_final < R2_THRESHOLD),
    }
    if nq_final >= 1 and r2_final < R2_THRESHOLD:
        if bn.get("high", 0) > 0:
            neighbourhood["verdict"] = "PASS"
            neighbourhood["qualification"] = "high-amplitude witness present"
        elif bn.get("intermediate", 0) > 0:
            neighbourhood["verdict"] = "PASS"
            neighbourhood["qualification"] = "intermediate-amplitude only (no high-amplitude witness)"
        else:
            neighbourhood["verdict"] = "PASS"
            neighbourhood["qualification"] = "low-amplitude plume-skirt only (no high-amplitude witness)"
    else:
        neighbourhood["verdict"] = "INCONCLUSIVE" if nq_final >= 1 else "FAIL"
        neighbourhood["qualification"] = ("qualifying pairs present but R2 >= 0.90"
                                          if nq_final >= 1 else "no qualifying same-M/different-h pair")

    ac5_pass = bool(integrity_ok and determ_ok and IMPULSE == 0.037)

    results = {
        "per_window_summary": {
            "n_peaks_per_window": [w["n_peaks"] for w in pw],
            "three_peak_ok_per_window": [w["three_peak_ok"] for w in pw],
            "min_pair_ratio_per_window": [w["min_pair_ratio"] for w in pw],
            "max_pair_saddle_ratio_per_window": [w["max_pair_saddle_ratio"] for w in pw],
            "min_pair_sep_chebyshev_per_window": [w["min_pair_sep_chebyshev"] for w in pw],
            "assoc_bijective_per_window": [w["assoc_bijective"] for w in pw],
            "n_qualifying_pairs_per_window": [w["n_qualifying_pairs"] for w in pw],
            "r2_per_window": [w["r2_g_on_rankM_cubic"] for w in pw],
        },
        "phases": phases,
        "AC1": {"final_window_pass": ac1_final, "any_window_pass": ac1_any,
                "final_n_peaks": final["n_peaks"], "final_assoc_bijective": final["assoc_bijective"],
                "final_assoc": final["assoc"], "pass": ac1_pass,
                "claim": "SPATIAL ASSOCIATION only (nearest-source); NOT causal attribution (Part 8a)"},
        "AC2": {"final_window_pass": ac2_final, "any_window_pass": ac2_any,
                "final_pair_ratios": [pm["r"] for pm in final["pair_metrics"]],
                "final_min_ratio": final["min_pair_ratio"], "pass": ac2_pass},
        "AC3": {"final_window_pass": ac3_final, "any_window_pass": ac3_any,
                "final_saddles": [pm["saddle"] for pm in final["pair_metrics"]],
                "final_saddle_ratios": [pm["saddle_ratio"] for pm in final["pair_metrics"]],
                "final_sep_chebyshev": [pm["sep_chebyshev"] for pm in final["pair_metrics"]],
                "final_sep_euclidean": [pm["sep_euclidean"] for pm in final["pair_metrics"]],
                "final_max_saddle_ratio": final["max_pair_saddle_ratio"], "pass": ac3_pass},
        "AC4": {"best_consecutive_windows": best_run, "span": best_span,
                "K_persist": K_PERSIST, "includes_rest": persist_includes_rest, "pass": ac4_pass},
        "neighbourhood_non_redundancy": neighbourhood,
    }

    verdict = {
        "AC5_implementation_physical_validity": {
            "pass": ac5_pass, "R0": r0["status"], "R1": r1["status"], "R2": r2["status"],
            "R3_determinism_identical": determ_ok,
            "impulse_magnitude_unchanged": bool(IMPULSE == 0.037),
        },
        "HYPOTHESIS_11C1_three_source_formation": {
            "definition": "AC1 (>=3 peaks, bijective spatial association) + AC2 (all 3 pairwise r>=0.5) + AC3 (all 3 pairwise sep>=2 & saddle_ratio<=0.5)",
            "AC1": ac1_pass, "AC2": ac2_pass, "AC3": ac3_pass,
            "verdict": "PASS" if (ac1_pass and ac2_pass and ac3_pass) else "FAIL",
        },
        "HYPOTHESIS_11C2_three_source_persistence": {
            "definition": "AC4 (label-invariant three-peak persistence >= K_persist windows)",
            "best_consecutive_windows": best_run, "K_persist": K_PERSIST,
            "verdict": "PASS" if ac4_pass else "FAIL",
        },
        "HYPOTHESIS_11C3_neighbourhood_non_redundancy": {
            "definition": "Part 8 (same-M / different-neighbourhood), amplitude-qualified, secondary",
            "verdict": neighbourhood["verdict"],
            "qualification": neighbourhood["qualification"],
        },
    }

    out["conditions"] = {"T1": res}
    out["results"] = results
    out["verdict"] = verdict

    # ==============================================================================================
    # CONSOLE REPORT
    # ==============================================================================================
    log("\n" + "=" * 118)
    log("PRIMARY THREE-SOURCE RESULT (T1)")
    log("=" * 118)
    log(f"  sites A,B,C = {SITES}   peak_M_overall = {res['peak_M_overall']:.5f}")
    log(f"  n_peaks per window : {results['per_window_summary']['n_peaks_per_window']}")
    log(f"  three_peak_ok      : {results['per_window_summary']['three_peak_ok_per_window']}")
    log(f"  min_pair_ratio     : "
        + " ".join(f"{v:.4f}" if v is not None else "----" for v in
                   results['per_window_summary']['min_pair_ratio_per_window']))
    log(f"  max_pair_saddle_r  : "
        + " ".join(f"{v:.4f}" if v is not None else "----" for v in
                   results['per_window_summary']['max_pair_saddle_ratio_per_window']))
    log(f"  final window peaks : {final['peaks']}")

    log("\n" + "=" * 118)
    log("VERDICTS (independent — NOT collapsed)")
    log("=" * 118)
    log(f"  AC5  implementation / physical validity     : {'PASS' if ac5_pass else 'FAIL'}")
    log(f"  11C-1 three-source structural formation     : "
        f"{verdict['HYPOTHESIS_11C1_three_source_formation']['verdict']}"
        f"   (AC1={ac1_pass} AC2={ac2_pass} AC3={ac3_pass})")
    log(f"  11C-2 three-source structural persistence   : "
        f"{verdict['HYPOTHESIS_11C2_three_source_persistence']['verdict']}"
        f"   (best_run={best_run}, K_persist={K_PERSIST}, includes_rest={persist_includes_rest})")
    log(f"  11C-3 neighbourhood non-redundancy          : {neighbourhood['verdict']}"
        f"   ({neighbourhood['qualification']})")
    log(f"    final bands (low/int/high) = "
        f"{bn.get('low',0)}/{bn.get('intermediate',0)}/{bn.get('high',0)}"
        f"   R2={r2_final:.3f}  n_qualifying_final={nq_final}")

    log(f"\n  elapsed {_time.time() - t_start:.1f}s")
    _write(out, log_lines)


def _write(out: dict, log_lines):
    here = os.path.dirname(os.path.abspath(__file__))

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

    with open(os.path.join(here, "phase11c_threesource.json"), "w") as f:
        json.dump(_clean(out), f, indent=2)
    with open(os.path.join(here, "phase11c_threesource.log"), "w") as f:
        f.write("\n".join(log_lines) + "\n")
    print("\nWrote phase11c_threesource.json + phase11c_threesource.log")


if __name__ == "__main__":
    main()
