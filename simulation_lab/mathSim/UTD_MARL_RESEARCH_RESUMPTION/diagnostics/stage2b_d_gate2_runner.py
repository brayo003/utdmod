"""
stage2b_d_gate2_runner.py
=========================

Gate-2 **randomized-location** checkpointed training + fresh-process BLOCK driver for Stage 2b-D
(preregistration amendment Rev 4, §10).

WHY THIS FILE EXISTS
--------------------
The validated Gate-1 harness (``stage2b_d_ckpt_harness.py``) drives the fixed-centre
``stage2b_b_ppo.run_episode`` (``restore_episode`` hard-codes ``FARMER = CENTER`` and discovery uses
the fixed ``ARM_CELLS``).  Gate 2 requires a **per-episode drawn patch centre**.  This module
reproduces the SAME block/checkpoint/resume machinery as the Gate-1 harness, but replaces the
fixed-centre episode with ``stage2b_d_gate2_common.run_episode_g2`` at the registered deterministic
geometry ``geometry_for(seed, e)`` (§10.5) and measures discovery on the centre-relative patch cells
(§10.8).

BOUNDARIES
----------
No substrate equation, coefficient, reward, observation, action, hyperparameter, arm definition,
seed, episode budget or geometry value is defined or changed here beyond §10 of the
preregistration.  ``stage2b_b_ppo`` is imported UNMODIFIED; the checkpoint schema is unchanged
(§10.9: the geometry is a pure function of ``(seed, episodes_done)``).

RESUME
------
Identical contract to the Gate-1 harness: per block, restore the last valid episode-boundary
checkpoint, run only complete episodes, checkpoint atomically at the last boundary, write a block
record, exit.  The FULL registered episode budget is never reduced.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import resource
import sys
import time

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2b_b_ppo as B              # noqa: E402  registered harness, imported UNMODIFIED
import stage2b_d_ckpt as CKPT          # noqa: E402
import stage2b_d_gate2_common as G2    # noqa: E402

LATEST_CKPT = "latest.ckpt.pt"
DEFAULT_BLOCK_SECS = float(os.environ.get("STAGE2B_D_BLOCK_SECS", "570"))
DEFAULT_CEILING_S = float(os.environ.get("STAGE2B_D_CEILING_S", "600"))

# Trajectory fields compared for exact bit-identity across runs (Gate-2 adds the drawn centre).
TRAJ_FIELDS_G2 = (
    "episode", "centre", "start", "steps", "recovery", "eligible_steps", "steps_on_patch",
    "occupancy_ratio", "discovered", "time_to_discovery", "action_counts",
    "entropy_mean", "harvest_used", "initial_hash", "final_state_hash", "final_resource_hash",
)


# ------------------------------------------------------------------ helpers
def _peak_rss_mib() -> float:
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 1)


def mem_available_mib():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
    except Exception:
        pass
    return None


def traj_hash(train_records) -> str:
    import hashlib
    h = hashlib.sha256()
    for r in train_records:
        h.update(json.dumps({k: r.get(k) for k in TRAJ_FIELDS_G2},
                            sort_keys=True, default=str).encode())
    return h.hexdigest()


def agent_state_hashes(policy) -> dict:
    return {
        "actor": CKPT._sha_state_dict(policy.actor.state_dict()),
        "critic": CKPT._sha_state_dict(policy.critic.state_dict()),
        "actor_opt": CKPT._sha_optimizer_state(policy.actor_optimizer.state_dict()),
        "critic_opt": CKPT._sha_optimizer_state(policy.critic_optimizer.state_dict()),
    }


def _write_json_atomic(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


# ------------------------------------------------------------------ core training loop
def run_checkpointed_train_g2(arm, seed, target_eps, *, resume_state=None,
                              checkpoint_path=None, ckpt_every=1, block_secs=None,
                              max_new_episodes=None, snap=None, snap_h=None, snap_cache=None,
                              mirror_setup=True, verbose=False,
                              on_boundary=None, boundary_eps=None):
    """Gate-2 checkpointed training loop (mirror of ``stage2b_d_ckpt_harness.run_checkpointed_train``).

    The ONLY scientific difference from the Gate-1 harness is the per-episode geometry: the drawn
    centre/start are ``geometry_for(seed, e)`` (§10.5), identical across arms and reconstructible
    from ``(seed, episodes_done)`` on resume (§10.9).
    """
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    if snap is None or snap_h is None:
        snap, snap_h = B.build_snapshot()
    if snap_cache is None:
        snap_cache = G2.build_snap_cache(snap)

    np.random.seed(B.NP_BASE + 10 * int(seed) + B.ARM_IDX[arm])
    env = B.make_kind_env(arm, seed)
    policy = B.make_policy(seed)

    t0 = time.time()
    setup = {}
    start_ep = 0
    if resume_state is not None:
        setup["restore"] = CKPT.restore_into([policy], env, resume_state)
        start_ep = int(resume_state["progress"]["episodes_done"])
        if resume_state.get("snapshot_hash") != snap_h:
            raise CKPT.CheckpointIncompatible(
                f"snapshot hash mismatch: checkpoint {resume_state.get('snapshot_hash')} "
                f"!= run {snap_h}")
    elif mirror_setup:
        # Faithful mirror of the validated harness's pre-training integrity step.
        first_obs = B.restore_episode(env, snap, B.TRAIN_STARTS[0], seed, 900)
        setup["integrity"] = B.observation_integrity(env, arm, first_obs)
        setup["first_obs_state_hash"] = B._env_state_hash(env)
        setup["init_actor_hash"] = B._sha_module(policy.actor)
        setup["init_critic_hash"] = B._sha_module(policy.critic)

    boundary_set = set(int(x) for x in boundary_eps) if boundary_eps else set()
    train = []
    stop_reason = "complete"
    last_ckpt = None
    for e in range(start_ep, int(target_eps)):
        if block_secs is not None and (time.time() - t0) > float(block_secs):
            stop_reason = "ceiling"; break
        if max_new_episodes is not None and (e - start_ep) >= int(max_new_episodes):
            stop_reason = "quota"; break

        centre, offset = G2.geometry_for(seed, e)
        start = G2.start_for(centre, offset)
        r, buf = G2.run_episode_g2(env, policy, snap_cache[centre], centre, start, seed, e, "train")
        policy.update(buf, epochs=4, mini_batch_size=128)
        r["episode"] = e
        train.append(r)
        done = e + 1

        force = (block_secs is not None and (time.time() - t0) > float(block_secs))
        if checkpoint_path is not None and (done % int(ckpt_every) == 0
                                            or force or done == int(target_eps)):
            snap_obj = CKPT.snapshot([policy], env, done, arm, seed, snap_h, int(target_eps),
                                     note=f"boundary after episode {done}")
            CKPT.save_atomic(checkpoint_path, snap_obj)
            last_ckpt = CKPT.describe(snap_obj)
        if on_boundary is not None and done in boundary_set:
            on_boundary({"policy": policy, "env": env, "snap": snap, "snap_h": snap_h,
                         "snap_cache": snap_cache, "arm": arm, "seed": int(seed),
                         "episode": int(done)})
        if force:
            stop_reason = "ceiling"; break

    return {
        "arm": arm, "seed": int(seed), "target_eps": int(target_eps),
        "start_ep": int(start_ep), "episodes_done": int(start_ep + len(train)),
        "stop_reason": stop_reason, "wall_seconds": round(time.time() - t0, 3),
        "snapshot_hash": snap_h, "setup": setup, "train": train,
        "traj_hash": traj_hash(train),
        "final_agent_hashes": agent_state_hashes(policy),
        "final_state_hash": B._env_state_hash(env),
        "final_resource_hash": B._resource_hash(env),
        "numpy_rng_hash": CKPT.numpy_rng_hash(),
        "torch_rng_hash": CKPT.torch_rng_hash(),
        "env_episode_index": getattr(env, "_episode_index", None),
        "last_checkpoint": last_ckpt,
        "peak_rss_mib": _peak_rss_mib(),
        "policy": policy, "env": env, "snap": snap, "snap_cache": snap_cache,
    }


def _read_meta(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


# ------------------------------------------------------------------ CLI: one block (or reference)
def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2b-D Gate-2 randomized-centre block driver")
    ap.add_argument("--mode", choices=("reference", "block"), default="block")
    ap.add_argument("--arm", required=True, choices=list(B.ARMS))
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--target-eps", type=int, required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--block-secs", type=float, default=None)
    ap.add_argument("--ckpt-every", type=int, default=1)
    ap.add_argument("--max-new-episodes", type=int, default=None)
    ap.add_argument("--tag", default="run")
    ap.add_argument("--curve-eval", action="store_true",
                    help="evaluate the live policy at the registered curve checkpoints "
                         "(16/64/128/256/500) on E_prim and write curve_epNNNN.json artifacts")
    ap.add_argument("--curve-eps", default=None,
                    help="comma-separated override of curve checkpoint episodes (testing only)")
    ap.add_argument("--eval-outdir", default=None,
                    help="directory for curve artifacts (default: <outdir>/curve)")
    args = ap.parse_args(argv)

    outdir = os.path.abspath(args.outdir)
    os.makedirs(outdir, exist_ok=True)
    meta_path = os.path.join(outdir, "run_meta.json")
    ckpt_path = os.path.join(outdir, LATEST_CKPT)
    cfg_fp = CKPT.config_fingerprint()

    curve_cb, curve_eps = None, None
    if args.curve_eval:
        import stage2b_d_gate2_eval as GE2
        curve_eps = ([int(x) for x in args.curve_eps.split(",")] if args.curve_eps
                     else list(GE2.CURVE_EPS))
        curve_cb = GE2.make_curve_callback(
            os.path.abspath(args.eval_outdir or os.path.join(outdir, "curve")))

    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    t_start = time.time()
    snap, snap_h = B.build_snapshot()
    snap_cache = G2.build_snap_cache(snap)

    if args.mode == "reference":
        res = run_checkpointed_train_g2(args.arm, args.seed, args.target_eps, snap=snap,
                                        snap_h=snap_h, snap_cache=snap_cache,
                                        checkpoint_path=None, block_secs=None, mirror_setup=True,
                                        on_boundary=curve_cb, boundary_eps=curve_eps)
        rec = {
            "mode": "reference", "tag": args.tag, "arm": args.arm, "seed": args.seed,
            "target_eps": args.target_eps, "snapshot_hash": snap_h,
            "config_fingerprint": cfg_fp,
            "episodes_done": res["episodes_done"], "traj_hash": res["traj_hash"],
            "final_agent_hashes": res["final_agent_hashes"],
            "final_state_hash": res["final_state_hash"],
            "final_resource_hash": res["final_resource_hash"],
            "numpy_rng_hash": res["numpy_rng_hash"], "torch_rng_hash": res["torch_rng_hash"],
            "env_episode_index": res["env_episode_index"],
            "wall_seconds": round(res["wall_seconds"], 3),
            "process_wall_seconds": round(time.time() - t_start, 3),
            "peak_rss_mib": res["peak_rss_mib"], "mem_available_mib": mem_available_mib(),
            "train": res["train"],
        }
        _write_json_atomic(os.path.join(outdir, f"{args.tag}_reference.json"), rec)
        print(json.dumps({k: rec[k] for k in ("mode", "tag", "arm", "seed", "episodes_done",
                                              "traj_hash", "wall_seconds", "peak_rss_mib")}))
        return 0

    # ---------------- block mode ----------------
    meta = _read_meta(meta_path)
    if meta is None:
        meta = {"arm": args.arm, "seed": args.seed, "target_eps": args.target_eps,
                "config_fingerprint": cfg_fp, "snapshot_hash": snap_h,
                "schema_version": CKPT.SCHEMA_VERSION,
                "runner_sha16": G2.runner_sha16(),
                "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        _write_json_atomic(meta_path, meta)
    else:
        if (meta["arm"] != args.arm or int(meta["seed"]) != args.seed
                or meta["config_fingerprint"] != cfg_fp
                or meta["snapshot_hash"] != snap_h):
            raise CKPT.CheckpointIncompatible(
                f"run_meta mismatch: {meta} vs arm={args.arm} seed={args.seed} fp={cfg_fp} "
                f"snap={snap_h}")

    resume_state = CKPT.latest_valid(ckpt_path, expect_arm=args.arm, expect_seed=args.seed)
    start_ep = int(resume_state["progress"]["episodes_done"]) if resume_state else 0

    res = run_checkpointed_train_g2(args.arm, args.seed, args.target_eps,
                                    resume_state=resume_state, checkpoint_path=ckpt_path,
                                    ckpt_every=args.ckpt_every, block_secs=args.block_secs,
                                    max_new_episodes=args.max_new_episodes,
                                    snap=snap, snap_h=snap_h, snap_cache=snap_cache,
                                    mirror_setup=True, on_boundary=curve_cb,
                                    boundary_eps=curve_eps)

    blocks_dir = os.path.join(outdir, "blocks")
    os.makedirs(blocks_dir, exist_ok=True)
    block_index = len(glob.glob(os.path.join(blocks_dir, "block_*.json")))
    end_ep = res["episodes_done"]
    complete = end_ep >= args.target_eps
    block_rec = {
        "mode": "block", "tag": args.tag, "arm": args.arm, "seed": args.seed,
        "block_index": block_index, "start_episodes": start_ep, "end_episodes": end_ep,
        "episodes_completed": len(res["train"]), "stop_reason": res["stop_reason"],
        "resumed_from_checkpoint": resume_state is not None,
        "target_eps": args.target_eps, "snapshot_hash": snap_h, "config_fingerprint": cfg_fp,
        "env_episode_index": res["env_episode_index"],
        "numpy_rng_hash": res["numpy_rng_hash"], "torch_rng_hash": res["torch_rng_hash"],
        "final_agent_hashes": res["final_agent_hashes"],
        "final_state_hash": res["final_state_hash"],
        "final_resource_hash": res["final_resource_hash"],
        "traj_hash": res["traj_hash"],
        "wall_seconds": round(res["wall_seconds"], 3),
        "process_wall_seconds": round(time.time() - t_start, 3),
        "peak_rss_mib": res["peak_rss_mib"], "mem_available_mib": mem_available_mib(),
        "complete": complete, "setup": res["setup"], "train": res["train"],
    }
    _write_json_atomic(os.path.join(blocks_dir, f"block_{block_index:04d}.json"), block_rec)

    print(json.dumps({k: block_rec[k] for k in
                      ("mode", "block_index", "arm", "seed", "start_episodes", "end_episodes",
                       "episodes_completed", "stop_reason", "resumed_from_checkpoint",
                       "complete", "wall_seconds", "peak_rss_mib")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
