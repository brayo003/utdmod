"""
stage2b_d_gate1_eval.py
=======================

Gate-1 EVALUATION + DECISION machinery for Stage 2b-D (arm A learnability control).

WHY THIS FILE EXISTS
--------------------
The preregistration (STAGE2B_D_PREREGISTRATION.md §2) decides Gate 1 with three criteria that the
existing harness cannot produce, because `stage2b_b_ppo` evaluates the GREEDY policy only
(`argmax`; audit Finding 3.3):

  G1-a  A's *sampled-policy* eval recovery exceeds its *initial-policy* baseline AND the
        *random-policy* baseline, in >= 4/5 seeds.
  G1-b  A's sampled-policy discovery *rate* >= the calibrated blind-opportunity value for the
        chosen start distance, in >= 4/5 seeds.
  G1-c  mean recovery at the final checkpoint >= the 16-episode checkpoint (paired, same sign in
        >= 4/5 seeds).

This module adds, WITHOUT modifying any frozen source (`faithful_marl_env`, `ppo_architecture`,
`accelerated_substrate`, `stagec_env`, `stage2b_b_ppo`):

  * `rollout(...)`            — a no-update evaluation rollout, in SAMPLED or GREEDY mode;
  * `eval_set(...)`           — sampled + greedy evaluation over the registered eval starts;
  * `initial_baseline(...)`   — the untrained `make_policy(seed)` baseline (arm A included);
  * `random_policy_baseline`  — the blind random-walk baseline (wraps `stage2b_b_ppo`);
  * `write_curve_point(...)`  — a per-checkpoint (16/64/128/256/500) evaluation artifact;
  * `compute_gate1_decision`  — the G1-a / G1-b / G1-c adjudication exactly as written.

DETERMINISM / SIDE-EFFECT CONTRACT
----------------------------------
Evaluation must never perturb the training trajectory.  Sampling consumes the torch global RNG,
so every rollout runs inside `_rng_guard()`, which restores the numpy and torch RNG states on exit,
and seeds torch deterministically for the eval rollout itself.
"""

from __future__ import annotations

import contextlib
import json
import os
import sys

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2b_b_ppo as B          # noqa: E402  registered harness, imported UNMODIFIED

# Curated eval RNG base (distinct from ACTION_BASE=200000 so eval never collides with training).
EVAL_BASE = 600000

# Registered learning-curve checkpoints (preregistration §4).
CURVE_EPS = (16, 64, 128, 256, 500)


