"""
stage2b_d_gate2_selftest.py
===========================

Isolated SELF-TEST for the Gate-2 execution stack (NOT a scientific run).

Verifies, on a tiny configuration, that:

  T1  the registered geometry schedule is deterministic, balanced per block, arm-independent and
      reconstructible from (seed, e) (§10.5/§10.6) — the property that makes resume exact;
  T2  episode-boundary checkpoint/resume is BIT-IDENTICAL for randomized-centre training, for both
      a non-sham arm (A) and the sham arm (C, exercising the cross-episode ``_episode_index``);
  T3  enabling the E_prim curve-eval hook does NOT perturb the training trajectory (identical
      traj_hash) and produces the curve artifacts;
  T4  the evaluation primitives behave (two-tier set sizes; centre-relative discovery; sampled vs
      greedy paths) and the preregistered statistics (sign-flip p-value, Holm-Bonferroni, tiers)
      adjudicate correctly on synthetic panels;
  T5  frozen-source integrity — the config fingerprint is anchored on the registered SHA-256s.

Nothing here is registered evidence. Output goes to ``stage2b_d_gate2_selftest/`` (never touches a
campaign artifact). No frozen source is modified.
"""

from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2b_b_ppo as B              # noqa: E402
import stage2b_d_ckpt as CKPT          # noqa: E402
import stage2b_d_gate2_common as G2    # noqa: E402
import stage2b_d_gate2_runner as R     # noqa: E402
import stage2b_d_gate2_eval as GE2     # noqa: E402
import stage2b_d_gate2_stats as GS     # noqa: E402

OUTDIR = os.path.join(_HERE, "stage2b_d_gate2_selftest")
TINY_EPS = 3
SEED = 0

EXPECTED_SRC_PREFIX = {
    "java_faithful_substrate": "52bacdac",
    "faithful_marl_env": "e06d3878",
    "ppo_architecture": "24b6b1c2",
}


