"""Versioned corrective-pilot training runner (small controlled pilots)."""
from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import torch

from preflight.common import RESULTS_DIR, sha256_file, write_json
from stage5.env_wrapper import load_configs, load_snapshots_file
from .config import (
    CONDITIONS, PPO_CONFIG, PILOT_ROOT, TRAIN_DISTANCE_CYCLE, TRAIN_CONFIG_IDS,
    validation_configs_from_train,
)
from .env_v2 import PilotEpisode, load_validation_snapshots
from .receiver_v2 import PilotReceiverPolicy, RolloutBuffer

_SNAP_CACHE: Dict[Tuple[str, int], Dict[str, Dict[str, np.ndarray]]] = {}


def get_snapshots(kind: str, distance: int):
    key = (kind, int(distance))
    if key not in _SNAP_CACHE:
        if kind == "train":
            _SNAP_CACHE[key] = load_snapshots_file(distance)
        elif kind == "validation":
            _SNAP_CACHE[key] = load_validation_snapshots(distance)
        else:
            raise ValueError(kind)
    return _SNAP_CACHE[key]


def get_configs(kind: str) -> Dict[str, Dict[str, Any]]:
    base = load_configs()
    if kind == "train":
        return base
    if kind == "validation":
        return validation_configs_from_train(base)
    raise ValueError(kind)


def schedule_for_seed(seed: int, config_ids: List[str], episodes: int = 24) -> List[Tuple[str, int]]:
    rng = np.random.RandomState(int(seed) + 17)
    out = []
    while len(out) < int(episodes):
        for dist in TRAIN_DISTANCE_CYCLE:
            cids = list(config_ids)
            rng.shuffle(cids)
            for cid in cids:
                out.append((cid, int(dist)))
    return out[:int(episodes)]


