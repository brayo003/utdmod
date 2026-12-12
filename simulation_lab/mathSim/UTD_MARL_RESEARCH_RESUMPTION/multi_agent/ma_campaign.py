"""
multi_agent/ma_campaign.py
==========================
Stage B5, deliverable: **the registered confirmatory campaign** (substrate-mediated
information transfer).  Governing document: `MULTI_AGENT_B5_PREREGISTRATION.md` **Rev 3.2**
(including the preserved Rev 1 / 2 / 3 / 3.1 text and the provenance erratum PE-1).

SCOPE / HARD BOUNDARY
---------------------
This module is **additive**.  It imports every frozen source **read-only** and never edits
the substrate, coupling, numerics, Numba settings, Gate-2 artifacts, or the Rev 3.2 receiver
checkpoints.

It provides:
  * the registered **arm orchestration** (A / B / C / D2 / D1; optional reference R*),
  * the registered **estimators** (`T_recv`, `D_recv_harvest`, `D_recv`, `D_coll`),
  * the **B5a pre-outcome null calibration** (`stage_b5_thresholds.json`),
  * the registered **statistics** (paired sign-flip + Holm over `{G3, G4, G5}`),
  * **atomic** per-unit persistence with **resume**,
  * a bounded **preflight** (`--mode preflight`) that validates arms + estimators WITHOUT
    running the registered treatment contrasts.

TWO MODES
---------
  `--mode preflight`  bounded wiring/estimator validation on NON-registered seeds; writes
                      `stage_b5_campaign_preflight.json`.  Safe to run now.
  `--mode campaign`   the registered 84-episode campaign + B5a + analysis; writes
                      `stage_b5_campaign.json`, `stage_b5_thresholds.json`,
                      `multi_agent_decision.json`.  **NOT AUTHORIZED** by §13 — this module
                      implements it but must not be launched until explicit authorization.

WHY `T_recv` AND `D_recv_harvest` ARE SEPARATE
---------------------------------------------
`T_recv` is the **behavioural** reception estimator (R1).  `D_recv_harvest` is the
**productive-exploitation** estimator (R2).  A behavioural response is not automatically
productive exploitation (§6, §9).  They are always reported separately.

READ-ONLY w.r.t. every frozen source.  Atomic writes; a valid completed unit is never
overwritten.  No direct messaging; the substrate is the only channel.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
import traceback
from typing import Dict, List, Optional, Sequence, Tuple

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
import ma_receiver_train as RT  # noqa: E402
import ma_verify as MV  # noqa: E402
import ma_b5_preflight as MP  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
import stagec_env as SCE  # noqa: E402
from stagec_analysis import signflip_pvalue, t_shift, holm, per_run_displacement  # noqa: E402
from faithful_marl_env import HARVEST, REST  # noqa: E402

# ---------------------------------------------------------------------------- registered config
STEPS = F.STEPS                                   # 800
GRID = F.GRID                                     # (32, 32)
CENTER = tuple(F.CENTER)                          # (16, 16) — registered opportunity / sender
RECEIVER_POS = (16, 20)                           # registered receiver start (held out of training)
CONTROL_CELL = (2, 2)                             # deposit-off control cell (G1)

# W2 registered pair (prereg §D5-2)
W2 = {"kappa_cap": 0.5, "kappa_regen": 1.0, "M_ref": 0.05}

# Registered evaluation seeds (§3.2) — from the held-out set {1000..1049}, disjoint from training
SEEDS = [1000, 1001, 1002, 1003, 1004, 1005]
DIRECTIONS = [("0->1", False), ("1->0", True)]    # (label, swap)

# B5 receiver production: P-B six-action, trained seeds {500..505} (§D5-7 / Rev 3.2)
PB_TRAIN_SEEDS = [500, 501, 502, 503, 504, 505]
PB_TRAIN_BASE = 500
PRIMARY_OBS_MODE = "resource_only"

# Registered thresholds (§7.2)
M_TV = 0.05                                       # meaningful behavioural effect (G3/G4)
G1_DEPOSIT_MIN = 1e-9                             # ΔM at the opportunity
G2_RECV_OBS_MIN = 5.1489e-6                       # 3 × M_center_sd (frozen anchor)
ALPHA = 0.05
HOLM_FAMILY = ("G3", "G4", "G5")

# Episode boundary key: identical across arms per seed → matched pairing (§3.1, §10)
EP_KEY = 0

# B5a / persistence
PERSISTENCE_DELAYS = [40, 80, 160]
OBSERVABILITY_MODES = ["full", "m_ablation"]

REPORT_CAMPAIGN = os.path.join(_HERE, "stage_b5_campaign.json")
REPORT_THRESHOLDS = os.path.join(_HERE, "stage_b5_thresholds.json")
REPORT_DECISION = os.path.join(_HERE, "multi_agent_decision.json")
REPORT_PREFLIGHT = os.path.join(_HERE, "stage_b5_campaign_preflight.json")
OUTDIR_DEFAULT = os.path.join(_HERE, "campaign_runs")
PREFLIGHT_OUTDIR = os.path.join(_HERE, "campaign_preflight_runs")

# Greedy companion (SUPPLEMENTARY, NON-GATING; outside the §8 84-episode budget).  Kept in a
# separate output dir so a sampled artifact can never be overwritten.
GREEDY_OUTDIR_DEFAULT = os.path.join(_HERE, "campaign_greedy_runs")
REPORT_GREEDY = os.path.join(_HERE, "stage_b5_greedy_companion.json")

# Frozen-source integrity records (verified on disk this session; §0 / B3 fidelity)
RECORDED_FROZEN_SHA = {
    "faithful_marl_env.py": "e06d3878b7e03d0b5233545b6737306eeeaf28163b52da76d3e9be1e70377377",
    "java_faithful_substrate.py": "52bacdac6565ed5cb7e790915d20de50c4b8188365f56d109cd4505f87c3a9a5",
    "phase8_stage3_env.py": "6bb4f5f1a2dcb733d789cd4f4e31e8f86f163b9747859a87d597a99fd6dbaca7",
    "accelerated_substrate.py": "3a6033ecc2ab4813dc9ffccaef22011a7e351f2dd6fc0c6e16e96a1c6e4aad13",
    "stagec_backend.py": "39b1481d8f2fd91985fb7daa63aeb455621aaafae365e81a49ff68a3be4cbe5e",
    "ppo_architecture.py": "24b6b1c2bb32a4e453dd1a89badd261db01b690fd52ed808cbff4ba98259a4b9",
    "stage2b_b_ppo.py": "50e3cb735504a873626f1037f2f2651d19f7ada5586958cee8f86e31291dd0da",
}

# Receiver checkpoint integrity records (prereg §D5-7 outcome table)
RECORDED_RECEIVER_SHA = {
    "pb_seed500.pt": "f00179721ca0e8ab134bc5557ee18947f1aaee199907686e64403725eae622c5",
    "pb_seed501.pt": "16969a8b8a4483ef97e5ba3a712c2f1901a1b20751f8fe2d2338c1bb2c0cd6d9",
    "pb_seed502.pt": "d050322cae1742bf0b523c72e211c22b9c3604103f608ca5de470fd8de46f55d",
    "pb_seed503.pt": "a09b65022c5b6e1633ba5328a74e25de84ec22ab045f5d763fb67761797482f1",
    "pb_seed504.pt": "6c3b81714977b31e2c04711888157e22264d0d3a89d1a74db954abf46a353aa5",
    "pb_seed505.pt": "4dde7b0bea389bc32699f958d97c6454cdef40c43651fc7df215b0b5c9989046",
    "ctr_seed500.pt": "d83f1437e8672b7a68c4ce450019d905086dd7581e368e74556c04c24f9bce06",
    "ctr_seed501.pt": "82e018f36f80f756b5850618b1b2ec3408d3665a3aa5b4c68c5a9713c92ec043",
    "ctr_seed502.pt": "d322c7002a70336047dc0749c75dcdb890c58bba6ca86d34d1991db0640c3d67",
    "ctr_seed503.pt": "838f61aedcb30ef947b5653bf7c5b99f26f3913290ca1993f81e82e8810cadd7",
    "ctr_seed504.pt": "d41a56f4b4f3b5225f8e404bd78ebd496dbf1fe2df168185be05269d697478d1",
    "ctr_seed505.pt": "6adf95cf8c30cc998a2b6ba8c1c6f3c5fd00ccaf8f176876562212664e26f181",
}


# ============================================================================
# io / hashing
# ============================================================================
def _write_json_atomic(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str, allow_nan=True)
    os.replace(tmp, path)


def _read_json(path: str) -> Optional[dict]:
    if not os.path.exists(path):
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return None


def _sha256_file(path: str) -> Optional[str]:
    if not path or not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _finite(x):
    """JSON-safe float (non-finite -> None)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if np.isfinite(v) else None


