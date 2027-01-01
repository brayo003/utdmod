#!/usr/bin/env python3
"""Check exact Python/Java Phase 9 inference parity on the bundled model."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from phase9_core import (
    PHASE_ROOT, REPO_ROOT, BridgeClient, classpath, infer_doc, load_model_doc,
    sha256_file, softmax,
)

SCRIPT_VERSION = "phase9-parity-v1"


def main() -> None:
    model_path = REPO_ROOT / "src" / "main" / "resources" / "com" / "utdmod" / "marl" \
        / "phase9" / "phase9_primary.model.json"
    doc = load_model_doc(model_path)
    rng = np.random.RandomState(9400001)
    observations = []
    # Deterministic synthetic observations spanning ordinary/substrate/UTD ranges.
    for _ in range(200):
        obs = rng.uniform(-1.0, 1.0, size=85).astype(np.float64)
        observations.append(obs)
    # Add structured rows from actual eval episodes if present.
    raw_dir = PHASE_ROOT / "raw_telemetry"
    raw_files = sorted(raw_dir.glob("primary_eval_FULL_*.jsonl"))
    for rf in raw_files[:1]:
        for line in rf.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            # b_obs is not stored in eval raw rows; use diagnostics only? skip.
        break
    bridge = BridgeClient(classpath())
    mismatches = 0
    max_prob_diff = 0.0
    max_value_diff = 0.0
    action_mismatches = 0
    examples = []
    try:
        for i, obs in enumerate(observations):
            py = infer_doc(doc, obs)
            java = bridge.infer(doc, obs)
            pyd = [float(v) for v in py["probabilities"]]
            jd = [float(v) for v in java["probabilities"]]
            prob_diff = max(abs(a - b) for a, b in zip(pyd, jd))
            value_diff = abs(float(py["value"]) - float(java["value"]))
            max_prob_diff = max(max_prob_diff, prob_diff)
            max_value_diff = max(max_value_diff, value_diff)
            if int(py["action"]) != int(java["action"]):
                action_mismatches += 1
            if prob_diff > 1e-12 or value_diff > 1e-12:
                mismatches += 1
            if i < 3:
                examples.append({
                    "index": i,
                    "python_action": int(py["action"]),
                    "java_action": int(java["action"]),
                    "python_value": float(py["value"]),
                    "java_value": float(java["value"]),
                    "max_prob_diff": prob_diff,
                    "python_probs": pyd,
                    "java_probs": jd,
                })
    finally:
        bridge.close()
    out = {
        "schema": "utd-phase9-inference-parity-v1",
        "script_version": SCRIPT_VERSION,
        "completed_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model_path": str(model_path),
        "model_sha256": sha256_file(model_path),
        "model_id": doc["model_id"],
        "model_version": doc["model_version"],
        "parameters_sha256": doc["parameters_sha256"],
        "samples": len(observations),
        "action_mismatches": action_mismatches,
        "rows_exceeding_tolerance": mismatches,
        "max_probability_abs_diff": max_prob_diff,
        "max_value_abs_diff": max_value_diff,
        "tolerance": 1e-12,
        "passed": mismatches == 0 and action_mismatches == 0,
        "examples": examples,
    }
    out_path = PHASE_ROOT / "eval" / "inference_parity.json"
    out_path.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in (
        "samples", "action_mismatches", "rows_exceeding_tolerance",
        "max_probability_abs_diff", "max_value_abs_diff", "passed")}, indent=2))
    if not out["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
