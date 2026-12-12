"""
stage2b_d_ckpt_harness.py
=========================

Episode-boundary CHECKPOINTED training harness and fresh-process BLOCK driver for Stage 2b-D.

WHY THIS FILE EXISTS
--------------------
`stage2b_b_ppo.run_job` is a monolithic loop: it only returns after the full 500-episode budget,
so an interruption loses all work.  This module reproduces the SAME per-episode loop (importing
`stage2b_b_ppo`, `faithful_marl_env`, `ppo_architecture`, `accelerated_substrate` and
`stagec_env` UNMODIFIED) with an episode-boundary checkpoint hook, and exposes a CLI whose single
invocation is exactly one resumable execution BLOCK.  No equation, coefficient, reward,
observation, action, hyperparameter, seed, geometry or episode budget is changed here.

DETERMINISM CONTRACT (why a resumed block continues bit-identically)
--------------------------------------------------------------------
Per episode the loop does, in order:
  1. `restore_episode`  — deterministic env reset + snapshot restore + `torch.manual_seed(...)`;
  2. `run_episode`      — forward / sample (torch RNG) / env.step;
  3. `policy.update`    — numpy-global-RNG minibatch permutation + deterministic tensor math.

Only the numpy global RNG carries information across an episode boundary (torch RNG is re-seeded
each episode).  The checkpoint therefore stores: the agents' actor/critic params + Adam states +
counters, the numpy global RNG, the torch global RNG, the completed-episode count, and the sham
env's `_episode_index`.  See `stage2b_d_ckpt.py` for the full state-completeness argument.

BLOCK SCHEDULING
----------------
Each execution block:
  * resumes from `latest.ckpt.pt` if a valid one exists;
  * executes ONLY complete episodes (the time/again quota is checked at episode boundaries);
  * stops before the session ceiling (default 570 s < 600 s);
  * saves a checkpoint atomically at the last completed episode boundary;
  * writes a block-specific execution record and exits cleanly.
The FULL registered episode budget is preserved; the ceiling is never used to reduce it.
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

import stage2b_b_ppo as B          # noqa: E402  registered harness, imported UNMODIFIED
import stage2b_d_ckpt as CKPT      # noqa: E402

LATEST_CKPT = "latest.ckpt.pt"
DEFAULT_BLOCK_SECS = float(os.environ.get("STAGE2B_D_BLOCK_SECS", "570"))
DEFAULT_CEILING_S = float(os.environ.get("STAGE2B_D_CEILING_S", "600"))

# Trajectory fields compared for exact bit-identity across runs (order fixed).
TRAJ_FIELDS = (
    "episode", "start", "steps", "recovery", "eligible_steps", "steps_on_patch",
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
    """Stable SHA-256 over the comparable fields of a training trajectory."""
    import hashlib
    h = hashlib.sha256()
    for r in train_records:
        h.update(json.dumps({k: r.get(k) for k in TRAJ_FIELDS},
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
def run_checkpointed_train(arm, seed, target_eps, *, resume_state=None,
                           checkpoint_path=None, ckpt_every=1, block_secs=None,
                           max_new_episodes=None, snap=None, snap_h=None,
                           mirror_setup=True, verbose=False,
                           on_boundary=None, boundary_eps=None):
    """Run training episodes with an episode-boundary checkpoint hook.

    Returns a dict containing the per-episode records executed by THIS call, the run's final
    agents/env, RNG hashes, and (when a checkpoint was requested) the last persisted boundary.
    The returned ``policy``/``env`` objects are live and must be stripped before JSON output.
    """
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    if snap is None or snap_h is None:
        snap, snap_h = B.build_snapshot()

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
        # Faithful mirror of run_job's pre-training integrity step (identical first_obs/hash).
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
        # Wall-clock ceiling is enforced ONLY at episode boundaries -> only complete episodes run.
        if block_secs is not None and (time.time() - t0) > float(block_secs):
            stop_reason = "ceiling"; break
        if max_new_episodes is not None and (e - start_ep) >= int(max_new_episodes):
            stop_reason = "quota"; break

        start = B.TRAIN_STARTS[e % len(B.TRAIN_STARTS)]
        r, buf = B.run_episode(env, policy, snap, start, seed, e, "train")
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
        # Curve-eval hook: invoked AFTER the boundary checkpoint is persisted, so the evaluated
        # policy is exactly the checkpointed one.  The callback runs under its own RNG guard and
        # its own env, so this never perturbs the training trajectory (see stage2b_d_gate1_eval).
        if on_boundary is not None and done in boundary_set:
            on_boundary({"policy": policy, "env": env, "snap": snap, "snap_h": snap_h,
                         "arm": arm, "seed": int(seed), "episode": int(done)})
        if force:
            stop_reason = "ceiling"; break

    return {
        "arm": arm,
        "seed": int(seed),
        "target_eps": int(target_eps),
        "start_ep": int(start_ep),
        "episodes_done": int(start_ep + len(train)),
        "stop_reason": stop_reason,
        "wall_seconds": round(time.time() - t0, 3),
        "snapshot_hash": snap_h,
        "setup": setup,
        "train": train,
        "traj_hash": traj_hash(train),
        "final_agent_hashes": agent_state_hashes(policy),
        "final_state_hash": B._env_state_hash(env),
        "final_resource_hash": B._resource_hash(env),
        "numpy_rng_hash": CKPT.numpy_rng_hash(),
        "torch_rng_hash": CKPT.torch_rng_hash(),
        "env_episode_index": getattr(env, "_episode_index", None),
        "last_checkpoint": last_ckpt,
        "peak_rss_mib": _peak_rss_mib(),
        "policy": policy,
        "env": env,
        "snap": snap,
    }


def _jsonable(result) -> dict:
    r = dict(result)
    for k in ("policy", "env", "snap"):
        r.pop(k, None)
    return r


# ------------------------------------------------------------------ run-record finalizer
def finalize_run(arm, seed, snap, snap_h, policy, env, train_records) -> dict:
    """Assemble a run-compatible record (integrity + initial + eval), mirroring run_job.

    ``initial`` (arm B only) is reconstructed from the deterministic initial policy
    `make_policy(seed)`; greedy episodes consume no RNG, so this is exact.  The torch RNG is
    saved/restored around the reconstruction so training state is untouched.
    """
    torch_state = torch.get_rng_state()
    integrity = B.observation_integrity(env, arm, B.restore_episode(
        env, snap, B.TRAIN_STARTS[0], seed, 900))
    initial = []
    if arm == "B":
        init_policy = B.make_policy(seed)
        for j, start in enumerate(B.EVAL_STARTS):
            r, _ = B.run_episode(env, init_policy, snap, start, seed, 500 + j, "greedy")
            r["eval_index"] = j
            initial.append(r)
    ev = []
    for j, start in enumerate(B.EVAL_STARTS):
        r, _ = B.run_episode(env, policy, snap, start, seed, 1000 + j, "greedy")
        r["eval_index"] = j
        ev.append(r)
    torch.set_rng_state(torch_state)
    return {
        "seed": int(seed), "arm": arm,
        "status": "completed" if len(train_records) >= 1 else "partial",
        "snapshot_hash": snap_h,
        "integrity": integrity,
        "train": train_records,
        "initial": initial,
        "eval": ev,
    }


# ------------------------------------------------------------------ CLI: one block (or reference)
def _read_meta(path):
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2b-D checkpointed training block driver")
    ap.add_argument("--mode", choices=("reference", "block"), default="block")
    ap.add_argument("--arm", required=True, choices=list(B.ARMS))
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--target-eps", type=int, required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--block-secs", type=float, default=None)
    ap.add_argument("--ckpt-every", type=int, default=1)
    ap.add_argument("--max-new-episodes", type=int, default=None)
    ap.add_argument("--tag", default="run")
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--curve-eval", action="store_true",
                    help="evaluate the live policy at registered curve checkpoints "
                         "(16/64/128/256/500) and write curve_epNNNN.json artifacts")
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
        import stage2b_d_gate1_eval as GE
        curve_eps = ([int(x) for x in args.curve_eps.split(",")] if args.curve_eps
                     else list(GE.CURVE_EPS))
        curve_cb = GE.make_curve_callback(
            os.path.abspath(args.eval_outdir or os.path.join(outdir, "curve")))

    # Activate the adopted accelerated backend BEFORE build_snapshot (mirrors run_job's ordering).
    # build_snapshot runs ~860 substrate steps; on the pure-Python reference Grid that dominates
    # process time, whereas acceleration is bit-identical and is the Stage C execution backend.
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    # ---- snapshot (rebuilt deterministically; asserted stable across blocks) ----
    t_start = time.time()
    snap, snap_h = B.build_snapshot()

    if args.mode == "reference":
        res = run_checkpointed_train(args.arm, args.seed, args.target_eps, snap=snap,
                                     snap_h=snap_h, checkpoint_path=None, block_secs=None,
                                     mirror_setup=True,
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

    res = run_checkpointed_train(args.arm, args.seed, args.target_eps, resume_state=resume_state,
                                 checkpoint_path=ckpt_path, ckpt_every=args.ckpt_every,
                                 block_secs=args.block_secs,
                                 max_new_episodes=args.max_new_episodes,
                                 snap=snap, snap_h=snap_h, mirror_setup=True,
                                 on_boundary=curve_cb, boundary_eps=curve_eps)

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
        "complete": complete,
        "setup": res["setup"],
        "train": res["train"],  # this block's episode records, for trajectory aggregation
    }
    _write_json_atomic(os.path.join(blocks_dir, f"block_{block_index:04d}.json"), block_rec)

    if complete and args.finalize:
        rec = finalize_run(args.arm, args.seed, snap, snap_h, res["policy"], res["env"],
                           res["train"])  # NOTE: only final block's train; blocks aggregate below
        rec["seed"] = args.seed
        rec["arm"] = args.arm
        _write_json_atomic(os.path.join(outdir, "final_block_finalize.json"),
                           {k: v for k, v in rec.items()})
    print(json.dumps({k: block_rec[k] for k in
                      ("mode", "block_index", "arm", "seed", "start_episodes", "end_episodes",
                       "episodes_completed", "stop_reason", "resumed_from_checkpoint",
                       "complete", "wall_seconds", "peak_rss_mib")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
