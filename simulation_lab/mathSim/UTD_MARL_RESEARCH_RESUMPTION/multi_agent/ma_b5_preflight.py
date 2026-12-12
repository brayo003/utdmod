"""
multi_agent/ma_b5_preflight.py
================================
Stage B5 **preflight / readiness** validation.  Short probes ONLY — this script does NOT
run the B5 campaign.  It proves the mechanisms that the B5 preregistration depends on are
wired correctly, then writes a machine-readable readiness artifact.

Checks
------
  P1  sender deposit        — scripted sender builds a LOCALISED M trace vs a no-deposit
                              control (mechanism: a sender can modify the substrate).
  P2  sender determinism    — two identical runs => identical final substrate hash.
  P3  observability split   — resource_only zeroes the substrate block; full exposes it;
                              m_ablation zeroes only M.  (resource-mediated vs direct-M)
  P4  frozen receiver wiring— scripted sender + frozen 5-action receiver runs end-to-end
                              in the 6-action env (ACT_MAP applied; HARVEST unreachable).
  P5  registered W2 pair    — the registered (kappa_cap, kappa_regen, M_ref) is accepted and
                              the coupling is active (real != zero).
  P6  registered Arm-C      — the M-only scramble (coupling_input='shuffle') preserves the M
                              multiset while destroying spatial structure (Moran's I).
  P7  six-action receiver   — the receiver-capability correction is WIRED: a separately
                              identified, UNTRAINED 6-action head (HARVEST reachable) runs
                              end-to-end (audit §4, protocol P-C; no training performed).
  P8  P-B receiver init     — the transfer-and-extend INITIALIZATION is correct: feature
                              extractor identical to frozen; nav rows copied to env-action
                              indices; HARVEST row independently initialised; frozen checkpoint
                              SHA-256 unchanged; HARVEST reachable (no training performed).

READ-ONLY w.r.t. every frozen source.  Writes `multi_agent/stage_b5_preflight.json`.
No policy is trained; no frozen equation/parameter/Numba setting is changed.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import traceback
from typing import Optional

import numpy as np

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

import ma_env as ME  # noqa: E402
import ma_runner as R  # noqa: E402
import ma_sender as MS  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
import stagec_env as SCE  # noqa: E402
from faithful_marl_env import HARVEST, REST  # noqa: E402

REPORT_JSON = os.path.join(_HERE, "stage_b5_preflight.json")

GRID = F.GRID
STEPS = F.STEPS
CENTER = (16, 16)
RECEIVER_POS = (16, 20)

# ---- REGISTERED B5 parameters (from the Stage B4 review decisions) -------------------
W2_REGISTERED = {"kappa_cap": 0.5, "kappa_regen": 1.0, "M_ref": 0.05}
ARM_C_LEVEL = "M_only_task_coupling (coupling_input='shuffle')"
PROBE_STEPS = 120


def _fresh(arm: str, *, seed: int = 0, max_steps: int = STEPS, coupling: bool = True,
           obs_mode: str = "full", kappa_cap: float = 0.0, kappa_regen: float = 0.0,
           M_ref: float = 0.05):
    return ME.make_ma_env(arm, seed=seed, grid_size=GRID, n_agents=2, max_steps=max_steps,
                          coupling=coupling, kappa_cap=kappa_cap, kappa_regen=kappa_regen,
                          M_ref=M_ref, obs_mode=obs_mode)


def _snapshot():
    snap, h = F.build_snapshot()
    return snap, h


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ============================================================================
# P1 / P2 — sender deposit + determinism
# ============================================================================
def p_sender_deposit(snap) -> dict:
    env = _fresh("A", seed=0, max_steps=PROBE_STEPS + 10, coupling=False)
    active = MS.deposit_probe(env, snap, seed=0, ep_key=0, target=CENTER,
                              receiver_pos=RECEIVER_POS, steps=PROBE_STEPS, sender_active=True)
    env2 = _fresh("A", seed=0, max_steps=PROBE_STEPS + 10, coupling=False)
    control = MS.deposit_probe(env2, snap, seed=0, ep_key=0, target=CENTER,
                               receiver_pos=RECEIVER_POS, steps=PROBE_STEPS, sender_active=False)
    effect = active["dM_target"] - control["dM_target"]
    localised = abs(active["dM_target"]) > 100.0 * (abs(active["dM_control_cell"]) + 1e-12)
    return {
        "active": {k: active[k] for k in ("steps", "dM_target", "dM_control_cell",
                                          "M_target_after", "final_state_hash")},
        "control": {k: control[k] for k in ("steps", "dM_target", "M_target_after",
                                            "final_state_hash")},
        "deposit_effect_vs_control": effect,
        "localised_to_target": bool(localised),
        "pass": bool(effect > 0.0 and localised),
    }


def p_sender_determinism(snap) -> dict:
    def run():
        env = _fresh("A", seed=0, max_steps=PROBE_STEPS + 10, coupling=False)
        return MS.deposit_probe(env, snap, seed=0, ep_key=0, target=CENTER,
                                receiver_pos=RECEIVER_POS, steps=PROBE_STEPS,
                                sender_active=True)["final_state_hash"]
    h1, h2 = run(), run()
    return {"hash_run1": h1, "hash_run2": h2, "pass": bool(h1 == h2)}


# ============================================================================
# P3 — receiver observability separation
# ============================================================================
def p_observability(snap) -> dict:
    """Same deposit, three obs modes; compare the observer's SELF block [A,M,D,B,S,res]."""
    blocks = {}
    for mode in ("resource_only", "full", "m_ablation"):
        env = _fresh("A", seed=0, max_steps=PROBE_STEPS + 10, coupling=False, obs_mode=mode)
        # observe from the SENDER's cell: agent 0 is the scripted sender AT the target
        R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], 0, 0)
        ctl = MS.ScriptedSender(CENTER)
        for _ in range(PROBE_STEPS):
            obs, _r, _d, _ = env.step([ctl.act(env.pos[0]), REST])
        blocks[mode] = [float(v) for v in obs[0][0:6]]
    ro, fu, ma = blocks["resource_only"], blocks["full"], blocks["m_ablation"]
    sub_fields_real_only_zero = all(abs(v) == 0.0 for v in ro[0:5])          # A,M,D,B,S zeroed
    full_exposes_M = fu[1] > 0.0
    m_ablation_zeroes_M = ma[1] == 0.0 and any(abs(ma[i]) > 0.0 for i in (0, 2, 3, 4))
    return {
        "self_block_by_mode": blocks,
        "resource_only_zeroes_substrate_fields": bool(sub_fields_real_only_zero),
        "full_exposes_M": bool(full_exposes_M),
        "m_ablation_zeroes_only_M": bool(m_ablation_zeroes_M),
        "pass": bool(sub_fields_real_only_zero and full_exposes_M and m_ablation_zeroes_M),
        "note": ("resource_only -> receiver can only be RESOURCE-MEDIATED; full -> DIRECT-M "
                 "perception possible.  The frozen receiver is resource_only (see P4)."),
    }


