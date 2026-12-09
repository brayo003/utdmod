"""
run_n1d_d2_feasibility.py
=========================

PHASE N1-D — D2 FEASIBILITY REFINEMENT (EXECUTION; pre-registered).

Purpose (per `PHASE_N1D_D2_FEASIBILITY_PREREGISTRATION.md`): answer the four feasibility questions
    F-1  Can INDEPENDENT history schedules generate valid matched pairs?
    F-2  Can accumulator (X) differences survive after present-state (P) convergence?
    F-3  Can the surviving differences be distinguished from residual activation (pre-registered control)?
    F-4  Is there sufficient independent-condition yield to justify confirmatory D2?

This is a FEASIBILITY stage. It does NOT run the D2 interpreter, does NOT compute the confirmatory
endpoint, does NOT modify the substrate/matcher/thresholds, does NOT relax matching, does NOT select
pairs after inspecting X, and does NOT overwrite any existing artifact.

FROZEN REUSE
    The matching metric, generator primitives, integrator core, endpoint extraction, definitions of P/X,
    the interior mask, and ALL thresholds are obtained by IMPORTING `run_n1d_pilot` (module `P`). Nothing
    is re-implemented, so the match rule is byte-identical to the pilot/F1 work. The per-field reference
    scale `s_f` is REUSED from the pilot (`n1d_pilot.json:pilot_scales_sf`); it is NOT recomputed.

THE ONLY NEW DEGREE OF FREEDOM (the independent-condition design)
    Each condition is a DISTINCT F1 history schedule: a single canonical source (8,8) whose intake is
    split early/late at fraction `h_frac` of the body `D=T-L`, at amplitude `a`. Members share the same
    source and total input and differ ONLY in timing. `(h_frac, a)` is the experimental unit; site
    location is NOT varied, so the sample is NOT inflated by spatial replicas.
    Anchor: h_frac=0.5, a=1.0 reproduces the pilot F1 schedule exactly.

Outputs (new paths; nothing overwritten):
    n1d_d2_feasibility.json / .log / _pairs.npz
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

import run_n1d_pilot as P  # frozen pilot code: matcher, integrator, constants  # noqa: E402

# --------------------------------------------------------------------------------------------------
# Pre-registered configuration (see PHASE_N1D_D2_FEASIBILITY_PREREGISTRATION.md)
# --------------------------------------------------------------------------------------------------
CANON_SITE = (8, 8)                               # single canonical source (no spatial-replica inflation)
H_FRACS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)     # recency split of the body D
AMPS = (0.75, 1.0, 1.25)                           # multipliers on the frozen impulse (0.037)
DEFAULT_GRID = (280, 290, 300, 310, 320, 330, 340, 350)   # refined around the F1 window

TAU_CELL_TIGHT = 0.05                              # pre-registered tighter-activation subset (half tau_cell)


def _sha256(path: str) -> str:
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return "MISSING"


def _rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


# --------------------------------------------------------------------------------------------------
# Parameterized F1 schedule + integrator (the ONLY new machinery).  Built on frozen P.Grid/P.JParams.
# --------------------------------------------------------------------------------------------------
def f1_schedule(L: int, h_frac: float):
    """Return (act_a, act_b, h, D): member A intakes over [0,h); member B over [D-h, D). Same source,
    same total input; differ only in TIMING."""
    D = P.T_TOTAL - L
    h = max(1, int(round(h_frac * D)))
    s = CANON_SITE
    return {s: set(range(0, h))}, {s: set(range(D - h, D))}, h, D


def integrate_sched(active: dict, impulse_value: float):
    """Frozen-integration pattern (mirrors run_n1d_pilot.integrate) with a parameterized impulse."""
    coords = [(x, y) for x in range(P.W) for y in range(P.H)]
    grid = P.Grid(coords, P.JParams())
    for si in range(P.T_TOTAL):
        ext, extb = {}, {}
        for s, steps in active.items():
            if si in steps:
                ext[s] = ext.get(s, 0.0) + impulse_value
                extb[s] = extb.get(s, 0.0) + 1.0
        grid.integrate(lambda p: ext.get(p, 0.0), lambda p: extb.get(p, 0.0))
    return grid


def _gen_one(task):
    """Worker: integrate BOTH members of one independent F1 condition and return endpoints + digests."""
    L, h_frac, a = task
    act_a, act_b, h, D = f1_schedule(L, h_frac)
    imp = a * P.IMPULSE
    ga, gb = integrate_sched(act_a, imp), integrate_sched(act_b, imp)
    PA, XA = P.endpoint_fields(ga)
    PB, XB = P.endpoint_fields(gb)
    return {"L": L, "h_frac": h_frac, "amp": a, "h": h, "D": D,
            "PA": PA, "PB": PB, "XA": XA, "XB": XB,
            "digest_a": P._digest(ga), "digest_b": P._digest(gb)}


# --------------------------------------------------------------------------------------------------
# Failure instrumentation (identical to P.provisional_pass by construction; asserted below)
# --------------------------------------------------------------------------------------------------
def evaluate_match(m: dict):
    reasons = {"cell": [], "rho": [], "peak": [], "quiescent_abs": [], "joint": []}
    for f in P.P_FIELDS:
        nf = m["norm"][f]
        if m["mag"][f] < P.EPS_Q:
            if m["raw"][f]["cell"] > P.EPS_ABS:
                reasons["quiescent_abs"].append(f)
            continue
        if nf["cell"] > P.TAU_CELL:
            reasons["cell"].append(f)
        if nf["rho"] < P.R_MIN:
            reasons["rho"].append(f)
        if m["raw"][f]["peak"] > P.TAU_PEAK:
            reasons["peak"].append(f)
    if m["joint_norm"] > P.TAU_JOINT:
        reasons["joint"].append("joint")
    return (not any(reasons.values())), reasons


def _rank(a):
    order = np.argsort(a, kind="mergesort")
    r = np.empty(len(a), float)
    r[order] = np.arange(len(a))
    return r


def _pearson(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if x.size < 3 or np.std(x) < 1e-15 or np.std(y) < 1e-15:
        return float("nan")
    return float(np.corrcoef(x, y)[0, 1])


def _spearman(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if x.size < 3:
        return float("nan")
    rx, ry = _rank(x), _rank(y)
    if np.std(rx) < 1e-15 or np.std(ry) < 1e-15:
        return float("nan")
    return float(np.corrcoef(rx, ry)[0, 1])


# --------------------------------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------------------------------
def run(grid_vals, scales, log, jobs=1):
    t0 = time.time()
    tasks = [(L, hf, a) for L in grid_vals for hf in H_FRACS for a in AMPS]

    pairs = []
    if jobs and jobs > 1:
        import multiprocessing as mp
        ctx = mp.get_context("fork")
        with ctx.Pool(processes=jobs) as pool_proc:
            for i, res in enumerate(pool_proc.imap_unordered(_gen_one, tasks, chunksize=1), 1):
                pairs.append(res)
                if i % 4 == 0 or i == len(tasks):
                    log(f"    [gen] {i}/{len(tasks)} pairs  ({time.time()-t0:.1f}s, {jobs} workers, "
                        f"rss~{_rss_mb():.0f}MB)")
    else:
        for t in tasks:
            pairs.append(_gen_one(t))
        log(f"    [gen] {len(tasks)} pairs serial ({time.time()-t0:.1f}s)")

    pairs.sort(key=lambda r: (grid_vals.index(r["L"]), H_FRACS.index(r["h_frac"]), AMPS.index(r["amp"])))

    ae = "activationExposure"
    rows = []
    for p in pairs:
        m = P.p_only_match(p["PA"], p["PB"], scales)
        passed, reasons = evaluate_match(m)
        assert passed == P.provisional_pass(m), "instrumented pass != frozen provisional_pass"
        x_abs, x_rel, x_mag, x_ret = {}, {}, {}, {}
        for f in P.X_FIELDS:
            ia, ib = p["XA"][f][P.INTERIOR], p["XB"][f][P.INTERIOR]
            mag = float(max(np.max(np.abs(ia)), np.max(np.abs(ib))))
            d_abs = float(np.max(np.abs(ia - ib)))
            x_abs[f] = d_abs
            x_rel[f] = d_abs / max(1e-12, mag)
            x_mag[f] = mag
            x_ret[f] = bool(mag > P.X_MAG_FLOOR and (d_abs / max(1e-12, mag)) > P.X_REL_FLOOR)
        dP_raw = {f: float(np.max(np.abs(p["PA"][f][P.INTERIOR] - p["PB"][f][P.INTERIOR])))
                  for f in P.P_FIELDS}
        rows.append({
            "L": p["L"], "h_frac": p["h_frac"], "amp": p["amp"], "h": p["h"], "D": p["D"],
            "provisional_pass": passed, "reject_reasons": reasons,
            "binding_P_field": max(P.P_FIELDS, key=lambda f: m["norm"][f]["cell"]),
            "joint_norm": m["joint_norm"],
            "activation_cell_norm": m["norm"]["activation"]["cell"],
            "dP_activation": dP_raw["activation"],
            "X_abs_diff": x_abs, "X_rel_diff": x_rel, "X_mag": x_mag, "X_retained": x_ret,
            "X_retained_any": bool(any(x_ret.values())),
        })

    # ---- per-L summary ---------------------------------------------------------------------------
    summary = {}
    for L in grid_vals:
        sub = [r for r in rows if r["L"] == L]
        passed = [r for r in sub if r["provisional_pass"]]
        rej = {"cell": 0, "rho": 0, "peak": 0, "quiescent_abs": 0, "joint": 0}
        for r in sub:
            for k, v in r["reject_reasons"].items():
                if v:
                    rej[k] += 1
        ae_abs_all = [r["X_abs_diff"][ae] for r in sub]
        summary[str(L)] = {
            "n_conditions": len(sub), "n_valid": len(passed),
            "yield": len(passed) / max(1, len(sub)),
            "reject_hist": rej,
            "median_activation_cell_norm": float(np.median([r["activation_cell_norm"] for r in sub])),
            "median_AE_abs": float(np.median(ae_abs_all)),
            "median_AE_rel": float(np.median([r["X_rel_diff"][ae] for r in sub])),
            "n_AE_retained": sum(1 for r in sub if r["X_retained"][ae]),
            "n_AE_retained_valid": sum(1 for r in passed if r["X_retained"][ae]),
            "distinct_AE_abs": len({round(float(v), 9) for v in ae_abs_all}),
            "AE_abs_spread": float(max(ae_abs_all) - min(ae_abs_all)) if ae_abs_all else 0.0,
            "other_X_retained": {f: sum(1 for r in sub if r["X_retained"][f]) for f in P.X_FIELDS},
        }

    # ---- F-3 pre-registered residual-activation control ------------------------------------------
    def _assoc(subset):
        if len(subset) < 3:
            return {"n": len(subset)}
        da = [r["dP_activation"] for r in subset]
        dA = [r["X_abs_diff"][ae] for r in subset]
        return {"n": len(subset),
                "pearson(dP_act,|dAE|)": _pearson(da, dA),
                "spearman(dP_act,|dAE|)": _spearman(da, dA)}

    tight = [r for r in rows if r["activation_cell_norm"] <= TAU_CELL_TIGHT]
    residual_control = {
        "D_A_vanish_under_convergence": {
            "per_L": {str(L): {
                "median_activation_cell_norm": summary[str(L)]["median_activation_cell_norm"],
                "median_AE_abs": summary[str(L)]["median_AE_abs"],
                "median_AE_rel": summary[str(L)]["median_AE_rel"],
                "AE_retained_fraction": summary[str(L)]["n_AE_retained"] / max(1, summary[str(L)]["n_conditions"]),
            } for L in grid_vals},
            "association_all": _assoc(rows),
            "association_valid": _assoc([r for r in rows if r["provisional_pass"]]),
        },
        "D_B_tighter_activation_subset": {
            "tau_cell_tight": TAU_CELL_TIGHT,
            "n": len(tight),
            "n_valid": sum(1 for r in tight if r["provisional_pass"]),
            "AE_retained_fraction": (sum(1 for r in tight if r["X_retained"][ae]) / len(tight)) if tight else None,
        },
    }

    # ---- F-4 independent-yield roll-up -----------------------------------------------------------
    n_L = len(grid_vals)
    valid_total = sum(1 for r in rows if r["provisional_pass"])
    # independent conditions with >=1 valid tail
    by_cond = {}
    for r in rows:
        key = (round(r["h_frac"], 3), round(r["amp"], 3))
        by_cond.setdefault(key, {"valid_tails": 0, "max_AE_rel": 0.0, "AE_retained": False})
        if r["provisional_pass"]:
            by_cond[key]["valid_tails"] += 1
        by_cond[key]["max_AE_rel"] = max(by_cond[key]["max_AE_rel"], r["X_rel_diff"][ae])
        by_cond[key]["AE_retained"] = by_cond[key]["AE_retained"] or r["X_retained"][ae]
    f4 = {
        "n_independent_conditions": len(by_cond),
        "n_conditions_with_any_valid_tail": sum(1 for v in by_cond.values() if v["valid_tails"] > 0),
        "n_conditions_with_AE_retained": sum(1 for v in by_cond.values() if v["AE_retained"]),
        "valid_pairs_total": valid_total,
        "pairs_total": len(rows),
        "per_condition": {f"h={k[0]},a={k[1]}": v for k, v in sorted(by_cond.items())},
    }

    # ---- determinism re-run ----------------------------------------------------------------------
    det = False
    if pairs:
        r0 = _gen_one(tasks[0])
        det = bool(r0["digest_a"] == pairs[0]["digest_a"] and r0["digest_b"] == pairs[0]["digest_b"])
    log(f"  determinism re-run (L={pairs[0]['L']}, h_frac={pairs[0]['h_frac']}, a={pairs[0]['amp']}): "
        f"{'IDENTICAL' if det else 'DIVERGED'}")

    eps = {"PA": np.stack([np.stack([p["PA"][f] for f in P.P_FIELDS]) for p in pairs]),
           "PB": np.stack([np.stack([p["PB"][f] for f in P.P_FIELDS]) for p in pairs]),
           "XA": np.stack([np.stack([p["XA"][f] for f in P.X_FIELDS]) for p in pairs]),
           "XB": np.stack([np.stack([p["XB"][f] for f in P.X_FIELDS]) for p in pairs])}
    meta = [f"{p['L']}|{p['h_frac']}|{p['amp']}" for p in pairs]
    return {"rows": rows, "summary": summary, "residual_control": residual_control, "f4": f4,
            "determinism": det, "n_pairs": len(pairs), "pairs_endpoints": eps, "pairs_meta": meta}


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", type=str, default=",".join(str(x) for x in DEFAULT_GRID))
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--out-prefix", type=str, default="n1d_d2_feasibility")
    args = ap.parse_args()
    grid_vals = [int(x) for x in args.grid.split(",") if x.strip()]
    here = os.path.dirname(os.path.abspath(__file__))

    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    with open(os.path.join(here, "n1d_pilot.json")) as f:
        pilot = json.load(f)
    scales = {k: float(v) for k, v in pilot["pilot_scales_sf"].items()}

    log("=" * 118)
    log("PHASE N1-D — D2 feasibility refinement (frozen substrate; P-only matcher; independent schedules)")
    log("=" * 118)
    log(f"  T={P.T_TOTAL}  DW={P.DW}  impulse={P.IMPULSE}  grid={P.W}x{P.H}")
    log(f"  canonical source = {CANON_SITE} (SINGLE site; independence from schedule, not location)")
    log(f"  h_fracs = {H_FRACS}   amps = {AMPS}   tail grid L = {grid_vals}")
    log(f"  independent conditions = {len(H_FRACS)} x {len(AMPS)} x {len(grid_vals)} = "
        f"{len(H_FRACS)*len(AMPS)*len(grid_vals)} pairs")
    log(f"  PROVISIONAL rule (UNCHANGED): cell_norm<={P.TAU_CELL}, peak<={P.TAU_PEAK}, "
        f"rho>={P.R_MIN}, joint_norm<={P.TAU_JOINT}")
    log(f"  X-retention criterion (UNCHANGED): mag>{P.X_MAG_FLOOR} AND rel>{P.X_REL_FLOOR}")
    log(f"  scales source = 'pilot' (frozen s_f; UNCHANGED): "
        + ", ".join(f"{k}={scales[k]:.6g}" for k in P.P_FIELDS))

    guard = P.test_matcher_blindness()
    log(f"  matcher blindness guard: {json.dumps(guard)}")

    log(f"\n[RUN] generating + matching  (jobs={args.jobs}) ...")
    res = run(grid_vals, scales, log, jobs=args.jobs)

    # ---- report F-1 / F-2 ------------------------------------------------------------------------
    log("\n" + "-" * 118)
    log("F-1/F-2  INDEPENDENT MATCHING YIELD & ACCUMULATOR RETENTION vs TAIL LENGTH")
    log("-" * 118)
    log(f"  {'L':>5} | {'valid/n':>8} | {'yield':>5} | {'median act cell_norm':>20} | "
        f"{'median |dAE|':>12} | {'median dAE rel':>14} | {'AE ret':>6} | {'distinct |dAE|':>14}")
    for L in grid_vals:
        d = res["summary"][str(L)]
        log(f"  {L:>5} | {d['n_valid']:>3}/{d['n_conditions']:<4} | {d['yield']:>5.2f} | "
            f"{d['median_activation_cell_norm']:>20.4f} | {d['median_AE_abs']:>12.3e} | "
            f"{d['median_AE_rel']:>14.4f} | {d['n_AE_retained']:>3}/{d['n_conditions']:<2} | "
            f"{d['distinct_AE_abs']:>14}")
    log("  (activation cell_norm <= 0.10 AND median dAE rel > 0.20 = the sought F-2 window)")

    # ---- other-X retention -----------------------------------------------------------------------
    log("\n" + "-" * 118)
    log("OTHER ACCUMULATORS RETAINED (count of conditions retaining each X field, per L)")
    log("-" * 118)
    log(f"  {'L':>5} | " + " | ".join(f"{f[:9]:>9}" for f in P.X_FIELDS))
    for L in grid_vals:
        d = res["summary"][str(L)]
        log(f"  {L:>5} | " + " | ".join(f"{d['other_X_retained'][f]:>9}" for f in P.X_FIELDS))

    # ---- F-3 residual control --------------------------------------------------------------------
    rc = res["residual_control"]
    log("\n" + "-" * 118)
    log("F-3  PRE-REGISTERED RESIDUAL-ACTIVATION CONTROL")
    log("-" * 118)
    log("  D-A vanish-under-convergence (does AE retention survive as the activation residual -> 0?):")
    log(f"    {'L':>5} | {'median act cell_norm':>20} | {'median dAE rel':>14} | {'AE ret frac':>11}")
    for L in grid_vals:
        b = rc["D_A_vanish_under_convergence"]["per_L"][str(L)]
        log(f"    {L:>5} | {b['median_activation_cell_norm']:>20.4f} | {b['median_AE_rel']:>14.4f} | "
            f"{b['AE_retained_fraction']:>11.2f}")
    aa = rc["D_A_vanish_under_convergence"]["association_all"]
    if "pearson(dP_act,|dAE|)" in aa:
        log(f"    association (all): n={aa['n']}  pearson={aa['pearson(dP_act,|dAE|)']:.3f}  "
            f"spearman={aa['spearman(dP_act,|dAE|)']:.3f}")
    db = rc["D_B_tighter_activation_subset"]
    log(f"  D-B tighter-activation subset (act cell_norm <= {db['tau_cell_tight']}): "
        f"n={db['n']}  valid={db['n_valid']}  AE retained fraction={db['AE_retained_fraction']}")

    # ---- F-4 -------------------------------------------------------------------------------------
    f4 = res["f4"]
    log("\n" + "-" * 118)
    log("F-4  INDEPENDENT-CONDITION YIELD")
    log("-" * 118)
    log(f"  independent conditions = {f4['n_independent_conditions']}  "
        f"with any valid tail = {f4['n_conditions_with_any_valid_tail']}  "
        f"with AE retained = {f4['n_conditions_with_AE_retained']}")
    log(f"  valid pairs = {f4['valid_pairs_total']}/{f4['pairs_total']}")

    log(f"\n  determinism: {'IDENTICAL' if res['determinism'] else 'DIVERGED'}")

    substrate_sha = _sha256(os.path.join(here, "java_faithful_substrate.py"))
    pilot_sha = {n: _sha256(os.path.join(here, n)) for n in
                 ("n1d_pilot.json", "n1d_pilot.log", "n1d_pilot_pairs.npz")}
    log(f"  substrate sha256 = {substrate_sha}")

    out = {
        "protocol": "N1-D D2 Feasibility Refinement (pre-registered)",
        "stage": "D2 feasibility refinement (NOT confirmatory D2)",
        "apparatus": {"T_total": P.T_TOTAL, "dw": P.DW, "impulse": P.IMPULSE, "grid": [P.W, P.H],
                      "interior": [P.INTERIOR[0].stop - P.INTERIOR[0].start,
                                   P.INTERIOR[1].stop - P.INTERIOR[1].start],
                      "P_fields": list(P.P_FIELDS), "X_fields": list(P.X_FIELDS)},
        "pre_registration": {
            "canon_site": list(CANON_SITE), "h_fracs": list(H_FRACS), "amps": list(AMPS),
            "tail_grid": grid_vals, "tau_cell_tight": TAU_CELL_TIGHT,
            "independence": "distinct (h_frac,amp) schedules at ONE site; location not varied",
            "anchor": "h_frac=0.5, amp=1.0 reproduces the pilot F1 schedule",
            "matcher": "run_n1d_pilot.p_only_match + provisional_pass (UNCHANGED)",
            "retention": "mag>1e-6 AND rel>0.20 (UNCHANGED)",
            "scales_source": "pilot (frozen n1d_pilot.json:pilot_scales_sf)",
        },
        "provisional": {"q_target": P.Q_TARGET, "tau_cell": P.TAU_CELL, "tau_peak": P.TAU_PEAK,
                        "r_min": P.R_MIN, "tau_joint": P.TAU_JOINT, "eps_q": P.EPS_Q,
                        "eps_abs": P.EPS_ABS, "x_mag_floor": P.X_MAG_FLOOR, "x_rel_floor": P.X_REL_FLOOR,
                        "unchanged": True},
        "scales": scales,
        "matcher_blindness_guard": guard,
        "substrate_sha256": substrate_sha,
        "pilot_artifacts_sha256": pilot_sha,
        "determinism": res["determinism"],
        "n_pairs": res["n_pairs"],
        "summary": res["summary"],
        "residual_control": res["residual_control"],
        "f4": res["f4"],
        "rows": res["rows"],
    }
    with open(os.path.join(here, f"{args.out_prefix}.json"), "w") as f:
        json.dump(out, f, indent=2, default=float)
    np.savez_compressed(
        os.path.join(here, f"{args.out_prefix}_pairs.npz"),
        PA=res["pairs_endpoints"]["PA"], PB=res["pairs_endpoints"]["PB"],
        XA=res["pairs_endpoints"]["XA"], XB=res["pairs_endpoints"]["XB"],
        meta=np.array(res["pairs_meta"]),
        p_fields=np.array(P.P_FIELDS), x_fields=np.array(P.X_FIELDS),
    )
    log(f"\n  wrote {args.out_prefix}.json + .log + _pairs.npz")
    log(f"  total elapsed {time.time()-t0:.1f}s  (peak rss={_rss_mb():.0f}MB)")

    with open(os.path.join(here, f"{args.out_prefix}.log"), "w") as f:
        f.write("\n".join(log_lines) + "\n")


if __name__ == "__main__":
    main()
