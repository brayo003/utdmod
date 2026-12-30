#!/usr/bin/env python3
"""Self-tests for the frozen artifact, provenance and Python reference."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PHASE_ROOT = HERE.parent
REPO_ROOT = PHASE_ROOT.parents[1]
sys.path.insert(0, str(HERE))

import reference_inference as ref  # noqa: E402

EXPECTED_SOURCE_SHA = "0123eaf4dd9d0f62597ef48c448e398e695557e565cb73c3bd14888f9e6a7bdc"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    prov = json.loads((PHASE_ROOT / "artifacts/provenance.json").read_text())
    src = REPO_ROOT / prov["source"]["path"]
    assert sha(src) == EXPECTED_SOURCE_SHA == prov["source"]["sha256"]
    for item in prov["artifacts"]:
        p = REPO_ROOT / item["path"]
        assert sha(p) == item["sha256"], item["path"]
    res = REPO_ROOT / prov["java_resource"]["path"]
    art = PHASE_ROOT / "artifacts/receiver_seed2000_B.model.json"
    assert res.read_bytes() == art.read_bytes()
    assert sha(res) == prov["java_resource"]["sha256"]

    model = ref.load_model()
    assert model["observation_dimension"] == 32
    assert model["direction_head_size"] == 4
    assert model["exploit_head_size"] == 2
    assert len(model["weights_direction"]) == 4
    assert len(model["weights_direction"][0]) == 32
    assert len(model["weights_exploit"]) == 2
    assert len(model["weights_exploit"][0]) == 32
    assert model["metadata"]["training_seed"] == 2000
    assert model["metadata"]["condition"] == "B"

    # Determinism and failure handling.
    obs = [0.01 * i for i in range(32)]
    a = ref.infer(model, obs)
    b = ref.infer(model, obs)
    assert a == b
    try:
        ref.infer(model, [float("nan")] * 32)
        raise AssertionError("non-finite observation must be rejected")
    except ValueError:
        pass
    try:
        ref.infer(model, [0.0] * 31)
        raise AssertionError("wrong dimension must be rejected")
    except ValueError:
        pass

    # Independent helper parity with corpus.
    corpus = json.loads((PHASE_ROOT / "corpus/reference_corpus.json").read_text())
    tol = corpus["tolerance"]
    assert len(corpus["recovered_model_cases"]) >= 20
    for case in corpus["recovered_model_cases"]:
        out = ref.infer(model, case["observation"])
        assert out["dir_action"] == case["dir_action"]
        assert out["exploit_action"] == case["exploit_action"]
        assert all(abs(x - y) <= tol for x, y in zip(out["dir_probabilities"], case["dir_probabilities"]))
        assert all(abs(x - y) <= tol for x, y in zip(out["exploit_probabilities"], case["exploit_probabilities"]))
    print("artifact/provenance/reference tests PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
