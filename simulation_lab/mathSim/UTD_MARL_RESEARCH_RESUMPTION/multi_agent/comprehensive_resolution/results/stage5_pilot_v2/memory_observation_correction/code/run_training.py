"""Matched training runner: CONTROL_ORIGINAL vs INTERVENTION_CORRECTED_MEMORY.

The control arm uses the unmodified original Stage 5 Stage5Episode and
ReceiverPolicy (A_H1, original reward, original RunningNormalizer).  The
intervention arm uses CorrectedMemoryEpisode and CorrectedMemoryReceiverPolicy
with the selected stable signed log1p float64->float32 memory representation.
All PPO hyperparameters, action space, seeds, episode schedules, reward,
horizon and snapshot protocol are identical between arms.
"""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import hashlib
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
WORK = OUT.parents[2]
for p in (str(WORK), str(OUT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from stage5.constants import PPO_CONFIG, TRAIN_EPISODES_PER_SEED, TRAIN_DISTANCE_CYCLE  # noqa: E402
from stage5.env_wrapper import Stage5Episode, load_configs, load_snapshots_file  # noqa: E402
from stage5.receiver import ReceiverPolicy, RolloutBuffer  # noqa: E402
from code.common import (  # noqa: E402
    EXPERIMENT_SEEDS, FRAME_DIM, PRIMARY_REPRESENTATION,
)
from code.corrected_env import CorrectedMemoryEpisode  # noqa: E402
from code.corrected_receiver import CorrectedMemoryReceiverPolicy  # noqa: E402

ARMS = ["CONTROL_ORIGINAL", "INTERVENTION_CORRECTED_MEMORY"]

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


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _init_worker():
    from preflight.common import init_production_backend
    init_production_backend()
    torch.set_num_threads(1)


def train_run(job: Tuple[str, int]) -> Dict[str, Any]:
    arm, training_seed = job
    training_seed = int(training_seed)
    t_start = time.time()
    torch.set_num_threads(1)
    random.seed(training_seed)
    np.random.seed(training_seed)
    torch.manual_seed(training_seed)

    configs = load_configs()
    config_ids = sorted(configs)
    obs_dim = FRAME_DIM
    if arm == "CONTROL_ORIGINAL":
        policy = ReceiverPolicy(
            obs_dim=obs_dim, seed=training_seed,
            hidden_dim=int(PPO_CONFIG["hidden_dim"]),
            n_actions=int(PPO_CONFIG["n_actions"]),
            lr=float(PPO_CONFIG["lr"]), gamma=float(PPO_CONFIG["gamma"]),
            lam=float(PPO_CONFIG["lam"]), clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
            entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
            value_coeff=float(PPO_CONFIG["value_coeff"]),
            grad_clip=float(PPO_CONFIG["grad_clip"]),
        )
        representation = "original_running_normalizer"
    elif arm == "INTERVENTION_CORRECTED_MEMORY":
        policy = CorrectedMemoryReceiverPolicy(
            obs_dim=obs_dim, seed=training_seed,
            representation=PRIMARY_REPRESENTATION,
            hidden_dim=int(PPO_CONFIG["hidden_dim"]),
            n_actions=int(PPO_CONFIG["n_actions"]),
            lr=float(PPO_CONFIG["lr"]), gamma=float(PPO_CONFIG["gamma"]),
            lam=float(PPO_CONFIG["lam"]), clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
            entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
            value_coeff=float(PPO_CONFIG["value_coeff"]),
            grad_clip=float(PPO_CONFIG["grad_clip"]),
        )
        representation = PRIMARY_REPRESENTATION
    else:
        raise ValueError(arm)

    schedule = _schedule(training_seed, config_ids)
    if len(schedule) != int(TRAIN_EPISODES_PER_SEED):
        raise RuntimeError(f"schedule length {len(schedule)} != {TRAIN_EPISODES_PER_SEED}")

    raw_dir = OUT / "raw" / "training_raw" / arm / f"seed{training_seed}"
    raw_dir.mkdir(parents=True, exist_ok=True)
    episode_records: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for ep_idx, (cid, dist) in enumerate(schedule):
        try:
            ep_rng = np.random.RandomState(training_seed * 100 + ep_idx + 1000)
            if arm == "CONTROL_ORIGINAL":
                ep = Stage5Episode(configs[cid], dist, "A_H1", _snaps(dist)[cid], ep_rng)
            else:
                ep = CorrectedMemoryEpisode(configs[cid], dist, _snaps(dist)[cid], ep_rng,
                                            PRIMARY_REPRESENTATION)
            buffer = RolloutBuffer(
                observation_dim=obs_dim, n_actions=int(PPO_CONFIG["n_actions"]),
                buffer_size=800, gamma=float(PPO_CONFIG["gamma"]),
                lam=float(PPO_CONFIG["lam"]),
                estimator=str(PPO_CONFIG["advantage_estimator"]),
            )
            raw_obs_list = []
            # raw per-step trace
            obs_trace = np.zeros((800, obs_dim), dtype=np.float32)
            act_trace = np.zeros(800, dtype=np.int8)
            recv_pos_trace = np.zeros((800, 2), dtype=np.int16)
            sender_pos_trace = np.zeros((800, 2), dtype=np.int16)
            r_total = np.zeros(800, dtype=np.float32)
            r_harvest = np.zeros(800, dtype=np.float32)
            r_recovery = np.zeros(800, dtype=np.float32)
            r_survival = np.zeros(800, dtype=np.float32)
            r_degradation = np.zeros(800, dtype=np.float32)
            target_usable_trace = np.zeros(800, dtype=bool)
            target_A = np.zeros(800, dtype=np.float32)
            target_M = np.zeros(800, dtype=np.float32)
            at_target_trace = np.zeros(800, dtype=bool)
            harvest_at_target_trace = np.zeros(800, dtype=bool)
            harvest_at_usable_trace = np.zeros(800, dtype=bool)

            m = {
                "total_reward": 0.0, "survival_reward": 0.0, "harvest_reward": 0.0,
                "recovery_reward": 0.0, "degradation_reward": 0.0,
                "harvest_steps": 0, "at_target_steps": 0, "eligible_steps": 0,
                "harvest_at_target_steps": 0, "harvest_at_usable_target_steps": 0,
                "harvest_at_target_reward": 0.0, "harvest_at_usable_target_reward": 0.0,
                "harvest_away_steps": 0, "harvest_away_reward": 0.0,
                "discovered": False, "first_discovery_step": None,
                "first_target_occupancy_step": None,
                "first_eligible_step": None,
                "first_harvest_at_target_step": None,
                "first_successful_harvest_step": None,
                "false_discovery_episode": False, "false_discovery_target_steps": 0,
                "moves_attempted": 0, "moves_effective": 0,
            }
            action_counts = {int(a): 0 for a in range(6)}
            for step_idx in range(800):
                obs_raw = ep.observe()
                if arm == "CONTROL_ORIGINAL":
                    obs_norm = policy.normalizer.normalize(obs_raw)
                else:
                    obs_norm = policy.preprocess(obs_raw)
                action, log_prob, value = policy.act(obs_raw, deterministic=False)
                buffer.add(obs_norm, int(action), float(log_prob), 0.0, float(value),
                           done=False, truncated=False, agent_id=1, episode_id=ep_idx)
                reward, info = ep.step(int(action))
                buffer.rewards[buffer.pos - 1] = float(reward)
                if step_idx == 799:
                    buffer.dones[buffer.pos - 1] = 1.0
                raw_obs_list.append(obs_raw)
                rec = info["record"]
                post_pos_r = info["post_pos_r"]
                post_target = info["target_post"]
                usable = bool(info["target_usable"])
                at_target = bool(info["at_target"])
                is_harvest = bool(int(action) == 0)
                harvest_r = float(rec["harvest"])
                # traces
                obs_trace[step_idx] = obs_raw
                act_trace[step_idx] = int(action)
                recv_pos_trace[step_idx] = post_pos_r
                sender_pos_trace[step_idx] = info["post_pos_s"]
                r_total[step_idx] = float(rec["total"])
                r_harvest[step_idx] = harvest_r
                r_recovery[step_idx] = float(rec["recovery"])
                r_survival[step_idx] = float(rec["survival"])
                r_degradation[step_idx] = float(rec["degradation"])
                target_usable_trace[step_idx] = usable
                target_A[step_idx] = float(post_target[0])
                target_M[step_idx] = float(post_target[1])
                at_target_trace[step_idx] = at_target
                harvest_at_target_trace[step_idx] = bool(is_harvest and at_target)
                harvest_at_usable_trace[step_idx] = bool(is_harvest and at_target and usable)
                # metrics
                m["total_reward"] += float(rec["total"])
                m["survival_reward"] += float(rec["survival"])
                m["harvest_reward"] += harvest_r
                m["recovery_reward"] += float(rec["recovery"])
                m["degradation_reward"] += float(rec["degradation"])
                action_counts[int(action)] = action_counts.get(int(action), 0) + 1
                if is_harvest:
                    m["harvest_steps"] += 1
                    if at_target:
                        m["harvest_at_target_steps"] += 1
                        m["harvest_at_target_reward"] += harvest_r
                        if m["first_harvest_at_target_step"] is None:
                            m["first_harvest_at_target_step"] = step_idx + 1
                        if usable:
                            m["harvest_at_usable_target_steps"] += 1
                            m["harvest_at_usable_target_reward"] += harvest_r
                            if harvest_r > 0.0 and m["first_successful_harvest_step"] is None:
                                m["first_successful_harvest_step"] = step_idx + 1
                        else:
                            m["false_discovery_target_steps"] += 1
                    else:
                        m["harvest_away_steps"] += 1
                        m["harvest_away_reward"] += harvest_r
                if at_target:
                    m["at_target_steps"] += 1
                    if m["first_target_occupancy_step"] is None:
                        m["first_target_occupancy_step"] = step_idx + 1
                    if usable and not m["discovered"]:
                        m["discovered"] = True
                        m["first_discovery_step"] = step_idx + 1
                    elif not usable and not m["discovered"]:
                        m["false_discovery_episode"] = True
                if usable:
                    m["eligible_steps"] += 1
                    if m["first_eligible_step"] is None:
                        m["first_eligible_step"] = step_idx + 1
                if int(action) in (2, 3, 4, 5):
                    m["moves_attempted"] += 1
                if tuple(post_pos_r) != tuple(info["pre_pos_r"]):
                    m["moves_effective"] += 1

            policy.normalizer.update(np.asarray(raw_obs_list, dtype=np.float32))
            update_info = policy.update(
                buffer, epochs=int(PPO_CONFIG["epochs"]),
                mini_batch_size=int(PPO_CONFIG["mini_batch_size"]),
            )
            policy.agent.total_steps += 800
            raw_file = raw_dir / f"ep{ep_idx:02d}_{cid}_d{dist}.npz"
            np.savez_compressed(
                raw_file,
                obs_input=obs_trace, actions=act_trace,
                receiver_positions=recv_pos_trace, sender_positions=sender_pos_trace,
                reward_total=r_total, reward_harvest=r_harvest,
                reward_recovery=r_recovery, reward_survival=r_survival,
                reward_degradation=r_degradation,
                target_usable=target_usable_trace,
                target_A=target_A, target_M=target_M,
                at_target=at_target_trace,
                harvest_at_target=harvest_at_target_trace,
                harvest_at_usable_target=harvest_at_usable_trace,
            )
            episode_records.append({
                "episode_index": ep_idx, "config_id": cid, "distance": int(dist),
                "metrics": m,
                "action_counts": action_counts,
                "harvest_frequency": m["harvest_steps"] / 800.0,
                "raw_file": str(raw_file.relative_to(OUT.parent.parent.parent)),
                "raw_file_sha256": _sha256_file(raw_file),
                "update": update_info,
            })
        except Exception as exc:
            errors.append({
                "episode_index": ep_idx, "config_id": cid, "distance": int(dist),
                "error": f"{type(exc).__name__}: {exc}",
            })

    n_done = len(episode_records)

    def _mean(key: str) -> float:
        return float(np.mean([r["metrics"][key] for r in episode_records])) if episode_records else 0.0

    summary = {
        "arm": arm, "training_seed": int(training_seed),
        "memory_representation": representation,
        "episodes_planned": int(TRAIN_EPISODES_PER_SEED),
        "episodes_completed": int(n_done),
        "errors": errors,
        "mean_episode_total_reward": _mean("total_reward"),
        "mean_episode_harvest_reward": _mean("harvest_reward"),
        "mean_episode_recovery_reward": _mean("recovery_reward"),
        "mean_episode_degradation_reward": _mean("degradation_reward"),
        "mean_episode_survival_reward": _mean("survival_reward"),
        "mean_episode_harvest_steps": _mean("harvest_steps"),
        "mean_episode_at_target_steps": _mean("at_target_steps"),
        "mean_episode_discovery_rate": _mean("discovered"),
        "mean_episode_harvest_at_target_reward": _mean("harvest_at_target_reward"),
        "mean_episode_harvest_at_usable_target_reward": _mean("harvest_at_usable_target_reward"),
        "obs_dim": int(obs_dim), "H": 1, "substrate": "utd_raw",
        "training_wall_seconds": float(time.time() - t_start),
        "complete": bool(n_done == int(TRAIN_EPISODES_PER_SEED) and not errors),
    }
    ckpt_path = OUT / "checkpoints" / arm / f"seed{training_seed}.pt"
    metadata = {
        "arm": arm, "condition": "A_H1", "training_seed": int(training_seed),
        "episodes_completed": int(n_done), "obs_dim": int(obs_dim), "H": 1,
        "substrate": "utd_raw", "train_episodes_per_seed": int(TRAIN_EPISODES_PER_SEED),
        "ppo_config": PPO_CONFIG, "memory_representation": representation,
    }
    policy.save_checkpoint(ckpt_path, metadata=metadata)
    record = {
        "artifact": "STAGE5_MEMORY_CORRECTION_TRAINING_RECORD",
        "version": "1.0", "arm": arm, "training_seed": int(training_seed),
        "memory_representation": representation,
        "summary": summary, "episodes": episode_records, "errors": errors,
        "checkpoint": str(ckpt_path.relative_to(OUT)),
        "checkpoint_sha256": _sha256_file(ckpt_path),
        "ppo_config": PPO_CONFIG,
        "train_schedule": [{"config_id": c, "distance": d} for c, d in schedule],
    }
    rec_path = OUT / "raw" / "training_records" / arm / f"seed{training_seed}.json"
    rec_path.parent.mkdir(parents=True, exist_ok=True)
    rec_path.write_text(json.dumps(record, indent=2) + "\n")
    summary["checkpoint"] = record["checkpoint"]
    summary["checkpoint_sha256"] = record["checkpoint_sha256"]
    summary["record_path"] = str(rec_path.relative_to(OUT))
    return summary


def main():
    t0 = time.time()
    jobs = [(arm, seed) for arm in ARMS for seed in EXPERIMENT_SEEDS]
    workers = min(4, mp.cpu_count())
    print(f"Matched training jobs={len(jobs)} workers={workers}", flush=True)
    summaries = []
    with mp.Pool(processes=workers, initializer=_init_worker) as pool:
        for i, s in enumerate(pool.imap_unordered(train_run, jobs)):
            summaries.append(s)
            print(f"  done {i+1}/{len(jobs)} arm={s['arm']} seed={s['training_seed']} "
                  f"complete={s['complete']} eps={s['episodes_completed']} "
                  f"wall={s['training_wall_seconds']:.1f}s elapsed={time.time()-t0:.1f}s",
                  flush=True)
    summaries.sort(key=lambda s: (s["arm"], s["training_seed"]))
    out = {
        "artifact": "STAGE5_MEMORY_CORRECTION_TRAINING_SUMMARY",
        "arms": ARMS, "seeds": EXPERIMENT_SEEDS,
        "train_episodes_per_seed": int(TRAIN_EPISODES_PER_SEED),
        "distance_cycle": TRAIN_DISTANCE_CYCLE,
        "ppo_config": PPO_CONFIG,
        "runs": summaries,
        "complete_runs": int(sum(1 for s in summaries if s["complete"])),
        "total_runs": len(jobs),
        "wall_seconds": float(time.time() - t0),
    }
    dst = OUT / "raw" / "training_summary.json"
    dst.write_text(json.dumps(out, indent=2) + "\n")
    print(f"Wrote {dst} in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
