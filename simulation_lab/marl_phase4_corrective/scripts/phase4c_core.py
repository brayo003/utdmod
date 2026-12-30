#!/usr/bin/env python3
"""Phase 4 Corrective versioned contracts, Java bridge client, transforms and NumPy policy model.

Python NEVER evolves a UTD substrate. All substrate state is evolved by the Java
ChunkTensionData path behind Phase4BridgeCli; Python consumes published observations only.
"""
from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

PHASE_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = PHASE_ROOT.parents[1]
CLASS_PATH_FILE = REPO_ROOT / "build" / "phase4-corrective-classpath.txt"

IMPLEMENTATION_VERSION = "utd-marl-phase4-corrective-v1"
OBS_SCHEMA_ID = "utd-phase4-agent-obs-v1"
ACTION_SCHEMA_ID = "utd-phase4-action-v1"
TELEMETRY_SCHEMA_ID = "utd-phase4-corrective-telemetry-v1"
MODEL_SCHEMA = "utd-marl-phase4-corrective-model-v1"
MODEL_SCHEMA_VERSION = 1
MODEL_TYPE = "mlp_tanh_linear_softmax"

ORDINARY_DIM = 4
SUBSTRATE_DIM = 6
FULL_DIM = ORDINARY_DIM + SUBSTRATE_DIM
ACTION_DIM = 3
ORDINARY_FEATURES = [
    "role_is_receiver", "phase_norm", "public_cue_a", "public_noise",
]
SUBSTRATE_FEATURES = [
    "self_activation", "self_memory", "west_activation", "west_memory",
    "east_activation", "east_memory",
]
TASKS = ["D", "E"]
LEGACY_MODEL_SCHEMA = "utd-marl-phase4-model-v1"
TRAINING_CONDITIONS = ["B_SHARED"]
TASK_D_CONDITIONS = [
    "B_SHARED", "D_SOURCE_WRONG", "D_RELAY_WRONG", "D_BOTH_WRONG",
    "C_ABLATION", "C_RELAY_CLEARED", "C_RELAY_DELAYED", "C_RELAY_IRRELEVANT",
]
TASK_E_CONDITIONS = [
    "B_SHARED", "E_WRONG_MATCHED", "E_ABLATION", "E_CLEARED",
    "E_DELAYED", "E_IRRELEVANT", "E_ABSENT",
]
EVALUATION_CONDITIONS = sorted(set(TASK_D_CONDITIONS + TASK_E_CONDITIONS))
CONDITIONS_BY_TASK = {"D": TASK_D_CONDITIONS, "E": TASK_E_CONDITIONS}
ACTION_NAMES = {
    "D0": ["NOOP", "RELAY_0", "RELAY_1"],
    "D1": ["NOOP", "CHOOSE_0", "CHOOSE_1"],
    "E": ["NOOP", "INVESTIGATE", "RETURN"],
}


def sha256_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha256_json(obj: Any) -> str:
    import hashlib
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def obs_dimension(condition: str) -> int:
    return ORDINARY_DIM if condition == "A_BASELINE" else FULL_DIM


def action_names(task: str, phase: int) -> List[str]:
    if task == "D":
        return ACTION_NAMES["D0" if phase == 0 else "D1"]
    return ACTION_NAMES[task]


def validate_observation(result: Dict[str, Any], condition: str, task: str) -> None:
    if result.get("obs_schema_id") != OBS_SCHEMA_ID:
        raise ValueError(f"observation schema mismatch: {result.get('obs_schema_id')}")
    if result.get("action_schema_id") != ACTION_SCHEMA_ID:
        raise ValueError(f"action schema mismatch: {result.get('action_schema_id')}")
    obs = result.get("obs")
    dim = obs_dimension(condition)
    if not isinstance(obs, list) or len(obs) != dim:
        raise ValueError(f"observation dimension mismatch: expected {dim}, got {None if not isinstance(obs, list) else len(obs)}")
    if not all(isinstance(v, (int, float)) and math.isfinite(float(v)) for v in obs):
        raise ValueError("non-finite observation")
    names = action_names(task, int(result.get("phase", 0)))
    if result.get("action_names") != names:
        raise ValueError(f"action names mismatch: {result.get('action_names')} != {names}")


