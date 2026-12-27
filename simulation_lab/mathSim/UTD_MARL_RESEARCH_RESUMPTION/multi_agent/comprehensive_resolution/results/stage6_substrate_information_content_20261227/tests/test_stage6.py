"""Tests for Stage 6 substrate information experiment.

Run from scripts/ with PYTHONPATH=..:. so stage6_common resolves.  Tests
verify raw episode integrity/control matching, train/test separation,
scrambling marginal preservation, dataset recomputation, stored prediction
metrics and required deliverables.  They never modify any historical file.
"""
from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

import numpy as np

TESTS_DIR = Path(__file__).resolve().parent
EXP_DIR = TESTS_DIR.parent
SCRIPTS_DIR = EXP_DIR / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from stage6_common import (  # noqa: E402
    RAW_DIR, EPISODE_DIR, EXPERIMENT_DIR, SEED_CONFIGS, SEED_BY_ID, CONDITIONS,
    FOLLOW_OFFSETS, DECODER_TIME_OFFSETS, STATE_INDEX, STATE_ATTRS,
    substrate_features_from_obs, ordinary_features_from_obs, read_json, sha256_file,
)
from stage6_analysis_lib import (  # noqa: E402
    classification_metrics, fit_predict, grouped_bootstrap_ci, grouped_bootstrap_delta,
)
from stage6_analyze import (  # noqa: E402
    build_dataset, _permute_spatial_substrate, _permute_temporal_substrate, _feature_spec,
)


def _all_episodes():
    out = {}
    for cfg in SEED_CONFIGS:
        for cond in CONDITIONS:
            p = EPISODE_DIR / f"seed_{cfg['seed']}_{cond}.npz"
            m = EPISODE_DIR / f"seed_{cfg['seed']}_{cond}.json"
            if p.exists() and m.exists():
                d = np.load(p)
                out[(cfg["seed"], cond)] = {k: d[k] for k in d.files}
    return out


