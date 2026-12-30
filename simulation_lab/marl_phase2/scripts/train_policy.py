#!/usr/bin/env python3
"""Deterministic NumPy actor-critic training for Phase 2 skeleton combat.

Algorithm: PPO-style clipped-surrogate actor-critic with GAE(lambda=0.95),
a learned tanh-MLP value baseline, categorical softmax policy over the exact
Phase 1 7-action contract, entropy regularization and Adam. Weights are float64. No pretrained/Stage 5E parameters
are used or modified.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

from phase2_core import (
    ACTION_NAMES,
    COMBAT_DIM,
    COMBAT_SCHEMA_ID,
    FULL_DIM,
    FULL_SCHEMA_ID,
    ACTION_SCHEMA_ID,
    MODEL_SCHEMA,
    MODEL_SCHEMA_VERSION,
    MODEL_TYPE,
    PHASE_ROOT,
    clip,
    forward,
    init_model,
    load_trace_bank,
    sha256_file,
    softmax,
    validate_model_doc,
)
from combat_env import CombatEnv, MAX_STEPS

DEFAULT_CONFIG: Dict[str, Any] = {
    "episodes": 3000,
    "batch_episodes": 16,
    "hidden_size": 32,
    "gamma": 0.97,
    "gae_lambda": 0.95,
    "learning_rate": 0.0015,
    "entropy_coef": 0.01,
    "value_coef": 0.5,
    "ppo_epochs": 4,
    "ppo_clip_eps": 0.2,
    "minibatch_size": 64,
    "grad_clip_norm": 5.0,
    "max_steps": MAX_STEPS,
    "train_seeds": [2001, 2002, 2003, 2004, 2005],
    "conditions": ["A", "B", "C"],
    "training_trace_file": "simulation_lab/marl_phase2/substrate_traces/train_traces.json",
}


class Adam:
    def __init__(self, params: Dict[str, np.ndarray], lr: float, beta1: float = 0.9,
                 beta2: float = 0.999, eps: float = 1e-8):
        self.lr = lr
        self.beta1 = beta1
        self.beta2 = beta2
        self.eps = eps
        self.t = 0
        self.m = {k: np.zeros_like(v, dtype=np.float64) for k, v in params.items()}
        self.v = {k: np.zeros_like(v, dtype=np.float64) for k, v in params.items()}

    def step(self, params: Dict[str, np.ndarray], grads: Dict[str, np.ndarray]) -> None:
        self.t += 1
        total_sq = sum(float(np.sum(g * g)) for g in grads.values())
        norm = math.sqrt(total_sq)
        scale = 1.0
        if norm > 5.0 and norm > 0.0:
            scale = 5.0 / norm
        for k in params:
            g = grads[k] * scale
            self.m[k] = self.beta1 * self.m[k] + (1.0 - self.beta1) * g
            self.v[k] = self.beta2 * self.v[k] + (1.0 - self.beta2) * (g * g)
            mhat = self.m[k] / (1.0 - self.beta1 ** self.t)
            vhat = self.v[k] / (1.0 - self.beta2 ** self.t)
            params[k] -= self.lr * mhat / (np.sqrt(vhat) + self.eps)


def compute_normalization(condition: str, trace_doc: Dict[str, Any]) -> Tuple[np.ndarray, np.ndarray]:
    dim = COMBAT_DIM if condition == "A" else FULL_DIM
    offset = np.zeros(dim, dtype=np.float64)
    scale = np.ones(dim, dtype=np.float64)
    if condition in ("B", "C", "D"):
        # Use train traces ONLY to standardize raw substrate feature scales.
        raw = np.concatenate(
            [np.asarray(t["features30"], dtype=np.float64) for t in trace_doc["traces"]], axis=0)
        mean = raw.mean(axis=0)
        std = raw.std(axis=0)
        if condition == "B" or condition == "D":
            offset[18:48] = mean
            scale[18:48] = np.clip(1.0 / np.maximum(std, 1e-3), 0.0, 50.0)
        # C is trained with substrate already masked to zero; keep zero -> zero.
        # Positions (48,49) and mask bits (50..54) are already bounded; scale 1.
    return offset, scale


def make_model_doc(model: Dict[str, np.ndarray], condition: str, seed: int,
                   episodes: int, offset: np.ndarray, scale: np.ndarray,
                   config_ref: str, extra_metadata: Dict[str, Any] | None = None) -> Dict[str, Any]:
    obs_schema = COMBAT_SCHEMA_ID if condition == "A" else FULL_SCHEMA_ID
    dim = COMBAT_DIM if condition == "A" else FULL_DIM
    doc: Dict[str, Any] = {
        "schema": MODEL_SCHEMA,
        "schema_version": MODEL_SCHEMA_VERSION,
        "model_type": MODEL_TYPE,
        "model_id": f"phase2_{condition}_seed{seed}_mlp_tanh_softmax_v1",
        "model_version": "phase2-v1",
        "observation_schema_id": obs_schema,
        "action_schema_id": ACTION_SCHEMA_ID,
        "observation_dimension": dim,
        "hidden_size": int(model["W1"].shape[0]),
        "numeric_dtype": "float64",
        "normalization": {
            "rule": "x_norm = (x - input_offset) * input_scale, applied before W1 @ x + b1",
            "input_offset": [float(v) for v in offset],
            "input_scale": [float(v) for v in scale],
            "masking_note": (
                "Condition C observations zero substrate slices before inference."
                if condition == "C" else
                "Substrate raw features standardized with training-trace-only statistics; "
                "combat/position/presence features use identity scaling."
            ),
        },
        "input_offset": [float(v) for v in offset],
        "input_scale": [float(v) for v in scale],
        "output_selection": {
            "rule": "softmax(logits) within training; greedy argmax with lowest-index tie-break for evaluation and Java deployment",
            "action_schema_id": ACTION_SCHEMA_ID,
            "action_order": ACTION_NAMES,
        },
        "W1": model["W1"].tolist(),
        "b1": model["b1"].tolist(),
        "W2": model["W2"].tolist(),
        "b2": model["b2"].tolist(),
        "Wv": model["Wv"].tolist(),
        "bv": model["bv"].tolist(),
        "metadata": {
            "condition": condition,
            "training_seed": int(seed),
            "episodes": int(episodes),
            "training_config_ref": config_ref,
            "selection_rule": (
                "Final checkpoint at fixed pre-registered budget (no held-out checkpoint "
                "selection or tuning)."
            ),
            "stage5e_parameters_used": False,
            "utd_substrate_source": "Java Phase2SubstrateBridge (read-only traces)",
            "created_by": "simulation_lab/marl_phase2/scripts/train_policy.py",
        },
    }
    if extra_metadata:
        doc["metadata"].update(extra_metadata)
    validate_model_doc(doc)
    return doc


def choose_scenario(episode_seed: int, n_traces: int, trace_steps: int,
                    max_steps: int) -> Tuple[int, int]:
    rng = np.random.RandomState((episode_seed * 2654435761) & 0x7FFFFFFF)
    trace_idx = int(rng.randint(0, n_traces))
    max_offset = trace_steps - max_steps
    offset = int(rng.randint(0, max_offset + 1)) if max_offset > 0 else 0
    return trace_idx, offset


def ppo_update(params: Dict[str, np.ndarray], optimizer: Adam,
               transitions: List[Dict[str, Any]], rng: np.random.RandomState,
               gamma: float, gae_lambda: float, clip_eps: float, epochs: int,
               minibatch_size: int, entropy_coef: float, value_coef: float,
               offset: np.ndarray, scale: np.ndarray) -> Dict[str, float]:
    n = len(transitions)
    if n == 0:
        return {"policy_loss": 0.0, "value_loss": 0.0, "entropy": 0.0}
    # GAE advantages already stored per transition by rollout; normalize.
    adv = np.asarray([float(t["advantage"]) for t in transitions], dtype=np.float64)
    ret = np.asarray([float(t["return"]) for t in transitions], dtype=np.float64)
    adv_norm = (adv - adv.mean()) / (adv.std() + 1e-8) if n > 1 else adv
    old_logp = np.asarray([float(t["logp"]) for t in transitions], dtype=np.float64)
    actions = np.asarray([int(t["action"]) for t in transitions], dtype=np.int64)
    obs_arr = np.stack([t["obs"] for t in transitions], axis=0)
    # Normalize all observations once in a vectorized form.
    x_all = (obs_arr - offset[None, :]) * scale[None, :]

    total_policy = 0.0
    total_value = 0.0
    total_entropy = 0.0
    updates = 0
    for _ in range(epochs):
        order = rng.permutation(n)
        for start in range(0, n, minibatch_size):
            idx = order[start:start + minibatch_size]
            if idx.size == 0:
                continue
            xb = x_all[idx]
            ab = actions[idx]
            advb = adv_norm[idx]
            retb = ret[idx]
            oldb = old_logp[idx]
            m = float(idx.size)
            z1 = xb @ params["W1"].T + params["b1"][None, :]
            h = np.tanh(z1)
            logits = h @ params["W2"].T + params["b2"][None, :]
            values = h @ params["Wv"] + params["bv"][0]
            # Stable per-row softmax.
            row_max = logits.max(axis=1, keepdims=True)
            exps = np.exp(np.maximum(-60.0, np.minimum(60.0, logits - row_max)))
            probs = exps / exps.sum(axis=1, keepdims=True)
            chosen = probs[np.arange(idx.size), ab]
            logp = np.log(np.maximum(chosen, 1e-12))
            ratio = np.exp(np.clip(logp - oldb, -20.0, 20.0))
            unclipped = ratio * advb
            clipped = np.clip(ratio, 1.0 - clip_eps, 1.0 + clip_eps) * advb
            surrogate = np.minimum(unclipped, clipped)
            # Actor gradient: zero for samples where clipping is active.
            active = np.where(unclipped <= clipped, 1.0, 0.0)
            onehot = np.zeros_like(probs)
            onehot[np.arange(idx.size), ab] = 1.0
            dlogits = (probs - onehot) * (ratio * advb * active)[:, None] / m
            entropy = -np.sum(probs * np.log(np.maximum(probs, 1e-12)), axis=1)
            # -entropy_coef * H gradient
            dlogits += entropy_coef * probs * (
                np.log(np.maximum(probs, 1e-12)) + entropy[:, None]) / m
            grads = {k: np.zeros_like(v, dtype=np.float64) for k, v in params.items()}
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
            optimizer.step(params, grads)
            total_policy += float(-np.mean(surrogate))
            total_value += float(0.5 * np.mean((values - retb) ** 2))
            total_entropy += float(np.mean(entropy))
            updates += 1
    return {
        "policy_loss": total_policy / max(1, updates),
        "value_loss": total_value / max(1, updates),
        "entropy": total_entropy / max(1, updates),
    }

def train(condition: str, seed: int, config: Dict[str, Any], out_dir: Path,
          checkpoint_dir: Path, config_ref: str, quiet: bool = False) -> Dict[str, Any]:
    trace_path = PHASE_ROOT.parents[1] / config["training_trace_file"]
    trace_doc = load_trace_bank(trace_path)
    traces = trace_doc["traces"]
    n_traces = len(traces)
    trace_steps = int(traces[0]["steps"])
    max_steps = int(config["max_steps"])
    offset, scale = compute_normalization(condition, trace_doc)
    dim = COMBAT_DIM if condition == "A" else FULL_DIM
    hidden = int(config["hidden_size"])
    model = init_model(dim, hidden, seed)
    optimizer = Adam(model, float(config["learning_rate"]))
    env = CombatEnv(traces, condition=condition, max_steps=max_steps)
    rng = np.random.RandomState((seed * 48271 + 17) & 0x7FFFFFFF)
    episodes = int(config["episodes"])
    batch_episodes = int(config["batch_episodes"])
    ppo_epochs = int(config.get("ppo_epochs", 4))
    minibatch_size = int(config.get("minibatch_size", 64))
    clip_eps = float(config.get("ppo_clip_eps", 0.2))
    gamma = float(config["gamma"])
    gae_lambda = float(config.get("gae_lambda", 0.95))
    entropy_coef = float(config["entropy_coef"])
    value_coef = float(config["value_coef"])

    episode_logs: List[Dict[str, Any]] = []
    batch_transitions: List[Dict[str, Any]] = []
    start = time.time()
    for ep in range(episodes):
        ep_seed = seed * 100000 + ep
        trace_idx, trace_offset = choose_scenario(ep_seed, n_traces, trace_steps, max_steps)
        obs = env.reset(seed=ep_seed, trace_index=trace_idx, trace_offset=trace_offset)
        transitions: List[Dict[str, Any]] = []
        done = False
        while not done:
            fwd = forward(model, obs, offset, scale)
            probs = np.asarray(softmax(fwd["logits"], 60.0), dtype=np.float64)
            r = float(rng.random_sample())
            cum = 0.0
            action = 6
            for ai, p in enumerate(probs):
                cum += p
                if r < cum:
                    action = ai
                    break
            logp = math.log(max(probs[action], 1e-12))
            next_obs, reward, done, info = env.step(action)
            transitions.append({
                "obs": obs,
                "action": action,
                "reward": float(reward),
                "value": float(fwd["value"]),
                "logp": float(logp),
                "done": done,
            })
            obs = next_obs
        # GAE advantages and lambda-returns within the episode.
        next_values = [transitions[i + 1]["value"] if i + 1 < len(transitions) else 0.0
                       for i in range(len(transitions))]
        adv_next = 0.0
        for i in reversed(range(len(transitions))):
            tr = transitions[i]
            delta = tr["reward"] + gamma * next_values[i] * (0.0 if tr["done"] else 1.0) - tr["value"]
            adv_next = delta + gamma * gae_lambda * (0.0 if tr["done"] else 1.0) * adv_next
            tr["advantage"] = adv_next
            tr["return"] = adv_next + tr["value"]
        batch_transitions.extend(transitions)
        summary = env.episode_summary()
        summary["episode"] = ep
        summary["episode_seed"] = ep_seed
        episode_logs.append(summary)
        if (ep + 1) % batch_episodes == 0 or ep == episodes - 1:
            stats = ppo_update(model, optimizer, batch_transitions, rng, gamma, gae_lambda,
                               clip_eps, ppo_epochs, minibatch_size, entropy_coef,
                               value_coef, offset, scale)
            batch_transitions = []
            if (ep + 1) % 100 == 0 or ep == episodes - 1:
                recent = episode_logs[-100:]
                if not quiet:
                    print(
                        f"[{condition} seed={seed}] ep {ep + 1}/{episodes} "
                        f"mean_ret100={np.mean([e['total_reward'] for e in recent]):.3f} "
                        f"kill100={np.mean([e['target_killed'] for e in recent]):.3f} "
                        f"entropy={stats['entropy']:.3f} elapsed={time.time() - start:.1f}s",
                        flush=True)

    model_doc = make_model_doc(
        model, condition, seed, episodes, offset, scale, config_ref,
        extra_metadata={"training_config": config})
    out_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    model_path = checkpoint_dir / f"{condition}_seed{seed}.model.json"
    model_path.write_text(json.dumps(model_doc, indent=2) + "\n", encoding="utf-8")
    last100 = episode_logs[-100:]
    summary = {
        "condition": condition,
        "seed": seed,
        "episodes": episodes,
        "steps_total": sum(e["steps"] for e in episode_logs),
        "mean_return_last100": float(np.mean([e["total_reward"] for e in last100])),
        "mean_return_all": float(np.mean([e["total_reward"] for e in episode_logs])),
        "kill_rate_last100": float(np.mean([e["target_killed"] for e in last100])),
        "death_rate_last100": float(np.mean([e["skeleton_dead"] for e in last100])),
        "timeout_rate_last100": float(np.mean([e["timed_out"] for e in last100])),
        "model_path": str(model_path),
        "model_sha256": sha256_file(model_path),
    }
    log_doc = {
        "schema": "utd-phase2-training-log-v1",
        "condition": condition,
        "seed": seed,
        "config": config,
        "config_ref": config_ref,
        "summary": summary,
        "episodes": episode_logs,
    }
    log_path = out_dir / f"{condition}_seed{seed}.training.json"
    log_path.write_text(json.dumps(log_doc, separators=(",", ":")) + "\n", encoding="utf-8")
    return summary

def load_config(path: Path | None) -> Tuple[Dict[str, Any], str]:
    if path is None:
        return dict(DEFAULT_CONFIG), "simulation_lab/marl_phase2/configs/training_config.json"
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    merged = dict(DEFAULT_CONFIG)
    merged.update(cfg)
    try:
        ref = str(Path(path).resolve().relative_to(PHASE_ROOT.parents[1]))
    except ValueError:
        ref = str(path)
    return merged, ref


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", choices=["A", "B", "C"], required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--config", type=Path, default=PHASE_ROOT / "configs/training_config.json")
    ap.add_argument("--out-dir", type=Path, default=PHASE_ROOT / "results/train")
    ap.add_argument("--checkpoint-dir", type=Path, default=PHASE_ROOT / "results/checkpoints")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()
    config, config_ref = load_config(args.config)
    summary = train(args.condition, args.seed, config, args.out_dir,
                    args.checkpoint_dir, config_ref, quiet=args.quiet)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
