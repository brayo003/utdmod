"""Build temporal_inference_analysis.json.

Includes:
  * per-episode temporal observability reconstruction
  * pooled and seed-level exposure / transition metrics
  * leakage-free leave-one-seed-out sequence-inferability models using only
    past/current ordinary observations (obs_input) as features
  * last-observed-target-state persistence diagnostic (target identity selected
    offline; explicitly labelled as not agent-available without target identity)
"""
from __future__ import annotations

import json
import warnings
from collections import Counter
from typing import Any, Dict, List

import numpy as np

from common import AUDIT, HORIZON, SEEDS, load_derived
from json_utils import count, ratio, summary_stats

with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import average_precision_score, roc_auc_score
    from sklearn.preprocessing import StandardScaler

    warnings.filterwarnings("ignore", category=ConvergenceWarning)

warnings.filterwarnings("ignore", category=ConvergenceWarning)


def runs_from_bool(arr: np.ndarray) -> List[tuple]:
    """Return list of (start_idx, length) for True runs in 1-D bool array."""
    out = []
    i = 0
    n = len(arr)
    while i < n:
        if arr[i]:
            j = i
            while j < n and arr[j]:
                j += 1
            out.append((i, j - i))
            i = j
        else:
            i += 1
    return out


def classification_metrics(y_true: np.ndarray, score: np.ndarray, unit: str,
                           description: str) -> Dict[str, Any]:
    y = np.asarray(y_true, dtype=bool)
    s = np.asarray(score, dtype=np.float64)
    n = int(y.size)
    n_pos = int(np.sum(y))
    n_neg = int(n - n_pos)
    pred = s >= 0.5
    tp = int(np.sum(pred & y))
    fp = int(np.sum(pred & ~y))
    tn = int(np.sum(~pred & ~y))
    fn = int(np.sum(~pred & y))
    acc = (tp + tn) / n if n else None
    tpr = tp / (tp + fn) if (tp + fn) else None
    fpr = fp / (fp + tn) if (fp + tn) else None
    tnr = tn / (tn + fp) if (tn + fp) else None
    bal = None if (tpr is None or tnr is None) else 0.5 * (tpr + tnr)
    if n_pos > 0 and n_neg > 0:
        auroc = float(roc_auc_score(y, s))
        ap = float(average_precision_score(y, s))
        # TPR at FPR <= 0.01: threshold at empirical 99th percentile of negatives.
        neg_scores = np.sort(s[~y])
        idx = max(0, int(np.ceil(0.99 * len(neg_scores))) - 1)
        thr = neg_scores[idx]
        tpr01 = float(np.mean(s[y] >= thr))
        fpr01 = float(np.mean(s[~y] >= thr))
    else:
        auroc = ap = tpr01 = fpr01 = None
    return {
        "description": description,
        "unit": unit,
        "numerator_denominator": {
            "numerator": int(n_pos),
            "denominator": int(n),
            "definition": "positive (usable) steps / total evaluated steps",
        },
        "n_steps": int(n),
        "n_positive_usable": int(n_pos),
        "n_negative_unusable": int(n_neg),
        "accuracy": ratio(tp + tn, n, unit, "fraction correct at probability threshold 0.5"),
        "balanced_accuracy": {
            "value": bal,
            "numerator": "0.5 * (TP/(TP+FN) + TN/(TN+FP))",
            "denominator": "2 class-wise rates",
            "unit": unit,
            "definition": "balanced accuracy at score threshold 0.5; undefined if a class absent",
            "numerator_definition": "sum of class-wise true rates",
            "denominator_definition": "two classes",
        },
        "sensitivity_recall_tpr_at_0_5": ratio(tp, tp + fn, unit, "TP/(TP+FN) at probability threshold 0.5"),
        "false_positive_rate_at_0_5": ratio(fp, fp + tn, unit, "FP/(FP+TN) at probability threshold 0.5"),
        "specificity_tnr_at_0_5": ratio(tn, tn + fp, unit, "TN/(TN+FP) at probability threshold 0.5"),
        "confusion_at_0_5": {
            "TP": count(tp, unit, "true positives at threshold 0.5"),
            "FP": count(fp, unit, "false positives at threshold 0.5"),
            "TN": count(tn, unit, "true negatives at threshold 0.5"),
            "FN": count(fn, unit, "false negatives at threshold 0.5"),
        },
        "auroc": {
            "value": auroc,
            "numerator": "sum of positive-negative pair discrimination (rank-based)",
            "denominator": int(n_pos * n_neg),
            "unit": unit,
            "definition": "ROC AUC on out-of-fold predictions; chance=0.5; requires both classes present",
            "numerator_definition": "rank-based concordant pairs (ties 0.5)",
            "denominator_definition": "n_positive * n_negative pairs",
        },
        "average_precision": {
            "value": ap,
            "numerator": "sklearn average_precision_score (step-wise precision weighted by recall)",
            "denominator": int(n_pos),
            "unit": unit,
            "definition": "average precision; baseline equals positive prevalence when scores uninformative",
            "numerator_definition": "step-wise precision increments along recall",
            "denominator_definition": "number of positive steps",
        },
        "tpr_at_empirical_fpr_le_0_01": {
            "value": tpr01,
            "numerator": int(np.sum(s[y] >= thr)) if n_pos and n_neg else None,
            "denominator": int(n_pos),
            "unit": unit,
            "definition": "TPR when threshold is 99th percentile of negative scores (about 1% negative FPR); requires both classes",
            "numerator_definition": "positive steps scoring >= threshold",
            "denominator_definition": "positive steps",
            "actual_negative_fpr_at_threshold": fpr01,
        },
        "threshold_used_for_binary_rates": 0.5,
    }


