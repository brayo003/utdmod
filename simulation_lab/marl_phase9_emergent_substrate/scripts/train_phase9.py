#!/usr/bin/env python3
"""Phase 9 PPO trainer for parameter-shared multi-agent emergent substrate task.

Both agents (sender A and receiver B) execute the same learned tanh-MLP/softmax
policy with distinct identities and observations. Episodes are two-turn: A acts on its
ordinary+published observation and its action drives a bounded contribution through the
authoritative Java sink; the substrate integrates and publishes; B observes only the
published phase-9 observation and acts. Rewards: collective success (B selects the
hidden-side action) for both plus A's individual target-side movement component.
No deterministic ledger-to-action mapping exists; all action selection is learned.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

import numpy as np

from phase9_core import (
    ACTION_NAMES, CONDITIONS, FULL_DIM, LAYOUTS, OBS_SCHEMA, BridgeClient, classpath,
    forward_batch, init_model, model_to_doc, sample_actions, sha256_file, softmax,
    validate_model_doc,
)

PHASE_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG: Dict[str, Any] = {
    "hidden_size": 32,
    "episodes_per_update": 64,
    "updates": 120,
    "learning_rate": 0.003,
    "entropy_coef": 0.02,
    "value_coef": 0.5,
    "ppo_epochs": 4,
    "minibatch_size": 128,
    "clip_eps": 0.2,
    "max_grad_norm": 1.0,
    "training_seed": 9001,
    "train_seed_start": 9100000,
    "layout_cycle": LAYOUTS,
    "save_every": 20,
    "model_id": "phase9_shared_mlp_tanh_softmax",
    "model_version": "phase9-v1",
}


def init_adam(model: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
    out = {}
    for k, v in model.items():
        out["m_" + k] = np.zeros_like(v)
        out["v_" + k] = np.zeros_like(v)
    return out


def adam_step(model: Dict[str, np.ndarray], grads: Dict[str, np.ndarray],
              state: Dict[str, np.ndarray], lr: float, step: int,
              beta1: float = 0.9, beta2: float = 0.999, eps: float = 1e-8,
              max_norm: float = 1.0) -> None:
    total_sq = sum(float(np.sum(g * g)) for g in grads.values())
    norm = math.sqrt(total_sq)
    clip = 1.0
    if norm > max_norm:
        clip = max_norm / norm
    for k in model:
        g = grads[k] * clip
        state["m_" + k] = beta1 * state["m_" + k] + (1.0 - beta1) * g
        state["v_" + k] = beta2 * state["v_" + k] + (1.0 - beta2) * (g * g)
        mhat = state["m_" + k] / (1.0 - beta1 ** step)
        vhat = state["v_" + k] / (1.0 - beta2 ** step)
        model[k] = model[k] - lr * mhat / (np.sqrt(vhat) + eps)


def ppo_update(model: Dict[str, np.ndarray], state: Dict[str, np.ndarray], step: int,
               offset: np.ndarray, scale: np.ndarray,
               obs: np.ndarray, actions: np.ndarray, old_logp: np.ndarray,
               old_value: np.ndarray, rewards: np.ndarray, cfg: Dict[str, Any],
               rng: np.random.RandomState) -> Dict[str, float]:
    n = obs.shape[0]
    advantages = rewards - old_value
    if n > 1:
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
    total_policy_loss = 0.0
    total_value_loss = 0.0
    total_entropy = 0.0
    updates = 0
    idx0 = np.arange(n)
    for _ in range(int(cfg["ppo_epochs"])):
        rng.shuffle(idx0)
        for start in range(0, n, int(cfg["minibatch_size"])):
            mb = idx0[start:start + int(cfg["minibatch_size"])]
            if len(mb) == 0:
                continue
            x = (obs[mb] - offset) * scale
            z1 = x @ model["W1"].T + model["b1"]
            h = np.tanh(z1)
            logits = h @ model["W2"].T + model["b2"]
            value = h @ model["Wv"] + model["bv"][0]
            probs = softmax(logits)
            log_probs = np.log(np.clip(probs, 1e-12, 1.0))
            chosen = log_probs[np.arange(len(mb)), actions[mb]]
            ratio = np.exp(chosen - old_logp[mb])
            clipped_ratio = np.clip(ratio, 1.0 - cfg["clip_eps"], 1.0 + cfg["clip_eps"])
            adv = advantages[mb]
            unclipped_obj = ratio * adv
            clipped_obj = clipped_ratio * adv
            use_unclipped = unclipped_obj <= clipped_obj
            grad_logp = np.where(use_unclipped, -adv * ratio, 0.0)
            total_policy_loss += float(np.mean(-np.minimum(unclipped_obj, clipped_obj)))
            total_value_loss += float(np.mean(0.5 * (value - rewards[mb]) ** 2))
            entropy_per = -np.sum(probs * log_probs, axis=1)
            total_entropy += float(np.mean(entropy_per))

            # dL/dlogits
            onehot = np.zeros_like(probs)
            onehot[np.arange(len(mb)), actions[mb]] = 1.0
            dz = grad_logp[:, None] * (onehot - probs)
            # entropy bonus: loss includes -entropy_coef * H
            ent_coef = float(cfg["entropy_coef"])
            dz += ent_coef * probs * (log_probs + entropy_per[:, None])
            dz /= len(mb)

            dv = float(cfg["value_coef"]) * (value - rewards[mb]) / len(mb)
            grads: Dict[str, np.ndarray] = {}
            grads["W2"] = dz.T @ h
            grads["b2"] = np.sum(dz, axis=0)
            grads["Wv"] = dv @ h
            grads["bv"] = np.asarray([np.sum(dv)], dtype=np.float64)
            dh = dz @ model["W2"] + dv[:, None] * model["Wv"][None, :]
            dpre = dh * (1.0 - h * h)
            grads["W1"] = dpre.T @ x
            grads["b1"] = np.sum(dpre, axis=0)
            step += 1
            adam_step(model, grads, state, float(cfg["learning_rate"]), step, max_norm=cfg["max_grad_norm"])
            updates += 1
    return {
        "policy_loss": total_policy_loss / max(1, updates),
        "value_loss": total_value_loss / max(1, updates),
        "entropy": total_entropy / max(1, updates),
        "grad_steps": updates,
    }


def collect_pilot(bridge: BridgeClient, n: int = 128, seed_base: int = 777000) -> Tuple[np.ndarray, np.ndarray]:
    obs_samples: List[np.ndarray] = []
    seeds = [seed_base + i for i in range(n)]
    for layout in LAYOUTS:
        reset = bridge.reset_batch("FULL", seeds[:32], layout)
        obs_a = np.asarray([r["a_obs"] for r in reset], dtype=np.float64)
        a_actions = (np.arange(len(reset)) % 7).tolist()
        a_res = bridge.step_a_batch(a_actions)
        obs_b = np.asarray([r["b_obs"] for r in a_res], dtype=np.float64)
        bridge.step_b_batch([0] * len(reset))
        obs_samples.append(obs_a)
        obs_samples.append(obs_b)
    all_obs = np.concatenate(obs_samples, axis=0)
    mean = np.mean(all_obs, axis=0)
    std = np.std(all_obs, axis=0)
    scale = np.where(std > 1e-6, 1.0 / std, 1.0)
    return mean.astype(np.float64), scale.astype(np.float64)


def evaluate_policy(bridge: BridgeClient, model: Dict[str, np.ndarray],
                    offset: np.ndarray, scale: np.ndarray, condition: str,
                    seeds: Sequence[int], layout: str = "default",
                    delay_steps: int = 0, force_a: int | None = None) -> Dict[str, Any]:
    reset = bridge.reset_batch(condition, seeds, layout, delay_steps)
    obs_a = np.asarray([r["a_obs"] for r in reset], dtype=np.float64)
    if force_a is None:
        probs_a = softmax(forward_batch(model, obs_a, offset, scale)["logits"])
        a_actions = np.argmax(probs_a, axis=1)
    else:
        a_actions = np.full(len(reset), int(force_a), dtype=np.int64)
    a_res = bridge.step_a_batch(a_actions.tolist())
    obs_b = np.asarray([r["b_obs"] for r in a_res], dtype=np.float64)
    probs_b = softmax(forward_batch(model, obs_b, offset, scale)["logits"])
    b_actions = np.argmax(probs_b, axis=1)
    results = bridge.step_b_batch(b_actions.tolist())
    b_correct = sum(1 for r in results if r["b_correct"])
    a_correct = sum(1 for r in results if r["a_correct_side"])
    both = sum(1 for r in results if r["b_correct"] and r["a_correct_side"])
    return {
        "condition": condition, "layout": layout, "delay_steps": delay_steps,
        "force_a": force_a, "n": len(results),
        "b_correct": b_correct, "a_correct_side": a_correct, "both_correct": both,
        "b_accuracy": b_correct / max(1, len(results)),
        "a_accuracy": a_correct / max(1, len(results)),
        "collective_accuracy": both / max(1, len(results)),
        "mean_reward_b": float(np.mean([r["reward_b"] for r in results])),
        "b_action_counts": {ACTION_NAMES[i]: int(sum(1 for r in results if r["b_action"] == i)) for i in range(7)},
        "a_action_counts": {ACTION_NAMES[i]: int(sum(1 for r in results if r["a_action"] == i)) for i in range(7)},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=PHASE_ROOT / "configs" / "phase9_training_config.json")
    parser.add_argument("--out-dir", type=Path, default=PHASE_ROOT / "training")
    parser.add_argument("--checkpoint-dir", type=Path, default=PHASE_ROOT / "checkpoints")
    parser.add_argument("--updates", type=int, default=None)
    args = parser.parse_args()

    cfg = dict(DEFAULT_CONFIG)
    if args.config.is_file():
        cfg.update(json.loads(args.config.read_text(encoding="utf-8")))
    if args.updates is not None:
        cfg["updates"] = args.updates
    out_dir = Path(args.out_dir)
    ckpt_dir = Path(args.checkpoint_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    config_path = out_dir / "effective_training_config.json"
    config_path.write_text(json.dumps(cfg, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    rng = np.random.RandomState(int(cfg["training_seed"]))
    bridge = BridgeClient(classpath())
    log_path = out_dir / "train_metrics.jsonl"
    raw_log_path = out_dir / "train_episodes.jsonl"
    log_f = log_path.open("w", encoding="utf-8")
    raw_f = raw_log_path.open("w", encoding="utf-8")
    start_time = time.time()
    try:
        offset, scale = collect_pilot(bridge, seed_base=int(cfg["train_seed_start"]) - 50000)
        model = init_model(FULL_DIM, int(cfg["hidden_size"]), int(cfg["training_seed"]))
        state = init_adam(model)
        adam_step_index = 0
        episodes_done = 0
        seed_cursor = int(cfg["train_seed_start"])
        start_time_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        for update in range(int(cfg["updates"])):
            layout = cfg["layout_cycle"][update % len(cfg["layout_cycle"])]
            n = int(cfg["episodes_per_update"])
            seeds = list(range(seed_cursor, seed_cursor + n))
            seed_cursor += n
            reset = bridge.reset_batch("FULL", seeds, layout)
            obs_a = np.asarray([r["a_obs"] for r in reset], dtype=np.float64)
            fwd_a = forward_batch(model, obs_a, offset, scale)
            probs_a = softmax(fwd_a["logits"])
            actions_a = sample_actions(probs_a, rng)
            logp_a = np.log(np.clip(probs_a[np.arange(n), actions_a], 1e-12, 1.0))
            val_a = fwd_a["value"]

            a_res = bridge.step_a_batch(actions_a.tolist())
            obs_b = np.asarray([r["b_obs"] for r in a_res], dtype=np.float64)
            fwd_b = forward_batch(model, obs_b, offset, scale)
            probs_b = softmax(fwd_b["logits"])
            actions_b = sample_actions(probs_b, rng)
            logp_b = np.log(np.clip(probs_b[np.arange(n), actions_b], 1e-12, 1.0))
            val_b = fwd_b["value"]
            results = bridge.step_b_batch(actions_b.tolist())
            rew_a = np.asarray([r["reward_a"] for r in results], dtype=np.float64)
            rew_b = np.asarray([r["reward_b"] for r in results], dtype=np.float64)

            # Combined on-policy buffer (same shared policy in both roles).
            all_obs = np.concatenate([obs_a, obs_b], axis=0)
            all_actions = np.concatenate([actions_a, actions_b], axis=0)
            all_logp = np.concatenate([logp_a, logp_b], axis=0)
            all_val = np.concatenate([val_a, val_b], axis=0)
            all_rew = np.concatenate([rew_a, rew_b], axis=0)
            stats = ppo_update(model, state, adam_step_index, offset, scale,
                               all_obs, all_actions, all_logp, all_val, all_rew, cfg, rng)
            adam_step_index = int(stats["grad_steps"])
            episodes_done += n
            batch_b_acc = sum(1 for r in results if r["b_correct"]) / n
            batch_a_acc = sum(1 for r in results if r["a_correct_side"]) / n
            both_acc = sum(1 for r in results if r["b_correct"] and r["a_correct_side"]) / n
            row = {
                "update": update, "layout": layout, "episodes_total": episodes_done,
                "batch_b_accuracy": batch_b_acc, "batch_a_accuracy": batch_a_acc,
                "batch_both_accuracy": both_acc,
                "mean_reward_a": float(np.mean(rew_a)),
                "mean_reward_b": float(np.mean(rew_b)),
                "policy_loss": stats["policy_loss"], "value_loss": stats["value_loss"],
                "entropy": stats["entropy"], "elapsed_s": round(time.time() - start_time, 3),
            }
            log_f.write(json.dumps(row) + "\n")
            log_f.flush()
            for i, r in enumerate(results):
                raw_f.write(json.dumps({
                    "update": update, "seed": r["seed"], "layout": layout,
                    "condition": "FULL", "hidden_bit": r["hidden_bit"],
                    "a_action": int(actions_a[i]), "b_action": int(actions_b[i]),
                    "a_action_sampled": int(actions_a[i]), "b_action_sampled": int(actions_b[i]),
                    "a_correct_side": r["a_correct_side"], "b_correct": r["b_correct"],
                    "reward_a": r["reward_a"], "reward_b": r["reward_b"],
                    "contribution_applied": r["contribution_applied"],
                    "ledger_id": r["contribution_ledger_id"],
                    "published_epoch": r["published_epoch_id"],
                    "b_obs_contribution_ids": r["b_obs_contribution_ids"],
                }) + "\n")
            raw_f.flush()
            if (update + 1) % int(cfg["save_every"]) == 0 or update + 1 == int(cfg["updates"]):
                doc = model_to_doc(model, offset, scale, cfg["model_id"], cfg["model_version"],
                                   int(cfg["hidden_size"]), int(cfg["training_seed"]), "FULL",
                                   "PPO-selected on-policy checkpoint for Phase 9 emergent substrate task",
                                   {"episodes_done": episodes_done, "updates_done": update + 1,
                                    "training_start_utc": start_time_iso,
                                    "train_config_sha256": sha256_file(config_path)})
                validate_model_doc(doc)
                (ckpt_dir / f"phase9_shared_seed{cfg['training_seed']}_update{update + 1:04d}.model.json").write_text(
                    json.dumps(doc, indent=2) + "\n", encoding="utf-8")
                # Final checkpoint also written to a stable name.
                (ckpt_dir / "phase9_shared_latest.model.json").write_text(
                    json.dumps(doc, indent=2) + "\n", encoding="utf-8")
            if update % 10 == 0 or update + 1 == int(cfg["updates"]):
                print(f"update {update + 1}/{cfg['updates']} layout={layout} "
                      f"b_acc={batch_b_acc:.3f} a_acc={batch_a_acc:.3f} both={both_acc:.3f} "
                      f"entropy={stats['entropy']:.3f} elapsed={time.time() - start_time:.1f}s", flush=True)
        summary = {
            "model_id": cfg["model_id"], "model_version": cfg["model_version"],
            "training_seed": cfg["training_seed"], "episodes_done": episodes_done,
            "updates_done": int(cfg["updates"]), "elapsed_s": time.time() - start_time,
            "train_metrics": str(log_path), "train_episodes": str(raw_log_path),
            "effective_config": str(config_path),
        }
        (out_dir / "training_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print("training complete", json.dumps(summary))
    finally:
        log_f.close()
        raw_f.close()
        bridge.close()


if __name__ == "__main__":
    main()
