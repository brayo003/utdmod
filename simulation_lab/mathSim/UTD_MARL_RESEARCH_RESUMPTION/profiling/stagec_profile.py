#!/usr/bin/env python3
"""
stagec_profile.py — READ-ONLY performance breakdown of the frozen Stage C path.
================================================================================

Answers: "where does the ~136-300 ms per environment step actually go?"

This script MODIFIES NO FROZEN FILE. It instruments the existing execution path at
runtime via monkeypatching (each wrapper calls the original untouched callable), so the
measured run is the real, unmodified training path.

Buckets measured
----------------
  substrate_evolution      Grid.integrate  (the java_faithful_substrate port)
  observation_construction FaithfulMARLEnv._obs_all  (32-dim obs build)
  env_bookkeeping          env.step total MINUS substrate MINUS observation
                           (movement resolve, harvest, resource-regen loop, rewards)
  ppo_select_action        PPOAgent.select_action      (rollout actor fwd + sample)
  ppo_critic_rollout       PPOCritic.forward OUTSIDE update (rollout value fwd)
  ppo_update               PPOAgent.update             (fwd + backward + Adam, all epochs)
  evaluation               stagec_harness.evaluate_run (whole frozen eval, 1 flavour pass)
  serialization_checkpoint torch.save of the full resumable snapshot (per checkpoint)

Run
---
  OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python stagec_profile.py --episodes 2 --grid 32
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
import time

import numpy as np

# The bundle scripts/ dir holds BYTE-IDENTICAL copies of the frozen scientific modules
# (java_faithful_substrate 52bacdac…, faithful_marl_env e06d3878…,
#  ppo_architecture 24b6b1c2…) PLUS the checkpointed trainer. Profiling these copies is
# profiling the exact frozen code (identity is re-verified below and reported).
_HERE = os.path.dirname(os.path.abspath(__file__))
_BUNDLE_SCRIPTS = os.path.normpath(
    os.path.join(_HERE, "..", "UTD_STAGE_C_CALIBRATION", "scripts"))
_BUNDLE_ML = os.path.join(_BUNDLE_SCRIPTS, "MARL_LEARNING")
for _p in (_BUNDLE_SCRIPTS, _BUNDLE_ML):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import torch  # noqa: E402

import java_faithful_substrate as sub  # noqa: E402
import faithful_marl_env as fme  # noqa: E402
import ppo_architecture as ppo  # noqa: E402
from ppo_architecture import PPOAgent, PPOCritic  # noqa: E402
import stagec_harness as H  # noqa: E402
from stagec_ckpt_harness import train_run_ckpt  # noqa: E402

FROZEN_EXPECT = {
    "java_faithful_substrate.py": "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5",
    "faithful_marl_env.py": "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377",
    "ppo_architecture.py": "24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9",
}


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def frozen_identity_check():
    got = {
        "java_faithful_substrate.py": _sha256(sub.__file__),
        "faithful_marl_env.py": _sha256(fme.__file__),
        "ppo_architecture.py": _sha256(ppo.__file__),
    }
    ok = all(got[k] == FROZEN_EXPECT[k] for k in FROZEN_EXPECT)
    return {"ok": ok, "observed": got, "expected": dict(FROZEN_EXPECT)}

# ---------------------------------------------------------------- accumulators
T: dict[str, float] = {}
C: dict[str, int] = {}
_STATE = {"in_update": False}


def tick(key, dt):
    T[key] = T.get(key, 0.0) + dt


def inc(key, n=1):
    C[key] = C.get(key, 0) + n


def reset_counters():
    T.clear()
    C.clear()


# ---------------------------------------------------------------- instrumentation
def install():
    orig_integrate = sub.Grid.integrate

    def integrate_timed(self, *a, **k):
        t = time.perf_counter()
        r = orig_integrate(self, *a, **k)
        tick("substrate_evolution", time.perf_counter() - t)
        inc("substrate_calls")
        return r

    sub.Grid.integrate = integrate_timed

    orig_obs_all = fme.FaithfulMARLEnv._obs_all

    def obs_all_timed(self, *a, **k):
        t = time.perf_counter()
        r = orig_obs_all(self, *a, **k)
        tick("observation_construction", time.perf_counter() - t)
        return r

    fme.FaithfulMARLEnv._obs_all = obs_all_timed

    orig_step = fme.FaithfulMARLEnv.step

    def step_timed(self, *a, **k):
        t = time.perf_counter()
        r = orig_step(self, *a, **k)
        tick("env_step_total", time.perf_counter() - t)
        inc("env_steps")
        return r

    fme.FaithfulMARLEnv.step = step_timed

    orig_select = PPOAgent.select_action

    def select_timed(self, *a, **k):
        t = time.perf_counter()
        r = orig_select(self, *a, **k)
        tick("ppo_select_action", time.perf_counter() - t)
        inc("select_calls")
        return r

    PPOAgent.select_action = select_timed

    orig_critic = PPOCritic.forward

    def critic_timed(self, *a, **k):
        if _STATE["in_update"]:
            return orig_critic(self, *a, **k)
        t = time.perf_counter()
        r = orig_critic(self, *a, **k)
        tick("ppo_critic_rollout", time.perf_counter() - t)
        return r

    PPOCritic.forward = critic_timed

    orig_update = PPOAgent.update

    def update_timed(self, *a, **k):
        _STATE["in_update"] = True
        t = time.perf_counter()
        try:
            return orig_update(self, *a, **k)
        finally:
            tick("ppo_update", time.perf_counter() - t)
            _STATE["in_update"] = False
            inc("updates")

    PPOAgent.update = update_timed


def _pct(x, total):
    return 0.0 if total <= 0 else 100.0 * x / total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=2, help="training episodes to profile")
    ap.add_argument("--grid", type=int, default=32)
    ap.add_argument("--eval-episodes", type=int, default=2)
    ap.add_argument("--arm", default="B_full")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    torch.set_num_threads(1)
    install()

    grid = (args.grid, args.grid)
    budget = args.episodes * 500

    # ---------------- phase 1: training -------------------------------
    reset_counters()
    tmpdir = tempfile.mkdtemp(prefix="utd_prof_")

    def on_ckpt(snap, done):
        p = os.path.join(tmpdir, f"ckpt_{done}.pt")
        t = time.perf_counter()
        torch.save({"meta": {"probe": True}, "state": snap}, p)
        tick("serialization_checkpoint", time.perf_counter() - t)
        inc("checkpoints")
        os.remove(p)

    wall_t0 = time.perf_counter()
    agents, env, eps_done = train_run_ckpt(
        args.arm, 0, budget_steps=budget, grid_size=grid,
        on_checkpoint=on_ckpt, ckpt_every=1)
    wall_train = time.perf_counter() - wall_t0

    steps = C.get("env_steps", 0)
    n_select = C.get("select_calls", 0)
    n_updates = C.get("updates", 0)
    n_ckpts = C.get("checkpoints", 0)
    substrate = T.get("substrate_evolution", 0.0)
    obs = T.get("observation_construction", 0.0)
    env_total = T.get("env_step_total", 0.0)
    env_book = max(0.0, env_total - substrate - obs)
    ppo_sel = T.get("ppo_select_action", 0.0)
    ppo_cri = T.get("ppo_critic_rollout", 0.0)
    ppo_upd = T.get("ppo_update", 0.0)
    ser = T.get("serialization_checkpoint", 0.0)
    accounted = substrate + obs + env_book + ppo_sel + ppo_cri + ppo_upd + ser

    # ---------------- phase 2: evaluation -----------------------------
    reset_counters()
    et0 = time.perf_counter()
    H.evaluate_run(agents, args.arm, eval_seed=1000,
                   eval_episodes=args.eval_episodes, grid_size=grid)
    wall_eval = time.perf_counter() - et0
    eval_steps = C.get("env_steps", 0)

    # ---------------- report ------------------------------------------
    def ms(x):
        return round(1000.0 * x, 3)

    def per_step(x):
        return x / steps if steps else 0.0

    buckets = [
        ("substrate_evolution", substrate),
        ("observation_construction", obs),
        ("env_bookkeeping", env_book),
        ("ppo_select_action", ppo_sel),
        ("ppo_critic_rollout", ppo_cri),
        ("ppo_update", ppo_upd),
        ("serialization_checkpoint", ser),
    ]
    breakdown = {k: {"total_s": round(v, 4), "ms_per_step": ms(per_step(v)),
                     "pct_of_wall": round(_pct(v, wall_train), 2)} for k, v in buckets}

    extrapolated = {}
    if steps:
        full = 100_000
        per_step_wall = wall_train / steps
        extrapolated = {
            "wall_train_per_step_ms": ms(per_step_wall),
            "full_run_100k_core_s": round(per_step_wall * full, 1),
            "full_run_100k_core_h": round(per_step_wall * full / 3600.0, 2),
            "eval_2ep_wall_s": round(wall_eval, 2),
            "eval_10ep_est_wall_s": round(wall_eval / max(1, eval_steps) * 500 * 10, 1)
            if eval_steps else None,
            "full_run_plus_eval_h": None,
        }
        if eval_steps:
            extrapolated["full_run_plus_eval_h"] = round(
                per_step_wall * full / 3600.0 + (wall_eval / eval_steps) * 500 * 10 / 3600.0, 2)

    report = {
        "kind": "STAGE C READ-ONLY PERFORMANCE BREAKDOWN",
        "CONFIRMATORY": False,
        "frozen_source_modified": False,
        "frozen_identity": frozen_identity_check(),
        "arm": args.arm,
        "grid": list(grid),
        "threads": torch.get_num_threads(),
        "training": {
            "episodes": args.episodes, "env_steps": steps,
            "wall_s": round(wall_train, 2),
            "per_step_wall_ms": ms(wall_train / steps) if steps else None,
            "n_select_calls": n_select,
            "n_updates": n_updates,
            "n_checkpoints": n_ckpts,
            "accounted_s": round(accounted, 4),
            "accounted_pct": round(_pct(accounted, wall_train), 2),
        },
        "breakdown": breakdown,
        "evaluation": {
            "eval_episodes": args.eval_episodes, "env_steps": eval_steps,
            "wall_s": round(wall_eval, 2),
            "per_step_wall_ms": ms(wall_eval / eval_steps) if eval_steps else None,
            "substrate_ms_per_step": ms(T.get("substrate_evolution", 0.0) / eval_steps)
            if eval_steps else None,
            "obs_ms_per_step": ms(T.get("observation_construction", 0.0) / eval_steps)
            if eval_steps else None,
        },
        "extrapolation": extrapolated,
    }

    print(json.dumps({k: report[k] for k in
                      ("kind", "arm", "grid", "threads", "frozen_identity",
                       "training", "extrapolation")},
                     indent=2, default=str))
    print("\n--- per-step breakdown (ms) and share of wall ---")
    for k, v in sorted(buckets, key=lambda kv: -kv[1]):
        print(f"{k:28s} {ms(per_step(v)):8.3f} ms/step   {_pct(v, wall_train):6.2f}% of wall")

    if args.out:
        with open(args.out, "w") as f:
            json.dump(report, f, indent=2)
        print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
