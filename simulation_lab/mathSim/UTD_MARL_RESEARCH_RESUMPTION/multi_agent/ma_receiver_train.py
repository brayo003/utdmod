"""
multi_agent/ma_receiver_train.py
================================
Stage B5, deliverable: **P-B receiver fine-tuning** (preregistration §D5-7, **Rev 3.1**).

WHY THIS EXISTS
---------------
The B5 receiver must be **exploitation-capable** before the campaign can test whether
sender-created substrate modifications improve it (§D5-6/§D5-7).  The P-B receiver
(`ma_sender.make_pb_receiver`) is an **untrained** transfer-and-extend scaffold: the frozen
navigation rows are preserved and the HARVEST row is independently initialised.  This module
executes the **documented, separately authorized learning protocol** that turns it into a
trained 6-action policy — and produces the **training-matched C-Tr control** (the frozen
5-action actor fine-tuned under the *identical* treatment).

WHAT IT ESTABLISHES / DOES NOT ESTABLISH
----------------------------------------
* ESTABLISHES: whether a 6-action receiver can **learn productive harvesting** under the
  registered W2 substrate with a scripted sender active (a **learning signal**, §D5-7).
* DOES NOT ESTABLISH: the B5 transfer/exploitation *contrast*.  That is the campaign, which
  remains **separately gated** (§13).  The B5 campaign is NOT run here.

REGISTERED PROTOCOL (fixed before execution — §D5-7 / deviation D-B5-4)
-----------------------------------------------------------------------
* Object of learning: receiver PPO on its own task reward, scripted sender ACTIVE.
* Environment: Arm A, `coupling=real`, registered W2 {κM=0.5, κR=1.0, M_ref=0.05},
  `obs_mode="resource_only"`; frozen `make_ma_env` defaults.
* Budget: `TRAIN_EPS=300`, `STEPS=800`, seeds `{500..505}`; held-out `{600..602}`;
  PPO `epochs=4`, `mini_batch_size=128`; frozen `PPO_KW` (no tuning).
* Deposit target: RANDOMIZED per episode over the opportunity lattice `{8,16,24}²`
  (deterministic per `(seed, episode)`; `TARGET_BASE=700000`).
* Receiver starts: frozen cyclic 8-compass starts `F.TRAIN_STARTS` (`e mod 8`); the B5 test
  start `(16,20)` is held out from training.

READ-ONLY w.r.t. every frozen source.  Imports (never edits) `ma_runner`, `ma_env`,
`ma_sender`, `stage2b_b_ppo`, `faithful_marl_env`, `ppo_architecture`.  Atomic writes; a valid
completed artifact is never overwritten.
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))
_RES = os.path.dirname(_HERE)
_CAL = os.path.join(_RES, "UTD_STAGE_C_CALIBRATION", "scripts")
_CAL_ML = os.path.join(_CAL, "MARL_LEARNING")
_RES_SCRIPTS = os.path.join(_RES, "scripts")
_ACC = os.path.join(_RES, "accelerated_backend")
_DIAG = os.path.join(_RES, "diagnostics")
for _p in (_ACC, _CAL_ML, _RES_SCRIPTS, _DIAG, _HERE, _CAL):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import torch  # noqa: E402
from torch.distributions import Categorical  # noqa: E402

import ma_env as ME  # noqa: E402
import ma_runner as R  # noqa: E402
import ma_sender as MS  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
from faithful_marl_env import HARVEST, REST  # noqa: E402
from ppo_architecture import RolloutBuffer  # noqa: E402

OBS_DIM = ME.OBS_DIM
STEPS = F.STEPS
TRAIN_EPS = 300
EPOCHS = 4
MINIBATCH = 128
W2 = {"kappa_cap": 0.5, "kappa_regen": 1.0, "M_ref": 0.05}
OBS_MODE = "resource_only"
TRAIN_SEEDS = [500, 501, 502, 503, 504, 505]
HELDOUT_SEEDS = [600, 601, 602]
OPPORTUNITY = [(x, y) for x in (8, 16, 24) for y in (8, 16, 24)]   # 9-cell lattice
RECEIVER_STARTS = list(F.TRAIN_STARTS)                              # frozen 8-compass cyclic
TARGET_BASE = 700000
NP_BASE = F.NP_BASE
OUTDIR_DEFAULT = os.path.join(_HERE, "receiver_train_runs")
REPORT_JSON = os.path.join(_HERE, "stage_b5_receiver_learning.json")

VARIANTS = {"pb": 6, "ctr": 5}


# ---------------------------------------------------------------------------- io
def _write_json_atomic(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str)
    os.replace(tmp, path)


def _save_actor_atomic(path: str, policy, meta: dict):
    tmp = path + ".tmp"
    torch.save({"actor": policy.actor.state_dict(), "meta": meta}, tmp)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------- env / policy
def _build_env(seed: int) -> ME.MATwoAgentEnv:
    return ME.make_ma_env(
        "A", seed=seed, grid_size=F.GRID, n_agents=2, max_steps=STEPS,
        impulse_magnitude=F.IMPULSE, resource_regen_rate=F.REGEN, harvest_yield=F.YIELD,
        coupling=True, obs_mode=OBS_MODE, **W2)


def _build_receiver(variant: str, seed: int):
    """(policy, n_actions, action_map_or_None, meta)."""
    if variant == "pb":
        policy, meta = MS.make_pb_receiver(policy_seed=seed, init_seed=seed)
        return policy, 6, None, meta
    policy, amap, meta = MS.load_frozen_receiver(policy_seed=seed)     # C-Tr (5-action)
    return policy, 5, list(amap), meta


def _draw_target(seed: int, ep: int):
    rng = np.random.default_rng([TARGET_BASE + int(seed), int(ep)])
    return OPPORTUNITY[int(rng.integers(0, len(OPPORTUNITY)))]


def _l2_actor_delta(init_state: dict, policy) -> float:
    s = 0.0
    for k, v in policy.actor.state_dict().items():
        s += float(((v.detach().cpu() - init_state[k]) ** 2).sum())
    return float(np.sqrt(s))


# ---------------------------------------------------------------------------- rollout
def _rollout(env, policy, snap, target, start_receiver, seed, ep_key,
             n_actions, action_map, train: bool, greedy: bool):
    """Sender = scripted (on `target`); receiver = policy.  Returns (metrics, buffer|None)."""
    sender, receiver = R.assign_roles(False)             # (0, 1)
    positions = [None, None]
    positions[sender] = tuple(target)                     # sender starts ON the opportunity
    positions[receiver] = tuple(start_receiver)
    obs = R.restore_episode_two(env, snap, positions, seed, ep_key)
    ctl = MS.ScriptedSender(target)
    buf = (RolloutBuffer(OBS_DIM, n_actions, STEPS, gamma=F.PPO_KW["gamma"],
                         lam=F.PPO_KW["lam"], estimator="gae") if train else None)

    a_counts = np.zeros(n_actions, dtype=np.int64)
    rh_sum = rec_sum = tot_sum = yld_sum = 0.0
    harvest_steps = sender_harvests = 0
    ent_sum = 0.0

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
                if greedy:
                    a_raw = int(torch.argmax(logits).item())
                else:
                    a_raw, _ = policy.select_action(obs[receiver])
                logp, val = 0.0, 0.0
        a_rec = int(a_raw if action_map is None else action_map[a_raw])
        if a_rec == HARVEST:
            harvest_steps += 1

        prev = obs
        act = [None, None]
        act[sender] = a_send
        act[receiver] = a_rec
        obs, rews, dones, _ = env.step(act)

        rec = [x for x in env.last_records if x["agent"] == receiver][0]
        rh_sum += float(rec["harvest"])
        rec_sum += float(rec["recovery"])
        tot_sum += float(rec["total"])
        yld_sum += float(rec["yield"])
        a_counts[a_raw] += 1

        if buf is not None:
            buf.add(prev[receiver], a_raw, logp, float(rews[receiver]), val,
                    done=False, truncated=bool(dones[receiver]),
                    agent_id=receiver, episode_id=ep_key)

    metrics = {
        "target": [int(target[0]), int(target[1])],
        "start": [int(start_receiver[0]), int(start_receiver[1])],
        "steps": STEPS,
        "r_harvest": rh_sum, "r_recovery": rec_sum, "r_total": tot_sum, "yield_sum": yld_sum,
        "harvest_actions": int(harvest_steps),
        "harvest_fraction": float(harvest_steps) / float(STEPS),
        "action_counts": a_counts.tolist(),
        "entropy_mean": ent_sum / STEPS,
        "sender_harvests": int(sender_harvests),
    }
    return metrics, buf


# ---------------------------------------------------------------------------- one training run
def train_one(variant: str, seed: int, outdir: str,
              train_eps: int = TRAIN_EPS) -> dict:
    """Fine-tune one (variant, seed).  Atomic per-episode persistence; never overwrites a
    completed artifact."""
    os.makedirs(outdir, exist_ok=True)
    ckpt_path = os.path.join(outdir, f"{variant}_seed{seed}.pt")
    prog_path = os.path.join(outdir, f"{variant}_seed{seed}.progress.json")
    if os.path.exists(ckpt_path):
        return {"variant": variant, "seed": seed, "status": "exists", "checkpoint": ckpt_path}

    t0 = time.time()
    try:
        R.configure_runtime()
        np.random.seed(NP_BASE + int(seed))
        snap, snap_h = F.build_snapshot()

        policy, n_actions, action_map, meta = _build_receiver(variant, seed)
        init_state = {k: v.detach().cpu().clone() for k, v in policy.actor.state_dict().items()}
        env = _build_env(seed)

        episodes = []
        for e in range(train_eps):
            target = _draw_target(seed, e)
            start = RECEIVER_STARTS[e % len(RECEIVER_STARTS)]
            m, buf = _rollout(env, policy, snap, target, start, seed, e,
                              n_actions, action_map, train=True, greedy=False)
            upd = policy.update(buf, epochs=EPOCHS, mini_batch_size=MINIBATCH)
            m["episode"] = e
            m["weight_delta"] = _l2_actor_delta(init_state, policy)
            m["update"] = upd
            episodes.append(m)
            _write_json_atomic(prog_path, {
                "variant": variant, "seed": seed, "snapshot_hash": snap_h,
                "n_actions": n_actions, "identity": meta.get("identity"),
                "trained_protocol": "D5-7/Rev3.1", "done_episodes": e + 1,
                "episodes": episodes})

        _save_actor_atomic(ckpt_path, policy, {**{k: v for k, v in meta.items()},
                                               "trained": True, "train_eps": train_eps,
                                               "seed": seed, "variant": variant,
                                               "snapshot_hash": snap_h})
        peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
        return {"variant": variant, "seed": seed, "status": "completed",
                "checkpoint": ckpt_path, "progress": prog_path,
                "identity": meta.get("identity"), "n_actions": n_actions,
                "snapshot_hash": snap_h, "wall_seconds": round(time.time() - t0, 1),
                "peak_rss_mb": round(peak_mb, 1),
                "steps_per_s": round(train_eps * STEPS / max(1e-9, time.time() - t0), 1)}
    except Exception:
        return {"variant": variant, "seed": seed, "status": "error",
                "error": traceback.format_exc()}


def _load_progress(outdir: str, variant: str, seed: int) -> dict:
    p = os.path.join(outdir, f"{variant}_seed{seed}.progress.json")
    with open(p) as f:
        return json.load(f)


def _load_trained_policy(outdir: str, variant: str, seed: int):
    policy, n_actions, action_map, meta = _build_receiver(variant, seed)
    ck = os.path.join(outdir, f"{variant}_seed{seed}.pt")
    sd = torch.load(ck, map_location="cpu", weights_only=False)["actor"]
    policy.actor.load_state_dict(sd, strict=True)
    return policy, n_actions, action_map, meta


# ---------------------------------------------------------------------------- acceptance
EVAL_EPS_PER_SEED = 3


def _heldout_fraction(env, snap, policy, n_actions, action_map, heldout, greedy, base_ep):
    """Mean receiver harvest fraction over the held-out environment seeds.

    The held-out seeds are **environment** seeds (never used for updates); the policy is a
    trained receiver evaluated on them.  Mirrors the prior's scheme exactly (same `env`,
    same held-out seed -> target/rng), differing only in the policy.
    """
    R.configure_runtime()
    fracs = []
    for hs in heldout:
        for j in range(EVAL_EPS_PER_SEED):
            ep = base_ep + j                              # disjoint ep_key space
            m, _ = _rollout(env, policy, snap, _draw_target(hs, ep),
                            RECEIVER_STARTS[j % len(RECEIVER_STARTS)], hs, ep,
                            n_actions, action_map, train=False, greedy=greedy)
            fracs.append(m["harvest_fraction"])
    return float(np.mean(fracs))


def evaluate_learning(outdir: str, seeds=None, heldout=None) -> dict:
    """Compute the §D5-7 pre-registered learning signal + matched-control comparison."""
    seeds = seeds or TRAIN_SEEDS
    heldout = heldout or HELDOUT_SEEDS
    rep = {"protocol": "D5-7/Rev3.1", "train_eps": TRAIN_EPS, "steps": STEPS,
           "train_seeds": seeds, "heldout_seeds": heldout,
           "opportunity_lattice": [list(c) for c in OPPORTUNITY], "per_seed": {}, "errors": {}}

    # --- untrained P-B prior on held-out seeds (sampled; the initialisation's own HARVEST mass)
    R.configure_runtime()
    prior_policy, _m6 = MS.make_pb_receiver(policy_seed=0, init_seed=0)
    rep["prior_harvest_fraction_sampled"] = None
    env = _build_env(seeds[0])
    snap, _ = F.build_snapshot()
    try:
        rep["prior_harvest_fraction_sampled"] = _heldout_fraction(
            env, snap, prior_policy, 6, None, heldout, greedy=False, base_ep=90_000)
    except Exception:
        rep["errors"]["prior"] = traceback.format_exc()
    prior = rep["prior_harvest_fraction_sampled"] or 0.0

    # --- per-seed learning curves + final harvest fraction
    agg_first, agg_last, agg_final_frac = [], [], []
    for s in seeds:
        try:
            prog = _load_progress(outdir, "pb", s)
            eps = prog["episodes"]
            n = len(eps)
            k = max(1, int(round(0.2 * n)))
            rh = [e["r_harvest"] for e in eps]
            frac = [e["harvest_fraction"] for e in eps]
            first_mean = float(np.mean(rh[:k]))
            last_mean = float(np.mean(rh[-k:]))
            final_frac = float(np.mean(frac[-k:]))
            agg_first.append(first_mean)
            agg_last.append(last_mean)
            agg_final_frac.append(final_frac)
            rep["per_seed"][str(s)] = {
                "done_episodes": prog.get("done_episodes"),
                "r_harvest_first20": first_mean, "r_harvest_last20": last_mean,
                "r_harvest_delta": last_mean - first_mean,
                "harvest_fraction_last20": final_frac,
                "harvest_fraction_first20": float(np.mean(frac[:k])),
                "entropy_first": eps[0]["entropy_mean"], "entropy_last": eps[-1]["entropy_mean"],
                "weight_delta_final": eps[-1].get("weight_delta"),
                "signal_increase": bool(last_mean > first_mean),
            }
        except Exception:
            rep["errors"][f"pb_seed{s}"] = traceback.format_exc()

    A = bool(np.mean(agg_last) > np.mean(agg_first)) if agg_last else False
    final_frac_agg = float(np.mean(agg_final_frac)) if agg_final_frac else 0.0
    B = bool(final_frac_agg >= max(0.05, 3.0 * prior))
    n_inc = sum(1 for v in rep["per_seed"].values() if v.get("signal_increase"))

    # --- held-out evaluation: each trained P-B / C-Tr policy on the held-out env seeds
    rep["heldout"] = {}
    for variant in ("pb", "ctr"):
        try:
            per_policy = {}
            for ps in seeds:
                pol, na, am, _ = _load_trained_policy(outdir, variant, ps)
                per_policy[str(ps)] = {
                    "greedy": _heldout_fraction(env, snap, pol, na, am, heldout,
                                                greedy=True, base_ep=50_000),
                    "sampled": _heldout_fraction(env, snap, pol, na, am, heldout,
                                                 greedy=False, base_ep=50_000)}
            rep["heldout"][variant] = {
                "per_policy": per_policy,
                "harvest_fraction_greedy": float(np.mean(
                    [v["greedy"] for v in per_policy.values()])),
                "harvest_fraction_sampled": float(np.mean(
                    [v["sampled"] for v in per_policy.values()]))}
        except Exception:
            rep["heldout"][variant] = {"error": traceback.format_exc()}

    pb_heldout = rep["heldout"].get("pb", {}).get("harvest_fraction_sampled")
    C = bool(pb_heldout is not None and pb_heldout > prior)

    rep["acceptance"] = {
        "A_train_curve_increases": A,
        "aggregate_r_harvest_first20": float(np.mean(agg_first)) if agg_first else None,
        "aggregate_r_harvest_last20": float(np.mean(agg_last)) if agg_last else None,
        "B_harvest_fraction_nontrivial": B,
        "final_harvest_fraction": final_frac_agg,
        "threshold_max(0.05,3*prior)": max(0.05, 3.0 * prior),
        "prior_harvest_fraction": prior,
        "seeds_with_increase": int(n_inc), "n_seeds": len(rep["per_seed"]),
        "C_heldout_trained_gt_prior": C,
        "pb_heldout_harvest_sampled": pb_heldout,
    }
    rep["exploitation_capable"] = bool(A and B and C)
    rep["verdict"] = ("LEARNING SIGNAL CONFIRMED — receiver exploitation-capable"
                      if rep["exploitation_capable"]
                      else "NO LEARNING SIGNAL — receiver NOT exploitation-capable (escalate to P-A)")
    return rep


# ---------------------------------------------------------------------------- CLI
def _run_matrix(outdir: str, workers: int):
    jobs = [(v, s) for v in ("pb", "ctr") for s in TRAIN_SEEDS]
    ctx = mp.get_context("spawn")
    results = []
    with ProcessPoolExecutor(max_workers=max(1, workers), mp_context=ctx) as ex:
        futs = {ex.submit(train_one, v, s, outdir): (v, s) for v, s in jobs}
        from concurrent.futures import as_completed
        for fut in as_completed(futs):
            v, s = futs[fut]
            try:
                r = fut.result()
            except Exception:
                r = {"variant": v, "seed": s, "status": "error",
                     "error": traceback.format_exc()}
            results.append(r)
            print(f"[train] variant={v} seed={s} status={r.get('status')} "
                  f"wall={r.get('wall_seconds')}s {r.get('error','') and r['error'].splitlines()[-1]}",
                  flush=True)
    return results


def main():
    ap = argparse.ArgumentParser(description="B5 P-B receiver fine-tuning (§D5-7 / Rev 3.1)")
    ap.add_argument("--mode", choices=["train", "accept", "smoke"], default="train")
    ap.add_argument("--outdir", default=OUTDIR_DEFAULT)
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--train-eps", type=int, default=TRAIN_EPS)
    ap.add_argument("--seeds", type=int, nargs="*", default=None)
    args = ap.parse_args()

    if args.mode == "smoke":
        r = train_one("pb", TRAIN_SEEDS[0], os.path.join(args.outdir, "_smoke"), train_eps=2)
        print(json.dumps(r, indent=2, default=str)[:1500])
        return

    if args.mode == "train":
        res = _run_matrix(args.outdir, args.workers)
        n_ok = sum(1 for r in res if r.get("status") in ("completed", "exists"))
        print(f"[train] done: {n_ok}/{len(res)} ok -> {args.outdir}", flush=True)
        return

    rep = evaluate_learning(args.outdir, seeds=args.seeds or TRAIN_SEEDS)
    _write_json_atomic(REPORT_JSON, rep)
    print("=" * 78)
    print("B5 receiver learning-signal acceptance (§D5-7 / Rev 3.1)")
    print("=" * 78)
    print(json.dumps(rep["acceptance"], indent=2, default=str))
    print(f"exploitation_capable = {rep['exploitation_capable']}")
    print(f"verdict = {rep['verdict']}")
    print(f"-> {REPORT_JSON}")
    if rep["errors"]:
        print("ERRORS:", list(rep["errors"]))


if __name__ == "__main__":
    main()
