#!/usr/bin/env python3
"""Phase 4 Python-side validation: contracts, schema, parity, determinism, export/inference."""
from __future__ import annotations

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from phase4_core import (  # noqa: E402
    ORDINARY_DIM, SUBSTRATE_DIM, FULL_DIM, OBS_SCHEMA_ID, ACTION_SCHEMA_ID, PHASE_ROOT,
    JavaBridge, forward, load_model_doc, normalize_obs, params_from_doc, policy_probs_greedy,
    softmax, validate_model_doc, validate_observation,
)

FIXTURE = PHASE_ROOT / "fixtures" / "phase4_parity_fixtures.json"


def compact(res):
    info = res.get("info", {})
    keys = ["hidden_bit", "receiver_site", "distance", "retention_delta", "event_present",
            "tick", "published_epoch_id", "published_tick", "contribution_calls",
            "contribution_reported_chunks", "contribution_total_impulse", "action_valid",
            "blocked_reason", "action_effective", "reward", "success", "done",
            "collective_reward", "joint_success"]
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


class Phase4ContractTests(unittest.TestCase):
    def test_observation_schema_validation_rejects_bad_inputs(self):
        good = {
            "obs_schema_id": OBS_SCHEMA_ID, "action_schema_id": ACTION_SCHEMA_ID,
            "obs": [0.0] * FULL_DIM, "phase": 0,
            "action_names": ["NOOP", "CHOOSE_0", "CHOOSE_1"],
        }
        validate_observation(good, "B_SHARED", "A")
        bad_schema = dict(good, obs_schema_id="wrong")
        with self.assertRaises(ValueError):
            validate_observation(bad_schema, "B_SHARED", "A")
        bad_dim = dict(good, obs=[0.0] * ORDINARY_DIM)
        with self.assertRaises(ValueError):
            validate_observation(bad_dim, "B_SHARED", "A")
        bad_finite = dict(good, obs=[float("nan")] + [0.0] * (FULL_DIM - 1))
        with self.assertRaises(ValueError):
            validate_observation(bad_finite, "B_SHARED", "A")
        bad_names = dict(good, action_names=["NOOP", "STAY", "EVACUATE"])
        with self.assertRaises(ValueError):
            validate_observation(bad_names, "B_SHARED", "A")

    def test_model_schema_validation(self):
        doc = {
            "schema": "utd-marl-phase4-model-v1", "schema_version": 1,
            "observation_schema_id": OBS_SCHEMA_ID, "action_schema_id": ACTION_SCHEMA_ID,
            "observation_dimension": 2, "hidden_size": 1,
            "input_offset": [0.0, 0.0], "input_scale": [1.0, 1.0],
            "W1": [[0.1, 0.2]], "b1": [0.0],
            "W2": [[0.1], [0.2], [0.3]], "b2": [0.0, 0.0, 0.0],
            "Wv": [0.1], "bv": [0.0],
        }
        validate_model_doc(doc)
        bad = dict(doc, W1=[[0.1]])
        with self.assertRaises(ValueError):
            validate_model_doc(bad)


