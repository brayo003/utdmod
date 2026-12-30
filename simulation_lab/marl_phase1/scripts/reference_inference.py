#!/usr/bin/env python3
"""Python reference implementation of the frozen two-head linear policy.

This is an independent, pure-Python reference used to validate Java inference
parity. It intentionally does not import the historical training scripts and
contains no training or parameter-update code.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Sequence

PHASE_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = PHASE_ROOT / "artifacts/receiver_seed2000_B.model.json"
CORPUS_PATH = PHASE_ROOT / "corpus/reference_corpus.json"

CLIP = 20.0


def load_model(path: Path = MODEL_PATH) -> Dict:
    with Path(path).open("r", encoding="utf-8") as fh:
        return json.load(fh)


def softmax(weights: Sequence[Sequence[float]], bias: Sequence[float],
            obs: Sequence[float]) -> List[float]:
    if len(obs) != 32:
        raise ValueError(f"expected 32-D observation, got {len(obs)}")
    if len(weights) != len(bias):
        raise ValueError("weight/bias row mismatch")
    for value in obs:
        if not math.isfinite(float(value)):
            raise ValueError("non-finite observation")
    logits = []
    for row, b in zip(weights, bias):
        if len(row) != 32:
            raise ValueError("expected 32-D weight row")
        total = 0.0
        for w, x in zip(row, obs):
            total += float(w) * float(x)
        logits.append(total + float(b))
    m = max(logits)
    exps = [math.exp(max(-CLIP, min(CLIP, z - m))) for z in logits]
    total = sum(exps)
    return [e / total for e in exps]


def argmax_lowest(values: Sequence[float]) -> int:
    best = 0
    best_value = values[0]
    for i in range(1, len(values)):
        if values[i] > best_value:
            best = i
            best_value = values[i]
    return best


def infer(model: Dict, obs: Sequence[float], greedy: bool = True) -> Dict:
    pd = softmax(model["weights_direction"], model["bias_direction"], obs)
    pe = softmax(model["weights_exploit"], model["bias_exploit"], obs)
    return {
        "dir_probabilities": pd,
        "exploit_probabilities": pe,
        "dir_action": argmax_lowest(pd) if greedy else None,
        "exploit_action": argmax_lowest(pe) if greedy else None,
    }


def main() -> int:
    model = load_model()
    corpus = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    tol = float(corpus["tolerance"])
    checked = 0
    for case in corpus["recovered_model_cases"]:
        out = infer(model, case["observation"])
        for key in ("dir_probabilities", "exploit_probabilities"):
            for got, want in zip(out[key], case[key]):
                if abs(got - want) > tol:
                    raise SystemExit(f"{case['name']} {key} mismatch: {got} vs {want}")
        for key in ("dir_action", "exploit_action"):
            if out[key] != case[key]:
                raise SystemExit(f"{case['name']} {key} mismatch")
        checked += 1
    tie = corpus["tie_fixture_model"]
    tie_model = {
        "weights_direction": tie["weights_direction"],
        "bias_direction": tie["bias_direction"],
        "weights_exploit": tie["weights_exploit"],
        "bias_exploit": tie["bias_exploit"],
    }
    for case in corpus["tie_fixture_cases"]:
        out = infer(tie_model, case["observation"])
        if out["dir_action"] != 0 or out["exploit_action"] != 0:
            raise SystemExit(f"tie fixture did not choose lowest index: {case['name']}")
        for got, want in zip(out["exploit_probabilities"], case["exploit_probabilities"]):
            if abs(got - want) > tol:
                raise SystemExit(f"tie probability mismatch: {case['name']}")
        checked += 1
    print(f"Python reference corpus PASS: {checked} cases, tolerance {tol:g}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