# ============================================================================
# receiver loading (READ-ONLY; the Rev 3.2 checkpoints are never modified)
# ============================================================================
def train_seed_for(eval_seed: int) -> int:
    """Registered reading (flagged ambiguity A1): eval seed 1000+i -> trained policy 500+i.

    The preregistration does not name a receiver-to-seed map; the six registered evaluation
    units are matched one-to-one with the six registered trained P-B policies so that
    receiver diversity is preserved across units.  For the registered range this is exactly
    ``1000+i -> 500+i``; non-registered seeds (preflight probes only) wrap onto the same six
    trained policies via modulo so the probe always has a loadable checkpoint.  Documented in
    the preflight report.
    """
    idx = (int(eval_seed) - SEEDS[0]) % len(PB_TRAIN_SEEDS)
    return PB_TRAIN_SEEDS[idx]


def load_receiver(variant: str, train_seed: int):
    """Return (policy, n_actions, action_map, meta).

    variant='pb'     -> the Rev 3.2 P-B six-action receiver (HARVEST reachable).
    variant='frozen' -> the frozen Gate-2 five-action actor (reference only; cannot HARVEST).
    """
    if variant == "pb":
        policy, n_actions, action_map, meta = RT._load_trained_policy(
            RT.OUTDIR_DEFAULT, "pb", train_seed)
        meta = dict(meta)
        meta.setdefault("checkpoint_path",
                        os.path.join(RT.OUTDIR_DEFAULT, f"pb_seed{train_seed}.pt"))
        return policy, n_actions, action_map, meta
    policy, action_map, meta = MS.load_frozen_receiver(policy_seed=0)
    return policy, 5, list(action_map), meta


# ============================================================================
# environment construction (registered arms)
# ============================================================================
def make_env_for(spec: dict) -> ME.MATwoAgentEnv:
    kwargs = dict(seed=spec["seed"], grid_size=GRID, n_agents=2, max_steps=STEPS,
                  impulse_magnitude=F.IMPULSE, resource_regen_rate=F.REGEN,
                  harvest_yield=F.YIELD, coupling=True, obs_mode=spec["obs_mode"],
                  kappa_cap=W2["kappa_cap"], kappa_regen=W2["kappa_regen"], M_ref=W2["M_ref"])
    arm = spec["arm"]
    if spec.get("shadow"):
        return ME.make_ma_env(arm, shadow_sender=True, **kwargs)
    if spec.get("suppress_sender"):
        sender, _receiver = R.assign_roles(spec["swap"])
        return ME.make_ma_env(arm, suppress_agents=(sender,), **kwargs)
    return ME.make_ma_env(arm, **kwargs)


# ============================================================================
# rollout (mirrors the validated ma_receiver_train._rollout; adds swap/delay/telemetry)
# ============================================================================
def campaign_rollout(env, policy, snap, target, start_sender, start_receiver, seed, ep_key,
                     n_actions: int, action_map: Optional[Sequence[int]],
                     swap: bool = False, delay_steps: int = 0, greedy: bool = False,
                     steps: int = STEPS) -> dict:
    """One rollout: sender = SCRIPTED, receiver = policy.

    ``action_map`` maps the receiver head index -> env action (``ACT_MAP`` for the frozen
    5-action reference; ``None`` for a native 6-action head).  ``greedy`` reports alongside
    the primary sampled policy; sampled is the registered primary (§6).
    """
    sender, receiver = R.assign_roles(swap)
    positions = [None, None]
    positions[sender] = tuple(start_sender)
    positions[receiver] = tuple(start_receiver)
    obs = R.restore_episode_two(env, snap, positions, seed, ep_key)
    init_hash = R.env_state_hash(env)
    ctl = MS.ScriptedSender(target)

    a_counts = np.zeros(6, dtype=np.int64)
    rec_h = rec_rec = rec_sv = rec_dg = rec_tot = rec_y = 0.0
    snd_rec = snd_tot = 0.0
    harvest_steps = sender_harvests = 0
    sender_arrive = None
    ent_sum = 0.0

    for t in range(steps):
        a_send = ctl.act(env.pos[sender])
        if a_send == HARVEST:
            sender_harvests += 1
            if sender_arrive is None:
                sender_arrive = t + 1
        with torch.no_grad():
            logits = policy.actor(obs[receiver])
            ent_sum += float(Categorical(logits=logits).entropy())
            if greedy:
                a_raw = int(torch.argmax(logits).item())
            else:
                a_raw, _logp = policy.select_action(obs[receiver])
        a_rec = int(a_raw if action_map is None else action_map[a_raw])
        if delay_steps and t < delay_steps:
            a_rec = REST

        act = [None, None]
        act[sender] = a_send
        act[receiver] = a_rec
        obs, _rews, _dones, _ = env.step(act)

        rr = [x for x in env.last_records if x["agent"] == receiver][0]
        rs = [x for x in env.last_records if x["agent"] == sender][0]
        rec_h += float(rr["harvest"])
        rec_rec += float(rr["recovery"])
        rec_sv += float(rr["survival"])
        rec_dg += float(rr["degradation"])
        rec_tot += float(rr["total"])
        rec_y += float(rr["yield"])
        snd_rec += float(rs["recovery"])
        snd_tot += float(rs["total"])
        if a_rec == HARVEST:
            harvest_steps += 1
        a_counts[a_rec] += 1

    M = np.asarray(env.real_M_field(), dtype=np.float64)
    res = np.asarray(env.resource, dtype=np.float64)
    tx, ty = int(target[0]), int(target[1])
    cx, cy = CONTROL_CELL
    rpos = env.pos[receiver]

    out = {
        "sender": int(sender), "receiver": int(receiver), "swap": bool(swap),
        "target": [tx, ty], "delay_steps": int(delay_steps), "steps": int(steps),
        "greedy": bool(greedy),
        "initial_hash": init_hash,
        "final_state_hash": R.env_state_hash(env),
        "final_resource_hash": R.resource_hash(env),
        "receiver_action_counts": a_counts.tolist(),
        "receiver_harvest_actions": int(harvest_steps),
        "receiver_harvest_fraction": float(harvest_steps) / float(steps),
        "receiver_r_harvest": rec_h,
        "receiver_r_recovery": rec_rec,
        "receiver_r_survival": rec_sv,
        "receiver_r_degradation": rec_dg,
        "receiver_r_total": rec_tot,
        "receiver_yield_sum": rec_y,
        "receiver_entropy_mean": ent_sum / float(steps),
        "sender_r_recovery": snd_rec, "sender_r_total": snd_tot,
        "sender_harvests": int(sender_harvests),
        "sender_time_to_arrive": sender_arrive,
        "sender_final_pos": [int(env.pos[sender][0]), int(env.pos[sender][1])],
        "receiver_final_pos": [int(rpos[0]), int(rpos[1])],
        "receiver_obs_final": [float(v) for v in np.asarray(obs[receiver]).ravel()],
        "resource_sum": float(res.sum()), "resource_mean": float(res.mean()),
        "resource_at_target": float(res[ty, tx]),
        "resource_at_receiver": float(res[rpos[1], rpos[0]]),
        "M_sum": float(M.sum()), "M_max": float(M.max()),
        "M_at_target": float(M[ty, tx]), "M_at_control": float(M[cy, cx]),
        "M_morans_i": _finite(SCE.morans_i(M)),
    }
    if env.shadow_sender:
        residual = env.sender_residual_m()
        if residual is not None:
            out["D1_residual_max_abs"] = float(np.max(np.abs(residual)))
            out["D1_residual_at_target"] = float(abs(residual[ty, tx]))
    return out


