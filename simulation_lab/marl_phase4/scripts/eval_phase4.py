#!/usr/bin/env python3
"""Phase 4 held-out evaluation over the Java-authoritative bridge.

Evaluates all frozen checkpoints (10 seeds/condition) on held-out scenarios in greedy mode
(primary) and stochastic mode (diagnostic), plus pre-registered intervention controls.
No held-out data is used for model selection. All substrate dynamics occur in Java.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from phase4_core import (
    EVALUATION_CONDITIONS, FULL_DIM, ORDINARY_DIM, PHASE_ROOT, TASK_C_DELTAS, TASKS,
    TRAINING_CONDITIONS, JavaBridge, action_names, forward, load_model_doc,
    normalize_obs, params_from_doc, sha256_file, sha256_json, softmax,
)

TASK_INDEX = {t: i for i, t in enumerate(TASKS)}


def policy_for(task: str, models: Dict[str, Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
    if task == "D":
        return [models["A1"], models["A2"]], ["A1", "A2"]
    return [models["B"]], ["B"]


def select(model: Dict[str, Any], obs: Sequence[float], rng: Optional[np.random.RandomState]) -> Tuple[int, np.ndarray]:
    params = params_from_doc(model)
    offset = np.asarray(model["input_offset"], dtype=np.float64)
    scale = np.asarray(model["input_scale"], dtype=np.float64)
    x = normalize_obs(np.asarray(obs, dtype=np.float64), offset, scale)
    logits, _, _ = forward(params, x)
    probs = softmax(logits)
    if rng is None:
        return int(np.argmax(probs)), probs
    return int(rng.choice(len(probs), p=probs)), probs


def run_scenarios(bridge: JavaBridge, task: str, condition: str, seeds: Sequence[int],
                  model_docs: Dict[str, Dict[str, Any]], mode: str,
                  rng_seed: int, telemetry: bool = False) -> List[Dict[str, Any]]:
    docs, roles = policy_for(task, model_docs)
    override = {"verbose_telemetry": True} if telemetry else None
    records: List[Dict[str, Any]] = []
    batch = 64
    for start in range(0, len(seeds), batch):
        batch_seeds = list(seeds[start:start + batch])
        results = bridge.reset_batch(task, condition, batch_seeds, override)
        n = len(results)
        rngs: List[Optional[np.random.RandomState]] = [
            None if mode == "greedy" else np.random.RandomState((rng_seed + 7919 * start + i) & 0x7FFFFFFF)
            for i in range(n)
        ]
        recs: List[Dict[str, Any]] = [{
            "seed": int(s), "task": task, "condition": condition, "mode": mode,
            "rewards": [], "successes": [], "actions": [], "action_names": [],
            "phases": [], "active_agents": [], "valid": [], "blocked": [],
            "reward_components": [], "telemetry": [], "probabilities": [],
            "observations": [], "deltas": [], "done_steps": 0,
        } for s in batch_seeds]
        active = [True] * n
        max_steps = 7 if task == "C" else (2 if task == "D" else 1)
        for step_idx in range(max_steps):
            idxs = [i for i in range(n) if active[i]]
            if not idxs:
                break
            actions: List[int] = []
            pending: Dict[int, Tuple[int, np.ndarray]] = {}
            for i in idxs:
                r = results[i]
                phase = int(r.get("phase", 0))
                pidx = 1 if task == "D" and phase == 1 else 0
                action, probs = select(docs[pidx], r["obs"], rngs[i])
                actions.append(action)
                pending[i] = (action, probs)
            step_results = bridge.step_batch(actions, condition, task)
            by_index = {idx: step_results[j] for j, idx in enumerate(idxs)}
            for i in idxs:
                r = results[i]
                sr = by_index[i]
                rec = recs[i]
                action, probs = pending[i]
                phase = int(r.get("phase", 0))
                info = sr.get("info", {})
                names = action_names(task, phase)
                reward = float(sr.get("reward", 0.0))
                success = bool(info.get("success", False))
                rec["rewards"].append(reward)
                rec["successes"].append(success)
                rec["actions"].append(int(action))
                rec["action_names"].append(names[int(action)] if 0 <= action < len(names) else "INVALID")
                rec["phases"].append(phase)
                rec["active_agents"].append(str(sr.get("active_agent", r.get("active_agent"))))
                rec["valid"].append(bool(info.get("action_valid", True)))
                rec["blocked"].append(str(info.get("blocked_reason", "NONE")))
                rec["reward_components"].append(dict(info.get("reward_components", {})))
                rec["probabilities"].append([round(float(x), 6) for x in probs])
                rec["observations"].append([float(x) for x in r["obs"]])
                rec["deltas"].append(info.get("retention_delta"))
                if task == "D" and step_idx == 1:
                    rec["collective_reward"] = float(sr.get("collective_reward", reward))
                    rec["joint_success"] = bool(info.get("joint_success", False))
                if step_idx == 0 and task == "D":
                    rec["a1_reward"] = reward
                    rec["a1_success"] = success
                if step_idx == 1:
                    rec["a2_reward"] = reward
                    rec["a2_success"] = success
                tel = {
                    "hidden_bit": info.get("hidden_bit"),
                    "receiver_site": info.get("receiver_site"),
                    "distance": info.get("distance"),
                    "retention_delta": info.get("retention_delta"),
                    "event_present": info.get("event_present"),
                    "tick": info.get("tick"),
                    "published_epoch_id": info.get("published_epoch_id"),
                    "published_tick": info.get("published_tick"),
                    "contribution_calls": info.get("contribution_calls"),
                    "contribution_reported_chunks": info.get("contribution_reported_chunks"),
                    "contribution_total_impulse": info.get("contribution_total_impulse"),
                }
                if telemetry and "substrate_probe" in info:
                    tel["substrate_probe"] = info["substrate_probe"]
                rec["telemetry"].append(tel)
                rec["done_steps"] = step_idx + 1
                if bool(sr.get("done", False)):
                    active[i] = False
                else:
                    results[i] = sr
        for rec in recs:
            rs = rec["rewards"]
            ss = rec["successes"]
            rec["mean_reward"] = float(np.mean(rs)) if rs else None
            rec["mean_success"] = float(np.mean(ss)) if ss else None
            rec["final_reward"] = float(rs[-1]) if rs else None
            if task == "C":
                rec["reward_by_delta"] = dict(zip([str(d) for d in TASK_C_DELTAS], [float(x) for x in rs]))
                rec["success_by_delta"] = dict(zip([str(d) for d in TASK_C_DELTAS], [bool(x) for x in ss]))
            if task == "D":
                rec.setdefault("collective_reward", float(rs[-1]))
                rec.setdefault("joint_success", bool(ss[-1] and ss[0]))
                rec.setdefault("a1_reward", float(rs[0]))
                rec.setdefault("a1_success", bool(ss[0]))
                rec.setdefault("a2_reward", float(rs[-1]))
                rec.setdefault("a2_success", bool(ss[-1]))
            records.append(rec)
    return records


def summarize_records(task: str, records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    def arr(key: str) -> np.ndarray:
        return np.asarray([float(r[key]) for r in records], dtype=np.float64)

    out: Dict[str, Any] = {
        "scenarios": len(records),
        "mean_reward": float(np.mean(arr("mean_reward"))),
        "std_scenario_reward": float(np.std(arr("mean_reward"), ddof=1)) if len(records) > 1 else 0.0,
        "mean_success": float(np.mean(arr("mean_success"))),
        "worst_reward": float(np.min(arr("mean_reward"))),
        "catastrophic_rate": float(np.mean(arr("mean_reward") <= -0.9)),
        "invalid_rate": float(np.mean([1.0 - np.mean(r["valid"]) for r in records])),
        "action_distribution": {},
        "action_distribution_by_task_phase": {},
        "noop_rate": float(np.mean([np.mean([a == 0 for a in r["actions"]]) for r in records])),
        "reward_components_mean": {},
    }
    counts = {n: 0 for n in ["NOOP", "CHOOSE_0", "CHOOSE_1", "STAY", "EVACUATE", "RELAY_0", "RELAY_1", "INVESTIGATE", "RETURN"]}
    total = 0
    for r in records:
        for a in r["action_names"]:
            counts[a] = counts.get(a, 0) + 1
            total += 1
    out["action_distribution"] = {k: counts.get(k, 0) / max(1, total) for k in counts if counts.get(k, 0) > 0}
    # telemetry summary
    tel = [t for r in records for t in r["telemetry"]]
    for key in ["contribution_calls", "contribution_reported_chunks", "contribution_total_impulse"]:
        vals = [t.get(key) for t in tel if t.get(key) is not None]
        if vals:
            out[f"mean_{key}"] = float(np.mean(vals))
    if task == "D":
        out["mean_collective_reward"] = float(np.mean([r["collective_reward"] for r in records]))
        out["collective_success_rate"] = float(np.mean([bool(r["joint_success"]) for r in records]))
        out["a1_mean_reward"] = float(np.mean([r["a1_reward"] for r in records]))
        out["a1_success_rate"] = float(np.mean([bool(r["a1_success"]) for r in records]))
        out["a2_mean_reward"] = float(np.mean([r["a2_reward"] for r in records]))
        out["a2_success_rate"] = float(np.mean([bool(r["a2_success"]) for r in records]))
    if task == "C":
        out["reward_by_delta"] = {}
        out["success_by_delta"] = {}
        for d in TASK_C_DELTAS:
            key = str(d)
            out["reward_by_delta"][key] = float(np.mean([r["reward_by_delta"][key] for r in records]))
            out["success_by_delta"][key] = float(np.mean([r["success_by_delta"][key] for r in records]))
    if task == "E":
        for d in range(4):
            subset = [r for r in records if r["telemetry"][0].get("distance") == d]
            if subset:
                out[f"reward_distance_{d}"] = float(np.mean([r["mean_reward"] for r in subset]))
                out[f"success_distance_{d}"] = float(np.mean([r["mean_success"] for r in subset]))
                out[f"n_distance_{d}"] = len(subset)
    return out


def load_models_for(task: str, condition: str, seed_int: int, ckpt_dir: Path) -> Dict[str, Dict[str, Any]]:
    docs: Dict[str, Dict[str, Any]] = {}
    if task == "D":
        for role in ["A1", "A2"]:
            path = ckpt_dir / f"{task}_{condition}_seed{seed_int}_{role}.model.json"
            docs[role] = load_model_doc(path)
    else:
        path = ckpt_dir / f"{task}_{condition}_seed{seed_int}.model.json"
        docs["B"] = load_model_doc(path)
    return docs


def eval_grid(task: str) -> List[Tuple[str, str, str]]:
    """(label, trained_condition, eval_condition) grid."""
    grid: List[Tuple[str, str, str]] = []
    for condition in TRAINING_CONDITIONS:
        grid.append((condition, condition, condition))
    # Candidate B_SHARED policies under all negative controls and ablation.
    for condition in ["C_CLEARED", "C_SHUFFLED", "C_IRRELEVANT", "C_DELAYED", "C_WRONG", "C_ABLATION"]:
        grid.append((f"B_SHARED@{condition}", "B_SHARED", condition))
    return grid


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(PHASE_ROOT / "configs" / "phase4_protocol_frozen.json"))
    ap.add_argument("--tasks", default="A,B,C,D,E")
    ap.add_argument("--scenarios", type=int, default=None)
    ap.add_argument("--modes", default="greedy,stochastic")
    ap.add_argument("--seeds", default=None, help="optional comma-separated training-seed subset")
    ap.add_argument("--verbose-primary", action="store_true", default=True)
    ap.add_argument("--no-verbose-primary", dest="verbose_primary", action="store_false")
    args = ap.parse_args()
    cfg_path = Path(args.config)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    cfg_hash = sha256_file(cfg_path)
    ckpt_dir = PHASE_ROOT / "results" / "checkpoints"
    eval_dir = PHASE_ROOT / "results" / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = PHASE_ROOT / "results" / "frozen_models.json"
    if not manifest_path.is_file():
        raise RuntimeError("frozen model manifest missing; train and freeze before held-out evaluation")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("config_hash") != cfg_hash:
        raise RuntimeError("checkpoint manifest config hash does not match frozen config")
    # verify checkpoint hashes before evaluation
    for m in manifest["models"]:
        p = PHASE_ROOT / m["path"]
        if sha256_file(p) != m["sha256"]:
            raise RuntimeError(f"checkpoint hash mismatch: {p}")

    n_scen = int(args.scenarios) if args.scenarios else int(cfg["heldout_scenarios"])
    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    train_seeds = ([int(x) for x in args.seeds.split(",") if x.strip()]
                   if args.seeds else [int(s) for s in cfg["train_seeds"]])
    bridge = JavaBridge()
    started = time.time()
    run_manifest: Dict[str, Any] = {
        "config_hash": cfg_hash,
        "frozen_models_sha256": sha256_file(manifest_path),
        "heldout_scenario_base": int(cfg["heldout_scenario_base"]),
        "heldout_scenarios": n_scen,
        "modes": modes,
        "tasks": tasks,
        "seeds": train_seeds,
        "stochastic_policy": "stochastic diagnostic restricted to pre-registered primary seed and training conditions/controls for runtime feasibility; greedy primary over all 10 seeds",
        "started_epoch": int(time.time()),
    }
    try:
        for task in tasks:
            base = int(cfg["heldout_scenario_base"]) + TASK_INDEX[task] * 100000
            seeds = [base + i for i in range(n_scen)]
            task_out = eval_dir / task
            task_out.mkdir(parents=True, exist_ok=True)
            grid = eval_grid(task)
            primary_seed = int(cfg["model_selection"]["deployment_primary_seed"])
            for label, trained_cond, eval_cond in grid:
                for mode in modes:
                    for seed_int in train_seeds:
                        if mode == "stochastic" and int(seed_int) != primary_seed:
                            continue
                        docs = load_models_for(task, trained_cond, int(seed_int), ckpt_dir)
                        # Verbose Java substrate probes only for primary seed greedy B_SHARED
                        # and its held-out control conditions (bounded trace size).
                        verbose = bool(args.verbose_primary and mode == "greedy"
                                       and int(seed_int) == int(cfg["model_selection"]["deployment_primary_seed"])
                                       and trained_cond == "B_SHARED"
                                       and eval_cond in ("B_SHARED", "C_CLEARED", "C_SHUFFLED",
                                                         "C_DELAYED", "C_WRONG", "C_ABLATION", "C_IRRELEVANT"))
                        rng_seed = int(seed_int) * 1009 + TASK_INDEX[task] * 97 + (
                            0 if mode == "greedy" else 131)
                        records = run_scenarios(bridge, task, eval_cond, seeds, docs, mode,
                                                rng_seed, telemetry=verbose)
                        summary = summarize_records(task, records)
                        summary.update({
                            "task": task, "label": label, "trained_condition": trained_cond,
                            "eval_condition": eval_cond, "seed": int(seed_int), "mode": mode,
                            "config_hash": cfg_hash,
                            "model_hashes": {role: docs[role].get("metadata", {}).get("config_hash")
                                             for role in docs},
                        })
                        out = {
                            "summary": summary,
                            "records": records,
                        }
                        fname = f"{label}__{mode}__seed{seed_int}.json"
                        (task_out / fname).write_text(
                            json.dumps(out, separators=(",", ":")) + "\n", encoding="utf-8")
                print(f"[eval] {task} {label} done ({time.time() - started:.1f}s)", flush=True)
        run_manifest["elapsed_seconds"] = round(time.time() - started, 3)
        tag = f"{'-'.join(tasks)}__{len(train_seeds)}seeds"
        (eval_dir / f"eval_run_manifest_{tag}.json").write_text(
            json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
    finally:
        bridge.close()


if __name__ == "__main__":
    main()
