"""
stage2b_d_gate2_eval.py
=======================

Gate-2 EVALUATION machinery for Stage 2b-D (preregistration amendment Rev 4, §10.8).

Two-tier held-out evaluation, sampled-policy primary / greedy-policy secondary:

  * ``E_prim = T x D4_ODD`` (4 training centres x 8 unseen odd starts = 32 geometries) — the
    endpoint for the primary estimator ``Delta_X`` (Tiers 1-2) and for the learning curve;
  * ``E_gen  = HO x D4_EVEN`` (held-out centre x 8 trained-band starts = 8 geometries) — the
    Tier-3 generalization endpoint, evaluated at the final checkpoint only.

Discovery is measured on the centre-relative patch cells ``P(centre)`` (inside
``stage2b_d_gate2_common.run_episode_g2``).  No frozen source is modified; sampling runs inside a
``_rng_guard()`` so evaluation is side-effect free with respect to the training trajectory.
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

import stage2b_b_ppo as B              # noqa: E402
import stage2b_d_gate2_common as G2    # noqa: E402

CURVE_EPS = G2.CURVE_EPS
EVAL_BASE = G2.EVAL_BASE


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
    np_state = np.random.get_state()
    torch_state = torch.get_rng_state()
    try:
        yield
    finally:
        np.random.set_state(np_state)
        torch.set_rng_state(torch_state)


# ------------------------------------------------------------------ geometry-level rollout
def rollout_g2(env, policy, snap_cache, centre, offset, seed, ep_key, mode):
    """One no-update Gate-2 rollout at the given (centre, offset) geometry."""
    start = G2.start_for(centre, offset)
    rec, _ = G2.run_episode_g2(env, policy, snap_cache[centre], centre, start, seed, ep_key,
                               mode, rng_base=EVAL_BASE)
    rec["mode"] = mode
    rec["offset"] = [int(offset[0]), int(offset[1])]
    return rec


def eval_geometries(env, policy, snap_cache, seed, geometries, mode, ep_key_base):
    """Run one rollout over each geometry in ``geometries`` in the given mode."""
    recs = []
    for j, (centre, offset) in enumerate(geometries):
        recs.append(rollout_g2(env, policy, snap_cache, centre, offset, seed,
                               ep_key_base + j, mode))
    return recs


def eval_both(env, policy, snap_cache, seed, geometries, ep_key_base):
    """Sampled + greedy evaluation over ``geometries`` (same geometries, both policies)."""
    sampled = eval_geometries(env, policy, snap_cache, seed, geometries, "sampled",
                              ep_key_base)
    greedy = eval_geometries(env, policy, snap_cache, seed, geometries, "greedy",
                             ep_key_base + 100)
    return {
        "sampled": G2.summarize(sampled), "greedy": G2.summarize(greedy),
        "sampled_records": sampled, "greedy_records": greedy,
        "geometries": [[list(c), list(o)] for (c, o) in geometries],
    }


def policy_shift_tv(dist_a, dist_b):
    if not dist_a or not dist_b:
        return None
    a = np.asarray(dist_a, dtype=np.float64)
    b = np.asarray(dist_b, dtype=np.float64)
    return float(0.5 * np.abs(a - b).sum())


# ---------------------------------------------------------------- baselines
def initial_baseline_g2(arm, seed, snap_cache, geometries, env=None):
    """Untrained ``make_policy(seed)`` baseline under the Gate-2 randomized geometry."""
    owns_env = env is None
    if owns_env:
        env = B.make_kind_env(arm, seed)
    with _rng_guard():
        torch.manual_seed(B.POLICY_INIT_BASE + int(seed))
        init_policy = B.make_policy(seed)
        out = eval_both(env, init_policy, snap_cache, seed, geometries, ep_key_base=2000)
    return out


# ---------------------------------------------------------------- per-checkpoint curve point
def write_curve_point(outdir, policy, env, snap_cache, snap_h, arm, seed, episode, extra=None):
    """Evaluate the CURRENT policy on E_prim (sampled + greedy) and persist the artifact."""
    e_prim, _ = G2.eval_sets()
    ev = eval_both(env, policy, snap_cache, seed, e_prim, ep_key_base=3000)
    rec = {
        "arm": arm, "seed": int(seed), "episode": int(episode),
        "snapshot_hash": snap_h, "eval_set": "E_prim", "n_geometries": len(e_prim),
        "sampled": ev["sampled"], "greedy": ev["greedy"],
    }
    if extra:
        rec.update(extra)
    _write_json_atomic(os.path.join(outdir, f"curve_ep{int(episode):04d}.json"), rec)
    return rec


def make_curve_callback(outdir, config_fingerprint=None):
    """Return an ``on_boundary(ctx)`` callable evaluating E_prim at each curve checkpoint."""
    def _callback(ctx):
        with _rng_guard():
            env = B.make_kind_env(ctx["arm"], int(ctx["seed"]))
            write_curve_point(outdir, ctx["policy"], env, ctx["snap_cache"], ctx["snap_h"],
                              ctx["arm"], int(ctx["seed"]), int(ctx["episode"]),
                              extra={"config_fingerprint": config_fingerprint})
    return _callback


# ---------------------------------------------------------------- final (two-tier) evaluation
def final_eval(env, policy, snap_cache, seed, init_policy=None):
    """Sampled + greedy evaluation on E_prim (primary) and E_gen (Tier-3 generalization)."""
    e_prim, e_gen = G2.eval_sets()
    with _rng_guard():
        prim = eval_both(env, policy, snap_cache, seed, e_prim, ep_key_base=3000)
        gen = eval_both(env, policy, snap_cache, seed, e_gen, ep_key_base=4000)
    out = {"E_prim": prim, "E_gen": gen,
           "policy_shift_tv": {
               "sampled": policy_shift_tv(prim["sampled"]["action_dist"],
                                          prim["greedy"]["action_dist"]),
           }}
    if init_policy is not None:
        with _rng_guard():
            init = eval_both(env, init_policy, snap_cache, seed, e_prim, ep_key_base=2000)
        out["initial_E_prim_sampled"] = init["sampled"]
        out["policy_shift_tv"]["sampled_vs_init"] = policy_shift_tv(
            init["sampled"]["action_dist"], prim["sampled"]["action_dist"])
    return out


if __name__ == "__main__":
    print("stage2b_d_gate2_eval: import-only module. Use the runner / campaign orchestrator.")