# ============================================================================
# the registered 84-episode plan (§8)
# ============================================================================
def _unit(block: str, arm: str, seed: int, dlabel: str, swap: bool, *,
          suppress_sender: bool = False, shadow: bool = False,
          obs_mode: str = PRIMARY_OBS_MODE, delay_steps: int = 0,
          receiver: str = "pb", tag: str = "") -> dict:
    uid = f"{block}__seed{seed}__dir{dlabel}{('__' + tag) if tag else ''}"
    return {
        "unit_id": uid, "block": block, "arm": arm, "seed": int(seed),
        "dir_key": dlabel, "direction": dlabel, "swap": bool(swap),
        "suppress_sender": bool(suppress_sender), "shadow": bool(shadow),
        "obs_mode": obs_mode, "delay_steps": int(delay_steps),
        "receiver": receiver, "train_seed": train_seed_for(seed),
    }


def build_plan() -> List[dict]:
    """Assemble the registered 84-episode plan (primary family never shrunk)."""
    plan: List[dict] = []
    for seed in SEEDS:
        for dlabel, swap in DIRECTIONS:
            plan.append(_unit("A_with", "A", seed, dlabel, swap))                     # 12
            plan.append(_unit("A_without", "A", seed, dlabel, swap,
                              suppress_sender=True))                                  # 12
            plan.append(_unit("B", "B", seed, dlabel, swap))                          # 12
            plan.append(_unit("C", "C", seed, dlabel, swap))                          # 12
    for seed in SEEDS:                                   # D1 shadow (forward only)
        plan.append(_unit("D1", "A", seed, "0->1", False, shadow=True))
    for seed in SEEDS:                                   # persistence (forward only)
        for delay in PERSISTENCE_DELAYS:
            plan.append(_unit("persistence", "A", seed, "0->1", False,
                              delay_steps=delay, tag=f"delay{delay}"))
    for seed in SEEDS:                                   # observability probe (forward only)
        for mode in OBSERVABILITY_MODES:
            plan.append(_unit("observability", "A", seed, "0->1", False,
                              obs_mode=mode, tag=mode))
    return plan


# ============================================================================
# one unit (atomic persistence + resume)
# ============================================================================
def _completed_unit(path: str, uid: str) -> Optional[dict]:
    """A completed run is detected from its manifest content, never the filename alone."""
    rec = _read_json(path)
    if not rec:
        return None
    if rec.get("status") == "completed" and rec.get("done") is True and rec.get("unit_id") == uid \
            and rec.get("final_state_hash"):
        return rec
    return None


def run_unit(spec: dict, outdir: str, snap, snap_hash: str, cache: dict,
             steps: int = STEPS, greedy: bool = False) -> dict:
    os.makedirs(outdir, exist_ok=True)
    uid = spec["unit_id"]
    path = os.path.join(outdir, uid + ".json")
    done = _completed_unit(path, uid)
    if done is not None:
        return {"unit_id": uid, "status": "exists", "path": path}

    t0 = time.time()
    try:
        R.configure_runtime()
        key = (spec["receiver"], spec["train_seed"])
        if key not in cache:
            cache[key] = load_receiver(spec["receiver"], spec["train_seed"])
        policy, n_actions, action_map, rmeta = cache[key]

        env = make_env_for(spec)
        out = campaign_rollout(env, policy, snap, CENTER, CENTER, RECEIVER_POS,
                               spec["seed"], EP_KEY, n_actions, action_map,
                               swap=spec["swap"], delay_steps=spec["delay_steps"],
                               greedy=greedy, steps=steps)
        rec = dict(spec)
        rec.update(out)
        rec.update({
            "receiver_identity": rmeta.get("identity"),
            "receiver_checkpoint": rmeta.get("checkpoint_path"),
            "n_actions": int(n_actions),
            "snapshot_hash": snap_hash,
            "status": "completed", "done": True,
            "wall_seconds": round(time.time() - t0, 3),
        })
        if greedy:
            # label every greedy record as a companion result (separate dataset)
            rec["companion"] = "greedy"
            rec["policy_mode"] = "greedy"
        _write_json_atomic(path, rec)
        return {"unit_id": uid, "status": "completed", "path": path,
                "wall_seconds": rec["wall_seconds"], "_record": rec}
    except Exception:
        return {"unit_id": uid, "status": "error", "path": path,
                "error": traceback.format_exc()}


def run_campaign(plan: Sequence[dict], outdir: str, snap, snap_hash: str,
                 steps: int = STEPS, verbose: bool = True, greedy: bool = False) -> dict:
    """Execute (or resume) the plan.  Atomic per-unit persistence; completed units skipped."""
    cache: dict = {}
    results = []
    t0 = time.time()
    for spec in plan:
        r = run_unit(spec, outdir, snap, snap_hash, cache, steps=steps, greedy=greedy)
        results.append(r)
        if verbose:
            print(f"[campaign] {spec['unit_id']} -> {r.get('status')} "
                  f"{r.get('wall_seconds','')}", flush=True)
    n_done = sum(1 for r in results if r.get("status") in ("completed", "exists"))
    n_err = sum(1 for r in results if r.get("status") == "error")
    return {"wall_seconds": round(time.time() - t0, 2), "n_total": len(plan),
            "n_completed": n_done, "n_error": n_err, "results": results}


def load_records(outdir: str, plan: Sequence[dict]) -> List[dict]:
    recs = []
    for spec in plan:
        rec = _completed_unit(os.path.join(outdir, spec["unit_id"] + ".json"), spec["unit_id"])
        if rec is not None:
            recs.append(rec)
    return recs


# ============================================================================
# estimators (§6) — all operate on per-(seed, direction) units, pooled over directions
# ============================================================================
def action_dist(record: dict) -> np.ndarray:
    c = np.asarray(record["receiver_action_counts"], dtype=np.float64)
    s = c.sum()
    return c / s if s > 0 else np.zeros(6, dtype=np.float64)


def index_records(records: Sequence[dict]) -> Dict[Tuple[str, int, str], dict]:
    return {(r["block"], int(r["seed"]), r["dir_key"]): r for r in records if r.get("done")}


def _common_seeds(idx, block_x: str, block_y: str) -> List[int]:
    """Seeds present for BOTH blocks (the paired units).  For the registered campaign this is
    exactly the registered SEEDS (the plan contains only those); for preflight probes it
    yields whatever seeds were actually built."""
    sx = {s for (b, s, _d) in idx if b == block_x}
    sy = {s for (b, s, _d) in idx if b == block_y}
    return sorted(sx & sy)


def _seeds_of_block(idx, block: str) -> List[int]:
    return sorted({s for (b, s, _d) in idx if b == block})


def _paired_delta_matrix(idx, block_x, block_y, key="action") -> Tuple[np.ndarray, List[int]]:
    """deltas[s] = mean over directions of (value_x - value_y), per seed s.  (n, 6) or (n,)."""
    deltas, used = [], []
    for s in _common_seeds(idx, block_x, block_y):
        dirs = [d for d, _ in DIRECTIONS]
        vecs = []
        ok = True
        for d in dirs:
            rx = idx.get((block_x, s, d))
            ry = idx.get((block_y, s, d))
            if rx is None or ry is None:
                ok = False
                break
            if key == "action":
                vecs.append(action_dist(rx) - action_dist(ry))
            else:
                vecs.append(np.array([float(rx[key]) - float(ry[key])]))
        if ok and vecs:
            deltas.append(np.mean(np.stack(vecs, axis=0), axis=0))
            used.append(s)
    if not deltas:
        return np.zeros((0, 6)), used
    return np.stack(deltas, axis=0), used