def main() -> None:
    cols, meta = load_derived()
    N = cols["pre_x"].size
    seed = cols["seed"]
    inwin = cols["in_window"]
    usable = cols["pre_usable"]
    eps = meta["episodes"]
    assert N == 128 * HORIZON

    episode_rows: List[Dict[str, Any]] = []
    all_inwin_runs: List[int] = []
    all_usable_inwin_runs: List[int] = []
    per_ep_max_inwin = []
    per_ep_max_usable_inwin = []
    per_ep_first_runs = []

    # ---------------------------------------------------------------- per episode
    for i, ep in enumerate(eps):
        sl = slice(i * HORIZON, (i + 1) * HORIZON)
        iw = inwin[sl]
        us = usable[sl]
        iw_us = iw & us
        iw_steps = np.where(iw)[0] + 1  # 1-based steps
        iw_us_steps = np.where(iw_us)[0] + 1
        inwin_runs = runs_from_bool(iw)
        usable_runs = runs_from_bool(iw_us)
        run_lengths = [L for _, L in inwin_runs]
        urun_lengths = [L for _, L in usable_runs]
        all_inwin_runs.extend(run_lengths)
        all_usable_inwin_runs.extend(urun_lengths)
        max_iw = max(run_lengths) if run_lengths else 0
        max_uw = max(urun_lengths) if urun_lengths else 0
        per_ep_max_inwin.append(max_iw)
        per_ep_max_usable_inwin.append(max_uw)
        per_ep_first_runs.append(run_lengths[0] if run_lengths else 0)

        trans_idx = np.where(us[1:] != us[:-1])[0] + 1  # 0-based h where pre_usable changes vs h-1
        trans_steps = (trans_idx + 1).tolist()  # 1-based step
        trans_inwin_at_h = int(np.sum(iw[trans_idx])) if trans_idx.size else 0
        trans_inwin_bracketed = int(np.sum(iw[trans_idx - 1] & iw[trans_idx])) if trans_idx.size else 0
        trans_outside_h = int(np.sum(~iw[trans_idx])) if trans_idx.size else 0
        trans_outside_bracketed = int(np.sum(~iw[trans_idx - 1] & ~iw[trans_idx])) if trans_idx.size else 0
        trans_inside_run = []
        for start, L in inwin_runs:
            if L >= 2:
                ts = np.where(us[start + 1:start + L] != us[start:start + L - 1])[0]
                for t in ts:
                    trans_inside_run.append(int(start + t + 2))  # 1-based step of second state
        n_entries = len(inwin_runs)
        n_exits = len([1 for start, L in inwin_runs if start + L < HORIZON])
        row = {
            "episode_key": ep["episode_key"],
            "seed": ep["seed"],
            "distance": ep["distance"],
            "config_id": ep["config_id"],
            "steps_total": HORIZON,
            "usable_steps_total": int(us.sum()),
            "ever_in_window": bool(iw.any()),
            "first_in_window_step_1based": int(iw_steps[0]) if iw_steps.size else None,
            "first_step_target_state_locally_observable_1based": int(iw_steps[0]) if iw_steps.size else None,
            "first_step_usable_readiness_locally_observable_1based": int(iw_us_steps[0]) if iw_us_steps.size else None,
            "n_usable_in_window_steps": int(iw_us.sum()),
            "n_usable_outside_window_steps": int((~iw & us).sum()),
            "n_in_window_steps": int(iw.sum()),
            "n_in_window_entries": int(n_entries),
            "n_in_window_exits": int(n_exits),
            "in_window_run_lengths_steps": run_lengths,
            "usable_in_window_run_lengths_steps": urun_lengths,
            "max_consecutive_in_window_steps": int(max_iw),
            "max_consecutive_usable_in_window_steps": int(max_uw),
            "first_in_window_run_length_steps": int(run_lengths[0]) if run_lengths else None,
            "readiness_transitions_count": int(len(trans_steps)),
            "readiness_transition_steps_1based": trans_steps,
            "readiness_transitions_target_in_window_at_new_step": int(trans_inwin_at_h),
            "readiness_transitions_bracketed_both_steps_in_window": int(trans_inwin_bracketed),
            "readiness_transitions_target_outside_window_at_new_step": int(trans_outside_h),
            "readiness_transitions_bracketed_both_steps_outside_window": int(trans_outside_bracketed),
            "readiness_transitions_inside_in_window_run_steps_1based": trans_inside_run,
            "target_state_changed_while_unobservable": bool(trans_outside_h > 0),
        }
        episode_rows.append(row)

    def agg_runs(run_list: List[int], label: str) -> Dict[str, Any]:
        c = Counter(run_list)
        return {
            "description": label,
            "run_count": count(len(run_list), "in-window observation runs", f"{label}: number of contiguous runs pooled across all episodes"),
            "run_length_steps_stats": summary_stats(run_list, "decision steps per run", f"{label}: run-length distribution across runs"),
            "run_length_histogram": {str(k): int(v) for k, v in sorted(c.items())},
            "runs_length_eq_1": ratio(int(sum(x == 1 for x in run_list)), len(run_list), "in-window observation runs", f"{label}: fraction of runs with length exactly 1 decision step"),
            "runs_length_ge_2": ratio(int(sum(x >= 2 for x in run_list)), len(run_list), "in-window observation runs", f"{label}: fraction of runs with length >=2 decision steps"),
            "runs_length_ge_5": ratio(int(sum(x >= 5 for x in run_list)), len(run_list), "in-window observation runs", f"{label}: fraction of runs with length >=5 decision steps"),
        }

    # Aggregate transitions
    total_trans = sum(r["readiness_transitions_count"] for r in episode_rows)
    trans_in_at = sum(r["readiness_transitions_target_in_window_at_new_step"] for r in episode_rows)
    trans_bracketed = sum(r["readiness_transitions_bracketed_both_steps_in_window"] for r in episode_rows)
    trans_out_at = sum(r["readiness_transitions_target_outside_window_at_new_step"] for r in episode_rows)
    trans_out_bracketed = sum(r["readiness_transitions_bracketed_both_steps_outside_window"] for r in episode_rows)
    adjacent_pairs_total = 128 * (HORIZON - 1)
    # Count adjacent pairs classified by geometry for denominators.
    pairs_outside_both = 0
    pairs_inwin_both = 0
    for i in range(128):
        sl = slice(i * HORIZON, (i + 1) * HORIZON)
        iw = inwin[sl]
        pairs_outside_both += int(np.sum(~iw[:-1] & ~iw[1:]))
        pairs_inwin_both += int(np.sum(iw[:-1] & iw[1:]))

    first_entries = [r["first_in_window_step_1based"] for r in episode_rows if r["first_in_window_step_1based"] is not None]
    first_usable = [r["first_step_usable_readiness_locally_observable_1based"] for r in episode_rows if r["first_step_usable_readiness_locally_observable_1based"] is not None]
    eps_with_trans_inside = [r["episode_key"] for r in episode_rows if r["readiness_transitions_bracketed_both_steps_in_window"] > 0]
    eps_with_inwin = [r["episode_key"] for r in episode_rows if r["ever_in_window"]]

    # Seed-level temporal aggregation
    by_seed = {}
    for s in SEEDS:
        rows = [r for r in episode_rows if r["seed"] == s]
        by_seed[str(s)] = {
            "episodes": count(len(rows), "episodes", f"seed{s}: evaluation episodes"),
            "episodes_ever_in_window": count(int(sum(r["ever_in_window"] for r in rows)), "episodes", f"seed{s}: episodes entering five-cell window at least once"),
            "episodes_ever_usable_in_window": count(int(sum(r["n_usable_in_window_steps"] > 0 for r in rows)), "episodes", f"seed{s}: episodes with usable in-window step"),
            "in_window_steps": count(int(sum(r["n_in_window_steps"] for r in rows)), "in-window decision steps", f"seed{s}: pooled in-window steps"),
            "usable_in_window_steps": count(int(sum(r["n_usable_in_window_steps"] for r in rows)), "usable in-window decision steps", f"seed{s}: pooled usable in-window steps"),
            "usable_outside_window_steps": count(int(sum(r["n_usable_outside_window_steps"] for r in rows)), "usable outside-window decision steps", f"seed{s}: pooled usable outside-window steps"),
            "max_consecutive_in_window_steps": count(int(max(r["max_consecutive_in_window_steps"] for r in rows)), "decision steps", f"seed{s}: maximum in-window run length among its episodes"),
            "readiness_transitions_total": count(int(sum(r["readiness_transitions_count"] for r in rows)), "readiness transitions", f"seed{s}: adjacent-step readiness changes pooled over episodes"),
        }

    temporal: Dict[str, Any] = {
        "audit": "stage5_spatial_observability_temporal_inference_audit",
        "deliverable": "temporal_inference_analysis.json",
        "definitions": {
            "timestep_indexing": "step is 1-based within each 800-step episode; derived h index is 0-based",
            "first_entry": "first decision step at which target offset is in the five-cell window",
            "first_locally_observable_readiness": "first decision step at which target is in window AND target is usable; the first step at which target state A/M is present at all is identical to first_in_window_step because raw target A/M match exactly on all 895 in-window steps",
            "consecutive_observable_decisions": "maximal contiguous runs of decision steps with target in window; usable-observable runs additionally require usable target readiness",
            "readiness_transition": "adjacent decision steps h-1 -> h where pre-step usable label changes; transition is attributed to step h",
            "bracketed_in_window": "both h-1 and h have target in window; only then can an agent potentially see both sides of change",
            "missing_values": "undefined first steps/runs for episodes with no entry are null in per-episode rows and excluded from conditional denominators, never zero-filled",
            "sequence_inference_features": "only ordinary obs_input vectors at decision times <= current step; no target coordinates, target-state labels, target_usable labels, in_window/block indicators, distances to target, future observations, or checkpoint target information enter features",
            "leave_one_seed_out": "8 folds; each fold holds out one training seed (16 episodes, 12,800 steps), trains on the other 7 seeds (112 episodes, 89,600 steps), and predicts held-out steps; metrics aggregate out-of-fold predictions",
        },
        "episode_level_rows": episode_rows,
        "aggregate": {
            "episodes_total": count(128, "episodes", "all A_H1 deterministic evaluation episodes"),
            "episodes_ever_in_window": count(len(eps_with_inwin), "episodes", "episodes where target enters five-cell window at least once"),
            "episode_fraction_ever_in_window": ratio(len(eps_with_inwin), 128, "episodes", "fraction of episodes ever entering five-cell window"),
            "episodes_ever_usable_in_window": count(int(sum(r["n_usable_in_window_steps"] > 0 for r in episode_rows)), "episodes", "episodes with at least one usable in-window step"),
            "episode_fraction_ever_usable_in_window": ratio(int(sum(r["n_usable_in_window_steps"] > 0 for r in episode_rows)), 128, "episodes", "fraction of episodes with at least one usable in-window step"),
            "first_in_window_step_among_entering_episodes": summary_stats(first_entries, "episodes with an entry", "1-based first in-window step distribution; denominator is 10 episodes with any in-window step"),
            "first_usable_readiness_locally_observable_step_among_episodes": summary_stats(first_usable, "episodes with usable in-window observation", "1-based first locally observable usable-target step distribution; denominator is 7 episodes"),
            "usable_in_window_steps_pooled": count(int((usable & inwin).sum()), "usable in-window decision steps", "pooled usable decisions with target in window"),
            "usable_outside_window_steps_pooled": count(int((usable & ~inwin).sum()), "usable outside-window decision steps", "pooled usable decisions with target outside window"),
            "usable_observability_fraction_pooled": ratio(int((usable & inwin).sum()), int(usable.sum()), "usable decision steps", "fraction of usable decisions occurring while target is in window and its A/M state is locally observable"),
            "max_consecutive_in_window_steps_per_episode_all_128": summary_stats(per_ep_max_inwin, "episodes", "per-episode maximum consecutive in-window steps over all 128 episodes (zeros included)"),
            "max_consecutive_usable_in_window_steps_per_episode_all_128": summary_stats(per_ep_max_usable_inwin, "episodes", "per-episode maximum consecutive usable in-window steps over all 128 episodes (zeros included)"),
            "first_in_window_run_length_per_episode_entering": summary_stats([r["first_in_window_run_length_steps"] for r in episode_rows if r["ever_in_window"]], "episodes with an entry", "length of first in-window run for the 10 entering episodes"),
        },
        "exposure_duration": {
            "all_in_window_runs": agg_runs(all_inwin_runs, "all contiguous target-in-window runs pooled across episodes"),
            "usable_in_window_runs": agg_runs(all_usable_inwin_runs, "all contiguous usable-target-in-window runs pooled across episodes"),
            "episodes_with_in_window_run_length_ge_2": count(int(sum(r["max_consecutive_in_window_steps"] >= 2 for r in episode_rows)), "episodes", "episodes ever having at least two consecutive in-window decisions"),
            "episodes_with_usable_in_window_run_length_ge_2": count(int(sum(r["max_consecutive_usable_in_window_steps"] >= 2 for r in episode_rows)), "episodes", "episodes ever having at least two consecutive usable in-window decisions"),
            "exposure_sufficiency_assessment": {
                "episodes_with_in_window_readiness_transition_bracketed": count(len(eps_with_trans_inside), "episodes", "episodes where readiness changes between two consecutive steps both with target in window"),
                "episode_keys_with_bracketed_in_window_transition": eps_with_trans_inside,
                "in_window_readiness_transitions_bracketed": count(trans_bracketed, "readiness transitions", "adjacent readiness changes with both endpoints in window"),
                "outside_window_readiness_transitions": count(trans_out_at, "readiness transitions", "readiness changes where target is outside window at the new step"),
                "assessment": "Existing trajectories provide too few in-window readiness transitions to estimate detection latency or infer readiness before state change: 132/133 global transitions happen with target outside the window at the new step; 198/203 in-window runs are single-step; only 1 transition is bracketed by two in-window decisions. A sufficiently long exposure interval that spans a state change is therefore not demonstrated by the evidence.",
            },
        },
        "readiness_transition_metrics": {
            "all_readiness_transitions": count(total_trans, "readiness transitions", "all adjacent-step target usability changes pooled over 128 episodes"),
            "adjacent_step_opportunities": count(adjacent_pairs_total, "adjacent decision-step pairs", "sum over episodes of 799 adjacent transitions h-1 -> h"),
            "readiness_transition_rate": ratio(total_trans, adjacent_pairs_total, "adjacent decision-step pairs", "pooled probability per adjacent pair that readiness changes"),
            "transitions_target_in_window_at_new_step": count(trans_in_at, "readiness transitions", "readiness transitions where target is in window at step h"),
            "transitions_bracketed_both_in_window": count(trans_bracketed, "readiness transitions", "readiness transitions where both h-1 and h have target in window"),
            "transitions_target_outside_at_new_step": count(trans_out_at, "readiness transitions", "readiness transitions where target is outside window at step h"),
            "transitions_bracketed_both_outside": count(trans_out_bracketed, "readiness transitions", "readiness transitions where both h-1 and h have target outside window"),
            "fraction_transitions_with_new_step_in_window": ratio(trans_in_at, total_trans, "readiness transitions", "numerator transitions with target in window at new step; denominator all 133 transitions"),
            "fraction_transitions_bracketed_outside": ratio(trans_out_bracketed, trans_out_at, "readiness transitions with new step outside", "among transitions outside at new step, fraction with previous step also outside (completely unobserved change)"),
            "adjacent_pairs_both_outside": count(pairs_outside_both, "adjacent decision-step pairs", "adjacent step pairs with target outside window at both h-1 and h"),
            "outside_bracketed_transition_rate": ratio(trans_out_bracketed, pairs_outside_both, "outside-bracketed adjacent step pairs", "readiness transition probability per adjacent pair while target remains completely outside window"),
            "adjacent_pairs_both_in_window": count(pairs_inwin_both, "adjacent decision-step pairs", "adjacent step pairs with target in window at both h-1 and h"),
            "in_window_bracketed_transition_rate": ratio(trans_bracketed, pairs_inwin_both, "in-window-bracketed adjacent step pairs", "readiness transition probability per adjacent pair with target visible on both steps"),
        },
        "by_seed": by_seed,
        "sequence_inferability": {},
        "conclusions": {
            "temporal_inferability_established": False,
            "reasoning": "Readiness is a property of a distant target cell; when outside the five-cell window current observations contain no target cell. Existing A_H1 trajectories are H=1 and expose no observation history to the policy. Offline sequence models using only past/current ordinary observations are evaluated below with leave-seed-out folds and no target leakage; persistence after leaving the window is separately quantified.",
        },
    }

    # ---------------------------------------------------------------- sequence models
    obs3 = cols["obs"].reshape(128, HORIZON, 32)
    y_all = usable.astype(bool)
    out_mask = ~inwin

    def build_lags(L: int) -> np.ndarray:
        parts = []
        for l in range(L):
            if l == 0:
                sh = obs3
            else:
                sh = np.empty_like(obs3)
                sh[:, l:, :] = obs3[:, :-l, :]
                sh[:, :l, :] = obs3[:, :1, :]
            parts.append(sh.reshape(N, 32))
        return np.concatenate(parts, axis=1).astype(np.float32)

    feature_sets = {
        "current_obs_H1": {"L": 1, "description": "current 32-dim obs_input only (H=1, actual A_H1 observation)"},
        "history5_obs_H5": {"L": 5, "description": "current + 4 previous ordinary obs_input frames (160 dims), padding early steps with first frame of episode"},
        "history10_obs_H10": {"L": 10, "description": "current + 9 previous ordinary obs_input frames (320 dims), padding early steps with first frame of episode"},
    }
    X_cache = {k: build_lags(v["L"]) for k, v in feature_sets.items()}
    models_spec = [
        ("current_obs_H1_logreg", "current_obs_H1", "logreg", {"C": 1.0, "max_iter": 100, "solver": "lbfgs"}),
        ("current_obs_H1_hgb", "current_obs_H1", "hgb", {"max_iter": 50, "max_depth": 4, "max_leaf_nodes": 15, "max_bins": 64, "min_samples_leaf": 50, "l2_regularization": 1.0, "early_stopping": False}),
        ("history5_obs_H5_logreg", "history5_obs_H5", "logreg", {"C": 1.0, "max_iter": 100, "solver": "lbfgs"}),
        ("history5_obs_H5_hgb", "history5_obs_H5", "hgb", {"max_iter": 50, "max_depth": 4, "max_leaf_nodes": 15, "max_bins": 64, "min_samples_leaf": 50, "l2_regularization": 1.0, "early_stopping": False}),
        ("history10_obs_H10_logreg", "history10_obs_H10", "logreg", {"C": 1.0, "max_iter": 100, "solver": "lbfgs"}),
        ("history10_obs_H10_hgb", "history10_obs_H10", "hgb", {"max_iter": 50, "max_depth": 4, "max_leaf_nodes": 15, "max_bins": 64, "min_samples_leaf": 50, "l2_regularization": 1.0, "early_stopping": False}),
    ]

    oof_scores = {name: np.full(N, np.nan, dtype=np.float64) for name, *_ in models_spec}
    fold_rows: Dict[str, List[Dict[str, Any]]] = {name: [] for name, *_ in models_spec}
    for fold_seed in SEEDS:
        test_mask = seed == fold_seed
        train_mask = ~test_mask
        for name, fset, kind, params in models_spec:
            X = X_cache[fset]
            if kind == "logreg":
                sc = StandardScaler()
                Xtr = sc.fit_transform(X[train_mask]).astype(np.float32)
                Xte = sc.transform(X[test_mask]).astype(np.float32)
                clf = LogisticRegression(random_state=fold_seed, **params)
            else:
                Xtr = X[train_mask]
                Xte = X[test_mask]
                clf = HistGradientBoostingClassifier(random_state=fold_seed, **params)
            clf.fit(Xtr, y_all[train_mask].astype(int))
            prob = clf.predict_proba(Xte)[:, 1]
            oof_scores[name][test_mask] = prob
            # fold-specific out-of-window metrics
            sub_mask = test_mask.copy()
            sub_out = sub_mask & out_mask
            y_true = y_all[sub_out]
            s = prob[out_mask[test_mask]]
            # fold compact metrics
            fold_rows[name].append({
                "held_out_seed": int(fold_seed),
                "evaluated_out_of_window_steps": int(y_true.size),
                "positive_usable_out_of_window_steps": int(y_true.sum()),
                "accuracy_at_0_5": float(np.mean((s >= 0.5) == y_true)) if y_true.size else None,
                "auroc_out_of_window": float(roc_auc_score(y_true, s)) if (y_true.any() and (~y_true).any()) else None,
                "average_precision_out_of_window": float(average_precision_score(y_true, s)) if y_true.any() else None,
            })
            print(f"fold seed {fold_seed} {name} done", flush=True)

    # Aggregate OOF metrics per model and evaluation subset
    seq_models = {}
    for name, fset, kind, params in models_spec:
        scores = oof_scores[name]
        assert np.all(np.isfinite(scores))
        model_obj = {
            "model": name,
            "feature_set": fset,
            "feature_description": feature_sets[fset]["description"],
            "algorithm": kind,
            "hyperparameters": params,
            "feature_columns": int(X_cache[fset].shape[1]),
            "feature_source": "ordinary obs_input[(h-l) mod episode start padding] only; no target, readiness, geometry, or future fields",
            "fold_results_out_of_window": fold_rows[name],
            "fold_auroc_out_of_window_stats": summary_stats([x["auroc_out_of_window"] for x in fold_rows[name]], "seeds", f"{name}: across-fold held-out out-of-window AUROC"),
            "evaluation_out_of_window_primary": classification_metrics(y_all[out_mask], scores[out_mask], "out-of-window decision steps", f"{name}: held-out predictions on steps where target is outside five-cell window"),
            "evaluation_in_window_diagnostic": classification_metrics(y_all[inwin], scores[inwin], "in-window decision steps", f"{name}: held-out predictions on steps where target is in five-cell window"),
            "evaluation_all_steps_diagnostic": classification_metrics(y_all, scores, "decision steps", f"{name}: held-out predictions on all steps"),
        }
        seq_models[name] = model_obj

    # Baseline majority predictor (all usable) on out-of-window steps.
    y_out = y_all[out_mask]
    maj_scores = np.ones(y_out.size, dtype=np.float64)
    majority = classification_metrics(y_out, maj_scores, "out-of-window decision steps", "constant majority predictor all usable (baseline; prevalence approximation only)")

    # Last-observed-target-state persistence diagnostic.
    # Uses offline target identity to choose the target block only when target
    # was previously inside the window; it is NOT agent-available without target
    # knowledge, and is reported as an upper-bound stale-memory diagnostic.
    persist_pred = np.full(N, np.nan, dtype=np.float64)
    persist_mask = np.zeros(N, dtype=bool)
    persist_exact_stale = np.full(N, np.nan, dtype=np.float64)
    for i in range(128):
        last_state = None
        last_step = None
        for h in range(HORIZON):
            idx = i * HORIZON + h
            if inwin[idx]:
                # observed target readiness exactly equals pre_usable at this step
                last_state = float(usable[idx])
                last_step = h
            elif last_state is not None:
                persist_mask[idx] = True
                persist_pred[idx] = last_state
    persist_y = usable[persist_mask]
    persist_s = persist_pred[persist_mask]
    persistence_metrics = classification_metrics(persist_y, persist_s, "outside-window decision steps with prior in-window observation", "persistence of last observed target readiness (offline target-identity-selected block; stale-memory upper bound)")
    stale_mismatches = int(np.sum((persist_s >= 0.5) != persist_y))
    persistence = {
        "definition": "For steps currently outside the window that occur after at least one earlier in-window step, predict current readiness by the last observed target readiness; no observation before first entry is imputed and those steps are excluded (null/missing). Selecting the target block offline uses target identity and is not directly agent-available; this is a diagnostic upper bound for stale target-state memory, not a deployable agent input.",
        "steps_with_prior_in_window_observation_then_outside": count(int(persist_mask.sum()), "outside-window decision steps", "outside-window steps with at least one prior in-window observation"),
        "steps_without_prior_observation_or_currently_in_window": count(int((~persist_mask).sum()), "decision steps", "all other steps where persistence is undefined or not applicable; kept missing, not zero-filled"),
        "metrics": persistence_metrics,
        "stale_state_mismatches_after_last_observation": count(stale_mismatches, "decision steps", "tracked outside-window steps where actual readiness differs from last observed readiness"),
        "stale_state_mismatch_rate": ratio(stale_mismatches, int(persist_mask.sum()), "decision steps", "fraction of tracked outside-window steps whose readiness changed after last observation"),
        "by_seed": {
            str(s): {
                "tracked_steps": count(int(np.sum(persist_mask & (seed == s))), "decision steps", f"seed{s}: tracked outside steps with prior observation"),
                "mismatches": count(int(np.sum(((persist_s >= 0.5) != persist_y) & (seed[persist_mask] == s))), "decision steps", f"seed{s}: stale-state mismatches"),
                "mismatch_rate": ratio(int(np.sum(((persist_s >= 0.5) != persist_y) & (seed[persist_mask] == s))), int(np.sum(persist_mask & (seed == s))), "decision steps", f"seed{s}: stale mismatch fraction"),
            } for s in SEEDS
        },
    }

    def compact_eval(mask: np.ndarray, scores: np.ndarray, unit: str,
                     description: str) -> Dict[str, Any]:
        y = usable[mask]
        s = scores[mask]
        n = int(y.size)
        npos = int(y.sum())
        pred = s >= 0.5
        tp = int(np.sum(pred & y)); fp = int(np.sum(pred & ~y))
        tn = int(np.sum(~pred & ~y)); fn = int(np.sum(~pred & y))
        tpr = tp / (tp + fn) if (tp + fn) else None
        tnr = tn / (tn + fp) if (tn + fp) else None
        fpr = fp / (fp + tn) if (fp + tn) else None
        auroc = float(roc_auc_score(y, s)) if (npos and npos < n) else None
        ap = float(average_precision_score(y, s)) if npos else None
        return {
            "description": description,
            "n_steps": count(n, unit, "evaluated steps"),
            "positive_usable_steps": count(npos, unit, "positive usable target steps"),
            "positive_prevalence": ratio(npos, n, unit, "positive usable fraction in evaluated subset"),
            "auroc": {
                "value": auroc, "numerator": "rank-based concordant positive-negative pairs",
                "denominator": int(npos * (n - npos)), "unit": unit,
                "definition": "ROC AUC on held-out out-of-fold predictions; null if subset has one class",
                "numerator_definition": "concordant pairs (ties 0.5)", "denominator_definition": "n_pos * n_neg pairs",
            },
            "average_precision": {
                "value": ap, "numerator": "average precision step-wise precision", "denominator": npos,
                "unit": unit, "definition": "average precision; baseline equals positive prevalence",
                "numerator_definition": "precision weighted by recall steps", "denominator_definition": "positive steps",
            },
            "balanced_accuracy_at_0_5": {
                "value": (None if (tpr is None or tnr is None) else 0.5 * (tpr + tnr)),
                "numerator": "0.5*(TP/(TP+FN)+TN/(TN+FP))", "denominator": "2 class-wise rates",
                "unit": unit, "definition": "balanced accuracy at threshold 0.5",
                "numerator_definition": "sum of class-wise true rates", "denominator_definition": "two classes",
            },
            "accuracy_at_0_5": ratio(tp + tn, n, unit, "fraction correct at threshold 0.5"),
            "sensitivity_at_0_5": ratio(tp, tp + fn, unit, "TP/(TP+FN) at threshold 0.5"),
            "false_positive_rate_at_0_5": ratio(fp, fp + tn, unit, "FP/(FP+TN) at threshold 0.5"),
            "confusion_at_0_5": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        }

    # Step/phase diagnostics explaining the high overall out-of-window model score.
    step_arr = cols["step"]
    by_step = usable.reshape(128, HORIZON).mean(axis=0)
    sample_steps = [1, 20, 60, 84, 85, 86, 90, 100, 200, 800]
    universal_unusable_steps = int(np.sum(by_step == 0.0))
    # Because the first 85 steps are universally unusable, this equals the initial phase length.
    initial_phase_len = universal_unusable_steps
    unusable_mask = ~usable
    warmup_unusable = int(np.sum(unusable_mask & (step_arr <= initial_phase_len)))
    phase_diag: Dict[str, Any] = {
        "purpose": "Diagnostic decomposition of label phase structure and of what the out-of-window sequence models score high on. Step index is used here only for offline diagnostics and is NOT an agent input in any model.",
        "usable_fraction_by_step": {
            str(k): ratio(int(np.sum(usable.reshape(128, HORIZON)[:, k - 1])), 128, "episodes",
                          f"fraction of 128 episodes whose pre-step target is usable at decision step {k}")
            for k in sample_steps
        },
        "initial_universally_unusable_phase_steps": count(universal_unusable_steps, "decision steps", "leading steps where all 128 episodes have unusable target; equals number of leading steps with usable fraction zero"),
        "unusable_decisions_in_initial_universally_unusable_phase": ratio(warmup_unusable, int(unusable_mask.sum()), "unusable decision steps", "fraction of all unusable decisions concentrated in the initial universally unusable warm-up phase"),
        "unusable_decisions_after_initial_phase": count(int(unusable_mask.sum()) - warmup_unusable, "unusable decision steps", "unusable decisions occurring after the initial universally unusable phase"),
        "episodes_with_transition_count_histogram": {str(k): int(v) for k, v in sorted(Counter(r["readiness_transitions_count"] for r in episode_rows).items())},
        "first_readiness_transition_step_across_episodes": summary_stats(
            [min(r["readiness_transition_steps_1based"]) for r in episode_rows if r["readiness_transition_steps_1based"]],
            "episodes", "per-episode first 1-based readiness transition step (all 128 episodes have at least one transition)"
        ),
        "step_index_reference_ceiling_not_agent_input": None,
        "phase_subset_model_evaluations": {},
    }
    # Step-only reference threshold diagnostic.
    best_thr = None
    for thr in range(0, HORIZON + 1):
        pred = step_arr > thr
        tp = int(np.sum(pred & usable)); fp = int(np.sum(pred & ~usable))
        tn = int(np.sum(~pred & ~usable)); fn = int(np.sum(~pred & usable))
        tpr = tp / (tp + fn) if (tp + fn) else 0.0
        tnr = tn / (tn + fp) if (tn + fp) else 0.0
        bal = 0.5 * (tpr + tnr)
        if best_thr is None or bal > best_thr[0]:
            best_thr = (bal, thr, (tp + tn) / N, tpr, 1 - tnr)
    bal, thr, acc, tpr, fpr = best_thr
    phase_diag["step_index_reference_ceiling_not_agent_input"] = {
        "best_threshold_rule": f"predict usable iff decision step > {thr}",
        "balanced_accuracy": {
            "value": float(bal), "numerator": "0.5*(TPR+TNR) at best step threshold",
            "denominator": "2 class-wise rates", "unit": "decision steps",
            "definition": "reference ceiling using explicit step index (NOT available to the current H=1 policy observation and NOT used in any model feature)",
            "numerator_definition": "sum of class-wise true rates", "denominator_definition": "two classes",
        },
        "accuracy": {"value": float(acc), "numerator": "correct step-only predictions", "denominator": N,
                     "unit": "decision steps", "definition": "accuracy of step-only rule; NOT an agent result",
                     "numerator_definition": "correct predictions", "denominator_definition": "all 102,400 steps"},
        "sensitivity": {"value": float(tpr), "numerator": "TP", "denominator": int(usable.sum()), "unit": "usable decision steps",
                        "definition": "TPR of step-only rule", "numerator_definition": "usable predicted usable", "denominator_definition": "all usable steps"},
        "false_positive_rate": {"value": float(fpr), "numerator": "FP", "denominator": int(unusable_mask.sum()), "unit": "unusable decision steps",
                                "definition": "FPR of step-only rule", "numerator_definition": "unusable predicted usable", "denominator_definition": "all unusable steps"},
    }
    subset_defs = {
        "out_of_window_steps_86_to_100": out_mask & (step_arr >= 86) & (step_arr <= 100),
        "out_of_window_steps_101_to_800": out_mask & (step_arr >= 101),
        "out_of_window_steps_400_to_800": out_mask & (step_arr >= 400),
    }
    for mname, mobj in seq_models.items():
        phase_diag["phase_subset_model_evaluations"][mname] = {
            subname: compact_eval(mask, oof_scores[mname], "out-of-window decision steps", f"{mname}: {subname}")
            for subname, mask in subset_defs.items()
        }

    # Feature-group ablation and leave-one-config-out diagnostics (still ordinary obs only).
    def run_oof_hgb(X: np.ndarray, split_col: np.ndarray, split_values: List[int]) -> np.ndarray:
        scores = np.full(N, np.nan, dtype=np.float64)
        for val in split_values:
            test_mask = split_col == val
            train_mask = ~test_mask
            clf = HistGradientBoostingClassifier(
                max_iter=50, max_depth=4, max_leaf_nodes=15, max_bins=64,
                min_samples_leaf=50, l2_regularization=1.0, early_stopping=False,
                random_state=int(val),
            )
            clf.fit(X[train_mask], usable[train_mask].astype(int))
            scores[test_mask] = clf.predict_proba(X[test_mask])[:, 1]
        return scores

    ablation = {}
    for aname, Xab in [
        ("current_obs_local_30_fields_excluding_position", cols["obs"][:, :30]),
        ("current_obs_position_2_entries_only", cols["obs"][:, 30:32]),
    ]:
        sc = run_oof_hgb(Xab, seed, SEEDS)
        ablation[aname] = compact_eval(out_mask, sc, "out-of-window decision steps",
                                       f"leave-one-seed-out HGB diagnostic using {aname} only; ordinary obs subset, no target leakage")
    config_oof = run_oof_hgb(cols["obs"], cols["config_idx"], list(range(1, 9)))
    ablation["leave_one_config_out_current_obs_HGB_diagnostic"] = {
        "out_of_window": compact_eval(out_mask, config_oof, "out-of-window decision steps",
                                      "leave-one-config-out HGB using current 32-dim obs only; stricter new-config generalization diagnostic; no target leakage"),
        "fold_note": "8 folds, each held-out config all seeds/distances (16 episodes, 12,800 steps); target phase schedule is shared across configs in this evaluation protocol",
    }
    history_gain = {
        "H5_minus_H1_HGB_out_of_window_auroc_difference": {
            "value": float(seq_models["history5_obs_H5_hgb"]["evaluation_out_of_window_primary"]["auroc"]["value"] - seq_models["current_obs_H1_hgb"]["evaluation_out_of_window_primary"]["auroc"]["value"]),
            "numerator": "H5 HGB out-of-window AUROC minus H1 HGB out-of-window AUROC",
            "denominator": "single difference contrast", "unit": "AUROC difference",
            "definition": "quantifies added predictive discrimination from 4 extra observation lags",
            "numerator_definition": "difference of two AUROC values", "denominator_definition": "one contrast",
        },
        "H10_minus_H1_HGB_out_of_window_auroc_difference": {
            "value": float(seq_models["history10_obs_H10_hgb"]["evaluation_out_of_window_primary"]["auroc"]["value"] - seq_models["current_obs_H1_hgb"]["evaluation_out_of_window_primary"]["auroc"]["value"]),
            "numerator": "H10 HGB out-of-window AUROC minus H1 HGB out-of-window AUROC",
            "denominator": "single difference contrast", "unit": "AUROC difference",
            "definition": "quantifies added predictive discrimination from 9 extra observation lags",
            "numerator_definition": "difference of two AUROC values", "denominator_definition": "one contrast",
        },
        "H5_minus_H1_HGB_out_of_window_balanced_accuracy_difference": {
            "value": float(seq_models["history5_obs_H5_hgb"]["evaluation_out_of_window_primary"]["balanced_accuracy"]["value"] - seq_models["current_obs_H1_hgb"]["evaluation_out_of_window_primary"]["balanced_accuracy"]["value"]),
            "numerator": "H5 HGB out-of-window balanced accuracy minus H1 HGB out-of-window balanced accuracy",
            "denominator": "single difference contrast", "unit": "balanced accuracy difference",
            "definition": "added balanced-accuracy gain from 4 extra lags at threshold 0.5",
            "numerator_definition": "difference of two balanced accuracy values", "denominator_definition": "one contrast",
        },
        "interpretation": "History lags 5/10 add negligible discrimination over current obs H=1 (about +0.007/+0.002 AUROC, +0.007/+0.006 balanced accuracy). The statistical signal is overwhelmingly contemporaneous/local phase structure, not evidence that temporal sequences resolve hidden target-state transitions.",
    }

    temporal["sequence_inferability"] = {
        "protocol": {
            "folds": "leave-one-training-seed-out (8 folds)",
            "train_steps_per_fold": 112 * HORIZON,
            "test_steps_per_fold": 16 * HORIZON,
            "aggregation": "out-of-fold predictions concatenated to 102,400 steps; primary evaluation restricted to 101,505 steps where target is outside five-cell window",
            "no_leakage_statement": "Feature builder receives only obs_input values at steps <= h from the same episode. It never receives target coordinates, target_A/M/D/B/S/resource, target_usable/pre_usable, in_window, block, distance-to-target, episode/config identifiers, future obs, or checkpoint outputs. Labels are used only for supervised training in the seven training seeds and for held-out scoring.",
            "caveat": "A_H1 has history length H=1, so history features H=5/H=10 are offline counterfactual sequence-inference tests, not observations available to the frozen A_H1 policy.",
        },
        "majority_constant_baseline_out_of_window": majority,
        "models": seq_models,
        "persistence_last_observed_target_state_diagnostic": persistence,
        "phase_and_signal_diagnostics": phase_diag,
        "diagnostic_feature_group_ablation": ablation,
        "history_increment_over_current_H1": history_gain,
        "summary_comparison": {
            "out_of_window_positive_prevalence": ratio(int(y_out.sum()), int(y_out.size), "out-of-window decision steps", "positive usable prevalence among outside-window steps"),
            "best_model_by_out_of_window_auroc": max(seq_models.items(), key=lambda kv: (kv[1]["evaluation_out_of_window_primary"]["auroc"]["value"] or -1))[0],
            "best_out_of_window_auroc_value": max((m["evaluation_out_of_window_primary"]["auroc"]["value"] or -1) for m in seq_models.values()),
            "persistence_out_of_window_accuracy": persistence_metrics["accuracy"]["value"],
            "persistence_stale_mismatch_rate_on_tracked_steps": persistence["stale_state_mismatch_rate"]["value"],
            "history_added_discrimination_summary": history_gain,
            "interpretation_rule": "Temporal inferability requires ordinary past/current observations to discriminate target readiness outside the window in a target-specific and temporally reliable way, without target leakage or oracle target identity. Here models show substantial overall out-of-window AUROC (~0.92) but this is dominated by the shared initial warm-up phase (all 128 episodes unusable steps 1-85, then ~89%+ usable) and is detectable from current local observations alone (H=1 AUROC 0.920 vs H=5 0.927; H=10 0.922). Feature ablation shows both local fields and position carry phase-correlated signal. Added temporal history yields negligible discrimination gain, later-step subset discrimination is much weaker/noisy (rare late readiness changes), only 1/133 readiness transitions is bracketed by two in-window observations, and stale persistence after leaving window misclassifies 38.9% of tracked steps. Therefore the models do not establish reliable target-specific temporal inference or detection of unobserved readiness transitions; the strong overall score is a phase/clock proxy, not a substitute for target-cell observation. Temporal inferability of target-specific readiness changes is not established from existing trajectories.",
            "primary_conclusion": "TEMPORAL_INFERENCE_NOT_ESTABLISHED_FOR_TARGET_SPECIFIC_CHANGES; sequence history adds ~0.007 AUROC over H=1; 132/133 transitions occur with target outside window and only 1 is bracketed in-window; no evidence temporal history resolves out-of-window target identity/state.",
        },
    }

    with open(AUDIT / "temporal_inference_analysis.json", "w") as f:
        json.dump(temporal, f, indent=2)
    print("wrote temporal_inference_analysis.json")
    for name, m in seq_models.items():
        p = m["evaluation_out_of_window_primary"]
        print(name, "AUROC", p["auroc"]["value"], "AP", p["average_precision"]["value"],
              "bal_acc", p["balanced_accuracy"]["value"], "TPR", p["sensitivity_recall_tpr_at_0_5"]["value"],
              "FPR", p["false_positive_rate_at_0_5"]["value"])
    print("persistence acc", persistence_metrics["accuracy"]["value"], "balanced", persistence_metrics["balanced_accuracy"]["value"], "mismatch rate", persistence["stale_state_mismatch_rate"]["value"])
    print("first entries", len(first_entries), "first usable observable", len(first_usable), "transitions", total_trans, trans_in_at, trans_bracketed, trans_out_at)


if __name__ == "__main__":
    main()
