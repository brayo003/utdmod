"""
stage2b_d_gate1_runner.py
=========================

Gate-1 BLOCK RUNNER for Stage 2b-D (registered learnability control).

Scope (preregistration STAGE2B_D_PREREGISTRATION.md §2/§4):
  * arm A (resource_only) only;
  * the FIVE registered seeds, run SEQUENTIALLY, ONE worker at a time;
  * 500 episodes per seed, executed as fresh-process blocks using the validated
    ``stage2b_d_ckpt_harness`` driver (one CLI invocation = one resumable block);
  * per-checkpoint curve evaluation at 16/64/128/256/500 (sampled + greedy);
  * per-seed output directories (never overwrites Stage 2b-B/C or prior validation artifacts).

SAFETY GATES (refuse to launch unless satisfied):
  * ``--seeds`` must list EXACTLY the five registered seeds;
  * ``--g1b-threshold`` must be supplied (the preregistered calibrated blind-opportunity value);
    the runner will not silently substitute the blind-baseline placeholder.
  * ``--dry-run`` prints the block plan without executing anything.

This module changes NO scientific parameter; it only orchestrates the validated driver and the
Gate-1 evaluation module.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import stage2b_b_ppo as B            # noqa: E402
import stage2b_d_ckpt as CKPT        # noqa: E402
import stage2b_d_gate1_eval as GE    # noqa: E402

HARNESS = os.path.join(_HERE, "stage2b_d_ckpt_harness.py")
ARM = "A"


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


def run_one_seed(seed, target_eps, block_secs, seed_outdir, *, driver, max_blocks,
                 dry_run=False, verbose=True):
    """Drive one seed to completion as a sequence of fresh-process blocks."""
    blocks_dir = os.path.join(seed_outdir, "blocks")
    plan = []
    block_idx = 0
    while True:
        cmd = [driver, HARNESS, "--mode", "block", "--arm", ARM, "--seed", str(seed),
               "--target-eps", str(target_eps), "--outdir", seed_outdir,
               "--block-secs", str(block_secs), "--curve-eval", "--tag", f"seed{seed}"]
        plan.append(cmd)
        if dry_run:
            block_idx += 1
            if block_idx >= max_blocks:
                break
            continue
        t = time.time()
        proc = subprocess.run(cmd, capture_output=True, text=True)
        tail = (proc.stdout or "").strip().splitlines()[-1:] or [""]
        if proc.returncode != 0:
            raise RuntimeError(f"block failed for seed {seed} (rc={proc.returncode}):\n"
                               f"{proc.stdout}\n{proc.stderr}")
        blk_path = _latest_block(blocks_dir)
        blk = json.load(open(blk_path)) if blk_path else {}
        if verbose:
            print(f"[seed {seed}] block {blk.get('block_index')} "
                  f"eps {blk.get('start_episodes')}->{blk.get('end_episodes')} "
                  f"stop={blk.get('stop_reason')} wall={round(time.time()-t,1)}s")
        if blk.get("complete"):
            break
        block_idx += 1
        if block_idx >= max_blocks:
            raise RuntimeError(f"seed {seed} exceeded block cap ({max_blocks}) without completing")
    return plan


def evaluate_seed(seed, seed_outdir, snap, snap_h):
    """Rebuild the final policy from the last checkpoint and evaluate it (sampled + greedy)."""
    ckpt_path = os.path.join(seed_outdir, "latest.ckpt.pt")
    rs = CKPT.latest_valid(ckpt_path, expect_arm=ARM, expect_seed=seed)
    if rs is None:
        raise RuntimeError(f"no valid checkpoint for seed {seed} at {ckpt_path}")
    if rs.get("snapshot_hash") != snap_h:
        raise CKPT.CheckpointIncompatible(
            f"seed {seed} checkpoint snapshot {rs.get('snapshot_hash')} != run {snap_h}")

    env = B.make_kind_env(ARM, seed)
    policy = B.make_policy(seed)
    CKPT.restore_into([policy], env, rs)

    final_eval = GE.eval_set(env, policy, snap, seed, B.EVAL_STARTS, ep_key_base=3000)
    initial = GE.initial_baseline(ARM, seed, snap, B.EVAL_STARTS)

    curve = {}
    for f in sorted(glob.glob(os.path.join(seed_outdir, "curve", "curve_ep*.json"))):
        c = json.load(open(f))
        curve[int(c["episode"])] = {"sampled": c["sampled"], "greedy": c["greedy"]}

    rec = {
        "seed": int(seed), "arm": ARM,
        "snapshot_hash": snap_h, "config_fingerprint": CKPT.config_fingerprint(),
        "episodes_done": int(rs["progress"]["episodes_done"]),
        "final_sampled": final_eval["sampled"], "final_greedy": final_eval["greedy"],
        "initial_sampled": initial["sampled"], "initial_greedy": initial["greedy"],
        "policy_shift_tv": {
            "sampled": GE.policy_shift_tv(initial["sampled"]["action_dist"],
                                          final_eval["sampled"]["action_dist"]),
            "greedy": GE.policy_shift_tv(initial["greedy"]["action_dist"],
                                         final_eval["greedy"]["action_dist"]),
        },
        "curve": curve,
        "final_agent_hashes": {
            "actor": CKPT._sha_state_dict(policy.actor.state_dict()),
            "critic": CKPT._sha_state_dict(policy.critic.state_dict()),
        },
    }
    _wj(os.path.join(seed_outdir, "gate1_seed.json"), rec)
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2b-D Gate-1 block runner (arm A)")
    ap.add_argument("--seeds", required=True,
                    help="comma-separated FIVE registered seeds, e.g. 11,22,33,44,55")
    ap.add_argument("--g1b-threshold", type=float, default=None,
                    help="preregistered calibrated blind-opportunity discovery value (required)")
    ap.add_argument("--target-eps", type=int, default=500)
    ap.add_argument("--block-secs", type=float, default=570.0)
    ap.add_argument("--outroot", default=os.path.join(_HERE, "stage2b_d_gate1_runs"))
    ap.add_argument("--random-reps", type=int, default=200)
    ap.add_argument("--driver", default=sys.executable)
    ap.add_argument("--max-blocks", type=int, default=40)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    seeds = [int(x) for x in args.seeds.split(",") if x.strip() != ""]

    # -------- safety gates --------
    if len(seeds) != 5:
        print(f"REFUSING: expected exactly 5 registered seeds, got {len(seeds)} ({seeds}). "
              f"Register the five seeds explicitly before a Gate-1 run.")
        return 2
    if args.g1b_threshold is None:
        print("REFUSING: --g1b-threshold not supplied. The preregistration requires the "
              "calibrated blind-opportunity value to be registered BEFORE the run; the runner "
              "will not silently substitute the blind-baseline placeholder.")
        return 2
    if len(set(seeds)) != len(seeds):
        print(f"REFUSING: duplicate seeds in {seeds}.")
        return 2

    B.activate("accelerated")
    B.limit_threads(1)
    snap, snap_h = B.build_snapshot()
    cfg_fp = CKPT.config_fingerprint()
    print(f"[runner] arm={ARM} seeds={seeds} target_eps={args.target_eps} "
          f"snapshot={snap_h} fingerprint={cfg_fp}")

    os.makedirs(args.outroot, exist_ok=True)
    plan = {}
    for s in seeds:
        seed_outdir = os.path.join(args.outroot, f"seed_{s}")
        os.makedirs(seed_outdir, exist_ok=True)
        plan[s] = run_one_seed(s, args.target_eps, args.block_secs, seed_outdir,
                               driver=args.driver, max_blocks=args.max_blocks,
                               dry_run=args.dry_run, verbose=not args.dry_run)

    if args.dry_run:
        for s in seeds:
            print(f"[dry-run seed {s}] first command:\n  {' '.join(plan[s][0])}")
        print("[dry-run] no training launched.")
        return 0

    # -------- evaluation + decision --------
    per_seed = {}
    for s in seeds:
        seed_outdir = os.path.join(args.outroot, f"seed_{s}")
        per_seed[s] = evaluate_seed(s, seed_outdir, snap, snap_h)
        print(f"[runner] seed {s} evaluated")

    random_bl = GE.random_policy_baseline(snap, reps=args.random_reps)
    decision = GE.compute_gate1_decision(per_seed, random_bl,
                                         g1b_threshold=args.g1b_threshold)
    out = {
        "gate": "Stage 2b-D Gate 1 (arm A learnability control)",
        "arm": ARM, "seeds": seeds, "target_eps": args.target_eps,
        "snapshot_hash": snap_h, "config_fingerprint": cfg_fp,
        "random_baseline": random_bl["eval_starts"],
        "decision": decision,
        "per_seed_recovery": {str(s): per_seed[s]["final_sampled"]["recovery_mean"] for s in seeds},
    }
    _wj(os.path.join(args.outroot, "gate1_decision.json"), out)
    print(json.dumps({"Gate1": decision["Gate1"], "G1-a": decision["G1-a"]["pass"],
                      "G1-b": decision["G1-b"]["pass"], "G1-c": decision["G1-c"]["pass"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