def t_recv(idx, block_x: str, block_y: str) -> dict:
    """Behavioural reception (R1): T_recv = ½·Σ_a |mean_s Δp̂_s(a)|."""
    deltas, used = _paired_delta_matrix(idx, block_x, block_y, "action")
    if deltas.shape[0] < 1:
        return {"status": "NO_DATA", "T_recv": None, "p_value": None, "N": 0}
    res = signflip_pvalue(deltas)
    # per-unit (seed, direction) TV distances, reported for transparency
    per_unit = []
    for s in used:
        for d, _swap in DIRECTIONS:
            rx = idx.get((block_x, s, d))
            ry = idx.get((block_y, s, d))
            if rx and ry:
                per_unit.append(0.5 * float(np.abs(action_dist(rx) - action_dist(ry)).sum()))
    return {"status": "OK", "T_recv": res["T_shift"], "p_value": res["p_value"],
            "N": res["N"], "B": res["B"], "seeds": used,
            "per_unit_TV_mean": float(np.mean(per_unit)) if per_unit else None,
            "per_unit_TV": per_unit}


def _signed_contrast(idx, block_x: str, block_y: str, key: str) -> dict:
    """Signed mean per-seed contrast for a scalar observable, with a sign-flip p-value."""
    deltas, used = _paired_delta_matrix(idx, block_x, block_y, key)
    if deltas.shape[0] < 1:
        return {"status": "NO_DATA", "delta": None, "p_value": None, "N": 0}
    res = signflip_pvalue(deltas)
    return {"status": "OK", "delta": float(deltas.mean()), "abs_delta": float(abs(deltas.mean())),
            "p_value": res["p_value"], "N": res["N"], "seeds": used,
            "per_seed": deltas.ravel().tolist()}


def d_recv_harvest(idx, block_x: str = "A_with", block_y: str = "A_without") -> dict:
    """Productive exploitation (R2): D_recv_harvest = Ĥ_recv(x) − Ĥ_recv(y) (r_harvest)."""
    return _signed_contrast(idx, block_x, block_y, "receiver_r_harvest")


def d_recv(idx, block_x: str = "A_with", block_y: str = "A_without") -> dict:
    """Receiver recovery-reward difference (non-harvest proxy) — reported SEPARATELY."""
    return _signed_contrast(idx, block_x, block_y, "receiver_r_recovery")


def collective(rec: dict) -> float:
    return float(rec["receiver_r_recovery"]) + float(rec["sender_r_recovery"])


def d_coll(idx, block_x: str = "A_with", block_y: str = "B") -> dict:
    """Collective recovery reward (both agents), shared − private."""
    deltas, used = [], []
    for s in _common_seeds(idx, block_x, block_y):
        vecs = []
        ok = True
        for d, _swap in DIRECTIONS:
            rx = idx.get((block_x, s, d))
            ry = idx.get((block_y, s, d))
            if rx is None or ry is None:
                ok = False
                break
            vecs.append(np.array([collective(rx) - collective(ry)]))
        if ok and vecs:
            deltas.append(np.mean(np.stack(vecs, axis=0), axis=0))
            used.append(s)
    if not deltas:
        return {"status": "NO_DATA", "delta": None, "p_value": None, "N": 0}
    d = np.stack(deltas, axis=0)
    res = signflip_pvalue(d)
    return {"status": "OK", "delta": float(d.mean()), "abs_delta": float(abs(d.mean())),
            "p_value": res["p_value"], "N": res["N"], "seeds": used,
            "per_seed": d.ravel().tolist()}


# ============================================================================
# B5a — pre-outcome null calibration (§7.2(c))
# ============================================================================
def null_calibration(idx) -> dict:
    """SD_null of the gating observables from DEPOSIT-OFF data only (A_without + B + C).

    Rule fixed in §7.2(c): thresholds G4/G5/G7 = 3 × SD_null.  No treatment contrast is
    inspected here.
    """
    def series(block: str, key: str) -> List[float]:
        vals = []
        for s in _seeds_of_block(idx, block):
            for d, _swap in DIRECTIONS:
                r = idx.get((block, s, d))
                if r is not None:
                    vals.append(float(r[key]))
        return vals

    out: Dict[str, dict] = {}
    for block in ("A_without", "B", "C"):
        r_rec = series(block, "receiver_r_recovery")
        c_rec = [collective(idx[(block, s, d)])
                 for s in _seeds_of_block(idx, block) for d, _sw in DIRECTIONS
                 if (block, s, d) in idx]
        if not r_rec:
            continue
        sd_rec = float(np.std(r_rec, ddof=1)) if len(r_rec) > 1 else 0.0
        sd_coll = float(np.std(c_rec, ddof=1)) if len(c_rec) > 1 else 0.0
        out[block] = {"n": len(r_rec), "sd_receiver_recovery": sd_rec,
                      "sd_collective_recovery": sd_coll}

    sd_rec = float(np.mean([v["sd_receiver_recovery"] for v in out.values()])) if out else 0.0
    sd_coll = float(np.mean([v["sd_collective_recovery"] for v in out.values()])) if out else 0.0
    m_r_rec = 3.0 * sd_rec
    m_r_coll = 3.0 * sd_coll
    return {
        "source_blocks": list(out.keys()),
        "per_block": out,
        "SD_null_receiver_recovery": sd_rec,
        "SD_null_collective_recovery": sd_coll,
        "m_R_receiver": m_r_rec,
        "m_R_collective": m_r_coll,
        "rule": "threshold = 3 × SD_null (rule fixed in §7.2(c); number produced pre-outcome)",
    }


def write_thresholds(idx, extra: Optional[dict] = None) -> dict:
    cal = null_calibration(idx)
    th = {
        "deliverable": "B5a pre-outcome null calibration (§7.2(c))",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "registered_params": {"w2": dict(W2), "m_TV": M_TV, "G1_deposit_min": G1_DEPOSIT_MIN,
                              "G2_recv_obs_min": G2_RECV_OBS_MIN, "alpha": ALPHA,
                              "holm_family": list(HOLM_FAMILY)},
        "calibration": cal,
        "thresholds": {"m_R_receiver": cal["m_R_receiver"],
                       "m_R_collective": cal["m_R_collective"],
                       "m_TV": M_TV},
        "note": ("Rule pre-registered; the NUMBERS are produced from deposit-off data only, "
                 "before any treatment rollout is inspected.  Never adjusted after a result."),
    }
    if extra:
        th["context"] = extra
    _write_json_atomic(REPORT_THRESHOLDS, th)
    return th