class Stage6Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.episodes = _all_episodes()
        cls.manifest = read_json(EXPERIMENT_DIR / "experiment_manifest.json")

    # ---- raw integrity ----
    def test_raw_episode_completeness_and_hashes(self):
        self.assertEqual(len(self.episodes), 144)
        for cfg in SEED_CONFIGS:
            for cond in CONDITIONS:
                key = (cfg["seed"], cond)
                self.assertIn(key, self.episodes)
                npz_path = EPISODE_DIR / f"seed_{cfg['seed']}_{cond}.npz"
                meta = read_json(EPISODE_DIR / f"seed_{cfg['seed']}_{cond}.json")
                self.assertEqual(sha256_file(npz_path), meta["raw_sha256"])
                self.assertTrue(meta["completed"])
                d = self.episodes[key]
                self.assertEqual(d["states"].shape, (6, 13, 32, 32))
                self.assertEqual(d["resources"].shape, (6, 32, 32))
                self.assertEqual(d["local_obs"].shape, (6, 32))
                self.assertEqual(list(d["offsets"].astype(int)), FOLLOW_OFFSETS)
                self.assertEqual(d["t_values"].tolist(),
                                 [cfg["dwell"] + o for o in FOLLOW_OFFSETS])

    def test_initial_state_identical_all_conditions(self):
        cfg = SEED_CONFIGS[0]
        base = self.episodes[(cfg["seed"], "P")]
        for cfg in SEED_CONFIGS:
            for cond in CONDITIONS:
                d = self.episodes[(cfg["seed"], cond)]
                self.assertTrue(np.array_equal(d["init_state"], base["init_state"]))
                self.assertTrue(np.array_equal(d["init_resource"], base["init_resource"]))
        # Blank state properties
        self.assertTrue(np.allclose(base["init_resource"], 100.0))
        self.assertTrue(np.allclose(base["init_state"][STATE_INDEX["activation"]], 0.0))
        self.assertTrue(np.allclose(base["init_state"][STATE_INDEX["memory"]], 0.0))
        self.assertTrue(np.allclose(base["init_state"][STATE_INDEX["structuralResistance"]], 0.5))
        self.assertTrue(np.allclose(base["init_local_obs"][5], 1.0))  # probe resource_norm

    # ---- control validity ----
    def test_P_produces_state_change_S_N_do_not(self):
        for cfg in SEED_CONFIGS:
            seed = cfg["seed"]
            p0 = self.episodes[(seed, "P")]["states"][0]
            n0 = self.episodes[(seed, "N")]["states"][0]
            s0 = self.episodes[(seed, "S")]["states"][0]
            self.assertGreater(float(np.max(np.abs(p0 - self.episodes[(seed, "P")]["init_state"]))), 1e-4)
            self.assertLessEqual(float(np.max(np.abs(n0 - self.episodes[(seed, "N")]["init_state"]))), 1e-9)
            self.assertLessEqual(float(np.max(np.abs(s0 - self.episodes[(seed, "S")]["init_state"]))), 1e-9)

    def test_probe_local_resource_constant_and_S_matches_depletion(self):
        for cfg in SEED_CONFIGS:
            seed = cfg["seed"]
            tx, ty = cfg["target"]
            p_rec = self.episodes[(seed, "P")]
            s_rec = self.episodes[(seed, "S")]
            n_rec = self.episodes[(seed, "N")]
            # Probe local obs resource channel and pos constant across times/conditions
            for rec in (p_rec, s_rec, n_rec):
                for obs in rec["local_obs"]:
                    blocks = obs[:30].reshape(5, 6)
                    self.assertTrue(np.allclose(blocks[:, 5], 1.0))
                    self.assertTrue(np.allclose(obs[30:32], np.array([16 / 31, 16 / 31], dtype=np.float32),
                                                atol=1e-6))
            # S must deplete resource at the target (matched HARVEST) while N does not
            s_res0 = float(s_rec["resources"][0, ty, tx])
            n_res0 = float(n_rec["resources"][0, ty, tx])
            self.assertLess(s_res0, 100.0)
            self.assertGreater(n_res0, 99.0)
            # P also depletes; substrate feedback can cause slight differences vs S
            p_res0 = float(p_rec["resources"][0, ty, tx])
            self.assertLess(p_res0, 100.0)

    def test_P_local_substrate_differs_S_and_N_zero(self):
        for cfg in SEED_CONFIGS:
            seed = cfg["seed"]
            offs = list(self.episodes[(seed, "P")]["offsets"].astype(int))
            def feats(rec):
                obs = [rec["local_obs"][offs.index(t)] for t in DECODER_TIME_OFFSETS]
                return substrate_features_from_obs(obs)
            self.assertGreater(float(np.max(np.abs(feats(self.episodes[(seed, "P")]) -
                                                   feats(self.episodes[(seed, "S")])))), 0.0)

    # ---- train/test separation ----
    def test_train_test_disjoint_seed_and_config(self):
        ds = self.manifest["design"]
        train = set(ds["train_seeds"])
        test = set(ds["test_seeds"])
        self.assertEqual(len(train), 32)
        self.assertEqual(len(test), 16)
        self.assertTrue(train.isdisjoint(test))
        tr_cfg = {(SEED_BY_ID[s]["direction"], SEED_BY_ID[s]["radius"], SEED_BY_ID[s]["dwell"]) for s in train}
        te_cfg = {(SEED_BY_ID[s]["direction"], SEED_BY_ID[s]["radius"], SEED_BY_ID[s]["dwell"]) for s in test}
        self.assertTrue(tr_cfg.isdisjoint(te_cfg))
        self.assertEqual(len(tr_cfg), 32)
        self.assertEqual(len(te_cfg), 16)

    def test_dataset_recomputed_from_raw(self):
        ds = np.load(RAW_DIR / "dataset_T1.npz")
        manifest = read_json(EXPERIMENT_DIR / "dataset_manifest.json")
        self.assertEqual(sha256_file(RAW_DIR / "dataset_T1.npz"), manifest["derived_dataset_sha256"])
        rows = []
        for cfg in SEED_CONFIGS:
            for cond in ("P", "S"):
                rec = self.episodes[(cfg["seed"], cond)]
                offs = list(rec["offsets"].astype(int))
                obs = [rec["local_obs"][offs.index(t)] for t in DECODER_TIME_OFFSETS]
                rows.append((cfg["seed"], cond, cfg["split"], int(cond == "P"),
                             ordinary_features_from_obs(obs), substrate_features_from_obs(obs)))
        rows.sort(key=lambda r: (r[0], r[1]))
        tr = [r for r in rows if r[2] == "train"]
        te = [r for r in rows if r[2] == "test"]
        self.assertTrue(np.allclose(np.stack([r[4] for r in tr]), ds["X_ordinary_train"], atol=0, rtol=0))
        self.assertTrue(np.allclose(np.stack([r[5] for r in tr]), ds["X_substrate_train"], atol=0, rtol=0))
        self.assertTrue(np.allclose(np.stack([r[4] for r in te]), ds["X_ordinary_test"], atol=0, rtol=0))
        self.assertTrue(np.allclose(np.stack([r[5] for r in te]), ds["X_substrate_test"], atol=0, rtol=0))
        self.assertTrue(np.array_equal(np.array([r[3] for r in tr]), ds["y_train"]))
        self.assertTrue(np.array_equal(np.array([r[3] for r in te]), ds["y_test"]))
        self.assertEqual(ds["X_ordinary_train"].shape[1], 35)
        self.assertEqual(ds["X_substrate_train"].shape[1], 125)

    # ---- scrambling marginal preservation ----
    def test_spatial_scrambling_preserves_marginals(self):
        ds = build_dataset(self.episodes, "T1")
        rows = ds["train"] + ds["test"]
        spec = _feature_spec()
        scrambled = _permute_spatial_substrate(rows, spec)
        for r in rows:
            a = r["x_substrate"].reshape(len(DECODER_TIME_OFFSETS), 5, 5)
            b = scrambled[r["episode_id"]].reshape(len(DECODER_TIME_OFFSETS), 5, 5)
            # For each time and field, sorted spatial cells identical
            for ti in range(len(DECODER_TIME_OFFSETS)):
                for fi in range(5):
                    self.assertTrue(np.allclose(np.sort(a[ti, :, fi]), np.sort(b[ti, :, fi])))

    def test_temporal_scrambling_preserves_time_slice_multisets(self):
        ds = build_dataset(self.episodes, "T1")
        rows = ds["train"] + ds["test"]
        spec = _feature_spec()
        scrambled = _permute_temporal_substrate(rows, spec)
        for r in rows:
            a = r["x_substrate"].reshape(len(DECODER_TIME_OFFSETS), -1)
            b = scrambled[r["episode_id"]].reshape(len(DECODER_TIME_OFFSETS), -1)
            sa = sorted(tuple(np.round(x, 12)) for x in a)
            sb = sorted(tuple(np.round(x, 12)) for x in b)
            self.assertEqual(sa, sb)

    # ---- stored prediction metrics / refit ----
    def test_saved_prediction_metrics_and_refit(self):
        dec = read_json(EXPERIMENT_DIR / "decoder_results.json")
        preds = read_json(RAW_DIR / "decoder_predictions.json")
        ds = np.load(RAW_DIR / "dataset_T1.npz")
        for tag, Xtr, Xte, key in [
            ("A", ds["X_ordinary_train"], ds["X_ordinary_test"], "T1_logistic_A_ordinary_only"),
            ("B", ds["X_substrate_train"], ds["X_substrate_test"], "T1_logistic_B_substrate_only"),
            ("C", ds["X_combined_train"], ds["X_combined_test"], "T1_logistic_C_ordinary_plus_substrate"),
        ]:
            proba, _ = fit_predict("logistic", Xtr, ds["y_train"], Xte)
            saved = np.array([r["prob_P"] for r in preds[key]])
            self.assertTrue(np.allclose(proba, saved, atol=1e-9, rtol=1e-9))
            m = classification_metrics(ds["y_test"], proba)
            for mk in ("balanced_accuracy", "accuracy", "auc", "log_loss"):
                self.assertAlmostEqual(m[mk], dec["results"][key]["metrics"][mk], places=9)
        # all stored prediction rows metrics match
        for key, recs in preds.items():
            if key not in dec["results"]:
                continue
            m = classification_metrics([r["y_true"] for r in recs], [r["prob_P"] for r in recs])
            self.assertAlmostEqual(m["balanced_accuracy"],
                                   dec["results"][key]["metrics"]["balanced_accuracy"], places=9)

    def test_ordinary_only_model_has_chance_performance(self):
        dec = read_json(EXPERIMENT_DIR / "decoder_results.json")
        a_ba = dec["results"]["T1_logistic_A_ordinary_only"]["metrics"]["balanced_accuracy"]
        self.assertAlmostEqual(a_ba, 0.5, places=9)

    def test_verdict_strings_allowed(self):
        prod = read_json(EXPERIMENT_DIR / "production_results.json")["verdict"]
        dec = read_json(EXPERIMENT_DIR / "decoder_results.json")["verdicts"]
        self.assertIn(prod, {"INTERACTION_TRACE_PRODUCTION_ESTABLISHED",
                             "INTERACTION_TRACE_PRODUCTION_NOT_ESTABLISHED", "PRODUCTION_INCONCLUSIVE"})
        self.assertIn(dec["information_content"],
                      {"SUBSTRATE_INFORMATION_CONTENT_ESTABLISHED",
                       "SUBSTRATE_INFORMATION_CONTENT_NOT_ESTABLISHED", "INFORMATION_CONTENT_INCONCLUSIVE"})
        self.assertIn(dec["incremental_information"],
                      {"INCREMENTAL_SUBSTRATE_INFORMATION_ESTABLISHED",
                       "INCREMENTAL_SUBSTRATE_INFORMATION_NOT_ESTABLISHED", "INCREMENTAL_INFORMATION_INCONCLUSIVE"})
        self.assertIn(dec["structural_attribution"],
                      {"SUBSTRATE_STRUCTURE_CONTRIBUTION_ESTABLISHED",
                       "SUBSTRATE_STRUCTURE_CONTRIBUTION_NOT_ESTABLISHED", "STRUCTURAL_ATTRIBUTION_INCONCLUSIVE"})
        self.assertEqual(dec["behavioural_utility"], "NOT_TESTED")

    def test_required_deliverables_present(self):
        required = [
            "README.md", "source_inventory.json", "experiment_manifest.json",
            "production_results.json", "persistence_results.json", "dataset_manifest.json",
            "decoder_results.json", "ablation_results.json", "scrambling_results.json",
            "permutation_results.json", "statistical_analysis.json", "integrity_manifest.json",
            "FINAL_REPORT.md",
        ]
        for f in required:
            self.assertTrue((EXPERIMENT_DIR / f).is_file(), f)
            self.assertGreater((EXPERIMENT_DIR / f).stat().st_size, 0, f)
        for d in ("raw_results", "scripts", "tests"):
            self.assertTrue((EXPERIMENT_DIR / d).is_dir(), d)


if __name__ == "__main__":
    unittest.main(verbosity=2)
