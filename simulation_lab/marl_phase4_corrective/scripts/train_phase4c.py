#!/usr/bin/env python3
"""Corrective Phase 4 Task E policy training over the Java-authoritative environment.

Only new corrective Task E B_SHARED checkpoints are trained (10 independent seeds, fixed
budget, separate artifacts/schema). Original Phase 4 checkpoints are never modified.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from phase4c_core import (
    ACTION_DIM, FULL_DIM, MODEL_SCHEMA, OBS_SCHEMA_ID, ORDINARY_DIM, PHASE_ROOT,
    JavaBridge, action_names, build_model_doc, forward, init_model, normalize_obs,
    sha256_file, softmax, validate_observation,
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
                  scale: np.ndarray, rng: np.random.RandomState) -> Tuple[int, float, float]:
    x = normalize_obs(obs, offset, scale)
    logits, value, _ = forward(params, x)
    probs = softmax(logits)
    action = int(rng.choice(ACTION_DIM, p=probs))
    return action, float(np.log(max(probs[action], 1e-12))), float(value)


def collect_batch(bridge: JavaBridge, seeds: Sequence[int], params: Dict[str, np.ndarray],
                  offset: np.ndarray, scale: np.ndarray, rng: np.random.RandomState,
                  condition: str = "B_SHARED") -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    results = bridge.reset_batch("E", condition, seeds)
    transitions: List[Dict[str, Any]] = []
    summaries: List[Dict[str, Any]] = []
    actions: List[int] = []
    pending = []
    for r in results:
        obs = np.asarray(r["obs"], dtype=np.float64)
        action, logp, val = select_action(params, obs, offset, scale, rng)
        actions.append(action)
        pending.append((obs, action, logp, val))
    step_results = bridge.step_batch(actions, condition, "E")
    for (obs, action, logp, val), sr in zip(pending, step_results):
        reward = float(sr.get("reward", 0.0))
        success = bool(sr.get("info", {}).get("success", False))
        transitions.append({"obs": obs, "action": action, "logp": logp, "value": val,
                            "reward": reward, "done": bool(sr.get("done", False))})
        summaries.append({"reward": reward, "success": success})
    return transitions, summaries


def compute_normalization(bridge: JavaBridge, cfg: Dict[str, Any]) -> Dict[str, Any]:
    coh = cfg["cohorts"]
    base = int(coh["corrective_train_scenario_base"]) + int(coh["corrective_calibration_offset"])
    n = int(coh["corrective_calibration_scenarios"])
    seeds = [base + i for i in range(n)]
    results = bridge.reset_batch("E", "B_SHARED", seeds)
    rows = [list(map(float, r["obs"])) for r in results]
    arr = np.asarray(rows, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] != FULL_DIM:
        raise RuntimeError(f"bad calibration matrix: {arr.shape}")
    offset = np.zeros(FULL_DIM, dtype=np.float64)
    scale = np.ones(FULL_DIM, dtype=np.float64)
    std = arr.std(axis=0)
    for j in range(ORDINARY_DIM, FULL_DIM):
        scale[j] = 1.0 / max(float(std[j]), 1e-4)
    out = {
        "rule": "offset=0; ordinary scale=1; substrate scale=1/max(train_std,1e-4); no upper clamp",
        "source": "corrective Task E B_SHARED calibration cohort only",
        "tasks": {"E": {
            "offset": offset.tolist(), "scale": scale.tolist(),
            "raw_mean": arr.mean(axis=0).tolist(), "raw_std": std.tolist(),
            "raw_min": arr.min(axis=0).tolist(), "raw_max": arr.max(axis=0).tolist(),
            "nonzero_fraction": (arr != 0).mean(axis=0).tolist(), "samples": int(arr.shape[0]),
        }},
    }
    print(f"[normalization] Task E: {arr.shape[0]} rows; substrate std={np.round(std[ORDINARY_DIM:], 6).tolist()} "
          f"scale={np.round(scale[ORDINARY_DIM:], 2).tolist()}", flush=True)
    return out


def train_all(cfg: Dict[str, Any], config_path: Path) -> None:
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
            raise RuntimeError("refusing to overwrite existing corrective normalization; delete explicitly for a new protocol")
        norm = compute_normalization(bridge, cfg)
        norm["config_hash"] = cfg_hash
        norm_path.write_text(json.dumps(norm, indent=2) + "\n", encoding="utf-8")
        offset = np.asarray(norm["tasks"]["E"]["offset"], dtype=np.float64)
        scale = np.asarray(norm["tasks"]["E"]["scale"], dtype=np.float64)
        train_cfg = cfg["training"]
        episodes = int(train_cfg["task_e_episodes"])
        batch_eps = min(int(train_cfg["batch_size"]), episodes)
        seeds = [int(s) for s in cfg["task_e"]["training_seeds"]]
        first_seed = seeds[0]
        manifest: Dict[str, Any] = {
            "config_hash": cfg_hash,
            "models": [],
            "normalization_sha256": sha256_file(norm_path),
            "protocol_id": cfg["protocol_id"],
        }
        started = time.time()
        for seed in seeds:
            t0 = time.time()
            init_seed = seed * 97 + 13 * 1009 + 7919
            params = init_model(FULL_DIM, int(train_cfg["hidden_size"]), init_seed)
            opt = Adam(params, float(train_cfg["learning_rate"]))
            rng = np.random.RandomState((seed * 131 + 17) & 0x7FFFFFFF)
            all_trans: List[Dict[str, Any]] = []
            summaries: List[Dict[str, Any]] = []
            ep_done = 0
            batch_id = 0
            seed_idx = seed - first_seed
            while ep_done < episodes:
                n_this = min(batch_eps, episodes - ep_done)
                scenario_seeds = [
                    int(cfg["cohorts"]["corrective_train_scenario_base"]) + seed_idx * 1000 + ep_done + j
                    for j in range(n_this)
                ]
                trans, sums = collect_batch(bridge, scenario_seeds, params, offset, scale, rng)
                upd = ppo_update(params, opt, trans, rng, offset, scale, train_cfg)
                all_trans.extend(trans)
                summaries.extend(sums)
                ep_done += n_this
                batch_id += 1
            doc = build_model_doc(
                params, "E", "B_SHARED", seed, offset, scale, cfg_hash, episodes,
                extra={
                    "role": "B",
                    "task": "E",
                    "condition": "B_SHARED",
                    "policy_index": 0,
                    "policy_count": 1,
                    "corrective_extension": True,
                    "training_seed_namespace": "corrective-6101-6110",
                    "train_scenario_base": int(cfg["cohorts"]["corrective_train_scenario_base"]),
                    "train_scenario_count": episodes,
                    "architecture_seed": init_seed,
                    "final_training_update": upd,
                },
            )
            path = ckpt_dir / f"E_B_SHARED_seed{seed}.model.json"
            path.write_text(json.dumps(doc, separators=(",", ":")) + "\n", encoding="utf-8")
            sha = sha256_file(path)
            manifest["models"].append({
                "task": "E", "condition": "B_SHARED", "seed": seed, "role": "B",
                "path": str(path.relative_to(PHASE_ROOT)), "sha256": sha,
                "episodes": episodes, "transitions": len(all_trans),
                "observation_dimension": FULL_DIM,
            })
            last = summaries[-min(64, len(summaries)):]
            summary = {
                "task": "E", "condition": "B_SHARED", "seed": seed,
                "episodes": episodes, "batches": batch_id,
                "last64_stochastic_mean_reward": float(np.mean([s["reward"] for s in last])),
                "last64_stochastic_mean_success": float(np.mean([s["success"] for s in last])),
                "transitions": len(all_trans),
                "model": {"path": str(path.relative_to(PHASE_ROOT)), "sha256": sha},
                "elapsed_seconds": round(time.time() - t0, 3),
                "config_hash": cfg_hash,
            }
            (train_dir / f"E_B_SHARED_seed{seed}.training.json").write_text(
                json.dumps(summary, indent=2) + "\n", encoding="utf-8")
            print(f"[train] E B_SHARED seed {seed}: eps={episodes} "
                  f"last64_reward={summary['last64_stochastic_mean_reward']:.3f} "
                  f"last64_success={summary['last64_stochastic_mean_success']:.3f} "
                  f"time={summary['elapsed_seconds']}s", flush=True)
        manifest["total_models"] = len(manifest["models"])
        manifest["elapsed_seconds"] = round(time.time() - started, 3)
        (results_dir / "frozen_models.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    finally:
        bridge.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(PHASE_ROOT / "configs" / "corrective_protocol_frozen.json"))
    args = ap.parse_args()
    config_path = Path(args.config)
    cfg = json.loads(config_path.read_text(encoding="utf-8"))
    train_all(cfg, config_path)


if __name__ == "__main__":
    main()
