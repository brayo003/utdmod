#!/usr/bin/env python3
"""Corrective Phase 4 held-out evaluation over the Java-authoritative bridge.

Task D reuses frozen Phase 4 B_SHARED A1/A2 policies (hashes verified against the original
Phase 4 manifest). Task E evaluates newly trained corrective B_SHARED policies. All control
conditions are evaluation-only. Held-out cohort base 2,000,000; Task E is evaluated
separately at each distance override d=0..3 with 100 paired seeds per distance.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from phase4c_core import (
    CONDITIONS_BY_TASK, FULL_DIM, ORDINARY_DIM, PHASE_ROOT, REPO_ROOT, TASKS,
    JavaBridge, action_names, forward, load_model_doc, normalize_obs, params_from_doc,
    sha256_file, softmax,
)

TASK_INDEX = {"D": 0, "E": 1}
PHASE4_ROOT = REPO_ROOT / "simulation_lab" / "marl_phase4"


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


def load_task_d_models(seed: int) -> Dict[str, Dict[str, Any]]:
    ckpt_dir = PHASE4_ROOT / "results" / "checkpoints"
    docs = {}
    for role in ["A1", "A2"]:
        p = ckpt_dir / f"D_B_SHARED_seed{seed}_{role}.model.json"
        docs[role] = load_model_doc(p)
    return docs


def load_task_e_models(seed: int) -> Dict[str, Dict[str, Any]]:
    ckpt_dir = PHASE_ROOT / "results" / "checkpoints"
    return {"B": load_model_doc(ckpt_dir / f"E_B_SHARED_seed{seed}.model.json")}


def verify_frozen(config_path: Path, cfg: Dict[str, Any]) -> Dict[str, Any]:
    cfg_hash = sha256_file(config_path)
    manifest_path = PHASE_ROOT / "results" / "frozen_models.json"
    if not manifest_path.is_file():
        raise RuntimeError("corrective frozen model manifest missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("config_hash") != cfg_hash:
        raise RuntimeError("corrective manifest config hash mismatch")
    for m in manifest["models"]:
        p = PHASE_ROOT / m["path"]
        if sha256_file(p) != m["sha256"]:
            raise RuntimeError(f"corrective checkpoint hash mismatch: {p}")
    # Verify original Phase 4 reused Task D B_SHARED checkpoints against original manifest.
    orig_manifest_path = PHASE4_ROOT / "results" / "frozen_models.json"
    orig_sha = sha256_file(orig_manifest_path)
    orig_manifest = json.loads(orig_manifest_path.read_text(encoding="utf-8"))
    orig_cfg_path = PHASE4_ROOT / "configs" / "phase4_protocol_frozen.json"
    if orig_manifest.get("config_hash") != sha256_file(orig_cfg_path):
        raise RuntimeError("original Phase 4 config/manifest mismatch")
    entries = {}
    for m in orig_manifest["models"]:
        if m.get("task") == "D" and m.get("condition") == "B_SHARED":
            entries[(int(m["seed"]), m["role"])] = m
    for seed in cfg["task_d"]["reused_training_seeds"]:
        for role in ["A1", "A2"]:
            m = entries.get((int(seed), role))
            if m is None:
                raise RuntimeError(f"missing original Phase4 Task D B_SHARED {seed} {role}")
            p = PHASE4_ROOT / m["path"]
            if sha256_file(p) != m["sha256"]:
                raise RuntimeError(f"original Phase4 checkpoint hash mismatch: {p}")
    return {
        "config_hash": cfg_hash,
        "corrective_manifest_sha256": sha256_file(manifest_path),
        "corrective_models": len(manifest["models"]),
        "original_phase4_manifest_sha256": orig_sha,
        "original_phase4_protocol_sha256": sha256_file(orig_cfg_path),
        "reused_task_d_models_verified": len(cfg["task_d"]["reused_training_seeds"]) * 2,
    }


def run_scenarios(bridge: JavaBridge, task: str, condition: str, seeds: Sequence[int],
                  docs: Dict[str, Dict[str, Any]], mode: str, rng_seed: int,
                  overrides_base: Optional[Dict[str, Any]], telemetry: bool = False) -> List[Dict[str, Any]]:
    override = dict(overrides_base or {})
    if telemetry:
        override["verbose_telemetry"] = True
    records: List[Dict[str, Any]] = []
    batch = 64
    for start in range(0, len(seeds), batch):
        batch_seeds = list(seeds[start:start + batch])
        results = bridge.reset_batch(task, condition, batch_seeds, override or None)
        n = len(results)
        rngs: List[Optional[np.random.RandomState]] = [
            None if mode == "greedy" else np.random.RandomState((rng_seed + 7919 * start + i) & 0x7FFFFFFF)
            for i in range(n)
        ]
        recs: List[Dict[str, Any]] = [{
            "seed": int(s), "task": task, "condition": condition, "mode": mode,
            "overrides": dict(overrides_base or {}),
            "rewards": [], "successes": [], "actions": [], "action_names": [],
            "action_requested": [], "action_effective": [], "active_agents": [],
            "phases": [], "valid": [], "blocked": [], "reward_components": [],
            "telemetry": [], "probabilities": [], "observations": [],
            "phase_observations": [], "done_steps": 0,
        } for s in batch_seeds]
        active = [True] * n
        max_steps = 2 if task == "D" else 1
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
                doc = docs["A2"] if pidx == 1 else (docs["A1"] if task == "D" else docs["B"])
                action, probs = select(doc, r["obs"], rngs[i])
                actions.append(action)
                pending[i] = (action, probs)
            step_results = bridge.step_batch(actions, condition, task)
            by_index = {idx: step_results[j] for j, idx in enumerate(idxs)}
            for i in idxs:
                r = results[i]
                sr = by_index[i]
                action, probs = pending[i]
                phase = int(r.get("phase", 0))
                info = sr.get("info", {})
                rinfo = r.get("info", {})
                names = action_names(task, phase)
                reward = float(sr.get("reward", 0.0))
                success = bool(info.get("success", False))
                rec = recs[i]
                rec["rewards"].append(reward)
                rec["successes"].append(success)
                rec["actions"].append(int(action))
                rec["action_names"].append(names[int(action)] if 0 <= action < len(names) else "INVALID")
                rec["action_requested"].append(info.get("action_requested"))
                rec["action_effective"].append(info.get("action_effective"))
                rec["phases"].append(phase)
                rec["active_agents"].append(str(sr.get("active_agent", r.get("active_agent"))))
                rec["valid"].append(bool(info.get("action_valid", True)))
                rec["blocked"].append(str(info.get("blocked_reason", "NONE")))
                rec["reward_components"].append(dict(info.get("reward_components", {})))
                rec["probabilities"].append([round(float(x), 8) for x in probs])
                rec["observations"].append([float(x) for x in r["obs"]])
                rec["phase_observations"].append({
                    "phase": phase, "obs": [float(x) for x in r["obs"]],
                    "info_subset": {
                        "seed": rinfo.get("seed"),
                        "hidden_bit": rinfo.get("hidden_bit"),
                        "distance": rinfo.get("distance"),
                        "event_present": rinfo.get("event_present"),
                        "tick": rinfo.get("tick"),
                        "published_epoch_id": rinfo.get("published_epoch_id"),
                        "source_total_impulse": rinfo.get("source_total_impulse"),
                        "source_targets_used": rinfo.get("source_targets_used"),
                        "source_contribution_calls": rinfo.get("source_contribution_calls"),
                        "receiver_chunk": rinfo.get("receiver_chunk"),
                        "decision_time_receiver_substrate": rinfo.get("decision_time_receiver_substrate"),
                    },
                })
                if task == "D" and step_idx == 1:
                    rec["collective_reward"] = float(sr.get("collective_reward", reward))
                    rec["joint_success"] = bool(info.get("joint_success", False))
                    rec["a1_reward"] = float(rec["rewards"][0])
                    rec["a1_success"] = bool(rec["successes"][0])
                    rec["a2_reward"] = reward
                    rec["a2_success"] = success
                if task == "D" and step_idx == 0:
                    rec["a1_reward"] = reward
                    rec["a1_success"] = success
                tel = {
                    "hidden_bit": info.get("hidden_bit"),
                    "receiver_site": info.get("receiver_site"),
                    "distance": info.get("distance"),
                    "event_present": info.get("event_present"),
                    "tick": info.get("tick"),
                    "published_epoch_id": info.get("published_epoch_id"),
                    "published_tick": info.get("published_tick"),
                    "contribution_calls": info.get("contribution_calls"),
                    "contribution_reported_chunks": info.get("contribution_reported_chunks"),
                    "contribution_total_impulse": info.get("contribution_total_impulse"),
                    "source_contribution_calls": info.get("source_contribution_calls"),
                    "source_total_impulse": info.get("source_total_impulse"),
                    "source_targets_used": info.get("source_targets_used"),
                    "relay_contribution_calls": info.get("relay_contribution_calls"),
                    "relay_total_impulse": info.get("relay_total_impulse"),
                    "relay_targets_used": info.get("relay_targets_used"),
                    "receiver_chunk": info.get("receiver_chunk"),
                    "decision_time_receiver_substrate": info.get("decision_time_receiver_substrate"),
                    "a2_receiver_published_substrate": info.get("a2_receiver_published_substrate"),
                    "source_plan": info.get("source_plan"),
                }
                rec["telemetry"].append(tel)
                if telemetry and "substrate_probe" in info:
                    rec["final_substrate_probe"] = info["substrate_probe"]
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
            if task == "D":
                rec.setdefault("collective_reward", float(rs[-1]))
                rec.setdefault("joint_success", bool(ss[-1] and ss[0]))
                rec.setdefault("a1_reward", float(rs[0]))
                rec.setdefault("a1_success", bool(ss[0]))
                rec.setdefault("a2_reward", float(rs[-1]))
                rec.setdefault("a2_success", bool(ss[-1]))
            records.append(rec)
    return records


def summarize(task: str, records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    out: Dict[str, Any] = {
        "scenarios": len(records),
        "mean_reward": float(np.mean([r["mean_reward"] for r in records])) if records else 0.0,
        "median_reward": float(np.median([r["mean_reward"] for r in records])) if records else 0.0,
        "mean_success": float(np.mean([r["mean_success"] for r in records])) if records else 0.0,
        "invalid_rate": float(np.mean([1.0 - np.mean(r["valid"]) for r in records])) if records else 0.0,
        "noop_rate": float(np.mean([np.mean([a == 0 for a in r["actions"]]) for r in records])) if records else 0.0,
        "blocked_reasons": {},
        "action_distribution": {},
    }
    counts: Dict[str, int] = {}
    total = 0
    for r in records:
        for name in r["action_names"]:
            counts[name] = counts.get(name, 0) + 1
            total += 1
        for b in r["blocked"]:
            out["blocked_reasons"][b] = out["blocked_reasons"].get(b, 0) + 1
    out["action_distribution"] = {k: v / max(1, total) for k, v in counts.items()}
    t0 = [r["telemetry"][0] for r in records if r["telemetry"]]
    for key in ["source_total_impulse", "contribution_total_impulse", "source_contribution_calls"]:
        vals = [float(t[key]) for t in t0 if t.get(key) is not None]
        if vals:
            out[f"mean_{key}"] = float(np.mean(vals))
    if task == "D":
        t1 = [r["telemetry"][-1] for r in records if r["telemetry"]]
        out["mean_relay_total_impulse"] = float(np.mean([float(t["relay_total_impulse"]) for t in t1]))
        out["mean_a1_reward"] = float(np.mean([r["a1_reward"] for r in records]))
        out["a1_relay_accuracy"] = float(np.mean([bool(r["a1_success"]) for r in records]))
        out["mean_a2_reward"] = float(np.mean([r["a2_reward"] for r in records]))
        out["a2_decision_accuracy"] = float(np.mean([bool(r["a2_success"]) for r in records]))
        out["joint_success_rate"] = float(np.mean([bool(r["joint_success"]) for r in records]))
        out["mean_collective_reward"] = float(np.mean([r["collective_reward"] for r in records]))
        raw = []
        for t in t1:
            v = t.get("a2_receiver_published_substrate")
            if v:
                raw.append(v)
        if raw:
            arr = np.asarray(raw, dtype=np.float64)
            out["mean_receiver_self_activation"] = float(arr[:, 0].mean())
            out["mean_receiver_self_memory"] = float(arr[:, 1].mean())
            out["mean_receiver_w_activation"] = float(arr[:, 2].mean())
            out["mean_receiver_e_activation"] = float(arr[:, 4].mean())
    if task == "E":
        raw = []
        for t in t0:
            v = t.get("decision_time_receiver_substrate")
            if v:
                raw.append(v)
        if raw:
            arr = np.asarray(raw, dtype=np.float64)
            out["mean_receiver_activation"] = float(arr[:, 0].mean())
            out["mean_receiver_memory"] = float(arr[:, 1].mean())
            out["mean_receiver_w_activation"] = float(arr[:, 2].mean())
            out["mean_receiver_e_activation"] = float(arr[:, 4].mean())
            out["max_receiver_activation"] = float(arr[:, 0].max())
        dists = [t.get("distance") for t in t0]
        if dists:
            out["distance_values"] = sorted(set(int(d) for d in dists if d is not None))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(PHASE_ROOT / "configs" / "corrective_protocol_frozen.json"))
    ap.add_argument("--tasks", default="D,E")
    ap.add_argument("--modes", default="greedy,stochastic")
    ap.add_argument("--seeds", default=None)
    args = ap.parse_args()
    config_path = Path(args.config)
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    verification = verify_frozen(config_path, cfg)
    cfg_hash = verification["config_hash"]
    eval_dir = PHASE_ROOT / "results" / "eval"
    eval_dir.mkdir(parents=True, exist_ok=True)
    tasks = [t.strip() for t in args.tasks.split(",") if t.strip()]
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    stoch_cfg = cfg["evaluation"]["stochastic_diagnostic"]
    bridge = JavaBridge()
    started = time.time()
    run_manifest: Dict[str, Any] = {
        "config_hash": cfg_hash,
        "verification": verification,
        "heldout_base": int(cfg["cohorts"]["heldout_base"]),
        "modes": modes,
        "tasks": tasks,
        "started_epoch": int(time.time()),
        "coverage": {},
    }
    try:
        if "D" in tasks:
            seeds_all = [int(s) for s in cfg["task_d"]["reused_training_seeds"]]
            if args.seeds:
                seeds_all = [int(x) for x in args.seeds.split(",") if x.strip()]
            held = [int(cfg["cohorts"]["heldout_base"]) + i
                    for i in range(int(cfg["task_d"]["heldout_scenarios"]))]
            out_dir = eval_dir / "D"
            out_dir.mkdir(parents=True, exist_ok=True)
            for cond in cfg["task_d"]["conditions"]:
                for mode in modes:
                    use_seeds = seeds_all if mode == "greedy" else [
                        int(s) for s in stoch_cfg["task_d_seeds"] if int(s) in seeds_all
                    ]
                    for seed in use_seeds:
                        docs = load_task_d_models(int(seed))
                        verbose = bool(mode == "greedy" and int(seed) == int(cfg["task_d"]["primary_seed"])
                                       and cond in ("B_SHARED", "D_RELAY_WRONG", "D_SOURCE_WRONG",
                                                    "C_RELAY_CLEARED", "C_RELAY_DELAYED"))
                        rng_seed = int(seed) * 1009 + 0 * 97 + (0 if mode == "greedy" else 131)
                        records = run_scenarios(bridge, "D", cond, held, docs, mode, rng_seed, None, verbose)
                        summary = summarize("D", records)
                        summary.update({
                            "task": "D", "label": cond, "trained_condition": "B_SHARED_phase4_frozen",
                            "eval_condition": cond, "seed": int(seed), "mode": mode,
                            "config_hash": cfg_hash,
                        })
                        p = out_dir / f"{cond}__{mode}__seed{seed}.json"
                        p.write_text(json.dumps({"summary": summary, "records": records},
                                                separators=(",", ":")) + "\n", encoding="utf-8")
                    print(f"[eval] D {cond} {mode} done ({time.time()-started:.1f}s)", flush=True)
            run_manifest["coverage"]["D"] = {"conditions": len(cfg["task_d"]["conditions"]),
                                             "seeds_greedy": len(seeds_all),
                                             "heldout_scenarios": len(held)}
        if "E" in tasks:
            all_seeds = [int(s) for s in cfg["task_e"]["training_seeds"]]
            if args.seeds:
                seeds_all = [int(x) for x in args.seeds.split(",") if x.strip() and int(x) in all_seeds]
            else:
                seeds_all = all_seeds
            base = int(cfg["cohorts"]["heldout_base"])
            n_e = int(cfg["task_e"]["heldout_seeds_per_distance"])
            held = [base + i for i in range(n_e)]
            out_dir = eval_dir / "E"
            out_dir.mkdir(parents=True, exist_ok=True)
            for d in cfg["cohorts"]["heldout_task_e_distances"]:
                for cond in cfg["task_e"]["conditions"]:
                    for mode in modes:
                        use_seeds = seeds_all if mode == "greedy" else [
                            int(s) for s in stoch_cfg["task_e_seeds"] if int(s) in seeds_all
                        ]
                        for seed in use_seeds:
                            docs = load_task_e_models(int(seed))
                            verbose = bool(mode == "greedy" and int(seed) == int(cfg["task_e"]["primary_seed"])
                                           and cond in ("B_SHARED", "E_WRONG_MATCHED", "E_CLEARED"))
                            rng_seed = int(seed) * 1009 + 1 * 97 + int(d) * 53 + (0 if mode == "greedy" else 131)
                            records = run_scenarios(bridge, "E", cond, held, docs, mode, rng_seed,
                                                    {"distance": int(d)}, verbose)
                            summary = summarize("E", records)
                            summary.update({
                                "task": "E", "label": cond, "trained_condition": "B_SHARED_corrective",
                                "eval_condition": cond, "seed": int(seed), "mode": mode,
                                "distance": int(d), "config_hash": cfg_hash,
                            })
                            p = out_dir / f"{cond}__d{int(d)}__{mode}__seed{seed}.json"
                            p.write_text(json.dumps({"summary": summary, "records": records},
                                                    separators=(",", ":")) + "\n", encoding="utf-8")
                    print(f"[eval] E d{d} {cond} done ({time.time()-started:.1f}s)", flush=True)
            run_manifest["coverage"]["E"] = {
                "conditions": len(cfg["task_e"]["conditions"]),
                "distances": len(cfg["cohorts"]["heldout_task_e_distances"]),
                "seeds_greedy": len(seeds_all),
                "heldout_seeds_per_distance": len(held),
            }
        run_manifest["elapsed_seconds"] = round(time.time() - started, 3)
        (eval_dir / "eval_run_manifest.json").write_text(
            json.dumps(run_manifest, indent=2) + "\n", encoding="utf-8")
    finally:
        bridge.close()


if __name__ == "__main__":
    main()
