"""Versioned corrective-pilot deterministic evaluation runner."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import torch

from preflight.common import sha256_file, write_json
from .config import CONDITIONS, PILOT_ROOT
from .env_v2 import PilotEpisode
from .receiver_v2 import PilotReceiverPolicy
from .train_v2 import get_configs, get_snapshots

MOVE_ACTIONS = (2, 3, 4, 5)


def evaluate_checkpoint(condition: str, training_seed: int, config_kind: str = "validation",
                        distance: int = 6, out_root: Path = None,
                        reward_mode: str = "target_harvest_only",
                        checkpoint_path: Path = None) -> Dict[str, Any]:
    base = Path(out_root) if out_root is not None else PILOT_ROOT
    t_start = time.time()
    torch.set_num_threads(1)
    spec = CONDITIONS[condition]
    ckpt_path = Path(checkpoint_path) if checkpoint_path is not None else (
        base / "checkpoints" / condition / f"seed{training_seed}.pt")
    ckpt_sha = sha256_file(ckpt_path)
    policy, meta = PilotReceiverPolicy.load_checkpoint(ckpt_path, seed=int(training_seed))
    configs = get_configs(config_kind)
    config_ids = sorted(configs)
    snaps = get_snapshots(config_kind, distance)
    episodes: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    for cid in config_ids:
        try:
            c = configs[cid]
            target = np.array(c["target"], dtype=int)
            start = np.array(c[f"start_distance_{distance}"], dtype=int)
            ep = PilotEpisode(c, int(distance), condition, snaps[cid],
                              np.random.RandomState(0), reward_mode=reward_mode)
            initial_target_state = ep.target_state()
            initial_target_resource = ep.target_resource()
            total_obj = total_orig = harvest_cred = harvest_orig = 0.0
            recovery = survival = degradation = shaping_reward = 0.0
            harvest_at_target_reward = harvest_at_target_original = 0.0
            harvest_away_original = 0.0
            harvest_steps = harvest_at_target_steps = at_target_steps = 0
            eligible_steps = 0
            discovered = False; first_discovery = None
            first_target_occupancy = None; first_eligible = None
            moves_attempted = moves_effective = moves_toward = moves_away = moves_lateral = 0
            action_counts = {int(a): 0 for a in range(6)}
            harvest_positions: List[List[int]] = []
            prev = start.copy()
            H = 800
            obs_hist = np.zeros((H, ep.obs_dim), dtype=np.float32)
            act_hist = np.zeros(H, dtype=np.int8)
            pos_hist = np.zeros((H, 2), dtype=np.int16)
            rew_obj_hist = np.zeros(H, dtype=np.float32)
            rew_orig_hist = np.zeros(H, dtype=np.float32)
            harvest_cred_hist = np.zeros(H, dtype=np.float32)
            recovery_hist = np.zeros(H, dtype=np.float32)
            usable_hist = np.zeros(H, dtype=bool)
            hat_hist = np.zeros(H, dtype=bool)
            target_A_hist = np.zeros(H, dtype=np.float32)
            target_M_hist = np.zeros(H, dtype=np.float32)
            target_resource_hist = np.zeros(H, dtype=np.float32)
            for h in range(H):
                obs_raw = ep.observe()
                action, _, _ = policy.act(obs_raw, deterministic=True)
                reward, info = ep.step(int(action))
                rec = info["record"]
                post = np.array(info["post_pos_r"], dtype=int)
                obs_hist[h] = obs_raw; act_hist[h] = int(action); pos_hist[h] = post
                rew_obj_hist[h] = reward; rew_orig_hist[h] = info["reward_original"]
                harvest_cred_hist[h] = info["harvest_credited"]
                recovery_hist[h] = float(rec["recovery"])
                usable_hist[h] = info["target_usable"]
                hat_hist[h] = bool(int(action) == 0 and info["at_target"])
                target_A_hist[h] = info["target_post"][0]
                target_M_hist[h] = info["target_post"][1]
                target_resource_hist[h] = ep.target_resource()
                total_obj += reward; total_orig += info["reward_original"]
                harvest_cred += info["harvest_credited"]; harvest_orig += info["harvest_original"]
                recovery += float(rec["recovery"]); survival += float(rec["survival"])
                degradation += float(rec["degradation"])
                shaping_reward += float(info.get("shaping_reward", 0.0))
                action_counts[int(action)] += 1
                if int(action) == 0:
                    harvest_steps += 1
                    harvest_positions.append([int(post[0]), int(post[1])])
                    if info["at_target"]:
                        harvest_at_target_steps += 1
                        harvest_at_target_reward += info["harvest_credited"]
                        harvest_at_target_original += info["harvest_original"]
                    else:
                        harvest_away_original += info["harvest_original"]
                if int(action) in MOVE_ACTIONS:
                    moves_attempted += 1
                dprev = int(abs(prev[0] - target[0]) + abs(prev[1] - target[1]))
                dpost = int(abs(post[0] - target[0]) + abs(post[1] - target[1]))
                if not np.array_equal(post, prev):
                    moves_effective += 1
                    if dpost < dprev: moves_toward += 1
                    elif dpost > dprev: moves_away += 1
                    else: moves_lateral += 1
                prev = post
                if info["at_target"]:
                    at_target_steps += 1
                    if first_target_occupancy is None: first_target_occupancy = h + 1
                    if info["target_usable"] and not discovered:
                        discovered = True; first_discovery = h + 1
                if info["target_usable"]:
                    eligible_steps += 1
                    if first_eligible is None: first_eligible = h + 1
            final_target_state = ep.target_state()
            final_target_resource = ep.target_resource()
            raw_dir = base / "eval_raw" / condition / f"seed{training_seed}"
            raw_dir.mkdir(parents=True, exist_ok=True)
            raw_path = raw_dir / f"{config_kind}_d{int(distance)}_{cid}.npz"
            np.savez_compressed(
                raw_path, obs_input=obs_hist, actions=act_hist,
                receiver_positions=pos_hist, reward_objective=rew_obj_hist,
                reward_original=rew_orig_hist, harvest_credited=harvest_cred_hist,
                reward_recovery=recovery_hist, target_usable=usable_hist,
                harvest_at_target=hat_hist, target_A=target_A_hist,
                target_M=target_M_hist, target_resource=target_resource_hist,
            )
            episodes.append({
                "condition": condition, "training_seed": int(training_seed),
                "config_kind": config_kind, "distance": int(distance), "config_id": cid,
                "checkpoint": str(ckpt_path), "checkpoint_sha256": ckpt_sha,
                "raw_file": str(raw_path), "reward_mode": reward_mode,
                "reward_objective": total_obj, "reward_original": total_orig,
                "harvest_credited": harvest_cred, "harvest_original": harvest_orig,
                "recovery_reward": recovery, "survival_reward": survival,
                "degradation_reward": degradation,
                "shaping_reward": shaping_reward,
                "harvest_steps": harvest_steps, "harvest_frequency": harvest_steps / 800.0,
                "harvest_at_target_steps": harvest_at_target_steps,
                "harvest_at_target_reward": harvest_at_target_reward,
                "harvest_at_target_original_reward": harvest_at_target_original,
                "harvest_away_original_reward": harvest_away_original,
                "at_target_steps": at_target_steps, "eligible_steps": eligible_steps,
                "discovered": discovered, "first_discovery_step": first_discovery,
                "first_target_occupancy_step": first_target_occupancy,
                "first_eligible_step": first_eligible,
                "moves_attempted": moves_attempted, "moves_effective": moves_effective,
                "moves_toward": moves_toward, "moves_away": moves_away,
                "moves_lateral": moves_lateral,
                "action_counts": action_counts,
                "harvest_positions": harvest_positions,
                "initial_target_state": {"A": initial_target_state[0], "M": initial_target_state[1],
                                         "D": initial_target_state[2], "B": initial_target_state[3],
                                         "S": initial_target_state[4]},
                "final_target_state": {"A": final_target_state[0], "M": final_target_state[1],
                                       "D": final_target_state[2], "B": final_target_state[3],
                                       "S": final_target_state[4]},
                "initial_target_resource": initial_target_resource,
                "final_target_resource": final_target_resource,
                "target_usable_steps": int(usable_hist.sum()),
            })
        except Exception as exc:
            errors.append({"config_id": cid, "error": f"{type(exc).__name__}: {exc}"})
    record = {
        "artifact": "STAGE5_PILOT_V2_EVALUATION_RECORD", "version": "2.1",
        "condition": condition, "training_seed": int(training_seed),
        "config_kind": config_kind, "distance": int(distance),
        "reward_mode": reward_mode, "channel": spec["channel"],
        "preprocessing": spec["preprocessing"], "checkpoint": str(ckpt_path),
        "checkpoint_sha256": ckpt_sha, "episodes": episodes, "errors": errors,
        "complete": bool(len(episodes) == len(config_ids) and not errors),
        "wall_seconds": float(time.time() - t_start),
    }
    out_path = base / "eval_records" / condition / f"seed{training_seed}_{config_kind}_d{int(distance)}.json"
    write_json(out_path, record)
    return record
