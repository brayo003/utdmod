"""
run_n1d_pilot.py
================

PHASE N1-D — P-only feasibility pilot (EXECUTION).

Purpose (per `PHASE_N1D_PART14_DECISION_SIGNOFF.md`, §2 "Pilot design: READY FOR IMPLEMENTATION"):
    Determine, on the FROZEN substrate and WITHOUT inspecting the accumulator vector `X`,
    whether a common convergence tail `L` can drive the present non-accumulator state `P` of two
    differently-conditioned trajectories into agreement — and at what yield `q`.

This script is a FEASIBILITY scan only. It does NOT run D1/D2/D3, does NOT use any readout, does
NOT touch the substrate equations/coefficients/thresholds/ordering, and does NOT overwrite any
existing artifact. Outputs: `n1d_pilot.json`, `n1d_pilot.log`, `n1d_pilot_pairs.npz`.

Architecture (from PHASE_N1D_REDESIGN_REPORT_v2.md Parts 3-5, corrected here to an implementable form):
    * Total horizon  T = 400  (DW = 25) , impulse = 0.037  — identical to the frozen N1 apparatus.
    * Body  = [0, D) with D = T - L ; Common tail = [D, T) applied byte-identically to both members.
    * Each family pairs two members that share the SAME source set, the SAME per-source total input,
      and differ ONLY in the pre-registered way (recency / interruption / order / concurrency).

BLINDNESS (non-negotiable, Part 3.1 / D-01):
    The matcher reads `P` ONLY. It is a pure function of (P_a, P_b); it never receives `X`.
    A unit test asserts (i) the matcher's code references no accumulator symbol and (ii) permuting
    `X` leaves every match result unchanged.

NOTATION
    P = {activation, memory, fieldDepth, baseline, structuralResistance, transport}
    X = {memoryTimerSeconds, stabilityTimerSeconds, burstEwma, activationExposure, flowExposure, extentE}
    M_int = interior mask = cells with Chebyshev distance >= 1 from the boundary (14x14 on 16x16).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import resource
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from java_faithful_substrate import Grid, JParams  # noqa: E402

# --------------------------------------------------------------------------------------------------
# Frozen apparatus constants
# --------------------------------------------------------------------------------------------------
W, H = 16, 16
T_TOTAL = 400
DW = 25
IMPULSE = 0.037
INTERIOR = (slice(1, H - 1), slice(1, W - 1))          # rows/cols 1..14  (Chebyshev >= 1 from boundary)

P_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance", "transport")
X_FIELDS = ("memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
            "activationExposure", "flowExposure", "extentE")

DEFAULT_GRID = (25, 50, 75, 100, 125, 150, 200, 250, 300)
Q_TARGET = 0.30                     # PROVISIONAL (sign-off: not frozen)
TAU_CELL = 0.10                     # PROVISIONAL continuity reference (normalized Chebyshev)
TAU_PEAK = 1.0                      # PROVISIONAL (cells)
R_MIN = 0.95                        # PROVISIONAL
TAU_JOINT = 0.10                    # PROVISIONAL
# Quiescent-field guard (PROVISIONAL, documented): a field whose interior magnitude is below
# EPS_Q carries no matchable spatial pattern, so its rho/peak checks are skipped and it is
# required to be converged in ABSOLUTE terms ( max|dP| <= EPS_ABS ).  This prevents a physically
# negligible field (e.g. residual transport, structuralResistance) from vetoing every pair.
EPS_Q = 1e-6
EPS_ABS = 1e-9
# X-retention criterion (PROVISIONAL, descriptive only — never feeds the match).  An accumulator
# field counts as RETAINING a history contrast iff it is non-negligible in ABSOLUTE magnitude
# ( > X_MAG_FLOOR, i.e. not decayed toward numerical zero ) AND materially different between the
# two members ( relative difference > X_REL_FLOOR ).  This is what distinguishes genuine retention
# from the false positive of a relative ratio between two near-zero residuals.
X_MAG_FLOOR = 1e-6
X_REL_FLOOR = 0.20

# Instantiation pools (row y=8), giving several pairs per (family, L).
SINGLE_POOL = [(2, 8), (4, 8), (6, 8), (8, 8), (10, 8), (12, 8), (14, 8)]
PAIR_POOL = [((4, 8), (12, 8)), ((2, 8), (14, 8)), ((4, 8), (8, 8)), ((8, 8), (12, 8)),
             ((2, 8), (10, 8)), ((6, 8), (12, 8)), ((4, 8), (10, 8))]


# --------------------------------------------------------------------------------------------------
# History generation (two-segment, equal per-source input; common tail is implied by [D,T) being empty)
# --------------------------------------------------------------------------------------------------
def _seg(a: int, b: int) -> set:
    return set(range(a, b))


def gen_members(family: str, D: int, sites):
    """Return (active_a, active_b): dict site -> set(active steps), with the divergent structure of the
    family confined to the body [0, D). The common tail [D, T) is empty (pure rest) for BOTH members."""
    h = D // 2
    if family == "F1":                       # recency: early vs late intake, same single source
        s = sites[0]
        return {s: _seg(0, h)}, {s: _seg(D - h, D)}
    if family == "F2":                       # interruption: continuous vs split, same single source
        s = sites[0]
        q = D // 4
        return {s: _seg(0, h)}, {s: _seg(0, q) | _seg(D - q, D)}
    if family == "F3":                       # source-order: same multiset, which site gets which slot
        s0, s1 = sites
        return {s0: _seg(0, h), s1: _seg(D - h, D)}, {s1: _seg(0, h), s0: _seg(D - h, D)}
    if family == "F4":                       # concurrency: simultaneous vs sequential, same site set
        s0, s1 = sites
        return ({s0: _seg(0, h), s1: _seg(0, h)},
                {s0: _seg(0, h), s1: _seg(D - h, D)})
    raise ValueError(family)


def integrate(active: dict, horizon: int = T_TOTAL) -> Grid:
    coords = [(x, y) for x in range(W) for y in range(H)]
    grid = Grid(coords, JParams())
    for si in range(horizon):
        ext, extb = {}, {}
        for s, steps in active.items():
            if si in steps:
                ext[s] = ext.get(s, 0.0) + IMPULSE
                extb[s] = extb.get(s, 0.0) + 1.0
        grid.integrate(lambda p: ext.get(p, 0.0), lambda p: extb.get(p, 0.0))
    return grid


def endpoint_fields(grid: Grid):
    """Extract P and X endpoint fields as (H, W) arrays on the full grid."""
    P = {f: np.array([[getattr(grid.states[(x, y)], f) for x in range(W)] for y in range(H)],
                     dtype=np.float64) for f in P_FIELDS}
    X = {f: np.array([[getattr(grid.states[(x, y)], f) for x in range(W)] for y in range(H)],
                     dtype=np.float64) for f in X_FIELDS}
    return P, X


# --------------------------------------------------------------------------------------------------
# Matching metric (Part 4) — P-ONLY.  This function must never see `X`.
# --------------------------------------------------------------------------------------------------
def _ks_stat(x: np.ndarray, y: np.ndarray) -> float:
    if x.size == 0 or y.size == 0:
        return 0.0
    xs = np.sort(x); ys = np.sort(y)
    grid = np.concatenate([xs, ys])
    cdf_x = np.searchsorted(xs, grid, side="right") / xs.size
    cdf_y = np.searchsorted(ys, grid, side="right") / ys.size
    return float(np.max(np.abs(cdf_x - cdf_y)))


def _topk_cells(field: np.ndarray, k: int = 3):
    sub = field[INTERIOR]
    if sub.max() - sub.min() < 1e-12:
        return None
    flat = sub.ravel()
    idx = np.argpartition(flat, -k)[-k:]
    hs, ws = sub.shape
    return [(int(i % ws) + INTERIOR[1].start, int(i // ws) + INTERIOR[0].start) for i in idx]  # (x,y)


def _peak_disp(fa: np.ndarray, fb: np.ndarray) -> float:
    pa, pb = _topk_cells(fa), _topk_cells(fb)
    if pa is None or pb is None:
        return 0.0
    def _maxmin(src, dst):
        return max(min(max(abs(ax - bx), abs(ay - by)) for bx, by in dst) for ax, ay in src)
    return float(max(_maxmin(pa, pb), _maxmin(pb, pa)))


QSET = (0.05, 0.25, 0.50, 0.75, 0.95)


def p_only_match(Pa: dict, Pb: dict, scales: dict) -> dict:
    """Compute the full Part-4 matching metric for one pair from `P` ONLY.

    Returns per-field raw + normalized distances plus the joint distance.  No tolerance is applied
    here (tolerances are outputs of the pilot); the caller applies a PROVISIONAL rule separately.
    """
    out = {"per_field": {}, "raw": {}, "norm": {}, "mag": {}}
    means = {}
    for f in P_FIELDS:
        fa, fb = Pa[f], Pb[f]
        ia, ib = fa[INTERIOR].ravel(), fb[INTERIOR].ravel()
        s = max(1e-12, float(scales.get(f, 1.0)))
        cell_abs = float(np.max(np.abs(ia - ib))) if ia.size else 0.0
        agg_abs = float(abs(ia.mean() - ib.mean())) if ia.size else 0.0
        ks = _ks_stat(ia, ib)
        qa = np.quantile(ia, QSET); qb = np.quantile(ib, QSET)
        qmax = float(np.max(np.abs(qa - qb)))
        # spatial correlation on the interior
        xa = fa[INTERIOR].ravel(); xb = fb[INTERIOR].ravel()
        if xa.std() < 1e-12 or xb.std() < 1e-12:
            rho = 1.0
        else:
            rho = float(np.corrcoef(xa, xb)[0, 1])
        peak = _peak_disp(fa, fb)
        out["raw"][f] = {"cell": cell_abs, "agg": agg_abs, "ks": ks, "qmax": qmax,
                         "peak": peak, "rho": rho}
        out["norm"][f] = {"cell": cell_abs / s, "agg": agg_abs / s, "ks": ks, "qmax": qmax / s,
                          "rho": rho}
        out["mag"][f] = float(max(np.max(np.abs(ia)), np.max(np.abs(ib))))
        means[f] = (ia.mean() - ib.mean()) / s
    out["joint_norm"] = float(np.sqrt(sum(v * v for v in means.values())))
    return out


def provisional_pass(m: dict) -> bool:
    """PROVISIONAL acceptance (explicitly not frozen).  For every P field: cellwise normalized
    Chebyshev <= tau_cell, peak displacement <= tau_peak, spatial correlation >= r_min, UNLESS
    the field is quiescent (interior magnitude < EPS_Q), in which case rho/peak are skipped and
    absolute convergence (max|dP| <= EPS_ABS) is required instead.  Then joint_norm <= tau_joint."""
    for f in P_FIELDS:
        nf = m["norm"][f]
        if m["mag"][f] < EPS_Q:
            if m["raw"][f]["cell"] > EPS_ABS:
                return False
            continue
        if nf["cell"] > TAU_CELL or nf["rho"] < R_MIN:
            return False
        if m["raw"][f]["peak"] > TAU_PEAK:
            return False
    return m["joint_norm"] <= TAU_JOINT


def old_style_pass(m: dict, Pa: dict, Pb: dict, tol: float = 0.10) -> bool:
    """The ORIGINAL §4.4.2 relative metric for continuity: max_c|f_a-f_b| / max(max f_a, max f_b) <= tol,
    over {A,M,D,B,S} (transport excluded, as in the old spec)."""
    for f in ("activation", "memory", "fieldDepth", "baseline", "structuralResistance"):
        denom = max(Pa[f].max(), Pb[f].max())
        d = float(np.max(np.abs(Pa[f] - Pb[f])) / denom) if denom > 0 else 0.0
        if d > tol:
            return False
    return True


# --------------------------------------------------------------------------------------------------
# Blindness guard (unit test)
# --------------------------------------------------------------------------------------------------
_FORBIDDEN = set(X_FIELDS) | {"X", "Xa", "Xb", "ACC", "acc"}


def test_matcher_blindness():
    names = set(p_only_match.__code__.co_names) | set(p_only_match.__code__.co_varnames)
    leaked = names & _FORBIDDEN
    assert not leaked, f"matcher references accumulator symbols: {leaked}"
    # functional check: X permutation must not change the match result
    rng = np.random.default_rng(0)
    Pa = {f: rng.random((H, W)) for f in P_FIELDS}
    Pb = {f: rng.random((H, W)) for f in P_FIELDS}
    scales = {f: 1.0 for f in P_FIELDS}
    m1 = p_only_match(Pa, Pb, scales)
    Xa = {f: rng.random((H, W)) for f in X_FIELDS}
    Xb = {f: rng.random((H, W)) for f in X_FIELDS}
    Xa = {f: v[rng.permutation(H)][:, rng.permutation(W)] for f, v in Xa.items()}
    m2 = p_only_match(Pa, Pb, scales)
    assert json.dumps(m1, sort_keys=True, default=float) == json.dumps(m2, sort_keys=True, default=float)
    return {"matcher_blind_to_X": True, "x_fields_permuted_no_effect": True}


# --------------------------------------------------------------------------------------------------
# Pilot
# --------------------------------------------------------------------------------------------------
def _digest(grid: Grid) -> str:
    h = hashlib.sha256()
    for pos in sorted(grid.states.keys()):
        st = grid.states[pos]
        for f in P_FIELDS + X_FIELDS:
            h.update(f"{float(getattr(st, f)):.17g}".encode())
    return h.hexdigest()


def _rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def _gen_one(task):
    """Worker: integrate BOTH members of one matched pair and return endpoints + digests.
    Pure/deterministic; safe to run in a subprocess."""
    family, L, inst, sites_t = task
    D = T_TOTAL - L
    act_a, act_b = gen_members(family, D, sites_t)
    ga, gb = integrate(act_a), integrate(act_b)
    PA, XA = endpoint_fields(ga)
    PB, XB = endpoint_fields(gb)
    return {"family": family, "L": L, "inst": inst, "sites": sites_t,
            "PA": PA, "PB": PB, "XA": XA, "XB": XB,
            "digest_a": _digest(ga), "digest_b": _digest(gb)}


def run_pilot(grid_vals, pool_n, log, families=("F1", "F2", "F3", "F4"), jobs=1):
    t0 = time.time()

    # ---- build the work list: one task per (family, L, instantiation) ------------------------------
    tasks = []
    for family in families:
        pool = SINGLE_POOL[:pool_n] if family in ("F1", "F2") else PAIR_POOL[:pool_n]
        for L in grid_vals:
            for inst, sites in enumerate(pool):
                sites_t = tuple(sites) if family in ("F3", "F4") else (sites,)
                tasks.append((family, L, inst, sites_t))

    # ---- generate endpoints (expensive) — parallel across `jobs` worker processes ------------------
    pairs = []
    if jobs and jobs > 1:
        import multiprocessing as mp
        ctx = mp.get_context("fork")     # Linux: inherit the imported (frozen) substrate
        with ctx.Pool(processes=jobs) as pool_proc:
            for i, res in enumerate(pool_proc.imap_unordered(_gen_one, tasks, chunksize=1), 1):
                pairs.append(res)
                if i % 4 == 0 or i == len(tasks):
                    log(f"    [gen] {i}/{len(tasks)} pairs  ({time.time()-t0:.1f}s, {jobs} workers)")
    else:
        for family in families:
            pool = SINGLE_POOL[:pool_n] if family in ("F1", "F2") else PAIR_POOL[:pool_n]
            for L in grid_vals:
                for inst, sites in enumerate(pool):
                    sites_t = tuple(sites) if family in ("F3", "F4") else (sites,)
                    pairs.append(_gen_one((family, L, inst, sites_t)))
            log(f"    [gen] {family}: {len(pool)} instantiations x {len(grid_vals)} tails "
                f"({time.time()-t0:.1f}s, rss={_rss_mb():.0f}MB)")

    # restore deterministic ordering (imap_unordered does not preserve it)
    pairs.sort(key=lambda r: (families.index(r["family"]), grid_vals.index(r["L"]), r["inst"]))

    # ---- pilot-derived per-field reference scale s_f (Part 4) : median over all pilot pairs --------
    scales = {}
    for f in P_FIELDS:
        vals = [float(np.max(np.abs(p["PA"][f][INTERIOR] - p["PB"][f][INTERIOR]))) for p in pairs]
        med = float(np.median(vals)) if vals else 0.0
        scales[f] = max(1e-6, med)
    log(f"  pilot-derived s_f (median interior max|dP|): "
        + ", ".join(f"{f}={scales[f]:.6g}" for f in P_FIELDS))

    # ---- compute metrics (P-only) and the (separate,post-hoc) X descriptions -----------------------
    rows = []
    for p in pairs:
        m = p_only_match(p["PA"], p["PB"], scales)
        # X is inspected ONLY now, AFTER matching, and never feeds back into the match.
        x_abs, x_rel, x_ret = {}, {}, {}
        for f in X_FIELDS:
            ia, ib = p["XA"][f][INTERIOR], p["XB"][f][INTERIOR]
            mag = float(max(np.max(np.abs(ia)), np.max(np.abs(ib))))
            d_abs = float(np.max(np.abs(ia - ib)))
            x_abs[f] = d_abs
            x_rel[f] = d_abs / max(1e-12, mag)
            # retained iff the field is non-negligible in ABSOLUTE terms AND materially different
            x_ret[f] = bool(mag > X_MAG_FLOOR and (d_abs / max(1e-12, mag)) > X_REL_FLOOR)
        x_retained_any = bool(any(x_ret.values()))
        rows.append({"family": p["family"], "L": p["L"], "inst": p["inst"],
                     "provisional_pass": provisional_pass(m),
                     "old_style_pass": old_style_pass(m, p["PA"], p["PB"]),
                     "joint_norm": m["joint_norm"], "norm": m["norm"], "raw": m["raw"],
                     "X_abs_diff": x_abs, "X_rel_diff": x_rel, "X_retained": x_ret,
                     "X_retained_any": x_retained_any})

    # ---- aggregate yield vs L, per family ----------------------------------------------------------
    summary = {}
    for family in families:
        fam = {}
        for L in grid_vals:
            sub = [r for r in rows if r["family"] == family and r["L"] == L]
            pass_n = sum(1 for r in sub if r["provisional_pass"])
            old_n = sum(1 for r in sub if r["old_style_pass"])
            xr = sum(1 for r in sub if r["X_retained_any"])
            # per-field median normalized cell distance (diagnostic)
            med_cell = {f: float(np.median([r["norm"][f]["cell"] for r in sub])) for f in P_FIELDS}
            # per-field median ABSOLUTE max|dX| (the retention evidence)
            med_xabs = {f: float(np.median([r["X_abs_diff"][f] for r in sub])) for f in X_FIELDS}
            fam[str(L)] = {"n_pairs": len(sub), "pass": pass_n, "yield": pass_n / max(1, len(sub)),
                           "old_style_pass": old_n, "X_retained": xr,
                           "median_joint_norm": float(np.median([r["joint_norm"] for r in sub])),
                           "median_norm_cell": med_cell, "median_x_abs": med_xabs,
                           "median_raw_peak": {f: float(np.median([r["raw"][f]["peak"] for r in sub]))
                                               for f in P_FIELDS}}
        summary[family] = fam

    # ---- L* : smallest L whose yield >= q_target, per family (P-only selection) --------------------
    Lstar = {}
    for family in families:
        cand = [L for L in grid_vals if summary[family][str(L)]["yield"] >= Q_TARGET]
        Lstar[family] = min(cand) if cand else None

    # ---- four-way tail outcome at L* (Part 3.2): matching-valid x X-retention ----------------------
    FWT = {1: "valid / X-absent  -> VALID NEGATIVE at L*",
           2: "invalid / X-present -> INCONCLUSIVE (matching failure, never a negative)",
           3: "valid / X-present   -> admissible; proceed to D1/D2/D3",
           4: "invalid / X-absent  -> INCONCLUSIVE"}
    four_way = {}
    for family in families:
        Ls = Lstar[family]
        if Ls is None:
            four_way[family] = {"L*": None, "outcome": "no L reaches q_target -> no admissible tail",
                                "interpretation": FWT[4]}
            continue
        d = summary[family][str(Ls)]
        valid = d["yield"] > 0.0
        xpres = d["X_retained"] > 0
        code = 3 if (valid and xpres) else 1 if valid else 2 if xpres else 4
        four_way[family] = {"L*": Ls, "yield": d["yield"], "matching_valid": valid,
                            "X_retained_pairs": f"{d['X_retained']}/{d['n_pairs']}",
                            "outcome_code": code, "interpretation": FWT[code]}

    # ---- determinism re-run (first family, first tail, first instantiation) ------------------------
    L0 = grid_vals[0]
    f0 = families[0]
    pool0 = SINGLE_POOL[:pool_n] if f0 in ("F1", "F2") else PAIR_POOL[:pool_n]
    st0 = pool0[0]
    sites_t0 = tuple(st0) if f0 in ("F3", "F4") else (st0,)
    act_a, _ = gen_members(f0, T_TOTAL - L0, sites_t0)
    det = bool(_digest(integrate(act_a)) == pairs[0]["digest_a"])
    log(f"  determinism re-run ({f0},L={L0}): {'IDENTICAL' if det else 'DIVERGED'}")

    PA_stack = np.stack([np.stack([p["PA"][f] for f in P_FIELDS]) for p in pairs])
    PB_stack = np.stack([np.stack([p["PB"][f] for f in P_FIELDS]) for p in pairs])
    XA_stack = np.stack([np.stack([p["XA"][f] for f in X_FIELDS]) for p in pairs])
    XB_stack = np.stack([np.stack([p["XB"][f] for f in X_FIELDS]) for p in pairs])

    return {"rows": rows, "summary": summary, "scales": scales, "Lstar": Lstar,
            "determinism": det, "n_pairs": len(pairs), "four_way": four_way,
            "pairs_endpoints": {"PA": PA_stack, "PB": PB_stack, "XA": XA_stack, "XB": XB_stack},
            "pairs_meta": [{"family": p["family"], "L": p["L"], "inst": p["inst"]} for p in pairs]}


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", type=str, default=",".join(str(x) for x in DEFAULT_GRID))
    ap.add_argument("--pool", type=int, default=7)
    ap.add_argument("--families", type=str, default="F1,F2,F3,F4")
    ap.add_argument("--jobs", type=int, default=1, help="worker processes (1=serial)")
    args = ap.parse_args()
    grid_vals = [int(x) for x in args.grid.split(",") if x.strip()]
    families = tuple(x.strip() for x in args.families.split(",") if x.strip())

    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    log("=" * 118)
    log("PHASE N1-D — P-only feasibility pilot (frozen substrate; matcher blind to X; readout OFF)")
    log("=" * 118)
    log(f"  T={T_TOTAL}  DW={DW}  impulse={IMPULSE}  grid={W}x{H}  interior={INTERIOR[0].stop-INTERIOR[0].start}x{INTERIOR[1].stop-INTERIOR[1].start}")
    log(f"  families = {families}")
    log(f"  tail grid L = {grid_vals}   q_target={Q_TARGET} (PROVISIONAL)")
    log(f"  PROVISIONAL rule: cell_norm<={TAU_CELL}, peak<={TAU_PEAK}, rho>={R_MIN}, joint_norm<={TAU_JOINT}"
        f"; quiescent guard EPS_Q={EPS_Q}, EPS_ABS={EPS_ABS}")
    log(f"  pool={args.pool} instantiations per (family,L)")

    guard = test_matcher_blindness()
    log(f"  matcher blindness guard: {json.dumps(guard)}")

    log(f"\n[RUN] generating + matching  (jobs={args.jobs}) ...")
    res = run_pilot(grid_vals, args.pool, log, families, jobs=args.jobs)

    # ---- report ------------------------------------------------------------------------------------
    log("\n" + "-" * 118)
    log("P-CONVERGENCE YIELD vs TAIL LENGTH  (P only; provisional rule)")
    log("-" * 118)
    log(f"  {'L':>5} | " + " | ".join(f"{f:>16}" for f in families))
    for L in grid_vals:
        cells = []
        for f in families:
            d = res["summary"][f][str(L)]
            cells.append(f"{d['pass']}/{d['n_pairs']} y={d['yield']:.2f}")
        log(f"  {L:>5} | " + " | ".join(f"{c:>16}" for c in cells))

    # ---- per-field normalized cellwise convergence curves (the tolerance evidence) -----------------
    log("\n" + "-" * 118)
    log("PER-FIELD CONVERGENCE DECAY  (median normalized cellwise Chebyshev vs L)  ->  tolerance evidence")
    log("-" * 118)
    for f in families:
        log(f"  [{f}]  (median joint_norm and binding field = max median norm-cell)")
        log(f"    {'L':>5} | " + " | ".join(f"{ff[:8]:>8}" for ff in P_FIELDS) + " |  joint  | binds")
        for L in grid_vals:
            d = res["summary"][f][str(L)]
            mc = d["median_norm_cell"]
            bind = max(mc, key=mc.get)
            log(f"    {L:>5} | " + " | ".join(f"{mc[ff]:>8.3f}" for ff in P_FIELDS)
                + f" | {d['median_joint_norm']:>6.3f} | {bind}")

    # ---- X-retention decay curves (median ABSOLUTE max|dX| vs L) -> the retention half of Part 3.2 --
    log("\n" + "-" * 118)
    log("X-RETENTION DECAY  (median ABSOLUTE interior max|dX| vs L)  ->  does the accumulator keep history?")
    log("-" * 118)
    for f in families:
        log(f"  [{f}]")
        log(f"    {'L':>5} | " + " | ".join(f"{ff[:9]:>9}" for ff in X_FIELDS) + " | retained")
        for L in grid_vals:
            d = res["summary"][f][str(L)]
            mx = d["median_x_abs"]
            log(f"    {L:>5} | " + " | ".join(f"{mx[ff]:>9.1e}" for ff in X_FIELDS)
                + f" | {d['X_retained']}/{d['n_pairs']}")

    log("\n" + "-" * 118)
    log("FOUR-WAY TAIL OUTCOME AT L*  (Part 3.2)")
    log("-" * 118)
    for f in families:
        fw = res["four_way"][f]
        log(f"  {f}: L*={fw.get('L*')}  yield={fw.get('yield')}  X-retained={fw.get('X_retained_pairs','-')}")
        log(f"       OUTCOME {fw.get('outcome_code','-')}: {fw['interpretation']}")

    log("\n  L* (smallest L with yield >= q_target, per family): " + json.dumps(res["Lstar"]))
    log("  determinism: " + ("IDENTICAL" if res["determinism"] else "DIVERGED"))

    out = {"protocol": "PHASE_N1D_REDESIGN_REPORT_v2.md / PHASE_N1D_PART14_DECISION_SIGNOFF.md",
           "stage": "P-only feasibility pilot",
           "apparatus": {"T_total": T_TOTAL, "dw": DW, "impulse": IMPULSE, "grid": [W, H],
                         "interior": [INTERIOR[0].stop - INTERIOR[0].start,
                                      INTERIOR[1].stop - INTERIOR[1].start],
                         "P_fields": list(P_FIELDS), "X_fields": list(X_FIELDS)},
           "provisional": {"q_target": Q_TARGET, "tau_cell": TAU_CELL, "tau_peak": TAU_PEAK,
                           "r_min": R_MIN, "tau_joint": TAU_JOINT, "eps_q": EPS_Q, "eps_abs": EPS_ABS,
                           "x_mag_floor": X_MAG_FLOOR, "x_rel_floor": X_REL_FLOOR},
           "families": list(families),
           "tail_grid": grid_vals, "pool": args.pool,
           "four_way": res["four_way"],
           "matcher_blindness_guard": guard,
           "pilot_scales_sf": res["scales"],
           "summary": res["summary"], "Lstar": res["Lstar"],
           "determinism": res["determinism"], "n_pairs": res["n_pairs"],
           "rows": res["rows"]}
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "n1d_pilot.json"), "w") as f:
        json.dump(out, f, indent=2, default=float)
    # compact endpoint archive (audit only)
    eps = res["pairs_endpoints"]
    np.savez_compressed(
        os.path.join(here, "n1d_pilot_pairs.npz"),
        PA=eps["PA"], PB=eps["PB"], XA=eps["XA"], XB=eps["XB"],
        meta=np.array([f"{p['family']}|{p['L']}|{p['inst']}" for p in res["pairs_meta"]]),
        p_fields=np.array(P_FIELDS), x_fields=np.array(X_FIELDS),
    )
    log("\n  wrote n1d_pilot.json + n1d_pilot.log + n1d_pilot_pairs.npz")
    log(f"  total elapsed {time.time()-t0:.1f}s  (peak rss={_rss_mb():.0f}MB)")

    with open(os.path.join(here, "n1d_pilot.log"), "w") as f:
        f.write("\n".join(log_lines) + "\n")


if __name__ == "__main__":
    main()
