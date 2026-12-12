"""
stage2b_d_gate1_selftest.py
===========================

Isolated SELF-TEST for the Gate-1 evaluation machinery (NOT a Gate-1 scientific run).

Purpose: prove, on a tiny configuration, that the in-loop ``on_boundary`` curve-eval hook and the
Gate-1 evaluation module are correct and SIDE-EFFECT FREE, i.e.:

  T1  enabling curve-eval does NOT perturb the training trajectory (identical ``traj_hash``);
      curve artifacts ``curve_epNNNN.json`` are produced for every registered boundary;
  T2  episode-boundary checkpoint/resume is still bit-identical with the extended harness;
  T3  the evaluation primitives behave as specified (sampled != greedy path; arm-A initial
      baseline works; random-policy baseline works; ``compute_gate1_decision`` adjudicates).

Nothing here is registered evidence.  No frozen source is modified.  Output is written under
``stage2b_d_gate1_selftest/`` (a fresh directory; no existing artifact is touched).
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

import stage2b_b_ppo as B            # noqa: E402
import stage2b_d_ckpt as CKPT        # noqa: E402
import stage2b_d_ckpt_harness as H   # noqa: E402
import stage2b_d_gate1_eval as GE    # noqa: E402

OUTDIR = os.path.join(_HERE, "stage2b_d_gate1_selftest")
TINY_EPS = 4
SEED = 0
ARM = "A"


def _wj(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _train(arm, seed, target, snap, snap_h, *, checkpoint_path=None, resume_state=None,
           max_new=None, on_boundary=None, boundary_eps=None):
    return H.run_checkpointed_train(
        arm, seed, target, resume_state=resume_state, checkpoint_path=checkpoint_path,
        block_secs=None, max_new_episodes=max_new, snap=snap, snap_h=snap_h,
        mirror_setup=True, on_boundary=on_boundary, boundary_eps=boundary_eps)


def test_T1_no_perturbation(snap, snap_h):
    curve_dir = os.path.join(OUTDIR, "T1_curve")
    r_full = _train(ARM, SEED, TINY_EPS, snap, snap_h)
    cb = GE.make_curve_callback(curve_dir)
    r_cb = _train(ARM, SEED, TINY_EPS, snap, snap_h, on_boundary=cb,
                  boundary_eps=list(range(1, TINY_EPS + 1)))
    arts = sorted(f for f in os.listdir(curve_dir) if f.startswith("curve_ep"))
    rec = {
        "traj_hash_full": r_full["traj_hash"],
        "traj_hash_with_curve": r_cb["traj_hash"],
        "traj_hash_identical": r_full["traj_hash"] == r_cb["traj_hash"],
        "final_agent_hashes_identical":
            r_full["final_agent_hashes"] == r_cb["final_agent_hashes"],
        "numpy_rng_hash_identical": r_full["numpy_rng_hash"] == r_cb["numpy_rng_hash"],
        "torch_rng_hash_identical": r_full["torch_rng_hash"] == r_cb["torch_rng_hash"],
        "curve_artifacts": arts,
        "curve_artifact_count_ok": len(arts) == TINY_EPS,
    }
    rec["pass"] = bool(rec["traj_hash_identical"] and rec["final_agent_hashes_identical"]
                       and rec["numpy_rng_hash_identical"] and rec["curve_artifact_count_ok"])
    return rec


def test_T2_resume_identity(snap, snap_h):
    ckpt_path = os.path.join(OUTDIR, "T2_ckpt", H.LATEST_CKPT)
    r_full = _train(ARM, SEED, TINY_EPS, snap, snap_h)
    r_b1 = _train(ARM, SEED, TINY_EPS, snap, snap_h, checkpoint_path=ckpt_path, max_new=1)
    rs = CKPT.latest_valid(ckpt_path, expect_arm=ARM, expect_seed=SEED)
    assert rs is not None, "no valid checkpoint written after first block"
    r_b2 = _train(ARM, SEED, TINY_EPS, snap, snap_h, resume_state=rs,
                  checkpoint_path=ckpt_path)
    concat = r_b1["train"] + r_b2["train"]
    rec = {
        "block1_eps": len(r_b1["train"]), "block2_eps": len(r_b2["train"]),
        "combined_eps": len(concat), "target_eps": TINY_EPS,
        "traj_hash_full": r_full["traj_hash"],
        "traj_hash_combined": H.traj_hash(concat),
        "traj_hash_identical": r_full["traj_hash"] == H.traj_hash(concat),
        "final_agent_hashes_identical":
            r_full["final_agent_hashes"] == r_b2["final_agent_hashes"],
        "final_state_hash_identical": r_full["final_state_hash"] == r_b2["final_state_hash"],
        "numpy_rng_hash_identical": r_full["numpy_rng_hash"] == r_b2["numpy_rng_hash"],
    }
    rec["pass"] = bool(rec["combined_eps"] == TINY_EPS and rec["traj_hash_identical"]
                       and rec["final_agent_hashes_identical"]
                       and rec["final_state_hash_identical"]
                       and rec["numpy_rng_hash_identical"])
    return rec


def test_T3_eval_primitives(snap, snap_h):
    ib = GE.initial_baseline(ARM, SEED, snap, B.EVAL_STARTS)
    rb = GE.random_policy_baseline(snap, reps=25)
    # Synthetic 5-seed panel: monotone curve + strong final => PASS; flat => FAIL.
    per_seed_pass, per_seed_fail = {}, {}
    for s in range(5):
        per_seed_pass[s] = {
            "final_sampled": {"recovery_mean": 1.0, "discovery_rate": 1.0},
            "initial_sampled": {"recovery_mean": 0.2},
            "curve": {16: {"sampled": {"recovery_mean": 0.3}},
                      500: {"sampled": {"recovery_mean": 1.0}}},
        }
        per_seed_fail[s] = {
            "final_sampled": {"recovery_mean": 0.05, "discovery_rate": 0.0},
            "initial_sampled": {"recovery_mean": 0.2},
            "curve": {16: {"sampled": {"recovery_mean": 0.3}},
                      500: {"sampled": {"recovery_mean": 0.1}}},
        }
    dec_pass = GE.compute_gate1_decision(per_seed_pass, rb, g1b_threshold=0.5)
    dec_fail = GE.compute_gate1_decision(per_seed_fail, rb, g1b_threshold=0.5)
    rec = {
        "initial_baseline_has_sampled": "sampled" in ib and ib["sampled"] is not None,
        "initial_baseline_has_greedy": "greedy" in ib and ib["greedy"] is not None,
        "initial_baseline_sampled_recovery": ib["sampled"]["recovery_mean"],
        "random_baseline_eval_starts": rb["eval_starts"],
        "synthetic_pass_gate1": dec_pass["Gate1"],
        "synthetic_fail_gate1": dec_fail["Gate1"],
        "synthetic_pass_g1b_registered": dec_pass["g1b_threshold_registered"],
    }
    rec["pass"] = bool(rec["initial_baseline_has_sampled"] and rec["initial_baseline_has_greedy"]
                       and dec_pass["Gate1"] == "PASS" and dec_fail["Gate1"] == "FAIL")
    return rec


def main():
    t0 = time.time()
    os.makedirs(OUTDIR, exist_ok=True)
    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)

    snap, snap_h = B.build_snapshot()
    print(f"[selftest] snapshot {snap_h} built")

    t1 = test_T1_no_perturbation(snap, snap_h)
    print(f"[selftest] T1 no-perturbation pass={t1['pass']}")
    t2 = test_T2_resume_identity(snap, snap_h)
    print(f"[selftest] T2 resume-identity pass={t2['pass']}")
    t3 = test_T3_eval_primitives(snap, snap_h)
    print(f"[selftest] T3 eval-primitives pass={t3['pass']}")

    summary = {
        "purpose": "Gate-1 evaluation machinery self-test (NOT registered evidence)",
        "snapshot_hash": snap_h, "seed": SEED, "arm": ARM, "tiny_eps": TINY_EPS,
        "T1_no_perturbation": t1, "T2_resume_identity": t2, "T3_eval_primitives": t3,
        "all_pass": bool(t1["pass"] and t2["pass"] and t3["pass"]),
        "wall_seconds": round(time.time() - t0, 2),
        "peak_rss_mib": H._peak_rss_mib(),
    }
    _wj(os.path.join(OUTDIR, "selftest_summary.json"), summary)
    print(json.dumps({k: summary[k] for k in ("all_pass", "wall_seconds", "peak_rss_mib")}))
    return 0 if summary["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
