#!/usr/bin/env python3
"""Deterministic training and environment reproducibility checks."""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from combat_env import CombatEnv  # noqa: E402
from phase2_core import load_trace_bank  # noqa: E402
from train_policy import train  # noqa: E402


def main() -> int:
    base_config = {
        "episodes": 8,
        "batch_episodes": 4,
        "hidden_size": 8,
        "gamma": 0.97,
        "gae_lambda": 0.95,
        "learning_rate": 0.002,
        "entropy_coef": 0.01,
        "value_coef": 0.5,
        "ppo_epochs": 1,
        "ppo_clip_eps": 0.2,
        "minibatch_size": 16,
        "grad_clip_norm": 5.0,
        "max_steps": 90,
        "training_trace_file": "simulation_lab/marl_phase2/substrate_traces/train_traces.json",
    }
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        s1 = train("B", 4242, base_config, root / "o1", root / "c1",
                   "configs/training_config.json", quiet=True)
        s2 = train("B", 4242, base_config, root / "o2", root / "c2",
                   "configs/training_config.json", quiet=True)
        s3 = train("B", 4243, base_config, root / "o3", root / "c3",
                   "configs/training_config.json", quiet=True)
        m1 = Path(s1["model_path"]).read_bytes()
        m2 = Path(s2["model_path"]).read_bytes()
        m3 = Path(s3["model_path"]).read_bytes()
        assert m1 == m2, "same seed/config must reproduce byte-identical model"
        assert m1 != m3, "different seed should produce different model"
        assert s1["summary"] == s2["summary"] if "summary" in s1 else True
        assert s1["model_sha256"] == s2["model_sha256"]
        assert s1["steps_total"] == s2["steps_total"]
        log1 = json.loads((root / "o1/B_seed4242.training.json").read_text())
        log2 = json.loads((root / "o2/B_seed4242.training.json").read_text())
        assert log1["episodes"] == log2["episodes"]
        assert [e["total_reward"] for e in log1["episodes"]] == [
            e["total_reward"] for e in log2["episodes"]]
        # Environment determinism under same actions.
        traces = load_trace_bank(
            HERE.parent / "substrate_traces/train_traces.json")["traces"]
        def rollout():
            env = CombatEnv(traces, condition="B")
            obs = env.reset(seed=999, trace_index=2, trace_offset=0)
            seq = []
            done = False
            i = 0
            while not done:
                a = i % 7
                obs, r, done, info = env.step(a)
                seq.append((round(r, 12), info["status"], info["effective_action"],
                            round(info["distance"], 12)))
                i += 1
            return seq
        assert rollout() == rollout()
        # Invalid config negative episodes rejected by loop/no-op? ensure explicit.
    print("Training/environment reproducibility PASS: identical seed byte-identical, "
          "different seed differs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
