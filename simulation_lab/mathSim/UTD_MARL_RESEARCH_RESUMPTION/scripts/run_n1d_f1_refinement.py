"""
run_n1d_f1_refinement.py
========================

PHASE N1-D — F1 TARGETED FEASIBILITY REFINEMENT (EXECUTION).

Purpose (per the authorized task "N1-D F1 Targeted Refinement — Feasibility and Reproducibility
Audit"):
    Determine whether the F1 (recency) pilot observation — a possible surviving `activationExposure`
    difference in a P-only-matched pair — is REPRODUCIBLE across a larger set of independently
    generated F1 history pairs, using the ALREADY-APPROVED P-only matching rules UNCHANGED.

This is a FEASIBILITY REFINEMENT, NOT the confirmatory N1-D experiment. It does NOT authorize or run
D1/D2/D3, does NOT use any readout, does NOT modify the substrate, does NOT relax matching
thresholds, does NOT select pairs after inspecting X, and does NOT overwrite any original pilot
artifact. It tries to FALSIFY the apparent F1 signal; a reproducible negative is useful.

FROZEN REUSE
    The matching logic, history generator, integrator, endpoint extraction, definitions of P and X,
    the interior mask, and all thresholds are obtained by IMPORTING `run_n1d_pilot` — the exact code
    that produced the pilot. Nothing is re-implemented, so the matching rule is byte-identical.
    The per-field reference scale `s_f` is REUSED from the pilot (`n1d_pilot.json:pilot_scales_sf`)
    so the normalization is identical to the pilot; it is NOT recomputed from the new pairs.

WHAT CHANGES (the refinement's only degree of freedom)
    The F1 SOURCE-SITE POOL is expanded. The pilot used SINGLE_POOL[:2] = [(2,8),(4,8)] (two
    instantiations). This script uses EXPANDED_POOL (24 distinct interior single-source sites),
    preserving the original two as the first two entries. Every additional site is an INDEPENDENT
    F1 history (different source location, identical pre-registered early-vs-late intake structure).

POOL-RATIONALE (feasibility rationale, NOT a power claim)
    The pilot's F1 matching yield at L=300 was 1/2 (0.50). A pool of 24 sites gives an expected
    ~12 valid matched pairs at L=300 if that yield holds — the minimum needed to see whether a
    surviving `activationExposure` difference is CONSISTENT across independent valid pairs rather
    than a single-pair accident. This is a feasibility choice, not a statistical power claim.

DETERMINISM
    No RNG is used anywhere in generation. A "pair" is fully identified by (L, source site). The
    site list is the generation seed; it is recorded verbatim.

Outputs (new paths; original pilot artifacts untouched):
    n1d_f1_refinement.json              (machine-readable, reproduces every number in the report)
    n1d_f1_refinement.log               (human-readable log)
    n1d_f1_refinement_pairs.npz         (endpoint arrays for integrity/audit)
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

import run_n1d_pilot as P  # frozen pilot code: matcher, generator, integrator, constants  # noqa: E402

# --------------------------------------------------------------------------------------------------
# Refinement configuration (constants NOT shared with the pilot are named here)
# --------------------------------------------------------------------------------------------------
# Expanded F1 source pool.  The ORIGINAL pilot's F1 sites are SINGLE_POOL[:2] = [(2,8),(4,8)] and are
# preserved as the first two entries; the original 7-site row is preserved in full; 17 further
# interior sites are added (rows y=6/10/12, same even-x pattern).  All are interior cells.
ORIGINAL_SINGLE_POOL = [(2, 8), (4, 8), (6, 8), (8, 8), (10, 8), (12, 8), (14, 8)]
EXPANDED_POOL = ORIGINAL_SINGLE_POOL + [
    (2, 6), (4, 6), (6, 6), (8, 6), (10, 6), (12, 6), (14, 6),
    (2, 10), (4, 10), (6, 10), (8, 10), (10, 10), (12, 10), (14, 10),
    (4, 12), (8, 12), (12, 12),
]

# Descriptive "marginal match" labels — these DO NOT change the pass/fail rule.  A passing pair is
# labelled marginal if any binding quantity sits within a small band of its threshold, so the report
# can separate marginal passes from comfortable passes.
MARGIN_FRAC = 0.10          # cell/joint within the top 10% of the threshold band
MARGIN_RHO = 0.005          # rho within 0.005 of r_min
# peak displacement is integer-valued with threshold 1.0, so peak == 1 is "at the threshold".


def _sha256(path: str) -> str:
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return "MISSING"


def _rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


# --------------------------------------------------------------------------------------------------
# Failure-reason instrumentation.  BY CONSTRUCTION identical to P.provisional_pass (asserted below),
# but additionally records WHICH criterion rejected the pair (never reads X).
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
    passed = not any(reasons.values())
    return passed, reasons


def is_marginal(m: dict) -> dict:
    """Descriptive label only (never changes pass/fail).  Returns per-reason marginal flags."""
    flags = {"cell": False, "rho": False, "peak": False, "joint": False}
    for f in P.P_FIELDS:
        nf = m["norm"][f]
        if m["mag"][f] < P.EPS_Q:
            continue
        if nf["cell"] > (1.0 - MARGIN_FRAC) * P.TAU_CELL:
            flags["cell"] = True
        if nf["rho"] < (P.R_MIN + MARGIN_RHO):
            flags["rho"] = True
        if m["raw"][f]["peak"] >= P.TAU_PEAK:      # integer peak at the threshold (=1) counts marginal
            flags["peak"] = True
    if m["joint_norm"] > (1.0 - MARGIN_FRAC) * P.TAU_JOINT:
        flags["joint"] = True
    return {"marginal": any(flags.values()), "flags": flags}


def _gen_one(task):
    """Worker: integrate BOTH members of one F1 pair and return endpoints.  Uses the FROZEN
    generator/integrator from `run_n1d_pilot` verbatim."""
    L, inst, site = task
    D = P.T_TOTAL - L
    act_a, act_b = P.gen_members("F1", D, (site,))
    ga, gb = P.integrate(act_a), P.integrate(act_b)
    PA, XA = P.endpoint_fields(ga)
    PB, XB = P.endpoint_fields(gb)
    return {"L": L, "inst": inst, "site": site, "PA": PA, "PB": PB, "XA": XA, "XB": XB,
            "digest_a": P._digest(ga), "digest_b": P._digest(gb)}


def _rank(a):
    order = np.argsort(a, kind="mergesort")
    ranks = np.empty(len(a), float)
    ranks[order] = np.arange(len(a))
    return ranks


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
# Main refinement
# --------------------------------------------------------------------------------------------------
def run_refinement(grid_vals, sites, scales, log, jobs=1):
    t0 = time.time()
    tasks = [(L, inst, site) for L in grid_vals for inst, site in enumerate(sites)]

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

    pairs.sort(key=lambda r: (grid_vals.index(r["L"]), r["inst"]))

    # ---- matching (P only) + post-hoc X description ------------------------------------------------
    rows = []
    for p in pairs:
        m = P.p_only_match(p["PA"], p["PB"], scales)
        passed, reasons = evaluate_match(m)
        # equivalence guard: instrumentation must agree with the frozen pass rule
        assert passed == P.provisional_pass(m), "instrumented pass != frozen provisional_pass"
        marg = is_marginal(m)
        # X inspected ONLY here, AFTER the match is final; never feeds back.
        x_abs, x_rel, x_mag, x_ret = {}, {}, {}, {}
        for f in P.X_FIELDS:
            ia, ib = p["XA"][f][P.INTERIOR], p["XB"][f][P.INTERIOR]
            mag = float(max(np.max(np.abs(ia)), np.max(np.abs(ib))))
            d_abs = float(np.max(np.abs(ia - ib)))
            x_abs[f] = d_abs
            x_rel[f] = d_abs / max(1e-12, mag)
            x_mag[f] = mag
            x_ret[f] = bool(mag > P.X_MAG_FLOOR and (d_abs / max(1e-12, mag)) > P.X_REL_FLOOR)
        # residual present-state activation (for the activationExposure association analysis)
        dP_raw = {}
        for f in P.P_FIELDS:
            dP_raw[f] = float(np.max(np.abs(p["PA"][f][P.INTERIOR] - p["PB"][f][P.INTERIOR])))
        # binding P field = the field with the largest normalized cell distance
        bind = max(P.P_FIELDS, key=lambda f: m["norm"][f]["cell"])
        rows.append({
            "L": p["L"], "inst": p["inst"], "site": list(p["site"]),
            "provisional_pass": passed, "reject_reasons": reasons,
            "marginal": marg["marginal"], "marginal_flags": marg["flags"],
            "binding_P_field": bind,
            "joint_norm": m["joint_norm"], "norm": m["norm"], "raw": m["raw"], "mag": m["mag"],
            "dP_raw": dP_raw,
            "X_abs_diff": x_abs, "X_rel_diff": x_rel, "X_mag": x_mag, "X_retained": x_ret,
            "X_retained_any": bool(any(x_ret.values())),
        })

    # ---- per-L summary -----------------------------------------------------------------------------
    summary = {}
    for L in grid_vals:
        sub = [r for r in rows if r["L"] == L]
        passed = [r for r in sub if r["provisional_pass"]]
        rej_hist = {"cell": 0, "rho": 0, "peak": 0, "quiescent_abs": 0, "joint": 0}
        for r in sub:
            for k, v in r["reject_reasons"].items():
                if v:
                    rej_hist[k] += 1
        summary[str(L)] = {
            "n_pairs": len(sub), "pass": len(passed), "yield": len(passed) / max(1, len(sub)),
            "marginal_pass": sum(1 for r in passed if r["marginal"]),
            "comfortable_pass": sum(1 for r in passed if not r["marginal"]),
            "reject_hist_pairs": rej_hist,
            "median_joint_norm": float(np.median([r["joint_norm"] for r in sub])),
            "median_norm_cell": {f: float(np.median([r["norm"][f]["cell"] for r in sub]))
                                 for f in P.P_FIELDS},
            "median_x_abs": {f: float(np.median([r["X_abs_diff"][f] for r in sub])) for f in P.X_FIELDS},
            "median_x_rel": {f: float(np.median([r["X_rel_diff"][f] for r in sub])) for f in P.X_FIELDS},
            "matched_median_x_abs": {f: float(np.median([r["X_abs_diff"][f] for r in passed]))
                                     for f in P.X_FIELDS} if passed else None,
            "matched_X_retained_count": sum(1 for r in passed if r["X_retained_any"]),
        }

    # ---- accumulator analysis on VALID matched pairs ----------------------------------------------
    matched = [r for r in rows if r["provisional_pass"]]
    ae = "activationExposure"
    ae_pairs = []
    for r in matched:
        ae_pairs.append({
            "L": r["L"], "inst": r["inst"], "site": r["site"],
            "abs": r["X_abs_diff"][ae], "rel": r["X_rel_diff"][ae], "mag": r["X_mag"][ae],
            "retained": r["X_retained"][ae],
            "exceeds_abs_floor": bool(r["X_mag"][ae] > P.X_MAG_FLOOR),
            "exceeds_rel_thresh": bool(r["X_rel_diff"][ae] > P.X_REL_FLOOR),
            "dP_activation": r["dP_raw"]["activation"],
            "marginal_match": r["marginal"],
        })
    # association of activationExposure residual with residual present-state fields
    def _assoc(subset):
        if len(subset) < 3:
            return {"n": len(subset)}
        da = [r["dP_raw"]["activation"] for r in subset]
        dA = [r["X_abs_diff"][ae] for r in subset]
        out = {"n": len(subset),
               "pearson_dA_vs_AE": _pearson(da, dA),
               "spearman_dA_vs_AE": _spearman(da, dA)}
        for f in P.P_FIELDS:
            out[f"spearman_dP_{f}_vs_AE"] = _spearman([r["dP_raw"][f] for r in subset], dA)
        return out
    ae_analysis = {
        "valid_matched_pairs": len(matched),
        "valid_pairs_retaining_AE": sum(1 for r in ae_pairs if r["retained"]),
        "valid_pairs_exceeding_abs_floor": sum(1 for r in ae_pairs if r["exceeds_abs_floor"]),
        "valid_pairs_exceeding_rel_thresh": sum(1 for r in ae_pairs if r["exceeds_rel_thresh"]),
        "per_valid_pair": ae_pairs,
        "by_L": {str(L): {"n_valid": sum(1 for r in ae_pairs if r["L"] == L),
                          "n_retained_AE": sum(1 for r in ae_pairs if r["L"] == L and r["retained"]),
                          "median_abs": float(np.median([r["abs"] for r in ae_pairs if r["L"] == L]))
                          if any(r["L"] == L for r in ae_pairs) else None,
                          "median_rel": float(np.median([r["rel"] for r in ae_pairs if r["L"] == L]))
                          if any(r["L"] == L for r in ae_pairs) else None}
                 for L in grid_vals},
        "association_all_generated": _assoc(rows),
        "association_valid_matched": _assoc(matched),
    }

    # ---- sensitivity: jackknife over sites (drop-one-pair) -----------------------------------------
    sens = {"jackknife": []}
    if matched:
        base = sum(1 for r in matched if r["X_retained"][ae]) / len(matched)
        for r in matched:
            rest = [q for q in matched if q is not r]
            if not rest:
                continue
            frac = sum(1 for q in rest if q["X_retained"][ae]) / len(rest)
            sens["jackknife"].append({"drop_site": r["site"], "drop_L": r["L"],
                                      "retained_fraction_remaining": frac,
                                      "changed": bool(abs(frac - base) > 1e-9)})
        sens["base_retained_fraction"] = base
    sens["dependent_on_single_L"] = bool(len({r["L"] for r in matched}) <= 1)
    sens["dependent_on_single_site"] = bool(len(matched) <= 1)
    sens["matched_L_values"] = sorted({r["L"] for r in matched})
    sens["matched_sites"] = [r["site"] for r in matched]

    # ---- determinism re-run ------------------------------------------------------------------------
    det = False
    if pairs:
        t0e = tasks[0]
        res0 = _gen_one(t0e)
        det = bool(res0["digest_a"] == pairs[0]["digest_a"] and res0["digest_b"] == pairs[0]["digest_b"])
    log(f"  determinism re-run (L={pairs[0]['L']}, site={pairs[0]['site']}): "
        f"{'IDENTICAL' if det else 'DIVERGED'}")

    PA_stack = np.stack([np.stack([p["PA"][f] for f in P.P_FIELDS]) for p in pairs])
    PB_stack = np.stack([np.stack([p["PB"][f] for f in P.P_FIELDS]) for p in pairs])
    XA_stack = np.stack([np.stack([p["XA"][f] for f in P.X_FIELDS]) for p in pairs])
    XB_stack = np.stack([np.stack([p["XB"][f] for f in P.X_FIELDS]) for p in pairs])
    return {"rows": rows, "summary": summary, "n_pairs": len(pairs), "determinism": det,
            "ae_analysis": ae_analysis, "sensitivity": sens,
            "pairs_endpoints": {"PA": PA_stack, "PB": PB_stack, "XA": XA_stack, "XB": XB_stack},
            "pairs_meta": [{"L": p["L"], "inst": p["inst"], "site": list(p["site"])} for p in pairs]}


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser()
    ap.add_argument("--grid", type=str, default="50,100,150,200,250,300,350",
                    help="tail lengths (must preserve 300 and 350)")
    ap.add_argument("--pool", type=int, default=len(EXPANDED_POOL))
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--out-prefix", type=str, default="n1d_f1_refinement",
                    help="output filename prefix (use a temp prefix for re-runs; never clobber canonical)")
    args = ap.parse_args()
    grid_vals = [int(x) for x in args.grid.split(",") if x.strip()]
    sites = EXPANDED_POOL[:args.pool]

    here = os.path.dirname(os.path.abspath(__file__))
    pilot_json = os.path.join(here, "n1d_pilot.json")

    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    # ---- load frozen normalization -----------------------------------------------------------------
    with open(pilot_json) as f:
        pilot = json.load(f)
    pilot_scales = {k: float(v) for k, v in pilot["pilot_scales_sf"].items()}

    log("=" * 118)
    log("PHASE N1-D — F1 targeted feasibility refinement (frozen substrate; P-only matcher; X-blind)")
    log("=" * 118)
    log(f"  T={P.T_TOTAL}  DW={P.DW}  impulse={P.IMPULSE}  grid={P.W}x{P.H}")
    log(f"  families = ('F1',)  (single family)")
    log(f"  tail grid L = {grid_vals}")
    log(f"  PROVISIONAL rule (UNCHANGED): cell_norm<={P.TAU_CELL}, peak<={P.TAU_PEAK}, "
        f"rho>={P.R_MIN}, joint_norm<={P.TAU_JOINT}; quiescent EPS_Q={P.EPS_Q}, EPS_ABS={P.EPS_ABS}")
    log(f"  X-retention criterion (UNCHANGED): mag>{P.X_MAG_FLOOR} AND rel>{P.X_REL_FLOOR}")
    log(f"  source pool = {len(sites)} sites (original pilot sites first: {ORIGINAL_SINGLE_POOL[:2]})")
    log("  scales source = 'pilot' (frozen s_f reused; normalization UNCHANGED): "
        + ", ".join(f'{k}={pilot_scales[k]:.6g}' for k in P.P_FIELDS))

    guard = P.test_matcher_blindness()
    log(f"  matcher blindness guard: {json.dumps(guard)}")

    scales = pilot_scales

    log(f"\n[RUN] generating + matching  (jobs={args.jobs}) ...")
    res = run_refinement(grid_vals, sites, scales, log, jobs=args.jobs)

    # ---- report: matching yield ----------------------------------------------------------------
    log("\n" + "-" * 118)
    log("A. MATCHING YIELD vs TAIL LENGTH  (F1; P only; unchanged provisional rule)")
    log("-" * 118)
    log(f"  {'L':>5} | {'gen':>4} | {'valid':>5} | {'yield':>6} | {'marg':>4} | {'comfort':>7} | reject-pairs(cell/rho/peak/qabs/joint)")
    for L in grid_vals:
        d = res["summary"][str(L)]
        rh = d["reject_hist_pairs"]
        log(f"  {L:>5} | {d['n_pairs']:>4} | {d['pass']:>5} | {d['yield']:>6.2f} | "
            f"{d['marginal_pass']:>4} | {d['comfortable_pass']:>7} | "
            f"{rh['cell']}/{rh['rho']}/{rh['peak']}/{rh['quiescent_abs']}/{rh['joint']}")

    # ---- report: X differences on valid pairs --------------------------------------------------
    matched = [r for r in res["rows"] if r["provisional_pass"]]
    log("\n" + "-" * 118)
    log("B. X ACCUMULATOR DIFFERENCES ON VALID MATCHED PAIRS  (post-match readout; all six fields)")
    log("-" * 118)
    if not matched:
        log("  NO valid matched pairs -> nothing to report (inconclusive).")
    else:
        log(f"  {'L':>5} {'inst':>4} {'site':>10} | " + " | ".join(f"{f[:9]:>10}" for f in P.X_FIELDS)
            + " | marg")
        for r in matched:
            log(f"  {r['L']:>5} {r['inst']:>4} {str(r['site']):>10} | "
                + " | ".join(f"{r['X_abs_diff'][f]:>10.2e}" for f in P.X_FIELDS)
                + f" | {str(r['marginal'])}")
        log("  (values are max|dX| over the interior; see JSON for rel and magnitude)")

    # ---- report: activationExposure persistence -------------------------------------------------
    ae = res["ae_analysis"]
    log("\n" + "-" * 118)
    log("C. activationExposure PERSISTENCE")
    log("-" * 118)
    log(f"  valid matched pairs = {ae['valid_matched_pairs']}; "
        f"retaining activationExposure = {ae['valid_pairs_retaining_AE']}; "
        f"exceeding abs floor = {ae['valid_pairs_exceeding_abs_floor']}; "
        f"exceeding rel thresh = {ae['valid_pairs_exceeding_rel_thresh']}")
    for L in grid_vals:
        b = ae["by_L"][str(L)]
        log(f"    L={L:>3}: n_valid={b['n_valid']}  n_retained_AE={b['n_retained_AE']}  "
            f"median|dAE|={b['median_abs']}  median rel={b['median_rel']}")

    # ---- report: association --------------------------------------------------------------------
    assoc = ae["association_valid_matched"]
    log("\n" + "-" * 118)
    log("D. activationExposure RESIDUAL vs RESIDUAL PRESENT-STATE FIELDS (association)")
    log("-" * 118)
    if "spearman_dA_vs_AE" in assoc:
        log(f"  valid matched pairs n={assoc['n']}: "
            f"spearman(dP_activation,|dAE|)={assoc['spearman_dA_vs_AE']:.3f}  "
            f"pearson={assoc['pearson_dA_vs_AE']:.3f}")
        for f in P.P_FIELDS:
            log(f"    spearman(dP_{f:20s}, |dAE|) = {assoc[f'spearman_dP_{f}_vs_AE']:+.3f}")
    else:
        log(f"  insufficient valid matched pairs for association (n={assoc.get('n')}).")

    # ---- report: sensitivity --------------------------------------------------------------------
    log("\n" + "-" * 118)
    log("E. SENSITIVITY / ROBUSTNESS")
    log("-" * 118)
    s = res["sensitivity"]
    log(f"  matched L values = {s['matched_L_values']}  |  single-L? {s['dependent_on_single_L']}")
    log(f"  number of valid matched pairs = {len(matched)}  |  single-site? {s['dependent_on_single_site']}")
    if "base_retained_fraction" in s:
        changed = sum(1 for j in s["jackknife"] if j["changed"])
        log(f"  base retained fraction (valid pairs) = {s['base_retained_fraction']:.3f}; "
            f"jackknife changes classification in {changed}/{len(s['jackknife'])} drop-one cases")

    log(f"\n  determinism: {'IDENTICAL' if res['determinism'] else 'DIVERGED'}")

    # ---- integrity ------------------------------------------------------------------------------
    substrate_sha = _sha256(os.path.join(here, "java_faithful_substrate.py"))
    pilot_sha = {n: _sha256(os.path.join(here, n)) for n in
                 ("n1d_pilot.json", "n1d_pilot.log", "n1d_pilot_pairs.npz")}
    log(f"  substrate sha256 = {substrate_sha}")
    for n, h in pilot_sha.items():
        log(f"  pilot artifact {n} sha256 = {h}")

    # ---- write outputs --------------------------------------------------------------------------
    out = {
        "protocol": "N1-D F1 Targeted Refinement — Feasibility and Reproducibility Audit",
        "stage": "F1 feasibility refinement (NOT confirmatory N1-D)",
        "apparatus": {"T_total": P.T_TOTAL, "dw": P.DW, "impulse": P.IMPULSE, "grid": [P.W, P.H],
                      "interior": [P.INTERIOR[0].stop - P.INTERIOR[0].start,
                                   P.INTERIOR[1].stop - P.INTERIOR[1].start],
                      "P_fields": list(P.P_FIELDS), "X_fields": list(P.X_FIELDS)},
        "provisional": {"q_target": P.Q_TARGET, "tau_cell": P.TAU_CELL, "tau_peak": P.TAU_PEAK,
                        "r_min": P.R_MIN, "tau_joint": P.TAU_JOINT, "eps_q": P.EPS_Q,
                        "eps_abs": P.EPS_ABS, "x_mag_floor": P.X_MAG_FLOOR, "x_rel_floor": P.X_REL_FLOOR,
                        "unchanged": True},
        "margin_labels": {"margin_frac": MARGIN_FRAC, "margin_rho": MARGIN_RHO,
                          "note": "descriptive only; does not change pass/fail"},
        "pool_rationale": {
            "choice": len(sites),
            "original_pilot_sites": ORIGINAL_SINGLE_POOL[:2],
            "rule": "original 7-site row preserved; 17 further interior sites added (rows y=6/10/12)",
            "rationale": "pilot F1 yield at L=300 was 1/2 (0.50); 24 sites -> ~12 expected valid pairs "
                         "at L=300, the minimum to test consistency across independent valid pairs. "
                         "This is a feasibility rationale, NOT a statistical power claim.",
            "no_rng": True, "seed_definition": "the ordered source-site list (recorded verbatim)"},
        "sites": [list(s) for s in sites],
        "grid": grid_vals,
        "scales_source": "pilot",
        "scales": scales,
        "pilot_scales_sf": pilot_scales,
        "matcher_blindness_guard": guard,
        "substrate_sha256": substrate_sha,
        "pilot_artifacts_sha256": pilot_sha,
        "determinism": res["determinism"],
        "n_pairs": res["n_pairs"],
        "summary": res["summary"],
        "ae_analysis": ae,
        "sensitivity": s,
        "rows": res["rows"],
    }
    with open(os.path.join(here, f"{args.out_prefix}.json"), "w") as f:
        json.dump(out, f, indent=2, default=float)
    eps = res["pairs_endpoints"]
    np.savez_compressed(
        os.path.join(here, f"{args.out_prefix}_pairs.npz"),
        PA=eps["PA"], PB=eps["PB"], XA=eps["XA"], XB=eps["XB"],
        meta=np.array([f"F1|{p['L']}|{p['inst']}|{p['site'][0]},{p['site'][1]}"
                       for p in res["pairs_meta"]]),
        p_fields=np.array(P.P_FIELDS), x_fields=np.array(P.X_FIELDS),
    )
    log(f"\n  wrote {args.out_prefix}.json + {args.out_prefix}.log + {args.out_prefix}_pairs.npz")
    log(f"  total elapsed {time.time()-t0:.1f}s  (peak rss={_rss_mb():.0f}MB)")

    with open(os.path.join(here, f"{args.out_prefix}.log"), "w") as f:
        f.write("\n".join(log_lines) + "\n")


if __name__ == "__main__":
    main()
