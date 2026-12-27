"""Statistical and decoder helpers for Stage 6 analysis."""
from __future__ import annotations

from typing import Any, Dict, List, Sequence, Tuple

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, balanced_accuracy_score, brier_score_loss, confusion_matrix,
    log_loss, roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

RNG_SEED = 20261227
N_BOOT = 2000
N_SIGNFLIP = 10000


# ------------------------------------------------------------------ paired stats
def paired_mean_ci(diffs: Sequence[float], n_boot: int = 5000, seed: int = RNG_SEED) -> Dict[str, Any]:
    d = np.asarray(diffs, dtype=np.float64)
    n = len(d)
    if n == 0:
        return {"n": 0, "mean": None, "median": None, "ci_low": None, "ci_high": None}
    rng = np.random.RandomState(seed)
    idx = rng.randint(0, n, size=(n_boot, n))
    boot_means = d[idx].mean(axis=1)
    return {
        "n": int(n),
        "mean": float(d.mean()),
        "median": float(np.median(d)),
        "sd": float(d.std(ddof=1)) if n > 1 else 0.0,
        "ci_low": float(np.percentile(boot_means, 2.5)),
        "ci_high": float(np.percentile(boot_means, 97.5)),
        "min": float(d.min()),
        "max": float(d.max()),
        "n_positive": int(np.sum(d > 0)),
        "n_negative": int(np.sum(d < 0)),
        "n_zero": int(np.sum(d == 0)),
        "proportion_positive": float(np.mean(d > 0)),
        "cohens_dz": float(d.mean() / d.std(ddof=1)) if n > 1 and d.std(ddof=1) > 0 else None,
    }


def signflip_permutation_p(diffs: Sequence[float], n_perm: int = N_SIGNFLIP,
                           seed: int = RNG_SEED) -> Dict[str, Any]:
    d = np.asarray(diffs, dtype=np.float64)
    n = len(d)
    if n == 0:
        return {"n": 0, "mean_diff": None, "p_one_sided_positive": None, "p_two_sided": None}
    obs = float(d.mean())
    rng = np.random.RandomState(seed)
    signs = rng.choice([-1.0, 1.0], size=(n_perm, n))
    null_means = signs @ d / n
    p_pos = float((1 + np.sum(null_means >= obs - 1e-15)) / (n_perm + 1))
    p_neg = float((1 + np.sum(null_means <= obs + 1e-15)) / (n_perm + 1))
    p_two = min(1.0, 2.0 * min(p_pos, p_neg))
    return {
        "n": int(n),
        "mean_diff": obs,
        "n_permutations": int(n_perm),
        "null_mean": float(null_means.mean()),
        "null_sd": float(null_means.std(ddof=1)),
        "null_q95": float(np.percentile(null_means, 95)),
        "null_q05": float(np.percentile(null_means, 5)),
        "p_one_sided_positive": p_pos,
        "p_two_sided": p_two,
    }


def paired_contrast(p_vals: Sequence[float], q_vals: Sequence[float], label: str = "P_minus_N",
                    n_boot: int = 5000, n_perm: int = N_SIGNFLIP,
                    seed: int = RNG_SEED) -> Dict[str, Any]:
    p = np.asarray(p_vals, dtype=np.float64)
    q = np.asarray(q_vals, dtype=np.float64)
    d = p - q
    return {
        "contrast": label,
        "p_mean": float(p.mean()) if len(p) else None,
        "q_mean": float(q.mean()) if len(q) else None,
        **paired_mean_ci(d, n_boot=n_boot, seed=seed),
        "permutation": signflip_permutation_p(d, n_perm=n_perm, seed=seed + 17),
    }


def holm_adjust(pvalues: Sequence[float]) -> List[float]:
    m = len(pvalues)
    order = np.argsort(pvalues)
    adjusted = np.ones(m, dtype=np.float64)
    running = 0.0
    for rank, idx in enumerate(order):
        val = (m - rank) * float(pvalues[idx])
        running = max(running, val)
        adjusted[idx] = min(1.0, running)
    return [float(x) for x in adjusted]


# ------------------------------------------------------------------ decoders
def make_model(name: str, scale: bool = True):
    if name == "logistic":
        clf = LogisticRegression(C=1.0, solver="lbfgs", max_iter=5000,
                                 class_weight="balanced", random_state=61001)
    elif name == "decision_tree":
        clf = DecisionTreeClassifier(max_depth=4, min_samples_leaf=2,
                                     random_state=61001, class_weight="balanced")
    elif name == "random_forest":
        clf = RandomForestClassifier(n_estimators=300, max_depth=4, min_samples_leaf=2,
                                     random_state=61002, class_weight="balanced", n_jobs=1)
    else:
        raise ValueError(name)
    if scale and name == "logistic":
        return Pipeline([("scaler", StandardScaler()), ("clf", clf)])
    return clf


