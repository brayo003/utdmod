#!/usr/bin/env python3
"""Phase 9 deterministic evaluation, ablation and causal-response suite."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Sequence

import numpy as np

from phase9_core import (
    ACTION_NAMES, CONDITIONS, FULL_DIM, LAYOUTS, OBS_SCHEMA, BridgeClient, classpath,
    forward_batch, load_model_doc, model_from_doc, sha256_file, softmax, utd_index,
)

PHASE_ROOT = Path(__file__).resolve().parent.parent


def run_episodes(bridge: BridgeClient, model: Dict[str, np.ndarray],
                 offset: np.ndarray, scale: np.ndarray, condition: str,
                 seeds: Sequence[int], layout: str, delay_steps: int = 0,
                 force_a: int | None = None,
                 raw_path: Path | None = None) -> Dict[str, Any]:
    reset = bridge.reset_batch(condition, seeds, layout, delay_steps)
    obs_a = np.asarray([r["a_obs"] for r in reset], dtype=np.float64)
    probs_a = softmax(forward_batch(model, obs_a, offset, scale)["logits"])
    if force_a is None:
        a_actions = np.argmax(probs_a, axis=1)
    else:
        a_actions = np.full(len(reset), int(force_a), dtype=np.int64)
    a_res = bridge.step_a_batch(a_actions.tolist())
    obs_b = np.asarray([r["b_obs"] for r in a_res], dtype=np.float64)
    probs_b = softmax(forward_batch(model, obs_b, offset, scale)["logits"])
    b_actions = np.argmax(probs_b, axis=1)
    results = bridge.step_b_batch(b_actions.tolist())

    raw_f = raw_path.open("w", encoding="utf-8") if raw_path is not None else None
    ep_rows: List[Dict[str, Any]] = []
    try:
        for i, r in enumerate(results):
            hidden = int(r["hidden_bit"])
            correct = 1 if hidden == 0 else 2
            row = {
                "seed": int(r["seed"]), "condition": condition, "layout": layout,
                "delay_steps": delay_steps, "hidden_bit": hidden,
                "a_action": int(r["a_action"]), "b_action": int(r["b_action"]),
                "a_action_name": ACTION_NAMES[int(r["a_action"])],
                "b_action_name": ACTION_NAMES[int(r["b_action"])],
                "correct_action": correct, "b_correct": bool(r["b_correct"]),
                "a_correct_side": bool(r["a_correct_side"]),
                "reward_a": r["reward_a"], "reward_b": r["reward_b"],
                "collective_success": bool(r["collective_success"]),
                "contribution_applied": bool(r["contribution_applied"]),
                "contribution_ledger_id": r["contribution_ledger_id"],
                "published_epoch_id": r["published_epoch_id"],
                "published_tick": r["published_tick"],
                "sender_chunk": r["sender_chunk"], "receiver_chunk": r["receiver_chunk"],
                "a_obs_has_target": bool(float(obs_a[i, 0]) > 0.5),
                "b_obs_ordinary_has_target": bool(float(obs_b[i, 0]) > 0.5),
                "b_obs_substrate_enabled": r["b_obs_substrate_channel_enabled"],
                "b_obs_ledger_enabled": r["b_obs_ledger_channel_enabled"],
                "b_obs_contribution_ids": r["b_obs_contribution_ids"],
                "b_probs": [float(v) for v in probs_b[i]],
                "a_probs": [float(v) for v in probs_a[i]],
                "diagnostics": r["diagnostics"],
            }
            ep_rows.append(row)
            if raw_f is not None:
                raw_f.write(json.dumps(row) + "\n")
    finally:
        if raw_f is not None:
            raw_f.close()

    n = len(results)
    counts = {ACTION_NAMES[k]: int(sum(1 for r in results if int(r["b_action"]) == k)) for k in range(7)}
    a_counts = {ACTION_NAMES[k]: int(sum(1 for r in results if int(r["a_action"]) == k)) for k in range(7)}
    by_hidden = {}
    for h in (0, 1):
        idx = [i for i, r in enumerate(results) if int(r["hidden_bit"]) == h]
        if idx:
            by_hidden[str(h)] = {
                "count": len(idx),
                "b_correct_rate": sum(1 for i in idx if results[i]["b_correct"]) / len(idx),
                "b_action_approach_rate": sum(1 for i in idx if int(results[i]["b_action"]) == 1) / len(idx),
                "b_action_retreat_rate": sum(1 for i in idx if int(results[i]["b_action"]) == 2) / len(idx),
                "a_action_approach_rate": sum(1 for i in idx if int(results[i]["a_action"]) == 1) / len(idx),
                "a_action_retreat_rate": sum(1 for i in idx if int(results[i]["a_action"]) == 2) / len(idx),
                "mean_b_target_signal_E": float(np.mean([obs_b[i][utd_index(4, 4)] for i in idx])),
                "mean_b_target_signal_W": float(np.mean([obs_b[i][utd_index(3, 4)] for i in idx])),
                "mean_b_activation_E": float(np.mean([obs_b[i][utd_index(4, 0)] for i in idx])),
                "mean_b_activation_W": float(np.mean([obs_b[i][utd_index(3, 0)] for i in idx])),
            }
    return {
        "condition": condition, "layout": layout, "delay_steps": delay_steps,
        "force_a": force_a, "n": n,
        "b_correct": sum(1 for r in results if r["b_correct"]),
        "a_correct_side": sum(1 for r in results if r["a_correct_side"]),
        "both_correct": sum(1 for r in results if r["b_correct"] and r["a_correct_side"]),
        "b_accuracy": sum(1 for r in results if r["b_correct"]) / max(1, n),
        "a_accuracy": sum(1 for r in results if r["a_correct_side"]) / max(1, n),
        "both_accuracy": sum(1 for r in results if r["b_correct"] and r["a_correct_side"]) / max(1, n),
        "mean_reward_a": float(np.mean([r["reward_a"] for r in results])),
        "mean_reward_b": float(np.mean([r["reward_b"] for r in results])),
        "b_action_counts": count_dict(counts),
        "a_action_counts": count_dict(a_counts),
        "by_hidden_bit": by_hidden,
        "mean_b_prob_approach": float(np.mean([probs_b[i][1] for i in range(n)])),
        "mean_b_prob_retreat": float(np.mean([probs_b[i][2] for i in range(n)])),
        "episodes": ep_rows,
    }


def count_dict(counts: Dict[str, int]) -> Dict[str, int]:
    return {k: int(v) for k, v in counts.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path,
                        default=PHASE_ROOT / "checkpoints" / "phase9_primary.model.json")
    parser.add_argument("--eval-dir", type=Path, default=PHASE_ROOT / "eval")
    parser.add_argument("--raw-dir", type=Path, default=PHASE_ROOT / "raw_telemetry")
    parser.add_argument("--episodes", type=int, default=200)
    parser.add_argument("--eval-seed-start", type=int, default=9400000)
    parser.add_argument("--tag", type=str, default="primary")
    args = parser.parse_args()
    args.eval_dir.mkdir(parents=True, exist_ok=True)
    args.raw_dir.mkdir(parents=True, exist_ok=True)

    doc = load_model_doc(args.model)
    model = model_from_doc(doc)
    offset = np.asarray(doc["input_offset"], dtype=np.float64)
    scale = np.asarray(doc["input_scale"], dtype=np.float64)
    seeds = [args.eval_seed_start + i for i in range(args.episodes)]
    bridge = BridgeClient(classpath())
    start = time.time()
    summary: Dict[str, Any] = {
        "schema": "utd-phase9-eval-summary-v1",
        "model_path": str(args.model),
        "model_sha256": sha256_file(args.model),
        "model_id": doc["model_id"], "model_version": doc["model_version"],
        "parameters_sha256": doc["parameters_sha256"],
        "observation_schema_id": doc["observation_schema_id"],
        "eval_seed_start": args.eval_seed_start,
        "episodes_per_condition": args.episodes,
        "conditions": {},
        "layouts": {},
        "persistence_latency": [],
        "counterfactual_sender_response": {},
        "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    try:
        # Primary condition/layout grid: all conditions on default layout.
        for condition in CONDITIONS:
            raw = args.raw_dir / f"{args.tag}_eval_{condition}_default.jsonl"
            res = run_episodes(bridge, model, offset, scale, condition, seeds, "default",
                               raw_path=raw)
            res["raw_telemetry"] = str(raw)
            res["raw_sha256"] = sha256_file(raw)
            summary["conditions"][condition] = strip_episodes(res)
            print(f"condition={condition} b_acc={res['b_accuracy']:.3f} a_acc={res['a_accuracy']:.3f} "
                  f"both={res['both_accuracy']:.3f}", flush=True)
        # Layout generalization on FULL condition.
        for layout in LAYOUTS:
            raw = args.raw_dir / f"{args.tag}_eval_FULL_{layout}.jsonl"
            res = run_episodes(bridge, model, offset, scale, "FULL", seeds, layout, raw_path=raw)
            res["raw_telemetry"] = str(raw)
            res["raw_sha256"] = sha256_file(raw)
            summary["layouts"][layout] = strip_episodes(res)
            print(f"layout={layout} b_acc={res['b_accuracy']:.3f} both={res['both_accuracy']:.3f}",
                  flush=True)
        # Persistence/latency: additional blank integration epochs between signal and B.
        for delay in [0, 1, 2, 4, 8, 16, 24]:
            raw = args.raw_dir / f"{args.tag}_eval_FULL_delay{delay}.jsonl"
            res = run_episodes(bridge, model, offset, scale, "FULL", seeds[:100], "default",
                               delay_steps=delay, raw_path=raw)
            entry = strip_episodes(res)
            entry["delay_steps"] = delay
            entry["delay_ticks"] = delay * 5
            entry["raw_telemetry"] = str(raw)
            entry["raw_sha256"] = sha256_file(raw)
            summary["persistence_latency"].append(entry)
            print(f"delay_steps={delay} b_acc={res['b_accuracy']:.3f}", flush=True)
        # Causal receiver-response counterfactual: hold seed/hidden/layout fixed, change ONLY
        # sender action (force_a), compare FULL vs SUBSTRATE_DISABLED.
        cf_seeds = seeds[:100]
        for mode in ("FULL", "SUBSTRATE_DISABLED", "ORDINARY_ONLY", "LEDGER_ONLY", "SUBSTRATE_ONLY"):
            per_force = {}
            for force in [0, 1, 2]:
                res = run_episodes(bridge, model, offset, scale, mode, cf_seeds, "default",
                                   force_a=force)
                per_force[str(force)] = strip_episodes(res)
            summary["counterfactual_sender_response"][mode] = per_force
            print(f"counterfactual mode={mode} "
                  f"B_approach_rates=" +
                  ",".join(f"force{f}:{per_force[str(f)]['b_action_counts']['APPROACH']/100:.2f}"
                           for f in [0, 1, 2]), flush=True)
    finally:
        bridge.close()
    summary["elapsed_s"] = time.time() - start
    out = args.eval_dir / f"{args.tag}_eval_summary.json"
    out.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}")


def strip_episodes(res: Dict[str, Any]) -> Dict[str, Any]:
    return {k: v for k, v in res.items() if k != "episodes"}


if __name__ == "__main__":
    main()