# ============================================================================
# P4 — frozen receiver wiring
# ============================================================================
def p_frozen_receiver(snap) -> dict:
    try:
        policy, amap, meta = MS.load_frozen_receiver(policy_seed=0)
    except Exception as exc:
        return {"pass": False, "error": f"{type(exc).__name__}: {exc}"}
    env = _fresh("A", seed=0, max_steps=40 + 10, coupling=True, obs_mode="resource_only",
                 **W2_REGISTERED)
    out = MS.run_episode_scripted(env, policy, snap, start_sender=CENTER,
                                  start_receiver=RECEIVER_POS, target=CENTER, seed=0,
                                  ep_key=0, mode="eval", steps=40,
                                  receiver_action_map=amap)
    counts = out["receiver_action_counts"]
    env_actions_ok = counts[HARVEST] == 0        # frozen receiver structurally cannot HARVEST
    return {
        "checkpoint": meta,
        "receiver_action_counts": counts,
        "receiver_never_harvests": bool(env_actions_ok),
        "sender_harvests": out["sender_harvests"],
        "sender_time_to_arrive": out["sender_time_to_arrive"],
        "final_state_hash": out["final_state_hash"],
        "pass": bool(env_actions_ok and out["sender_harvests"] > 0),
        "note": ("frozen 5-action receiver wired via ACT_MAP; structurally cannot HARVEST "
                 "(hence cannot send).  Empirical transfer behaviour is a B5 result, not here."),
    }


# ============================================================================
# P5 — registered W2 pair accepted + active
# ============================================================================
def p_registered_w2_effect(snap) -> dict:
    def run(input_mode):
        env = _fresh("A", seed=0, max_steps=PROBE_STEPS + 10, coupling=True, **W2_REGISTERED)
        env.coupling_input = input_mode
        R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], 0, 0)
        ctl = MS.ScriptedSender(CENTER)
        for _ in range(PROBE_STEPS):
            env.step([ctl.act(env.pos[0]), REST])
        return float(env.resource.sum())
    r_real = run("real")
    r_zero = run("zero")
    return {
        "registered": dict(W2_REGISTERED),
        "probe_steps": PROBE_STEPS,
        "res_total_real": r_real, "res_total_zero": r_zero,
        "coupling_effect_total": r_real - r_zero,
        "coupling_active": bool(r_real - r_zero > 0.0),
        "pass": bool(r_real - r_zero > 0.0),
    }


