"""
multi_agent/b5_1_direct_m/b51_train.py
======================================
B5.1 receiver training driver (check.txt §6, §12).

WHAT IT TRAINS (and what it does NOT)
-------------------------------------
* Trains **Arm A** (direct-M receiver, `obs_mode="full"`) and **Arm B** (resource-only
  control receiver, `obs_mode="resource_only"`) **independently**, from a **matched
  initialisation**, under the **identical** task reward, sender, schedule and seed mapping.
  The only difference between the arms is whether the receiver observes M.
* Does **NOT** run under Stage I.  Stage I stops after the positive-control probe and
  preflight (check.txt §11).  Executing this driver is a Stage II action.

REGISTERED PROTOCOL
-------------------
* Object of learning: receiver PPO on its own ordinary task reward; scripted sender ACTIVE.
* Environment: B5.1 Arm A substrate (`substrate_mode="shared"`, `coupling="real"`), registered
  W2 {kappa_cap=0.5, kappa_regen=1.0, M_ref=0.05}.
* Budget: `TRAIN_EPS=300`, `STEPS=800`, seeds `{700..705}`; held-out `{800..802}`.
  PPO `epochs=4`, `mini_batch_size=128`, frozen `PPO_KW` (no tuning).
* Deposit target: randomized per episode over the opportunity lattice (dedicated stream).
* Receiver starts: frozen 8-compass cyclic `F.TRAIN_STARTS` (`e mod 8`).
* Initialisation: `ma_sender.make_pb_receiver(policy_seed=seed, init_seed=seed)` — the SAME
  frozen transfer-and-extend init for both arms, so any A/B difference is attributable to
  the observation mode alone.

SATURATION GUARD (§6)
---------------------
The B5 receiver saturated to ~98% HARVEST.  Training records HARVEST fraction, entropy,
movement frequency, spatial coverage, distinct visited cells and yield each episode, and
FLAGS a receiver whose trailing HARVEST fraction is ~constant.  A **preregistered training
correction** is documented but NOT auto-applied (see `CORRECTION`); applying it is a new
registration, never a silent post-hoc tuning of the evaluation policy.

Atomic checkpoint + progress persistence; a valid completed artifact is never overwritten.
READ-ONLY w.r.t. every frozen source.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
import multiprocessing as mp

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    TRAIN_SEEDS, TRAIN_EPS, STEPS, OBS_DIM, N_ACTIONS, B51_NP_BASE, W2,
    write_json_atomic, finite,
)
import b51_obs_adapter as OA  # noqa: E402
import b51_sender as SND  # noqa: E402
import ma_runner as R  # noqa: E402
import ma_sender as MS  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
from faithful_marl_env import HARVEST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402
from ppo_architecture import RolloutBuffer  # noqa: E402

import torch  # noqa: E402
from torch.distributions import Categorical  # noqa: E402

EPOCHS = 4
MINIBATCH = 128
OUTDIR_DEFAULT = os.path.join(_HERE, "b51_train_runs")

# Arm -> receiver observation mode (the ONLY between-arm difference).
ARMS = {"A": "full", "B": "resource_only"}

MOVES = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)

# Preregistered saturation-correction (documented, NOT auto-applied).
CORRECTION = {
    "trigger": "trailing HARVEST fraction > 0.95 (near-constant harvesting)",
    "type": "entropy_coef_bump",
    "entropy_coef": 0.05,
    "action": ("register as a NEW arm and retrain; never tune the frozen evaluation policy "
               "after seeing outcomes"),
    "auto_applied": False,
}


# ---------------------------------------------------------------------------- io
def _save_actor_atomic(path: str, policy, meta: dict) -> None:
    tmp = path + ".tmp"
    torch.save({"actor": policy.actor.state_dict(), "meta": meta}, tmp)
    os.replace(tmp, path)


def _ckpt_paths(outdir: str, arm: str, seed: int):
    return (os.path.join(outdir, f"b51_{arm}_seed{seed}.pt"),
            os.path.join(outdir, f"b51_{arm}_seed{seed}.progress.json"))


# ---------------------------------------------------------------------------- env / policy
def _build_env(arm: str, seed: int):
    return OA.make_b51_env("A", seed=seed, obs_mode=ARMS[arm], scramble_m_obs=False)


def _build_receiver(seed: int):
    """Matched transfer-and-extend 6-action init (identical for Arms A and B)."""
    policy, meta = MS.make_pb_receiver(policy_seed=seed, init_seed=seed)
    return policy, 6, None, meta


def _l2_actor_delta(init_state: dict, policy) -> float:
    s = 0.0
    for k, v in policy.actor.state_dict().items():
        s += float(((v.detach().cpu() - init_state[k]) ** 2).sum())
    return float(np.sqrt(s))


# ---------------------------------------------------------------------------- rollout
def _rollout(env, policy, snap, target, start_receiver, seed, ep_key,
             n_actions, train: bool):
    """Sender = scripted (on `target`); receiver = policy.  Returns (metrics, buffer|None)."""
    sender, receiver = R.assign_roles(False)             # sender=0, receiver=1
    positions = [None, None]
    positions[sender] = tuple(target)
    positions[receiver] = tuple(start_receiver)
    obs = R.restore_episode_two(env, snap, positions, seed, ep_key)
    ctl = MS.ScriptedSender(target)
    buf = (RolloutBuffer(OBS_DIM, n_actions, STEPS, gamma=F.PPO_KW["gamma"],
                         lam=F.PPO_KW["lam"], estimator="gae") if train else None)

    a_counts = np.zeros(n_actions, dtype=np.int64)
    rh = rec = tot = yld = 0.0
    harvest_steps = move_steps = sender_harvests = 0
    ent_sum = 0.0
    visited = set()

    for t in range(STEPS):
        a_send = ctl.act(env.pos[sender])
        if a_send == HARVEST:
            sender_harvests += 1
        with torch.no_grad():
            logits = policy.actor(obs[receiver])
            ent_sum += float(Categorical(logits=logits).entropy())
            if train:
                a_raw, logp = policy.select_action(obs[receiver])
                val = float(policy.critic(obs[receiver]).reshape(-1)[0].item())
            else:
                a_raw = int(torch.argmax(logits).item())
                logp, val = 0.0, 0.0
        a_rec = int(a_raw)                               # native 6-action head (no map)
        if a_rec == HARVEST:
            harvest_steps += 1
        if a_rec in MOVES:
            move_steps += 1

        prev = obs
        act = [None, None]
        act[sender] = a_send
        act[receiver] = a_rec
        obs, rews, dones, _ = env.step(act)
        visited.add(tuple(int(v) for v in env.pos[receiver]))

        r = [x for x in env.last_records if x["agent"] == receiver][0]
        rh += float(r["harvest"])
        rec += float(r["recovery"])
        tot += float(r["total"])
        yld += float(r["yield"])
        a_counts[a_raw] += 1

        if buf is not None:
            buf.add(prev[receiver], a_raw, logp, float(rews[receiver]), val,
                    done=False, truncated=bool(dones[receiver]),
                    agent_id=receiver, episode_id=ep_key)

    dist = (a_counts / float(STEPS)).tolist()
    metrics = {
        "target": [int(target[0]), int(target[1])],
        "start": [int(start_receiver[0]), int(start_receiver[1])],
        "steps": STEPS,
        "r_harvest": rh, "r_recovery": rec, "r_total": tot, "yield_sum": yld,
        "harvest_actions": int(harvest_steps),
        "harvest_fraction": float(harvest_steps) / float(STEPS),
        "move_actions": int(move_steps),
        "move_fraction": float(move_steps) / float(STEPS),
        "action_counts": a_counts.tolist(),
        "action_distribution": dist,
        "distinct_cells": int(len(visited)),
        "spatial_coverage": float(len(visited)) / float(STEPS),
        "entropy_mean": ent_sum / STEPS,
        "sender_harvests": int(sender_harvests),
    }
    return metrics, buf


# ---------------------------------------------------------------------------- train
def train_one(arm: str, seed: int, outdir: str, train_eps: int = TRAIN_EPS) -> dict:
    """Fine-tune one (arm, seed).  Atomic per-episode persistence; never overwrites a
    completed artifact.  Resumable: a `.progress.json` is replayed for metrics only.

    NOTE: full mid-run *resume* (loading a partial policy) is intentionally NOT enabled;
    the registered unit is a completed run.  A crashed run is re-run from scratch.
    """
    assert arm in ARMS, arm
    os.makedirs(outdir, exist_ok=True)
    ckpt_path, prog_path = _ckpt_paths(outdir, arm, seed)
    if os.path.exists(ckpt_path):
        return {"arm": arm, "seed": seed, "status": "exists", "checkpoint": ckpt_path}

    t0 = time.time()
    try:
        R.configure_runtime()
        np.random.seed(B51_NP_BASE + int(seed))
        snap, snap_h = F.build_snapshot()

        policy, n_actions, _amap, meta = _build_receiver(seed)
        init_state = {k: v.detach().cpu().clone() for k, v in policy.actor.state_dict().items()}
        env = _build_env(arm, seed)

        episodes = []
        for e in range(train_eps):
            target = SND.training_target(seed, e)
            start = F.TRAIN_STARTS[e % len(F.TRAIN_STARTS)]
            m, buf = _rollout(env, policy, snap, target, start, seed, e,
                              n_actions, train=True)
            upd = policy.update(buf, epochs=EPOCHS, mini_batch_size=MINIBATCH)
            m["episode"] = e
            m["weight_delta"] = _l2_actor_delta(init_state, policy)
            m["update"] = upd
            episodes.append(m)
            write_json_atomic(prog_path, {
                "arm": arm, "obs_mode": ARMS[arm], "seed": seed,
                "snapshot_hash": snap_h, "n_actions": n_actions,
                "identity": meta.get("identity"), "done_episodes": e + 1,
                "episodes": episodes})

        saturation = _saturation_flags(episodes)
        _save_actor_atomic(ckpt_path, policy, {
            **{k: v for k, v in meta.items()},
            "trained": True, "train_eps": train_eps, "seed": seed, "arm": arm,
            "obs_mode": ARMS[arm], "snapshot_hash": snap_h,
            "saturation": saturation})
        peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        return {"arm": arm, "seed": seed, "status": "completed",
                "checkpoint": ckpt_path, "progress": prog_path,
                "obs_mode": ARMS[arm], "n_actions": n_actions,
                "identity": meta.get("identity"), "snapshot_hash": snap_h,
                "saturation": saturation,
                "wall_seconds": round(time.time() - t0, 1),
                "peak_rss_mb": round(peak_mb, 1),
                "steps_per_s": round(train_eps * STEPS / max(1e-9, time.time() - t0), 1)}
    except Exception:
        return {"arm": arm, "seed": seed, "status": "error",
                "error": traceback.format_exc()}


def _saturation_flags(episodes, window: int = 20, harv_thresh: float = 0.95,
                      ent_thresh: float = 0.05) -> dict:
    """Flag a receiver that has converged to near-constant HARVEST (§6)."""
    if not episodes:
        return {"saturated": False, "reason": "no episodes"}
    k = max(1, min(window, len(episodes)))
    tail = episodes[-k:]
    harv = float(np.mean([e["harvest_fraction"] for e in tail]))
    ent = float(np.mean([e["entropy_mean"] for e in tail]))
    mv = float(np.mean([e["move_fraction"] for e in tail]))
    saturated = bool(harv >= harv_thresh and ent <= ent_thresh)
    return {"saturated": saturated, "trailing_harvest_fraction": harv,
            "trailing_entropy": ent, "trailing_move_fraction": mv,
            "window": k, "harvest_threshold": harv_thresh, "entropy_threshold": ent_thresh,
            "flagged": "constant-HARVEST receiver" if saturated else "ok"}


# ---------------------------------------------------------------------------- CLI
def _run_matrix(outdir: str, workers: int, arms=None, seeds=None):
    arms = arms or list(ARMS)
    seeds = seeds or TRAIN_SEEDS
    jobs = [(a, s) for a in arms for s in seeds]
    ctx = mp.get_context("spawn")
    results = []
    with ProcessPoolExecutor(max_workers=max(1, workers), mp_context=ctx) as ex:
        futs = {ex.submit(train_one, a, s, outdir): (a, s) for a, s in jobs}
        for fut in as_completed(futs):
            a, s = futs[fut]
            try:
                r = fut.result()
            except Exception:
                r = {"arm": a, "seed": s, "status": "error", "error": traceback.format_exc()}
            results.append(r)
            print(f"[b51-train] arm={a} seed={s} status={r.get('status')} "
                  f"wall={r.get('wall_seconds')}s", flush=True)
    return results


def main():
    ap = argparse.ArgumentParser(description="B5.1 receiver training driver (§6) — Stage II only")
    ap.add_argument("--mode", choices=["train", "smoke"], default="train")
    ap.add_argument("--outdir", default=OUTDIR_DEFAULT)
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--train-eps", type=int, default=TRAIN_EPS)
    ap.add_argument("--arms", nargs="*", default=None)
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    args = ap.parse_args()

    if args.mode == "smoke":
        r = train_one("A", TRAIN_SEEDS[0], os.path.join(args.outdir, "_smoke"), train_eps=2)
        print(json.dumps(r, indent=2, default=str)[:2000])
        return
    res = _run_matrix(args.outdir, args.workers, args.arms, args.seeds)
    n_ok = sum(1 for r in res if r.get("status") in ("completed", "exists"))
    print(f"[b51-train] done: {n_ok}/{len(res)} ok -> {args.outdir}", flush=True)


if __name__ == "__main__":
    main()
