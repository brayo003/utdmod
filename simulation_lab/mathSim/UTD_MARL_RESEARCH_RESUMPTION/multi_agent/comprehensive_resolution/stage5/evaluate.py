"""Stage 5 deterministic evaluation runner over frozen C1..C8 configurations."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import torch

from preflight.common import RESULTS_DIR, sha256_file, write_json
from preflight.scalar_observation_wrapper import MOVE_N, MOVE_S, MOVE_E, MOVE_W
from .constants import (
    CONDITIONS,
    EVAL_SEED_BASE,
    TRAINING_SEEDS,
)
from .env_wrapper import (
    CONDITION_SPECS,
    HORIZON,
    Stage5Episode,
    load_configs,
    load_snapshots_file,
)
from .receiver import ReceiverPolicy

_SNAP_CACHE: Dict[int, Dict[str, Dict[str, np.ndarray]]] = {}
MOVE_ACTIONS = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)


def _snaps(distance: int):
    if distance not in _SNAP_CACHE:
        _SNAP_CACHE[distance] = load_snapshots_file(distance)
    return _SNAP_CACHE[distance]


def _manhattan(a, b) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))


def evaluate_seed_distance(job: Tuple[str, int, int, int]) -> Dict[str, Any]:
    condition, seed_index, training_seed, distance = job
    t_start = time.time()
    torch.set_num_threads(1)
    configs = load_configs()
    config_ids = sorted(configs)
    ckpt_path = RESULTS_DIR / "stage5_checkpoints" / condition / f"seed{training_seed}.pt"
    ckpt_sha = sha256_file(ckpt_path)
    policy, ckpt_meta = ReceiverPolicy.load_checkpoint(ckpt_path, seed=int(training_seed))
    spec = CONDITION_SPECS[condition]

    episode_records: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    for cid in config_ids:
        try:
            config_index = int(cid[1:])
            eval_rng = np.random.RandomState(int(EVAL_SEED_BASE) + config_index)
            ep = Stage5Episode(configs[cid], int(distance), condition,
                               _snaps(int(distance))[cid], eval_rng)
            initial_target_state = ep.target_state()
            initial_target_resource = ep.target_resource()
            global_A_start = float(ep.env.grid.state_matrix()[0].mean())
            global_M_start = float(ep.env.grid.state_matrix()[1].mean())
            global_D_start = float(ep.env.grid.state_matrix()[3].mean())

            total = survival = harvest_r = recovery = degradation = 0.0
            harvest_at_target_reward = 0.0
            harvest_at_usable_target_reward = 0.0
            harvest_away_reward = 0.0
            harvest_steps = harvest_at_target_steps = harvest_at_usable_target_steps = 0
            at_target_steps = eligible_steps = 0
            discovered = False
            first_discovery_step = None
            first_eligible_step = None
            first_target_occupancy_step = None
            false_discovery_episode = False
            false_discovery_target_steps = 0
            moves_attempted = moves_effective = distance_travelled = 0
            action_counts = {int(a): 0 for a in range(6)}
            harvest_positions: List[List[int]] = []

            obs_hist = np.zeros((HORIZON, ep.obs_dim), dtype=np.float32)
            action_hist = np.zeros(HORIZON, dtype=np.int8)
            recv_pos_hist = np.zeros((HORIZON, 2), dtype=np.int16)
            sender_pos_hist = np.zeros((HORIZON, 2), dtype=np.int16)
            reward_total_hist = np.zeros(HORIZON, dtype=np.float32)
            reward_harvest_hist = np.zeros(HORIZON, dtype=np.float32)
            reward_recovery_hist = np.zeros(HORIZON, dtype=np.float32)
            reward_survival_hist = np.zeros(HORIZON, dtype=np.float32)
            reward_degradation_hist = np.zeros(HORIZON, dtype=np.float32)
            target_usable_hist = np.zeros(HORIZON, dtype=bool)
            target_A_hist = np.zeros(HORIZON, dtype=np.float32)
            target_M_hist = np.zeros(HORIZON, dtype=np.float32)
            target_D_hist = np.zeros(HORIZON, dtype=np.float32)
            target_B_hist = np.zeros(HORIZON, dtype=np.float32)
            target_S_hist = np.zeros(HORIZON, dtype=np.float32)
            target_resource_hist = np.zeros(HORIZON, dtype=np.float32)
            harvest_at_target_hist = np.zeros(HORIZON, dtype=bool)

            for h in range(HORIZON):
                obs_raw = ep.observe()
                action, _, _ = policy.act(obs_raw, deterministic=True)
                pre_pos_r = tuple(ep.env.pos[1])
                reward, info = ep.step(int(action))
                rec = info["record"]
                post_pos_r = info["post_pos_r"]
                st = info["target_post"]
                usable = bool(info["target_usable"])
                at_target = bool(info["at_target"])
                obs_hist[h] = obs_raw
                action_hist[h] = int(action)
                recv_pos_hist[h] = post_pos_r
                sender_pos_hist[h] = info["post_pos_s"]
                reward_total_hist[h] = float(rec["total"])
                reward_harvest_hist[h] = float(rec["harvest"])
                reward_recovery_hist[h] = float(rec["recovery"])
                reward_survival_hist[h] = float(rec["survival"])
                reward_degradation_hist[h] = float(rec["degradation"])
                target_usable_hist[h] = usable
                target_A_hist[h] = st[0]
                target_M_hist[h] = st[1]
                target_D_hist[h] = st[2]
                target_B_hist[h] = st[3]
                target_S_hist[h] = st[4]
                target_resource_hist[h] = ep.target_resource()
                harvest_at_target_hist[h] = bool(int(action) == 0 and at_target)

                total += float(rec["total"])
                survival += float(rec["survival"])
                harvest_r += float(rec["harvest"])
                recovery += float(rec["recovery"])
                degradation += float(rec["degradation"])
                action_counts[int(action)] = action_counts.get(int(action), 0) + 1
                if int(action) == 0:
                    harvest_steps += 1
                    harvest_positions.append([int(rec["x"]), int(rec["y"])])
                    if at_target:
                        harvest_at_target_steps += 1
                        harvest_at_target_reward += float(rec["harvest"])
                        if usable:
                            harvest_at_usable_target_steps += 1
                            harvest_at_usable_target_reward += float(rec["harvest"])
                    else:
                        harvest_away_reward += float(rec["harvest"])
                if int(action) in MOVE_ACTIONS:
                    moves_attempted += 1
                if tuple(post_pos_r) != tuple(pre_pos_r):
                    moves_effective += 1
                    distance_travelled += _manhattan(pre_pos_r, post_pos_r)
                if at_target:
                    at_target_steps += 1
                    if first_target_occupancy_step is None:
                        first_target_occupancy_step = h + 1
                if usable:
                    eligible_steps += 1
                    if first_eligible_step is None:
                        first_eligible_step = h + 1
                if at_target and usable and not discovered:
                    discovered = True
                    first_discovery_step = h + 1
                elif at_target and not usable and not discovered:
                    false_discovery_episode = True
                    false_discovery_target_steps += 1

            final_target_state = ep.target_state()
            final_target_resource = ep.target_resource()
            global_A_end = float(ep.env.grid.state_matrix()[0].mean())
            global_M_end = float(ep.env.grid.state_matrix()[1].mean())
            global_D_end = float(ep.env.grid.state_matrix()[3].mean())

            raw_dir = RESULTS_DIR / "stage5_eval_raw" / condition / f"seed{training_seed}"
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_path = raw_dir / f"d{int(distance)}_{cid}.npz"
            np.savez_compressed(
                raw_path,
                obs_input=obs_hist,
                actions=action_hist,
                receiver_positions=recv_pos_hist,
                sender_positions=sender_pos_hist,
                reward_total=reward_total_hist,
                reward_harvest=reward_harvest_hist,
                reward_recovery=reward_recovery_hist,
                reward_survival=reward_survival_hist,
                reward_degradation=reward_degradation_hist,
                target_usable=target_usable_hist,
                target_A=target_A_hist,
                target_M=target_M_hist,
                target_D=target_D_hist,
                target_B=target_B_hist,
                target_S=target_S_hist,
                target_resource=target_resource_hist,
                harvest_at_target=harvest_at_target_hist,
            )
            rec_out = {
                "condition": condition,
                "seed_index": int(seed_index),
                "training_seed": int(training_seed),
                "distance": int(distance),
                "config_id": cid,
                "checkpoint": str(ckpt_path.relative_to(RESULTS_DIR.parent)),
                "checkpoint_sha256": ckpt_sha,
                "raw_file": str(raw_path.relative_to(RESULTS_DIR.parent)),
                "total_reward": total,
                "survival_reward": survival,
                "harvest_reward": harvest_r,
                "recovery_reward": recovery,
                "degradation_reward": degradation,
                "degradation_cost": max(0.0, -degradation),
                "harvest_steps": harvest_steps,
                "harvest_frequency": harvest_steps / float(HORIZON),
                "harvest_at_target_steps": harvest_at_target_steps,
                "harvest_at_usable_target_steps": harvest_at_usable_target_steps,
                "harvest_at_target_reward": harvest_at_target_reward,
                "harvest_at_usable_target_reward": harvest_at_usable_target_reward,
                "harvest_away_reward": harvest_away_reward,
                "at_target_steps": at_target_steps,
                "eligible_steps": eligible_steps,
                "discovered": discovered,
                "first_discovery_step": first_discovery_step,
                "first_eligible_step": first_eligible_step,
                "first_target_occupancy_step": first_target_occupancy_step,
                "false_discovery_episode": false_discovery_episode,
                "false_discovery_target_steps": false_discovery_target_steps,
                "moves_attempted": moves_attempted,
                "moves_effective": moves_effective,
                "distance_travelled_manhattan": distance_travelled,
                "action_counts": action_counts,
                "initial_target_state": {
                    "A": initial_target_state[0], "M": initial_target_state[1],
                    "D": initial_target_state[2], "B": initial_target_state[3],
                    "S": initial_target_state[4],
                },
                "final_target_state": {
                    "A": final_target_state[0], "M": final_target_state[1],
                    "D": final_target_state[2], "B": final_target_state[3],
                    "S": final_target_state[4],
                },
                "target_state_change": {
                    "A": final_target_state[0] - initial_target_state[0],
                    "M": final_target_state[1] - initial_target_state[1],
                    "D": final_target_state[2] - initial_target_state[2],
                    "B": final_target_state[3] - initial_target_state[3],
                    "S": final_target_state[4] - initial_target_state[4],
                },
                "initial_target_resource": initial_target_resource,
                "final_target_resource": final_target_resource,
                "target_resource_depletion": initial_target_resource - final_target_resource,
                "min_target_resource": float(np.min(target_resource_hist)),
                "global_A_change": global_A_end - global_A_start,
                "global_M_change": global_M_end - global_M_start,
                "global_D_change": global_D_end - global_D_start,
                "target_usable_steps": int(np.sum(target_usable_hist)),
                "max_target_A": float(np.max(target_A_hist)),
                "max_target_M": float(np.max(target_M_hist)),
                "harvest_positions": harvest_positions,
                "checkpoint_metadata_condition": ckpt_meta.get("condition"),
                "checkpoint_metadata_seed": ckpt_meta.get("training_seed"),
            }
            episode_records.append(rec_out)
        except Exception as exc:
            errors.append({
                "condition": condition, "training_seed": int(training_seed),
                "distance": int(distance), "config_id": cid,
                "error": f"{type(exc).__name__}: {exc}",
            })

    record = {
        "artifact": "STAGE5_EVALUATION_RECORD",
        "version": "1.0",
        "condition": condition,
        "seed_index": int(seed_index),
        "training_seed": int(training_seed),
        "distance": int(distance),
        "obs_dim": int(32 * int(spec["H"])),
        "H": int(spec["H"]),
        "substrate": spec["substrate"],
        "shuffle_history": bool(spec["shuffle_history"]),
        "checkpoint": str(ckpt_path.relative_to(RESULTS_DIR.parent)),
        "checkpoint_sha256": ckpt_sha,
        "episodes": episode_records,
        "errors": errors,
        "complete": bool(len(episode_records) == len(config_ids) and not errors),
        "wall_seconds": float(time.time() - t_start),
    }
    out_path = (RESULTS_DIR / "stage5_eval_records" / condition /
                f"seed{training_seed}_d{int(distance)}.json")
    write_json(out_path, record)
    return {
        "condition": condition, "training_seed": int(training_seed),
        "distance": int(distance), "complete": record["complete"],
        "n_episodes": len(episode_records), "errors": errors,
        "record_path": str(out_path.relative_to(RESULTS_DIR.parent)),
        "wall_seconds": record["wall_seconds"],
    }


def jobs_for_distance(distance: int) -> List[Tuple[str, int, int, int]]:
    jobs = []
    for cond in CONDITIONS:
        for idx, seed in enumerate(TRAINING_SEEDS):
            jobs.append((cond, idx, seed, int(distance)))
    return jobs