def ensure_classpath() -> str:
    if CLASS_PATH_FILE.is_file():
        cp = CLASS_PATH_FILE.read_text(encoding="utf-8").strip()
        if cp:
            return cp
    subprocess.run(
        ["./gradlew", "writePhase4CorrectiveClasspath", "--offline", "--console=plain", "-q"],
        cwd=str(REPO_ROOT), check=True,
    )
    cp = CLASS_PATH_FILE.read_text(encoding="utf-8").strip()
    if not cp:
        raise RuntimeError("Phase 4 Corrective Java classpath is empty")
    return cp


class JavaBridge:
    """Persistent JSON-lines Java-authoritative harness client."""

    def __init__(self, verify: bool = True):
        cp = ensure_classpath()
        self.proc = subprocess.Popen(
            ["java", "-cp", cp, "com.utdmod.marl.phase4corrective.CorrectiveBridgeCli"],
            cwd=str(REPO_ROOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, bufsize=1,
        )
        self.closed = False
        if verify:
            hello = self.call({"cmd": "hello"})
            c = hello["contracts"]
            if c.get("implementation_version") != IMPLEMENTATION_VERSION:
                raise RuntimeError(f"Java/Python implementation version mismatch: {c.get('implementation_version')}")
            if c.get("observation_schema_id") != OBS_SCHEMA_ID or c.get("action_schema_id") != ACTION_SCHEMA_ID:
                raise RuntimeError("Java/Python schema mismatch")
            self.descriptor = c

    def call(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if self.closed:
            raise RuntimeError("bridge closed")
        if self.proc.stdin is None or self.proc.stdout is None:
            raise RuntimeError("bridge pipes unavailable")
        self.proc.stdin.write(json.dumps(payload, separators=(",", ":")) + "\n")
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"Java bridge terminated unexpectedly: {err[-1000:]}")
        resp = json.loads(line)
        if not resp.get("ok", False):
            raise RuntimeError(f"Java bridge error: {resp.get('error')}")
        return resp

    def reset_batch(self, task: str, condition: str, seeds: Sequence[int],
                    overrides: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        if task not in TASKS or condition not in CONDITIONS_BY_TASK.get(task, []):
            raise ValueError(f"unsupported task/condition {task}/{condition}")
        req: Dict[str, Any] = {
            "cmd": "reset_batch", "task": task, "condition": condition,
            "seeds": [int(s) for s in seeds],
        }
        if overrides:
            req["overrides"] = overrides
        resp = self.call(req)
        results = resp["results"]
        if len(results) != len(seeds):
            raise RuntimeError("batch reset size mismatch")
        for r in results:
            validate_observation(r, condition, task)
        return results

    def step_batch(self, actions: Sequence[int], condition: str, task: str) -> List[Dict[str, Any]]:
        resp = self.call({"cmd": "step_batch", "actions": [int(a) for a in actions]})
        results = resp["results"]
        for r in results:
            if "obs" in r:
                validate_observation(r, condition, task)
        return results

    def infer(self, model: Dict[str, Any], obs: Sequence[float]) -> Dict[str, Any]:
        return self.call({"cmd": "infer", "model": model, "obs": [float(v) for v in obs]})

    def close(self) -> None:
        if self.closed:
            return
        try:
            self.call({"cmd": "shutdown"})
        except Exception:
            pass
        self.closed = True
        try:
            self.proc.wait(timeout=5)
        except Exception:
            self.proc.kill()


def softmax(logits: Sequence[float]) -> np.ndarray:
    x = np.asarray(logits, dtype=np.float64)
    if x.size == 0 or not np.all(np.isfinite(x)):
        raise ValueError("non-finite or empty logits")
    m = float(np.max(x))
    e = np.exp(np.clip(x - m, -60.0, 60.0))
    return e / np.sum(e)


def init_model(dim: int, hidden: int, seed: int) -> Dict[str, np.ndarray]:
    rng = np.random.RandomState(int(seed) & 0x7FFFFFFF)
    return {
        "W1": rng.randn(hidden, dim) * math.sqrt(2.0 / (dim + hidden)),
        "b1": np.zeros(hidden, dtype=np.float64),
        "W2": rng.randn(ACTION_DIM, hidden) * math.sqrt(1.0 / hidden),
        "b2": np.zeros(ACTION_DIM, dtype=np.float64),
        "Wv": rng.randn(hidden) * math.sqrt(1.0 / hidden),
        "bv": np.zeros(1, dtype=np.float64),
    }


def forward(params: Dict[str, np.ndarray], obs: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.asarray(obs, dtype=np.float64)
    single = x.ndim == 1
    if single:
        x = x[None, :]
    h = np.tanh(x @ params["W1"].T + params["b1"][None, :])
    logits = h @ params["W2"].T + params["b2"][None, :]
    values = h @ params["Wv"] + params["bv"][0]
    if single:
        return logits[0], values[0], h[0]
    return logits, values, h


def normalize_obs(raw: np.ndarray, offset: np.ndarray, scale: np.ndarray) -> np.ndarray:
    return (np.asarray(raw, dtype=np.float64) - offset) * scale


def build_model_doc(params: Dict[str, np.ndarray], task: str, condition: str, seed: int,
                    offset: np.ndarray, scale: np.ndarray, config_hash: str,
                    episodes: int, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    doc: Dict[str, Any] = {
        "schema": MODEL_SCHEMA,
        "schema_version": MODEL_SCHEMA_VERSION,
        "model_type": MODEL_TYPE,
        "model_id": f"phase4c_{task}_{condition}_seed{seed}_v1",
        "model_version": "phase4-corrective-v1",
        "implementation_version": IMPLEMENTATION_VERSION,
        "observation_schema_id": OBS_SCHEMA_ID,
        "action_schema_id": ACTION_SCHEMA_ID,
        "task": task,
        "condition": condition,
        "observation_dimension": int(offset.shape[0]),
        "action_dimension": ACTION_DIM,
        "hidden_size": int(params["W1"].shape[0]),
        "numeric_dtype": "float64",
        "input_offset": [float(v) for v in offset],
        "input_scale": [float(v) for v in scale],
        "normalization": {
            "rule": "x_norm = (x - input_offset) * input_scale; offset=0; scale derived from train-cohort std only; no upper clamp",
            "source": "training-cohort Java-authoritative observations only (B_SHARED train seeds)",
        },
        "W1": params["W1"].tolist(),
        "b1": params["b1"].tolist(),
        "W2": params["W2"].tolist(),
        "b2": params["b2"].tolist(),
        "Wv": params["Wv"].tolist(),
        "bv": params["bv"].tolist(),
        "metadata": {
            "training_seed": int(seed),
            "episodes": int(episodes),
            "config_hash": config_hash,
            "selection_rule": "final checkpoint at fixed pre-registered budget; no held-out selection",
            "stage5e_parameters_used": False,
            "phase2_policy_modified": False,
            "python_utd_substrate_evolved": False,
        },
    }
    if extra:
        doc["metadata"].update(extra)
    validate_model_doc(doc)
    return doc


def validate_model_doc(doc: Dict[str, Any]) -> None:
    if doc.get("schema") not in (MODEL_SCHEMA, LEGACY_MODEL_SCHEMA) or doc.get("schema_version") != MODEL_SCHEMA_VERSION:
        raise ValueError("model schema mismatch")
    if doc.get("observation_schema_id") != OBS_SCHEMA_ID or doc.get("action_schema_id") != ACTION_SCHEMA_ID:
        raise ValueError("model contract schema mismatch")
    dim = int(doc["observation_dimension"])
    hidden = int(doc["hidden_size"])
    if len(doc["input_offset"]) != dim or len(doc["input_scale"]) != dim:
        raise ValueError("model normalization dimension mismatch")
    if len(doc["W1"]) != hidden or any(len(row) != dim for row in doc["W1"]):
        raise ValueError("W1 dimension mismatch")
    if len(doc["W2"]) != ACTION_DIM or any(len(row) != hidden for row in doc["W2"]):
        raise ValueError("W2 dimension mismatch")


def load_model_doc(path: Path) -> Dict[str, Any]:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    validate_model_doc(doc)
    return doc


def params_from_doc(doc: Dict[str, Any]) -> Dict[str, np.ndarray]:
    return {
        "W1": np.asarray(doc["W1"], dtype=np.float64),
        "b1": np.asarray(doc["b1"], dtype=np.float64),
        "W2": np.asarray(doc["W2"], dtype=np.float64),
        "b2": np.asarray(doc["b2"], dtype=np.float64),
        "Wv": np.asarray(doc["Wv"], dtype=np.float64),
        "bv": np.asarray(doc["bv"], dtype=np.float64),
    }


def policy_probs_greedy(doc: Dict[str, Any], obs: Sequence[float]) -> Tuple[np.ndarray, int]:
    params = params_from_doc(doc)
    offset = np.asarray(doc["input_offset"], dtype=np.float64)
    scale = np.asarray(doc["input_scale"], dtype=np.float64)
    x = normalize_obs(np.asarray(obs, dtype=np.float64), offset, scale)
    logits, _, _ = forward(params, x)
    probs = softmax(logits)
    return probs, int(np.argmax(probs))
