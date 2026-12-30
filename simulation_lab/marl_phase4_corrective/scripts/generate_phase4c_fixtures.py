#!/usr/bin/env python3
"""Generate Java-authoritative parity fixtures for the corrective Phase 4 bridge."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from phase4c_core import (
    MODEL_SCHEMA, PHASE_ROOT, REPO_ROOT, JavaBridge, sha256_file,
)

FIXTURE_PATH = PHASE_ROOT / "fixtures" / "corrective_parity_fixtures.json"
PHASE4_ROOT = REPO_ROOT / "simulation_lab" / "marl_phase4"


def compact(res: Dict[str, Any]) -> Dict[str, Any]:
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


def main() -> None:
    bridge = JavaBridge()
    fixture: Dict[str, Any] = {
        "fixture_schema": "utd-phase4-corrective-java-python-parity-fixtures-v1",
        "generated_by": "generate_phase4c_fixtures.py over CorrectiveBridgeCli",
        "hello": bridge.call({"cmd": "hello"}),
        "scenario_runs": [],
        "inference_cases": [],
    }
    try:
        specs = [
            ("D", "B_SHARED", [940001, 940002], [1, 2]),
            ("D", "D_SOURCE_WRONG", [940001], [1, 1]),
            ("D", "D_RELAY_WRONG", [940001], [1, 1]),
            ("D", "D_BOTH_WRONG", [940001], [2, 1]),
            ("D", "C_ABLATION", [940001], [1, 1]),
            ("D", "C_RELAY_CLEARED", [940001], [1, 1]),
            ("D", "C_RELAY_DELAYED", [940001], [1, 1]),
            ("D", "C_RELAY_IRRELEVANT", [940001], [1, 1]),
            ("E", "B_SHARED", [940101], [1]),
            ("E", "E_WRONG_MATCHED", [940101], [1]),
            ("E", "E_ABLATION", [940101], [1]),
            ("E", "E_CLEARED", [940101], [1]),
            ("E", "E_DELAYED", [940101], [1]),
            ("E", "E_IRRELEVANT", [940101], [1]),
            ("E", "E_ABSENT", [940101], [1]),
        ]
        # Deterministic event-present seed for Task E parity coverage.
        e_seeds = []
        for s in range(940100, 940140):
            r = bridge.reset_batch("E", "B_SHARED", [s], {"distance": 1})[0]
            if r["info"].get("hidden_bit") == 1:
                e_seeds.append(s)
                break
        specs = [(t, c, e_seeds if t == "E" else seeds, a) for t, c, seeds, a in specs]
        for task, condition, seeds, action_seq in specs:
            overrides = {"distance": 1} if task == "E" else None
            resets = bridge.reset_batch(task, condition, seeds, overrides)
            reset_compact = [compact(r) for r in resets]
            steps = []
            active = [True] * len(seeds)
            for a in action_seq:
                if not any(active):
                    break
                acts = [a if active[i] else 0 for i in range(len(seeds))]
                sr = bridge.step_batch(acts, condition, task)
                for i, r in enumerate(sr):
                    if active[i]:
                        steps.append({"batch_index": i, "action": a, "result": compact(r)})
                        if r.get("done"):
                            active[i] = False
            fixture["scenario_runs"].append({
                "task": task, "condition": condition, "seeds": seeds,
                "overrides": overrides, "action_seq": action_seq,
                "reset": reset_compact, "steps": steps,
            })
        # Synthetic corrective model inference parity.
        rng = np.random.RandomState(5151)
        dim = 10
        hidden = 5
        synthetic_model = {
            "schema": MODEL_SCHEMA, "schema_version": 1,
            "model_type": "mlp_tanh_linear_softmax", "model_id": "corrective_parity_synthetic",
            "observation_dimension": dim, "action_dimension": 3, "hidden_size": hidden,
            "input_offset": [0.0] * dim,
            "input_scale": [1.0, 1.0, 1.0, 1.0, 100.0, 500.0, 100.0, 500.0, 100.0, 500.0],
            "W1": rng.randn(hidden, dim).tolist(),
            "b1": rng.randn(hidden).tolist(),
            "W2": rng.randn(3, hidden).tolist(),
            "b2": rng.randn(3).tolist(),
            "Wv": rng.randn(hidden).tolist(),
            "bv": [0.0],
        }
        obs_cases = [
            [1.0, 0.0, 0.4, 0.2, 0.01, 0.0, 0.03, 0.001, 0.0005, 0.0],
            [1.0, 0.5, 0.2, 0.9, 0.04, 0.01, 0.02, 0.005, 0.08, 0.02],
            [1.0, 1.0, 0.7, 0.1, 0.0, 0.0, 0.0001, 0.0, 0.03, 0.002],
        ]
        for obs in obs_cases:
            inf = bridge.infer(synthetic_model, obs)
            fixture["inference_cases"].append({
                "kind": "synthetic", "model": synthetic_model, "obs": obs,
                "java_output": {k: inf[k] for k in ["logits", "probabilities", "greedy_action"]},
            })
        # Actual frozen model inference parity: reused Phase4 Task D A1/A2 + corrective Task E B.
        ckpts = [
            ("reused_phase4_task_d_a1", PHASE4_ROOT / "results" / "checkpoints" / "D_B_SHARED_seed4101_A1.model.json", "D"),
            ("reused_phase4_task_d_a2", PHASE4_ROOT / "results" / "checkpoints" / "D_B_SHARED_seed4101_A2.model.json", "D"),
            ("corrective_task_e", PHASE_ROOT / "results" / "checkpoints" / "E_B_SHARED_seed6101.model.json", "E"),
        ]
        for kind, ckpt, task in ckpts:
            doc = json.loads(ckpt.read_text(encoding="utf-8"))
            if task == "D":
                reset = bridge.reset_batch("D", "B_SHARED", [940999], None)[0]
                obs = reset["obs"]
            else:
                reset = bridge.reset_batch("E", "B_SHARED", [e_seeds[0]], {"distance": 1})[0]
                obs = reset["obs"]
            inf = bridge.infer(doc, obs)
            fixture["inference_cases"].append({
                "kind": kind,
                "model_path": str(ckpt.relative_to(REPO_ROOT)),
                "model_sha256": sha256_file(ckpt),
                "model": doc, "obs": obs,
                "java_output": {k: inf[k] for k in ["logits", "probabilities", "greedy_action"]},
            })
    finally:
        bridge.close()
    FIXTURE_PATH.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE_PATH.write_text(json.dumps(fixture, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"[fixtures] wrote {FIXTURE_PATH} sha256={sha256_file(FIXTURE_PATH)}")


if __name__ == "__main__":
    main()
