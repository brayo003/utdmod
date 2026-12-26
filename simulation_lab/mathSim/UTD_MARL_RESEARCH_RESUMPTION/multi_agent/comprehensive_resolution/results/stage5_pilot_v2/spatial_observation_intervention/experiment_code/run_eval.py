"""Matched deterministic evaluation for Arm A (original) and Arm B (directional field).

Evaluates both arms across all 8 seeds on:
  1. original_C1_C8_d6   (original C1..C8, distance 6; Gate C comparability)
  2. original_C1_C8_d3   (original C1..C8, distance 3; secondary)
  3. heldout_C1v_C8v_d6  (held-out C1v..C8v, distance 6; never seen in training)

Deterministic argmax actions, read-only checkpoints, disjoint evaluation RNG
bases, full per-step traces including policy probabilities and Arm B
new-feature ablation sensitivity.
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

from preflight.scalar_observation_wrapper import MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402
from stage5.env_wrapper import Stage5Episode, load_configs, load_snapshots_file  # noqa: E402
from stage5.receiver import ReceiverPolicy  # noqa: E402
from experiment_code.common import (  # noqa: E402
    ARM_A, ARM_B, ARMS, EVAL_SEED_BASE, EVAL_VALIDATION_SEED_BASE,
    EXPERIMENT_SEEDS, FRAME_DIM, HORIZON, OBS_DIM_B, VALIDATION_CONFIG_IDS,
)
from experiment_code.directional_env import DirectionalFieldEpisode  # noqa: E402
from experiment_code.directional_receiver import DirectionalFieldReceiverPolicy  # noqa: E402

MOVE_ACTIONS = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)
DATASETS = ["original_C1_C8_d6", "original_C1_C8_d3", "heldout_C1v_C8v_d6"]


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


def load_eval_spec(dataset: str):
    if dataset == "original_C1_C8_d6":
        configs = load_configs()
        cids = [f"C{i}" for i in range(1, 9)]
        snaps = load_snapshots_file(6)
        distance = 6
        seed_base = EVAL_SEED_BASE
        source = "original Stage 4/5 frozen configurations C1..C8, snapshot distance 6"
    elif dataset == "original_C1_C8_d3":
        configs = load_configs()
        cids = [f"C{i}" for i in range(1, 9)]
        snaps = load_snapshots_file(3)
        distance = 3
        seed_base = EVAL_SEED_BASE
        source = "original Stage 4/5 frozen configurations C1..C8, snapshot distance 3"
    elif dataset == "heldout_C1v_C8v_d6":
        meta = json.load(open(WORK / "results/stage5_pilot_v2/validation_snapshots_metadata.json"))
        configs = {cid: meta["configs"][cid] for cid in VALIDATION_CONFIG_IDS}
        cids = list(VALIDATION_CONFIG_IDS)
        data = np.load(WORK / "results/stage5_pilot_v2/validation_snapshots_d6.npz")
        snaps = {}
        for cid in cids:
            snaps[cid] = {
                "grid_state": data[f"{cid}_grid"].copy(),
                "resource": data[f"{cid}_resource"].copy(),
                "P": data[f"{cid}_P"].copy(),
            }
        distance = 6
        seed_base = EVAL_VALIDATION_SEED_BASE
        source = "held-out validation configurations C1v..C8v (central reflection), snapshot distance 6"
    else:
        raise ValueError(dataset)
    return configs, cids, snaps, int(distance), int(seed_base), source


def _manhattan(a, b) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))


def _max_run_boolean(arr: np.ndarray) -> int:
    best = 0
    cur = 0
    for v in arr:
        if bool(v):
            cur += 1
            if cur > best:
                best = cur
        else:
            cur = 0
    return int(best)


def _probs_and_action(policy, obs_raw: np.ndarray):
    """Deterministic argmax action and full action probabilities."""
    if hasattr(policy, "preprocess"):
        obs_norm = policy.preprocess(obs_raw)
    else:
        obs_norm = policy.normalizer.normalize(obs_raw)
    with torch.no_grad():
        logits = policy.actor(torch.tensor(obs_norm, dtype=torch.float32))
        probs = torch.softmax(logits, dim=-1).numpy().astype(np.float32)
    return int(np.argmax(probs)), probs


def evaluate_run(job: Tuple[str, str, int]) -> Dict[str, Any]:
    arm, dataset, training_seed = job
    training_seed = int(training_seed)
    t_start = time.time()
    torch.set_num_threads(1)
    configs, cids, snaps, distance, seed_base, source = load_eval_spec(dataset)
    ckpt_path = OUT / "checkpoints" / arm / f"seed{training_seed}.pt"
    ckpt_sha = _sha256_file(ckpt_path)
    if arm == ARM_A:
        policy, ckpt_meta = ReceiverPolicy.load_checkpoint(ckpt_path, seed=training_seed)
    elif arm == ARM_B:
        policy, ckpt_meta = DirectionalFieldReceiverPolicy.load_checkpoint(ckpt_path, seed=training_seed)
    else:
        raise ValueError(arm)
    obs_dim = FRAME_DIM if arm == ARM_A else OBS_DIM_B
    episode_records: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    raw_dir = OUT / "raw" / "eval_raw" / arm / dataset / f"seed{training_seed}"
    raw_dir.mkdir(parents=True, exist_ok=True)

    for cid in cids:
        try:
            config_index = int("".join(ch for ch in cid if ch.isdigit()))
            eval_rng = np.random.RandomState(seed_base + config_index)
            if arm == ARM_A:
                ep = Stage5Episode(configs[cid], distance, "A_H1", snaps[cid], eval_rng)
            else:
                ep = DirectionalFieldEpisode(configs[cid], distance, snaps[cid], eval_rng)
            initial_target_state = ep.target_state()
            initial_target_resource = ep.target_resource()
            target = ep.target

            total = survival = harvest_r = recovery = degradation = 0.0
            harvest_at_target_reward = 0.0
            harvest_at_usable_target_reward = 0.0
            harvest_away_reward = 0.0
            harvest_steps = harvest_at_target_steps = harvest_at_usable_target_steps = 0
            harvest_at_unusable_target_steps = 0
            at_target_steps = at_target_usable_steps = at_target_unusable_steps = 0
            eligible_steps = 0
            discovered = False
            first_discovery_step = None
            first_eligible_step = None
            first_target_occupancy_step = None
            first_usable_target_occupancy_step = None
            first_harvest_at_target_step = None
            first_successful_harvest_step = None
            false_discovery_episode = False
            false_discovery_target_steps = 0
            moves_attempted = moves_effective = distance_travelled = 0
            action_counts = {int(a): 0 for a in range(6)}
            ablate_zero_action_counts = {int(a): 0 for a in range(6)}
            ablate_neg_action_counts = {int(a): 0 for a in range(6)}

            obs_hist = np.zeros((HORIZON, obs_dim), dtype=np.float32)
            action_hist = np.zeros(HORIZON, dtype=np.int8)
            probs_hist = np.zeros((HORIZON, 6), dtype=np.float32)
            ablate_zero_action_hist = np.zeros(HORIZON, dtype=np.int8)
            ablate_zero_probs_hist = np.zeros((HORIZON, 6), dtype=np.float32)
            ablate_neg_action_hist = np.zeros(HORIZON, dtype=np.int8)
            ablate_neg_probs_hist = np.zeros((HORIZON, 6), dtype=np.float32)
            recv_pos_hist = np.zeros((HORIZON, 2), dtype=np.int16)
            sender_pos_hist = np.zeros((HORIZON, 2), dtype=np.int16)
            pre_recv_pos_hist = np.zeros((HORIZON, 2), dtype=np.int16)
            pre_target_usable_hist = np.zeros(HORIZON, dtype=bool)
            pre_target_A_hist = np.zeros(HORIZON, dtype=np.float32)
            pre_target_M_hist = np.zeros(HORIZON, dtype=np.float32)
            target_dist_hist = np.zeros(HORIZON, dtype=np.int16)
            post_target_dist_hist = np.zeros(HORIZON, dtype=np.int16)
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
            at_target_hist = np.zeros(HORIZON, dtype=bool)
            harvest_at_target_hist = np.zeros(HORIZON, dtype=bool)
            harvest_at_usable_target_hist = np.zeros(HORIZON, dtype=bool)

            for h in range(HORIZON):
                pre_pos_r = tuple(int(v) for v in ep.env.pos[1])
                pre_target = ep.target_state()
                pre_usable = bool(pre_target[0] < 0.01 and pre_target[1] > 0.1)
                pre_recv_pos_hist[h] = pre_pos_r
                pre_target_usable_hist[h] = pre_usable
                pre_target_A_hist[h] = float(pre_target[0])
                pre_target_M_hist[h] = float(pre_target[1])
                target_dist_hist[h] = _manhattan(pre_pos_r, target)

                obs_raw = ep.observe()
                action, probs = _probs_and_action(policy, obs_raw)
                # New-information sensitivity diagnostics.
                if arm == ARM_B:
                    obs_zero = obs_raw.copy()
                    obs_zero[FRAME_DIM:] = 0.0
                    az, probs_zero = _probs_and_action(policy, obs_zero)
                    obs_neg = obs_raw.copy()
                    obs_neg[FRAME_DIM:] = -obs_neg[FRAME_DIM:]
                    an, probs_neg = _probs_and_action(policy, obs_neg)
                else:
                    az, probs_zero = action, probs
                    an, probs_neg = action, probs
                ablate_zero_action_hist[h] = int(az)
                ablate_zero_probs_hist[h] = probs_zero
                ablate_neg_action_hist[h] = int(an)
                ablate_neg_probs_hist[h] = probs_neg
                ablate_zero_action_counts[int(az)] += 1
                ablate_neg_action_counts[int(an)] += 1

                reward, info = ep.step(int(action))
                rec = info["record"]
                post_pos_r = info["post_pos_r"]
                st = info["target_post"]
                usable = bool(info["target_usable"])
                at_target = bool(info["at_target"])
                is_harvest = bool(int(action) == 0)
                harvest_r_step = float(rec["harvest"])

                obs_hist[h] = obs_raw
                action_hist[h] = int(action)
                probs_hist[h] = probs
                recv_pos_hist[h] = post_pos_r
                sender_pos_hist[h] = info["post_pos_s"]
                reward_total_hist[h] = float(rec["total"])
                reward_harvest_hist[h] = harvest_r_step
                reward_recovery_hist[h] = float(rec["recovery"])
                reward_survival_hist[h] = float(rec["survival"])
                reward_degradation_hist[h] = float(rec["degradation"])
                target_usable_hist[h] = usable
                target_A_hist[h] = float(st[0])
                target_M_hist[h] = float(st[1])
                target_D_hist[h] = float(st[2])
                target_B_hist[h] = float(st[3])
                target_S_hist[h] = float(st[4])
                target_resource_hist[h] = ep.target_resource()
                post_target_dist_hist[h] = _manhattan(post_pos_r, target)
                at_target_hist[h] = at_target
                harvest_at_target_hist[h] = bool(is_harvest and at_target)
                harvest_at_usable_target_hist[h] = bool(is_harvest and at_target and usable)

                total += float(rec["total"])
                survival += float(rec["survival"])
                harvest_r += harvest_r_step
                recovery += float(rec["recovery"])
                degradation += float(rec["degradation"])
                action_counts[int(action)] = action_counts.get(int(action), 0) + 1
                if is_harvest:
                    harvest_steps += 1
                    if at_target:
                        harvest_at_target_steps += 1
                        harvest_at_target_reward += harvest_r_step
                        if first_harvest_at_target_step is None:
                            first_harvest_at_target_step = h + 1
                        if usable:
                            harvest_at_usable_target_steps += 1
                            harvest_at_usable_target_reward += harvest_r_step
                            if harvest_r_step > 0.0 and first_successful_harvest_step is None:
                                first_successful_harvest_step = h + 1
                        else:
                            harvest_at_unusable_target_steps += 1
                    else:
                        harvest_away_reward += harvest_r_step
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
                        at_target_usable_steps += 1
                        if first_usable_target_occupancy_step is None:
                            first_usable_target_occupancy_step = h + 1
                        if not discovered:
                            discovered = True
                            first_discovery_step = h + 1
                    else:
                        at_target_unusable_steps += 1
                        if not discovered:
                            false_discovery_episode = True
                            false_discovery_target_steps += 1
                if usable:
                    eligible_steps += 1
                    if first_eligible_step is None:
                        first_eligible_step = h + 1

            final_target_state = ep.target_state()
            final_target_resource = ep.target_resource()
            raw_file = raw_dir / f"{cid}.npz"
            np.savez_compressed(
                raw_file,
                obs_input=obs_hist, actions=action_hist,
                policy_probs=probs_hist,
                ablate_zero_actions=ablate_zero_action_hist,
                ablate_zero_probs=ablate_zero_probs_hist,
                ablate_negative_actions=ablate_neg_action_hist,
                ablate_negative_probs=ablate_neg_probs_hist,
                receiver_positions=recv_pos_hist, sender_positions=sender_pos_hist,
                pre_receiver_positions=pre_recv_pos_hist,
                pre_target_usable=pre_target_usable_hist,
                pre_target_A=pre_target_A_hist, pre_target_M=pre_target_M_hist,
                receiver_target_distance=target_dist_hist,
                post_receiver_target_distance=post_target_dist_hist,
                reward_total=reward_total_hist, reward_harvest=reward_harvest_hist,
                reward_recovery=reward_recovery_hist, reward_survival=reward_survival_hist,
                reward_degradation=reward_degradation_hist,
                target_usable=target_usable_hist,
                target_A=target_A_hist, target_M=target_M_hist, target_D=target_D_hist,
                target_B=target_B_hist, target_S=target_S_hist,
                target_resource=target_resource_hist,
                at_target=at_target_hist,
                harvest_at_target=harvest_at_target_hist,
                harvest_at_usable_target=harvest_at_usable_target_hist,
            )
            rec_out = {
                "arm": arm, "dataset": dataset, "training_seed": training_seed,
                "distance": distance, "config_id": cid,
                "eval_rng_seed": int(seed_base + config_index),
                "checkpoint": str(ckpt_path.relative_to(OUT)),
                "checkpoint_sha256": ckpt_sha,
                "raw_file": str(raw_file.relative_to(OUT)),
                "raw_file_sha256": _sha256_file(raw_file),
                "total_reward": total,
                "survival_reward": survival,
                "harvest_reward": harvest_r,
                "recovery_reward": recovery,
                "degradation_reward": degradation,
                "degradation_cost": max(0.0, -degradation),
                "harvest_steps": harvest_steps,
                "harvest_frequency": harvest_steps / float(HORIZON),
                "harvest_at_target_steps": harvest_at_target_steps,
                "harvest_at_unusable_target_steps": harvest_at_unusable_target_steps,
                "harvest_at_usable_target_steps": harvest_at_usable_target_steps,
                "harvest_at_target_reward": harvest_at_target_reward,
                "harvest_at_usable_target_reward": harvest_at_usable_target_reward,
                "harvest_away_reward": harvest_away_reward,
                "at_target_steps": at_target_steps,
                "at_target_usable_steps": at_target_usable_steps,
                "at_target_unusable_steps": at_target_unusable_steps,
                "max_consecutive_usable_target_occupancy": _max_run_boolean(at_target_hist & target_usable_hist),
                "max_consecutive_target_occupancy": _max_run_boolean(at_target_hist),
                "eligible_steps": eligible_steps,
                "target_occupancy_rate": at_target_steps / float(HORIZON),
                "target_occupancy_usable_rate": at_target_usable_steps / float(HORIZON),
                "harvest_rate_at_usable_target": (harvest_at_usable_target_steps / float(at_target_usable_steps))
                if at_target_usable_steps else None,
                "harvest_rate_at_unusable_target": (harvest_at_unusable_target_steps / float(at_target_unusable_steps))
                if at_target_unusable_steps else None,
                "discovered": discovered,
                "first_discovery_step": first_discovery_step,
                "first_eligible_step": first_eligible_step,
                "first_target_occupancy_step": first_target_occupancy_step,
                "first_usable_target_occupancy_step": first_usable_target_occupancy_step,
                "first_harvest_at_target_step": first_harvest_at_target_step,
                "first_successful_harvest_step": first_successful_harvest_step,
                "false_discovery_episode": false_discovery_episode,
                "false_discovery_target_steps": false_discovery_target_steps,
                "moves_attempted": moves_attempted,
                "moves_effective": moves_effective,
                "distance_travelled_manhattan": distance_travelled,
                "action_counts": action_counts,
                "ablate_zero_action_counts": ablate_zero_action_counts,
                "ablate_negative_action_counts": ablate_neg_action_counts,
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
                "initial_target_resource": initial_target_resource,
                "final_target_resource": final_target_resource,
                "target_resource_depletion": initial_target_resource - final_target_resource,
                "min_target_resource": float(np.min(target_resource_hist)),
                "target_usable_steps": int(np.sum(target_usable_hist)),
                "pre_target_usable_steps": int(np.sum(pre_target_usable_hist)),
                "checkpoint_metadata_arm": ckpt_meta.get("arm"),
                "checkpoint_metadata_seed": ckpt_meta.get("training_seed"),
            }
            episode_records.append(rec_out)
        except Exception as exc:
            errors.append({
                "arm": arm, "dataset": dataset, "training_seed": training_seed,
                "config_id": cid, "error": f"{type(exc).__name__}: {exc}",
            })

    record = {
        "artifact": "STAGE5_SPATIAL_INTERVENTION_EVALUATION_RECORD",
        "version": "1.0", "arm": arm, "dataset": dataset,
        "training_seed": training_seed, "distance": distance,
        "evaluation_source": source, "eval_seed_base": seed_base,
        "checkpoint": str(ckpt_path.relative_to(OUT)),
        "checkpoint_sha256": ckpt_sha,
        "episodes": episode_records, "errors": errors,
        "complete": bool(len(episode_records) == len(cids) and not errors),
        "wall_seconds": float(time.time() - t_start),
    }
    rec_path = OUT / "raw" / "eval_records" / arm / dataset / f"seed{training_seed}.json"
    rec_path.parent.mkdir(parents=True, exist_ok=True)
    rec_path.write_text(json.dumps(record, indent=2) + "\n")
    # Verify checkpoint was untouched by evaluation.
    ckpt_unchanged = bool(_sha256_file(ckpt_path) == ckpt_sha)
    return {
        "arm": arm, "dataset": dataset, "training_seed": training_seed,
        "complete": record["complete"], "n_episodes": len(episode_records),
        "errors": errors, "record_path": str(rec_path.relative_to(OUT)),
        "wall_seconds": record["wall_seconds"],
        "checkpoint_unchanged": ckpt_unchanged,
    }


def main():
    t0 = time.time()
    jobs = [(arm, dataset, seed) for arm in ARMS for dataset in DATASETS
            for seed in EXPERIMENT_SEEDS]
    workers = min(4, mp.cpu_count())
    print(f"Evaluation jobs={len(jobs)} workers={workers}", flush=True)
    results = []
    with mp.Pool(processes=workers, initializer=_init_worker) as pool:
        for i, res in enumerate(pool.imap_unordered(evaluate_run, jobs)):
            results.append(res)
            print(f"  done {i+1}/{len(jobs)} arm={res['arm']} dataset={res['dataset']} "
                  f"seed={res['training_seed']} complete={res['complete']} "
                  f"eps={res['n_episodes']} wall={res['wall_seconds']:.1f}s "
                  f"elapsed={time.time()-t0:.1f}s", flush=True)
    results.sort(key=lambda r: (r["arm"], r["dataset"], r["training_seed"]))
    summary = {
        "artifact": "STAGE5_SPATIAL_INTERVENTION_EVALUATION_SUMMARY",
        "arms": ARMS, "datasets": DATASETS, "seeds": EXPERIMENT_SEEDS,
        "eval_seed_bases": {
            "original_C1_C8_d6": EVAL_SEED_BASE,
            "original_C1_C8_d3": EVAL_SEED_BASE,
            "heldout_C1v_C8v_d6": EVAL_VALIDATION_SEED_BASE,
        },
        "runs": results,
        "complete_runs": int(sum(1 for r in results if r["complete"])),
        "total_runs": len(jobs),
        "all_checkpoints_unchanged": bool(all(r.get("checkpoint_unchanged", False) for r in results)),
        "wall_seconds": float(time.time() - t0),
    }
    dst = OUT / "raw" / "eval_summary.json"
    dst.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Wrote {dst} in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
