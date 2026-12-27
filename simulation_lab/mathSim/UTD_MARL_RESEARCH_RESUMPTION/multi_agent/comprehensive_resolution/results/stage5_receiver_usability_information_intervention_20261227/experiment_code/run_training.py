"""Matched training runner for A/B/C/D usability-information intervention."""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import argparse
import json
import multiprocessing as mp
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[1]
for _p in (str(WORK), str(OUT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from preflight.common import init_production_backend  # noqa: E402
from stage5.env_wrapper import load_configs, load_snapshots_file  # noqa: E402
from stage5_pilot_v2.config import validation_configs_from_train  # noqa: E402
from stage5_pilot_v2.env_v2 import load_validation_snapshots  # noqa: E402
from stage5_pilot_v2.train_v2 import schedule_for_seed  # noqa: E402
from stage5_pilot_v2.receiver_v2 import RolloutBuffer  # noqa: E402
from experiment_code.common import (  # noqa: E402
    CONDITIONS, CONDITION_ORDER, EXPERIMENT_SEEDS, HORIZON, PPO_CONFIG,
    REWARD_MODE, TRAIN_EPISODES_PER_SEED, TRAIN_CONFIG_IDS,
    load_c_marginal, sha256_file, write_json,
)
from experiment_code.usability_env import UsabilityInformationEpisode  # noqa: E402
from experiment_code.usability_receiver import UsabilityReceiverPolicy  # noqa: E402
from experiment_code.accounting import account_trace  # noqa: E402

_SNAP_CACHE: Dict[Tuple[str, int], Dict[str, Dict[str, np.ndarray]]] = {}


def get_snapshots(kind: str, distance: int) -> Dict[str, Dict[str, np.ndarray]]:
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


def _seed_everything(seed: int) -> None:
    random.seed(int(seed))
    np.random.seed(int(seed))
    torch.manual_seed(int(seed))


def make_policy(condition_key: str, seed: int) -> UsabilityReceiverPolicy:
    spec = CONDITIONS[condition_key]
    return UsabilityReceiverPolicy(
        obs_dim=int(spec["obs_dim"]), seed=int(seed),
        channel=str(spec["channel"]), preprocessing=str(spec["preprocessing"]),
        hidden_dim=int(PPO_CONFIG["hidden_dim"]), n_actions=int(PPO_CONFIG["n_actions"]),
        lr=float(PPO_CONFIG["lr"]), gamma=float(PPO_CONFIG["gamma"]),
        lam=float(PPO_CONFIG["lam"]), clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
        entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
        value_coeff=float(PPO_CONFIG["value_coeff"]),
        grad_clip=float(PPO_CONFIG["grad_clip"]),
    )


def train_run(condition_key: str, training_seed: int,
              episodes: int = TRAIN_EPISODES_PER_SEED) -> Dict[str, Any]:
    if condition_key not in CONDITIONS:
        raise ValueError(condition_key)
    spec = CONDITIONS[condition_key]
    training_seed = int(training_seed)
    t0 = time.time()
    torch.set_num_threads(1)
    _seed_everything(training_seed)
    configs = get_configs("train")
    config_ids = sorted(configs)
    policy = make_policy(condition_key, training_seed)
    c_rate = float(load_c_marginal()["p_train_environment_only"]) \
        if condition_key == "C_SHUFFLED_USABILITY_CONTROL" else None
    schedule = schedule_for_seed(training_seed, config_ids, episodes=int(episodes))
    if len(schedule) != int(episodes):
        raise RuntimeError(f"schedule length {len(schedule)} != {episodes}")

    seed_root = OUT / "raw_results" / condition_key / f"seed{training_seed}"
    raw_dir = seed_root / "training_episodes"
    raw_dir.mkdir(parents=True, exist_ok=True)
    episode_records: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for ep_idx, (cid, dist) in enumerate(schedule):
        try:
            ep_rng = np.random.RandomState(training_seed * 100 + ep_idx + 5000)
            ep = UsabilityInformationEpisode(
                condition_key, configs[cid], int(dist),
                get_snapshots("train", int(dist))[cid], ep_rng,
                reward_mode=REWARD_MODE, split="train",
                training_seed=training_seed, c_marginal_rate=c_rate,
            )
            buffer = RolloutBuffer(
                observation_dim=policy.obs_dim,
                n_actions=int(PPO_CONFIG["n_actions"]),
                buffer_size=HORIZON, gamma=float(PPO_CONFIG["gamma"]),
                lam=float(PPO_CONFIG["lam"]),
                estimator=str(PPO_CONFIG["advantage_estimator"]),
            )
            obs_dim = int(policy.obs_dim)
            obs_trace = np.zeros((HORIZON, obs_dim), dtype=np.float32)
            act_trace = np.zeros(HORIZON, dtype=np.int8)
            pre_pos = np.zeros((HORIZON, 2), dtype=np.int16)
            post_pos = np.zeros((HORIZON, 2), dtype=np.int16)
            rew_obj = np.zeros(HORIZON, dtype=np.float32)
            rew_orig = np.zeros(HORIZON, dtype=np.float32)
            harv_cred = np.zeros(HORIZON, dtype=np.float32)
            harv_orig = np.zeros(HORIZON, dtype=np.float32)
            rec_rew = np.zeros(HORIZON, dtype=np.float32)
            surv_rew = np.zeros(HORIZON, dtype=np.float32)
            degr_rew = np.zeros(HORIZON, dtype=np.float32)
            shape_rew = np.zeros(HORIZON, dtype=np.float32)
            pre_tu = np.zeros(HORIZON, dtype=bool)
            post_tu = np.zeros(HORIZON, dtype=bool)
            pre_A = np.zeros(HORIZON, dtype=np.float32)
            pre_M = np.zeros(HORIZON, dtype=np.float32)
            post_A = np.zeros(HORIZON, dtype=np.float32)
            post_M = np.zeros(HORIZON, dtype=np.float32)
            feature_trace = np.zeros(HORIZON, dtype=np.float32)
            action_counts = {int(a): 0 for a in range(6)}

            for step_idx in range(HORIZON):
                obs_raw = ep.observe()
                obs_in = policy.preprocess(obs_raw)
                action, log_prob, value = policy.act(obs_raw, deterministic=False)
                buffer.add(obs_in, int(action), float(log_prob), 0.0, float(value),
                           done=False, truncated=False, agent_id=1, episode_id=ep_idx)
                reward, info = ep.step(int(action))
                buffer.rewards[buffer.pos - 1] = float(reward)
                if step_idx == HORIZON - 1:
                    buffer.dones[buffer.pos - 1] = 1.0
                rec = info["record"]
                obs_trace[step_idx] = obs_raw
                act_trace[step_idx] = int(action)
                pre_pos[step_idx] = info["pre_pos_r"]
                post_pos[step_idx] = info["post_pos_r"]
                rew_obj[step_idx] = float(reward)
                rew_orig[step_idx] = float(info["reward_original"])
                harv_cred[step_idx] = float(info["harvest_credited"])
                harv_orig[step_idx] = float(info["harvest_original"])
                rec_rew[step_idx] = float(rec["recovery"])
                surv_rew[step_idx] = float(rec["survival"])
                degr_rew[step_idx] = float(rec["degradation"])
                shape_rew[step_idx] = float(info.get("shaping_reward", 0.0))
                pre_tu[step_idx] = bool(info["pre_target_usable"])
                post_tu[step_idx] = bool(info["post_target_usable"])
                pre_A[step_idx] = float(info["target_pre"][0])
                pre_M[step_idx] = float(info["target_pre"][1])
                post_A[step_idx] = float(info["target_post"][0])
                post_M[step_idx] = float(info["target_post"][1])
                feature_trace[step_idx] = float(info["obs_usability_feature"])
                action_counts[int(action)] = action_counts.get(int(action), 0) + 1

            update_info = policy.update(
                buffer, epochs=int(PPO_CONFIG["epochs"]),
                mini_batch_size=int(PPO_CONFIG["mini_batch_size"]),
            )
            policy.agent.total_steps += HORIZON
            assertions = account_trace(
                target=configs[cid]["target"], pre_positions=pre_pos,
                post_positions=post_pos, actions=act_trace,
                pre_target_usable=pre_tu, post_target_usable=post_tu,
                pre_target_A=pre_A, pre_target_M=pre_M,
                post_target_A=post_A, post_target_M=post_M,
                harvest_original=harv_orig, harvest_credited=harv_cred,
                reward_objective=rew_obj, reward_original=rew_orig,
                recovery_reward=rec_rew, survival_reward=surv_rew,
                degradation_reward=degr_rew, shaping_reward=shape_rew,
            )
            raw_file = raw_dir / f"ep{ep_idx:02d}_{cid}_d{dist}.npz"
            np.savez_compressed(
                raw_file,
                obs_input=obs_trace, actions=act_trace,
                receiver_positions_pre=pre_pos, receiver_positions_post=post_pos,
                reward_objective=rew_obj, reward_original=rew_orig,
                harvest_credited=harv_cred, harvest_original=harv_orig,
                reward_recovery=rec_rew, reward_survival=surv_rew,
                reward_degradation=degr_rew, shaping_reward=shape_rew,
                pre_target_usable=pre_tu, post_target_usable=post_tu,
                target_usable=post_tu,
                target_pre_A=pre_A, target_pre_M=pre_M,
                target_post_A=post_A, target_post_M=post_M,
                obs_usability_feature=feature_trace,
                harvest_selected=(act_trace == 0),
                harvest_at_usable_target_pre=(act_trace == 0) & (pre_pos[:, 0] == int(configs[cid]["target"][0]))
                    & (pre_pos[:, 1] == int(configs[cid]["target"][1])) & pre_tu,
            )
            episode_records.append({
                "episode_index": ep_idx, "config_id": cid, "distance": int(dist),
                "accounting": assertions, "action_counts": action_counts,
                "raw_file": str(raw_file.relative_to(OUT)),
                "raw_file_sha256": sha256_file(raw_file),
                "update": update_info,
            })
        except Exception as exc:
            errors.append({
                "episode_index": ep_idx, "config_id": cid, "distance": int(dist),
                "error": f"{type(exc).__name__}: {exc}",
            })

    n_done = len(episode_records)

    def _metric_mean(section: str, key: str) -> float:
        vals = [r["accounting"][section][key] for r in episode_records]
        return float(np.mean(vals)) if vals else 0.0

    summary = {
        "condition": condition_key, "condition_spec": spec,
        "training_seed": training_seed,
        "episodes_planned": int(episodes), "episodes_completed": int(n_done),
        "errors": errors, "reward_mode": REWARD_MODE,
        "train_schedule": [{"config_id": c, "distance": int(d)} for c, d in schedule],
        "mean_episode_reward_objective": _metric_mean("rewards", "reward_objective_total"),
        "mean_episode_reward_original": _metric_mean("rewards", "reward_original_total"),
        "mean_episode_harvest_credited": _metric_mean("rewards", "total_harvest_credited"),
        "mean_episode_harvest_original": _metric_mean("rewards", "total_harvest_original"),
        "mean_episode_at_target_steps": _metric_mean("counts", "occupancy_post_steps"),
        "mean_episode_discovery_rate": _metric_mean("counts", "discovered_post_episode"),
        "mean_episode_harvest_at_usable_target_pre_reward": _metric_mean(
            "rewards", "harvest_at_usable_target_pre_credited_reward"),
        "mean_episode_harvest_at_usable_target_pre_steps": _metric_mean(
            "counts", "harvest_at_usable_target_pre_steps"),
        "obs_dim": int(policy.obs_dim), "channel": spec["channel"],
        "preprocessing": spec["preprocessing"],
        "c_marginal_rate": c_rate,
        "training_wall_seconds": float(time.time() - t0),
        "complete": bool(n_done == int(episodes) and not errors),
    }
    ckpt_path = OUT / "checkpoints" / condition_key / f"seed{training_seed}.pt"
    policy.save_checkpoint(ckpt_path, metadata={
        "experiment_id": "stage5_receiver_usability_information_intervention_20261227",
        "experiment_version": "1.0",
        "condition": condition_key,
        "condition_spec": spec,
        "training_seed": training_seed,
        "reward_mode": REWARD_MODE,
        "channel": spec["channel"],
        "preprocessing": spec["preprocessing"],
        "episodes_completed": int(n_done),
        "ppo_config": PPO_CONFIG,
        "c_marginal_rate": c_rate,
    })
    record = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_TRAINING_RECORD",
        "version": "1.0", "condition": condition_key,
        "condition_spec": spec, "training_seed": training_seed,
        "reward_mode": REWARD_MODE, "summary": summary,
        "episodes": episode_records, "errors": errors,
        "train_schedule": summary["train_schedule"],
        "checkpoint": str(ckpt_path.relative_to(OUT)),
        "checkpoint_sha256": sha256_file(ckpt_path),
    }
    rec_path = seed_root / "training_record.json"
    write_json(rec_path, record)
    summary["checkpoint"] = record["checkpoint"]
    summary["checkpoint_sha256"] = record["checkpoint_sha256"]
    summary["record_path"] = str(rec_path.relative_to(OUT))
    return summary


def _init_worker() -> None:
    init_production_backend()
    torch.set_num_threads(1)


def _train_job(job: Tuple[str, int]) -> Dict[str, Any]:
    condition_key, seed = job
    return train_run(condition_key, int(seed))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conditions", default=",".join(CONDITION_ORDER))
    ap.add_argument("--seeds", default=",".join(str(s) for s in EXPERIMENT_SEEDS))
    ap.add_argument("--episodes", type=int, default=TRAIN_EPISODES_PER_SEED)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    jobs = [(c, s) for c in conditions for s in seeds]
    t0 = time.time()
    print(f"Training jobs={len(jobs)} workers={args.workers} episodes={args.episodes}", flush=True)
    summaries: List[Dict[str, Any]] = []
    if args.workers <= 1:
        _init_worker()
        for job in jobs:
            s = _train_job(job)
            summaries.append(s)
            print(f"done {len(summaries)}/{len(jobs)} {s['condition']} seed{s['training_seed']} "
                  f"complete={s['complete']} eps={s['episodes_completed']} wall={s['training_wall_seconds']:.1f}s",
                  flush=True)
    else:
        ctx = mp.get_context("spawn")
        with ctx.Pool(processes=int(args.workers), initializer=_init_worker) as pool:
            for s in pool.imap_unordered(_train_job, jobs):
                summaries.append(s)
                print(f"done {len(summaries)}/{len(jobs)} {s['condition']} seed{s['training_seed']} "
                      f"complete={s['complete']} eps={s['episodes_completed']} wall={s['training_wall_seconds']:.1f}s "
                      f"elapsed={time.time()-t0:.1f}s", flush=True)
    order = {c: i for i, c in enumerate(conditions)}
    summaries.sort(key=lambda s: (order.get(s["condition"], 999), s["training_seed"]))
    out = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_TRAINING_SUMMARY",
        "version": "1.0", "conditions": conditions, "seeds": seeds,
        "train_episodes_per_seed": int(args.episodes),
        "distance_cycle": [6, 3, 6], "ppo_config": PPO_CONFIG,
        "runs": summaries,
        "complete_runs": int(sum(1 for s in summaries if s["complete"])),
        "total_runs": len(jobs),
        "wall_seconds": float(time.time() - t0),
    }
    write_json(OUT / "raw_results" / "training_summary.json", out)
    print(f"Wrote training summary in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