# ============================================================================
# gate evaluation + statistics (§5, §7)
# ============================================================================
def evaluate_gates(idx, thresholds: dict, recs=None) -> dict:
    """Compute G1–G7 + the Holm family {G3, G4, G5}.  Returns a decision dict.

    ``recs`` (the raw record list) is used for the persistence block, whose records are not
    uniquely keyed by (block, seed, direction)."""
    if recs is None:
        recs = list(idx.values())
    m_r_rec = thresholds["thresholds"]["m_R_receiver"]
    m_r_coll = thresholds["thresholds"]["m_R_collective"]

    # --- G1 deposition (Arm A_with: ΔM at target vs a deposit-off control cell)
    # control cell ΔM can't be compared to the snapshot here without the snap M; we use the
    # sender-presence contrast: M at target (A_with) − M at target (A_without).
    g1_contrast = []
    for s in _common_seeds(idx, "A_with", "A_without"):
        for d, _sw in DIRECTIONS:
            a = idx.get(("A_with", s, d))
            b = idx.get(("A_without", s, d))
            if a and b:
                g1_contrast.append(float(a["M_at_target"]) - float(b["M_at_target"]))
    g1_deposit = float(np.mean(g1_contrast)) if g1_contrast else None
    g1 = {"observable": "ΔM at the opportunity (A_with − A_without, single cell)",
          "value": g1_deposit, "threshold": G1_DEPOSIT_MIN,
          "pass": bool(g1_deposit is not None and g1_deposit >= G1_DEPOSIT_MIN),
          "aggregation": "single-cell", "horizon_steps": STEPS, "contrast": "A_with − A_without"}

    # --- G2 reception (receiver-observation effect, A_with vs A_without)
    g2 = []
    for s in _common_seeds(idx, "A_with", "A_without"):
        for d, _sw in DIRECTIONS:
            a = idx.get(("A_with", s, d))
            b = idx.get(("A_without", s, d))
            if a and b:
                dmax = float(np.max(np.abs(np.asarray(a["receiver_obs_final"])
                                           - np.asarray(b["receiver_obs_final"]))))
                g2.append(dmax)
    g2_val = float(np.mean(g2)) if g2 else None
    gate2 = {"observable": "receiver-observation effect (A_with − A_without)",
             "value": g2_val, "threshold": G2_RECV_OBS_MIN,
             "pass": bool(g2_val is not None and g2_val >= G2_RECV_OBS_MIN),
             "aggregation": "final-observation (32-D, max-abs)", "horizon_steps": STEPS,
             "contrast": "A_with − A_without"}

    # --- primary family: G3 (A_with vs A_without), G4 (A_with vs C), G5 (A_with vs B)
    g3 = t_recv(idx, "A_with", "A_without")
    g4 = t_recv(idx, "A_with", "C")
    g5 = d_coll(idx, "A_with", "B")

    g3_harvest = d_recv_harvest(idx, "A_with", "A_without")     # R2 mechanism (G2b)
    g5_harvest = d_recv_harvest(idx, "A_with", "B")             # G5 includes D_recv_harvest
    g3_recovery = d_recv(idx, "A_with", "A_without")

    pvals = {}
    for name, res in (("G3", g3), ("G4", g4), ("G5", g5)):
        if res.get("p_value") is not None:
            pvals[name] = res["p_value"]
    hol = holm(pvals, ALPHA) if pvals else {}

    for name, res in (("G3", g3), ("G4", g4), ("G5", g5)):
        if name in hol:
            res["holm"] = hol[name]

    # --- support flags (meaningful-effect thresholds)
    g3["meaningful_T_recv"] = bool(g3.get("T_recv") is not None and g3["T_recv"] >= M_TV)
    g4["meaningful_T_recv"] = bool(g4.get("T_recv") is not None and g4["T_recv"] >= M_TV)
    g5["meaningful_utility"] = bool(g5.get("abs_delta") is not None
                                    and g5["abs_delta"] >= m_r_coll)

    # --- G7 persistence (delay curve on Arm A; forward direction) — secondary
    g7 = _persistence(recs, thresholds)

    return {
        "G1_deposition": g1,
        "G2_reception": gate2,
        "G2b_exploitation": {"estimator": "D_recv_harvest (A_with − A_without)", **g3_harvest,
                             "note": "R2 mechanism check; not in the Holm family (§5)."},
        "G3_causal_dependence": {"contrast": "A_with vs A_without (D2)", **g3},
        "G4_spatial_dependence": {"contrast": "A_with vs C", **g4},
        "G5_collective_utility": {"contrast": "A_with vs B", **g5,
                                  "D_recv_harvest": g5_harvest},
        "G7_persistence": g7,
        "secondary": {"D_recv_recovery_Awith_vs_Awithout": g3_recovery},
        "holm": hol, "holm_family": list(HOLM_FAMILY), "alpha": ALPHA,
        "thresholds_used": {"m_TV": M_TV, "m_R_receiver": m_r_rec, "m_R_collective": m_r_coll,
                            "G1": G1_DEPOSIT_MIN, "G2": G2_RECV_OBS_MIN},
    }


def _persistence(recs, thresholds: dict) -> dict:
    """Delay curve: does usable information persist at any non-zero delay (§8, G7)?

    Frozen operational definition (Rev 3.2-C, prereg §15 / clarification A5): with only Arm-A
    persistence runs at each delay (no matched sender-absent control at those delays), 'retained'
    is assessed as the delayed receiver harvest still exceeding the deposit-off (A_without) null
    by m_R.  This is an operational definition, not a direct per-delay measurement of the isolated
    sender contribution.

    Records are grouped by their own ``delay_steps`` field (NOT by the (block,seed,dir) index,
    which is not unique across delays).
    """
    null_vals = [float(r["receiver_r_harvest"]) for r in recs if r.get("block") == "A_without"]
    null_mean = float(np.mean(null_vals)) if null_vals else 0.0
    m_r = thresholds["thresholds"]["m_R_receiver"]

    curve = {}
    base = [float(r["receiver_r_harvest"]) for r in recs
            if r.get("block") == "A_with" and r.get("dir_key") == "0->1"]
    curve[0] = float(np.mean(base)) if base else None
    any_retained = False
    for delay in PERSISTENCE_DELAYS:
        vals = [float(r["receiver_r_harvest"]) for r in recs
                if r.get("block") == "persistence" and int(r.get("delay_steps", 0)) == delay]
        mean = float(np.mean(vals)) if vals else None
        retained = bool(mean is not None and mean >= null_mean + m_r)
        any_retained = any_retained or retained
        curve[delay] = {"mean_receiver_r_harvest": mean, "retained": retained}
    return {"delay_curve": curve, "null_mean_receiver_r_harvest": null_mean,
            "m_R_receiver": m_r, "any_nonzero_delay_retains": bool(any_retained),
            "pass": bool(any_retained)}


def evidence_tier(gates: dict) -> dict:
    """Evidence tiers (§7.3): Tier 1/2/3/NO EVIDENCE/INCONCLUSIVE."""
    fam = gates["holm"]
    if not fam:
        return {"tier": "INCONCLUSIVE", "reason": "no primary contrast evaluable"}
    holm_reject = [n for n, v in fam.items() if v.get("reject")]
    g3 = gates["G3_causal_dependence"]
    g4 = gates["G4_spatial_dependence"]
    g5 = gates["G5_collective_utility"]
    # consistency: fraction of seeds with positive per-seed contrast
    def pos_frac(res):
        ps = res.get("per_seed") or []
        return (sum(1 for v in ps if v > 0) / len(ps)) if ps else 0.0

    consist = all(pos_frac(g) >= 5.0 / 6.0 for g in (g3, g4, g5))
    # direction consistency (G6) is evaluated on the per-direction behaviour; proxy via per-seed
    if len(holm_reject) == 3 and consist and g3.get("meaningful_T_recv") \
            and g4.get("meaningful_T_recv") and g5.get("meaningful_utility") \
            and gates["G1_deposition"]["pass"] and gates["G2_reception"]["pass"]:
        tier = "Tier 3 — strong"
    elif consist:
        tier = "Tier 2 — consistent paired"
    elif any(v.get("delta", 0) and v["delta"] > 0 for v in (g3, g4, g5) if isinstance(v, dict)):
        tier = "Tier 1 — directional"
    else:
        tier = "NO EVIDENCE"
    return {"tier": tier, "holm_rejections": holm_reject,
            "holm_reject_count": len(holm_reject)}


# ============================================================================
# preflight (bounded; NON-registered seed; no treatment contrasts)
# ============================================================================
PF_SEED = 7
PF_STEPS = 120


def _frozen_integrity() -> dict:
    shas = {name: _sha256_file(p) for name, p in MV.FROZEN_FILES.items()}
    ok = all(shas.get(k) == v for k, v in RECORDED_FROZEN_SHA.items())
    changed = {k: shas.get(k) for k in RECORDED_FROZEN_SHA if shas.get(k) != RECORDED_FROZEN_SHA[k]}
    return {"sha256": shas, "expected": RECORDED_FROZEN_SHA, "all_match": bool(ok),
            "changed": changed, "pass": bool(ok)}


def _receiver_integrity() -> dict:
    rows, ok = {}, True
    for fname, exp in RECORDED_RECEIVER_SHA.items():
        path = os.path.join(RT.OUTDIR_DEFAULT, fname)
        got = _sha256_file(path)
        rows[fname] = {"path": path, "sha256": got, "expected": exp, "match": got == exp}
        ok = ok and (got == exp)
    return {"files": rows, "all_match": bool(ok), "pass": bool(ok)}


