"""Matched deterministic evaluation for A/B/C/D usability-information intervention."""
from __future__ import annotations

import os
os.environ.setdefault("NUMBA_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("NUMBA_CACHE_DIR", "/tmp/opencode/numba_cache")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

import argparse
import multiprocessing as mp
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
from stage5_pilot_v2.config import validation_configs_from_train  # noqa: E402
from stage5.env_wrapper import load_configs  # noqa: E402
from experiment_code.common import (  # noqa: E402
    CONDITIONS, CONDITION_ORDER, EXPERIMENT_SEEDS, HORIZON, REWARD_MODE,
    VALIDATION_CONFIG_IDS, load_c_marginal, sha256_file, write_json,
)
from experiment_code.run_training import get_configs, get_snapshots  # noqa: E402
from experiment_code.usability_env import UsabilityInformationEpisode  # noqa: E402
from experiment_code.usability_receiver import UsabilityReceiverPolicy  # noqa: E402
from experiment_code.accounting import account_trace  # noqa: E402


def evaluate_run(condition_key: str, training_seed: int,
                 distance: int = 6) -> Dict[str, Any]:
    if condition_key not in CONDITIONS:
        raise ValueError(condition_key)
    spec = CONDITIONS[condition_key]
    training_seed = int(training_seed)
    t0 = time.time()
    torch.set_num_threads(1)
    ckpt_path = OUT / "checkpoints" / condition_key / f"seed{training_seed}.pt"
    policy, meta = UsabilityReceiverPolicy.load_checkpoint(ckpt_path, seed=training_seed)
    configs = get_configs("validation")
    snaps = get_snapshots("validation", int(distance))
    c_rate = float(load_c_marginal()["p_train_environment_only"]) \
        if condition_key == "C_SHUFFLED_USABILITY_CONTROL" else None
    seed_root = OUT / "raw_results" / condition_key / f"seed{training_seed}"
    raw_dir = seed_root / "eval_episodes"
    raw_dir.mkdir(parents=True, exist_ok=True)
    episodes: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []

    for cid in sorted(VALIDATION_CONFIG_IDS):
        try:
            c = configs[cid]
            ep = UsabilityInformationEpisode(
                condition_key, c, int(distance), snaps[cid],
                np.random.RandomState(0), reward_mode=REWARD_MODE,
                split="validation", training_seed=training_seed,
                c_marginal_rate=c_rate,
            )
            initial_target_state = ep.target_state()
            initial_target_resource = ep.target_resource()
            obs_dim = int(ep.obs_dim)
            obs_trace = np.zeros((HORIZON, obs_dim), dtype=np.float32)
            prob_trace = np.zeros((HORIZON, 6), dtype=np.float32)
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
            target_resource_trace = np.zeros(HORIZON, dtype=np.float32)
            action_counts = {int(a): 0 for a in range(6)}

            for h in range(HORIZON):
                obs_raw = ep.observe()
                action, _, _ = policy.act(obs_raw, deterministic=True)
                _, probs = policy.action_probs(obs_raw)
                # action_probs argmax must equal deterministic policy action
                if int(np.argmax(probs)) != int(action):
                    raise RuntimeError(
                        f"argmax mismatch at step {h}: act={action}, probs_argmax={int(np.argmax(probs))}")
                reward, info = ep.step(int(action))
                rec = info["record"]
                obs_trace[h] = obs_raw
                prob_trace[h] = probs
                act_trace[h] = int(action)
                pre_pos[h] = info["pre_pos_r"]
                post_pos[h] = info["post_pos_r"]
                rew_obj[h] = float(reward)
                rew_orig[h] = float(info["reward_original"])
                harv_cred[h] = float(info["harvest_credited"])
                harv_orig[h] = float(info["harvest_original"])
                rec_rew[h] = float(rec["recovery"])
                surv_rew[h] = float(rec["survival"])
                degr_rew[h] = float(rec["degradation"])
                shape_rew[h] = float(info.get("shaping_reward", 0.0))
                pre_tu[h] = bool(info["pre_target_usable"])
                post_tu[h] = bool(info["post_target_usable"])
                pre_A[h] = float(info["target_pre"][0])
                pre_M[h] = float(info["target_pre"][1])
                post_A[h] = float(info["target_post"][0])
                post_M[h] = float(info["target_post"][1])
                feature_trace[h] = float(info["obs_usability_feature"])
                target_resource_trace[h] = ep.target_resource()
                action_counts[int(action)] = action_counts.get(int(action), 0) + 1

            acc = account_trace(
                target=c["target"], pre_positions=pre_pos, post_positions=post_pos,
                actions=act_trace, pre_target_usable=pre_tu, post_target_usable=post_tu,
                pre_target_A=pre_A, pre_target_M=pre_M,
                post_target_A=post_A, post_target_M=post_M,
                harvest_original=harv_orig, harvest_credited=harv_cred,
                reward_objective=rew_obj, reward_original=rew_orig,
                recovery_reward=rec_rew, survival_reward=surv_rew,
                degradation_reward=degr_rew, shaping_reward=shape_rew,
            )
            raw_file = raw_dir / f"validation_d{int(distance)}_{cid}.npz"
            np.savez_compressed(
                raw_file,
                obs_input=obs_trace, action_probs=prob_trace, actions=act_trace,
                receiver_positions_pre=pre_pos, receiver_positions_post=post_pos,
                reward_objective=rew_obj, reward_original=rew_orig,
                harvest_credited=harv_cred, harvest_original=harv_orig,
                reward_recovery=rec_rew, reward_survival=surv_rew,
                reward_degradation=degr_rew, shaping_reward=shape_rew,
                pre_target_usable=pre_tu, post_target_usable=post_tu,
                target_usable=post_tu,
                target_pre_A=pre_A, target_pre_M=pre_M,
                target_post_A=post_A, target_post_M=post_M,
                target_resource=target_resource_trace,
                obs_usability_feature=feature_trace,
                harvest_selected=(act_trace == 0),
                harvest_at_target_pre=(act_trace == 0) & (pre_pos[:, 0] == int(c["target"][0]))
                    & (pre_pos[:, 1] == int(c["target"][1])),
                harvest_at_usable_target_pre=(act_trace == 0) & (pre_pos[:, 0] == int(c["target"][0]))
                    & (pre_pos[:, 1] == int(c["target"][1])) & pre_tu,
            )
            final_target_state = ep.target_state()
            final_target_resource = ep.target_resource()
            # Explicit per-episode event summaries from the same accounting function.
            episodes.append({
                "condition": condition_key, "training_seed": training_seed,
                "config_kind": "validation", "distance": int(distance),
                "config_id": cid, "reward_mode": REWARD_MODE,
                "raw_file": str(raw_file.relative_to(OUT)),
                "raw_file_sha256": sha256_file(raw_file),
                "accounting": acc,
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
                "initial_target_resource": initial_target_resource,
                "final_target_resource": final_target_resource,
            })
        except Exception as exc:
            errors.append({"config_id": cid, "error": f"{type(exc).__name__}: {exc}"})

    record = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_EVALUATION_RECORD",
        "version": "1.0", "condition": condition_key,
        "condition_spec": spec, "training_seed": training_seed,
        "config_kind": "validation", "distance": int(distance),
        "reward_mode": REWARD_MODE,
        "checkpoint": str(ckpt_path.relative_to(OUT)),
        "checkpoint_sha256": sha256_file(ckpt_path),
        "c_marginal_rate": c_rate,
        "episodes": episodes, "errors": errors,
        "complete": bool(len(episodes) == len(VALIDATION_CONFIG_IDS) and not errors),
        "wall_seconds": float(time.time() - t0),
    }
    write_json(seed_root / "eval_record.json", record)
    return record


