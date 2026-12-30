#!/usr/bin/env python3
"""Corrective Phase 4 causal/statistical analysis.

Reads frozen held-out outputs, computes paired seed-level contrasts, effect sizes, 95% CIs,
Holm-adjusted secondary p-values, per-seed outcomes, action-change rates, substrate-only
retrieval probes per condition/distance, and telemetry integrity summaries. Writes
results/analysis_summary.json.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import stats

from phase4c_core import (
    FULL_DIM, ORDINARY_DIM, PHASE_ROOT, REPO_ROOT, SUBSTRATE_DIM,
    JavaBridge, forward, load_model_doc, normalize_obs, params_from_doc, sha256_file, softmax,
)

PHASE4_ROOT = REPO_ROOT / "simulation_lab" / "marl_phase4"
TASK_D_METRICS = [
    "mean_reward", "mean_success", "mean_collective_reward", "joint_success_rate",
    "a1_relay_accuracy", "a2_decision_accuracy", "mean_a1_reward", "mean_a2_reward",
    "mean_relay_total_impulse", "mean_receiver_self_activation", "invalid_rate",
]
TASK_E_METRICS = [
    "mean_reward", "mean_success", "mean_receiver_activation", "mean_receiver_memory",
    "mean_receiver_w_activation", "mean_receiver_e_activation",
    "mean_source_total_impulse", "invalid_rate",
]


def load_eval(path: Path, seeds: Sequence[int], task: str, mode: str,
              cond: str, distance: Optional[int] = None) -> Dict[int, Dict[str, Any]]:
    out = {}
    for s in seeds:
        if task == "D":
            p = path / f"{cond}__{mode}__seed{s}.json"
        else:
            p = path / f"{cond}__d{distance}__{mode}__seed{s}.json"
        if not p.is_file():
            raise FileNotFoundError(p)
        out[int(s)] = json.loads(p.read_text(encoding="utf-8"))
    return out


def paired_contrast(base: Dict[int, Dict[str, Any]], ctrl: Dict[int, Dict[str, Any]],
                    metric: str) -> Dict[str, Any]:
    seeds = sorted(set(base) & set(ctrl))
    b = np.asarray([float(base[s]["summary"][metric]) for s in seeds], dtype=np.float64)
    c = np.asarray([float(ctrl[s]["summary"][metric]) for s in seeds], dtype=np.float64)
    d = b - c
    n = len(d)
    mean = float(np.mean(d)); med = float(np.median(d))
    sd = float(np.std(d, ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n > 0 else 0.0
    degenerate = n > 1 and sd <= 1e-12
    if n > 1 and not degenerate:
        tcrit = float(stats.t.ppf(0.975, n - 1))
        tstat, pval = stats.ttest_rel(b, c)
        ci = [mean - tcrit * se, mean + tcrit * se]
        tstat = float(tstat); pval = float(pval)
    else:
        ci = [mean, mean]; tstat = 0.0; pval = None
    dz = mean / sd if (not degenerate and sd > 0) else None
    return {
        "metric": metric, "n_seeds": n,
        "base_mean": float(np.mean(b)), "base_median": float(np.median(b)),
        "ctrl_mean": float(np.mean(c)), "ctrl_median": float(np.median(c)),
        "paired_mean_diff": mean, "paired_median_diff": med,
        "diff_sd": sd, "ci95": ci, "cohens_dz": dz,
        "degenerate_zero_variance": degenerate,
        "t_stat": tstat, "p_value_two_sided": pval,
        "positive_ci_lower": bool(ci[0] > 0.0),
        "seeds": seeds,
        "per_seed_base": [float(x) for x in b],
        "per_seed_ctrl": [float(x) for x in c],
        "per_seed_diff": [float(x) for x in d],
    }


def holm_adjust(pvals: List[Optional[float]]) -> List[Optional[float]]:
    valid = [(p, i) for i, p in enumerate(pvals) if p is not None]
    adj: List[Optional[float]] = [None] * len(pvals)
    m = len(valid)
    order = sorted(range(m), key=lambda k: valid[k][0])
    prev = 0.0
    for rank, idx in enumerate(order):
        p, orig = valid[idx]
        val = max(prev, min(1.0, (m - rank) * p))
        prev = val
        adj[orig] = val
    return adj


class RidgeProbe:
    def __init__(self, lam: float = 1e-2):
        self.lam = lam
        self.mean = None
        self.std = None
        self.coef = None
        self.intercept = None

    def fit(self, X: np.ndarray, y: np.ndarray) -> "RidgeProbe":
        X = np.asarray(X, dtype=np.float64)
        self.mean = X.mean(axis=0)
        self.std = np.maximum(X.std(axis=0), 1e-8)
        Z = (X - self.mean) / self.std
        Z1 = np.concatenate([Z, np.ones((Z.shape[0], 1))], axis=1)
        Y = np.zeros((len(y), 2), dtype=np.float64)
        Y[np.arange(len(y)), np.asarray(y, dtype=np.int64)] = 1.0
        reg = np.eye(Z1.shape[1]) * self.lam
        reg[-1, -1] = 0.0
        W = np.linalg.solve(Z1.T @ Z1 + reg, Z1.T @ Y)
        self.coef = W[:-1, :]
        self.intercept = W[-1, :]
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype=np.float64)
        Z = (X - self.mean) / self.std
        scores = Z @ self.coef + self.intercept
        return np.argmax(scores, axis=1)

    def to_dict(self) -> Dict[str, Any]:
        return {"mean": self.mean.tolist(), "std": self.std.tolist(),
                "coef": self.coef.tolist(), "intercept": self.intercept.tolist(),
                "lam": self.lam}


def probe_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    acc = float(np.mean(y_true == y_pred)) if len(y_true) else 0.0
    accs = []
    for cls in (0, 1):
        mask = y_true == cls
        if mask.any():
            accs.append(float(np.mean(y_pred[mask] == cls)))
    bal = float(np.mean(accs)) if accs else 0.0
    return {"accuracy": acc, "balanced_accuracy": bal, "n": int(len(y_true)),
            "n_class0": int(np.sum(y_true == 0)), "n_class1": int(np.sum(y_true == 1))}


def collect_probes(bridge: JavaBridge, cfg: Dict[str, Any]) -> Dict[str, Any]:
    coh = cfg["cohorts"]
    base = int(coh["corrective_train_scenario_base"]) + int(coh["corrective_probe_train_offset"])
    n = int(coh["corrective_probe_train_scenarios"])
    seeds = [base + i for i in range(n)]
    out: Dict[str, Any] = {"probe_train_base": base, "probe_train_scenarios": n}
    # Task D A2 substrate probe using frozen Phase4 primary A1 policy for probe collection.
    a1 = load_model_doc(PHASE4_ROOT / "results" / "checkpoints" / "D_B_SHARED_seed4101_A1.model.json")
    resets = bridge.reset_batch("D", "B_SHARED", seeds)
    actions = []
    for r in resets:
        params = params_from_doc(a1)
        x = normalize_obs(np.asarray(r["obs"], dtype=np.float64),
                          np.asarray(a1["input_offset"]), np.asarray(a1["input_scale"]))
        logits, _, _ = forward(params, x)
        actions.append(int(np.argmax(softmax(logits))))
    steps = bridge.step_batch(actions, "B_SHARED", "D")
    X = []; y = []
    for r, s in zip(resets, steps):
        obs = s["obs"]
        X.append([float(v) for v in obs[ORDINARY_DIM:ORDINARY_DIM + SUBSTRATE_DIM]])
        y.append(int(r["info"]["hidden_bit"]))
    probe_d = RidgeProbe().fit(np.asarray(X), np.asarray(y))
    out["task_d_probe"] = {"fit_rows": len(y), "model": probe_d.to_dict(),
                           "train_accuracy": float(np.mean(probe_d.predict(np.asarray(X)) == np.asarray(y)))}
    # Task E per-distance receiver substrate probes.
    out["task_e_probes"] = {}
    for d in range(4):
        rs = bridge.reset_batch("E", "B_SHARED", seeds, {"distance": d})
        X = []; y = []
        for r in rs:
            obs = r["obs"]
            X.append([float(v) for v in obs[ORDINARY_DIM:ORDINARY_DIM + SUBSTRATE_DIM]])
            y.append(int(r["info"]["hidden_bit"]))
        probe = RidgeProbe().fit(np.asarray(X), np.asarray(y))
        out["task_e_probes"][str(d)] = {
            "fit_rows": len(y), "model": probe.to_dict(),
            "train_accuracy": float(np.mean(probe.predict(np.asarray(X)) == np.asarray(y))),
        }
    return out


def eval_probe_on_records(probe: RidgeProbe, records: Sequence[Dict[str, Any]], task: str) -> Dict[str, float]:
    X = []; y = []
    for r in records:
        if task == "D":
            obs = r["phase_observations"][1]["obs"]
            subs = obs[ORDINARY_DIM:ORDINARY_DIM + SUBSTRATE_DIM]
            lab = int(r["telemetry"][0]["hidden_bit"])
        else:
            obs = r["observations"][0]
            subs = obs[ORDINARY_DIM:ORDINARY_DIM + SUBSTRATE_DIM]
            lab = int(r["telemetry"][0]["hidden_bit"])
        X.append(subs); y.append(lab)
    if not X:
        return {"accuracy": 0.0, "balanced_accuracy": 0.0, "n": 0, "n_class0": 0, "n_class1": 0}
    pred = probe.predict(np.asarray(X))
    return probe_metrics(np.asarray(y), pred.astype(np.int64))


def action_change(base_records: Sequence[Dict[str, Any]], ctrl_records: Sequence[Dict[str, Any]],
                  task: str) -> Dict[str, float]:
    br = {int(r["seed"]): r for r in base_records}
    cr = {int(r["seed"]): r for r in ctrl_records}
    changed = 0; total = 0
    phase_changed: Dict[int, int] = {}; phase_total: Dict[int, int] = {}
    for s in sorted(set(br) & set(cr)):
        b = br[s]["actions"]; c = cr[s]["actions"]
        for idx, (a, b2) in enumerate(zip(b, c)):
            phase_changed[idx] = phase_changed.get(idx, 0) + int(a != b2)
            phase_total[idx] = phase_total.get(idx, 0) + 1
            changed += int(a != b2); total += 1
    out = {"action_change_rate": changed / total if total else 0.0, "n_decisions": total}
    for idx in sorted(phase_changed):
        out[f"phase{idx}_change_rate"] = phase_changed[idx] / max(1, phase_total[idx])
    return out


def condition_stats(data: Dict[int, Dict[str, Any]], metrics: Sequence[str]) -> Dict[str, Any]:
    out = {}
    for m in metrics:
        vals = np.asarray([float(data[s]["summary"][m]) for s in sorted(data)], dtype=np.float64)
        out[m] = {"mean": float(np.mean(vals)), "median": float(np.median(vals)),
                  "std": float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0,
                  "min": float(np.min(vals)), "max": float(np.max(vals)),
                  "per_seed": vals.tolist()}
    out["scenarios_per_seed"] = [int(data[s]["summary"]["scenarios"]) for s in sorted(data)]
    return out


def analyze_task_d(cfg: Dict[str, Any], probe: RidgeProbe, modes: Sequence[str]) -> Dict[str, Any]:
    eval_dir = PHASE_ROOT / "results" / "eval" / "D"
    seeds_all = [int(s) for s in cfg["task_d"]["reused_training_seeds"]]
    conds = cfg["task_d"]["conditions"]
    out: Dict[str, Any] = {"conditions": {}, "contrasts": {}, "probes": {}, "action_change": {}, "stochastic": {}}
    data_by_mode: Dict[str, Dict[str, Dict[int, Dict[str, Any]]]] = {}
    for mode in modes:
        use_seeds = seeds_all if mode == "greedy" else [int(s) for s in cfg["evaluation"]["stochastic_diagnostic"]["task_d_seeds"]]
        data_by_mode[mode] = {}
        for cond in conds:
            data_by_mode[mode][cond] = load_eval(eval_dir, use_seeds, "D", mode, cond)
        if mode == "greedy":
            for cond in conds:
                out["conditions"][cond] = condition_stats(data_by_mode[mode][cond], TASK_D_METRICS)
                # probes & action change per seed
                p_seed = []; chg_seed = []
                for s in use_seeds:
                    recs = data_by_mode[mode][cond][s]["records"]
                    pm = eval_probe_on_records(probe, recs, "D")
                    p_seed.append(pm)
                    if cond != "B_SHARED":
                        chg = action_change(data_by_mode[mode]["B_SHARED"][s]["records"], recs, "D")
                        chg["seed"] = s
                        chg_seed.append(chg)
                out["probes"][cond] = {
                    "accuracy_mean": float(np.mean([x["accuracy"] for x in p_seed])),
                    "balanced_accuracy_mean": float(np.mean([x["balanced_accuracy"] for x in p_seed])),
                    "per_seed_accuracy": [x["accuracy"] for x in p_seed],
                    "per_seed_balanced_accuracy": [x["balanced_accuracy"] for x in p_seed],
                }
                if cond != "B_SHARED":
                    out["action_change"][cond] = {
                        "mean_action_change_rate": float(np.mean([x["action_change_rate"] for x in chg_seed])),
                        "per_seed_" + "action_change_rate": [x["action_change_rate"] for x in chg_seed] if False else None,
                        "per_seed": chg_seed,
                        "mean_phase0_change_rate": float(np.mean([x.get("phase0_change_rate", 0.0) for x in chg_seed])),
                        "mean_phase1_change_rate": float(np.mean([x.get("phase1_change_rate", 0.0) for x in chg_seed])),
                    }
            primary = "D_RELAY_WRONG"
            contrasts = {}
            metrics = TASK_D_METRICS + ["retrieval_accuracy", "balanced_retrieval_accuracy"]
            # Build pseudo summaries for retrieval metrics so paired_contrast works.
            for cond in conds:
                for s in use_seeds:
                    recs = data_by_mode[mode][cond][s]["records"]
                    pm = eval_probe_on_records(probe, recs, "D")
                    data_by_mode[mode][cond][s]["summary"]["retrieval_accuracy"] = pm["accuracy"]
                    data_by_mode[mode][cond][s]["summary"]["balanced_retrieval_accuracy"] = pm["balanced_accuracy"]
            for cond in conds:
                if cond == "B_SHARED":
                    continue
                c = {m: paired_contrast(data_by_mode[mode]["B_SHARED"], data_by_mode[mode][cond], m)
                     for m in metrics}
                contrasts[cond] = c
            out["contrasts"] = contrasts
            out["primary_contrast"] = "B_SHARED - D_RELAY_WRONG"
            # Holm adjust secondary contrasts p-values for reward/success/joint/collective
            for m in ["mean_collective_reward", "joint_success_rate", "a1_relay_accuracy",
                      "a2_decision_accuracy", "retrieval_accuracy"]:
                sec = [k for k in contrasts if k != primary]
                pv = [contrasts[k][m]["p_value_two_sided"] for k in sec]
                adj = holm_adjust(pv)
                for k, a in zip(sec, adj):
                    contrasts[k][m]["p_holm_secondary"] = a
                out.setdefault("multiplicity_note",
                               "primary contrast B_SHARED - D_RELAY_WRONG; Holm adjustment across secondary controls")
        else:
            out["stochastic"] = {}
            for cond in conds:
                out["stochastic"][cond] = condition_stats(data_by_mode[mode][cond], TASK_D_METRICS)
            out["stochastic"]["contrasts"] = {
                cond: {m: paired_contrast(data_by_mode[mode]["B_SHARED"], data_by_mode[mode][cond], m)
                       for m in ["mean_collective_reward", "joint_success_rate", "a1_relay_accuracy",
                                 "a2_decision_accuracy"]}
                for cond in conds if cond != "B_SHARED"
            }
    # telemetry integrity on held-out greedy (all seeds first 20 scenarios per condition summary counts)
    integrity = {}
    for cond in conds:
        n_targets_ok = 0; n_total = 0; n_source_match = 0; n_relay_match = 0
        for s in seeds_all:
            for rec in data_by_mode["greedy"][cond][s]["records"]:
                t0 = rec["telemetry"][0]; t1 = rec["telemetry"][-1]
                n_total += 1
                hid = int(t0["hidden_bit"])
                src_expected = [[1, 0]] if hid == 1 else [[-1, 0]]
                if cond in ("D_SOURCE_WRONG", "D_BOTH_WRONG"):
                    src_expected = [[-1, 0]] if hid == 1 else [[1, 0]]
                if t0.get("source_targets_used") == src_expected:
                    n_source_match += 1
                if cond == "C_RELAY_IRRELEVANT":
                    if len(t1.get("relay_targets_used") or []) == 2:
                        n_relay_match += 1
                else:
                    act = rec["actions"][0]
                    exp = [[10, 0]] if act == 1 else ([[12, 0]] if act == 2 else [])
                    if cond in ("D_RELAY_WRONG", "D_BOTH_WRONG"):
                        exp = [[12, 0]] if act == 1 else ([[10, 0]] if act == 2 else [])
                    if (t1.get("relay_targets_used") or []) == exp:
                        n_relay_match += 1
                if cond == "C_ABLATION":
                    if t0.get("source_total_impulse") == 0.0 and t1.get("relay_total_impulse") == 0.0:
                        n_targets_ok += 1
                elif cond == "C_RELAY_CLEARED":
                    raw = t1.get("a2_receiver_published_substrate") or [0.0]
                    if max(raw) > 0.0:
                        n_targets_ok += 1
                elif cond == "C_RELAY_DELAYED":
                    raw = t1.get("a2_receiver_published_substrate") or [0.0]
                    if max(raw) == 0.0 and (t1.get("relay_total_impulse") or 0.0) > 0.0:
                        n_targets_ok += 1
                else:
                    timely_relay = (t1.get("relay_total_impulse") or 0.0) > 0.0
                    if cond == "C_RELAY_IRRELEVANT":
                        timely_relay = timely_relay
                    if (t0.get("source_total_impulse") or 0.0) > 0.0 and timely_relay:
                        n_targets_ok += 1
        integrity[cond] = {
            "n_episodes_checked": n_total,
            "source_target_expected_count": n_source_match,
            "relay_target_expected_count": n_relay_match,
            "control_integrity_count": n_targets_ok,
        }
    out["telemetry_integrity_heldout_greedy"] = integrity
    return out


def analyze_task_e(cfg: Dict[str, Any], probes: Dict[str, RidgeProbe], modes: Sequence[str]) -> Dict[str, Any]:
    eval_dir = PHASE_ROOT / "results" / "eval" / "E"
    seeds_all = [int(s) for s in cfg["task_e"]["training_seeds"]]
    stoch_seeds = [int(s) for s in cfg["evaluation"]["stochastic_diagnostic"]["task_e_seeds"]]
    conds = cfg["task_e"]["conditions"]
    distances = cfg["cohorts"]["heldout_task_e_distances"]
    out: Dict[str, Any] = {"distances": {}, "primary_contrast": "B_SHARED - E_WRONG_MATCHED per distance",
                           "d0_note": "d0 correct source and receiver co-located (0,0); E_WRONG_MATCHED co-located sham is degenerate identical to B_SHARED."}
    for mode in modes:
        use_seeds = seeds_all if mode == "greedy" else stoch_seeds
        out[mode] = {}
        for d in distances:
            dkey = str(d)
            data: Dict[str, Dict[int, Dict[str, Any]]] = {}
            for cond in conds:
                data[cond] = load_eval(eval_dir, use_seeds, "E", mode, cond, int(d))
            # add retrieval metrics per seed
            probe = probes[dkey]
            for cond in conds:
                for s in use_seeds:
                    pm = eval_probe_on_records(probe, data[cond][s]["records"], "E")
                    data[cond][s]["summary"]["retrieval_accuracy"] = pm["accuracy"]
                    data[cond][s]["summary"]["balanced_retrieval_accuracy"] = pm["balanced_accuracy"]
            d_out: Dict[str, Any] = {"conditions": {}, "contrasts": {}, "action_change": {}, "episodes_per_seed": len(load_eval(eval_dir, [use_seeds[0]], "E", mode, "B_SHARED", int(d))[use_seeds[0]]["records"]) * 0}
            metrics = TASK_E_METRICS + ["retrieval_accuracy", "balanced_retrieval_accuracy"]
            for cond in conds:
                d_out["conditions"][cond] = condition_stats(data[cond], metrics)
                if cond != "B_SHARED":
                    chg = []
                    for s in use_seeds:
                        c = action_change(data["B_SHARED"][s]["records"], data[cond][s]["records"], "E")
                        c["seed"] = s; chg.append(c)
                    d_out["action_change"][cond] = {
                        "mean_action_change_rate": float(np.mean([x["action_change_rate"] for x in chg])),
                        "per_seed": chg,
                    }
            contrasts = {}
            for cond in conds:
                if cond == "B_SHARED":
                    continue
                contrasts[cond] = {m: paired_contrast(data["B_SHARED"], data[cond], m) for m in metrics}
            # Holm across secondary controls for each key metric
            for m in ["mean_reward", "mean_success", "retrieval_accuracy", "balanced_retrieval_accuracy"]:
                sec = [k for k in contrasts if k != "E_WRONG_MATCHED"]
                pv = [contrasts[k][m]["p_value_two_sided"] for k in sec]
                adj = holm_adjust(pv)
                for k, a in zip(sec, adj):
                    contrasts[k][m]["p_holm_secondary"] = a
            d_out["contrasts"] = contrasts
            d_out["episodes_per_condition"] = int(sum(len(data["B_SHARED"][s]["records"]) for s in use_seeds))
            d_out["seeds"] = use_seeds
            if mode == "greedy":
                # telemetry and geometry summary at heldout
                tel_summary = {}
                for cond in conds:
                    n_ep = 0; src_ok = 0; raw_pos = 0; impulse_vals = []
                    n_present = 0; n_absent = 0; absent_clean = 0
                    for s in use_seeds:
                        for rec in data[cond][s]["records"]:
                            t = rec["telemetry"][0]
                            n_ep += 1
                            hid = int(t["hidden_bit"])
                            inp = float(t.get("source_total_impulse") or 0.0)
                            impulse_vals.append(inp)
                            if hid == 1:
                                n_present += 1
                                expected = ([[2 * int(d), 0]] if cond == "E_WRONG_MATCHED"
                                            else ([] if cond == "E_ABSENT" else [[0, 0]]))
                                if t.get("source_targets_used") == expected:
                                    src_ok += 1
                                if inp > 0:
                                    raw_pos += 1
                            else:
                                n_absent += 1
                                if t.get("source_targets_used") in (None, []) and inp == 0.0:
                                    absent_clean += 1
                    tel_summary[cond] = {
                        "n_episodes": n_ep, "n_event_present": n_present, "n_event_absent": n_absent,
                        "event_present_source_target_expected_count": src_ok,
                        "event_absent_no_contribution_count": absent_clean,
                        "mean_source_impulse": float(np.mean(impulse_vals)) if impulse_vals else 0.0,
                        "event_present_positive_impulse_count": raw_pos,
                    }
                d_out["telemetry_integrity_heldout_greedy"] = tel_summary
                out["distances"][dkey] = d_out
            else:
                out[mode][dkey] = d_out
    # keep greedy top-level distances; stochastic stored under out["stochastic"]
    out["stochastic"] = out.pop("stochastic", {})
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(PHASE_ROOT / "configs" / "corrective_protocol_frozen.json"))
    args = ap.parse_args()
    cfg_path = Path(args.config)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    bridge = JavaBridge()
    try:
        probe_collection = collect_probes(bridge, cfg)
    finally:
        bridge.close()
    probe_d = RidgeProbe()
    pm = probe_collection["task_d_probe"]["model"]
    probe_d.mean = np.asarray(pm["mean"]); probe_d.std = np.asarray(pm["std"])
    probe_d.coef = np.asarray(pm["coef"]); probe_d.intercept = np.asarray(pm["intercept"])
    probes_e = {}
    for d, info in probe_collection["task_e_probes"].items():
        pr = RidgeProbe()
        m = info["model"]
        pr.mean = np.asarray(m["mean"]); pr.std = np.asarray(m["std"])
        pr.coef = np.asarray(m["coef"]); pr.intercept = np.asarray(m["intercept"])
        probes_e[d] = pr
    summary = {
        "config_hash": sha256_file(cfg_path),
        "protocol_id": cfg["protocol_id"],
        "probe_fit": {k: v for k, v in probe_collection.items()},
        "task_d": analyze_task_d(cfg, probe_d, ["greedy", "stochastic"]),
        "task_e": analyze_task_e(cfg, probes_e, ["greedy", "stochastic"]),
    }
    out_path = PHASE_ROOT / "results" / "analysis_summary.json"
    out_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"[analysis] wrote {out_path} ({out_path.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