def preflight(outdir: str) -> dict:
    """Bounded readiness validation.  Uses a NON-registered seed and short horizons only."""
    t0 = time.time()
    os.makedirs(outdir, exist_ok=True)
    rec = R.configure_runtime()
    snap, snap_hash = F.build_snapshot()
    report = {
        "deliverable": "Stage B5 campaign preflight (bounded; no registered campaign)",
        "backend": rec["backend"], "activation_utc": rec.get("activated_utc"),
        "torch_threads": torch.get_num_threads(),
        "snapshot_hash": snap_hash,
        "registered_params": {"w2": dict(W2), "seeds": SEEDS,
                              "directions": [d for d, _ in DIRECTIONS],
                              "primary_obs_mode": PRIMARY_OBS_MODE,
                              "m_TV": M_TV, "alpha": ALPHA, "holm_family": list(HOLM_FAMILY)},
        "preflight_seed": PF_SEED, "preflight_steps": PF_STEPS,
        "sections": {}, "errors": {},
    }
    checks = [
        ("PF1_frozen_integrity", _frozen_integrity),
        ("PF2_receiver_integrity", _receiver_integrity),
        ("PF3_pb_receiver_load", lambda: _pf_pb_receiver(snap)),
        ("PF4_frozen_reference", lambda: _pf_frozen_reference(snap)),
        ("PF5_arm_A_deposit_w2", lambda: _pf_arm_a(snap)),
        ("PF6_arm_A_without", lambda: _pf_arm_a_without(snap)),
        ("PF7_arm_B_isolation", lambda: _pf_arm_b(snap)),
        ("PF8_arm_C_scramble", lambda: _pf_arm_c(snap)),
        ("PF9_arm_D1_shadow", lambda: _pf_arm_d1(snap)),
        ("PF10_estimators", lambda: _pf_estimators(snap, snap_hash)),
        ("PF11_paired_matching", lambda: _pf_paired(snap)),
        ("PF12_replay_determinism", lambda: _pf_replay(snap)),
        ("PF13_resume", lambda: _pf_resume(outdir, snap, snap_hash)),
        ("PF14_atomic_persistence", lambda: _pf_atomic(outdir)),
        ("PF15_prior_module_preflights", lambda: _pf_prior_modules(snap)),
    ]
    for name, fn in checks:
        try:
            report["sections"][name] = fn()
        except Exception:
            report["sections"][name] = {"pass": False}
            report["errors"][name] = traceback.format_exc()

    report["all_pass"] = bool(not report["errors"] and
                              all((report["sections"].get(n) or {}).get("pass")
                                  for n, _ in checks if n != "PF15_prior_module_preflights"))
    report["wall_seconds"] = round(time.time() - t0, 2)
    _write_json_atomic(REPORT_PREFLIGHT, report)

    print("=" * 78)
    print("Stage B5 campaign preflight (bounded; no registered campaign)")
    print("=" * 78)
    for name, _ in checks:
        v = report["sections"].get(name) or {}
        print(f"[{name}] pass={v.get('pass')}")
    if report["errors"]:
        print("ERRORS:")
        for k, v in report["errors"].items():
            print(f"  {k}: {v.splitlines()[-1]}")
    print(f"[all_pass] {report['all_pass']}")
    print(f"wall={report['wall_seconds']}s -> {REPORT_PREFLIGHT}")
    return report


def _pf_pb_receiver(snap) -> dict:
    policy, n_actions, action_map, meta = load_receiver("pb", PB_TRAIN_SEEDS[0])
    ckpt = meta.get("checkpoint_path")
    reach_env = ME.make_ma_env("A", seed=0, grid_size=GRID, n_agents=2, max_steps=40,
                               coupling=False, obs_mode=PRIMARY_OBS_MODE)
    reach = MS.receiver_harvest_reachability(reach_env, snap, (16, 5), CENTER, 0, 0, steps=20)
    env = make_env_for({"arm": "A", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                        "swap": False, "shadow": False, "suppress_sender": False})
    out = campaign_rollout(env, policy, snap, CENTER, CENTER, RECEIVER_POS, PF_SEED, EP_KEY,
                           n_actions, action_map, steps=PF_STEPS)
    return {"identity": meta.get("identity"), "n_actions": n_actions,
            "action_map": action_map, "checkpoint": ckpt,
            "harvest_reachability": reach, "harvest_actions": out["receiver_harvest_actions"],
            "harvest_fraction": out["receiver_harvest_fraction"],
            "receiver_r_harvest": out["receiver_r_harvest"],
            "sender_harvests": out["sender_harvests"],
            "pass": bool(n_actions == 6 and action_map is None and reach["reachable"]
                         and len(out["receiver_action_counts"]) == 6)}


def _pf_frozen_reference(snap) -> dict:
    policy, n_actions, action_map, meta = load_receiver("frozen", 0)
    env = make_env_for({"arm": "A", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                        "swap": False, "shadow": False, "suppress_sender": False})
    out = campaign_rollout(env, policy, snap, CENTER, CENTER, RECEIVER_POS, PF_SEED, EP_KEY,
                           n_actions, action_map, steps=PF_STEPS)
    counts = out["receiver_action_counts"]
    return {"n_actions": n_actions, "action_map": action_map,
            "receiver_action_counts": counts,
            "receiver_never_harvests": bool(counts[HARVEST] == 0),
            "sender_harvests": out["sender_harvests"],
            "pass": bool(n_actions == 5 and counts[HARVEST] == 0 and out["sender_harvests"] > 0),
            "note": "Reference only; structurally cannot HARVEST (R1 only)."}


def _pf_arm_a(snap) -> dict:
    env = make_env_for({"arm": "A", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                        "swap": False, "shadow": False, "suppress_sender": False})
    active = MS.deposit_probe(env, snap, seed=PF_SEED, ep_key=0, target=CENTER,
                              receiver_pos=RECEIVER_POS, steps=PF_STEPS, sender_active=True)
    env2 = make_env_for({"arm": "A", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                         "swap": False, "shadow": False, "suppress_sender": False})
    ctl = MS.deposit_probe(env2, snap, seed=PF_SEED, ep_key=0, target=CENTER,
                           receiver_pos=RECEIVER_POS, steps=PF_STEPS, sender_active=False)
    effect = active["dM_target"] - ctl["dM_target"]
    localised = abs(active["dM_target"]) > 100.0 * (abs(active["dM_control_cell"]) + 1e-12)
    cpl = _pf_w2_active(snap)
    return {"deposit_effect_vs_control": effect, "localised_to_target": bool(localised),
            "M_target_after": active["M_target_after"], "w2": cpl,
            "pass": bool(effect > 0.0 and localised and cpl["pass"])}


def _pf_w2_active(snap) -> dict:
    def run(input_mode):
        env = make_env_for({"arm": "A", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                            "swap": False, "shadow": False, "suppress_sender": False})
        env.coupling_input = input_mode
        R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], PF_SEED, 0)
        ctl = MS.ScriptedSender(CENTER)
        for _ in range(PF_STEPS):
            env.step([ctl.act(env.pos[0]), REST])
        return float(env.resource.sum())
    real, zero = run("real"), run("zero")
    return {"res_total_real": real, "res_total_zero": zero, "effect_total": real - zero,
            "pass": bool(real - zero > 0.0)}


def _pf_arm_a_without(snap) -> dict:
    """Arm D2 mechanism: suppressing the sender withholds its substrate impulse.

    Three matched runs on Arm A (receiver pinned to REST, forward direction, sender at the
    opportunity), compared by M-FIELD HASH (resource/position differences excluded):
      * suppressed : suppress_agents=(sender,), sender HARVESTs  -> M == control
      * control    : no suppression,             sender RESTs     -> no sender deposit
      * active     : no suppression,             sender HARVESTs  -> sender deposit present
    pass = (suppressed == control) AND (active != control).
    """
    def m_hash(env) -> str:
        M = np.ascontiguousarray(np.asarray(env.real_M_field(), dtype=np.float64))
        return hashlib.sha256(M.tobytes()).hexdigest()[:16]

    def run(suppress: bool, sender_harvest: bool) -> str:
        env = make_env_for({"arm": "A", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                            "swap": False, "shadow": False, "suppress_sender": suppress})
        R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], PF_SEED, EP_KEY)
        for _ in range(PF_STEPS):
            env.step([HARVEST if sender_harvest else REST, REST])
        return m_hash(env)

    sup = run(True, True)
    ctl = run(False, False)
    act = run(False, True)
    return {"M_hash_suppressed": sup, "M_hash_control": ctl, "M_hash_active": act,
            "suppressed_equals_control": bool(sup == ctl),
            "active_differs_from_control": bool(act != ctl),
            "note": "Arm D2 = suppress_agents=(sender,); M-field hash only (resource excluded).",
            "pass": bool(sup == ctl and act != ctl)}


def _pf_arm_b(snap) -> dict:
    return {**MP_check_arm_b(snap)}


