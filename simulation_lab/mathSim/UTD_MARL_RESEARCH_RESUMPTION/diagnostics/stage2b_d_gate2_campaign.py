"""
stage2b_d_gate2_campaign.py
===========================

Top-level orchestrator for the **registered** Stage 2b-D Gate-2 campaign (preregistration
amendment Rev 4, §10.11): 4 arms {A,B,C,D} x 6 seeds {0..5} x 500 episodes, ONE worker, sequential,
randomized patch location, validated checkpoint/resume.

Design
------
For each (arm, seed) run, drive the validated Gate-2 block driver
(``stage2b_d_gate2_runner.py``) as a sequence of fresh-process resumable BLOCKS until the registered
episode budget is reached.  Each run writes ONLY under ``<outroot>/arm{X}_seed{Y}/`` (never
overwrites Gate-1 or Stage 2b-B/C artifacts).  When a run completes, restore its final
episode-boundary checkpoint and evaluate the two-tier held-out sets (E_prim primary, E_gen Tier-3).

After all runs, apply the preregistered statistics (``stage2b_d_gate2_stats``): paired
B-A / B-C / B-D, one-sided sign-flip permutation, Holm-Bonferroni, evidence tiers.

RESUME
------
Re-running the orchestrator skips completed runs, resumes partial runs from their last valid
checkpoint, and never reduces the episode budget or seed count.  A corrupt/incompatible checkpoint
raises and stops that run rather than silently restarting (mandate §5).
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

import stage2b_b_ppo as B              # noqa: E402
import stage2b_d_ckpt as CKPT          # noqa: E402
import stage2b_d_gate2_common as G2    # noqa: E402
import stage2b_d_gate2_eval as GE2     # noqa: E402
import stage2b_d_gate2_stats as GS     # noqa: E402

RUNNER = os.path.join(_HERE, "stage2b_d_gate2_runner.py")
ARMS = ["A", "B", "C", "D"]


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


# ------------------------------------------------------------------ one run
def run_one(arm, seed, target_eps, block_secs, outdir, *, driver, max_blocks, verbose=True):
    blocks_dir = os.path.join(outdir, "blocks")
    n_blocks = 0
    while True:
        cmd = [driver, RUNNER, "--mode", "block", "--arm", arm, "--seed", str(seed),
               "--target-eps", str(target_eps), "--outdir", outdir,
               "--block-secs", str(block_secs), "--curve-eval", "--tag", f"{arm}_{seed}"]
        t = time.time()
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"block failed for arm {arm} seed {seed} (rc={proc.returncode}):\n"
                               f"{proc.stdout}\n{proc.stderr}")
        blk_path = _latest_block(blocks_dir)
        blk = json.load(open(blk_path)) if blk_path else {}
        if verbose:
            print(f"[{arm}/{seed}] block {blk.get('block_index')} "
                  f"eps {blk.get('start_episodes')}->{blk.get('end_episodes')} "
                  f"stop={blk.get('stop_reason')} wall={round(time.time()-t,1)}s", flush=True)
        n_blocks += 1
        if blk.get("complete"):
            return n_blocks
        if n_blocks >= max_blocks:
            raise RuntimeError(f"arm {arm} seed {seed} exceeded block cap ({max_blocks})")


def evaluate_seed(arm, seed, outdir, snap_cache, snap_h):
    """Restore the final episode-boundary checkpoint and run the two-tier held-out evaluation."""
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

    ev = GE2.final_eval(env, policy, snap_cache, seed)

    rec = {
        "arm": arm, "seed": int(seed),
        "snapshot_hash": snap_h, "config_fingerprint": CKPT.config_fingerprint(),
        "episodes_done": int(rs["progress"]["episodes_done"]),
        "E_prim": ev["E_prim"], "E_gen": ev["E_gen"],
        "policy_shift_tv": ev["policy_shift_tv"],
        "final_agent_hashes": {
            "actor": CKPT._sha_state_dict(policy.actor.state_dict()),
            "critic": CKPT._sha_state_dict(policy.critic.state_dict()),
        },
    }
    _wj(os.path.join(outdir, "gate2_seed.json"), rec)
    return rec


def _seed_eval_done(outdir):
    p = os.path.join(outdir, "gate2_seed.json")
    if not os.path.exists(p):
        return False
    try:
        rec = json.load(open(p))
        return (rec.get("episodes_done") is not None
                and rec.get("E_prim", {}).get("sampled", {}).get("recovery_mean") is not None)
    except Exception:
        return False


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 2b-D Gate-2 registered campaign orchestrator")
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--seeds", default=",".join(str(s) for s in G2.SEEDS))
    ap.add_argument("--target-eps", type=int, default=G2.TARGET_EPS)
    ap.add_argument("--block-secs", type=float, default=570.0)
    ap.add_argument("--outroot", default=os.path.join(_HERE, "stage2b_d_gate2_runs"))
    ap.add_argument("--driver", default=sys.executable)
    ap.add_argument("--max-blocks", type=int, default=40)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    arms = [a for a in args.arms.split(",") if a.strip()]
    seeds = [int(s) for s in args.seeds.split(",") if s.strip() != ""]

    if len(seeds) != len(G2.SEEDS) or set(seeds) != set(G2.SEEDS):
        print(f"WARNING: seeds {seeds} != registered {G2.SEEDS}")

    B.activate("accelerated")
    B.limit_threads(1)
    torch.set_num_threads(1)
    snap, snap_h = B.build_snapshot()
    snap_cache = G2.build_snap_cache(snap)
    cfg_fp = CKPT.config_fingerprint()

    print(f"[campaign] arms={arms} seeds={seeds} target_eps={args.target_eps} "
          f"snapshot={snap_h} fingerprint={cfg_fp}", flush=True)
    print(f"[campaign] campaign size = {len(arms)} arms x {len(seeds)} seeds = "
          f"{len(arms)*len(seeds)} runs; randomized-location geometry "
          f"G=|T|x|D4_EVEN|={len(G2.training_pool())}; CENTRE_BASE={G2.CENTRE_BASE}", flush=True)

    if args.dry_run:
        for arm in arms:
            for seed in seeds:
                outdir = os.path.join(args.outroot, f"arm{arm}_seed{seed}")
                print(f"[dry-run] {arm}/{seed} -> {outdir}")
        print("[dry-run] no training launched.")
        return 0

    os.makedirs(args.outroot, exist_ok=True)
    t_campaign = time.time()
    per_seed_final = {a: {} for a in arms}

    for arm in arms:
        for seed in seeds:
            outdir = os.path.join(args.outroot, f"arm{arm}_seed{seed}")
            os.makedirs(outdir, exist_ok=True)
            if _seed_eval_done(outdir):
                print(f"[campaign] SKIP {arm}/{seed} (already evaluated)", flush=True)
                per_seed_final[arm][seed] = json.load(open(os.path.join(outdir, "gate2_seed.json")))
                continue
            tr = time.time()
            nb = run_one(arm, seed, args.target_eps, args.block_secs, outdir,
                         driver=args.driver, max_blocks=args.max_blocks)
            rec = evaluate_seed(arm, seed, outdir, snap_cache, snap_h)
            per_seed_final[arm][seed] = rec
            print(f"[campaign] DONE {arm}/{seed}: blocks={nb} "
                  f"E_prim_sampled_rec={rec['E_prim']['sampled']['recovery_mean']:.4f} "
                  f"wall={round(time.time()-tr,1)}s", flush=True)

    # ---- preregistered decision ----
    incomplete = {a: sorted(set(seeds) - set(per_seed_final[a].keys())) for a in arms}
    any_incomplete = any(incomplete[a] for a in arms)
    decision = GS.compute_decision(
        per_seed_final, n_seeds=len(seeds),
        inconclusive=any_incomplete,
        inconclusive_reason=({"incomplete_runs": incomplete} if any_incomplete else None))
    decision["campaign"] = {
        "arms": arms, "seeds": seeds, "target_eps": args.target_eps,
        "runs": len(arms) * len(seeds), "episodes_total": len(arms) * len(seeds) * args.target_eps,
        "snapshot_hash": snap_h, "config_fingerprint": cfg_fp,
        "wall_seconds_campaign": round(time.time() - t_campaign, 1),
    }
    _wj(os.path.join(args.outroot, "gate2_decision.json"), decision)
    _wj(os.path.join(args.outroot, "gate2_per_seed_final.json"),
        {a: {str(s): per_seed_final[a][s] for s in per_seed_final[a]} for a in arms})

    print(json.dumps({"tier": decision["tiers"]["tier"],
                      "p_values": decision["p_values"],
                      "holm": {k: v["reject"] for k, v in decision["holm"].items()}},
                     indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
