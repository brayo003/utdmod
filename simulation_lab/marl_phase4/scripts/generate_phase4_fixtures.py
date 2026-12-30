#!/usr/bin/env python3
"""Generate Java-authoritative parity fixtures for Phase 4 bridge and inference parity tests."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from phase4_core import (
    PHASE_ROOT, TASKS, JavaBridge, forward, normalize_obs, params_from_doc, policy_probs_greedy,
    sha256_file, softmax,
)

FIXTURE_PATH = PHASE_ROOT / "fixtures" / "phase4_parity_fixtures.json"


def compact(res: Dict[str, Any]) -> Dict[str, Any]:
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


def main() -> None:
    bridge = JavaBridge()
    fixture: Dict[str, Any] = {
        "fixture_schema": "utd-phase4-java-python-parity-fixtures-v1",
        "generated_by": "generate_phase4_fixtures.py over Phase4BridgeCli",
        "hello": bridge.call({"cmd": "hello"}),
        "scenario_runs": [],
        "inference_cases": [],
    }
    try:
        specs = [
            ("A", "B_SHARED", [920001, 920002], [1, 1]),
            ("A", "A_BASELINE", [920001], [1]),
            ("A", "C_ABLATION", [920001], [1]),
            ("A", "C_DELAYED", [920001], [1]),
            ("B", "B_SHARED", [920101, 920102], [1]),
            ("C", "B_SHARED", [920201], [1, 1, 1, 1, 1, 1, 1]),
            ("D", "B_SHARED", [920301, 920302], [1, 2]),
            ("E", "B_SHARED", [920401], [1]),
        ]
        for task, condition, seeds, action_seq in specs:
            overrides = {"distance": 0} if task == "E" else None
            if task == "E":
                # choose one event-present seed via scan for deterministic parity coverage
                found = []
                for s in range(920400, 920430):
                    r = bridge.reset_batch(task, condition, [s], {"distance": 0})[0]
                    if r["info"].get("hidden_bit") == 1:
                        found.append(s)
                        break
                seeds = found or seeds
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

        # Inference parity fixtures: deterministic synthetic model + actual frozen model.
        rng = np.random.RandomState(4242)
        dim = 10
        hidden = 5
        synthetic_model = {
            "schema": "utd-marl-phase4-model-v1", "schema_version": 1,
            "model_type": "mlp_tanh_linear_softmax", "model_id": "parity_fixture_synthetic",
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
            [1.0, 0.0, 0.7, 0.1, 0.0, 0.0, 0.0001, 0.0, 0.03, 0.002],
        ]
        for obs in obs_cases:
            inf = bridge.infer(synthetic_model, obs)
            fixture["inference_cases"].append({
                "kind": "synthetic", "model": synthetic_model, "obs": obs,
                "java_output": {k: inf[k] for k in ["logits", "probabilities", "greedy_action"]},
            })
        ckpt = PHASE_ROOT / "results" / "checkpoints" / "A_B_SHARED_seed4101.model.json"
        if ckpt.is_file():
            doc = json.loads(ckpt.read_text(encoding="utf-8"))
            reset = bridge.reset_batch("A", "B_SHARED", [920999], None)[0]
            obs = reset["obs"]
            inf = bridge.infer(doc, obs)
            fixture["inference_cases"].append({
                "kind": "frozen_checkpoint",
                "model_path": str(ckpt.relative_to(PHASE_ROOT)),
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
