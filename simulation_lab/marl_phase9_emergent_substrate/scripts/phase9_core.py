#!/usr/bin/env python3
"""Phase 9 shared contracts, Java bridge client and NumPy policy model.

Python NEVER evolves UTD substrate state and NEVER reimplements substrate equations.
All substrate/contribution/ledger/publication/observation steps are performed by the
Java-authoritative Phase 9 bridge (real ChunkTensionData, SubstrateEventSink via
SkeletonContributionService, and Phase9ObservationAdapter).
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

PHASE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PHASE_ROOT.parents[1]

OBS_SCHEMA = "utd-minecraft-skeleton-phase9-full-obs-v1"
ACTION_SCHEMA = "utd-minecraft-skeleton-action-v1"
MODEL_SCHEMA = "utd-marl-phase9-model-v1"
MODEL_SCHEMA_VERSION = 1
MODEL_TYPE = "mlp_tanh_linear_softmax"

FULL_DIM = 85
ORDINARY_DIM = 18
SUBSTRATE_OFFSET = 18
SUBSTRATE_DIM = 32
PRESENCE_OFFSET = 50
PRESENCE_DIM = 5
BASE_DIM = 55
UTD_OFFSET = 55
UTD_BLOCKS = 5
UTD_FEATURES = 6
UTD_DIM = 30
UTD_FEATURE_NAMES = [
    "published_activation", "published_memory", "other_contribution_total",
    "other_threat_magnitude", "other_target_magnitude", "other_engagement_magnitude",
]
BLOCK_NAMES = ["SELF", "N", "S", "W", "E"]
ACTION_NAMES = ["HOLD", "APPROACH", "RETREAT", "REPOSITION", "AIM", "FIRE", "EVADE"]
CONDITIONS = [
    "FULL", "ORDINARY_ONLY", "LEDGER_ONLY", "SUBSTRATE_ONLY", "SUBSTRATE_DISABLED",
    "SPATIALLY_SCRAMBLED", "SPATIAL_REVERSAL", "FROZEN_SUBSTRATE", "EXPIRY_DECAY",
]
LAYOUTS = ["default", "translated", "rotated"]


def sha256_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def utd_index(block: int, feature: int) -> int:
    return UTD_OFFSET + block * UTD_FEATURES + feature


def softmax(logits: Sequence[float], clip_value: float = 60.0) -> np.ndarray:
    vals = np.asarray(logits, dtype=np.float64)
    if vals.ndim not in (1, 2):
        raise ValueError("logits must be 1-D or 2-D")
    m = np.max(vals, axis=-1, keepdims=True)
    shifted = np.clip(vals - m, -clip_value, clip_value)
    exps = np.exp(shifted)
    total = np.sum(exps, axis=-1, keepdims=True)
    if not np.all(np.isfinite(total)) or np.any(total <= 0.0):
        raise ValueError("invalid softmax denominator")
    return exps / total


def argmax_lowest(values: Sequence[float]) -> int:
    arr = np.asarray(values, dtype=np.float64)
    best = 0
    for i in range(1, len(arr)):
        if arr[i] > arr[best]:
            best = i
    return int(best)


def init_model(input_dim: int, hidden: int, seed: int) -> Dict[str, np.ndarray]:
    rng = np.random.RandomState(seed)
    return {
        "W1": rng.normal(0.0, math.sqrt(1.0 / max(1, input_dim)), size=(hidden, input_dim)).astype(np.float64),
        "b1": np.zeros(hidden, dtype=np.float64),
        "W2": rng.normal(0.0, math.sqrt(0.05 / max(1, hidden)), size=(7, hidden)).astype(np.float64),
        "b2": np.zeros(7, dtype=np.float64),
        "Wv": rng.normal(0.0, math.sqrt(0.5 / max(1, hidden)), size=(hidden,)).astype(np.float64),
        "bv": np.asarray([0.0], dtype=np.float64),
    }


def forward_batch(model: Dict[str, np.ndarray], obs: np.ndarray,
                  offset: np.ndarray, scale: np.ndarray) -> Dict[str, np.ndarray]:
    x = (np.asarray(obs, dtype=np.float64) - offset) * scale
    h = np.tanh(x @ model["W1"].T + model["b1"])
    logits = h @ model["W2"].T + model["b2"]
    value = h @ model["Wv"] + model["bv"][0]
    if not (np.all(np.isfinite(logits)) and np.all(np.isfinite(value))):
        raise ValueError("non-finite model output")
    return {"hidden": h, "logits": logits, "value": value}


def forward_one(model: Dict[str, np.ndarray], obs: np.ndarray,
                offset: np.ndarray, scale: np.ndarray) -> Dict[str, Any]:
    out = forward_batch(model, np.asarray(obs, dtype=np.float64)[None, :], offset, scale)
    logits = out["logits"][0]
    probs = softmax(logits)
    return {
        "logits": logits,
        "probabilities": probs,
        "action": argmax_lowest(logits),
        "value": float(out["value"][0]),
    }


def sample_actions(probs: np.ndarray, rng: np.random.RandomState) -> np.ndarray:
    n = probs.shape[0]
    out = np.zeros(n, dtype=np.int64)
    for i in range(n):
        p = probs[i] / np.sum(probs[i])
        out[i] = int(rng.choice(len(p), p=p))
    return out


def model_to_doc(model: Dict[str, np.ndarray], offset: np.ndarray, scale: np.ndarray,
                 model_id: str, model_version: str, hidden: int, training_seed: int,
                 condition: str, selection_rationale: str,
                 metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    doc: Dict[str, Any] = {
        "schema": MODEL_SCHEMA,
        "schema_version": MODEL_SCHEMA_VERSION,
        "model_type": MODEL_TYPE,
        "model_id": model_id,
        "model_version": model_version,
        "observation_schema_id": OBS_SCHEMA,
        "action_schema_id": ACTION_SCHEMA,
        "observation_dimension": FULL_DIM,
        "hidden_size": int(hidden),
        "numeric_dtype": "float64",
        "output_selection": {
            "method": "greedy_argmax_lowest_index_tie_break",
            "probabilities": "softmax_with_max_shift_and_60_clip",
            "action_ids": ACTION_NAMES,
        },
        "input_offset": [float(v) for v in offset],
        "input_scale": [float(v) for v in scale],
        "W1": model["W1"].tolist(),
        "b1": model["b1"].tolist(),
        "W2": model["W2"].tolist(),
        "b2": model["b2"].tolist(),
        "Wv": model["Wv"].tolist(),
        "bv": [float(model["bv"][0])],
        "selection_rationale": selection_rationale,
        "metadata": {"training_seed": int(training_seed), "condition": condition,
                     **(metadata or {})},
    }
    # Deterministic parameter hash independent of pretty-print formatting.
    params = {
        "input_offset": doc["input_offset"], "input_scale": doc["input_scale"],
        "W1": doc["W1"], "b1": doc["b1"], "W2": doc["W2"], "b2": doc["b2"],
        "Wv": doc["Wv"], "bv": doc["bv"],
    }
    import hashlib
    doc["parameters_sha256"] = hashlib.sha256(
        json.dumps(params, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return doc


def validate_model_doc(doc: Dict[str, Any]) -> None:
    if doc.get("schema") != MODEL_SCHEMA:
        raise ValueError("bad model schema")
    if doc.get("schema_version") != MODEL_SCHEMA_VERSION:
        raise ValueError("bad model schema_version")
    if doc.get("model_type") != MODEL_TYPE:
        raise ValueError("bad model_type")
    if doc.get("observation_schema_id") != OBS_SCHEMA:
        raise ValueError("observation schema mismatch")
    if int(doc.get("observation_dimension", -1)) != FULL_DIM:
        raise ValueError("observation dimension mismatch")
    if doc.get("action_schema_id") != ACTION_SCHEMA:
        raise ValueError("action schema mismatch")
    hidden = int(doc.get("hidden_size", -1))
    if hidden <= 0:
        raise ValueError("invalid hidden_size")
    expected = {
        "W1": (hidden, FULL_DIM), "b1": (hidden,), "W2": (7, hidden),
        "b2": (7,), "Wv": (hidden,), "bv": (1,),
        "input_offset": (FULL_DIM,), "input_scale": (FULL_DIM,),
    }
    for key, shape in expected.items():
        arr = np.asarray(doc.get(key), dtype=np.float64)
        if arr.shape != shape:
            raise ValueError(f"{key} shape {arr.shape} != {shape}")
        if not np.all(np.isfinite(arr)):
            raise ValueError(f"{key} non-finite")
    if not doc.get("parameters_sha256"):
        raise ValueError("missing parameters_sha256")


def load_model_doc(path: Path) -> Dict[str, Any]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_model_doc(doc)
    return doc


def model_from_doc(doc: Dict[str, Any]) -> Dict[str, np.ndarray]:
    validate_model_doc(doc)
    return {
        "W1": np.asarray(doc["W1"], dtype=np.float64),
        "b1": np.asarray(doc["b1"], dtype=np.float64),
        "W2": np.asarray(doc["W2"], dtype=np.float64),
        "b2": np.asarray(doc["b2"], dtype=np.float64),
        "Wv": np.asarray(doc["Wv"], dtype=np.float64),
        "bv": np.asarray(doc["bv"], dtype=np.float64),
    }


def infer_doc(doc: Dict[str, Any], obs: Sequence[float]) -> Dict[str, Any]:
    validate_model_doc(doc)
    model = model_from_doc(doc)
    offset = np.asarray(doc["input_offset"], dtype=np.float64)
    scale = np.asarray(doc["input_scale"], dtype=np.float64)
    return forward_one(model, np.asarray(obs, dtype=np.float64), offset, scale)


class BridgeClient:
    """JSON-lines client for the Java Phase 9 bridge process."""

    def __init__(self, classpath: str):
        self.proc = subprocess.Popen(
            ["java", "-Xmx2g", "-cp", classpath, "com.utdmod.marl.phase9.Phase9BridgeCli"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.call({"cmd": "hello"})

    def call(self, obj: Dict[str, Any]) -> Dict[str, Any]:
        assert self.proc.stdin is not None and self.proc.stdout is not None
        self.proc.stdin.write(json.dumps(obj) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError("bridge process terminated: " + err[-2000:])
        res = json.loads(line)
        if not res.get("ok"):
            raise RuntimeError("bridge error: " + str(res.get("error")))
        return res

    def reset_batch(self, condition: str, seeds: Sequence[int],
                    layout: str = "default", delay_steps: int = 0) -> List[Dict[str, Any]]:
        res = self.call({"cmd": "reset_batch", "condition": condition,
                         "seeds": [int(s) for s in seeds], "layout": layout,
                         "delay_steps": int(delay_steps)})
        return res["results"]

    def step_a_batch(self, a_actions: Sequence[int]) -> List[Dict[str, Any]]:
        res = self.call({"cmd": "step_a_batch",
                         "actions": [{"a_action": int(a)} for a in a_actions]})
        return res["results"]

    def step_b_batch(self, b_actions: Sequence[int]) -> List[Dict[str, Any]]:
        res = self.call({"cmd": "step_b_batch",
                         "actions": [{"b_action": int(b)} for b in b_actions]})
        return res["results"]

    def step_batch(self, a_actions: Sequence[int], b_actions: Sequence[int]) -> List[Dict[str, Any]]:
        res = self.call({"cmd": "step_batch",
                         "actions": [{"a_action": int(a), "b_action": int(b)}
                                     for a, b in zip(a_actions, b_actions)]})
        return res["results"]

    def infer(self, model_doc: Dict[str, Any], obs: Sequence[float]) -> Dict[str, Any]:
        return self.call({"cmd": "infer", "model": model_doc, "obs": [float(v) for v in obs]})

    def close(self) -> None:
        try:
            if self.proc.poll() is None:
                self.call({"cmd": "shutdown"})
        except Exception:
            pass
        try:
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


def classpath() -> str:
    path = REPO_ROOT / "build" / "phase9-classpath.txt"
    if not path.is_file():
        raise FileNotFoundError(f"Phase 9 classpath file missing: {path}")
    return path.read_text(encoding="utf-8").strip()
