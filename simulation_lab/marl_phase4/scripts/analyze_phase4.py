#!/usr/bin/env python3
"""Phase 4 analysis: paired seed-level inference, controls, decoding, retention/spatial curves.

Reads frozen held-out evaluation outputs; produces results/analysis_summary.json. Uses
training-cohort-only probe fitting (no held-out labels used to fit decoders or select models).
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats

from phase4_core import (
    EVALUATION_CONDITIONS, FULL_DIM, ORDINARY_DIM, ORDINARY_FEATURES, PHASE_ROOT,
    SUBSTRATE_DIM, SUBSTRATE_FEATURES, TASK_C_DELTAS, TASKS, TRAINING_CONDITIONS,
    JavaBridge, sha256_file,
)

TASK_INDEX = {t: i for i, t in enumerate(TASKS)}
LABELS = [
    "A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION",
    "B_SHARED@C_CLEARED", "B_SHARED@C_SHUFFLED", "B_SHARED@C_IRRELEVANT",
    "B_SHARED@C_DELAYED", "B_SHARED@C_WRONG", "B_SHARED@C_ABLATION",
]


def load_seed_files(task: str, label: str, mode: str, eval_dir: Path,
                    train_seeds: Sequence[int]) -> Dict[int, Dict[str, Any]]:
    out = {}
    for s in train_seeds:
        p = eval_dir / task / f"{label}__{mode}__seed{s}.json"
        if not p.is_file():
            raise FileNotFoundError(p)
        out[int(s)] = json.loads(p.read_text(encoding="utf-8"))
    return out


def seed_metric(data: Dict[int, Dict[str, Any]], key: str) -> np.ndarray:
    return np.asarray([float(data[s]["summary"][key]) for s in sorted(data)], dtype=np.float64)


def paired_contrast(base: Dict[int, Dict[str, Any]], ctrl: Dict[int, Dict[str, Any]],
                    metric: str) -> Dict[str, Any]:
    b = seed_metric(base, metric)
    c = seed_metric(ctrl, metric)
    d = b - c
    n = len(d)
    mean = float(np.mean(d))
    sd = float(np.std(d, ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 0 else 0.0
    degenerate = n > 1 and sd <= 1e-12
    if n > 1 and not degenerate:
        tcrit = float(stats.t.ppf(0.975, n - 1))
        tstat, pval = stats.ttest_rel(b, c)
        ci = [mean - tcrit * se, mean + tcrit * se]
        tstat = float(tstat)
        pval = float(pval)
    else:
        ci = [mean, mean]
        tstat, pval = 0.0, None
    dz = mean / sd if (not degenerate and sd > 0) else None
    return {
        "metric": metric, "n_seeds": n, "base_mean": float(np.mean(b)), "ctrl_mean": float(np.mean(c)),
        "paired_mean_diff": mean, "diff_sd": sd, "ci95": ci, "cohens_dz": dz,
        "degenerate_zero_variance": degenerate,
        "t_stat": tstat, "p_value_two_sided": pval,
        "positive_ci_lower": bool(ci[0] > 0.0),
        "per_seed_base": [float(x) for x in b], "per_seed_ctrl": [float(x) for x in c],
        "per_seed_diff": [float(x) for x in d],
    }


def scenario_paired_contrast(base: Dict[int, Dict[str, Any]], ctrl: Dict[int, Dict[str, Any]],
                             metric: str = "mean_reward") -> Dict[str, Any]:
    """Descriptive scenario-paired difference using primary seed 4101 (matched scenario seeds)."""
    s = sorted(base.keys())[0]
    br = base[s]["records"]
    cr = ctrl[s]["records"]

    def val(r: Dict[str, Any], m: str) -> float:
        if m == "mean_collective_reward":
            return float(r.get("collective_reward", r.get("reward", 0.0)))
        if m == "collective_success_rate":
            return float(bool(r.get("joint_success", False)))
        return float(r[m])

    bm = np.asarray([val(r, metric) for r in br])
    cm = np.asarray([val(r, metric) for r in cr])
    d = bm - cm
    se = float(np.std(d, ddof=1) / math.sqrt(len(d))) if len(d) > 1 else 0.0
    return {
        "seed": s, "n_scenarios": len(d), "mean_diff": float(np.mean(d)),
        "ci95_normal": [float(np.mean(d) - 1.96 * se), float(np.mean(d) + 1.96 * se)],
        "note": "evaluation-set precision only; not training-seed uncertainty",
    }


def holm_adjust(pvals: List[Optional[float]]) -> List[Optional[float]]:
    valid = [(p, i) for i, p in enumerate(pvals) if p is not None]
    adj: List[Optional[float]] = [None] * len(pvals)
    m = len(valid)
    order = sorted(range(m), key=lambda k: valid[k][0])
    prev = 0.0
    for rank, idx in enumerate(order):
        p, orig = valid[idx]
        val = min(1.0, (m - rank) * p)
        val = max(prev, val)
        prev = val
        adj[orig] = val
    return adj


def collect_probe_data(bridge: JavaBridge, cfg: Dict[str, Any], n: int = 200) -> Dict[str, Any]:
    """Collect training-cohort (non-heldout, non-training) Java observations for probe fitting."""
    base = int(cfg["train_scenario_base"])
    probe_train: Dict[str, List[Dict[str, Any]]] = {t: [] for t in TASKS}
    probe_held: Dict[str, List[Dict[str, Any]]] = {t: [] for t in TASKS}
    ckpt_dir = PHASE_ROOT / "results" / "checkpoints"
    from phase4_core import load_model_doc
    from eval_phase4 import select, load_models_for
    for task in TASKS:
        # training cohort probe seeds: disjoint from calibration(0..31) and actual training
        seeds = [base + TASK_INDEX[task] * 100000 + 1000 + i for i in range(n)]
        override = None
        docs = load_models_for(task, "B_SHARED", int(cfg["model_selection"]["deployment_primary_seed"]),
                               ckpt_dir)
        for cohort, seed_list, bucket in [("probe_train", seeds, probe_train)]:
            batch = 64
            for st in range(0, len(seed_list), batch):
                bs = seed_list[st:st + batch]
                results = bridge.reset_batch(task, "B_SHARED", bs, override)
                active = [True] * len(bs)
                max_steps = 7 if task == "C" else (2 if task == "D" else 1)
                for step_idx in range(max_steps):
                    idxs = [i for i in range(len(bs)) if active[i]]
                    if not idxs:
                        break
                    acts = []
                    for i in idxs:
                        info = results[i].get("info", {})
                        obs = results[i]["obs"]
                        hid = info.get("hidden_bit")
                        if hid is not None and len(obs) >= FULL_DIM:
                            # Task B task-relevant latent state is "hazard at receiver"
                            # (hidden_bit == receiver_site), not the raw hidden bit alone.
                            lab = int(bool(hid == info.get("receiver_site"))) if task == "B" else int(hid)
                            row = {
                                "obs": [float(x) for x in obs],
                                "substrate": [float(x) for x in obs[ORDINARY_DIM:ORDINARY_DIM + SUBSTRATE_DIM]],
                                "label": lab,
                                "phase": int(results[i].get("phase", 0)),
                                "retention_delta": info.get("retention_delta"),
                                "distance": info.get("distance"),
                            }
                            bucket[task].append(row)
                        rdocs, roles = (([docs["A1"], docs["A2"]], ["A1", "A2"]) if task == "D"
                                        else ([docs["B"]], ["B"]))
                        pidx = 1 if task == "D" and int(results[i].get("phase", 0)) == 1 else 0
                        a, _ = select(rdocs[pidx], obs, None)
                        acts.append(a)
                    sr = bridge.step_batch(acts, "B_SHARED", task)
                    for j, i in enumerate(idxs):
                        if sr[j].get("done"):
                            active[i] = False
                        else:
                            results[i] = sr[j]
        print(f"[probe] collected {len(probe_train[task])} probe-train rows for {task}", flush=True)

    # Heldout probe observations come from the stored primary-seed B_SHARED greedy eval records.
    eval_dir = PHASE_ROOT / "results" / "eval"
    primary = int(cfg["model_selection"]["deployment_primary_seed"])
    held_rows: Dict[str, List[Dict[str, Any]]] = {t: [] for t in TASKS}
    for task in TASKS:
        p = eval_dir / task / f"B_SHARED__greedy__seed{primary}.json"
        data = json.loads(p.read_text(encoding="utf-8"))
        for rec in data["records"]:
            for i, obs in enumerate(rec["observations"]):
                tel = rec["telemetry"][i]
                if len(obs) < FULL_DIM:
                    continue
                lab = (int(bool(tel["hidden_bit"] == tel["receiver_site"]))
                       if task == "B" else int(tel["hidden_bit"]))
                held_rows[task].append({
                    "obs": obs,
                    "substrate": obs[ORDINARY_DIM:ORDINARY_DIM + SUBSTRATE_DIM],
                    "label": lab,
                    "phase": rec["phases"][i],
                    "retention_delta": tel.get("retention_delta"),
                    "distance": tel.get("distance"),
                    "condition": "B_SHARED",
                })
    return {"probe_train": probe_train, "probe_heldout": held_rows}


def fit_ridge_probe(X: np.ndarray, y: np.ndarray, lam: float = 1e-3) -> np.ndarray:
    A = np.concatenate([X, np.ones((X.shape[0], 1))], axis=1)
    reg = lam * np.eye(A.shape[1])
    reg[-1, -1] = 0.0
    return np.linalg.solve(A.T @ A + reg, A.T @ y)


def predict_probe(w: np.ndarray, X: np.ndarray) -> np.ndarray:
    A = np.concatenate([X, np.ones((X.shape[0], 1))], axis=1)
    return (A @ w >= 0.5).astype(np.int64)


def probe_metrics(train_rows: List[Dict[str, Any]], eval_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not train_rows or not eval_rows:
        return {"error": "insufficient probe rows"}
    Xtr = np.asarray([r["substrate"] for r in train_rows], dtype=np.float64)
    ytr = np.asarray([r["label"] for r in train_rows], dtype=np.int64)
    w = fit_ridge_probe(Xtr, ytr)
    out: Dict[str, Any] = {}
    subsets: List[Tuple[str, List[Dict[str, Any]]]] = [("overall", eval_rows)]
    phases = sorted(set(r.get("phase") for r in eval_rows))
    if len(phases) > 1:
        for ph in phases:
            subsets.append((f"phase_{ph}", [r for r in eval_rows if r.get("phase") == ph]))
    deltas = sorted(set(r.get("retention_delta") for r in eval_rows if r.get("retention_delta") is not None))
    if deltas:
        for d in deltas:
            subsets.append((f"delta_{d}", [r for r in eval_rows if r.get("retention_delta") == d]))
    dists = sorted(set(r.get("distance") for r in eval_rows if r.get("distance") is not None))
    if dists:
        for d in dists:
            subsets.append((f"distance_{d}", [r for r in eval_rows if r.get("distance") == d]))
    for name, rows in subsets:
        if not rows:
            continue
        X = np.asarray([r["substrate"] for r in rows], dtype=np.float64)
        y = np.asarray([r["label"] for r in rows], dtype=np.int64)
        yhat = predict_probe(w, X)
        acc = float(np.mean(yhat == y))
        pos = y == 1
        neg = ~pos
        tpr = float(np.mean(yhat[pos] == 1)) if pos.any() else None
        tnr = float(np.mean(yhat[neg] == 0)) if neg.any() else None
        bal = float(np.nanmean([tpr if tpr is not None else np.nan,
                                tnr if tnr is not None else np.nan]))
        majority = float(max(np.mean(y), 1 - np.mean(y)))
        pbin = float(stats.binomtest(int(np.sum(yhat == y)), len(y), 0.5, alternative="greater").pvalue)
        out[name] = {
            "n": int(len(y)), "accuracy": acc, "balanced_accuracy": bal,
            "majority_baseline": majority, "tpr": tpr, "tnr": tnr,
            "p_binom_gt_0.5": pbin,
        }
    out["model"] = {"weights": [float(x) for x in w],
                    "feature_names": SUBSTRATE_FEATURES + ["bias"],
                    "note": "ridge regression on substrate-only slice; fit on non-heldout probe cohort"}
    return out


def feature_audit(task: str, data: Dict[int, Dict[str, Any]], condition_label: str) -> Dict[str, Any]:
    """Audit raw observation feature distribution on held-out scenarios for primary seed."""
    s = sorted(data.keys())[0]
    rows = []
    for rec in data[s]["records"]:
        for obs in rec["observations"]:
            rows.append(obs)
    arr = np.asarray(rows, dtype=np.float64)
    names = (ORDINARY_FEATURES if arr.shape[1] == ORDINARY_DIM
             else ORDINARY_FEATURES + SUBSTRATE_FEATURES)
    out = {}
    for j, name in enumerate(names):
        col = arr[:, j]
        out[name] = {
            "mean": float(col.mean()), "std": float(col.std()),
            "min": float(col.min()), "max": float(col.max()),
            "nonzero_fraction": float(np.mean(col != 0)),
            "at_minus1_or_plus1_fraction": float(np.mean((col <= -1.0) | (col >= 1.0))),
        }
    return {"n_rows": int(arr.shape[0]), "dims": int(arr.shape[1]), "features": out}


def action_behavior_change(base: Dict[int, Dict[str, Any]], ctrl: Dict[int, Dict[str, Any]]) -> Dict[str, Any]:
    """Matched-scenario greedy action change rate and TV distance (primary seed)."""
    s = sorted(base.keys())[0]
    br = {r["seed"]: r for r in base[s]["records"]}
    cr = {r["seed"]: r for r in ctrl[s]["records"]}
    n = 0
    changed = 0
    tvs = []
    base_actions = []
    ctrl_actions = []
    for k in sorted(set(br) & set(cr)):
        ba = br[k]["actions"]
        ca = cr[k]["actions"]
        if len(ba) != len(ca):
            continue
        for a, b in zip(ba, ca):
            n += 1
            changed += int(a != b)
            base_actions.append(a)
            ctrl_actions.append(b)
        if ba:
            pa = np.bincount(ba, minlength=3) / len(ba)
            pc = np.bincount(ca, minlength=3) / len(ca)
            tvs.append(0.5 * float(np.sum(np.abs(pa - pc))))
    return {
        "decisions_compared": n, "action_change_rate": changed / n if n else 0.0,
        "mean_tv_distance_per_scenario": float(np.mean(tvs)) if tvs else 0.0,
        "base_action_mean_rate": float(np.mean(base_actions)) if base_actions else None,
        "ctrl_action_mean_rate": float(np.mean(ctrl_actions)) if ctrl_actions else None,
    }


def main() -> None:
    cfg_path = PHASE_ROOT / "configs" / "phase4_protocol_frozen.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    eval_dir = PHASE_ROOT / "results" / "eval"
    out_path = PHASE_ROOT / "results" / "analysis_summary.json"
    train_seeds = [int(s) for s in cfg["train_seeds"]]
    primary_seed = int(cfg["model_selection"]["deployment_primary_seed"])
    modes = ["greedy", "stochastic"]
    loaded: Dict[str, Dict[str, Dict[str, Dict[int, Dict[str, Any]]]]] = {}
    for task in TASKS:
        loaded[task] = {}
        for mode in modes:
            loaded[task][mode] = {}
            seed_list = train_seeds if mode == "greedy" else [primary_seed]
            for label in LABELS:
                if not (eval_dir / task / f"{label}__{mode}__seed{seed_list[0]}.json").is_file():
                    continue
                loaded[task][mode][label] = load_seed_files(task, label, mode, eval_dir, seed_list)

    summary: Dict[str, Any] = {
        "config_hash": sha256_file(cfg_path),
        "thresholds": cfg["thresholds"],
        "tasks": {},
    }
    contrast_specs = {
        "A": ["A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION", "B_SHARED@C_CLEARED",
              "B_SHARED@C_SHUFFLED", "B_SHARED@C_IRRELEVANT", "B_SHARED@C_DELAYED",
              "B_SHARED@C_WRONG", "B_SHARED@C_ABLATION"],
        "B": ["A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION", "B_SHARED@C_CLEARED",
              "B_SHARED@C_SHUFFLED", "B_SHARED@C_IRRELEVANT", "B_SHARED@C_DELAYED",
              "B_SHARED@C_WRONG", "B_SHARED@C_ABLATION"],
        "C": ["A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION", "B_SHARED@C_CLEARED",
              "B_SHARED@C_SHUFFLED", "B_SHARED@C_IRRELEVANT", "B_SHARED@C_DELAYED",
              "B_SHARED@C_WRONG", "B_SHARED@C_ABLATION"],
        "D": ["A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION", "B_SHARED@C_CLEARED",
              "B_SHARED@C_SHUFFLED", "B_SHARED@C_IRRELEVANT", "B_SHARED@C_DELAYED",
              "B_SHARED@C_WRONG", "B_SHARED@C_ABLATION"],
        "E": ["A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION", "B_SHARED@C_CLEARED",
              "B_SHARED@C_SHUFFLED", "B_SHARED@C_IRRELEVANT", "B_SHARED@C_DELAYED",
              "B_SHARED@C_WRONG", "B_SHARED@C_ABLATION"],
    }
    for task in TASKS:
        tsum: Dict[str, Any] = {"conditions": {}, "contrasts": {}, "feature_audit": {}}
        greedy = loaded[task].get("greedy", {})
        stoch = loaded[task].get("stochastic", {})
        for label, data in greedy.items():
            tsum["conditions"][label] = {s: data[s]["summary"] for s in sorted(data)}
        # Primary metric per task
        primary_metric = "mean_collective_reward" if task == "D" else "mean_reward"
        secondary_metrics = (["collective_success_rate", "a1_mean_reward", "a1_success_rate",
                              "a2_mean_reward", "a2_success_rate"] if task == "D"
                             else ["mean_success"])
        base = greedy.get("B_SHARED")
        if base is not None:
            pvals = []
            names = []
            for label in contrast_specs[task]:
                if label == "B_SHARED" or label not in greedy:
                    continue
                c = greedy[label]
                contrast = {
                    "primary_metric": primary_metric,
                    "reward_contrast": paired_contrast(base, c, primary_metric),
                    "secondary": {m: paired_contrast(base, c, m) for m in secondary_metrics},
                    "scenario_paired_primary": scenario_paired_contrast(base, c, primary_metric),
                    "behavior": action_behavior_change(base, c),
                }
                tsum["contrasts"][label] = contrast
                pvals.append(contrast["reward_contrast"]["p_value_two_sided"])
                names.append(label)
            adj = holm_adjust(pvals)
            for label, p in zip(names, adj):
                tsum["contrasts"][label]["p_value_holm_secondary"] = p
        # Stochastic diagnostic for primary seed is already in conditions; store mean stochastic summary.
        if stoch:
            tsum["stochastic_primary_seed"] = {
                label: {s: data[s]["summary"] for s in sorted(data)}
                for label, data in stoch.items()
            }
        # Feature audit for B_SHARED, A_BASELINE, C_ABLATION
        for label in ["A_BASELINE", "B_SHARED", "C_ABLATION", "D_INTERVENTION"]:
            if label in greedy:
                tsum["feature_audit"][label] = feature_audit(task, greedy[label], label)
        # Task C per-delta seed-level curves.
        if task == "C" and base is not None:
            curves: Dict[str, Any] = {}
            for label in contrast_specs["C"]:
                if label not in greedy:
                    continue
                c = greedy[label]
                curves[label] = {}
                for d in TASK_C_DELTAS:
                    key = str(d)
                    bvals = np.asarray([c[s]["summary"]["reward_by_delta"][key] for s in train_seeds])
                    bmet = np.asarray([base[s]["summary"]["reward_by_delta"][key] for s in train_seeds])
                    sacc = np.asarray([c[s]["summary"]["success_by_delta"][key] for s in train_seeds])
                    bsacc = np.asarray([base[s]["summary"]["success_by_delta"][key] for s in train_seeds])
                    diff = bsacc - sacc
                    sd = float(np.std(diff, ddof=1))
                    se = sd / math.sqrt(len(diff)) if sd > 0 else 0.0
                    tcrit = float(stats.t.ppf(0.975, len(diff) - 1))
                    curves[label][key] = {
                        "base_reward_mean": float(np.mean(bmet)),
                        "ctrl_reward_mean": float(np.mean(bvals)),
                        "reward_diff_mean": float(np.mean(bmet - bvals)),
                        "base_success_mean": float(np.mean(bsacc)),
                        "ctrl_success_mean": float(np.mean(sacc)),
                        "success_diff_mean": float(np.mean(diff)),
                        "success_diff_ci95": [float(np.mean(diff) - tcrit * se),
                                              float(np.mean(diff) + tcrit * se)],
                    }
            tsum["retention_curves"] = curves
        summary["tasks"][task] = tsum

    # Probe / retrieval analysis.
    bridge = JavaBridge()
    try:
        probe_data = collect_probe_data(bridge, cfg)
    finally:
        bridge.close()
    probes: Dict[str, Any] = {}
    for task in TASKS:
        probes[task] = probe_metrics(probe_data["probe_train"][task],
                                     probe_data["probe_heldout"][task])
    summary["retrieval_probes"] = probes

    out_path.write_text(json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8")
    print(f"[analyze] wrote {out_path}", flush=True)


if __name__ == "__main__":
    main()
