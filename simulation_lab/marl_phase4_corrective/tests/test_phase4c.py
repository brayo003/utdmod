#!/usr/bin/env python3
"""Corrective Phase 4 Python-side validation: contracts, isolation, geometry, parity."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from phase4c_core import (  # noqa: E402
    ACTION_SCHEMA_ID, CONDITIONS_BY_TASK, FULL_DIM, LEGACY_MODEL_SCHEMA, MODEL_SCHEMA,
    OBS_SCHEMA_ID, ORDINARY_DIM, PHASE_ROOT, REPO_ROOT, SUBSTRATE_DIM,
    TASK_D_CONDITIONS, TASK_E_CONDITIONS, JavaBridge, forward, load_model_doc,
    normalize_obs, params_from_doc, policy_probs_greedy, sha256_file, softmax,
    validate_model_doc, validate_observation,
)

FIXTURE = PHASE_ROOT / "fixtures" / "corrective_parity_fixtures.json"
PROTOCOL = PHASE_ROOT / "configs" / "corrective_protocol_frozen.json"
PROTOCOL_SHA = "93b528098505c757afc01b4e5d0b07e9bd808eda57cd75650a66fb94f5094603"
PHASE4_ROOT = REPO_ROOT / "simulation_lab" / "marl_phase4"


def compact(res):
    info = res.get("info", {})
    keys = [
        "hidden_bit", "receiver_site", "distance", "event_present", "tick",
        "published_epoch_id", "published_tick", "contribution_calls",
        "contribution_reported_chunks", "contribution_total_impulse",
        "source_contribution_calls", "source_total_impulse",
        "source_targets_used", "relay_contribution_calls", "relay_total_impulse",
        "relay_targets_used", "sham_chunk", "receiver_chunk", "source_plan",
        "action_valid", "blocked_reason", "action_effective", "reward", "success",
        "done", "collective_reward", "joint_success",
        "decision_time_receiver_substrate", "a2_receiver_published_substrate",
        "receiver_published_substrate",
    ]
    return {
        "obs": [float(v) for v in res.get("obs", [])] if "obs" in res else None,
        "obs_schema_id": res.get("obs_schema_id"),
        "action_schema_id": res.get("action_schema_id"),
        "action_names": res.get("action_names"),
        "active_agent": res.get("active_agent"),
        "phase": res.get("phase"),
        "reward": res.get("reward"),
        "done": res.get("done"),
        "rewards": res.get("rewards"),
        "collective_reward": res.get("collective_reward"),
        "info": {k: info.get(k) for k in keys if k in info},
    }


def check_condition_contract(task, condition, seed, distance=None):
    """Return one compact reset dict for a Condition (used only inside tests)."""
    raise NotImplementedError


class CorrectiveContractTests(unittest.TestCase):
    def test_observation_and_action_contract_unchanged(self):
        good = {
            "obs_schema_id": OBS_SCHEMA_ID, "action_schema_id": ACTION_SCHEMA_ID,
            "obs": [0.0] * FULL_DIM, "phase": 0,
            "action_names": ["NOOP", "RELAY_0", "RELAY_1"],
        }
        validate_observation(good, "B_SHARED", "D")
        good_e = dict(good, action_names=["NOOP", "INVESTIGATE", "RETURN"])
        validate_observation(good_e, "B_SHARED", "E")
        bad_schema = dict(good, obs_schema_id="wrong")
        with self.assertRaises(ValueError):
            validate_observation(bad_schema, "B_SHARED", "D")
        bad_dim = dict(good, obs=[0.0] * ORDINARY_DIM)
        with self.assertRaises(ValueError):
            validate_observation(bad_dim, "B_SHARED", "D")
        bad_finite = dict(good, obs=[float("nan")] + [0.0] * (FULL_DIM - 1))
        with self.assertRaises(ValueError):
            validate_observation(bad_finite, "B_SHARED", "D")
        bad_names = dict(good, action_names=["NOOP", "STAY", "EVACUATE"])
        with self.assertRaises(ValueError):
            validate_observation(bad_names, "B_SHARED", "D")

    def test_model_schema_corrective_and_legacy(self):
        base = {
            "schema": MODEL_SCHEMA, "schema_version": 1,
            "observation_schema_id": OBS_SCHEMA_ID, "action_schema_id": ACTION_SCHEMA_ID,
            "observation_dimension": 2, "hidden_size": 1,
            "input_offset": [0.0, 0.0], "input_scale": [1.0, 1.0],
            "W1": [[0.1, 0.2]], "b1": [0.0],
            "W2": [[0.1], [0.2], [0.3]], "b2": [0.0, 0.0, 0.0],
            "Wv": [0.1], "bv": [0.0],
        }
        validate_model_doc(base)
        validate_model_doc(dict(base, schema=LEGACY_MODEL_SCHEMA))
        with self.assertRaises(ValueError):
            validate_model_doc(dict(base, W1=[[0.1]]))
        with self.assertRaises(ValueError):
            validate_model_doc(dict(base, schema="bad-schema"))

    def test_condition_family_rejects_cross_task_conditions(self):
        self.assertIn("D_RELAY_WRONG", CONDITIONS_BY_TASK["D"])
        self.assertNotIn("E_WRONG_MATCHED", CONDITIONS_BY_TASK["D"])
        self.assertIn("E_WRONG_MATCHED", CONDITIONS_BY_TASK["E"])
        self.assertNotIn("D_RELAY_WRONG", CONDITIONS_BY_TASK["E"])
        self.assertEqual(len(TASK_D_CONDITIONS), 8)
        self.assertEqual(len(TASK_E_CONDITIONS), 7)

    def test_protocol_frozen_hash_and_manifest_hashes(self):
        self.assertTrue(PROTOCOL.is_file())
        self.assertEqual(sha256_file(PROTOCOL), PROTOCOL_SHA)
        manifest = json.loads((PHASE_ROOT / "results" / "frozen_models.json").read_text())
        self.assertEqual(manifest["config_hash"], PROTOCOL_SHA)
        self.assertEqual(manifest["total_models"], 10)
        for m in manifest["models"]:
            p = PHASE_ROOT / m["path"]
            self.assertTrue(p.is_file(), p)
            self.assertEqual(sha256_file(p), m["sha256"])
            doc = load_model_doc(p)
            self.assertEqual(doc["schema"], MODEL_SCHEMA)
        # Original Phase 4 reused Task D B_SHARED checkpoints unchanged.
        orig_manifest = json.loads((PHASE4_ROOT / "results" / "frozen_models.json").read_text())
        entries = {(int(m["seed"]), m["role"]): m for m in orig_manifest["models"]
                   if m.get("task") == "D" and m.get("condition") == "B_SHARED"}
        for seed in range(4101, 4111):
            for role in ["A1", "A2"]:
                m = entries[(seed, role)]
                self.assertEqual(sha256_file(PHASE4_ROOT / m["path"]), m["sha256"])

    def test_geometry_verification_evidence_checks(self):
        for name, base in [("dev", 1800000), ("validation", 1900000)]:
            p = PHASE_ROOT / "geometry" / f"geometry_verification_{name}.json"
            data = json.loads(p.read_text())
            self.assertEqual(data["task_d"]["cohort_base"], base)
            checks = data["task_d"]["checks"]
            for k, v in checks.items():
                self.assertEqual(v, 64, f"{name} {k}")
            ms = data["task_e"]["mirror_summary"]
            self.assertEqual(ms["compared"], 102)
            self.assertEqual(ms["matched"], 102)
            self.assertEqual(ms["max_w_e_swap_abs_diff"], 0.0)
            self.assertLessEqual(ms["max_self_abs_diff"], 1e-9)
            self.assertEqual(data["task_e"]["n_event_present"] + data["task_e"]["n_event_absent"], 64)
            d0 = data["task_e"]["d0_degnerate_summary"]
            self.assertEqual(d0["event_present_seeds"], data["task_e"]["n_event_present"])
            self.assertEqual(d0["co_located_identical"], data["task_e"]["n_event_present"])


class CorrectiveBridgeParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not FIXTURE.is_file():
            raise RuntimeError(f"fixture missing: {FIXTURE}")
        cls.fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.bridge = JavaBridge()

    @classmethod
    def tearDownClass(cls):
        cls.bridge.close()

    def test_hello_contract_matches_python(self):
        c = self.bridge.descriptor
        self.assertEqual(c["implementation_version"], "utd-marl-phase4-corrective-v1")
        self.assertEqual(c["observation_schema_id"], OBS_SCHEMA_ID)
        self.assertEqual(c["action_schema_id"], ACTION_SCHEMA_ID)
        self.assertEqual(c["task_d_conditions"], TASK_D_CONDITIONS)
        self.assertEqual(c["task_e_conditions"], TASK_E_CONDITIONS)
        self.assertEqual(self.fixture["hello"]["contracts"], c)

    def test_java_python_environment_parity_on_fixture_runs(self):
        for run in self.fixture["scenario_runs"]:
            task = run["task"]
            cond = run["condition"]
            seeds = run["seeds"]
            resets = self.bridge.reset_batch(task, cond, seeds, run["overrides"])
            for got, want in zip(resets, run["reset"]):
                cg, cw = compact(got), want
                self.assertEqual(cg["obs_schema_id"], cw["obs_schema_id"])
                np.testing.assert_allclose(cg["obs"], cw["obs"], rtol=0.0, atol=1e-12)
                self.assertEqual(cg["info"]["hidden_bit"], cw["info"]["hidden_bit"])
                for k in ["source_targets_used", "source_total_impulse", "receiver_chunk",
                          "decision_time_receiver_substrate", "source_plan"]:
                    self.assertEqual(cg["info"].get(k), cw["info"].get(k), msg=f"{task} {cond} {k}")
            active = [True] * len(seeds)
            step_fixture = iter(run["steps"])
            for a in run["action_seq"]:
                if not any(active):
                    break
                acts = [a if active[i] else 0 for i in range(len(seeds))]
                sr = self.bridge.step_batch(acts, cond, task)
                for i, r in enumerate(sr):
                    if not active[i]:
                        continue
                    want = next(step_fixture)
                    self.assertEqual(want["batch_index"], i)
                    cg, cw = compact(r), want["result"]
                    if cg["obs"] is not None:
                        np.testing.assert_allclose(cg["obs"], cw["obs"], rtol=0.0, atol=1e-12)
                    self.assertAlmostEqual(float(cg["reward"]), float(cw["reward"]), places=12)
                    self.assertEqual(cg["done"], cw["done"])
                    for k in ["hidden_bit", "contribution_total_impulse", "published_epoch_id",
                              "tick", "distance", "source_total_impulse", "relay_total_impulse",
                              "relay_targets_used", "a2_receiver_published_substrate"]:
                        self.assertEqual(cg["info"].get(k), cw["info"].get(k), msg=f"{task} {cond} {k}")
                    if r.get("done"):
                        active[i] = False

    def test_python_inference_matches_java_infer_fixtures(self):
        for case in self.fixture["inference_cases"]:
            doc = case["model"]
            obs = np.asarray(case["obs"], dtype=np.float64)
            params = params_from_doc(doc)
            offset = np.asarray(doc["input_offset"], dtype=np.float64)
            scale = np.asarray(doc["input_scale"], dtype=np.float64)
            logits, _, _ = forward(params, normalize_obs(obs, offset, scale))
            probs = softmax(logits)
            java = case["java_output"]
            np.testing.assert_allclose(logits, np.asarray(java["logits"]), rtol=0, atol=1e-10)
            np.testing.assert_allclose(probs, np.asarray(java["probabilities"]), rtol=0, atol=1e-10)
            self.assertEqual(int(np.argmax(probs)), int(java["greedy_action"]))

    def test_policy_export_inference_parity_on_actual_frozen_checkpoints(self):
        cases = [
            (PHASE4_ROOT / "results" / "checkpoints" / "D_B_SHARED_seed4101_A1.model.json", "D", 0),
            (PHASE4_ROOT / "results" / "checkpoints" / "D_B_SHARED_seed4101_A2.model.json", "D", 1),
            (PHASE_ROOT / "results" / "checkpoints" / "E_B_SHARED_seed6101.model.json", "E", 0),
        ]
        event_seed = None
        for s in range(940100, 940140):
            r = self.bridge.reset_batch("E", "B_SHARED", [s], {"distance": 1})[0]
            if r["info"].get("hidden_bit") == 1:
                event_seed = s
                break
        self.assertIsNotNone(event_seed)
        for ckpt, task, phase in cases:
            self.assertTrue(ckpt.is_file(), ckpt)
            doc = load_model_doc(ckpt)
            if task == "D":
                r = self.bridge.reset_batch("D", "B_SHARED", [930001], None)[0]
                obs = r["obs"]
                if phase == 1:
                    obs = self.bridge.step_batch([1], "B_SHARED", "D")[0]["obs"]
            else:
                r = self.bridge.reset_batch("E", "B_SHARED", [event_seed], {"distance": 1})[0]
                obs = r["obs"]
            py_probs, py_greedy = policy_probs_greedy(doc, obs)
            java = self.bridge.infer(doc, obs)
            np.testing.assert_allclose(java["probabilities"], py_probs, rtol=0, atol=1e-10)
            np.testing.assert_allclose(
                java["logits"],
                forward(params_from_doc(doc),
                        normalize_obs(np.asarray(obs), np.asarray(doc["input_offset"]),
                                      np.asarray(doc["input_scale"])))[0],
                rtol=0, atol=1e-10)
            self.assertEqual(int(java["greedy_action"]), py_greedy)

    def test_task_d_isolation_through_bridge(self):
        seed = None
        for s in range(940500, 940560):
            r = self.bridge.reset_batch("D", "B_SHARED", [s], None)[0]
            if r["info"]["hidden_bit"] == 1:
                seed = s
                break
        self.assertIsNotNone(seed)
        action = 1
        out = {}
        for cond in TASK_D_CONDITIONS:
            r = self.bridge.reset_batch("D", cond, [seed], None)[0]
            s = self.bridge.step_batch([action], cond, "D")[0]
            out[cond] = (r, s)
        # B_SHARED vs D_RELAY_WRONG: identical A1 obs and A1 relay magnitude/target class.
        r_b, s_b = out["B_SHARED"]
        r_r, s_r = out["D_RELAY_WRONG"]
        self.assertEqual(r_b["obs"], r_r["obs"])
        self.assertEqual(r_b["info"]["source_targets_used"], [[1, 0]])
        self.assertEqual(s_b["info"]["source_targets_used"], [[1, 0]])
        self.assertEqual(r_r["info"]["source_targets_used"], [[1, 0]])
        self.assertEqual(s_b["info"]["relay_targets_used"], [[10, 0]])
        self.assertEqual(s_r["info"]["relay_targets_used"], [[12, 0]])
        self.assertAlmostEqual(s_b["info"]["relay_total_impulse"],
                               s_r["info"]["relay_total_impulse"], places=12)
        self.assertEqual(s_b["info"]["tick"], s_r["info"]["tick"])
        self.assertNotEqual(s_b["obs"], s_r["obs"])
        # Mirror swap of W/E in A2 receiver substrate.
        sb = s_b["info"]["a2_receiver_published_substrate"]
        sr = s_r["info"]["a2_receiver_published_substrate"]
        self.assertAlmostEqual(sb[2], sr[4], places=9)
        self.assertAlmostEqual(sb[4], sr[2], places=9)
        # Independent source/relay controls.
        self.assertEqual(out["D_SOURCE_WRONG"][0]["info"]["source_targets_used"], [[-1, 0]])
        self.assertEqual(out["D_SOURCE_WRONG"][1]["info"]["relay_targets_used"], [[10, 0]])
        self.assertEqual(out["D_BOTH_WRONG"][0]["info"]["source_targets_used"], [[-1, 0]])
        self.assertEqual(out["D_BOTH_WRONG"][1]["info"]["relay_targets_used"], [[12, 0]])
        # Isolated relay controls.
        self.assertTrue(all(abs(x) < 1e-15 for x in out["C_ABLATION"][1]["obs"][4:]))
        self.assertEqual(out["C_ABLATION"][1]["info"]["relay_total_impulse"], 0.0)
        self.assertTrue(all(abs(x) < 1e-15 for x in out["C_RELAY_CLEARED"][1]["obs"][4:]))
        self.assertGreater(max(out["C_RELAY_CLEARED"][1]["info"]["a2_receiver_published_substrate"]), 0.0)
        self.assertTrue(all(abs(x) < 1e-15 for x in out["C_RELAY_DELAYED"][1]["obs"][4:]))
        self.assertEqual(out["C_RELAY_DELAYED"][1]["info"]["relay_total_impulse"], 0.0)
        irr = out["C_RELAY_IRRELEVANT"][1]["obs"]
        self.assertAlmostEqual(irr[6], irr[8], places=12)
        self.assertGreater(out["C_RELAY_IRRELEVANT"][1]["info"]["relay_total_impulse"], 0.0)
        # Delayed relay executes after A2 decision.
        delayed = self.bridge.reset_batch("D", "C_RELAY_DELAYED", [seed], None)[0]
        d1 = self.bridge.step_batch([action], "C_RELAY_DELAYED", "D")[0]
        self.assertEqual(d1["info"]["relay_total_impulse"], 0.0)
        d2 = self.bridge.step_batch([1], "C_RELAY_DELAYED", "D")[0]
        self.assertGreater(d2["info"]["relay_total_impulse"], 0.0)
        self.assertEqual(d2["info"]["relay_targets_used"], [[10, 0]])

    def test_task_e_mirrored_geometry_and_controls_through_bridge(self):
        seed = None
        absent = None
        for s in range(940600, 940680):
            r = self.bridge.reset_batch("E", "B_SHARED", [s], {"distance": 1})[0]
            if r["info"]["hidden_bit"] == 1 and seed is None:
                seed = s
            if r["info"]["hidden_bit"] == 0 and absent is None:
                absent = s
            if seed is not None and absent is not None:
                break
        self.assertIsNotNone(seed)
        self.assertIsNotNone(absent)
        for d in (1, 2, 3):
            b = self.bridge.reset_batch("E", "B_SHARED", [seed], {"distance": d})[0]
            w = self.bridge.reset_batch("E", "E_WRONG_MATCHED", [seed], {"distance": d})[0]
            sb = b["info"]["decision_time_receiver_substrate"]
            sw = w["info"]["decision_time_receiver_substrate"]
            self.assertEqual(b["info"]["source_targets_used"], [[0, 0]])
            self.assertEqual(w["info"]["source_targets_used"], [[2 * d, 0]])
            self.assertEqual(b["info"]["receiver_chunk"], [d, 0])
            self.assertEqual(w["info"]["receiver_chunk"], [d, 0])
            self.assertAlmostEqual(b["info"]["source_total_impulse"],
                                   w["info"]["source_total_impulse"], places=12)
            self.assertEqual(b["info"]["tick"], w["info"]["tick"])
            self.assertEqual(b["info"]["published_epoch_id"], w["info"]["published_epoch_id"])
            self.assertAlmostEqual(sb[0], sw[0], places=9)
            self.assertAlmostEqual(sb[1], sw[1], places=9)
            self.assertAlmostEqual(sb[2], sw[4], places=6)
            self.assertAlmostEqual(sb[4], sw[2], places=6)
        # d0 co-located degenerate.
        b0 = self.bridge.reset_batch("E", "B_SHARED", [seed], {"distance": 0})[0]
        w0 = self.bridge.reset_batch("E", "E_WRONG_MATCHED", [seed], {"distance": 0})[0]
        self.assertEqual(b0["obs"], w0["obs"])
        self.assertEqual(b0["info"]["source_targets_used"], [[0, 0]])
        self.assertEqual(w0["info"]["source_targets_used"], [[0, 0]])
        # Controls.
        d = 1
        cleared = self.bridge.reset_batch("E", "E_CLEARED", [seed], {"distance": d})[0]
        self.assertTrue(all(abs(x) < 1e-15 for x in cleared["obs"][4:]))
        self.assertGreater(max(cleared["info"]["decision_time_receiver_substrate"]), 0.0)
        irr = self.bridge.reset_batch("E", "E_IRRELEVANT", [seed], {"distance": d})[0]
        self.assertAlmostEqual(irr["obs"][4], 0.02, places=12)
        self.assertAlmostEqual(irr["obs"][5], 0.004, places=12)
        abl = self.bridge.reset_batch("E", "E_ABLATION", [seed], {"distance": d})[0]
        self.assertEqual(abl["info"]["source_total_impulse"], 0.0)
        self.assertGreater(abl["info"]["contribution_calls"], 0)
        absent_c = self.bridge.reset_batch("E", "E_ABSENT", [seed], {"distance": d})[0]
        self.assertEqual(absent_c["info"]["source_total_impulse"], 0.0)
        self.assertEqual(absent_c["info"]["contribution_calls"], 0)
        delayed = self.bridge.reset_batch("E", "E_DELAYED", [seed], {"distance": d})[0]
        self.assertTrue(all(abs(x) < 1e-15 for x in delayed["obs"][4:]))
        self.assertEqual(delayed["info"]["source_total_impulse"], 0.0)
        del_step = self.bridge.step_batch([1], "E_DELAYED", "E")[0]
        self.assertGreater(del_step["info"]["source_total_impulse"], 0.0)
        # Absent-event B_SHARED has zero contribution/substrate.
        absent_shared = self.bridge.reset_batch("E", "B_SHARED", [absent], {"distance": d})[0]
        self.assertEqual(absent_shared["info"]["source_total_impulse"], 0.0)
        self.assertTrue(all(abs(x) < 1e-15 for x in absent_shared["obs"][4:]))

    def test_deterministic_replay_invalid_action_and_rejections(self):
        for cond in TASK_D_CONDITIONS:
            r1 = self.bridge.reset_batch("D", cond, [930100, 930101], None)
            s1 = self.bridge.step_batch([1, 2], cond, "D")
            r2 = self.bridge.reset_batch("D", cond, [930100, 930101], None)
            s2 = self.bridge.step_batch([1, 2], cond, "D")
            for x, y in zip(r1, r2):
                self.assertEqual(x["obs"], y["obs"])
                self.assertEqual(x["info"]["hidden_bit"], y["info"]["hidden_bit"])
            for x, y in zip(s1, s2):
                self.assertEqual(x["obs"], y["obs"])
                self.assertEqual(x["reward"], y["reward"])
        for cond in TASK_E_CONDITIONS:
            ov = {"distance": 2}
            r1 = self.bridge.reset_batch("E", cond, [930200], ov)
            s1 = self.bridge.step_batch([1], cond, "E")
            r2 = self.bridge.reset_batch("E", cond, [930200], ov)
            s2 = self.bridge.step_batch([1], cond, "E")
            self.assertEqual(r1[0]["obs"], r2[0]["obs"])
            self.assertEqual(s1[0]["obs"], s2[0]["obs"])
            self.assertEqual(s1[0]["reward"], s2[0]["reward"])
        # Invalid action blocked deterministically.
        self.bridge.reset_batch("E", "B_SHARED", [930300], {"distance": 1})
        bad = self.bridge.step_batch([-1], "B_SHARED", "E")[0]
        self.assertFalse(bad["info"]["action_valid"])
        self.assertEqual(bad["info"]["blocked_reason"], "ACTION_OUT_OF_RANGE")
        self.assertEqual(bad["info"]["action_effective"], 0)
        self.assertEqual(float(bad["reward"]), -1.0)
        # Reject bad task/condition/command.
        with self.assertRaises(RuntimeError):
            self.bridge.call({"cmd": "reset_batch", "task": "A", "condition": "B_SHARED", "seeds": [1]})
        with self.assertRaises(RuntimeError):
            self.bridge.call({"cmd": "reset_batch", "task": "D", "condition": "E_WRONG_MATCHED", "seeds": [1]})
        with self.assertRaises(RuntimeError):
            self.bridge.call({"cmd": "unknown_command"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