def _wj(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _train(arm, seed, target, snap, snap_h, snap_cache, *, checkpoint_path=None,
           resume_state=None, max_new=None, on_boundary=None, boundary_eps=None):
    return R.run_checkpointed_train_g2(
        arm, seed, target, resume_state=resume_state, checkpoint_path=checkpoint_path,
        block_secs=None, max_new_episodes=max_new, snap=snap, snap_h=snap_h,
        snap_cache=snap_cache, mirror_setup=True, on_boundary=on_boundary,
        boundary_eps=boundary_eps)


# ------------------------------------------------------------------ T1
def test_T1_geometry():
    pool = G2.training_pool()
    L = len(pool)
    e_prim, e_gen = G2.eval_sets()
    rec = {
        "pool_size": L, "e_prim_size": len(e_prim), "e_gen_size": len(e_gen),
        "centres": [list(c) for c in G2.CENTRES],
        "train_centres": [list(c) for c in G2.TRAIN_CENTRES],
        "holdout_centre": list(G2.HOLDOUT_CENTRE),
        "patch_cells_(16,16)": sorted(list(G2.patch_cells((16, 16)))),
        "start_for((16,16),(4,0))": list(G2.start_for((16, 16), (4, 0))),
    }
    ok = True
    ok = ok and L == 32 and len(e_prim) == 32 and len(e_gen) == 8
    ok = ok and G2.patch_cells((16, 16)) == {(16, 15), (16, 17), (15, 16), (17, 16)}
    ok = ok and G2.start_for((16, 16), (4, 0)) == (20, 16)
    for seed in (0, 1, 5):
        g0 = [G2.geometry_for(seed, e) for e in range(L)]
        g0b = [G2.geometry_for(seed, e) for e in range(L)]
        g1 = [G2.geometry_for(seed, e) for e in range(L, 2 * L)]
        ok = ok and set(g0) == set(pool) and set(g1) == set(pool)   # balanced per block
        ok = ok and g0 == g0b                                       # deterministic
    # e_gen uses only the held-out centre; e_prim never uses it
    ok = ok and all(c == G2.HOLDOUT_CENTRE for (c, _) in e_gen)
    ok = ok and all(c in G2.TRAIN_CENTRES for (c, _) in e_prim)
    # training never uses D4_ODD offsets or the held-out centre
    ok = ok and all(o in G2.D4_EVEN for (_, o) in pool)
    ok = ok and all(c in G2.TRAIN_CENTRES for (c, _) in pool)
    rec["pass"] = bool(ok)
    return rec


# ------------------------------------------------------------------ T2
def test_T2_resume(snap, snap_h, snap_cache):
    out = {}
    ok = True
    for arm in ("A", "C"):
        ckpt_dir = os.path.join(OUTDIR, f"T2_{arm}")
        ckpt_path = os.path.join(ckpt_dir, "latest.ckpt.pt")
        r_full = _train(arm, SEED, TINY_EPS, snap, snap_h, snap_cache)
        r_b1 = _train(arm, SEED, TINY_EPS, snap, snap_h, snap_cache,
                      checkpoint_path=ckpt_path, max_new=2)
        rs = CKPT.latest_valid(ckpt_path, expect_arm=arm, expect_seed=SEED)
        if rs is None:
            out[arm] = {"pass": False, "error": "no checkpoint after block 1"}
            ok = False
            continue
        r_b2 = _train(arm, SEED, TINY_EPS, snap, snap_h, snap_cache, resume_state=rs,
                      checkpoint_path=ckpt_path)
        concat = r_b1["train"] + r_b2["train"]
        rec = {
            "block1_eps": len(r_b1["train"]), "block2_eps": len(r_b2["train"]),
            "combined_eps": len(concat),
            "traj_hash_identical": r_full["traj_hash"] == R.traj_hash(concat),
            "agent_hashes_identical": r_full["final_agent_hashes"] == r_b2["final_agent_hashes"],
            "final_state_hash_identical": r_full["final_state_hash"] == r_b2["final_state_hash"],
            "numpy_rng_hash_identical": r_full["numpy_rng_hash"] == r_b2["numpy_rng_hash"],
            "env_episode_index_full": r_full["env_episode_index"],
            "env_episode_index_resumed": r_b2["env_episode_index"],
        }
        rec["pass"] = bool(len(concat) == TINY_EPS and rec["traj_hash_identical"]
                           and rec["agent_hashes_identical"]
                           and rec["final_state_hash_identical"]
                           and rec["numpy_rng_hash_identical"])
        out[arm] = rec
        ok = ok and rec["pass"]
    out["pass"] = bool(ok)
    return out


# ------------------------------------------------------------------ T3
def test_T3_no_perturbation(snap, snap_h, snap_cache):
    curve_dir = os.path.join(OUTDIR, "T3_curve")
    r_full = _train("B", SEED, TINY_EPS, snap, snap_h, snap_cache)
    cb = GE2.make_curve_callback(curve_dir)
    r_cb = _train("B", SEED, TINY_EPS, snap, snap_h, snap_cache, on_boundary=cb,
                  boundary_eps=list(range(1, TINY_EPS + 1)))
    arts = sorted(f for f in os.listdir(curve_dir) if f.startswith("curve_ep"))
    rec = {
        "traj_hash_identical": r_full["traj_hash"] == r_cb["traj_hash"],
        "agent_hashes_identical": r_full["final_agent_hashes"] == r_cb["final_agent_hashes"],
        "numpy_rng_hash_identical": r_full["numpy_rng_hash"] == r_cb["numpy_rng_hash"],
        "curve_artifacts": arts,
        "curve_artifact_count_ok": len(arts) == TINY_EPS,
    }
    # inspect one artifact's structure
    if arts:
        c = json.load(open(os.path.join(curve_dir, arts[-1])))
        rec["curve_episode"] = c["episode"]
        rec["curve_eval_set"] = c["eval_set"]
        rec["curve_n_geometries"] = c["n_geometries"]
        rec["curve_has_sampled_greedy"] = ("recovery_mean" in c["sampled"]
                                           and "recovery_mean" in c["greedy"])
    rec["pass"] = bool(rec["traj_hash_identical"] and rec["agent_hashes_identical"]
                       and rec["curve_artifact_count_ok"]
                       and rec.get("curve_n_geometries") == 32)
    return rec


# ------------------------------------------------------------------ T4
def test_T4_eval_and_stats(snap, snap_h, snap_cache):
    env = B.make_kind_env("B", SEED)
    init = B.make_policy(SEED)
    e_prim, e_gen = G2.eval_sets()
    sub = e_prim[:2]
    ev = GE2.eval_both(env, init, snap_cache, SEED, sub, ep_key_base=3000)
    ad = ev["sampled"]["action_dist"]
    rec = {
        "E_prim_n": len(e_prim), "E_gen_n": len(e_gen),
        "sampled_records_n": len(ev["sampled_records"]),
        "action_dist_sums_to_1": bool(ad is not None and abs(sum(ad) - 1.0) < 1e-6),
        "discovery_rate_in_[0,1]": bool(0.0 <= ev["sampled"]["discovery_rate"] <= 1.0),
        "records_have_centre_and_start": all(
            "centre" in r and "start" in r for r in ev["sampled_records"]),
    }

    # synthetic stats: strongly positive -> Tier 3; null -> NO EVIDENCE
    n = 6
    pos = {X: {s: 0.1 for s in range(n)} for X in GS.CONTROLS}
    null = {X: {s: 0.0 for s in range(n)} for X in GS.CONTROLS}
    pos2 = pos
    pvals_pos = {X: GS.sign_flip_pvalue([pos[X][s] for s in range(n)], "greater")[0]
                 for X in GS.CONTROLS}
    holm_pos = GS.holm_bonferroni(pvals_pos)
    tiers_pos = GS.evaluate_tiers(pos, pos2, holm_pos, n)
    pvals_null = {X: GS.sign_flip_pvalue([null[X][s] for s in range(n)], "greater")[0]
                  for X in GS.CONTROLS}
    tiers_null = GS.evaluate_tiers(null, null, GS.holm_bonferroni(pvals_null), n)
    # Tier-2-but-not-Tier-3 (fails generalization)
    gen_fail = {X: {s: (-0.1) for s in range(n)} for X in GS.CONTROLS}
    tiers_t2 = GS.evaluate_tiers(pos, gen_fail, holm_pos, n)

    rec.update({
        "pvals_positive": pvals_pos,
        "min_p_expected": 2.0 ** (-n),
        "holm_positive_reject": {k: v["reject"] for k, v in holm_pos.items()},
        "tier_positive": tiers_pos["tier"],
        "tier_null": tiers_null["tier"],
        "tier_t2_only": tiers_t2["tier"],
    })
    rec["pass"] = bool(rec["action_dist_sums_to_1"]
                       and rec["discovery_rate_in_[0,1]"]
                       and rec["records_have_centre_and_start"]
                       and abs(min(pvals_pos.values()) - 2.0 ** (-n)) < 1e-12
                       and all(holm_pos[X]["reject"] for X in GS.CONTROLS)
                       and tiers_pos["tier"].startswith("Tier 3")
                       and tiers_null["tier"] == "NO EVIDENCE"
                       and tiers_t2["tier"].startswith("Tier 2"))
    return rec


# ------------------------------------------------------------------ T5
def test_T5_source_integrity():
    src = CKPT.source_hashes()
    rec = {"config_fingerprint": CKPT.config_fingerprint(), "sources": src}
    ok = True
    for name, pref in EXPECTED_SRC_PREFIX.items():
        h = src.get(name) or ""
        rec[f"{name}_prefix_ok"] = bool(h.startswith(pref))
        ok = ok and rec[f"{name}_prefix_ok"]
    rec["pass"] = bool(ok)
    return rec


def main():
    t0 = time.time()
    os.makedirs(OUTDIR, exist_ok=True)
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    snap, snap_h = B.build_snapshot()
    snap_cache = G2.build_snap_cache(snap)
    print(f"[selftest] snapshot {snap_h} built")

    t1 = test_T1_geometry()
    print(f"[selftest] T1 geometry pass={t1['pass']}")
    t5 = test_T5_source_integrity()
    print(f"[selftest] T5 source-integrity pass={t5['pass']}")
    t2 = test_T2_resume(snap, snap_h, snap_cache)
    print(f"[selftest] T2 resume pass={t2['pass']}")
    t3 = test_T3_no_perturbation(snap, snap_h, snap_cache)
    print(f"[selftest] T3 no-perturbation pass={t3['pass']}")
    t4 = test_T4_eval_and_stats(snap, snap_h, snap_cache)
    print(f"[selftest] T4 eval/stats pass={t4['pass']}")

    summary = {
        "purpose": "Gate-2 execution stack self-test (NOT registered evidence)",
        "snapshot_hash": snap_h, "seed": SEED, "tiny_eps": TINY_EPS,
        "T1_geometry": t1, "T2_resume": t2, "T3_no_perturbation": t3,
        "T4_eval_and_stats": t4, "T5_source_integrity": t5,
        "all_pass": bool(t1["pass"] and t2["pass"] and t3["pass"] and t4["pass"]
                         and t5["pass"]),
        "wall_seconds": round(time.time() - t0, 2),
        "peak_rss_mib": R._peak_rss_mib(),
    }
    _wj(os.path.join(OUTDIR, "selftest_summary.json"), summary)
    print(json.dumps({k: summary[k] for k in ("all_pass", "wall_seconds", "peak_rss_mib")}))
    return 0 if summary["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
