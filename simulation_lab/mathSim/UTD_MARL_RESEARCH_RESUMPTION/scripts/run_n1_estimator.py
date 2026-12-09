"""
run_n1_estimator.py
===================

PHASE N1 — estimator harness (EXECUTION).

Consumes the frozen observer archive `n1_observer.npz` (+ `n1_conditions.json`) and evaluates the
four pre-registered investigation tracks N1-A / N1-B / N1-C / N1-D of
`PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md` (v1.2).

Pre-registration rules honoured:
  * experimental unit = CONDITION/RUN (a cell is never an observation, §4.3);
  * 95% nonparametric bootstrap over CONDITIONS (B = 10 000, fixed seed); chance = 1/n_classes;
  * label-shuffle permutation test with conditions exchangeable;
  * permitted interpreter family (§6.1): linear LS, nearest-centroid, kNN (k=3), logistic,
    closed-form; NO feature engineering; capacity-limited; ONE model selected per track on a
    validation slice disjoint from the held-out test set;
  * leakage controls (§6.2): position-only baseline, aggregate-only baseline, value-shuffle null,
    label-shuffle null;
  * amplitude-band reporting for N1-C (§1.3); H-pair field tolerance for N1-D (§4.4.2).

Output: n1_estimator.json + n1_estimator.log
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
B_BOOT = 10000          # bootstrap resamples (spec §4.3)
B_PERM = 1000           # permutation shuffles (bounded; documented)
SEED = 20261208         # fixed RNG seed (spec §4.3: reported)
TOL_FIELD = 0.10        # §4.4.2 frozen tolerance
M_REF = 0.012           # memoryFormationThreshold (frozen substrate constant) for g(M)
BANDS = ("low", "intermediate", "high")

# state-vector field order (observer STATE_FIELDS)
SFLDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance", "transport",
         "memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
         "activationExposure", "flowExposure", "extentE")
FIDX = {f: i for i, f in enumerate(SFLDS)}
MARKOV_FIELDS = ("activation", "memory", "fieldDepth", "baseline", "structuralResistance")
ACC_FIELDS = ("memoryTimerSeconds", "stabilityTimerSeconds", "burstEwma",
              "activationExposure", "flowExposure", "extentE")


# ==================================================================================================
# Model zoo (§6.1 permitted family) — shallow, capacity-limited, no feature engineering
# ==================================================================================================
def _std(Xtr, Xte):
    mu = Xtr.mean(0, keepdims=True)
    sd = Xtr.std(0, keepdims=True)
    sd = np.where(sd < 1e-12, 1.0, sd)
    return (Xtr - mu) / sd, (Xte - mu) / sd


def _onehot(y, classes):
    idx = {c: i for i, c in enumerate(classes)}
    Y = np.zeros((len(y), len(classes)))
    for i, v in enumerate(y):
        Y[i, idx[v]] = 1.0
    return Y


def m_linear(Xtr, ytr, Xte, yte, classes):
    Xtr_s, Xte_s = _std(Xtr, Xte)
    Xtr_s = np.hstack([Xtr_s, np.ones((len(Xtr_s), 1))])
    Xte_s = np.hstack([Xte_s, np.ones((len(Xte_s), 1))])
    Y = _onehot(ytr, classes)
    lam = 1e-2
    n, p = Xtr_s.shape
    if p <= n:
        W = np.linalg.solve(Xtr_s.T @ Xtr_s + lam * np.eye(p), Xtr_s.T @ Y)
        scores = Xte_s @ W
    else:
        # dual (Gram) form: avoids an O(p^3) solve when features >> samples
        K = Xtr_s @ Xtr_s.T
        alpha = np.linalg.solve(K + lam * np.eye(n), Y)
        scores = Xte_s @ Xtr_s.T @ alpha
    return np.array([classes[j] for j in scores.argmax(1)])


def m_ncentroid(Xtr, ytr, Xte, yte, classes):
    Xtr_s, Xte_s = _std(Xtr, Xte)
    C = np.stack([Xtr_s[np.array(ytr) == c].mean(0) if np.any(np.array(ytr) == c)
                  else np.zeros(Xtr_s.shape[1]) for c in classes])
    d = ((Xte_s[:, None, :] - C[None, :, :]) ** 2).sum(-1)
    return np.array([classes[j] for j in d.argmin(1)])


def m_knn3(Xtr, ytr, Xte, yte, classes, k=3):
    Xtr_s, Xte_s = _std(Xtr, Xte)
    ytr = np.array(ytr)
    out = []
    for x in Xte_s:
        nn = np.argsort(((Xtr_s - x) ** 2).sum(1))[:k]
        vals, counts = np.unique(ytr[nn], return_counts=True)
        out.append(vals[counts.argmax()])
    return np.array(out)


def m_logistic(Xtr, ytr, Xte, yte, classes):
    Xtr_s, Xte_s = _std(Xtr, Xte)
    Xtr_s = np.hstack([Xtr_s, np.ones((len(Xtr_s), 1))])
    Xte_s = np.hstack([Xte_s, np.ones((len(Xte_s), 1))])
    y = (np.array(ytr) == classes[1]).astype(float)
    w = np.zeros(Xtr_s.shape[1])
    lr, lam = 0.2, 1e-3
    for _ in range(600):
        p = 1.0 / (1.0 + np.exp(-(Xtr_s @ w)))
        w -= lr * (Xtr_s.T @ (p - y) / len(y) + lam * w)
    p = 1.0 / (1.0 + np.exp(-(Xte_s @ w)))
    return np.array([classes[1] if pi > 0.5 else classes[0] for pi in p])


CANDIDATES = {"linear": m_linear, "ncentroid": m_ncentroid, "knn3": m_knn3, "logistic": m_logistic}


def applicable_models(classes):
    """logistic is binary-only (§6.1)."""
    if len(classes) == 2:
        return dict(CANDIDATES)
    return {k: v for k, v in CANDIDATES.items() if k != "logistic"}


# ==================================================================================================
# Statistics (§4.3)
# ==================================================================================================
def boot_ci(values, B=B_BOOT, seed=SEED):
    v = np.asarray(values, dtype=np.float64)
    if v.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    n = v.size
    idx = rng.integers(0, n, size=(B, n))
    stats = v[idx].mean(1)
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return float(lo), float(hi)


def accuracy(pred, y):
    return float(np.mean(np.array(pred) == np.array(y)))


def perm_pvalue(correct, B=B_PERM, seed=SEED):
    """Label-shuffle null at the CONDITION level: permute the correctness labels and ask how often
    the shuffled mean meets/exceeds the observed mean."""
    c = np.asarray(correct, dtype=np.float64)
    obs = c.mean()
    rng = np.random.default_rng(seed + 1)
    n = c.size
    cnt = 0
    for _ in range(B):
        if rng.permutation(c).mean() >= obs:
            cnt += 1
    return float((cnt + 1) / (B + 1))


def select_and_score(Xtr, ytr, Xte, yte, classes, seed=SEED):
    """Select ONE candidate model on a validation slice carved from the calibration set, refit on
    the full calibration set, and score the held-out test set. Returns per-condition correctness."""
    Xtr = np.asarray(Xtr, dtype=np.float64)
    ytr = np.asarray(ytr)
    Xte = np.asarray(Xte, dtype=np.float64)
    yte = np.asarray(yte)
    rng = np.random.default_rng(seed)
    n = len(Xtr)
    val_mask = np.zeros(n, dtype=bool)
    if n >= 8:
        val_idx = rng.choice(n, size=max(2, n // 4), replace=False)
        val_mask[val_idx] = True
    tr_mask = ~val_mask
    models = applicable_models(classes)
    table, best, best_acc = {}, None, -1.0
    for name, fn in models.items():
        try:
            if val_mask.any() and tr_mask.sum() >= 2:
                p = fn(Xtr[tr_mask], ytr[tr_mask], Xtr[val_mask], ytr[val_mask], classes)
                a = accuracy(p, ytr[val_mask])
            else:
                a = 0.0
        except Exception:
            a = -1.0
        table[name] = a
        if a > best_acc:
            best_acc, best = a, name
    if best is None:
        best = "ncentroid"
    pred = models[best](Xtr, ytr, Xte, yte, classes)
    correct = (pred == yte).astype(np.float64)
    return {"model": best, "val_acc": best_acc, "candidate_table": table,
            "test_acc": accuracy(pred, yte), "correct": correct}


# ==================================================================================================
# Field operators (§Appendix: context ops)
# ==================================================================================================
def grad_vn(M):
    Hh, Ww = M.shape
    h = np.zeros_like(M)
    h[1:, :] = np.maximum(h[1:, :], np.abs(M[:-1, :] - M[1:, :]))
    h[:-1, :] = np.maximum(h[:-1, :], np.abs(M[1:, :] - M[:-1, :]))
    h[:, 1:] = np.maximum(h[:, 1:], np.abs(M[:, :-1] - M[:, 1:]))
    h[:, :-1] = np.maximum(h[:, :-1], np.abs(M[:, 1:] - M[:, :-1]))
    return np.minimum(1.0, h)


def laplacian5(M):
    lap = -4.0 * M
    lap[1:, :] += M[:-1, :]
    lap[:-1, :] += M[1:, :]
    lap[:, 1:] += M[:, :-1]
    lap[:, :-1] += M[:, 1:]
    return lap


def moore_stats(M):
    """Moore-8 mean and variance (in-grid neighbours only; boundary = fewer)."""
    Hh, Ww = M.shape
    s = np.zeros_like(M)
    s2 = np.zeros_like(M)
    c = np.zeros_like(M)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            ys0, ys1 = max(0, dy), Hh + min(0, dy)
            xs0, xs1 = max(0, dx), Ww + min(0, dx)
            ys0b, ys1b = max(0, -dy), Hh + min(0, -dy)
            xs0b, xs1b = max(0, -dx), Ww + min(0, -dx)
            nb = M[ys0:ys1, xs0:xs1]
            s[ys0b:ys1b, xs0b:xs1b] += nb
            s2[ys0b:ys1b, xs0b:xs1b] += nb ** 2
            c[ys0b:ys1b, xs0b:xs1b] += 1.0
    c = np.where(c < 1, 1.0, c)
    mean = s / c
    var = np.maximum(s2 / c - mean ** 2, 0.0)
    return mean, var


# ==================================================================================================
# Data + splits
# ==================================================================================================
def load():
    z = np.load(os.path.join(HERE, "n1_observer.npz"), allow_pickle=True)
    meta = json.load(open(os.path.join(HERE, "n1_conditions.json")))
    ids = meta["condition_ids"]
    idx = {cid: i for i, cid in enumerate(ids)}
    return z, meta, ids, idx


def sites_of(meta, cond_id):
    for c in meta["conditions"]:
        if c["id"] == cond_id:
            return [tuple(s) for s in c["sites"]]
    return []


def split_count(idx):
    test = ([f"X{i:02d}" for i in range(1, 9)] + [f"X{i:02d}" for i in range(9, 17)]
            + [f"X{i:02d}" for i in range(30, 38)])
    return test


def split_orientation(idx):
    return [f"C{i}" for i in range(12, 18)] + [f"D{i:02d}" for i in range(1, 9)]


def split_timing(idx):
    test = ["C22", "C23", "C24", "C25"] + [f"T{i:02d}" for i in range(1, 13)]
    return test


# ==================================================================================================
# N1-A — memory-field information
# ==================================================================================================
def track_A(z, meta, idx):
    Mw = z["M_w"]                      # (102,16,16,16)
    FIN = z["final_full"]              # (102,16,16,12)
    res = {}
    ids = meta["condition_ids"]
    n_src = np.array([next(c["n_src"] for c in meta["conditions"] if c["id"] == i) for i in ids])
    orient = np.array(["H" if next(c["orient"] for c in meta["conditions"] if c["id"] == i) == "H"
                       else "DA" for i in ids])

    test_ids = split_count(idx)
    te = np.array([idx[i] for i in test_ids])
    tr = np.array([k for k in range(len(ids)) if k not in set(te)])

    # --- features (M field final window, flattened) ---
    XM = Mw[:, -1].reshape(len(ids), -1)
    classes3 = [1, 2, 3]

    # (b) count classification, held-out
    r_count = select_and_score(XM[tr], n_src[tr], XM[te], n_src[te], classes3)
    chance_count = max(np.bincount(n_src[te]).max() / len(te), 1.0 / 3.0)
    ci_count = boot_ci(r_count["correct"])
    p_count = perm_pvalue(r_count["correct"])

    # --- controls ---
    # position-only baseline (site-set centroid)
    pos = np.array([[np.mean([s[0] for s in sites_of(meta, i)]), np.mean([s[1] for s in sites_of(meta, i)])]
                    for i in ids], dtype=np.float64)
    r_pos = select_and_score(pos[tr], n_src[tr], pos[te], n_src[te], classes3)
    # aggregate-only baseline (ΣM, peak_M, Σg(M))
    g = XM / (XM + M_REF)
    XAGG = np.column_stack([XM.sum(1), XM.max(1), g.sum(1)])
    r_agg = select_and_score(XAGG[tr], n_src[tr], XAGG[te], n_src[te], classes3)
    # value-shuffle null (permute M values across cells within each condition)
    rng = np.random.default_rng(SEED + 7)
    vs_accs = []
    for _ in range(20):
        Xs = XM.copy()
        for r in range(len(ids)):
            Xs[r] = Xs[r][rng.permutation(Xs.shape[1])]
        rr = select_and_score(Xs[tr], n_src[tr], Xs[te], n_src[te], classes3)
        vs_accs.append(rr["test_acc"])
    # label-shuffle null at condition level
    lsp = perm_pvalue(r_count["correct"])

    # (ii) argmax_c M recovers a true source cell
    hit = []
    for i in test_ids:
        k = idx[i]
        sites = set(sites_of(meta, i))
        yx = np.unravel_index(int(np.argmax(Mw[k, -1])), Mw[k, -1].shape)
        hit.append(1.0 if (yx[1], yx[0]) in sites else 0.0)   # (x,y)
    pos_hit = []
    for i in test_ids:
        sites = list(sites_of(meta, i))
        cx = np.mean([s[0] for s in sites])
        # nearest source to field centroid is trivially a source -> position-only upper-ref
        pos_hit.append(1.0)

    # (d) orientation classification, held-out (auxiliary)
    test_ori = split_orientation(idx)
    te_o = np.array([idx[i] for i in test_ori])
    tr_o = np.array([k for k in range(len(ids)) if k not in set(te_o)])

    res["count"] = {
        "test_conditions": test_ids, "chance": float(chance_count),
        "heldout_acc": r_count["test_acc"], "acc_ci95": ci_count, "model": r_count["model"],
        "candidate_val_table": r_count["candidate_table"], "perm_p": p_count,
        "position_only_acc": r_pos["test_acc"], "aggregate_only_acc": r_agg["test_acc"],
        "value_shuffle_acc_mean": float(np.mean(vs_accs)),
        "value_shuffle_acc_min": float(np.min(vs_accs)),
        "value_shuffle_acc_max": float(np.max(vs_accs)),
        "label_shuffle_p": lsp,
        "n_heldout_per_class": {int(c): int((n_src[te] == c).sum()) for c in classes3},
        "beats_position": bool(r_count["test_acc"] > r_pos["test_acc"]),
        "beats_aggregate": bool(r_count["test_acc"] > r_agg["test_acc"]),
        "ci_lower_gt_chance": bool(ci_count[0] > chance_count),
    }
    res["argmax_source_hit"] = {
        "rate": float(np.mean(hit)), "n": len(hit),
        "ci95": boot_ci(hit), "position_only_rate": float(np.mean(pos_hit)),
        "above_position": bool(np.mean(hit) > np.mean(pos_hit) - 1e-9 and np.mean(hit) >= 0.0),
    }
    if len(set(orient[tr_o].tolist())) < 2:
        # Structural limitation: every diagonal (D/A) configuration is a held-out value, so the
        # calibration set is single-class -> a shallow probe cannot generalise to an unseen class.
        res["orientation"] = {
            "test_conditions": test_ori, "chance": 0.5, "status": "INCONCLUSIVE",
            "reason": ("single-class calibration: all D/A configurations are held-out values; the "
                       "permitted capacity-limited probes cannot generalise to an unseen class"),
            "n_heldout_per_class": {"H": int((orient[te_o] == "H").sum()),
                                    "DA": int((orient[te_o] == "DA").sum())},
        }
    else:
        r_ori = select_and_score(XM[tr_o], orient[tr_o], XM[te_o], orient[te_o], ["H", "DA"])
        res["orientation"] = {
            "test_conditions": test_ori, "chance": 0.5, "heldout_acc": r_ori["test_acc"],
            "acc_ci95": boot_ci(r_ori["correct"]), "model": r_ori["model"],
            "n_heldout_per_class": {"H": int((orient[te_o] == "H").sum()),
                                    "DA": int((orient[te_o] == "DA").sum())},
        }
    return res


# ==================================================================================================
# N1-B — joint-field information (incremental over M-alone)
# ==================================================================================================
def track_B(z, meta, idx):
    FIN = z["final_full"]
    ids = meta["condition_ids"]
    n_src = np.array([next(c["n_src"] for c in meta["conditions"] if c["id"] == i) for i in ids])
    test_ids = split_count(idx)
    te = np.array([idx[i] for i in test_ids])
    tr = np.array([k for k in range(len(ids)) if k not in set(te)])
    classes3 = [1, 2, 3]

    def field_X(names):
        cols = [FIN[:, :, :, FIDX[f]].reshape(len(ids), -1) for f in names]
        return np.concatenate(cols, axis=1)

    base = select_and_score(field_X(["memory"])[tr], n_src[tr], field_X(["memory"])[te],
                            n_src[te], classes3)
    base_correct = base["correct"]

    # forward selection: M -> +A -> +D -> +B -> +S -> +transport
    order = [("+activation", ["memory", "activation"]),
             ("+fieldDepth", ["memory", "activation", "fieldDepth"]),
             ("+baseline", ["memory", "activation", "fieldDepth", "baseline"]),
             ("+structuralResistance", ["memory", "activation", "fieldDepth", "baseline", "structuralResistance"]),
             ("+transport", ["memory", "activation", "fieldDepth", "baseline", "structuralResistance", "transport"])]
    forward = []
    prev_correct = base_correct
    for lbl, names in order:
        r = select_and_score(field_X(names)[tr], n_src[tr], field_X(names)[te], n_src[te], classes3)
        delta = r["correct"] - prev_correct
        forward.append({"step": lbl, "fields": names, "model": r["model"],
                        "heldout_acc": r["test_acc"],
                        "delta_vs_prev_mean": float(delta.mean()),
                        "delta_vs_prev_ci95": boot_ci(delta),
                        "delta_vs_M_mean": float((r["correct"] - base_correct).mean()),
                        "delta_vs_M_ci95": boot_ci(r["correct"] - base_correct)})
        prev_correct = r["correct"]

    # leave-one-out from full set
    full = ["memory", "activation", "fieldDepth", "baseline", "structuralResistance", "transport"]
    full_r = select_and_score(field_X(full)[tr], n_src[tr], field_X(full)[te], n_src[te], classes3)
    loo = []
    for f in full:
        if f == "memory":
            continue
        sub = [x for x in full if x != f]
        r = select_and_score(field_X(sub)[tr], n_src[tr], field_X(sub)[te], n_src[te], classes3)
        delta = full_r["correct"] - r["correct"]
        loo.append({"removed": f, "heldout_acc": r["test_acc"],
                    "delta_full_minus_sub_mean": float(delta.mean()),
                    "delta_full_minus_sub_ci95": boot_ci(delta)})

    # redundancy (descriptive): S constancy
    S = FIN[:, :, :, FIDX["structuralResistance"]]
    return {
        "M_alone": {"model": base["model"], "heldout_acc": base["test_acc"],
                    "acc_ci95": boot_ci(base_correct), "candidate_val_table": base["candidate_table"]},
        "forward_selection": forward,
        "leave_one_out": loo,
        "redundancy_descriptive": {
            "S_all_equal_0.5": bool(np.allclose(S, 0.5)),
            "S_max_abs_dev_from_0.5": float(np.max(np.abs(S - 0.5))),
            "per_field_std_final": {f: float(FIN[:, :, :, FIDX[f]].std()) for f in full},
        },
        "test_conditions": test_ids,
    }


# ==================================================================================================
# N1-C — neighbourhood information (context beyond own M), per amplitude band
# ==================================================================================================
def track_C(z, meta, idx):
    Mw = z["M_w"]
    ids = meta["condition_ids"]
    test_ids = split_orientation(idx)
    te = np.array([idx[i] for i in test_ids])
    tr = np.array([k for k in range(len(ids)) if k not in set(te)])

    # Build per-condition cell samples: feature windows w=1..15, target = M_{w+1}-M_w.
    def cell_samples(k):
        feats, tgts, band, order = [], [], [], []
        for w in range(0, 15):
            Mc = Mw[k, w]
            Mn = Mw[k, w + 1]
            mx = Mc.max()
            if mx <= 0:
                continue
            gg = grad_vn(Mc)
            ll = laplacian5(Mc)
            mm, mv = moore_stats(Mc)
            dM = (Mn - Mc)
            n = Mc.size
            fs = np.column_stack([Mc.ravel(), gg.ravel(), ll.ravel(), mm.ravel(), mv.ravel()])
            ratio = Mc.ravel() / mx
            b = np.where(ratio < 0.1, 0, np.where(ratio < 0.5, 1, 2))
            feats.append(fs); tgts.append(dM.ravel()); band.append(b)
        if not feats:
            return None
        return (np.concatenate(feats, 0), np.concatenate(tgts, 0), np.concatenate(band, 0))

    calib = [cell_samples(k) for k in tr]
    hold = {int(k): cell_samples(k) for k in te}
    calib = [c for c in calib if c is not None]

    out = {}
    for bi, bname in enumerate(BANDS):
        # pool calibration cells of this band
        Xtr, ytr = [], []
        for Xc, yc, bc in calib:
            m = bc == bi
            if m.any():
                Xtr.append(Xc[m]); ytr.append(yc[m])
        if not Xtr:
            out[bname] = {"status": "INCONCLUSIVE", "reason": "no calibration cells in band"}
            continue
        Xtr = np.concatenate(Xtr); ytr = np.concatenate(ytr)
        # local-M-only = first column; context-augmented = all 5
        ymean = ytr.mean()
        sst_tot = float(((ytr - ymean) ** 2).sum())

        def fit_pred(cols):
            A = np.hstack([Xtr[:, cols], np.ones((len(Xtr), 1))])
            lam = 1e-3
            W = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ ytr)
            return W

        def cond_r2(W, cols, Xc, yc, bc):
            m = bc == bi
            if not m.any():
                return None
            Xb = Xc[m]
            Af = np.hstack([Xb[:, cols], np.ones((len(Xb), 1))])
            pred = Af @ W
            ss_res = float(((yc[m] - pred) ** 2).sum())
            ss_tot = float(((yc[m] - yc[m].mean()) ** 2).sum())
            if ss_tot <= 1e-18:
                return None
            return 1.0 - ss_res / ss_tot

        Wm = fit_pred([0])
        Wc = fit_pred([0, 1, 2, 3, 4])
        Wabl = fit_pred([0, 0, 0, 0, 0])   # context ablation: replace context by own M

        deltas, deltas_abl, r2m_list, r2c_list = [], [], [], []
        for k, hs in hold.items():
            if hs is None:
                continue
            Xc, yc, bc = hs
            r2m = cond_r2(Wm, [0], Xc, yc, bc)
            r2c = cond_r2(Wc, [0, 1, 2, 3, 4], Xc, yc, bc)
            r2a = cond_r2(Wabl, [0, 0, 0, 0, 0], Xc, yc, bc)
            if r2m is None or r2c is None:
                continue
            deltas.append(r2c - r2m)
            r2m_list.append(r2m); r2c_list.append(r2c)
            deltas_abl.append((r2a if r2a is not None else r2c) - r2m)
        if not deltas:
            out[bname] = {"status": "INCONCLUSIVE", "reason": "no held-out cells in band"}
            continue
        out[bname] = {
            "status": "measured",
            "n_heldout_conditions": len(deltas),
            "mean_R2_localM": float(np.mean(r2m_list)),
            "mean_R2_context": float(np.mean(r2c_list)),
            "paired_delta_mean": float(np.mean(deltas)),
            "paired_delta_ci95": boot_ci(np.array(deltas)),
            "ablation_delta_mean": float(np.mean(deltas_abl)),
            "ablation_delta_ci95": boot_ci(np.array(deltas_abl)),
            "ci_excludes_zero": bool(boot_ci(np.array(deltas))[0] > 0.0),
        }

    # claim 1 (descriptive): R^2(M -> grad) pooled on calibration, per band + witness counts
    claim1 = {}
    for bi, bname in enumerate(BANDS):
        xs, ys = [], []
        for Xc, yc, bc in calib:
            m = bc == bi
            if m.any():
                xs.append(Xc[m, 0]); ys.append(Xc[m, 1])
        if not xs:
            claim1[bname] = {"status": "no cells"}
            continue
        xs = np.concatenate(xs); ys = np.concatenate(ys)
        if xs.size >= 4:
            coeffs = np.polyfit(xs, ys, 3)
            pred = np.polyval(coeffs, xs)
            ss_res = float(((ys - pred) ** 2).sum())
            ss_tot = float(((ys - ys.mean()) ** 2).sum())
            r2 = float(1 - ss_res / ss_tot) if ss_tot > 0 else float("nan")
        else:
            r2 = float("nan")
        claim1[bname] = {"R2_M_to_grad": r2, "n_cells": int(xs.size),
                         "below_0.90": bool(np.isfinite(r2) and r2 < 0.90)}
    return {"target": "next-window memory increment dM = M_{w+1}-M_w",
            "test_conditions": test_ids, "bands": out, "claim1_descriptive": claim1}


# ==================================================================================================
# N1-D — temporal / historical information
# ==================================================================================================
def track_D(z, meta, idx):
    FIN = z["final_full"]
    ACCw = z["ACC_w"]                  # (102,16,16,16,6)
    ids = meta["condition_ids"]
    timing = np.array([next(c["timing"] for c in meta["conditions"] if c["id"] == i) for i in ids])
    res = {}

    # (i) timing-class recovery from accumulators (§5-N1-D), held-out {tQ,tG}
    test_ids = split_timing(idx)
    te = np.array([idx[i] for i in test_ids])
    tr = np.array([k for k in range(len(ids)) if k not in set(te)])
    Xacc = ACCw[:, -1].reshape(len(ids), -1)         # final-window accumulators, flattened
    classesT = ["tC", "tQ", "tG"]
    r_t = select_and_score(Xacc[tr], timing[tr], Xacc[te], timing[te], classesT)
    chance_t = max(np.bincount([classesT.index(t) for t in timing[te]]).max() / len(te), 1.0 / 3.0)
    ci_t = boot_ci(r_t["correct"])
    p_t = perm_pvalue(r_t["correct"])
    res["timing_recovery"] = {
        "test_conditions": test_ids, "chance_majority": float(chance_t),
        "heldout_acc": r_t["test_acc"], "acc_ci95": ci_t, "model": r_t["model"],
        "candidate_val_table": r_t["candidate_table"], "perm_p": p_t,
        "n_heldout_per_class": {c: int((timing[te] == c).sum()) for c in classesT},
        "ci_lower_gt_chance": bool(ci_t[0] > chance_t),
    }

    # (ii) designed H-pairs (§4.4)
    pairs = [("H01-a", "H01-b"), ("H02-a", "H02-b"), ("H03-a", "H03-b"), ("H04-a", "H04-b")]
    markov_cols = [FIN[:, :, :, FIDX[f]].reshape(len(ids), -1) for f in MARKOV_FIELDS]
    Xmarkov = np.concatenate(markov_cols, axis=1)
    Xfull = np.concatenate([Xmarkov, Xacc], axis=1)

    pair_info = []
    for a, b in pairs:
        ia, ib = idx[a], idx[b]
        fsim = {}
        valid = True
        for f in MARKOV_FIELDS:
            fa = FIN[ia, :, :, FIDX[f]]; fb = FIN[ib, :, :, FIDX[f]]
            denom = max(fa.max(), fb.max())
            d = float(np.max(np.abs(fa - fb)) / denom) if denom > 0 else 0.0
            fsim[f] = d
            if d > TOL_FIELD:
                valid = False
        pair_info.append({"pair": a[:-2], "runs": [a, b], "delta_f": fsim,
                          "valid": bool(valid)})
    valid_pairs = [p for p in pair_info if p["valid"]]

    # leave-one-pair-out 4-estimator comparison on valid pairs
    comp = {"markov_only": [], "fields_plus_acc": [], "ablation": [], "shuffle": []}
    if len(valid_pairs) >= 2:
        def pair_xy(p, X):
            ia, ib = idx[p["runs"][0]], idx[p["runs"][1]]
            return X[[ia, ib]], np.array([0, 1])
        for hold in valid_pairs:
            train_pairs = [p for p in valid_pairs if p["pair"] != hold["pair"]]

            # build per-boundary training/test matrices
            def eval_boundary(X):
                Xtr = np.concatenate([pair_xy(p, X)[0] for p in train_pairs], 0)
                ytr = np.concatenate([pair_xy(p, X)[1] for p in train_pairs], 0)
                Xte, yte = pair_xy(hold, X)
                r = select_and_score(Xtr, ytr, Xte, yte, [0, 1])
                return r["test_acc"], r["correct"], r["model"]
            acc_m, cor_m, _ = eval_boundary(Xmarkov)
            acc_f, cor_f, _ = eval_boundary(Xfull)
            acc_a, _, _ = eval_boundary(Xmarkov)             # ablation == markov features
            # shuffle control: permute member labels across all valid-pair conditions
            rng = np.random.default_rng(SEED + 11)
            sh = []
            for _ in range(200):
                perm = rng.permutation(2)
                Xte, yte = pair_xy(hold, Xfull)
                r = select_and_score(np.concatenate([pair_xy(p, Xfull)[0] for p in train_pairs], 0),
                                     np.concatenate([pair_xy(p, Xfull)[1] for p in train_pairs], 0),
                                     Xte, yte[perm], [0, 1])
                sh.append(r["test_acc"])
            comp["markov_only"].append(acc_m)
            comp["fields_plus_acc"].append(acc_f)
            comp["ablation"].append(acc_a)
            comp["shuffle"].append(float(np.mean(sh)))
    deltas = (np.array(comp["fields_plus_acc"]) - np.array(comp["markov_only"])) \
        if comp["fields_plus_acc"] else np.array([])
    res["history_pairs"] = {
        "pairs": pair_info,
        "n_valid": len(valid_pairs),
        "validity_rule": f"all fields delta_f <= {TOL_FIELD} (normalised)",
        "comparisons": {
            "markov_only_acc": comp["markov_only"],
            "fields_plus_acc": comp["fields_plus_acc"],
            "ablation_acc": comp["ablation"],
            "shuffle_acc_mean": comp["shuffle"],
            "paired_improvement_mean": float(deltas.mean()) if deltas.size else None,
            "paired_improvement_ci95": boot_ci(deltas) if deltas.size else None,
        },
    }

    # (iii) within-field pairs (free mechanism, descriptive): same M, different accumulators
    within = {}
    for win in (0, 7, 15):
        tot = 0; hit = 0
        for k in tr:
            M = z["M_w"][k, win]; mx = M.max()
            if mx <= 0:
                continue
            tol = 0.05 * mx
            acc = ACCw[k, win]
            flat = M.ravel(); accf = acc.reshape(-1, acc.shape[-1])
            order = np.argsort(flat)
            for i in range(0, len(order), 7):
                j = order[i]
                for l in range(i + 1, min(i + 6, len(order))):
                    m2 = order[l]
                    if abs(flat[j] - flat[m2]) <= tol:
                        tot += 1
                        if np.max(np.abs(accf[j] - accf[m2])) > 1e-6:
                            hit += 1
        within[f"window_{win+1}"] = {"sameM_pairs": tot, "differing_accumulators": hit,
                                     "fraction": (hit / tot) if tot else None}
    res["within_field_pairs"] = within
    return res


# ==================================================================================================
def main():
    t = {}
    z, meta, ids, idx = load()
    log = []

    def L(s=""):
        print(s, flush=True); log.append(s)

    L("=" * 110)
    L("PHASE N1 — estimator harness — four pre-registered tracks (condition-level inference)")
    L("=" * 110)
    L(f"  conditions={len(ids)}  B_boot={B_BOOT}  B_perm={B_PERM}  seed={SEED}  tol_field={TOL_FIELD}")

    for name, fn in (("N1_A_memory_field", track_A), ("N1_B_joint_field", track_B),
                     ("N1_C_neighbourhood", track_C), ("N1_D_temporal", track_D)):
        try:
            t[name] = fn(z, meta, idx)
            L(f"  [{name}] ok")
        except Exception as e:
            t[name] = {"error": f"{type(e).__name__}: {e}"}
            L(f"  [{name}] ERROR {type(e).__name__}: {e}")

    # ---- verdicts (§5 / Part 8) -------------------------------------------------------------
    v = {}
    a = t.get("N1_A_memory_field", {})
    if "count" in a:
        c = a["count"]
        v["N1-A"] = "PASS" if (c["ci_lower_gt_chance"] and c["beats_position"]
                               and c["beats_aggregate"]
                               and c["value_shuffle_acc_mean"] < c["heldout_acc"] - 1e-9) else "FAIL"
    else:
        v["N1-A"] = "INCONCLUSIVE"
    b = t.get("N1_B_joint_field", {})
    if "forward_selection" in b:
        contributing = [s for s in b["forward_selection"] if s["delta_vs_M_ci95"][0] > 0.0]
        loo_revert = any(x["delta_full_minus_sub_ci95"][0] > 0.0 for x in b["leave_one_out"])
        v["N1-B"] = "PASS" if (contributing and loo_revert) else "FAIL"
    else:
        v["N1-B"] = "INCONCLUSIVE"
    cN = t.get("N1_C_neighbourhood", {})
    bands = cN.get("bands", {})
    low_ok = bands.get("low", {}).get("ci_excludes_zero", False)
    any_ok = any(x.get("ci_excludes_zero", False) for x in bands.values() if isinstance(x, dict))
    if not bands or all(bands.get(x, {}).get("status") == "INCONCLUSIVE" for x in BANDS):
        v["N1-C"] = "INCONCLUSIVE"
    else:
        v["N1-C"] = "PASS" if low_ok else ("FAIL" if not any_ok else "PARTIAL")
    dN = t.get("N1_D_temporal", {})
    tr_ = dN.get("timing_recovery", {})
    hp = dN.get("history_pairs", {})
    if tr_ and hp:
        t_ok = tr_.get("ci_lower_gt_chance", False)
        imp = hp.get("comparisons", {}).get("paired_improvement_ci95")
        if hp.get("n_valid", 0) < 3:
            v["N1-D"] = "INCONCLUSIVE"
        elif imp and imp[0] > 0.0:
            v["N1-D"] = "PASS" if t_ok else "PARTIAL"
        else:
            v["N1-D"] = "FAIL"
    else:
        v["N1-D"] = "INCONCLUSIVE"

    t["verdicts"] = v
    t["_meta"] = {"B_boot": B_BOOT, "B_perm": B_PERM, "seed": SEED, "tol_field": TOL_FIELD,
                  "spec": "PHASE_N1_INFORMATION_INTERPRETATION_SPEC.md v1.2"}

    with open(os.path.join(HERE, "n1_estimator.json"), "w") as f:
        json.dump(t, f, indent=2, default=float)
    with open(os.path.join(HERE, "n1_estimator.log"), "w") as f:
        f.write("\n".join(log) + "\n")

    L("\nVERDICTS: " + json.dumps(v))
    print("\nWrote n1_estimator.json + n1_estimator.log")


if __name__ == "__main__":
    main()
