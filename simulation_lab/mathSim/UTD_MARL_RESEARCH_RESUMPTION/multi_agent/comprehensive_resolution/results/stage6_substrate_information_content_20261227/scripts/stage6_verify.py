"""Independent recomputation/verification of Stage 6 aggregates from raw records.

Does not rewrite any deliverable or raw file; writes only raw_results/verification_report.json.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from stage6_common import (
    EXPERIMENT_DIR, RAW_DIR, EPISODE_DIR, SEED_CONFIGS, SEED_BY_ID, CONDITIONS,
    FOLLOW_OFFSETS, DECODER_TIME_OFFSETS, STATE_ATTRS,
    STATE_INDEX, OBS_FIELDS, PRODUCED_STATE_FIELDS, DIAGNOSTIC_FIELDS,
    substrate_features_from_obs, ordinary_features_from_obs, read_json, sha256_file,
    write_json,
)
from stage6_analysis_lib import (
    paired_contrast, classification_metrics, fit_predict, grouped_bootstrap_ci,
    grouped_bootstrap_delta, per_seed_balanced_accuracy,
    signflip_permutation_p, RNG_SEED,
)


def _close(a, b, tol=1e-8) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, (int, float, np.integer, np.floating)) and isinstance(b, (int, float, np.integer, np.floating)):
        if math.isnan(float(a)) and math.isnan(float(b)):
            return True
        return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(a)), abs(float(b)))
    return a == b


def main() -> None:
    checks: List[Dict[str, Any]] = []
    failures: List[str] = []

    def check(name: str, ok: bool, detail: Any = None):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})
        if not ok:
            failures.append(name)

    # Load raw directly and verify hashes/counts
    raw: Dict[tuple, Dict[str, Any]] = {}
    for cfg in SEED_CONFIGS:
        for cond in CONDITIONS:
            p = EPISODE_DIR / f"seed_{cfg['seed']}_{cond}.npz"
            m = EPISODE_DIR / f"seed_{cfg['seed']}_{cond}.json"
            if not p.exists() or not m.exists():
                continue
            meta = read_json(m)
            if sha256_file(p) == meta.get("raw_sha256"):
                d = np.load(p)
                raw[(cfg["seed"], cond)] = {k: d[k] for k in d.files}
    check("raw_episode_count_144", len(raw) == 144, len(raw))
    run_log = read_json(RAW_DIR / "run_log.json")
    check("run_log_no_failures", run_log.get("failed_episodes") == 0 and
          run_log.get("completed_episodes") == 144, {
              "attempted": run_log.get("attempted_episodes"),
              "completed": run_log.get("completed_episodes"),
              "failed": run_log.get("failed_episodes"),
          })

    # ---- Production recomputation from raw ----
    prod = read_json(EXPERIMENT_DIR / "production_results.json")
    M_by = {c: [] for c in CONDITIONS}
    for cfg in SEED_CONFIGS:
        seed = cfg["seed"]
        tx, ty = cfg["target"]
        for c in CONDITIONS:
            st = raw[(seed, c)]["states"][0]
            M_by[c].append(float(st[STATE_INDEX["memory"], tx, ty]))
    rec_pn = paired_contrast(M_by["P"], M_by["N"], "P_minus_N_M_target_offset0")
    rec_ps = paired_contrast(M_by["P"], M_by["S"], "P_minus_S_M_target_offset0")
    stored = prod["primary_M_target_offset0"]
    check("production_P_mean_recomputed", _close(float(np.mean(M_by["P"])), stored["P_mean"]))
    check("production_N_mean_recomputed", _close(float(np.mean(M_by["N"])), stored["N_mean"]))
    check("production_S_mean_recomputed", _close(float(np.mean(M_by["S"])), stored["S_mean"]))
    for key in ("mean", "median", "ci_low", "ci_high", "proportion_positive"):
        check(f"production_PN_{key}_recomputed", _close(rec_pn[key], stored["P_minus_N"][key]))
        check(f"production_PS_{key}_recomputed", _close(rec_ps[key], stored["P_minus_S"][key]))
    check("production_PN_p_recomputed",
          _close(rec_pn["permutation"]["p_one_sided_positive"],
                 stored["P_minus_N"]["permutation"]["p_one_sided_positive"]))
    # N/S zero background from raw
    for c in ("N", "S"):
        maxchg = 0.0
        for cfg in SEED_CONFIGS:
            d = raw[(cfg["seed"], c)]
            maxchg = max(maxchg, float(np.max(np.abs(d["states"][0] - d["init_state"]))))
        check(f"production_{c}_background_zero", maxchg <= 1e-9, maxchg)

    # ---- Persistence recomputation from raw ----
    pers = read_json(EXPERIMENT_DIR / "persistence_results.json")
    mP_final, mN_final = [], []
    for cfg in SEED_CONFIGS:
        seed = cfg["seed"]
        tx, ty = cfg["target"]
        for c, acc in (("P", mP_final), ("N", mN_final)):
            d = raw[(seed, c)]
            offs = list(d["offsets"].astype(int))
            idx = offs.index(400)
            st = d["states"][idx]
            acc.append(float(st[STATE_INDEX["memory"], tx, ty]))
    finP = pers["final_offset400"]
    check("persistence_final_P_recomputed", _close(float(np.mean(mP_final)), finP["P_mean"]))
    check("persistence_final_N_recomputed", _close(float(np.mean(mN_final)), finP["N_mean"]))
    # retention ratio recompute
    ratios = []
    for cfg in SEED_CONFIGS:
        d = raw[(cfg["seed"], "P")]
        tx, ty = cfg["target"]
        offs = list(d["offsets"].astype(int))
        t0 = d["states"][offs.index(0)]
        t400 = d["states"][offs.index(400)]
        m0 = float(t0[STATE_INDEX["memory"], tx, ty])
        m1 = float(t400[STATE_INDEX["memory"], tx, ty])
        ratios.append(m1 / m0 if m0 > 0 else float("nan"))
    check("persistence_retention_recomputed",
          _close(float(np.nanmean(ratios)), finP["mean_retention_ratio_P"]))
    rec_fin_pn = paired_contrast(mP_final, mN_final, "P_minus_N_M_target_offset400")
    check("persistence_final_PN_p_recomputed",
          _close(rec_fin_pn["permutation"]["p_one_sided_positive"],
                 finP["P_minus_N"]["permutation"]["p_one_sided_positive"]))

    # ---- Dataset recomputation from raw ----
    ds = np.load(RAW_DIR / "dataset_T1.npz")
    manifest = read_json(EXPERIMENT_DIR / "dataset_manifest.json")
    check("dataset_sha256_matches_manifest",
          sha256_file(RAW_DIR / "dataset_T1.npz") == manifest["derived_dataset_sha256"])
    rows = []
    for cfg in SEED_CONFIGS:
        seed = cfg["seed"]
        for cond in ("P", "S"):
            d = raw[(seed, cond)]
            offs = list(d["offsets"].astype(int))
            obs = [d["local_obs"][offs.index(t)] for t in DECODER_TIME_OFFSETS]
            rows.append((seed, cond, cfg["split"], int(cond == "P"),
                         ordinary_features_from_obs(obs), substrate_features_from_obs(obs)))
    rows.sort(key=lambda r: (r[0], r[1]))
    tr = [r for r in rows if r[2] == "train"]
    te = [r for r in rows if r[2] == "test"]
    Xo_tr = np.stack([r[4] for r in tr]); Xs_tr = np.stack([r[5] for r in tr])
    Xo_te = np.stack([r[4] for r in te]); Xs_te = np.stack([r[5] for r in te])
    y_tr = np.array([r[3] for r in tr]); y_te = np.array([r[3] for r in te])
    check("dataset_ordinary_train_recomputed", np.allclose(Xo_tr, ds["X_ordinary_train"], atol=0, rtol=0))
    check("dataset_substrate_train_recomputed", np.allclose(Xs_tr, ds["X_substrate_train"], atol=0, rtol=0))
    check("dataset_ordinary_test_recomputed", np.allclose(Xo_te, ds["X_ordinary_test"], atol=0, rtol=0))
    check("dataset_substrate_test_recomputed", np.allclose(Xs_te, ds["X_substrate_test"], atol=0, rtol=0))
    check("dataset_labels_recomputed", np.array_equal(y_tr, ds["y_train"]) and np.array_equal(y_te, ds["y_test"]))
    check("dataset_no_seed_overlap",
          set(ds["seeds_train"].tolist()).isdisjoint(set(ds["seeds_test"].tolist())))
    train_cfg = {(SEED_BY_ID[int(s)]["direction"], SEED_BY_ID[int(s)]["radius"], SEED_BY_ID[int(s)]["dwell"])
                 for s in ds["seeds_train"]}
    test_cfg = {(SEED_BY_ID[int(s)]["direction"], SEED_BY_ID[int(s)]["radius"], SEED_BY_ID[int(s)]["dwell"])
                for s in ds["seeds_test"]}
    check("dataset_no_config_overlap", train_cfg.isdisjoint(test_cfg),
          {"overlap": sorted(list(train_cfg & test_cfg))})

    # ---- Decoder recomputation from raw dataset + saved predictions ----
    dec = read_json(EXPERIMENT_DIR / "decoder_results.json")
    preds_saved = read_json(RAW_DIR / "decoder_predictions.json")
    results = dec["results"]
    # refit primary logistic models on recomputed arrays and compare saved predictions
    for tag, Xtr, Xte, key in [
        ("A", Xo_tr, Xo_te, "T1_logistic_A_ordinary_only"),
        ("B", Xs_tr, Xs_te, "T1_logistic_B_substrate_only"),
        ("C", np.concatenate([Xo_tr, Xs_tr], axis=1), np.concatenate([Xo_te, Xs_te], axis=1),
         "T1_logistic_C_ordinary_plus_substrate"),
    ]:
        proba, _ = fit_predict("logistic", Xtr, y_tr, Xte)
        saved_probs = np.array([r["prob_P"] for r in preds_saved[key]])
        check(f"decoder_{tag}_logistic_refit_matches_predictions",
              np.allclose(proba, saved_probs, atol=1e-9, rtol=1e-9),
              {"max_abs_diff": float(np.max(np.abs(proba - saved_probs)))})
        m = classification_metrics(y_te, proba)
        for mk in ("balanced_accuracy", "accuracy", "auc", "log_loss"):
            check(f"decoder_{tag}_metric_{mk}_recomputed",
                  _close(m[mk], results[key]["metrics"][mk]))
        ba_ci = grouped_bootstrap_ci(preds_saved[key], "balanced_accuracy")
        check(f"decoder_{tag}_BA_CI_recomputed",
              _close(ba_ci["ci_low"], results[key]["bootstrap_95ci"]["balanced_accuracy"]["ci_low"]) and
              _close(ba_ci["ci_high"], results[key]["bootstrap_95ci"]["balanced_accuracy"]["ci_high"]))
    # saved predictions metrics for all primary rows
    for key in results:
        p = preds_saved.get(key)
        if p is None:
            continue
        y = np.array([r["y_true"] for r in p])
        pr = np.array([r["prob_P"] for r in p])
        m = classification_metrics(y, pr)
        check(f"metrics_match_predictions::{key}",
              _close(m["balanced_accuracy"], results[key]["metrics"]["balanced_accuracy"]) and
              _close(m["auc"], results[key]["metrics"]["auc"]) and
              _close(m["log_loss"], results[key]["metrics"]["log_loss"]))

    # contrast recompute from stored predictions (C-A)
    c_preds = preds_saved["T1_logistic_C_ordinary_plus_substrate"]
    a_preds = preds_saved["T1_logistic_A_ordinary_only"]
    delta = grouped_bootstrap_delta(c_preds, a_preds, "balanced_accuracy", seed=RNG_SEED + 101)
    inc = read_json(EXPERIMENT_DIR / "statistical_analysis.json")["decoder_verdict_criteria"]["incremental_criteria"]
    check("incremental_delta_recomputed", _close(delta["delta"], inc["delta_BA_C_minus_A"]))
    check("incremental_ci_recomputed",
          _close(delta["ci_low"], inc["delta_BA_95ci"][0]) and
          _close(delta["ci_high"], inc["delta_BA_95ci"][1]))

    # permutation p recompute from saved null arrays
    perm = read_json(RAW_DIR / "permutation_null_distributions.json")
    for tag, key in [("B", "T1_B_substrate_only"), ("C", "T1_C_ordinary_plus_substrate")]:
        null_ba = np.array(perm[key]["null_balanced_accuracy"])
        obs = perm[key]["observed_balanced_accuracy"]
        p = float((1 + np.sum(null_ba >= obs - 1e-15)) / (len(null_ba) + 1))
        check(f"permutation_p_recomputed_{tag}", _close(p, perm[key]["p_value_balanced_accuracy"]),
              {"recomputed": p, "stored": perm[key]["p_value_balanced_accuracy"]})

    # control validity: ordinary features constant across all T1 episodes/conditions
    check("ordinary_features_constant_probe_untouched",
          np.allclose(Xo_tr, Xo_tr[0]) and np.allclose(Xo_te, Xo_te[0]))
    # P local substrate differs from S for all seeds
    diff_counts = 0
    # compare seed-matched P vs S in original rows
    by = {(r[0], r[1]): r[5] for r in rows}
    for cfg in SEED_CONFIGS:
        if np.any(np.abs(by[(cfg["seed"], "P")] - by[(cfg["seed"], "S")]) > 0):
            diff_counts += 1
    check("P_S_substrate_features_differ_all_seeds", diff_counts == len(SEED_CONFIGS), diff_counts)

    # ---- Final verdict strings consistency ----
    verdicts = {
        "production": prod["verdict"],
        "information_content": dec["verdicts"]["information_content"],
        "incremental_information": dec["verdicts"]["incremental_information"],
        "structural_attribution": dec["verdicts"]["structural_attribution"],
    }
    allowed = {
        "production": {"INTERACTION_TRACE_PRODUCTION_ESTABLISHED",
                       "INTERACTION_TRACE_PRODUCTION_NOT_ESTABLISHED", "PRODUCTION_INCONCLUSIVE"},
        "information_content": {"SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED",
                                "SUBSTRATE_INFORMATION_CONTENT_NOT_ESTABLISHED", "INFORMATION_CONTENT_INCONCLUSIVE"},
        "incremental_information": {"INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED",
                                    "INCREMENTAL_SUBSTRATE_INFORMATION_NOT_ESTABLISHED",
                                    "INCREMENTAL_INFORMATION_INCONCLUSIVE"},
        "structural_attribution": {"SUBSTRATE_STRUCTURE_CONTRIBUTION_ESTABLISHED",
                                   "SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED",
                                   "STRUCTURAL_ATTRIBUTION_INCONCLUSIVE"},
    }
    for k, v in verdicts.items():
        check(f"verdict_allowed::{k}", v in allowed[k], v)

    report = {
        "artifact": "stage6_verification_report",
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in checks if c["ok"]),
        "checks_failed": sum(1 for c in checks if not c["ok"]),
        "failures": failures,
        "verdicts": verdicts,
        "checks": checks,
        "recomputed_from_raw_only": True,
        "note": "This script reads raw episode npz files and derived prediction/null raw artifacts; it "
                "does not rewrite any deliverable or raw artifact.",
    }
    write_json(RAW_DIR / "verification_report.json", report)
    print("verification checks:", report["checks_passed"], "/", report["checks_total"],
          "failed:", report["checks_failed"])
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