def fit_predict(name: str, X_train: np.ndarray, y_train: np.ndarray,
                X_test: np.ndarray) -> Tuple[np.ndarray, Any]:
    model = make_model(name)
    model.fit(X_train, y_train)
    proba = model.predict_proba(X_test)[:, 1]
    return np.asarray(proba, dtype=np.float64), model


def classification_metrics(y_true: Sequence[int], proba: Sequence[float]) -> Dict[str, Any]:
    y = np.asarray(y_true, dtype=int)
    p = np.clip(np.asarray(proba, dtype=np.float64), 1e-12, 1.0 - 1e-12)
    pred = (p >= 0.5).astype(int)
    cm = confusion_matrix(y, pred, labels=[0, 1])
    out = {
        "n": int(len(y)),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "accuracy": float(accuracy_score(y, pred)),
        "auc": float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else None,
        "log_loss": float(log_loss(y, p, labels=[0, 1])),
        "brier": float(brier_score_loss(y, p)),
        "confusion_matrix": {
            "labels": [0, 1],
            "matrix": [[int(cm[0, 0]), int(cm[0, 1])], [int(cm[1, 0]), int(cm[1, 1])]],
            "tn": int(cm[0, 0]), "fp": int(cm[0, 1]), "fn": int(cm[1, 0]), "tp": int(cm[1, 1]),
        },
    }
    # 5 equal-width calibration bins
    edges = np.linspace(0.0, 1.0, 6)
    bins = []
    ece = 0.0
    for i in range(5):
        lo, hi = edges[i], edges[i + 1]
        if i == 4:
            mask = (p >= lo) & (p <= hi)
        else:
            mask = (p >= lo) & (p < hi)
        cnt = int(mask.sum())
        if cnt > 0:
            mp = float(p[mask].mean())
            fp = float(y[mask].mean())
            ece += (cnt / len(y)) * abs(mp - fp)
            bins.append({"bin_low": float(lo), "bin_high": float(hi), "count": cnt,
                         "mean_predicted_probability": mp, "fraction_positive": fp})
        else:
            bins.append({"bin_low": float(lo), "bin_high": float(hi), "count": 0,
                         "mean_predicted_probability": None, "fraction_positive": None})
    out["calibration"] = {"n_bins": 5, "bins": bins, "ece": float(ece)}
    return out


def _metric_value(metric: str, y_true: np.ndarray, proba: np.ndarray) -> float:
    pred = (proba >= 0.5).astype(int)
    if metric == "balanced_accuracy":
        return float(balanced_accuracy_score(y_true, pred))
    if metric == "accuracy":
        return float(accuracy_score(y_true, pred))
    if metric == "auc":
        return float(roc_auc_score(y_true, proba))
    if metric == "log_loss":
        return float(log_loss(y_true, np.clip(proba, 1e-12, 1 - 1e-12), labels=[0, 1]))
    if metric == "brier":
        return float(brier_score_loss(y_true, proba))
    raise ValueError(metric)


def grouped_bootstrap_ci(pred_records: Sequence[Dict[str, Any]], metric: str,
                         n_boot: int = N_BOOT, seed: int = RNG_SEED) -> Dict[str, Any]:
    """Paired bootstrap over independent episode groups (seeds)."""
    seeds = sorted({int(r["seed"]) for r in pred_records})
    by_seed: Dict[int, List[int]] = {s: [] for s in seeds}
    for i, r in enumerate(pred_records):
        by_seed[int(r["seed"])].append(i)
    y = np.asarray([r["y_true"] for r in pred_records], dtype=int)
    p = np.asarray([r["prob_P"] for r in pred_records], dtype=np.float64)
    obs = _metric_value(metric, y, p)
    rng = np.random.RandomState(seed)
    vals = []
    for _ in range(n_boot):
        sampled = rng.choice(seeds, size=len(seeds), replace=True)
        idx = []
        for s in sampled:
            idx.extend(by_seed[int(s)])
        vals.append(_metric_value(metric, y[idx], p[idx]))
    return {
        "metric": metric,
        "point": float(obs),
        "ci_low": float(np.percentile(vals, 2.5)),
        "ci_high": float(np.percentile(vals, 97.5)),
        "n_boot": int(n_boot),
        "bootstrap_sd": float(np.std(vals, ddof=1)),
    }