def _init_worker() -> None:
    init_production_backend()
    torch.set_num_threads(1)


def _eval_job(job: Tuple[str, int]) -> Dict[str, Any]:
    condition_key, seed = job
    return evaluate_run(condition_key, int(seed))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--conditions", default=",".join(CONDITION_ORDER))
    ap.add_argument("--seeds", default=",".join(str(s) for s in EXPERIMENT_SEEDS))
    ap.add_argument("--distance", type=int, default=6)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    conditions = [c.strip() for c in args.conditions.split(",") if c.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip()]
    jobs = [(c, s) for c in conditions for s in seeds]
    t0 = time.time()
    print(f"Evaluation jobs={len(jobs)} workers={args.workers}", flush=True)
    records: List[Dict[str, Any]] = []
    if args.workers <= 1:
        _init_worker()
        for job in jobs:
            r = _eval_job(job)
            records.append(r)
            print(f"done {len(records)}/{len(jobs)} {r['condition']} seed{r['training_seed']} complete={r['complete']} wall={r['wall_seconds']:.1f}s", flush=True)
    else:
        ctx = mp.get_context("spawn")
        with ctx.Pool(processes=int(args.workers), initializer=_init_worker) as pool:
            for r in pool.imap_unordered(_eval_job, jobs):
                records.append(r)
                print(f"done {len(records)}/{len(jobs)} {r['condition']} seed{r['training_seed']} "
                      f"complete={r['complete']} wall={r['wall_seconds']:.1f}s elapsed={time.time()-t0:.1f}s", flush=True)
    order = {c: i for i, c in enumerate(conditions)}
    records.sort(key=lambda r: (order.get(r["condition"], 999), r["training_seed"]))
    # Build compact summary (without full episode event dictionaries duplicated).
    summary = {
        "artifact": "STAGE5_USABILITY_INTERVENTION_EVALUATION_SUMMARY",
        "version": "1.0", "conditions": conditions, "seeds": seeds,
        "distance": int(args.distance),
        "runs": [{
            "condition": r["condition"], "training_seed": r["training_seed"],
            "complete": r["complete"], "errors": r["errors"],
            "checkpoint": r["checkpoint"], "checkpoint_sha256": r["checkpoint_sha256"],
            "wall_seconds": r["wall_seconds"],
            "episodes": r["episodes"],
        } for r in records],
        "complete_runs": int(sum(1 for r in records if r["complete"])),
        "total_runs": len(jobs),
        "wall_seconds": float(time.time() - t0),
    }
    write_json(OUT / "raw_results" / "evaluation_summary.json", summary)
    print(f"Wrote evaluation summary in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
