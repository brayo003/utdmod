"""Shared read-only reconstruction utilities for the Stage 5 spatial
observability / temporal inference audit.

All measurements use only the original deterministic A_H1 evaluation trajectories
(results/stage5_eval_raw/A_H1), their evaluation records, the frozen Stage 5
checkpoints, and the registered stage4 configs.  Target positions and target
states are used only offline for measurement and scoring; they are never used as
agent inputs in any predictor.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
AUDIT = HERE.parent
RAW = AUDIT / "raw"
RESEARCH_ROOT = AUDIT.parents[2]  # .../multi_agent/comprehensive_resolution
WORK = RESEARCH_ROOT

if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.scalar_observation_wrapper import (  # noqa: E402
    HARVEST,
    MOVE_E,
    MOVE_N,
    MOVE_S,
    MOVE_W,
    REST,
)

SEEDS = [951001, 951002, 951003, 951004, 951005, 951006, 951007, 951008]
DISTANCES = [6, 3]
CONFIG_IDS = [f"C{i}" for i in range(1, 9)]
HORIZON = 800
OBS_DIM = 32
BLOCK_SIZE = 6

# Production UTD block order (self, N, S, W, E) and cell offset (dx, dy).
LOCAL_OFFSETS = [(0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)]
BLOCK_NAMES = ["self", "N", "S", "W", "E"]
ACTION_NAMES = {0: "HARVEST", 1: "REST", 2: "MOVE_N", 3: "MOVE_S", 4: "MOVE_E", 5: "MOVE_W"}
# Neighbour block b (1..4) -> action that moves receiver onto that cell.
BLOCK_APPROACH_ACTION = {1: MOVE_N, 2: MOVE_S, 3: MOVE_W, 4: MOVE_E}
ACTION_DELTA = {
    HARVEST: (0, 0),
    REST: (0, 0),
    MOVE_N: (0, -1),
    MOVE_S: (0, 1),
    MOVE_E: (1, 0),
    MOVE_W: (-1, 0),
}
MOVE_ACTIONS = [MOVE_N, MOVE_S, MOVE_E, MOVE_W]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_configs() -> Dict[str, Dict[str, Any]]:
    man = json.load(open(WORK / "manifests/stage4_execution_manifest.json"))
    return {c["id"]: c for c in man["configurations"]}


def episode_key(seed: int, distance: int, config_id: str) -> str:
    return f"seed{seed}_d{distance}_{config_id}"


def iter_episodes():
    for seed in SEEDS:
        for distance in DISTANCES:
            rec_path = WORK / f"results/stage5_eval_records/A_H1/seed{seed}_d{distance}.json"
            rec = json.load(open(rec_path))
            by_cid = {e["config_id"]: e for e in rec["episodes"]}
            for config_id in CONFIG_IDS:
                raw_path = WORK / f"results/stage5_eval_raw/A_H1/seed{seed}/d{distance}_{config_id}.npz"
                yield seed, distance, config_id, rec_path, raw_path, rec, by_cid[config_id]


def reconstruct_dataset(save: bool = True) -> Dict[str, Any]:
    """Reconstruct all per-decision-step fields and frozen-policy probabilities.

    Decision-time (pre-step) state conventions:
      pre_pos[0] = registered start position; pre_pos[h] = receiver_positions[h-1]
      pre target state [0] = eval record initial_target_state; [h] = target_*[h-1]
      pre_usable = pre_A < 0.01 and pre_M > 0.1 (verified identical to shifted
                   recorded target_usable / initial state; 0 mismatches / 102400)
    """
    import torch

    from stage5.receiver import ReceiverPolicy

    torch.set_num_threads(1)
    configs = load_configs()

    n_eps = len(SEEDS) * len(DISTANCES) * len(CONFIG_IDS)
    n_steps = n_eps * HORIZON
    cols: Dict[str, np.ndarray] = {
        "seed": np.empty(n_steps, dtype=np.int32),
        "distance": np.empty(n_steps, dtype=np.int16),
        "config_idx": np.empty(n_steps, dtype=np.int16),
        "step": np.empty(n_steps, dtype=np.int16),  # 1-based decision step
        "pre_x": np.empty(n_steps, dtype=np.int16),
        "pre_y": np.empty(n_steps, dtype=np.int16),
        "post_x": np.empty(n_steps, dtype=np.int16),
        "post_y": np.empty(n_steps, dtype=np.int16),
        "target_x": np.empty(n_steps, dtype=np.int16),
        "target_y": np.empty(n_steps, dtype=np.int16),
        "pre_A": np.empty(n_steps, dtype=np.float64),
        "pre_M": np.empty(n_steps, dtype=np.float64),
        "pre_usable": np.empty(n_steps, dtype=bool),
        "in_window": np.empty(n_steps, dtype=bool),
        "block": np.empty(n_steps, dtype=np.int8),  # -1 outside
        "distance_manhattan": np.empty(n_steps, dtype=np.int16),
        "obs_target_A": np.full(n_steps, np.nan, dtype=np.float32),
        "obs_target_M": np.full(n_steps, np.nan, dtype=np.float32),
        "norm_inv_A": np.full(n_steps, np.nan, dtype=np.float64),
        "norm_inv_M": np.full(n_steps, np.nan, dtype=np.float64),
        "norm_zA": np.full(n_steps, np.nan, dtype=np.float32),
        "norm_zM": np.full(n_steps, np.nan, dtype=np.float32),
        "raw_rule_pred": np.empty(n_steps, dtype=bool),
        "norm_rule_pred": np.empty(n_steps, dtype=bool),
        "action": np.empty(n_steps, dtype=np.int8),
        "policy_probs": np.empty((n_steps, 6), dtype=np.float32),
        "obs": np.empty((n_steps, OBS_DIM), dtype=np.float32),
        "movement_class": np.empty(n_steps, dtype=np.int8),  # 0 stationary, 1 toward, -1 away
        "post_dist_manhattan": np.empty(n_steps, dtype=np.int16),
    }
    episodes: List[Dict[str, Any]] = []
    action_mismatch = 0
    max_abs_A_err = 0.0
    max_abs_M_err = 0.0
    in_window_match_A_M = 0
    in_window_total = 0
    usable_threshold_mismatch = 0
    checkpoint_hashes: Dict[str, str] = {}

    policy_cache = {}
    offset = 0
    for seed, distance, config_id, rec_path, raw_path, rec, ep_rec in iter_episodes():
        if seed not in policy_cache:
            ck_path = WORK / "results/stage5_checkpoints/A_H1" / f"seed{seed}.pt"
            policy, meta = ReceiverPolicy.load_checkpoint(ck_path, seed=seed)
            policy.actor.eval()
            policy_cache[seed] = policy
            checkpoint_hashes[f"seed{seed}"] = sha256_file(ck_path)
        policy = policy_cache[seed]
        cfg = configs[config_id]
        target = tuple(int(x) for x in cfg["target"])
        start = tuple(int(x) for x in cfg[f"start_distance_{distance}"])
        data = np.load(raw_path)
        obs = data["obs_input"].astype(np.float32)
        actions = data["actions"].astype(np.int8)
        post_pos = data["receiver_positions"].astype(np.int16)
        tA = data["target_A"].astype(np.float64)
        tM = data["target_M"].astype(np.float64)
        t_usable = data["target_usable"].astype(bool)
        n = obs.shape[0]
        assert n == HORIZON

        pre_A = np.empty(n, dtype=np.float64)
        pre_M = np.empty(n, dtype=np.float64)
        pre_usable = np.empty(n, dtype=bool)
        pre_pos = np.empty((n, 2), dtype=np.int16)
        pre_A[0] = float(ep_rec["initial_target_state"]["A"])
        pre_M[0] = float(ep_rec["initial_target_state"]["M"])
        pre_usable[0] = bool(pre_A[0] < 0.01 and pre_M[0] > 0.1)
        pre_pos[0] = start
        if n > 1:
            pre_A[1:] = tA[:-1]
            pre_M[1:] = tM[:-1]
            pre_usable[1:] = t_usable[:-1]
            pre_pos[1:] = post_pos[:-1]

        # Verify reconstructed threshold matches recorded initial/post-usable semantics.
        thresh_usable = (pre_A < 0.01) & (pre_M > 0.1)
        usable_threshold_mismatch += int(np.sum(thresh_usable != pre_usable))

        with torch.no_grad():
            obs_norm = policy.normalizer.normalize(obs)
            logits = policy.actor(torch.tensor(obs_norm, dtype=torch.float32))
            probs = torch.softmax(logits, dim=-1).numpy().astype(np.float32)
            pred = probs.argmax(axis=1).astype(np.int8)
        action_mismatch += int(np.sum(pred != actions))
        mean = policy.normalizer.mean().astype(np.float64)
        std = policy.normalizer.std().astype(np.float64)

        sl = slice(offset, offset + n)
        cols["seed"][sl] = seed
        cols["distance"][sl] = distance
        cols["config_idx"][sl] = int(config_id[1:])
        cols["step"][sl] = np.arange(1, n + 1, dtype=np.int16)
        cols["pre_x"][sl] = pre_pos[:, 0]
        cols["pre_y"][sl] = pre_pos[:, 1]
        cols["post_x"][sl] = post_pos[:, 0]
        cols["post_y"][sl] = post_pos[:, 1]
        cols["target_x"][sl] = target[0]
        cols["target_y"][sl] = target[1]
        cols["pre_A"][sl] = pre_A
        cols["pre_M"][sl] = pre_M
        cols["pre_usable"][sl] = pre_usable
        cols["obs"][sl] = obs
        cols["action"][sl] = actions
        cols["policy_probs"][sl] = probs
        cols["raw_rule_pred"][sl] = False
        cols["norm_rule_pred"][sl] = False

        dx = target[0] - pre_pos[:, 0]
        dy = target[1] - pre_pos[:, 1]
        dist = np.abs(dx) + np.abs(dy)
        in_window = np.zeros(n, dtype=bool)
        block = np.full(n, -1, dtype=np.int8)
        for h in range(n):
            off = (int(dx[h]), int(dy[h]))
            if off in LOCAL_OFFSETS:
                b = LOCAL_OFFSETS.index(off)
                in_window[h] = True
                block[h] = b
                in_window_total += 1
                a_obs = float(obs[h, b * BLOCK_SIZE + 0])
                m_obs = float(obs[h, b * BLOCK_SIZE + 1])
                # Policy-visible normalized values and inverse reconstruction.
                za = float(obs_norm[h, b * BLOCK_SIZE + 0])
                zm = float(obs_norm[h, b * BLOCK_SIZE + 1])
                invA = za * std[b * BLOCK_SIZE + 0] + mean[b * BLOCK_SIZE + 0]
                invM = zm * std[b * BLOCK_SIZE + 1] + mean[b * BLOCK_SIZE + 1]
                cols["obs_target_A"][offset + h] = a_obs
                cols["obs_target_M"][offset + h] = m_obs
                cols["norm_zA"][offset + h] = za
                cols["norm_zM"][offset + h] = zm
                cols["norm_inv_A"][offset + h] = invA
                cols["norm_inv_M"][offset + h] = invM
                raw_pred = bool(a_obs < 0.01 and m_obs > 0.1)
                norm_pred = bool(invA < 0.01 and invM > 0.1)
                cols["raw_rule_pred"][offset + h] = raw_pred
                cols["norm_rule_pred"][offset + h] = norm_pred
                max_abs_A_err = max(max_abs_A_err, abs(a_obs - float(np.float32(pre_A[h]))))
                max_abs_M_err = max(max_abs_M_err, abs(m_obs - float(np.float32(pre_M[h]))))
                if a_obs == float(np.float32(pre_A[h])) and m_obs == float(np.float32(pre_M[h])):
                    in_window_match_A_M += 1
        cols["in_window"][sl] = in_window
        cols["block"][sl] = block
        cols["distance_manhattan"][sl] = dist
        post_dist = np.abs(target[0] - post_pos[:, 0]) + np.abs(target[1] - post_pos[:, 1])
        cols["post_dist_manhattan"][sl] = post_dist
        move_cls = np.zeros(n, dtype=np.int8)
        diff = post_dist - dist
        move_cls[diff < 0] = 1
        move_cls[diff > 0] = -1
        cols["movement_class"][sl] = move_cls

        episodes.append({
            "episode_key": episode_key(seed, distance, config_id),
            "seed": seed,
            "distance": distance,
            "config_id": config_id,
            "target": list(target),
            "start": list(start),
            "n_steps": int(n),
            "raw_file": str(raw_path.relative_to(RESEARCH_ROOT)),
            "raw_file_sha256": sha256_file(raw_path),
            "record_file": str(rec_path.relative_to(RESEARCH_ROOT)),
            "record_file_sha256": sha256_file(rec_path),
            "initial_target_state": ep_rec.get("initial_target_state"),
            "initial_target_resource": ep_rec.get("initial_target_resource"),
            "checkpoint_file": f"results/stage5_checkpoints/A_H1/seed{seed}.pt",
            "checkpoint_sha256": checkpoint_hashes[f"seed{seed}"],
            "recorded_summary": {
                k: ep_rec.get(k)
                for k in (
                    "total_reward", "harvest_reward", "recovery_reward",
                    "survival_reward", "degradation_reward", "eligible_steps",
                    "at_target_steps", "harvest_at_target_steps",
                    "harvest_at_usable_target_steps", "discovered",
                    "first_discovery_step", "first_eligible_step",
                    "false_discovery_episode", "false_discovery_target_steps",
                    "harvest_at_usable_target_reward", "harvest_away_reward",
                )
            },
        })
        offset += n

    assert offset == n_steps
    validations = {
        "episode_count": n_eps,
        "step_count": n_steps,
        "policy_argmax_action_mismatches": int(action_mismatch),
        "max_abs_target_block_obs_A_error_vs_pre_target_A": float(max_abs_A_err),
        "max_abs_target_block_obs_M_error_vs_pre_target_M": float(max_abs_M_err),
        "in_window_steps_with_exact_float32_A_and_M_match": int(in_window_match_A_M),
        "in_window_steps_total": int(in_window_total),
        "pre_usable_threshold_vs_recorded_shift_mismatches": int(usable_threshold_mismatch),
        "checkpoint_sha256": checkpoint_hashes,
    }

    if save:
        RAW.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(RAW / "derived_steps.npz", **cols)
        with open(RAW / "derived_episodes.json", "w") as f:
            json.dump({
                "dataset": {
                    "condition": "A_H1",
                    "seeds": SEEDS,
                    "distances": DISTANCES,
                    "configs": CONFIG_IDS,
                    "episodes": n_eps,
                    "steps_per_episode": HORIZON,
                    "total_decision_steps": n_steps,
                    "source_raw_root": "results/stage5_eval_raw/A_H1",
                    "source_record_root": "results/stage5_eval_records/A_H1",
                    "checkpoint_root": "results/stage5_checkpoints/A_H1",
                },
                "validations": validations,
                "episodes": episodes,
            }, f, indent=2)
    return {"columns": cols, "episodes": episodes, "validations": validations}


def load_derived() -> Tuple[Dict[str, np.ndarray], Dict[str, Any]]:
    z = np.load(RAW / "derived_steps.npz")
    cols = {k: z[k] for k in z.files}
    meta = json.load(open(RAW / "derived_episodes.json"))
    return cols, meta