def MP_check_arm_b(snap) -> dict:
    """Arm B isolation on the preflight seed (private substrates; owner-only writes)."""
    env = make_env_for({"arm": "B", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                        "swap": False, "shadow": False, "suppress_sender": False})
    R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], PF_SEED, 0)
    g0, g1 = env._private_grids
    shared_mem = np.shares_memory(g0.state_matrix(), g1.state_matrix())

    def _gh(g) -> str:
        return hashlib.sha256(np.ascontiguousarray(g.state_matrix()).tobytes()).hexdigest()[:16]

    h0_before, h1_before = _gh(g0), _gh(g1)
    for _ in range(PF_STEPS):
        env.step([HARVEST, REST])
    h0_after, h1_after = _gh(env._private_grids[0]), _gh(env._private_grids[1])
    owner_wrote = bool(h0_after != h0_before)
    return {"two_independent_grids": bool(g0 is not g1 and not shared_mem),
            "peer_grid_unaffected": bool(h1_after == h1_before),
            "owner_grid_written": owner_wrote,
            "pass": bool(g0 is not g1 and not shared_mem and h1_after == h1_before and owner_wrote)}


def _pf_arm_c(snap) -> dict:
    env = make_env_for({"arm": "C", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                        "swap": False, "shadow": False, "suppress_sender": False})
    R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], PF_SEED, 0)
    ctl = MS.ScriptedSender(CENTER)
    for _ in range(PF_STEPS):
        env.step([ctl.act(env.pos[0]), REST])
    real = env.real_M_field()
    meff = env.coupling_M_field()
    multiset = bool(np.array_equal(np.sort(real.ravel()), np.sort(meff.ravel())))
    i_real = float(SCE.morans_i(real))
    i_eff = float(SCE.morans_i(meff))
    i_null = -1.0 / (real.size - 1)
    destroyed = bool(np.isnan(i_eff) or abs(i_eff - i_null) < abs(i_real - i_null) * 0.25)
    return {"multiset_preserved": multiset, "morans_I_real": _finite(i_real),
            "morans_I_eff": _finite(i_eff), "morans_I_null": i_null,
            "structure_destroyed": destroyed, "pass": bool(multiset and destroyed)}


def _pf_arm_d1(snap) -> dict:
    env = make_env_for({"arm": "A", "seed": PF_SEED, "obs_mode": PRIMARY_OBS_MODE,
                        "swap": False, "shadow": True, "suppress_sender": False})
    R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], PF_SEED, 0)
    ctl = MS.ScriptedSender(CENTER)
    for _ in range(PF_STEPS):
        env.step([ctl.act(env.pos[0]), REST])
    residual = env.sender_residual_m()
    if residual is None:
        return {"pass": False, "error": "shadow grid not created"}
    tx, ty = CENTER
    at_sender = float(abs(residual[ty, tx]))
    far = float(abs(residual[2, 2]))
    return {"residual_at_sender_cell": at_sender, "residual_at_far_cell": far,
            "localised_to_sender": bool(at_sender > 10.0 * (far + 1e-12)),
            "pass": bool(at_sender > 0.0),
            "note": "D1 is PROVISIONAL / diagnostic only; D2 replay is the clean primary."}


def _pf_estimators(snap, snap_hash) -> dict:
    """Exercise every estimator on a tiny synthetic record set (wiring only, non-registered)."""
    def mk(block, seed, d, swap, suppress, obs_mode=PRIMARY_OBS_MODE, delay=0):
        spec = _unit(block, "A" if block != "B" else "B", seed, d, swap,
                     suppress_sender=suppress, obs_mode=obs_mode, delay_steps=delay)
        env = make_env_for(spec)
        pol, na, amap, _m = load_receiver("pb", spec["train_seed"])
        out = campaign_rollout(env, pol, snap, CENTER, CENTER, RECEIVER_POS, seed, EP_KEY,
                               na, amap, swap=swap, delay_steps=delay, steps=PF_STEPS)
        rec = dict(spec); rec.update(out); rec["done"] = True
        return rec
    recs = []
    for s in (2000, 2001):
        for d, swap in DIRECTIONS:
            recs.append(mk("A_with", s, d, swap, False))
            recs.append(mk("A_without", s, d, swap, True))
            recs.append(mk("B", s, d, swap, False))
            recs.append(mk("C", s, d, swap, False))
    idx = index_records(recs)
    # estimators over the (non-registered) synthetic units
    out = {
        "T_recv_Awith_Awithout": t_recv(idx, "A_with", "A_without"),
        "T_recv_Awith_C": t_recv(idx, "A_with", "C"),
        "D_recv_harvest": d_recv_harvest(idx, "A_with", "A_without"),
        "D_recv_recovery": d_recv(idx, "A_with", "A_without"),
        "D_coll": d_coll(idx, "A_with", "B"),
        "null_calibration": null_calibration(idx),
    }
    fin = lambda v: v is not None and np.isfinite(float(v))
    ok = (fin(out["T_recv_Awith_Awithout"].get("T_recv"))
          and fin(out["D_recv_harvest"].get("delta"))
          and fin(out["D_recv_recovery"].get("delta"))
          and fin(out["D_coll"].get("delta")))
    # recovery must never be conflated with harvest (they are separate fields)
    sep = all(("receiver_r_harvest" in r and "receiver_r_recovery" in r) for r in recs)
    return {"estimators": out, "all_finite": bool(ok),
            "harvest_recovery_separated": bool(sep),
            "pass": bool(ok and sep)}


def _pf_paired(snap) -> dict:
    """Identical initial state across arms per (seed, direction) — hash-verified (§10)."""
    seed = 2000
    hashes = {}
    for d, swap in DIRECTIONS:
        hs = set()
        for spec_kw in ({"arm": "A"}, {"arm": "A", "suppress_sender": True},
                        {"arm": "B"}, {"arm": "C"}):
            spec = _unit("PF", spec_kw["arm"], seed, d, swap,
                         suppress_sender=spec_kw.get("suppress_sender", False))
            env = make_env_for(spec)
            sender, receiver = R.assign_roles(swap)
            pos = [None, None]; pos[sender] = CENTER; pos[receiver] = RECEIVER_POS
            R.restore_episode_two(env, snap, pos, seed, EP_KEY)
            hs.add(R.env_state_hash(env))
        hashes[d] = sorted(hs)
    matched = all(len(v) == 1 for v in hashes.values())
    return {"initial_hashes_by_direction": hashes, "matched": bool(matched),
            "pass": bool(matched)}


def _pf_replay(snap) -> dict:
    """Deterministic replay: same unit twice -> identical final state hash."""
    spec = _unit("A_with", "A", 2000, "0->1", False)
    env1 = make_env_for(spec); env2 = make_env_for(spec)
    pol, na, amap, _m = load_receiver("pb", spec["train_seed"])
    o1 = campaign_rollout(env1, pol, snap, CENTER, CENTER, RECEIVER_POS, 2000, EP_KEY, na, amap,
                          steps=PF_STEPS)
    o2 = campaign_rollout(env2, pol, snap, CENTER, CENTER, RECEIVER_POS, 2000, EP_KEY, na, amap,
                          steps=PF_STEPS)
    return {"hash_run1": o1["final_state_hash"], "hash_run2": o2["final_state_hash"],
            "resource_hash_match": bool(o1["final_resource_hash"] == o2["final_resource_hash"]),
            "pass": bool(o1["final_state_hash"] == o2["final_state_hash"])}


def _pf_resume(outdir: str, snap, snap_hash) -> dict:
    spec = _unit("PF_resume", "A", 2000, "0->1", False)
    probe = os.path.join(outdir, spec["unit_id"] + ".json")
    if os.path.exists(probe):                       # hermetic across repeated preflights
        os.remove(probe)
    cache = {}
    r1 = run_unit(spec, outdir, snap, snap_hash, cache, steps=40)
    r2 = run_unit(spec, outdir, snap, snap_hash, cache, steps=40)
    return {"first_status": r1["status"], "second_status": r2["status"],
            "path": r1["path"], "skipped_completed": bool(r2["status"] == "exists"),
            "pass": bool(r1["status"] == "completed" and r2["status"] == "exists")}