def grouped_bootstrap_delta(pred_a: Sequence[Dict[str, Any]], pred_b: Sequence[Dict[str, Any]],
                            metric: str, n_boot: int = N_BOOT,
                            seed: int = RNG_SEED) -> Dict[str, Any]:
    """Paired bootstrap CI for metric(A) - metric(B), resampling seeds together."""
    assert len(pred_a) == len(pred_b)
    seeds = sorted({int(r["seed"]) for r in pred_a})
    by_seed: Dict[int, List[int]] = {s: [] for s in seeds}
    for i, r in enumerate(pred_a):
        assert int(r["seed"]) == int(pred_b[i]["seed"])
        by_seed[int(r["seed"])].append(i)
    ya = np.asarray([r["y_true"] for r in pred_a], dtype=int)
    pa = np.asarray([r["prob_P"] for r in pred_a], dtype=np.float64)
    yb = np.asarray([r["y_true"] for r in pred_b], dtype=int)
    pb = np.asarray([r["prob_P"] for r in pred_b], dtype=np.float64)
    obs_a = _metric_value(metric, ya, pa)
    obs_b = _metric_value(metric, yb, pb)
    rng = np.random.RandomState(seed)
    vals = []
    for _ in range(n_boot):
        sampled = rng.choice(seeds, size=len(seeds), replace=True)
        idx = []
        for s in sampled:
            idx.extend(by_seed[int(s)])
        vals.append(_metric_value(metric, ya[idx], pa[idx]) - _metric_value(metric, yb[idx], pb[idx]))
    return {
        "metric": metric,
        "point_a": float(obs_a),
        "point_b": float(obs_b),
        "delta": float(obs_a - obs_b),
        "ci_low": float(np.percentile(vals, 2.5)),
        "ci_high": float(np.percentile(vals, 97.5)),
        "n_boot": int(n_boot),
        "bootstrap_sd": float(np.std(vals, ddof=1)),
    }


def per_seed_balanced_accuracy(pred_records: Sequence[Dict[str, Any]]) -> Dict[int, float]:
    """Per-seed balanced accuracy treating each seed's matched episodes as a stratum."""
    out: Dict[int, float] = {}
    for seed in sorted({int(r["seed"]) for r in pred_records}):
        recs = [r for r in pred_records if int(r["seed"]) == seed]
        y = np.asarray([r["y_true"] for r in recs], dtype=int)
        proba = np.asarray([r["prob_P"] for r in recs], dtype=np.float64)
        pred = (proba >= 0.5).astype(int)
        out[seed] = float(balanced_accuracy_score(y, pred))
    return out


def paired_seed_diff_contrast(pred_a: Sequence[Dict[str, Any]], pred_b: Sequence[Dict[str, Any]],
                              label: str = "A_minus_B") -> Dict[str, Any]:
    ba_a = per_seed_balanced_accuracy(pred_a)
    ba_b = per_seed_balanced_accuracy(pred_b)
    seeds = sorted(ba_a)
    diffs = [ba_a[s] - ba_b[s] for s in seeds]
    return {
        "contrast": label,
        "per_seed_ba_a": {str(s): ba_a[s] for s in seeds},
        "per_seed_ba_b": {str(s): ba_b[s] for s in seeds},
        **paired_mean_ci(diffs),
        "permutation": signflip_permutation_p(diffs),
    }


def label_permutation_test(X_train: np.ndarray, y_train: np.ndarray, X_test: np.ndarray,
                           y_test: np.ndarray, model_name: str = "logistic",
                           n_perm: int = 200, seed: int = RNG_SEED) -> Dict[str, Any]:
    obs_proba, _ = fit_predict(model_name, X_train, y_train, X_test)
    obs_metrics = classification_metrics(y_test, obs_proba)
    obs_ba = obs_metrics["balanced_accuracy"]
    obs_auc = obs_metrics["auc"]
    rng = np.random.RandomState(seed)
    y = np.asarray(y_train, dtype=int)
    null_ba = []
    null_auc = []
    for i in range(n_perm):
        perm_y = y[rng.permutation(len(y))]
        proba, _ = fit_predict(model_name, X_train, perm_y, X_test)
        m = classification_metrics(y_test, proba)
        null_ba.append(m["balanced_accuracy"])
        null_auc.append(m["auc"])
    null_ba_arr = np.asarray(null_ba)
    null_auc_arr = np.asarray(null_auc)
    p_ba = float((1 + np.sum(null_ba_arr >= obs_ba - 1e-15)) / (n_perm + 1))
    p_auc = float((1 + np.sum(null_auc_arr >= obs_auc - 1e-15)) / (n_perm + 1))
    return {
        "model": model_name,
        "n_permutations": int(n_perm),
        "observed_balanced_accuracy": float(obs_ba),
        "observed_auc": float(obs_auc),
        "null_balanced_accuracy_mean": float(null_ba_arr.mean()),
        "null_balanced_accuracy_sd": float(null_ba_arr.std(ddof=1)),
        "null_balanced_accuracy_q95": float(np.percentile(null_ba_arr, 95)),
        "null_balanced_accuracy_max": float(null_ba_arr.max()),
        "p_value_balanced_accuracy": p_ba,
        "null_auc_mean": float(null_auc_arr.mean()),
        "null_auc_sd": float(null_auc_arr.std(ddof=1)),
        "null_auc_q95": float(np.percentile(null_auc_arr, 95)),
        "p_value_auc": p_auc,
        "null_balanced_accuracy": [float(x) for x in null_ba],
        "null_auc": [float(x) for x in null_auc],
    }