class Phase4BridgeParityTests(unittest.TestCase):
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
        contracts = self.bridge.descriptor
        self.assertEqual(contracts["observation_schema_id"], OBS_SCHEMA_ID)
        self.assertEqual(contracts["action_schema_id"], ACTION_SCHEMA_ID)
        self.assertEqual(contracts["ordinary_dimension"], ORDINARY_DIM)
        self.assertEqual(contracts["substrate_dimension"], SUBSTRATE_DIM)
        self.assertEqual(contracts["full_dimension"], FULL_DIM)
        self.assertEqual(self.fixture["hello"]["contracts"], contracts)

    def test_java_python_environment_parity_on_fixture_runs(self):
        for run in self.fixture["scenario_runs"]:
            task = run["task"]
            cond = run["condition"]
            seeds = run["seeds"]
            resets = self.bridge.reset_batch(task, cond, seeds, run["overrides"])
            for got, want in zip(resets, run["reset"]):
                cg, cw = compact(got), want
                self.assertEqual(cg["obs_schema_id"], cw["obs_schema_id"])
                self.assertEqual(len(cg["obs"]), len(cw["obs"]))
                np.testing.assert_allclose(cg["obs"], cw["obs"], rtol=0.0, atol=1e-12)
                self.assertEqual(cg["info"]["hidden_bit"], cw["info"]["hidden_bit"])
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
                    for k in ["hidden_bit", "retention_delta", "contribution_total_impulse",
                              "published_epoch_id", "tick", "distance"]:
                        self.assertEqual(cg["info"].get(k), cw["info"].get(k), msg=f"{task} {cond} {k}")
                    if r.get("done"):
                        active[i] = False

    def test_python_inference_matches_java_infer_fixture(self):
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

    def test_policy_export_inference_parity_on_actual_frozen_checkpoint(self):
        ckpt = PHASE_ROOT / "results" / "checkpoints" / "A_B_SHARED_seed4101.model.json"
        self.assertTrue(ckpt.is_file(), "frozen checkpoint required for export-inference parity")
        doc = load_model_doc(ckpt)
        r = self.bridge.reset_batch("A", "B_SHARED", [930001], None)[0]
        py_probs, py_greedy = policy_probs_greedy(doc, r["obs"])
        java = self.bridge.infer(doc, r["obs"])
        np.testing.assert_allclose(java["probabilities"], py_probs, rtol=0, atol=1e-10)
        np.testing.assert_allclose(java["logits"], forward(
            params_from_doc(doc),
            normalize_obs(np.asarray(r["obs"]), np.asarray(doc["input_offset"]),
                          np.asarray(doc["input_scale"])))[0], rtol=0, atol=1e-10)
        self.assertEqual(int(java["greedy_action"]), py_greedy)

    def test_deterministic_replay_and_invalid_action_handling(self):
        for task, cond in [("A", "B_SHARED"), ("B", "C_DELAYED"), ("D", "D_INTERVENTION"),
                           ("E", "C_WRONG"), ("C", "C_SHUFFLED")]:
            r1 = self.bridge.reset_batch(task, cond, [930100, 930101], None)
            a1 = [1, 1]
            s1 = self.bridge.step_batch(a1, cond, task)
            r2 = self.bridge.reset_batch(task, cond, [930100, 930101], None)
            s2 = self.bridge.step_batch(a1, cond, task)
            for x, y in zip(r1, r2):
                self.assertEqual(x["obs"], y["obs"])
                self.assertEqual(x["info"]["hidden_bit"], y["info"]["hidden_bit"])
            for x, y in zip(s1, s2):
                self.assertEqual(x.get("obs"), y.get("obs"))
                self.assertEqual(x.get("reward"), y.get("reward"))
        # Invalid action is blocked and mapped to safe action, never crashes.
        self.bridge.reset_batch("A", "B_SHARED", [930200], None)
        res = self.bridge.step_batch([-1], "B_SHARED", "A")[0]
        self.assertFalse(res["info"]["action_valid"])
        self.assertEqual(res["info"]["blocked_reason"], "ACTION_OUT_OF_RANGE")
        self.assertEqual(res["info"]["action_effective"], 0)
        self.assertEqual(float(res["reward"]), -1.0)

    def test_java_bridge_rejects_bad_schema_and_batch_requests(self):
        with self.assertRaises(RuntimeError):
            self.bridge.call({"cmd": "reset_batch", "task": "Z", "condition": "B_SHARED", "seeds": [1]})
        with self.assertRaises(RuntimeError):
            self.bridge.call({"cmd": "reset_batch", "task": "A", "condition": "NOT_A_COND", "seeds": [1]})
        self.bridge.reset_batch("A", "B_SHARED", [1, 2], None)
        with self.assertRaises(RuntimeError):
            self.bridge.call({"cmd": "step_batch", "actions": [1]})
        with self.assertRaises(RuntimeError):
            self.bridge.call({"cmd": "unknown_command"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