def _pf_atomic(outdir: str) -> dict:
    path = os.path.join(outdir, "_pf_atomic_probe.json")
    _write_json_atomic(path, {"probe": True, "value": 123})
    back = _read_json(path)
    leftover = os.path.exists(path + ".tmp")
    return {"roundtrip_ok": bool(back == {"probe": True, "value": 123}),
            "no_tmp_leftover": bool(not leftover), "pass": bool(back == {"probe": True, "value": 123})}


def _pf_prior_modules(snap) -> dict:
    """Re-run the established B5 preflight (P1–P8) checks in-process (read-only)."""
    res = {}
    for name, fn in (("P1", MP.p_sender_deposit), ("P2", MP.p_sender_determinism),
                     ("P3", MP.p_observability), ("P4", MP.p_frozen_receiver),
                     ("P5", MP.p_registered_w2_effect), ("P6", MP.p_arm_c),
                     ("P7", MP.p_six_action_receiver), ("P8", MP.p_pb_receiver)):
        try:
            res[name] = bool((fn(snap) or {}).get("pass"))
        except Exception:
            res[name] = False
    return {"results": res, "all_pass": bool(all(res.values())),
            "pass": bool(all(res.values()))}


# ============================================================================
# CLI
# ============================================================================
def run_full_campaign(outdir: str) -> dict:
    """The registered campaign (requires --authorized; §13 authorization granted 2026-12-12,
    Rev 3.2-C).  B5a is written BEFORE treatment inspection; the primary family is never shrunk."""
    R.configure_runtime()
    snap, snap_hash = F.build_snapshot()
    plan = build_plan()
    campaign = run_campaign(plan, outdir, snap, snap_hash)

    # --- B5a: null calibration from deposit-off data ONLY, written before treatment inspection
    deposit_off_blocks = [s for s in plan if s["block"] in ("A_without", "B", "C")]
    recs_off = load_records(outdir, deposit_off_blocks)
    thresholds = write_thresholds(index_records(recs_off),
                                  extra={"rule": "B5a deposit-off only; written pre-treatment"})

    # --- registered analysis (only now is treatment inspected)
    recs = load_records(outdir, plan)
    idx = index_records(recs)
    gates = evaluate_gates(idx, thresholds, recs)
    tier = evidence_tier(gates)

    missing = sorted(set(s["unit_id"] for s in plan) - set(r["unit_id"] for r in recs))
    result = {
        "deliverable": "Stage B5 — substrate-mediated information transfer (registered campaign)",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "snapshot_hash": snap_hash, "n_planned": len(plan), "n_completed": len(recs),
        "missing_units": missing,
        "campaign_runtime": {k: campaign[k] for k in ("wall_seconds", "n_total", "n_completed",
                                                      "n_error")},
        "thresholds": thresholds,
        "gates": gates, "evidence_tier": tier,
        "interpretation_boundary": [
            "Receiver capability is established under Rev 3.2 (§D5-7); it is NOT the B5 result.",
            "A behavioural response is not automatically productive exploitation.",
            "D2 removes the sender's FULL environmental footprint (incl. resource-mediated "
            "consequences), not the substrate channel alone (D5-4).",
            "Scripted sender + learned receiver is NOT learned sender-receiver coordination (B6).",
            "Resource-mediated reception is not direct M-field observation (D5-5).",
            "No generalization beyond the frozen substrate, this configuration, this budget.",
        ],
    }
    _write_json_atomic(REPORT_CAMPAIGN, result)
    _write_json_atomic(REPORT_DECISION, {"gates": gates, "evidence_tier": tier,
                                         "thresholds": thresholds,
                                         "missing_units": missing})
    return result


# ============================================================================
# greedy companion — SUPPLEMENTARY, NON-GATING (outside the §8 84-episode budget)
# ============================================================================
def _verify_separation(sampled_outdir: str, greedy_outdir: str, plan: Sequence[dict]) -> dict:
    """Confirm the greedy companion did not touch the sampled dataset."""
    s_recs = load_records(sampled_outdir, plan)
    g_recs = load_records(greedy_outdir, plan)
    s_greedy = sum(1 for r in s_recs if r.get("greedy") or r.get("companion") == "greedy")
    g_sampled = sum(1 for r in g_recs if not r.get("greedy"))
    return {
        "sampled_n": len(s_recs), "greedy_n": len(g_recs), "n_planned": len(plan),
        "n_sampled_records_labelled_greedy": int(s_greedy),
        "sampled_untouched": bool(s_greedy == 0),
        "greedy_all_greedy": bool(g_sampled == 0 and len(g_recs) == len(plan)),
        "separate_outdirs": bool(os.path.abspath(sampled_outdir) != os.path.abspath(greedy_outdir)),
    }


def run_companion_greedy(outdir: str) -> dict:
    """SUPPLEMENTARY, NON-GATING companion pass (outside the §8 84-episode budget).

    Re-evaluates the SAME registered units (seeds, directions, arms, delays, receiver
    checkpoints, conditions) under greedy (argmax) action selection — changing ONLY the
    action-selection mode.  It does NOT recompute B5a thresholds, does NOT feed the gates /
    Holm correction / final verdict, and writes to a separate output directory so a sampled
    artifact can never be overwritten.  Every greedy record is labelled ``companion: greedy``.
    """
    R.configure_runtime()
    snap, snap_hash = F.build_snapshot()
    plan = build_plan()
    campaign = run_campaign(plan, outdir, snap, snap_hash, greedy=True)
    recs = load_records(outdir, plan)
    verification = _verify_separation(OUTDIR_DEFAULT, outdir, plan)
    comp = {
        "deliverable": "Stage B5 — greedy companion (SUPPLEMENTARY, NON-GATING)",
        "note": ("Supplementary execution OUTSIDE the §8 84-episode budget.  Sampled results alone "
                 "determine T_recv, D_recv_harvest, D_recv, D_coll, the registered gates, Holm "
                 "correction, and the final verdict.  This pass changes ONLY the action-selection "
                 "mode (greedy/argmax) on the same registered units; no threshold was recalibrated "
                 "and the primary analysis is unchanged."),
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "snapshot_hash": snap_hash, "n_planned": len(plan), "n_completed": len(recs),
        "greedy_outdir": outdir, "sampled_outdir": OUTDIR_DEFAULT,
        "campaign_runtime": {k: campaign[k] for k in ("wall_seconds", "n_total", "n_completed",
                                                      "n_error")},
        "separation_verification": verification,
        "units": {
            r["unit_id"]: {
                "block": r["block"], "seed": r["seed"], "dir_key": r["dir_key"],
                "obs_mode": r["obs_mode"], "delay_steps": r["delay_steps"],
                "receiver_action_counts": r["receiver_action_counts"],
                "receiver_harvest_fraction": r["receiver_harvest_fraction"],
                "receiver_r_harvest": r["receiver_r_harvest"],
                "receiver_entropy_mean": r["receiver_entropy_mean"],
                "companion": r.get("companion"),
            }
            for r in recs
        },
    }
    _write_json_atomic(REPORT_GREEDY, comp)
    return comp


def main():
    ap = argparse.ArgumentParser(description="Stage B5 campaign / preflight (Rev 3.2-C)")
    ap.add_argument("--mode", choices=["preflight", "campaign", "greedy"], default="preflight")
    ap.add_argument("--outdir", default=None)
    ap.add_argument("--authorized", action="store_true",
                    help="explicit authorization for the registered campaign (§13)")
    args = ap.parse_args()

    if args.mode == "preflight":
        preflight(args.outdir or PREFLIGHT_OUTDIR)
        return

    if args.mode == "greedy":
        # supplementary, non-gating companion (explicitly authorized 2026-12-12); never
        # touches the sampled dataset and never feeds the registered gates.
        run_companion_greedy(args.outdir or GREEDY_OUTDIR_DEFAULT)
        return

    # campaign mode requires explicit authorization (§13); granted 2026-12-12 (Rev 3.2-C)
    if not args.authorized:
        raise SystemExit("B5 campaign is NOT AUTHORIZED (§13).  Pass --authorized only after "
                         "explicit authorization to launch the registered campaign.")
    run_full_campaign(args.outdir or OUTDIR_DEFAULT)


if __name__ == "__main__":
    main()