def _write_json_atomic(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


@contextlib.contextmanager
def _rng_guard():
    """Save/restore numpy-global and torch-global RNG so evaluation is side-effect free."""
    np_state = np.random.get_state()
    torch_state = torch.get_rng_state()
    try:
        yield
    finally:
        np.random.set_state(np_state)
        torch.set_rng_state(torch_state)


# ------------------------------------------------------------------ evaluation rollout
def rollout(env, policy, snap, start, seed, ep_key, mode, steps=None):
    """One no-update evaluation episode in SAMPLED or GREEDY mode.

    Returns the same record shape as `stage2b_b_ppo.run_episode` (minus train-only fields), so
    metrics are directly comparable to the registered training records.
    """
    assert mode in ("sampled", "greedy"), mode
    steps = int(steps if steps is not None else B.STEPS)

    with _rng_guard():
        obs = B.restore_episode(env, snap, start, seed, ep_key)
        torch.manual_seed(EVAL_BASE + 10_000 * int(seed) + int(ep_key))
        init_hash = B._env_state_hash(env)

        rec = 0.0
        elig = 0
        patch_steps = 0
        disc = None
        a_counts = np.zeros(5, dtype=np.int64)
        ent_sum = 0.0
        ent_n = 0
        harvest_used = 0

        for t in range(steps):
            with torch.no_grad():
                logits = policy.actor(obs[1])
                dist = torch.distributions.Categorical(logits=logits)
                ent = float(dist.entropy())
                if mode == "sampled":
                    a5 = int(dist.sample().item())
                else:
                    a5 = int(torch.argmax(logits).item())
            prev = obs
            env_act = [B.REST, B.ACT_MAP[a5]]
            if env_act[0] == B.HARVEST or env_act[1] == B.HARVEST:
                harvest_used += 1
            obs, _rews, _dones, _ = env.step(env_act)
            a_counts[a5] += 1
            ent_sum += ent
            ent_n += 1

            rec1 = [r for r in env.last_records if r["agent"] == 1][0]
            rec += float(rec1["recovery"])
            elig += int(rec1["recovery_eligible"])
            pos = env.pos[1]
            if pos in B.ARM_CELLS:
                patch_steps += 1
                if disc is None:
                    disc = t + 1
            _ = prev  # kept for parity with the training loop; not needed without a buffer

        return {
            "mode": mode,
            "start": [int(start[0]), int(start[1])],
            "steps": steps,
            "recovery": rec,
            "eligible_steps": int(elig),
            "steps_on_patch": int(patch_steps),
            "occupancy_ratio": (float(elig) / patch_steps) if patch_steps > 0 else 0.0,
            "discovered": disc is not None,
            "time_to_discovery": disc,
            "action_counts": a_counts.tolist(),
            "entropy_mean": (ent_sum / ent_n) if ent_n else 0.0,
            "harvest_used": int(harvest_used),
            "initial_hash": init_hash,
            "final_state_hash": B._env_state_hash(env),
            "final_resource_hash": B._resource_hash(env),
        }


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return float(np.mean(xs)) if xs else None


def summarize_eval(records):
    """Aggregate a list of eval records (mirrors stage2b_b_ppo.summarize_episodes)."""
    if not records:
        return None
    acts = np.sum([np.asarray(e["action_counts"]) for e in records], axis=0).astype(float)
    tot = acts.sum()
    return {
        "n": len(records),
        "recovery_mean": _mean([e["recovery"] for e in records]),
        "recovery_per_start": {str(i): e["recovery"] for i, e in enumerate(records)},
        "discovery_rate": _mean([1.0 if e["discovered"] else 0.0 for e in records]),
        "discovery_by_start": {str(i): bool(e["discovered"]) for i, e in enumerate(records)},
        "eligible_mean": _mean([e["eligible_steps"] for e in records]),
        "patch_mean": _mean([e["steps_on_patch"] for e in records]),
        "occupancy_ratio_mean": _mean([e["occupancy_ratio"] for e in records]),
        "entropy_mean": _mean([e["entropy_mean"] for e in records]),
        "action_dist": (acts / tot).tolist() if tot > 0 else None,
        "harvest_used_total": int(sum(e["harvest_used"] for e in records)),
    }


def eval_set(env, policy, snap, seed, starts, ep_key_base):
    """Sampled + greedy evaluation over the registered eval starts (same starts, both policies)."""
    sampled, greedy = [], []
    for j, start in enumerate(starts):
        sampled.append(rollout(env, policy, snap, start, seed, ep_key_base + j, "sampled"))
        greedy.append(rollout(env, policy, snap, start, seed, ep_key_base + 100 + j, "greedy"))
    return {"sampled": summarize_eval(sampled),
            "greedy": summarize_eval(greedy),
            "sampled_records": sampled,
            "greedy_records": greedy}


def policy_shift_tv(dist_a, dist_b):
    """Total Variation distance between two action distributions (prereg §6 policy-shift)."""
    if not dist_a or not dist_b:
        return None
    a = np.asarray(dist_a, dtype=np.float64)
    b = np.asarray(dist_b, dtype=np.float64)
    return float(0.5 * np.abs(a - b).sum())


# ------------------------------------------------------------------ baselines
def initial_baseline(arm, seed, snap, starts, env=None):
    """Untrained `make_policy(seed)` baseline (works for ANY arm, arm A included)."""
    owns_env = env is None
    if owns_env:
        env = B.make_kind_env(arm, seed)
    with _rng_guard():
        torch.manual_seed(B.POLICY_INIT_BASE + int(seed))
        init_policy = B.make_policy(seed)
        out = eval_set(env, init_policy, snap, seed, starts, ep_key_base=2000)
    return out


def random_policy_baseline(snap, reps=200):
    """Blind random-walk baseline (fixed-centre geometry == Gate-1 geometry)."""
    fields = B.precompute_fields(snap)
    return B.random_baseline(fields, reps=reps)


# ------------------------------------------------------------------ per-checkpoint curve point
def write_curve_point(outdir, policy, env, snap, snap_h, arm, seed, episode, extra=None):
    """Evaluate the CURRENT policy at a registered checkpoint and persist the artifact."""
    ev = eval_set(env, policy, snap, seed, B.EVAL_STARTS, ep_key_base=3000)
    rec = {
        "arm": arm, "seed": int(seed), "episode": int(episode),
        "snapshot_hash": snap_h,
        "eval_starts": [list(s) for s in B.EVAL_STARTS],
        "sampled": ev["sampled"], "greedy": ev["greedy"],
    }
    if extra:
        rec.update(extra)
    _write_json_atomic(os.path.join(outdir, f"curve_ep{int(episode):04d}.json"), rec)
    return rec


def make_curve_callback(outdir, config_fingerprint=None):
    """Return an ``on_boundary(ctx)`` callable for the checkpointed training harness.

    The harness invokes it at each registered curve checkpoint (16/64/128/256/500) AFTER the
    boundary checkpoint is persisted.  The callback:

      * builds a DEDICATED evaluation env (never reuses the training env), so training state
        is not perturbed;
      * runs the whole evaluation inside ``_rng_guard()`` (numpy + torch restored on exit), so
        the training trajectory remains bit-identical whether or not curve-eval is enabled;
      * writes ``curve_epNNNN.json`` for the sampled AND greedy policies.
    """
    def _callback(ctx):
        with _rng_guard():
            env = B.make_kind_env(ctx["arm"], int(ctx["seed"]))
            write_curve_point(outdir, ctx["policy"], env, ctx["snap"], ctx["snap_h"],
                              ctx["arm"], int(ctx["seed"]), int(ctx["episode"]),
                              extra={"config_fingerprint": config_fingerprint})
    return _callback


# ------------------------------------------------------------------ Gate-1 decision (G1-a/b/c)
def compute_gate1_decision(per_seed, random_bl, *, g1b_threshold=None, n_required=4):
    """Adjudicate Gate 1 exactly as preregistered (§2).

    ``per_seed[seed]`` must expose:
        final_sampled   : {recovery_mean, discovery_rate, ...}   (sampled-policy eval @ final)
        initial_sampled : {recovery_mean, ...}                   (untrained sampled eval)
        curve           : {episode:int -> {sampled:{recovery_mean,...}}}
    ``random_bl`` is ``random_policy_baseline(...)`` output.
    ``g1b_threshold`` is the preregistered calibrated blind-opportunity value for the chosen start
    distance.  If None, the blind baseline's eval-start discovery rate is used AND the flag
    ``g1b_threshold_registered=False`` is set (the value must be registered before a run).
    """
    seeds = sorted(per_seed.keys())
    n = len(seeds)

    rnd_rec = random_bl["eval_starts"]["recovery_mean"]
    rnd_disc = random_bl["eval_starts"]["discovery_rate"]
    threshold = float(g1b_threshold) if g1b_threshold is not None else float(rnd_disc)

    g1a, g1b, g1c = {}, {}, {}
    for s in seeds:
        ps = per_seed[s]
        fin = ps["final_sampled"]["recovery_mean"]
        ini = ps["initial_sampled"]["recovery_mean"]
        g1a[s] = bool(fin > ini and fin > rnd_rec)
        g1b[s] = bool(ps["final_sampled"]["discovery_rate"] >= threshold)
        curve = ps.get("curve", {})
        ep_final = max(curve) if curve else None
        ep16 = 16 if 16 in curve else (min(curve) if curve else None)
        if ep_final is not None and ep16 is not None and ep_final != ep16:
            g1c[s] = bool(curve[ep_final]["sampled"]["recovery_mean"]
                          >= curve[ep16]["sampled"]["recovery_mean"])
        else:
            g1c[s] = False

    def _pass(d):
        return sum(d.values()) >= n_required

    out = {
        "n_seeds": n, "n_required": n_required,
        "random_baseline": {"recovery_mean": rnd_rec, "discovery_rate": rnd_disc},
        "g1b_threshold": threshold,
        "g1b_threshold_registered": g1b_threshold is not None,
        "G1-a": {"by_seed": g1a, "count": int(sum(g1a.values())), "pass": _pass(g1a),
                 "rule": "final sampled eval recovery > initial-policy baseline AND > random baseline"},
        "G1-b": {"by_seed": g1b, "count": int(sum(g1b.values())), "pass": _pass(g1b),
                 "rule": "final sampled eval discovery rate >= calibrated blind-opportunity value"},
        "G1-c": {"by_seed": g1c, "count": int(sum(g1c.values())), "pass": _pass(g1c),
                 "rule": "sampled eval recovery at final checkpoint >= at the 16-episode checkpoint"},
    }
    if not out["g1b_threshold_registered"]:
        out["NOTE"] = ("G1-b threshold was NOT preregistered; the blind-baseline eval-start "
                       "discovery rate was used as a placeholder.  Register the exact value "
                       "before a scientific run.")
    out["Gate1"] = "PASS" if (out["G1-a"]["pass"] and out["G1-b"]["pass"] and out["G1-c"]["pass"]) else "FAIL"
    return out


if __name__ == "__main__":
    # (advisory) — no training here; this module is imported by the harness callback / runner.
    print("stage2b_d_gate1_eval: import-only module. Run the self-test "
          "(stage2b_d_gate1_selftest.py) or the runner (stage2b_d_gate1_runner.py).")