# ============================================================================
# P6 — registered Arm-C (M-only scramble)
# ============================================================================
def p_arm_c(snap) -> dict:
    env = _fresh("C", seed=0, max_steps=PROBE_STEPS + 10, coupling=True,
                 obs_mode="full", **W2_REGISTERED)
    R.restore_episode_two(env, snap, [CENTER, RECEIVER_POS], 0, 0)
    ctl = MS.ScriptedSender(CENTER)
    for _ in range(PROBE_STEPS):
        env.step([ctl.act(env.pos[0]), REST])
    real = env.real_M_field()
    meff = env.coupling_M_field()
    multiset = bool(np.array_equal(np.sort(real.ravel()), np.sort(meff.ravel())))
    i_real = SCE.morans_i(real)
    i_eff = SCE.morans_i(meff)
    i_null = -1.0 / (real.size - 1)
    destroyed = bool(abs(i_eff - i_null) < abs(i_real - i_null) * 0.25 or np.isnan(i_eff))
    return {
        "level": ARM_C_LEVEL,
        "multiset_preserved": multiset,
        "morans_I_real": float(i_real), "morans_I_eff": float(i_eff),
        "morans_I_null": float(i_null),
        "structure_destroyed": destroyed,
        "pass": bool(multiset and destroyed),
    }


# ============================================================================
# P7 — six-action receiver scaffold (correction; design-only, no training)
# ============================================================================
def p_six_action_receiver(snap) -> dict:
    """Verifies the receiver-capability correction is WIRED (audit §4, protocol P-C).

    Uses an UNTRAINED 6-action head; **no** training / initialisation run is performed.
    Checks: (a) six-action head; (b) identity distinct from the frozen receiver; (c) the env
    APPLIES a receiver HARVEST (R2 not structurally blocked); (d) end-to-end wiring under the
    scripted sender with a native 6-action head (``receiver_action_map=None``).
    """
    policy, meta = MS.make_six_action_receiver(policy_seed=0)
    n_actions = int(getattr(policy.actor, "n_actions", -1))
    try:
        _fp, _amap, frozen_meta = MS.load_frozen_receiver(policy_seed=0)
        frozen_id = frozen_meta.get("checkpoint_path")
        distinct = meta["identity"] != frozen_meta.get("identity")
    except Exception as exc:                              # frozen ckpt optional for this check
        frozen_id, distinct = None, True
        meta["frozen_load_error"] = f"{type(exc).__name__}: {exc}"

    env_r = _fresh("A", seed=0, max_steps=20 + 10, coupling=False, obs_mode="resource_only")
    reach = MS.receiver_harvest_reachability(env_r, snap, sender_pos=(16, 5),
                                            receiver_pos=CENTER, seed=0, ep_key=0, steps=20)

    env = _fresh("A", seed=0, max_steps=40 + 10, coupling=True, obs_mode="resource_only",
                 **W2_REGISTERED)
    out = MS.run_episode_scripted(env, policy, snap, start_sender=CENTER,
                                  start_receiver=RECEIVER_POS, target=CENTER, seed=0,
                                  ep_key=0, mode="eval", steps=40, receiver_action_map=None)
    counts = out["receiver_action_counts"]
    return {
        "identity": meta["identity"], "n_actions": n_actions, "trained": bool(meta.get("trained")),
        "frozen_checkpoint": frozen_id, "identity_distinct_from_frozen": bool(distinct),
        "harvest_reachability": reach,
        "wired_action_counts": counts, "wired_action_counts_len": len(counts),
        "sender_harvests": out["sender_harvests"],
        "pass": bool(n_actions == 6 and meta.get("trained") is False and distinct
                     and reach["reachable"] and len(counts) == 6),
        "note": ("Separately identified 6-action receiver scaffold (audit §4, protocol P-C). "
                 "UNTRAINED; the production protocol is registered separately and NOT executed "
                 "here.  HARVEST is reachable -> the resource-acquisition link (R2) is testable "
                 "with a 6-action receiver, unlike the frozen 5-action receiver (P4)."),
    }


