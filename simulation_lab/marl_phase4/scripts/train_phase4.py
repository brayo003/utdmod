#!/usr/bin/env python3
"""Deterministic Phase 4 PPO training over the Java-authoritative environment.

All observations/substrate transitions come from Phase4BridgeCli. NumPy is used only
for policy optimisation/inference; no Python UTD evolution exists.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from phase4_core import (
    ACTION_DIM, EVALUATION_CONDITIONS, FULL_DIM, MODEL_SCHEMA, OBS_SCHEMA_ID,
    ORDINARY_DIM, PHASE_ROOT, TASKS, TRAINING_CONDITIONS, JavaBridge,
    action_names, build_model_doc, forward, init_model, normalize_obs, sha256_file,
    sha256_json, softmax, validate_model_doc, validate_observation,
)


class Adam:
    def __init__(self, params: Dict[str, np.ndarray], lr: float):
        self.lr = lr
        self.t = 0
        self.m = {k: np.zeros_like(v) for k, v in params.items()}
        self.v = {k: np.zeros_like(v) for k, v in params.items()}

    def step(self, params: Dict[str, np.ndarray], grads: Dict[str, np.ndarray], clip_norm: float = 5.0) -> None:
        self.t += 1
        norm = math.sqrt(sum(float(np.sum(g * g)) for g in grads.values()))
        scale = clip_norm / norm if norm > clip_norm and norm > 0 else 1.0
        for k in params:
            g = grads[k] * scale
            self.m[k] = 0.9 * self.m[k] + 0.1 * g
            self.v[k] = 0.999 * self.v[k] + 0.001 * (g * g)
            mh = self.m[k] / (1.0 - 0.9 ** self.t)
            vh = self.v[k] / (1.0 - 0.999 ** self.t)
            params[k] -= self.lr * mh / (np.sqrt(vh) + 1e-8)


def ppo_update(params: Dict[str, np.ndarray], optimizer: Adam, transitions: List[Dict[str, Any]],
               rng: np.random.RandomState, offset: np.ndarray, scale: np.ndarray,
               cfg: Dict[str, Any]) -> Dict[str, float]:
    if not transitions:
        return {"policy_loss": 0.0, "value_loss": 0.0, "entropy": 0.0, "updates": 0.0}
    obs = np.stack([t["obs"] for t in transitions]).astype(np.float64)
    x_all = normalize_obs(obs, offset[None, :], scale[None, :])
    actions = np.asarray([t["action"] for t in transitions], dtype=np.int64)
    rewards = np.asarray([t["reward"] for t in transitions], dtype=np.float64)
    old_logp = np.asarray([t["logp"] for t in transitions], dtype=np.float64)
    old_values = np.asarray([t["value"] for t in transitions], dtype=np.float64)
    returns = rewards
    adv = returns - old_values
    if adv.size > 1:
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
    epochs = int(cfg["ppo_epochs"])
    minibatch = int(cfg["minibatch_size"])
    clip_eps = float(cfg["ppo_clip_eps"])
    entropy_coef = float(cfg["entropy_coef"])
    value_coef = float(cfg["value_coef"])
    tot_p = tot_v = tot_e = 0.0
    updates = 0
    for _ in range(epochs):
        order = rng.permutation(len(transitions))
        for start in range(0, len(order), minibatch):
            idx = order[start:start + minibatch]
            if idx.size == 0:
                continue
            xb = x_all[idx]
            ab = actions[idx]
            advb = adv[idx]
            retb = returns[idx]
            oldb = old_logp[idx]
            m = float(idx.size)
            z1 = xb @ params["W1"].T + params["b1"][None, :]
            h = np.tanh(z1)
            logits = h @ params["W2"].T + params["b2"][None, :]
            values = h @ params["Wv"] + params["bv"][0]
            row_max = logits.max(axis=1, keepdims=True)
            exps = np.exp(np.clip(logits - row_max, -60.0, 60.0))
            probs = exps / exps.sum(axis=1, keepdims=True)
            chosen = probs[np.arange(idx.size), ab]
            logp = np.log(np.maximum(chosen, 1e-12))
            ratio = np.exp(np.clip(logp - oldb, -20.0, 20.0))
            unclipped = ratio * advb
            clipped = np.clip(ratio, 1.0 - clip_eps, 1.0 + clip_eps) * advb
            surrogate = np.minimum(unclipped, clipped)
            active = np.where(unclipped <= clipped, 1.0, 0.0)
            onehot = np.zeros_like(probs)
            onehot[np.arange(idx.size), ab] = 1.0
            dlogits = (probs - onehot) * (ratio * advb * active)[:, None] / m
            entropy = -np.sum(probs * np.log(np.maximum(probs, 1e-12)), axis=1)
            dlogits += entropy_coef * probs * (np.log(np.maximum(probs, 1e-12)) + entropy[:, None]) / m
            grads = {k: np.zeros_like(v) for k, v in params.items()}
            grads["W2"] += dlogits.T @ h
            grads["b2"] += dlogits.sum(axis=0)
            dh = dlogits @ params["W2"]
            dv = value_coef * (values - retb) / m
            grads["Wv"] += dv @ h
            grads["bv"][0] += float(dv.sum())
            dh += dv[:, None] * params["Wv"][None, :]
            dz1 = dh * (1.0 - h * h)
            grads["W1"] += dz1.T @ xb
            grads["b1"] += dz1.sum(axis=0)
            optimizer.step(params, grads, float(cfg["grad_clip_norm"]))
            tot_p += float(-np.mean(surrogate))
            tot_v += float(0.5 * np.mean((values - retb) ** 2))
            tot_e += float(np.mean(entropy))
            updates += 1
    return {
        "policy_loss": tot_p / max(1, updates),
        "value_loss": tot_v / max(1, updates),
        "entropy": tot_e / max(1, updates),
        "updates": float(updates),
    }


def select_action(params: Dict[str, np.ndarray], obs: np.ndarray, offset: np.ndarray,
                  scale: np.ndarray, rng: Optional[np.random.RandomState]) -> Tuple[int, float, float]:
    x = normalize_obs(obs, offset, scale)
    logits, value, _ = forward(params, x)
    probs = softmax(logits)
    if rng is None:
        action = int(np.argmax(probs))
    else:
        action = int(rng.choice(ACTION_DIM, p=probs))
    return action, float(np.log(max(probs[action], 1e-12))), float(value)


def policy_count(task: str) -> int:
    return 2 if task == "D" else 1


def policy_key(task: str, index: int) -> str:
    if task == "D":
        return "A1" if index == 0 else "A2"
    return "B"


def collect_batch(bridge: JavaBridge, task: str, condition: str, seeds: Sequence[int],
                  params_list: List[Dict[str, np.ndarray]], offsets: List[np.ndarray],
                  scales: List[np.ndarray], rng: Optional[np.random.RandomState],
                  overrides: Optional[Dict[str, Any]] = None) -> Tuple[List[List[Dict[str, Any]]], List[Dict[str, Any]]]:
    """Run one batch of complete episodes; returns transitions per policy and episode summaries."""
    results = bridge.reset_batch(task, condition, seeds, overrides)
    n = len(results)
    active = [True] * n
    transitions: List[List[Dict[str, Any]]] = [[] for _ in params_list]
    episode_rewards: List[List[float]] = [[] for _ in range(n)]
    episode_success: List[List[bool]] = [[] for _ in range(n)]
    max_steps = 7 if task == "C" else (2 if task == "D" else 1)
    for _ in range(max_steps):
        indices = [i for i in range(n) if active[i]]
        if not indices:
            break
        actions = []
        pending: Dict[int, Tuple[int, float, float, np.ndarray]] = {}
        for i in indices:
            r = results[i]
            pidx = 1 if task == "D" and int(r["phase"]) == 1 else 0
            obs = np.asarray(r["obs"], dtype=np.float64)
            action, logp, val = select_action(params_list[pidx], obs, offsets[pidx], scales[pidx], rng)
            actions.append(action)
            pending[i] = (pidx, action, logp, val, obs)
        step_results = bridge.step_batch(actions, condition, task)
        by_index = {idx: step_results[j] for j, idx in enumerate(indices)}
        for i in indices:
            pidx, action, logp, val, obs = pending[i]
            sr = by_index[i]
            reward = float(sr.get("reward", 0.0))
            episode_rewards[i].append(reward)
            episode_success[i].append(bool(sr.get("info", {}).get("success", sr.get("reward", 0.0) == 1.0)))
            transitions[pidx].append({
                "obs": obs, "action": action, "logp": logp, "value": val,
                "reward": reward, "done": bool(sr.get("done", False)),
            })
            if bool(sr.get("done", False)):
                active[i] = False
            else:
                results[i] = sr
    summaries = []
    for i in range(n):
        summaries.append({
            "rewards": episode_rewards[i],
            "mean_reward": float(np.mean(episode_rewards[i])) if episode_rewards[i] else 0.0,
            "success": episode_success[i],
            "mean_success": float(np.mean(episode_success[i])) if episode_success[i] else 0.0,
        })
    return transitions, summaries


def compute_normalization(bridge: JavaBridge, cfg: Dict[str, Any], log: bool = True) -> Dict[str, Any]:
    """Training-cohort-only normalization: offset=0, scale=1/std over B_SHARED train observations."""
    out: Dict[str, Any] = {"rule": "offset=0; ordinary scale=1; substrate scale=1/max(train_std,1e-4); no upper clamp",
                           "source": "Java B_SHARED train-cohort calibration scenarios", "tasks": {}}
    cal_seeds = list(range(int(cfg["train_scenario_base"]), int(cfg["train_scenario_base"]) + int(cfg["calibration_scenarios"])))
    for task in TASKS:
        rows: List[List[float]] = []
        # collect across ordinary and B_SHARED full observations; A_BASELINE rows are 4-D
        batch = 32
        for start in range(0, len(cal_seeds), batch):
            seeds = cal_seeds[start:start + batch]
            results = bridge.reset_batch(task, "B_SHARED", seeds)
            active = [True] * len(results)
            max_steps = 7 if task == "C" else (2 if task == "D" else 1)
            for _ in range(max_steps):
                idxs = [i for i in range(len(results)) if active[i]]
                if not idxs:
                    break
                for i in idxs:
                    rows.append(list(map(float, results[i]["obs"])))
                step_results = bridge.step_batch([1] * len(idxs), "B_SHARED", task)
                for j, i in enumerate(idxs):
                    if step_results[j].get("done"):
                        active[i] = False
                    else:
                        results[i] = step_results[j]
        arr = np.asarray(rows, dtype=np.float64)
        if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] != FULL_DIM:
            raise RuntimeError(f"bad calibration matrix for task {task}: {arr.shape}")
        offset = np.zeros(FULL_DIM, dtype=np.float64)
        scale = np.ones(FULL_DIM, dtype=np.float64)
        std = arr.std(axis=0)
        for j in range(ORDINARY_DIM, FULL_DIM):
            scale[j] = 1.0 / max(float(std[j]), 1e-4)
        nonzero_frac = (arr != 0).mean(axis=0)
        out["tasks"][task] = {
            "offset": offset.tolist(), "scale": scale.tolist(),
            "raw_mean": arr.mean(axis=0).tolist(), "raw_std": std.tolist(),
            "raw_min": arr.min(axis=0).tolist(), "raw_max": arr.max(axis=0).tolist(),
            "nonzero_fraction": nonzero_frac.tolist(), "samples": int(arr.shape[0]),
        }
        if log:
            print(f"[normalization] task {task}: {arr.shape[0]} rows; substrate std={np.round(std[ORDINARY_DIM:], 6).tolist()} scale={np.round(scale[ORDINARY_DIM:], 2).tolist()}", flush=True)
    return out


def train_all(cfg: Dict[str, Any], only_task: Optional[str] = None) -> None:
    config_path = PHASE_ROOT / "configs" / "phase4_protocol_frozen.json"
    cfg_hash = sha256_file(config_path)
    results_dir = PHASE_ROOT / "results"
    ckpt_dir = results_dir / "checkpoints"
    train_dir = results_dir / "train"
    for d in (ckpt_dir, train_dir):
        d.mkdir(parents=True, exist_ok=True)
    bridge = JavaBridge()
    try:
        norm_path = results_dir / "normalization.json"
        if norm_path.is_file():
            norm = json.loads(norm_path.read_text(encoding="utf-8"))
        else:
            norm = compute_normalization(bridge, cfg)
            norm["config_hash"] = cfg_hash
            norm_path.write_text(json.dumps(norm, indent=2) + "\n", encoding="utf-8")
        manifest: Dict[str, Any] = {"config_hash": cfg_hash, "models": [], "normalization_sha256": sha256_file(norm_path)}
        started = time.time()
        tasks = [only_task] if only_task else TASKS
        for task in tasks:
            offset_full = np.asarray(norm["tasks"][task]["offset"], dtype=np.float64)
            scale_full = np.asarray(norm["tasks"][task]["scale"], dtype=np.float64)
            episodes = int(cfg["episodes_by_task"][task])
            batch_eps = min(int(cfg["batch_size"]), episodes)
            for condition in TRAINING_CONDITIONS:
                using_full = condition != "A_BASELINE"
                dim = FULL_DIM if using_full else ORDINARY_DIM
                offset = offset_full[:dim].copy()
                scale = scale_full[:dim].copy()
                if not using_full:
                    offset[:] = 0.0
                    scale[:] = 1.0
                for seed in cfg["train_seeds"]:
                    t0 = time.time()
                    npol = policy_count(task)
                    params_list = []
                    opt_list = []
                    for pi in range(npol):
                        init_seed = int(seed) * 97 + pi * 100003 + (TASKS.index(task) + 1) * 1009 + (
                            TRAINING_CONDITIONS.index(condition) + 1) * 7919
                        params = init_model(dim, int(cfg["hidden_size"]), init_seed)
                        params_list.append(params)
                        opt_list.append(Adam(params, float(cfg["learning_rate"])))
                    rng = np.random.RandomState((int(seed) * 131 + TASKS.index(task) * 17 + TRAINING_CONDITIONS.index(condition)) & 0x7FFFFFFF)
                    all_trans: List[List[Dict[str, Any]]] = [[] for _ in params_list]
                    all_summaries: List[Dict[str, Any]] = []
                    ep_done = 0
                    batch_id = 0
                    while ep_done < episodes:
                        n_this = min(batch_eps, episodes - ep_done)
                        scenario_seeds = [
                            int(cfg["train_scenario_base"]) + TASKS.index(task) * 100000
                            + TRAINING_CONDITIONS.index(condition) * 10000
                            + int(seed) * 100 + ep_done + j
                            for j in range(n_this)
                        ]
                        # Matched scenario seeds across conditions: remove condition offset.
                        scenario_seeds = [
                            int(cfg["train_scenario_base"]) + TASKS.index(task) * 100000
                            + int(seed) * 1000 + ep_done + j
                            for j in range(n_this)
                        ]
                        trans, summaries = collect_batch(
                            bridge, task, condition, scenario_seeds, params_list,
                            [offset] * npol, [scale] * npol, rng)
                        updates = []
                        for pi in range(npol):
                            all_trans[pi].extend(trans[pi])
                            upd = ppo_update(params_list[pi], opt_list[pi], trans[pi], rng, offset, scale, cfg)
                            updates.append(upd)
                        all_summaries.extend(summaries)
                        ep_done += n_this
                        batch_id += 1
                    # save checkpoints
                    seed_models = []
                    for pi in range(npol):
                        role = policy_key(task, pi)
                        doc = build_model_doc(
                            params_list[pi], task, condition, int(seed), offset, scale, cfg_hash,
                            episodes,
                            extra={
                                "role": role,
                                "task": task,
                                "condition": condition,
                                "policy_index": pi,
                                "policy_count": npol,
                                "train_scenario_base": int(cfg["train_scenario_base"]),
                                "train_scenario_count": episodes,
                                "architecture_seed": int(seed) * 97 + pi * 100003 + (TASKS.index(task) + 1) * 1009 + (TRAINING_CONDITIONS.index(condition) + 1) * 7919,
                            },
                        )
                        if npol == 1:
                            fname = f"{task}_{condition}_seed{seed}.model.json"
                        else:
                            fname = f"{task}_{condition}_seed{seed}_{role}.model.json"
                        path = ckpt_dir / fname
                        path.write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
                        seed_models.append({"role": role, "path": str(path.relative_to(PHASE_ROOT)), "sha256": sha256_file(path)})
                        manifest["models"].append({
                            "task": task, "condition": condition, "seed": int(seed), "role": role,
                            "path": str(path.relative_to(PHASE_ROOT)), "sha256": sha256_file(path),
                            "episodes": episodes, "transitions": len(all_trans[pi]),
                            "observation_dimension": dim,
                        })
                    last = all_summaries[-min(64, len(all_summaries)):]
                    summary = {
                        "task": task, "condition": condition, "seed": int(seed),
                        "episodes": episodes, "batches": batch_id,
                        "last64_stochastic_mean_reward": float(np.mean([s["mean_reward"] for s in last])),
                        "last64_stochastic_mean_success": float(np.mean([s["mean_success"] for s in last])),
                        "transitions_per_policy": [len(x) for x in all_trans],
                        "models": seed_models,
                        "elapsed_seconds": round(time.time() - t0, 3),
                        "config_hash": cfg_hash,
                    }
                    (train_dir / f"{task}_{condition}_seed{seed}.training.json").write_text(
                        json.dumps(summary, indent=2) + "\n", encoding="utf-8")
                    print(f"[train] {task} {condition} seed {seed}: eps={episodes} last64_reward={summary['last64_stochastic_mean_reward']:.3f} last64_success={summary['last64_stochastic_mean_success']:.3f} time={summary['elapsed_seconds']}s", flush=True)
        manifest["total_models"] = len(manifest["models"])
        manifest["elapsed_seconds"] = round(time.time() - started, 3)
        (results_dir / "frozen_models.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    finally:
        bridge.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(PHASE_ROOT / "configs" / "phase4_protocol_frozen.json"))
    ap.add_argument("--task", default=None)
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    train_all(cfg, args.task)


if __name__ == "__main__":
    main()
