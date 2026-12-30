#!/usr/bin/env python3
"""Independent pure-Python reference inference for the frozen Phase 2 policy.

Intentionally does not import the training code. Used to cross-check the
deterministic parity corpus and Java inference implementation.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Sequence

PHASE_ROOT = Path(__file__).resolve().parent.parent
ARTIFACT = PHASE_ROOT / "artifacts/phase2_B_seed2001.model.json"
CORPUS = PHASE_ROOT / "corpus/reference_corpus.json"

FULL_SCHEMA = "utd-minecraft-skeleton-phase2-full-obs-v1"
COMBAT_SCHEMA = "utd-minecraft-skeleton-phase2-combat-obs-v1"
ACTION_SCHEMA = "utd-minecraft-skeleton-action-v1"
CLIP = 60.0


class InferenceError(ValueError):
    pass


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_model(doc: Dict[str, Any]) -> None:
    if doc.get("schema") != "utd-marl-phase2-model-v1" or doc.get("schema_version") != 1:
        raise InferenceError("bad model schema")
    if doc.get("model_type") != "mlp_tanh_linear_softmax":
        raise InferenceError("bad model type")
    if doc.get("action_schema_id") != ACTION_SCHEMA:
        raise InferenceError("bad action schema")
    schema = doc.get("observation_schema_id")
    dim = int(doc.get("observation_dimension", -1))
    if schema == FULL_SCHEMA and dim != 55:
        raise InferenceError("full schema dimension mismatch")
    if schema == COMBAT_SCHEMA and dim != 18:
        raise InferenceError("combat schema dimension mismatch")
    if schema not in (FULL_SCHEMA, COMBAT_SCHEMA):
        raise InferenceError("unknown observation schema")
    hidden = int(doc.get("hidden_size", -1))
    if hidden <= 0:
        raise InferenceError("bad hidden size")
    shapes = {
        "W1": (hidden, dim), "b1": (hidden,), "W2": (7, hidden), "b2": (7,),
        "Wv": (hidden,), "bv": (1,), "input_offset": (dim,), "input_scale": (dim,),
    }
    for key, shape in shapes.items():
        arr = doc.get(key)
        if not isinstance(arr, list):
            raise InferenceError(f"missing array {key}")
        if key in ("b1", "b2", "Wv", "bv", "input_offset", "input_scale"):
            if len(arr) != shape[0]:
                raise InferenceError(f"bad shape {key}")
            vals = arr
        else:
            if len(arr) != shape[0]:
                raise InferenceError(f"bad rows {key}")
            for row in arr:
                if not isinstance(row, list) or len(row) != shape[1]:
                    raise InferenceError(f"bad cols {key}")
            vals = [v for row in arr for v in row]
        for v in vals:
            if not isinstance(v, (int, float)) or not math.isfinite(float(v)):
                raise InferenceError(f"non-finite parameter in {key}")


def softmax(logits: Sequence[float]) -> List[float]:
    values = [float(v) for v in logits]
    if not values or not all(math.isfinite(v) for v in values):
        raise InferenceError("non-finite logits")
    m = max(values)
    exps = [math.exp(max(-CLIP, min(CLIP, v - m))) for v in values]
    total = sum(exps)
    if not (total > 0.0) or not math.isfinite(total):
        raise InferenceError("invalid softmax denominator")
    out = [e / total for e in exps]
    if not all(math.isfinite(p) for p in out):
        raise InferenceError("non-finite probability")
    return out


def infer(model: Dict[str, Any], observation: Sequence[float],
          schema_id: str | None = None) -> Dict[str, Any]:
    validate_model(model)
    if schema_id is None:
        schema_id = model["observation_schema_id"]
    if schema_id != model["observation_schema_id"]:
        raise InferenceError("observation schema mismatch")
    dim = int(model["observation_dimension"])
    if not isinstance(observation, (list, tuple)):
        raise InferenceError("observation must be a sequence")
    if len(observation) != dim:
        raise InferenceError(f"expected {dim}-D observation, got {len(observation)}")
    obs = []
    for v in observation:
        if not isinstance(v, (int, float)) or not math.isfinite(float(v)):
            raise InferenceError("non-finite observation")
        obs.append(float(v))
    offset = [float(v) for v in model["input_offset"]]
    scale = [float(v) for v in model["input_scale"]]
    x = [(obs[i] - offset[i]) * scale[i] for i in range(dim)]
    W1 = model["W1"]
    b1 = model["b1"]
    hidden = int(model["hidden_size"])
    h = []
    for r in range(hidden):
        acc = 0.0
        row = W1[r]
        for c in range(dim):
            acc += float(row[c]) * x[c]
        acc += float(b1[r])
        h.append(math.tanh(acc))
    logits = []
    for r in range(7):
        acc = 0.0
        row = model["W2"][r]
        for c in range(hidden):
            acc += float(row[c]) * h[c]
        acc += float(model["b2"][r])
        logits.append(acc)
    if not all(math.isfinite(v) for v in logits):
        raise InferenceError("non-finite logits")
    value = sum(float(model["Wv"][c]) * h[c] for c in range(hidden)) + float(model["bv"][0])
    if not math.isfinite(value):
        raise InferenceError("non-finite value")
    probs = softmax(logits)
    action = 0
    best = probs[0]
    for i in range(1, 7):
        if probs[i] > best:
            action = i
            best = probs[i]
    return {
        "logits": logits,
        "probabilities": probs,
        "action": action,
        "value": value,
    }


def main() -> int:
    model = load_json(ARTIFACT)
    corpus = load_json(CORPUS)
    if corpus["model_artifact_sha256"] != __import__("hashlib").sha256(
            ARTIFACT.read_bytes()).hexdigest():
        raise SystemExit("artifact SHA mismatch vs corpus")
    tol = float(corpus["tolerance"])
    rel_tol = float(corpus["logit_relative_tolerance"])
    checked = 0
    for case in corpus["valid_cases"]:
        out = infer(model, case["observation"], case.get("schema_id"))
        exp = case["expected"]
        for gp, wp in zip(out["probabilities"], exp["probabilities"]):
            if abs(gp - wp) > tol:
                raise SystemExit(f"{case['name']} probability mismatch {gp} vs {wp}")
        for gl, wl in zip(out["logits"], exp["logits"]):
            if abs(gl - wl) > max(tol, abs(wl) * rel_tol):
                raise SystemExit(f"{case['name']} logit mismatch {gl} vs {wl}")
        if abs(out["value"] - exp["value"]) > max(tol, abs(exp["value"]) * rel_tol):
            raise SystemExit(f"{case['name']} value mismatch")
        if out["action"] != exp["action"]:
            raise SystemExit(f"{case['name']} action mismatch {out['action']} vs {exp['action']}")
        checked += 1
    tie_model = json.loads(json.dumps(model))
    tie_model["W2"] = corpus["tie_fixture_override"]["W2"]
    tie_model["b2"] = corpus["tie_fixture_override"]["b2"]
    for case in corpus["tie_fixture_cases"]:
        out = infer(tie_model, case["observation"])
        if out["action"] != 0:
            raise SystemExit(f"{case['name']} tie did not choose lowest action id")
        if abs(out["action"] - case["expected"]["action"]) != 0:
            raise SystemExit(f"{case['name']} tie mismatch")
        checked += 1
    for case in corpus["invalid_cases"]:
        schema = case.get("schema_id")
        try:
            infer(model, case["observation"], schema)
        except InferenceError:
            checked += 1
            continue
        raise SystemExit(f"invalid case was accepted: {case['name']}")
    print(f"Python reference Phase 2 PASS: {checked} cases, tol={tol:g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
