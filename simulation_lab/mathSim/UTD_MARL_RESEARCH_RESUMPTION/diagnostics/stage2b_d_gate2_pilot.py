"""
stage2b_d_gate2_pilot.py
========================

NON-REGISTERED one-seed LEARNABILITY PILOT for Stage 2b-D Gate 2 (user Decision B).

PURPOSE
-------
Before committing the registered 4-arm x 6-seed x 500-episode campaign, run a single DIAGNOSTIC
seed OUTSIDE the registered seeds ``[0,1,2,3,4,5]`` (here seed ``6``) for two arms — A (resource
baseline) and B (full UTD) — for 250 episodes each, to test the still-unresolved question:

    Can an ordinary PPO learner acquire the behaviour needed to exploit the (weak but spatially
    informative) UTD memory gradient?  (Preflight established the information exists and is
    exploitable by a scripted reader; it did NOT establish learnability.)

BOUNDARIES (this module changes NO scientific parameter)
--------------------------------------------------------
* The Rev-4 preregistration, the frozen sources, the registered harness ``stage2b_b_ppo`` and the
  registered Gate-2 modules (``runner`` / ``eval`` / ``common``) are imported UNMODIFIED.
* Geometry (``common.geometry_for``), observation/reward configuration, environment, checkpoint
  schema and RNG discipline are IDENTICAL to the registered campaign.
* Output lives ONLY under an isolated pilot outroot; it can never be confused with registered
  ``stage2b_d_gate2_runs`` campaign artifacts.
* No registered inferential statistics are run (``stage2b_d_gate2_stats`` is NOT imported):
  this is descriptive diagnosis, NOT a statistical confirmation.
* Pilot results may NOT be used to tune hyperparameters, modify rewards, change observation
  channels, or select a favourable training configuration.

WHAT IS RECORDED
----------------
Per arm (A, B), per curve checkpoint {16, 64, 128, 250}: sampled + greedy recovery / discovery /
entropy / occupancy / action distribution; the final two-tier held-out evaluation (E_prim primary,
E_gen Tier-3); the untrained baseline; and the B-A differences at every checkpoint.
Checkpoints, RNG-state hashes, config fingerprints and complete run metadata are preserved.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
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
import stage2b_d_gate2_eval as GE2     # noqa: E402

RUNNER = os.path.join(_HERE, "stage2b_d_gate2_runner.py")

# ---------------------------------------------------------------- pilot scope (Decision B)
PILOT_SEED = 6                                  # OUTSIDE registered Gate-2 seeds [0..5]
PILOT_ARMS = ["A", "B"]
PILOT_EPS = 250
PILOT_CURVE_EPS = [16, 64, 128, 250]            # evaluate sampled policies at these checkpoints


def _wj(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _latest_block(blocks_dir):
    files = sorted(glob.glob(os.path.join(blocks_dir, "block_*.json")))
    return files[-1] if files else None


# ------------------------------------------------------------------ one run (block loop)
def run_one(arm, seed, target_eps, block_secs, outdir, *, driver, max_blocks,
            curve_eps, verbose=True):
    """Drive one (arm, seed) to completion as fresh-process resumable blocks."""
    blocks_dir = os.path.join(outdir, "blocks")
    curve_spec = ",".join(str(int(x)) for x in curve_eps)
    n_blocks = 0
    while True:
        cmd = [driver, RUNNER, "--mode", "block", "--arm", arm, "--seed", str(seed),
               "--target-eps", str(target_eps), "--outdir", outdir,
               "--block-secs", str(block_secs), "--curve-eval",
               "--curve-eps", curve_spec, "--tag", f"pilot_{arm}_{seed}"]
        t = time.time()
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"block failed for arm {arm} seed {seed} (rc={proc.returncode}):\n"
                               f"{proc.stdout}\n{proc.stderr}")
        blk_path = _latest_block(blocks_dir)
        blk = json.load(open(blk_path)) if blk_path else {}
        if verbose:
            print(f"[pilot {arm}/{seed}] block {blk.get('block_index')} "
                  f"eps {blk.get('start_episodes')}->{blk.get('end_episodes')} "
                  f"stop={blk.get('stop_reason')} wall={round(time.time()-t,1)}s", flush=True)
        n_blocks += 1
        if blk.get("complete"):
            return n_blocks
        if n_blocks >= max_blocks:
            raise RuntimeError(f"arm {arm} seed {seed} exceeded block cap ({max_blocks})")


# ------------------------------------------------------------------ per-arm evaluation
def _curve_dict(outdir):
    curve = {}
    for f in sorted(glob.glob(os.path.join(outdir, "curve", "curve_ep*.json"))):
        c = json.load(open(f))
        curve[int(c["episode"])] = {"sampled": c["sampled"], "greedy": c["greedy"]}
    return curve


def evaluate_arm(arm, seed, outdir, snap_cache, snap_h):
    """Restore the final episode-boundary checkpoint; two-tier held-out eval + untrained baseline."""
    ckpt_path = os.path.join(outdir, "latest.ckpt.pt")
    rs = CKPT.latest_valid(ckpt_path, expect_arm=arm, expect_seed=seed)
    if rs is None:
        raise RuntimeError(f"no valid checkpoint for {arm}/{seed} at {ckpt_path}")
    if rs.get("snapshot_hash") != snap_h:
        raise CKPT.CheckpointIncompatible(
            f"{arm}/{seed} checkpoint snapshot {rs.get('snapshot_hash')} != run {snap_h}")

    env = B.make_kind_env(arm, seed)
    policy = B.make_policy(seed)
    CKPT.restore_into([policy], env, rs)

    e_prim, e_gen = G2.eval_sets()
    ev = GE2.final_eval(env, policy, snap_cache, seed)
    init = GE2.initial_baseline_g2(arm, seed, snap_cache, e_prim)

    rec = {
        "arm": arm, "seed": int(seed),
        "snapshot_hash": snap_h, "config_fingerprint": CKPT.config_fingerprint(),
        "episodes_done": int(rs["progress"]["episodes_done"]),
        "E_prim": ev["E_prim"], "E_gen": ev["E_gen"],
        "policy_shift_tv": ev["policy_shift_tv"],
        "initial_E_prim_sampled": init["sampled"],
        "initial_E_prim_greedy": init["greedy"],
        "numpy_rng_hash": CKPT.numpy_rng_hash(), "torch_rng_hash": CKPT.torch_rng_hash(),
        "final_agent_hashes": {
            "actor": CKPT._sha_state_dict(policy.actor.state_dict()),
            "critic": CKPT._sha_state_dict(policy.critic.state_dict()),
        },
        "curve": _curve_dict(outdir),
    }
    _wj(os.path.join(outdir, "pilot_arm.json"), rec)
    return rec


# ------------------------------------------------------------------ pairwise comparison
def _delta_scalar(b, a):
    return None if (b is None or a is None) else float(b - a)


def _curve_summary(rec, ep):
    curve = rec.get("curve", {}) or {}
    c = curve.get(ep)
    if c is None:  # JSON round-trip stringifies integer keys
        c = curve.get(str(int(ep)))
    return c if c else None


def _pair_block(ref_curve, ctrl_curve, ref, ctrl):
    """sampled + greedy deltas (ref - ctrl) at one checkpoint; None if either missing."""
    if not ref_curve or not ctrl_curve:
        return None
    sr, sc = ref_curve["sampled"], ctrl_curve["sampled"]
    gr, gc = ref_curve["greedy"], ctrl_curve["greedy"]
    out = {
        f"sampled_delta_{ref}_minus_{ctrl}": {
            "recovery_mean": _delta_scalar(sr["recovery_mean"], sc["recovery_mean"]),
            "discovery_rate": _delta_scalar(sr["discovery_rate"], sc["discovery_rate"]),
            "entropy_mean": _delta_scalar(sr["entropy_mean"], sc["entropy_mean"]),
            "occupancy_ratio_mean": _delta_scalar(sr["occupancy_ratio_mean"],
                                                  sc["occupancy_ratio_mean"]),
            "patch_mean": _delta_scalar(sr["patch_mean"], sc["patch_mean"]),
            "action_dist_tv": GE2.policy_shift_tv(sr["action_dist"], sc["action_dist"]),
        },
        f"greedy_delta_{ref}_minus_{ctrl}": {
            "recovery_mean": _delta_scalar(gr["recovery_mean"], gc["recovery_mean"]),
            "discovery_rate": _delta_scalar(gr["discovery_rate"], gc["discovery_rate"]),
            "action_dist_tv": GE2.policy_shift_tv(gr["action_dist"], gc["action_dist"]),
        },
    }
    return out


def build_comparison(per_arm, reference="B", controls=("A",)):
    """Descriptive (reference - control) differences per checkpoint and at final held-out eval.

    Generalized so a run of only ONE new arm (e.g. sham C) can be compared against the
    already-completed reference arms loaded from disk. ``reference`` defaults to B (full UTD);
    ``controls`` is the set of arms to subtract from it.
    """
    ref = per_arm.get(reference)
    ctrls = [c for c in controls if per_arm.get(c)]
    out = {"reference": reference, "controls": ctrls, "checkpoints": {}}
    if not ref or not ctrls:
        return out

    for ep in PILOT_CURVE_EPS:
        rr = _curve_summary(ref, ep)
        entry = {reference: rr}
        for c in ctrls:
            cc = _curve_summary(per_arm[c], ep)
            entry[c] = cc
            pair = _pair_block(rr, cc, reference, c)
            if pair:
                entry.update(pair)
        out["checkpoints"][str(int(ep))] = entry

    # final held-out two-tier
    out["final_E_prim_sampled"] = {}
    out["final_E_prim_greedy"] = {}
    out["final_E_gen_sampled"] = {}
    for c in ctrls:
        pr, pc = ref["E_prim"]["sampled"], per_arm[c]["E_prim"]["sampled"]
        out["final_E_prim_sampled"][f"delta_{reference}_minus_{c}"] = {
            "recovery_mean": _delta_scalar(pr["recovery_mean"], pc["recovery_mean"]),
            "discovery_rate": _delta_scalar(pr["discovery_rate"], pc["discovery_rate"]),
            "entropy_mean": _delta_scalar(pr["entropy_mean"], pc["entropy_mean"]),
            "action_dist_tv": GE2.policy_shift_tv(pr["action_dist"], pc["action_dist"]),
        }
        gr, gc = ref["E_prim"]["greedy"], per_arm[c]["E_prim"]["greedy"]
        out["final_E_prim_greedy"][f"delta_{reference}_minus_{c}"] = {
            "recovery_mean": _delta_scalar(gr["recovery_mean"], gc["recovery_mean"]),
            "discovery_rate": _delta_scalar(gr["discovery_rate"], gc["discovery_rate"]),
        }
        tr, tc = ref["E_gen"]["sampled"], per_arm[c]["E_gen"]["sampled"]
        out["final_E_gen_sampled"][f"delta_{reference}_minus_{c}"] = {
            "recovery_mean": _delta_scalar(tr["recovery_mean"], tc["recovery_mean"]),
            "discovery_rate": _delta_scalar(tr["discovery_rate"], tc["discovery_rate"]),
        }

    # within-arm policy adaptation (untrained baseline -> trained final) + pairwise divergence
    def _adapt(rec):
        return GE2.policy_shift_tv(rec["initial_E_prim_sampled"]["action_dist"],
                                   rec["E_prim"]["sampled"]["action_dist"])

    out["adaptation"] = {f"{a}_sampled_vs_initial_tv": _adapt(rec)
                         for a, rec in per_arm.items() if "E_prim" in rec}
    for c in ctrls:
        out["adaptation"][f"{reference}_vs_{c}_final_sampled_tv"] = GE2.policy_shift_tv(
            ref["E_prim"]["sampled"]["action_dist"],
            per_arm[c]["E_prim"]["sampled"]["action_dist"])
    return out


def load_prior_arms(outroot, seed, arms=("A", "B", "C", "D")):
    """Read already-completed arm records from disk (read-only) so a single new arm can be
    compared against them without rerunning or modifying them."""
    prior = {}
    for a in arms:
        p = os.path.join(outroot, f"arm{a}_seed{seed}", "pilot_arm.json")
        if os.path.exists(p):
            prior[a] = json.load(open(p))
    return prior


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2b-D Gate-2 NON-REGISTERED one-seed pilot")
    ap.add_argument("--seed", type=int, default=PILOT_SEED)
    ap.add_argument("--arms", default=",".join(PILOT_ARMS))
    ap.add_argument("--target-eps", type=int, default=PILOT_EPS)
    ap.add_argument("--curve-eps", default=",".join(str(e) for e in PILOT_CURVE_EPS))
    ap.add_argument("--block-secs", type=float, default=570.0)
    ap.add_argument("--outroot",
                    default=os.path.join(_HERE, "stage2b_d_gate2_pilot_seed6"))
    ap.add_argument("--driver", default=sys.executable)
    ap.add_argument("--max-blocks", type=int, default=10)
    ap.add_argument("--eval-only", action="store_true",
                    help="skip training; only (re)build the pilot report from existing runs")
    ap.add_argument("--reference", default="B",
                    help="reference arm for the descriptive comparison (default B = full UTD)")
    ap.add_argument("--controls", default="A",
                    help="comma-separated control arms subtracted from the reference")
    ap.add_argument("--report-name", default="pilot_report.json",
                    help="report filename under --outroot (kept separate for extra arms so a "
                         "prior report is never overwritten)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    arms = [a for a in args.arms.split(",") if a.strip()]
    curve_eps = [int(x) for x in args.curve_eps.split(",") if x.strip() != ""]
    controls = tuple(c for c in args.controls.split(",") if c.strip())

    # ---- safety gate: pilot must stay OUTSIDE the registered seed set ----
    if int(args.seed) in set(int(s) for s in G2.SEEDS):
        print(f"REFUSING: pilot seed {args.seed} collides with a registered Gate-2 seed "
              f"{G2.SEEDS}. The pilot must use a disjoint seed so the registered campaign is "
              f"untouched.")
        return 2

    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)
    snap, snap_h = B.build_snapshot()
    snap_cache = G2.build_snap_cache(snap)
    cfg_fp = CKPT.config_fingerprint()

    print(f"[pilot] NON-REGISTERED DIAGNOSTIC  seed={args.seed} arms={arms} "
          f"target_eps={args.target_eps} curve_eps={curve_eps}", flush=True)
    print(f"[pilot] snapshot={snap_h} config_fingerprint={cfg_fp} "
          f"geometry=common.geometry_for (identical to registered campaign)", flush=True)

    if args.dry_run:
        for arm in arms:
            outdir = os.path.join(args.outroot, f"arm{arm}_seed{args.seed}")
            print(f"[dry-run] {arm}/{args.seed} -> {outdir}")
        print("[dry-run] no training launched.")
        return 0

    os.makedirs(args.outroot, exist_ok=True)
    t0 = time.time()
    # prior arms already on disk (read-only) so a single new arm can be compared against them
    per_arm = load_prior_arms(args.outroot, args.seed)
    loaded = sorted(k for k in per_arm)
    if loaded:
        print(f"[pilot] loaded prior arm records from disk: {loaded}", flush=True)
    ran = {}
    for arm in arms:
        outdir = os.path.join(args.outroot, f"arm{arm}_seed{args.seed}")
        os.makedirs(outdir, exist_ok=True)
        nb = 0
        if not args.eval_only:
            nb = run_one(arm, args.seed, args.target_eps, args.block_secs, outdir,
                         driver=args.driver, max_blocks=args.max_blocks, curve_eps=curve_eps)
        rec = evaluate_arm(arm, args.seed, outdir, snap_cache, snap_h)
        per_arm[arm] = rec
        ran[arm] = nb
        print(f"[pilot] DONE {arm}/{args.seed}: blocks={nb} "
              f"E_prim_sampled_rec={rec['E_prim']['sampled']['recovery_mean']:.4f} "
              f"E_prim_sampled_disc={rec['E_prim']['sampled']['discovery_rate']:.3f}", flush=True)

    comparison = build_comparison(per_arm, reference=args.reference, controls=controls)
    report = {
        "kind": "NON-REGISTERED DIAGNOSTIC PILOT (Decision B)",
        "registration_untouched": True,
        "seed": int(args.seed), "arms_run": arms, "arms_present": sorted(per_arm),
        "reference": args.reference, "controls": list(controls),
        "target_eps": int(args.target_eps),
        "curve_eps": curve_eps,
        "snapshot_hash": snap_h, "config_fingerprint": cfg_fp,
        "geometry_source": "stage2b_d_gate2_common.geometry_for (registered §10.5)",
        "wall_seconds": round(time.time() - t0, 1),
        "per_arm": per_arm,
        "comparison": comparison,
    }
    report_path = os.path.join(args.outroot, args.report_name)
    _wj(report_path, report)
    print(f"[pilot] report -> {report_path}", flush=True)
    print(json.dumps(comparison.get("final_E_prim_sampled", {}), indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
