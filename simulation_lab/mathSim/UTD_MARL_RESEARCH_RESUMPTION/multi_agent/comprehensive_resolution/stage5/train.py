"""Stage 5 receiver training runner (independent PPO per condition/seed)."""
from __future__ import annotations

import json
import os
import random
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import torch

from preflight.common import RESULTS_DIR, sha256_file, write_json
from .constants import (
    CONDITIONS,
    PPO_CONFIG,
    TRAIN_DISTANCE_CYCLE,
    TRAIN_EPISODES_PER_SEED,
    TRAINING_SEEDS,
)
from .env_wrapper import (
    CONDITION_SPECS,
    OBS_DIM_UTD,
    Stage5Episode,
    load_configs,
    load_snapshots_file,
)
from .receiver import ReceiverPolicy, RolloutBuffer

_SNAP_CACHE: Dict[int, Dict[str, Dict[str, np.ndarray]]] = {}


def _snaps(distance: int):
    if distance not in _SNAP_CACHE:
        _SNAP_CACHE[distance] = load_snapshots_file(distance)
    return _SNAP_CACHE[distance]


def _schedule(training_seed: int, config_ids: List[str]) -> List[Tuple[str, int]]:
    rng = np.random.RandomState(int(training_seed) + 17)
    out: List[Tuple[str, int]] = []
    for dist in TRAIN_DISTANCE_CYCLE:
        cids = list(config_ids)
        rng.shuffle(cids)
        for cid in cids:
            out.append((cid, int(dist)))
    return out