def train_run(condition: str, training_seed: int, episodes: int = 24,
              reward_mode: str = "target_harvest_only", out_root: Path = None,
              train_kind: str = "train") -> Dict[str, Any]:
    if condition not in CONDITIONS:
        raise ValueError(condition)
    spec = CONDITIONS[condition]
    base_results = Path(out_root) if out_root is not None else PILOT_ROOT
    t_start = time.time()
    torch.set_num_threads(1)
    random.seed(int(training_seed)); np.random.seed(int(training_seed))
    torch.manual_seed(int(training_seed))
    configs = get_configs(train_kind)
    config_ids = sorted(configs)
    policy = PilotReceiverPolicy(
        obs_dim=32 * int(spec["H"]), seed=int(training_seed),
        channel=spec["channel"], preprocessing=spec["preprocessing"],
        hidden_dim=int(PPO_CONFIG["hidden_dim"]), n_actions=int(PPO_CONFIG["n_actions"]),
        lr=float(PPO_CONFIG["lr"]), gamma=float(PPO_CONFIG["gamma"]),
        lam=float(PPO_CONFIG["lam"]), clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
        entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
        value_coeff=float(PPO_CONFIG["value_coeff"]),
        grad_clip=float(PPO_CONFIG["grad_clip"]),
    )
    sched = schedule_for_seed(int(training_seed), config_ids, episodes=int(episodes))
    episode_records: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    for ep_idx, (cid, dist) in enumerate(sched):
        try:
            ep_rng = np.random.RandomState(int(training_seed) * 100 + ep_idx + 5000)
            ep = PilotEpisode(configs[cid], dist, condition,
                              get_snapshots(train_kind, dist)[cid], ep_rng,
                              reward_mode=reward_mode)
            buffer = RolloutBuffer(observation_dim=policy.obs_dim,
                                   n_actions=int(PPO_CONFIG["n_actions"]),
                                   buffer_size=800, gamma=float(PPO_CONFIG["gamma"]),
                                   lam=float(PPO_CONFIG["lam"]),
                                   estimator=str(PPO_CONFIG["advantage_estimator"]))
            raw_obs_list = []
            target = np.array(configs[cid]["target"], dtype=int)
            start = np.array(configs[cid][f"start_distance_{dist}"], dtype=int)
            prev_pos = start.copy()
            metrics = {
                "reward_objective": 0.0, "reward_original": 0.0,
                "harvest_credited": 0.0, "harvest_original": 0.0,
                "shaping_reward": 0.0,
                "recovery_reward": 0.0, "survival_reward": 0.0,
                "degradation_reward": 0.0, "harvest_steps": 0,
                "at_target_steps": 0, "harvest_at_target_steps": 0,
                "harvest_at_target_reward": 0.0, "eligible_steps": 0,
                "discovered": False, "first_discovery_step": None,
                "moves_effective": 0, "moves_toward": 0, "moves_away": 0,
            }
            action_counts = {int(a): 0 for a in range(6)}
            for step_idx in range(800):
                obs_raw = ep.observe()
                obs_in = policy.preprocess(obs_raw)
                action, log_prob, value = policy.act(obs_raw, deterministic=False)
                buffer.add(obs_in, int(action), float(log_prob), 0.0, float(value),
                           done=False, truncated=False, agent_id=1, episode_id=ep_idx)
                reward, info = ep.step(int(action))
                buffer.rewards[buffer.pos - 1] = float(reward)
                if step_idx == 799:
                    buffer.dones[buffer.pos - 1] = 1.0
                raw_obs_list.append(obs_raw)
                rec = info["record"]
                metrics["reward_objective"] += float(reward)
                metrics["reward_original"] += float(info["reward_original"])
                metrics["harvest_credited"] += float(info["harvest_credited"])
                metrics["harvest_original"] += float(info["harvest_original"])
                metrics["shaping_reward"] += float(info.get("shaping_reward", 0.0))
                metrics["recovery_reward"] += float(rec["recovery"])
                metrics["survival_reward"] += float(rec["survival"])
                metrics["degradation_reward"] += float(rec["degradation"])
                post = np.array(info["post_pos_r"], dtype=int)
                dprev = int(abs(prev_pos[0] - target[0]) + abs(prev_pos[1] - target[1]))
                dpost = int(abs(post[0] - target[0]) + abs(post[1] - target[1]))
                if not np.array_equal(post, prev_pos):
                    metrics["moves_effective"] += 1
                    if dpost < dprev: metrics["moves_toward"] += 1
                    elif dpost > dprev: metrics["moves_away"] += 1
                prev_pos = post
                if int(action) == 0:
                    metrics["harvest_steps"] += 1
                    if info["at_target"]:
                        metrics["harvest_at_target_steps"] += 1
                        metrics["harvest_at_target_reward"] += float(info["harvest_credited"])
                if info["at_target"]:
                    metrics["at_target_steps"] += 1
                    if info["target_usable"] and not metrics["discovered"]:
                        metrics["discovered"] = True
                        metrics["first_discovery_step"] = step_idx + 1
                if info["target_usable"]:
                    metrics["eligible_steps"] += 1
                action_counts[int(action)] += 1
            if policy.preprocessing == "orig_norm":
                policy.normalizer.update(np.asarray(raw_obs_list, dtype=np.float32))
            update_info = policy.update(buffer, epochs=int(PPO_CONFIG["epochs"]),
                                        mini_batch_size=int(PPO_CONFIG["mini_batch_size"]))
            policy.agent.total_steps += 800
            episode_records.append({
                "episode_index": ep_idx, "config_id": cid, "distance": int(dist),
                "metrics": metrics, "action_counts": action_counts,
                "update": update_info,
            })
        except Exception as exc:
            errors.append({"episode_index": ep_idx, "config_id": cid,
                           "distance": int(dist), "error": f"{type(exc).__name__}: {exc}"})
    n_done = len(episode_records)
    def _mean(key):
        return float(np.mean([r["metrics"][key] for r in episode_records])) if episode_records else 0.0
    summary = {
        "condition": condition, "training_seed": int(training_seed),
        "episodes_planned": int(episodes), "episodes_completed": int(n_done),
        "errors": errors, "reward_mode": reward_mode, "train_kind": train_kind,
        "mean_episode_reward_objective": _mean("reward_objective"),
        "mean_episode_reward_original": _mean("reward_original"),
        "mean_episode_harvest_credited": _mean("harvest_credited"),
        "mean_episode_harvest_original": _mean("harvest_original"),
        "mean_episode_shaping_reward": _mean("shaping_reward"),
        "mean_episode_recovery_reward": _mean("recovery_reward"),
        "mean_episode_at_target_steps": _mean("at_target_steps"),
        "mean_episode_discovery_rate": _mean("discovered"),
        "mean_episode_moves_toward": _mean("moves_toward"),
        "mean_episode_moves_away": _mean("moves_away"),
        "obs_dim": policy.obs_dim, "channel": spec["channel"],
        "preprocessing": spec["preprocessing"],
        "training_wall_seconds": float(time.time() - t_start),
        "complete": bool(n_done == int(episodes) and not errors),
    }
    tag = f"{condition}"
    ckpt_path = base_results / "checkpoints" / tag / f"seed{training_seed}.pt"
    policy.save_checkpoint(ckpt_path, metadata={
        "pilot_version": "stage5_pilot_v2.1", "condition": condition,
        "training_seed": int(training_seed), "reward_mode": reward_mode,
        "channel": spec["channel"], "preprocessing": spec["preprocessing"],
        "episodes_completed": int(n_done), "train_kind": train_kind,
        "ppo_config": PPO_CONFIG,
    })
    record = {
        "artifact": "STAGE5_PILOT_V2_TRAINING_RECORD", "version": "2.1",
        "condition": condition, "training_seed": int(training_seed),
        "reward_mode": reward_mode, "summary": summary,
        "episodes": episode_records, "errors": errors,
        "checkpoint": str(ckpt_path), "checkpoint_sha256": sha256_file(ckpt_path),
    }
    rec_path = base_results / "training_records" / tag / f"seed{training_seed}.json"
    write_json(rec_path, record)
    summary["checkpoint"] = str(ckpt_path)
    summary["checkpoint_sha256"] = record["checkpoint_sha256"]
    summary["record_path"] = str(rec_path)
    return summary
