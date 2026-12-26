"""Direct class-level semantic validation of the isolated corrected pipeline.

Runs the original Stage5Episode and CorrectedMemoryEpisode on identical frozen
snapshots/actions and verifies exact non-memory equality, M representation
mapping, action mapping, and unchanged environment dynamics.
"""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import json
import sys
import time
from pathlib import Path
import numpy as np
import torch

HERE = Path(__file__).resolve().parent
OUT = HERE.parent
WORK = OUT.parents[2]
for p in (str(WORK), str(OUT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from preflight.common import init_production_backend  # noqa: E402
from stage5.env_wrapper import Stage5Episode, load_configs, load_snapshots_file  # noqa: E402
from stage5.receiver import ReceiverPolicy  # noqa: E402
from stage5.constants import PPO_CONFIG  # noqa: E402
from preflight.scalar_observation_wrapper import (  # noqa: E402
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
)
from code.common import (  # noqa: E402
    FRAME_DIM, LOCAL_CELL_OFFSETS, MEMORY_OFFSET_IN_BLOCK, M_INDICES_H1,
    NON_M_INDICES_H1, PRIMARY_REPRESENTATION, corrected_memory_transform,
)
from code.corrected_env import CorrectedMemoryEpisode  # noqa: E402
from code.corrected_receiver import CorrectedMemoryReceiverPolicy  # noqa: E402


def main():
    t0 = time.time()
    init_production_backend()
    torch.set_num_threads(1)
    seed = 951001
    distance = 6
    cid = "C1"
    cfg = load_configs()[cid]
    snap = load_snapshots_file(distance)[cid]
    raw = np.load(WORK / "results/stage5_eval_raw/A_H1" /
                  f"seed{seed}" / f"d{distance}_{cid}.npz")
    actions = raw["actions"].astype(np.int64)
    rng1 = np.random.RandomState(0)
    rng2 = np.random.RandomState(0)
    ep_orig = Stage5Episode(cfg, distance, "A_H1", snap, rng1)
    ep_corr = CorrectedMemoryEpisode(cfg, distance, snap, rng2, PRIMARY_REPRESENTATION)

    ckpt_path = WORK / "results/stage5_checkpoints/A_H1" / f"seed{seed}.pt"
    orig_policy, _ = ReceiverPolicy.load_checkpoint(ckpt_path, seed=seed)
    corr_policy = CorrectedMemoryReceiverPolicy(
        obs_dim=FRAME_DIM, seed=seed, representation=PRIMARY_REPRESENTATION,
        hidden_dim=int(PPO_CONFIG["hidden_dim"]), n_actions=int(PPO_CONFIG["n_actions"]),
        lr=float(PPO_CONFIG["lr"]), gamma=float(PPO_CONFIG["gamma"]),
        lam=float(PPO_CONFIG["lam"]), clip_epsilon=float(PPO_CONFIG["clip_epsilon"]),
        entropy_coeff=float(PPO_CONFIG["entropy_coeff"]),
        value_coeff=float(PPO_CONFIG["value_coeff"]),
        grad_clip=float(PPO_CONFIG["grad_clip"]),
    )
    ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    corr_policy.normalizer.load_state_dict(ck["normalizer"])

    non_m = list(NON_M_INDICES_H1)
    m_idx = list(M_INDICES_H1)
    stats = {
        "episode": {"seed": seed, "distance": distance, "config_id": cid, "steps": 800},
        "observation_dim_original": int(ep_orig.obs_dim),
        "observation_dim_corrected": int(ep_corr.obs_dim),
        "observation_dim_equal": bool(ep_orig.obs_dim == ep_corr.obs_dim == 32),
        "memory_indices": m_idx,
        "non_memory_indices": non_m,
        "block_order": ["self", "N", "S", "W", "E"],
        "field_order_within_block": ["activation", "memory", "fieldDepth", "baseline",
                                    "structuralResistance", "resource_norm"],
        "position_normalised_indices": [30, 31],
        "raw_nonm_mismatch_steps": 0,
        "raw_nonm_values_checked": 0,
        "corrected_expected_m_mismatch_values": 0,
        "corrected_m_values_checked": 0,
        "normalized_nonm_mismatch_values": 0,
        "normalized_nonm_values_checked": 0,
        "normalized_corrected_m_equals_raw_corrected_mismatch": 0,
        "original_policy_deterministic_action_mismatch_steps": 0,
        "corrected_policy_action_in_valid_range": True,
        "corrected_policy_actions_sampled": [],
        "environment_state_mismatch_checks": 0,
        "environment_state_checked_steps": 0,
        "final_environment_state_exact_equal": None,
        "action_constants": {
            "HARVEST": int(HARVEST), "REST": int(REST), "MOVE_N": int(MOVE_N),
            "MOVE_S": int(MOVE_S), "MOVE_E": int(MOVE_E), "MOVE_W": int(MOVE_W),
        },
        "corrected_policy_n_actions": int(corr_policy.n_actions),
        "original_policy_n_actions": int(orig_policy.n_actions),
    }
    for h in range(800):
        obs_o = ep_orig.observe()
        obs_c = ep_corr.observe()
        # raw non-memory equality
        if not np.array_equal(obs_o[non_m], obs_c[non_m]):
            stats["raw_nonm_mismatch_steps"] += 1
        stats["raw_nonm_values_checked"] += len(non_m)
        # expected corrected M from exact grid state at receiver pre-step position
        rx, ry = int(ep_corr.env.pos[1][0]), int(ep_corr.env.pos[1][1])
        exp = np.zeros(5, dtype=np.float32)
        for b, (dx, dy) in enumerate(LOCAL_CELL_OFFSETS):
            cx, cy = rx + dx, ry + dy
            val = 0.0 if not (0 <= cx < 32 and 0 <= cy < 32) else float(
                ep_corr.env.grid.states[(cx, cy)].memory)
            exp[b] = corrected_memory_transform(np.asarray([val], dtype=np.float64),
                                               PRIMARY_REPRESENTATION)[0]
        stats["corrected_m_values_checked"] += 5
        stats["corrected_expected_m_mismatch_values"] += int(
            np.count_nonzero(obs_c[m_idx] != exp))
        # normalized outputs
        o_norm = orig_policy.normalizer.normalize(obs_o)
        c_norm = corr_policy.preprocess(obs_c)
        stats["normalized_nonm_values_checked"] += len(non_m)
        if not np.array_equal(o_norm[non_m], c_norm[non_m]):
            stats["normalized_nonm_mismatch_values"] += int(
                np.count_nonzero(o_norm[non_m] != c_norm[non_m]))
        if not np.array_equal(c_norm[m_idx], obs_c[m_idx]):
            stats["normalized_corrected_m_equals_raw_corrected_mismatch"] += int(
                np.count_nonzero(c_norm[m_idx] != obs_c[m_idx]))
        # action mapping: original deterministic action should reproduce logged action
        a_o, _, _ = orig_policy.act(obs_o, deterministic=True)
        if int(a_o) != int(actions[h]):
            stats["original_policy_deterministic_action_mismatch_steps"] += 1
        if h % 100 == 0:
            a_c, _, _ = corr_policy.act(obs_c, deterministic=True)
            stats["corrected_policy_actions_sampled"].append(int(a_c))
            if not (0 <= int(a_c) < 6):
                stats["corrected_policy_action_in_valid_range"] = False
        a = int(actions[h])
        ep_orig.step(a)
        ep_corr.step(a)
        if h % 100 == 0:
            stats["environment_state_checked_steps"] += 1
            if not np.array_equal(ep_orig.env.grid.state_matrix(),
                                  ep_corr.env.grid.state_matrix()):
                stats["environment_state_mismatch_checks"] += 1
    stats["final_environment_state_exact_equal"] = bool(np.array_equal(
        ep_orig.env.grid.state_matrix(), ep_corr.env.grid.state_matrix()))
    stats["final_receiver_positions_equal"] = bool(
        np.array_equal(np.asarray(ep_orig.env.pos), np.asarray(ep_corr.env.pos)))
    stats["final_resource_exact_equal"] = bool(np.array_equal(
        ep_orig.env.resource, ep_corr.env.resource))
    stats["semantics_pass"] = bool(
        stats["observation_dim_equal"]
        and stats["raw_nonm_mismatch_steps"] == 0
        and stats["corrected_expected_m_mismatch_values"] == 0
        and stats["normalized_nonm_mismatch_values"] == 0
        and stats["normalized_corrected_m_equals_raw_corrected_mismatch"] == 0
        and stats["original_policy_deterministic_action_mismatch_steps"] == 0
        and stats["corrected_policy_action_in_valid_range"]
        and stats["environment_state_mismatch_checks"] == 0
        and stats["final_environment_state_exact_equal"]
        and stats["final_receiver_positions_equal"]
        and stats["final_resource_exact_equal"]
        and stats["corrected_policy_n_actions"] == stats["original_policy_n_actions"] == 6
    )
    stats["wall_seconds"] = time.time() - t0
    dst = OUT / "raw" / "semantics_tests.json"
    dst.write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps({k: v for k, v in stats.items()
                      if k not in ("memory_indices", "non_memory_indices")}, indent=2))


if __name__ == "__main__":
    main()