def train_run(job: Tuple[str, int, int], episodes_override: int = None,
              out_root: Path = None) -> Dict[str, Any]:
    condition, seed_index, training_seed = job
    base_results = Path(out_root) if out_root is not None else RESULTS_DIR
    n_episodes = int(episodes_override) if episodes_override is not None else int(
        TRAIN_EPISODES_PER_SEED)
    t_start = time.time()
    torch.set_num_threads(1)
    random.seed(int(training_seed))
    np.random.seed(int(training_seed))
    torch.manual_seed(int(training_seed))

    configs = load_configs()
    config_ids = sorted(configs)
    spec = CONDITION_SPECS[condition]
    obs_dim = OBS_DIM_UTD * int(spec["H"])
    policy = ReceiverPolicy(
        obs_dim=obs_dim,
        seed=int(training_seed),
        hidden_dim=int(PPO_CONFIG["hidden_dim"]),
        n_actions=int(PPO_CONFIG["n_actions"]),
        lr=float(PPO_CONFIG["lr"]),
        gamma=float(PPO_CONFIG["gamma"]),
        lam=float(PPO_CONFIG["lam"]),
        clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
        entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
        value_coeff=float(PPO_CONFIG["value_coeff"]),
        grad_clip=float(PPO_CONFIG["grad_clip"]),
    )
    schedule = _schedule(int(training_seed), config_ids)[:n_episodes]
    episode_records: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for ep_idx, (cid, dist) in enumerate(schedule):
        try:
            ep_rng = np.random.RandomState(int(training_seed) * 100 + ep_idx + 1000)
            ep = Stage5Episode(configs[cid], dist, condition,
                               _snaps(dist)[cid], ep_rng)
            buffer = RolloutBuffer(
                observation_dim=obs_dim, n_actions=int(PPO_CONFIG["n_actions"]),
                buffer_size=800, gamma=float(PPO_CONFIG["gamma"]),
                lam=float(PPO_CONFIG["lam"]),
                estimator=str(PPO_CONFIG["advantage_estimator"]),
            )
            raw_obs_list = []
            ep_metrics = {
                "total_reward": 0.0, "survival_reward": 0.0, "harvest_reward": 0.0,
                "recovery_reward": 0.0, "degradation_reward": 0.0,
                "harvest_steps": 0, "at_target_steps": 0, "eligible_steps": 0,
                "harvest_at_target_reward": 0.0, "harvest_away_reward": 0.0,
                "discovered": False, "first_discovery_step": None,
            }
            action_counts = {int(a): 0 for a in range(6)}
            for step_idx in range(800):
                obs_raw = ep.observe()
                obs_norm = policy.normalizer.normalize(obs_raw)
                action, log_prob, value = policy.act(obs_raw, deterministic=False)
                buffer.add(obs_norm, int(action), float(log_prob), 0.0, float(value),
                           done=False, truncated=False, agent_id=1, episode_id=ep_idx)
                reward, info = ep.step(int(action))
                buffer.rewards[buffer.pos - 1] = float(reward)
                if step_idx == 799:
                    buffer.dones[buffer.pos - 1] = 1.0
                raw_obs_list.append(obs_raw)
                rec = info["record"]
                ep_metrics["total_reward"] += float(rec["total"])
                ep_metrics["survival_reward"] += float(rec["survival"])
                ep_metrics["harvest_reward"] += float(rec["harvest"])
                ep_metrics["recovery_reward"] += float(rec["recovery"])
                ep_metrics["degradation_reward"] += float(rec["degradation"])
                if int(action) == 0:  # HARVEST
                    ep_metrics["harvest_steps"] += 1
                    if info["at_target"]:
                        ep_metrics["harvest_at_target_reward"] += float(rec["harvest"])
                    else:
                        ep_metrics["harvest_away_reward"] += float(rec["harvest"])
                if info["at_target"]:
                    ep_metrics["at_target_steps"] += 1
                    if info["target_usable"] and not ep_metrics["discovered"]:
                        ep_metrics["discovered"] = True
                        ep_metrics["first_discovery_step"] = step_idx + 1
                if info["target_usable"]:
                    ep_metrics["eligible_steps"] += 1
                action_counts[int(action)] = action_counts.get(int(action), 0) + 1

            policy.normalizer.update(np.asarray(raw_obs_list, dtype=np.float32))
            update_info = policy.update(
                buffer, epochs=int(PPO_CONFIG["epochs"]),
                mini_batch_size=int(PPO_CONFIG["mini_batch_size"]),
            )
            policy.agent.total_steps += 800
            episode_records.append({
                "episode_index": ep_idx,
                "config_id": cid,
                "distance": int(dist),
                "metrics": ep_metrics,
                "action_counts": action_counts,
                "harvest_frequency": ep_metrics["harvest_steps"] / 800.0,
                "update": update_info,
            })
        except Exception as exc:  # preserve failures; never silently drop
            errors.append({
                "episode_index": ep_idx, "config_id": cid, "distance": int(dist),
                "error": f"{type(exc).__name__}: {exc}",
            })

    n_done = len(episode_records)
    def _mean(key: str) -> float:
        if not episode_records:
            return 0.0
        return float(np.mean([r["metrics"][key] for r in episode_records]))

    summary = {
        "condition": condition,
        "seed_index": int(seed_index),
        "training_seed": int(training_seed),
        "episodes_planned": int(n_episodes),
        "episodes_completed": int(n_done),
        "errors": errors,
        "mean_episode_total_reward": _mean("total_reward"),
        "mean_episode_harvest_reward": _mean("harvest_reward"),
        "mean_episode_recovery_reward": _mean("recovery_reward"),
        "mean_episode_degradation_reward": _mean("degradation_reward"),
        "mean_episode_harvest_steps": _mean("harvest_steps"),
        "mean_episode_at_target_steps": _mean("at_target_steps"),
        "mean_episode_discovery_rate": _mean("discovered"),
        "obs_dim": obs_dim,
        "H": int(spec["H"]),
        "substrate": spec["substrate"],
        "shuffle_history": bool(spec["shuffle_history"]),
        "training_wall_seconds": float(time.time() - t_start),
        "complete": bool(n_done == n_episodes and not errors),
    }
    ckpt_path = base_results / "stage5_checkpoints" / condition / f"seed{training_seed}.pt"
    policy.save_checkpoint(ckpt_path, metadata={
        "condition": condition,
        "seed_index": int(seed_index),
        "training_seed": int(training_seed),
        "episodes_completed": int(n_done),
        "obs_dim": obs_dim,
        "H": int(spec["H"]),
        "substrate": spec["substrate"],
        "shuffle_history": bool(spec["shuffle_history"]),
        "train_episodes_per_seed": int(n_episodes),
        "ppo_config": PPO_CONFIG,
    })
    def _rel(p: Path) -> str:
        try:
            return str(p.relative_to(RESULTS_DIR.parent))
        except ValueError:
            return str(p)
    record = {
        "artifact": "STAGE5_TRAINING_RECORD",
        "version": "1.0",
        "condition": condition,
        "seed_index": int(seed_index),
        "training_seed": int(training_seed),
        "summary": summary,
        "episodes": episode_records,
        "errors": errors,
        "checkpoint": _rel(ckpt_path),
        "checkpoint_sha256": sha256_file(ckpt_path),
    }
    rec_path = base_results / "stage5_training" / "records" / condition / f"seed{training_seed}.json"
    write_json(rec_path, record)
    summary["checkpoint"] = record["checkpoint"]
    summary["checkpoint_sha256"] = record["checkpoint_sha256"]
    summary["record_path"] = _rel(rec_path)
    return summary


def jobs_for_all() -> List[Tuple[str, int, int]]:
    jobs = []
    for cond in CONDITIONS:
        for idx, seed in enumerate(TRAINING_SEEDS):
            jobs.append((cond, idx, seed))
    return jobs
