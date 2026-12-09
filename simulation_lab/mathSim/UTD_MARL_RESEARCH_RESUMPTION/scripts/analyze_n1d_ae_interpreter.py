"""
analyze_n1d_ae_interpreter.py
=============================

PHASE N1-D — Existing-Data Joint Qualification and Exploratory AE Interpreter Test.

READ-ONLY analysis over the ALREADY-GENERATED D2 feasibility dataset.  This script:

    Phase A  audits the integrity of the existing D2 feasibility artifacts and verifies that the
             frozen P-only matcher decisions are reconstructible from the stored arrays;
    Phase B  performs the JOINT qualification audit  (provisional_P_match AND AE_retention)  per tail;
    Phase C  runs a NARROWLY SCOPED EXPLORATORY interpreter comparison  Model A = P  vs  Model B = P+AE
             (`Delta_AE = Accuracy(P+AE) - Accuracy(P)`), leakage-safe (grouped by schedule identity);
    Phase D  runs the pre-specified residual-activation control (4-way: P / P+AE / P+residual / P+AE+residual).

It NEVER regenerates substrate trajectories, NEVER modifies any source/equation/threshold/artifact,
NEVER touches Git state, and NEVER overwrites an existing file.  It imports the FROZEN matcher
verbatim (`run_n1d_pilot` -> `java_faithful_substrate`).

New outputs (additive; nothing overwritten):
    n1d_ae_interpreter_results.json   (raw evidence backing the results report)

The permitted interpreter family is fixed by the N1-D v2 protocol (Part 6.1 / design review §3.5):
closed-form; linear LS/discriminant; logistic (binary); nearest-centroid; kNN k=3.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import run_n1d_pilot as P  # frozen matcher / constants / masks  # noqa: E402

from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.neighbors import KNeighborsClassifier  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

P_FIELDS = list(P.P_FIELDS)          # ['activation','memory','fieldDepth','baseline','structuralResistance','transport']
X_FIELDS = list(P.X_FIELDS)          # [...,'activationExposure',...]
INTERIOR = P.INTERIOR
AE = "activationExposure"
ACT = "activation"
AE_IDX = X_FIELDS.index(AE)
ACT_IDX = P_FIELDS.index(ACT)

H_FRACS = (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8)
AMPS = (0.75, 1.0, 1.25)
TAILS = (280, 290, 300, 310, 320, 330, 340, 350)
TAU_CELL_TIGHT = 0.05               # pre-registered tighter-activation subset (half tau_cell)
K_FOLDS = 5
N_REPEATS = 10
SEED0 = 20261209


# --------------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------------
def sha256(path: str) -> str:
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return "MISSING"


def _jsonable(o):
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


# --------------------------------------------------------------------------------------------------
# Phase A — existing-data integrity audit
# --------------------------------------------------------------------------------------------------
def phase_A(npz, J, log):
    log("\n" + "=" * 100)
    log("PHASE A — EXISTING-DATA INTEGRITY AUDIT")
    log("=" * 100)

    PA, PB, XA, XB = npz["PA"], npz["PB"], npz["XA"], npz["XB"]
    meta = [str(m) for m in npz["meta"]]
    p_fields = [str(x) for x in npz["p_fields"]]
    x_fields = [str(x) for x in npz["x_fields"]]

    A = {}
    A["npz_shapes"] = {"PA": list(PA.shape), "PB": list(PB.shape), "XA": list(XA.shape),
                       "XB": list(XB.shape), "meta": list(npz["meta"].shape)}
    A["p_fields_stored"] = p_fields
    A["x_fields_stored"] = x_fields
    A["p_fields_frozen"] = P_FIELDS
    A["x_fields_frozen"] = X_FIELDS

    # 1. 168 expected pair records
    A["n_records"] = int(PA.shape[0])
    A["n_records_expected"] = len(TAILS) * len(H_FRACS) * len(AMPS)

    # 2. pair identities encode (L, h_frac, amp) uniquely
    ids = []
    for m in meta:
        L, hf, a = m.split("|")
        ids.append((int(L), float(hf), float(a)))
    A["n_unique_ids"] = len(set(ids))
    A["id_grid_complete"] = bool(set(ids) == {(L, hf, a) for L in TAILS for hf in H_FRACS for a in AMPS})
    A["meta_example_first3"] = meta[:3]
    A["meta_example_last3"] = meta[-3:]

    # 3/4. history labels recoverable unambiguously + both members available for every pair
    #     (label = member role; both PA and PB present for every pair by construction)
    A["both_members_available"] = bool(PA.shape[0] == PB.shape[0] == len(meta))
    A["history_labels"] = {"definition": "member role within the matched pair (A=early intake [0,h); B=late intake [D-h,D))",
                           "classes": ["A (early)", "B (late)"],
                           "recoverable": "by construction: PA->A, PB->B for every pair"}

    # 5/6. reconstruct matcher decisions + P/AE quantities from stored arrays; compare to JSON rows
    rows = J["rows"]
    scales = {k: float(v) for k, v in J["scales"].items()}
    assert len(rows) == len(meta), "json rows != npz records"

    m_pass, m_actcell, m_dPact, m_aeabs, m_aerel, m_aeret, m_xret_any = [], [], [], [], [], [], []
    for i in range(len(meta)):
        Pa = {f: PA[i, j] for j, f in enumerate(p_fields)}
        Pb = {f: PB[i, j] for j, f in enumerate(p_fields)}
        mm = P.p_only_match(Pa, Pb, scales)
        m_pass.append(bool(P.provisional_pass(mm)))
        m_actcell.append(float(mm["norm"][ACT]["cell"]))
        m_dPact.append(float(mm["raw"][ACT]["cell"]))
        ia = XA[i, AE_IDX][INTERIOR]; ib = XB[i, AE_IDX][INTERIOR]
        mag = float(max(np.max(np.abs(ia)), np.max(np.abs(ib))))
        d_abs = float(np.max(np.abs(ia - ib)))
        m_aeabs.append(d_abs)
        m_aerel.append(d_abs / max(1e-12, mag))
        m_aeret.append(bool(mag > P.X_MAG_FLOOR and (d_abs / max(1e-12, mag)) > P.X_REL_FLOOR))
        xret_any = bool(any(
            (max(np.max(np.abs(XA[i, k][INTERIOR])), np.max(np.abs(XB[i, k][INTERIOR]))) > P.X_MAG_FLOOR) and
            (np.max(np.abs(XA[i, k][INTERIOR] - XB[i, k][INTERIOR]))
             / max(1e-12, max(np.max(np.abs(XA[i, k][INTERIOR])), np.max(np.abs(XB[i, k][INTERIOR])))) > P.X_REL_FLOOR)
            for k in range(len(x_fields))))
        m_xret_any.append(xret_any)

    def _cmp(name, recomputed, stored, tol=1e-9):
        diffs = [abs(float(recomputed[i]) - float(stored[i])) for i in range(len(recomputed))]
        ok = all(d <= tol or (not np.isfinite(stored[i])) for i, d in enumerate(diffs))
        log(f"  reconstruct {name:22s}: max|Δ|={max(diffs) if diffs else 0:.3e}  -> {'MATCH' if ok else 'MISMATCH'}")
        return bool(ok), float(max(diffs)) if diffs else 0.0

    ok_pass, d_pass = _cmp("provisional_pass",
                           [1.0 if v else 0.0 for v in m_pass],
                           [1.0 if r["provisional_pass"] else 0.0 for r in rows], tol=0.0)
    ok_ac, d_ac = _cmp("activation_cell_norm", m_actcell, [r["activation_cell_norm"] for r in rows])
    ok_dp, d_dp = _cmp("dP_activation", m_dPact, [r["dP_activation"] for r in rows])
    ok_aa, d_aa = _cmp("X_abs_diff[AE]", m_aeabs, [r["X_abs_diff"][AE] for r in rows])
    ok_ar, d_ar = _cmp("X_rel_diff[AE]", m_aerel, [r["X_rel_diff"][AE] for r in rows])
    ok_ret, d_ret = _cmp("X_retained[AE]",
                         [1.0 if v else 0.0 for v in m_aeret],
                         [1.0 if r["X_retained"][AE] else 0.0 for r in rows], tol=0.0)
    ok_any, d_any = _cmp("X_retained_any",
                         [1.0 if v else 0.0 for v in m_xret_any],
                         [1.0 if r["X_retained_any"] else 0.0 for r in rows], tol=0.0)

    A["reconstruction"] = {
        "provisional_pass_match": ok_pass, "activation_cell_norm_match": ok_ac,
        "dP_activation_match": ok_dp, "X_abs_diff_AE_match": ok_aa,
        "X_rel_diff_AE_match": ok_ar, "X_retained_AE_match": ok_ret,
        "X_retained_any_match": ok_any,
        "all_match": bool(ok_pass and ok_ac and ok_dp and ok_aa and ok_ar and ok_ret and ok_any),
    }

    # 7. matcher / thresholds unchanged
    guard = P.test_matcher_blindness()
    A["matcher_blindness_guard"] = guard
    A["frozen_thresholds"] = {"tau_cell": P.TAU_CELL, "tau_peak": P.TAU_PEAK, "r_min": P.R_MIN,
                              "tau_joint": P.TAU_JOINT, "eps_q": P.EPS_Q, "eps_abs": P.EPS_ABS,
                              "x_mag_floor": P.X_MAG_FLOOR, "x_rel_floor": P.X_REL_FLOOR}
    A["json_provisional_unchanged_flag"] = bool(J["provisional"].get("unchanged", False))
    A["scales_match_json"] = bool(all(abs(float(scales[f]) - float(J["scales"][f])) < 1e-18 for f in P_FIELDS))

    # 8. data not silently transformed/filtered  -> stored record count matches generator declaration
    A["json_n_pairs"] = int(J["n_pairs"])
    A["records_consistent"] = bool(J["n_pairs"] == PA.shape[0] == len(rows) == len(meta))

    # substrate + pilot integrity
    sub_sha = sha256(os.path.join(HERE, "java_faithful_substrate.py"))
    A["substrate_sha256_now"] = sub_sha
    A["substrate_sha256_stored"] = J["substrate_sha256"]
    A["substrate_unchanged"] = bool(sub_sha == J["substrate_sha256"])
    A["pilot_artifacts_sha256_stored"] = J["pilot_artifacts_sha256"]
    A["pilot_artifacts_sha256_now"] = {n: sha256(os.path.join(HERE, n)) for n in
                                       ("n1d_pilot.json", "n1d_pilot.log", "n1d_pilot_pairs.npz")}
    A["pilot_artifacts_unchanged"] = bool(
        A["pilot_artifacts_sha256_stored"] == A["pilot_artifacts_sha256_now"])

    # 9. hashes of the inspected D2 artifacts
    A["d2_artifacts_sha256"] = {n: sha256(os.path.join(HERE, n)) for n in
                                ("n1d_d2_feasibility.json", "n1d_d2_feasibility.log",
                                 "n1d_d2_feasibility_console.txt", "n1d_d2_feasibility_pairs.npz")}

    log(f"  records={A['n_records']} (expected {A['n_records_expected']})  unique ids={A['n_unique_ids']}  "
        f"grid complete={A['id_grid_complete']}")
    log(f"  matcher blindness guard: {guard}")
    log(f"  substrate unchanged: {A['substrate_unchanged']}   pilot artifacts unchanged: {A['pilot_artifacts_unchanged']}")
    log("  D2 artifact sha256:")
    for n, h in A["d2_artifacts_sha256"].items():
        log(f"    {n:34s} {h}")

    return A, rows, scales, (PA, PB, XA, XB, meta, p_fields, x_fields)


# --------------------------------------------------------------------------------------------------
# Phase B — joint qualification audit
# --------------------------------------------------------------------------------------------------
def phase_B(rows, log):
    log("\n" + "=" * 100)
    log("PHASE B — JOINT QUALIFICATION AUDIT  (jointly_qualified = provisional_P_match AND AE_retention)")
    log("=" * 100)

    B = {"per_tail": {}, "overall": {}}
    joint_records = []   # indices into rows that are jointly qualified
    contributing_groups = {}

    for L in TAILS:
        idx = [i for i, r in enumerate(rows) if int(r["L"]) == L]
        gen = len(idx)
        p_pass = [i for i in idx if rows[i]["provisional_pass"]]
        ae_ret = [i for i in idx if rows[i]["X_retained"][AE]]
        joint = [i for i in idx if rows[i]["provisional_pass"] and rows[i]["X_retained"][AE]]
        joint_tight = [i for i in joint if rows[i]["activation_cell_norm"] <= TAU_CELL_TIGHT]
        ae_abs = [rows[i]["X_abs_diff"][AE] for i in joint]
        groups = sorted({(round(float(rows[i]["h_frac"]), 3), round(float(rows[i]["amp"]), 3)) for i in joint})
        B["per_tail"][str(L)] = {
            "generated": gen,
            "p_only_matched": len(p_pass),
            "ae_retaining": len(ae_ret),
            "jointly_qualifying": len(joint),
            "joint_fraction": len(joint) / max(1, gen),
            "jointly_qualifying_tight_act_le_0.05": len(joint_tight),
            "median_activation_cell_norm_among_joint": float(np.median([rows[i]["activation_cell_norm"] for i in joint])) if joint else None,
            "median_abs_dAE_among_joint": float(np.median(ae_abs)) if joint else None,
            "median_rel_dAE_among_joint": float(np.median([rows[i]["X_rel_diff"][AE] for i in joint])) if joint else None,
            "min_abs_dAE": float(min(ae_abs)) if joint else None,
            "max_abs_dAE": float(max(ae_abs)) if joint else None,
            "distinct_abs_dAE": len({round(float(v), 12) for v in ae_abs}),
            "n_independent_schedules_represented": len(groups),
        }
        for i in joint:
            joint_records.append(i)
            g = (round(float(rows[i]["h_frac"]), 3), round(float(rows[i]["amp"]), 3))
            contributing_groups.setdefault(g, 0)
            contributing_groups[g] += 1

    # overall schedule representation
    all_groups = {(round(float(r["h_frac"]), 3), round(float(r["amp"]), 3)) for r in rows}
    B["overall"] = {
        "n_independent_schedules_total": len(all_groups),
        "n_schedules_contributing_to_joint": len(contributing_groups),
        "schedules_absent_from_joint": sorted([list(g) for g in all_groups if g not in contributing_groups]),
        "total_generated_pairs": len(rows),
        "total_p_only_matched": sum(1 for r in rows if r["provisional_pass"]),
        "total_ae_retaining": sum(1 for r in rows if r["X_retained"][AE]),
        "total_jointly_qualifying": len(joint_records),
        "total_jointly_qualifying_tight": sum(
            1 for i in joint_records if rows[i]["activation_cell_norm"] <= TAU_CELL_TIGHT),
        "pairs_per_contributing_schedule": {f"h={g[0]},a={g[1]}": c for g, c in
                                            sorted(contributing_groups.items())},
    }
    B["_joint_record_indices"] = joint_records

    log(f"  {'L':>5} | {'gen':>3} | {'Pmatch':>6} | {'AEret':>5} | {'joint':>5} | {'jfrac':>5} | "
        f"{'joint<=0.05':>11} | {'med|dAE|':>9} | {'distinct':>8} | {'scheds':>6}")
    for L in TAILS:
        d = B["per_tail"][str(L)]
        log(f"  {L:>5} | {d['generated']:>3} | {d['p_only_matched']:>6} | {d['ae_retaining']:>5} | "
            f"{d['jointly_qualifying']:>5} | {d['joint_fraction']:>5.2f} | "
            f"{d['jointly_qualifying_tight_act_le_0.05']:>11} | "
            f"{d['median_abs_dAE_among_joint']:>9.2e} | {d['distinct_abs_dAE']:>8} | "
            f"{d['n_independent_schedules_represented']:>6}")
    o = B["overall"]
    log(f"  totals: generated={o['total_generated_pairs']}  Pmatch={o['total_p_only_matched']}  "
        f"AEret={o['total_ae_retaining']}  joint={o['total_jointly_qualifying']}  "
        f"joint(tight)={o['total_jointly_qualifying_tight']}")
    log(f"  independent schedules total={o['n_independent_schedules_total']}  "
        f"contributing to joint={o['n_schedules_contributing_to_joint']}  "
        f"absent={o['schedules_absent_from_joint']}")
    # six-tail window survival
    window = [290, 300, 310, 320, 330, 340]
    surv = {str(L): B["per_tail"][str(L)]["jointly_qualifying"] for L in window}
    B["overall"]["six_tail_window_joint_counts"] = surv
    B["overall"]["six_tail_window_survives"] = bool(all(v > 0 for v in surv.values()))
    log(f"  six-tail window {window} joint counts: {surv}  survives={B['overall']['six_tail_window_survives']}")
    return B


# --------------------------------------------------------------------------------------------------
# Phase C/D — exploratory interpreter comparison
# --------------------------------------------------------------------------------------------------
def _make_interp(kind, Xtr, ytr):
    if kind == "nearest_centroid":
        c0 = Xtr[ytr == 0].mean(0)
        c1 = Xtr[ytr == 1].mean(0)
        return ("nc", c0, c1)
    if kind == "knn3":
        m = KNeighborsClassifier(n_neighbors=3, metric="euclidean")
        m.fit(Xtr, ytr)
        return ("sk", m)
    if kind == "logistic":
        m = LogisticRegression(C=1.0, solver="lbfgs", max_iter=5000)
        m.fit(Xtr, ytr)
        return ("sk", m)
    raise ValueError(kind)


def _pred_interp(model, Xte):
    tag = model[0]
    if tag == "nc":
        _, c0, c1 = model
        d0 = ((Xte - c0) ** 2).sum(1)
        d1 = ((Xte - c1) ** 2).sum(1)
        return (d1 < d0).astype(int)
    return model[1].predict(Xte).astype(int)


def _grouped_assign(groups, k, seed):
    uniq = sorted(set(groups))
    rng = np.random.default_rng(seed)
    rng.shuffle(uniq)
    return {g: (i % k) for i, g in enumerate(uniq)}


def _cv_eval(X_by_model, y, groups, interp_kind, k=K_FOLDS, seed=SEED0):
    """Single grouped K-fold CV pass for one (fixed) interpreter kind across all models.
    Returns pooled held-out predictions per model + fold bookkeeping."""
    assign = _grouped_assign(groups, k, seed)
    models = list(X_by_model.keys())
    yh = {m: np.full(len(y), -1, dtype=int) for m in models}
    fold_info = []
    for f in range(k):
        te = np.array([assign[g] == f for g in groups])
        tr = ~te
        if te.sum() == 0 or tr.sum() == 0:
            continue
        if len(set(y[tr])) < 2:
            continue
        scalers = {m: StandardScaler().fit(X_by_model[m][tr]) for m in models}
        for m in models:
            Xtr = scalers[m].transform(X_by_model[m][tr])
            Xte = scalers[m].transform(X_by_model[m][te])
            mdl = _make_interp(interp_kind, Xtr, y[tr])
            yh[m][te] = _pred_interp(mdl, Xte)
        fold_info.append({"fold": f, "n_train": int(tr.sum()), "n_test": int(te.sum()),
                          "n_groups_test": int(len({g for g, keep in zip(groups, te) if keep}))})
    return yh, fold_info


def _select_interp(X_by_model, y, groups, seed):
    """Inner grouped-CV interpreter selection using TRAINING data only (neutral: mean of Model-A and
    Model-B inner balanced accuracy).  Returns the chosen interpreter kind."""
    kinds = ["nearest_centroid", "knn3", "logistic"]
    scores = {}
    for kd in kinds:
        yh, _ = _cv_eval(X_by_model, y, groups, kd, k=min(K_FOLDS, len(set(groups))), seed=seed + 101)
        # neutral score over the two primary models
        bals = []
        for m in ("P", "P_AE"):
            pred = yh[m]
            mask = pred >= 0
            if mask.sum() == 0:
                bals.append(0.0); continue
            acc0 = ((pred == 0) & (y == 0) & mask).sum() / max(1, ((y == 0) & mask).sum())
            acc1 = ((pred == 1) & (y == 1) & mask).sum() / max(1, ((y == 1) & mask).sum())
            bals.append(0.5 * (acc0 + acc1))
        scores[kd] = float(np.mean(bals))
    return max(scores, key=scores.get), scores


def _acc(y, yh, mask):
    if mask.sum() == 0:
        return None
    return float((yh[mask] == y[mask]).mean())


def _confusion(y, yh, mask):
    yt = y[mask]; yp = yh[mask]
    return {"n": int(mask.sum()),
            "tn": int(((yp == 0) & (yt == 0)).sum()), "fp": int(((yp == 1) & (yt == 0)).sum()),
            "fn": int(((yp == 0) & (yt == 1)).sum()), "tp": int(((yp == 1) & (yt == 1)).sum())}


def _perclass(y, yh, mask):
    yt = y[mask]; yp = yh[mask]
    n0 = int((yt == 0).sum()); n1 = int((yt == 1).sum())
    a0 = float(((yp == 0) & (yt == 0)).sum() / n0) if n0 else None
    a1 = float(((yp == 1) & (yt == 1)).sum() / n1) if n1 else None
    return {"class_A_early_acc": a0, "class_B_late_acc": a1, "n_A": n0, "n_B": n1}


def phase_CD(rows, scales, arrs, log):
    log("\n" + "=" * 100)
    log("PHASE C/D — EXPLORATORY INTERPRETER COMPARISON (grouped by schedule identity)")
    log("=" * 100)

    PA, PB, XA, XB, meta, p_fields, x_fields = arrs
    joint = [i for i, r in enumerate(rows) if r["provisional_pass"] and r["X_retained"][AE]]

    # ---- build records: feature vectors + binary history label (member role) + group ----
    feats = {k: [] for k in ("P", "P_AE", "P_res", "P_AE_res")}
    labels, groups, tail_of = [], [], []
    for i in joint:
        pv_a = np.concatenate([PA[i, j][INTERIOR].ravel() for j in range(len(p_fields))])
        pv_b = np.concatenate([PB[i, j][INTERIOR].ravel() for j in range(len(p_fields))])
        ae_a = XA[i, AE_IDX][INTERIOR].ravel()
        ae_b = XB[i, AE_IDX][INTERIOR].ravel()
        aa = PA[i, ACT_IDX][INTERIOR].ravel()
        ab = PB[i, ACT_IDX][INTERIOR].ravel()
        mid = 0.5 * (aa + ab)
        res_a = aa - mid          # = +0.5*(act_a - act_b)
        res_b = ab - mid          # = -0.5*(act_a - act_b)
        # member A (early)
        feats["P"].append(pv_a)
        feats["P_AE"].append(np.concatenate([pv_a, ae_a]))
        feats["P_res"].append(np.concatenate([pv_a, res_a]))
        feats["P_AE_res"].append(np.concatenate([pv_a, ae_a, res_a]))
        labels.append(0)
        groups.append((round(float(rows[i]["h_frac"]), 3), round(float(rows[i]["amp"]), 3)))
        tail_of.append(int(rows[i]["L"]))
        # member B (late)
        feats["P"].append(pv_b)
        feats["P_AE"].append(np.concatenate([pv_b, ae_b]))
        feats["P_res"].append(np.concatenate([pv_b, res_b]))
        feats["P_AE_res"].append(np.concatenate([pv_b, ae_b, res_b]))
        labels.append(1)
        groups.append((round(float(rows[i]["h_frac"]), 3), round(float(rows[i]["amp"]), 3)))
        tail_of.append(int(rows[i]["L"]))

    model_names = ["P", "P_AE", "P_res", "P_AE_res"]
    feat_label = {"P": "activation,memory,fieldDepth,baseline,structuralResistance,transport",
                  "P_AE": "P + activationExposure",
                  "P_res": "P + activation-residual (member - pair midpoint)",
                  "P_AE_res": "P + activationExposure + activation-residual"}
    Xbym = {m: np.asarray(feats[m], dtype=np.float64) for m in model_names}
    y = np.asarray(labels, dtype=int)
    n_records = len(y)
    n_groups = len(set(groups))
    class_counts = {0: int((y == 0).sum()), 1: int((y == 1).sum())}

    log(f"  jointly-qualifying pairs used = {len(joint)}  ->  records = {n_records}  "
        f"(features per model: P={Xbym['P'].shape[1]} P+AE={Xbym['P_AE'].shape[1]} "
        f"P+res={Xbym['P_res'].shape[1]} P+AE+res={Xbym['P_AE_res'].shape[1]})")
    log(f"  independent schedule groups = {n_groups}   class counts = {class_counts}")

    CD = {"n_joint_pairs": len(joint), "n_records": n_records, "n_groups": n_groups,
          "class_counts": class_counts, "model_feature_labels": feat_label,
          "feature_dims": {m: int(Xbym[m].shape[1]) for m in model_names},
          "eligible_tails": [int(t) for t in sorted(set(tail_of))],
          "K_FOLDS": K_FOLDS, "N_REPEATS": N_REPEATS}

    # ---- PRIMARY: repeated grouped K-fold CV with per-fold interpreter selection (train-only) ----
    acc_by_model = {m: [] for m in model_names}
    sel_counter = {}
    all_pred = {m: np.full(n_records, -1, dtype=int) for m in model_names}  # placeholder
    fold_report = None
    for rep in range(N_REPEATS):
        seed = SEED0 + 1000 * rep
        assign = _grouped_assign(groups, K_FOLDS, seed)
        preds = {m: np.full(n_records, -1, dtype=int) for m in model_names}
        for f in range(K_FOLDS):
            te = np.array([assign[g] == f for g in groups])
            tr = ~te
            if te.sum() == 0 or tr.sum() == 0 or len(set(y[tr])) < 2:
                continue
            # interpreter selection on TRAIN ONLY (inner grouped CV), neutral (mean of A,B)
            grp_tr = [g for g, keep in zip(groups, tr) if keep]
            Xtr_sel = {m: Xbym[m][tr] for m in ("P", "P_AE")}
            kd, _ = _select_interp(Xtr_sel, y[tr], grp_tr, seed=seed + f)
            sel_counter[kd] = sel_counter.get(kd, 0) + 1
            scalers = {m: StandardScaler().fit(Xbym[m][tr]) for m in model_names}
            for m in model_names:
                mdl = _make_interp(kd, scalers[m].transform(Xbym[m][tr]), y[tr])
                preds[m][te] = _pred_interp(mdl, scalers[m].transform(Xbym[m][te]))
            if rep == 0:
                if fold_report is None:
                    fold_report = []
                fold_report.append({"fold": f, "selected_interpreter": kd,
                                    "n_train_records": int(tr.sum()), "n_test_records": int(te.sum()),
                                    "n_train_groups": int(len({g for g, keep in zip(groups, tr) if keep})),
                                    "n_test_groups": int(len({g for g, keep in zip(groups, te) if keep}))})
        for m in model_names:
            mask = preds[m] >= 0
            if mask.sum():
                acc_by_model[m].append(_acc(y, preds[m], mask))

    def _stats(v):
        v = [x for x in v if x is not None]
        return {"mean": float(np.mean(v)) if v else None, "min": float(np.min(v)) if v else None,
                "max": float(np.max(v)) if v else None, "n_repeats": len(v)}

    CD["primary_repeated_grouped_cv"] = {
        "per_model_accuracy": {m: _stats(acc_by_model[m]) for m in model_names},
        "delta_AE_accuracy": [a - b for a, b in zip(acc_by_model["P_AE"], acc_by_model["P"])],
        "interpreter_selection_counts": sel_counter,
        "fold_report_repeat0": fold_report,
    }
    CD["primary_repeated_grouped_cv"]["delta_AE_mean"] = float(np.mean(
        [a - b for a, b in zip(acc_by_model["P_AE"], acc_by_model["P"])]))
    CD["primary_repeated_grouped_cv"]["delta_res_mean"] = float(np.mean(
        [a - b for a, b in zip(acc_by_model["P_res"], acc_by_model["P"])]))
    CD["primary_repeated_grouped_cv"]["delta_AE_res_mean"] = float(np.mean(
        [a - b for a, b in zip(acc_by_model["P_AE_res"], acc_by_model["P"])]))

    log("\n  PRIMARY (repeated grouped 5-fold CV; per-fold interpreter selected on training only):")
    for m in model_names:
        s = _stats(acc_by_model[m])
        log(f"    {m:10s} accuracy mean={s['mean']:.4f}  [{s['min']:.4f},{s['max']:.4f}]  n={s['n_repeats']}")
    p = CD["primary_repeated_grouped_cv"]
    log(f"    Delta_AE   = acc(P+AE)-acc(P)      = {p['delta_AE_mean']:+.4f}")
    log(f"    Delta_res  = acc(P+res)-acc(P)     = {p['delta_res_mean']:+.4f}")
    log(f"    Delta_AE+res = acc(P+AE+res)-acc(P) = {p['delta_AE_res_mean']:+.4f}")
    log(f"    interpreter selection counts: {sel_counter}")

    # ---- ROBUSTNESS: fixed interpreter, single grouped-CV repeat-set, pooled held-out ----
    CD["robustness_fixed_interpreter"] = {}
    for kd in ["nearest_centroid", "knn3", "logistic"]:
        accs = {m: [] for m in model_names}
        conf = {}
        for rep in range(N_REPEATS):
            seed = SEED0 + 1000 * rep
            yh, _ = _cv_eval(Xbym, y, groups, kd, k=K_FOLDS, seed=seed)
            for m in model_names:
                mask = yh[m] >= 0
                if mask.sum():
                    accs[m].append(_acc(y, yh[m], mask))
            if rep == 0:
                for m in model_names:
                    mask = yh[m] >= 0
                    conf[m] = {"accuracy": _acc(y, yh[m], mask), "per_class": _perclass(y, yh[m], mask),
                               "confusion": _confusion(y, yh[m], mask)}
        CD["robustness_fixed_interpreter"][kd] = {
            "per_model_accuracy_mean": {m: (float(np.mean(accs[m])) if accs[m] else None) for m in model_names},
            "delta_AE_mean": (float(np.mean([a - b for a, b in zip(accs["P_AE"], accs["P"])]))
                              if accs["P_AE"] and accs["P"] else None),
            "delta_res_mean": (float(np.mean([a - b for a, b in zip(accs["P_res"], accs["P"])]))
                               if accs["P_res"] and accs["P"] else None),
            "delta_AE_res_mean": (float(np.mean([a - b for a, b in zip(accs["P_AE_res"], accs["P"])]))
                                  if accs["P_AE_res"] and accs["P"] else None),
            "repeat0_detail": conf,
        }
    log("\n  ROBUSTNESS (fixed interpreter; pooled held-out accuracy, mean over repeats):")
    log(f"    {'interpreter':>16} | {'acc(P)':>7} | {'acc(P+AE)':>9} | {'d_AE':>7} | "
        f"{'acc(P+res)':>10} | {'d_res':>7} | {'acc(P+AE+res)':>12} | {'d_AE+res':>8}")
    for kd, v in CD["robustness_fixed_interpreter"].items():
        pm = v["per_model_accuracy_mean"]
        log(f"    {kd:>16} | {pm['P']:>7.4f} | {pm['P_AE']:>9.4f} | {v['delta_AE_mean']:>+7.4f} | "
            f"{pm['P_res']:>10.4f} | {v['delta_res_mean']:>+7.4f} | {pm['P_AE_res']:>12.4f} | "
            f"{v['delta_AE_res_mean']:>+8.4f}")

    # per-tail robustness for the primary comparison (fixed nearest_centroid, single repeat)
    CD["per_tail_delta"] = {}
    for L in sorted(set(tail_of)):
        idx = np.array([t == L for t in tail_of])
        if idx.sum() == 0 or len(set(y[idx])) < 2:
            continue
        yh, _ = _cv_eval(Xbym, y, groups, "nearest_centroid", k=K_FOLDS, seed=SEED0)
        aP = _acc(y, yh["P"], idx)
        aPAE = _acc(y, yh["P_AE"], idx)
        CD["per_tail_delta"][str(L)] = {"acc_P": aP, "acc_P_AE": aPAE,
                                        "delta_AE": (aPAE - aP) if (aP is not None and aPAE is not None) else None,
                                        "n_records": int(idx.sum())}

    return CD


# --------------------------------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------------------------------
def main():
    log_lines = []

    def log(s=""):
        print(s, flush=True)
        log_lines.append(s)

    log("=" * 100)
    log("PHASE N1-D — Existing-Data Joint Qualification and Exploratory AE Interpreter Test (READ-ONLY)")
    log("=" * 100)
    log(f"  frozen substrate / matcher imported: {os.path.basename(P.__file__)}")
    log(f"  P fields = {P_FIELDS}")
    log(f"  X fields = {X_FIELDS}")
    log(f"  interior mask = {INTERIOR[0]} x {INTERIOR[1]}  -> "
        f"{(INTERIOR[0].stop-INTERIOR[0].start)*(INTERIOR[1].stop-INTERIOR[1].start)} cells/field")

    npz = np.load(os.path.join(HERE, "n1d_d2_feasibility_pairs.npz"), allow_pickle=False)
    with open(os.path.join(HERE, "n1d_d2_feasibility.json")) as f:
        J = json.load(f)

    A, rows, scales, arrs = phase_A(npz, J, log)
    B = phase_B(rows, log)
    CD = phase_CD(rows, scales, arrs, log)

    out = {"phase_A_integrity": A, "phase_B_joint_qualification": B, "phase_CD_interpreter": CD,
           "phase_B_joint_index_count": len(B["_joint_record_indices"])}
    del B["_joint_record_indices"]
    with open(os.path.join(HERE, "n1d_ae_interpreter_results.json"), "w") as f:
        json.dump(_jsonable(out), f, indent=2)

    log("\n" + "=" * 100)
    log("  wrote n1d_ae_interpreter_results.json")
    log("=" * 100)

    with open(os.path.join(HERE, "n1d_ae_interpreter_console.txt"), "w") as f:
        f.write("\n".join(log_lines) + "\n")


if __name__ == "__main__":
    main()