# ============================================================================
# P8 — P-B transfer-and-extend initialization validated (no training)
# ============================================================================
def p_pb_receiver(snap) -> dict:
    """Validates the P-B **initialization** (not its learning); no training is performed.

    Confirms: feature extractor identical to the frozen actor; the five navigation rows copied to
    the correct env-action indices; the HARVEST row independently initialised and distinct from
    every frozen row; the frozen checkpoint file UNCHANGED (SHA-256); HARVEST reachable; separate
    identity.  The receiver is UNTRAINED -> NOT yet exploitation-capable (see §D5-7).
    """
    frozen_policy, _amap, fmeta = MS.load_frozen_receiver(policy_seed=0)
    frozen_actor = frozen_policy.actor
    ckpt = fmeta.get("checkpoint_path")
    sha_before = _sha256_file(ckpt) if ckpt and os.path.exists(ckpt) else None

    policy, meta = MS.make_pb_receiver(policy_seed=0, init_seed=0)
    sha_after = _sha256_file(ckpt) if ckpt and os.path.exists(ckpt) else None
    new_actor = policy.actor

    fe_ok = all(torch.equal(a.detach(), b.detach())
                for a, b in zip(new_actor.feature_extractor.parameters(),
                                frozen_actor.feature_extractor.parameters()))
    nav_ok = True
    for i in range(len(MS.ACT_MAP)):
        j = int(MS.ACT_MAP[i])
        if not (torch.equal(new_actor.action_head.weight[j], frozen_actor.action_head.weight[i])
                and torch.equal(new_actor.action_head.bias[j], frozen_actor.action_head.bias[i])):
            nav_ok = False
    hw = new_actor.action_head.weight[HARVEST]
    harvest_distinct = all(not torch.equal(hw, frozen_actor.action_head.weight[i])
                           for i in range(frozen_actor.action_head.weight.shape[0]))
    harvest_finite = bool(torch.isfinite(hw).all())

    env_r = _fresh("A", seed=0, max_steps=30, coupling=False, obs_mode="resource_only")
    reach = MS.receiver_harvest_reachability(env_r, snap, (16, 5), CENTER, 0, 0, steps=20)

    return {
        "identity": meta["identity"], "n_actions": int(new_actor.n_actions),
        "row_map": meta["row_map"], "harvest_row_index": meta["harvest_row_index"],
        "trained": bool(meta["trained"]),
        "feature_extractor_identical": bool(fe_ok),
        "nav_rows_copied_to_env_indices": bool(nav_ok),
        "harvest_row_distinct": bool(harvest_distinct and harvest_finite),
        "frozen_sha256": sha_before,
        "frozen_checkpoint_unchanged": bool(sha_before is not None and sha_before == sha_after),
        "harvest_reachability": reach,
        "pass": bool(int(new_actor.n_actions) == 6 and fe_ok and nav_ok and harvest_distinct
                     and harvest_finite and sha_before == sha_after and reach["reachable"]
                     and meta["trained"] is False),
        "note": ("P-B transfer+extend INITIALIZATION validated (nav policy preserved; HARVEST row "
                 "independently initialised; frozen checkpoint untouched).  This does NOT show "
                 "learning: the receiver is UNTRAINED and NOT yet exploitation-capable.  The "
                 "preregistration §D5-7 documented fine-tuning protocol is a separately authorized "
                 "step."),
    }


# ============================================================================
# MAIN
# ============================================================================
def main() -> dict:
    t0 = time.time()
    rec = R.configure_runtime()
    snap, snap_hash = _snapshot()
    report = {
        "deliverable": "Stage B5 preflight / readiness (short probes only; no campaign)",
        "backend": rec["backend"], "activation_utc": rec.get("activated_utc"),
        "torch_threads": torch.get_num_threads(),
        "snapshot_hash": snap_hash,
        "registered_params": {"w2": dict(W2_REGISTERED), "arm_c_level": ARM_C_LEVEL},
        "sections": {}, "errors": {},
    }
    checks = (("P1_sender_deposit", lambda: p_sender_deposit(snap)),
              ("P2_sender_determinism", lambda: p_sender_determinism(snap)),
              ("P3_observability", lambda: p_observability(snap)),
              ("P4_frozen_receiver", lambda: p_frozen_receiver(snap)),
              ("P5_registered_w2", lambda: p_registered_w2_effect(snap)),
              ("P6_arm_c_m_only", lambda: p_arm_c(snap)),
              ("P7_six_action_receiver", lambda: p_six_action_receiver(snap)),
              ("P8_pb_receiver_init", lambda: p_pb_receiver(snap)))
    for name, fn in checks:
        try:
            report["sections"][name] = fn()
        except Exception:
            report["sections"][name] = None
            report["errors"][name] = traceback.format_exc()

    report["all_pass"] = bool(not report["errors"] and
                              all((report["sections"].get(n) or {}).get("pass")
                                  for n, _ in checks))
    report["wall_seconds"] = round(time.time() - t0, 2)

    tmp = REPORT_JSON + ".tmp"
    with open(tmp, "w") as f:
        json.dump(report, f, indent=2, default=str)
    os.replace(tmp, REPORT_JSON)

    print("=" * 78)
    print("Stage B5 preflight / readiness (no campaign)")
    print("=" * 78)
    for name, _ in checks:
        v = report["sections"].get(name)
        print(f"[{name}] pass={None if v is None else v.get('pass')}")
    if report["errors"]:
        print("ERRORS:")
        for k, v in report["errors"].items():
            print(f"  {k}: {v.splitlines()[-1]}")
    print(f"[all_pass] {report['all_pass']}")
    print(f"wall={report['wall_seconds']}s -> {REPORT_JSON}")
    return report


if __name__ == "__main__":
    main()
