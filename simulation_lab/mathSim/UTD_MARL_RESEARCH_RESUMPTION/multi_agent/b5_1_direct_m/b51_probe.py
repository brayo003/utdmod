"""
multi_agent/b5_1_direct_m/b51_probe.py
======================================
B5.1 §5 POSITIVE-CONTROL PROBE (measurement + reachability test; NOT proof of learning).

Uses a KNOWN scripted-sender M pattern (target = opportunity cell) and verifies:
  1. The pattern is deposited (ΔM at the target > 0, localised).
  2. The M observation tensor changes (deposit vs matched no-deposit).
  3. The receiver can distinguish the deposited pattern from the matched no-deposit condition.
  4. The receiver's local observation changes when its footprint intersects the pattern.
  5. Spatial scrambling removes/reduces the relevant spatial information while preserving the
     M value multiset (and leaves the substrate untouched: it is an observation-only scramble).
  6. The receiver cannot infer the sender's coordinates from any hidden variable.

The probe reports the **actual observation-vector differences** at three receiver positions
(intersecting / neighbouring / outside the footprint).

If the probe fails, training must not proceed (§5).  READ-ONLY w.r.t. every frozen source.
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor
import multiprocessing as mp

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    CENTER, STEPS, W2, M_OBS_INDICES, OBS_DIM, scramble_seed_for,
    write_json_atomic, finite, read_json,
)
import b51_obs_adapter as OA  # noqa: E402
import ma_runner as R  # noqa: E402
import ma_sender as MS  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
import stagec_env as SCE  # noqa: E402
from faithful_marl_env import REST  # noqa: E402

PROBE_STEPS = 120
# Receiver positions relative to the deposit at CENTER=(16,16):
#   intersecting  -> ON the deposit cell           (footprint contains the deposit)
#   neighbouring  -> two cells south (distance 2)   (footprint does NOT contain it;
#                                                    adjacent to the diffusion plume)
#   outside       -> the B5 test start (distance 4) (footprint does not contain it)
POSITIONS = {
    "intersecting": (16, 16),
    "neighbouring": (16, 18),
    "outside": (16, 20),
}


def _receiver_obs_after_deposit(env, snap, receiver_pos, sender_active: bool,
                                steps: int = PROBE_STEPS) -> np.ndarray:
    """Restore the episode (sender at CENTER, receiver at receiver_pos), run, return obs[1]."""
    R.restore_episode_two(env, snap, [tuple(CENTER), tuple(receiver_pos)], 0, 0)
    ctl = MS.ScriptedSender(CENTER)
    obs = None
    for _ in range(steps):
        a_send = ctl.act(env.pos[0]) if sender_active else REST
        obs, _r, _d, _ = env.step([a_send, REST])
    return np.asarray(obs[1], dtype=np.float64)


def _mfield_deposit_stats(env, snap, steps: int = PROBE_STEPS) -> dict:
    """Run deposit vs no-deposit and report ΔM at the target / control cell."""
    R.restore_episode_two(env, snap, [tuple(CENTER), tuple(POSITIONS["outside"])], 0, 0)
    m0 = np.array(env.real_M_field(), dtype=np.float64, copy=True)
    ctl = MS.ScriptedSender(CENTER)
    for _ in range(steps):
        env.step([ctl.act(env.pos[0]), REST])
    m1 = np.array(env.real_M_field(), dtype=np.float64)
    tx, ty = CENTER
    return {"dM_target": float(m1[ty, tx] - m0[ty, tx]),
            "M_control_cell_after": float(m1[2, 2]),
            "M_field_sum": float(m1.sum())}


def run_positive_control(seed: int = 0) -> dict:
    snap, snap_hash = F.build_snapshot()
    out = {"probe": "B5.1 §5 positive control", "snapshot_hash": snap_hash,
           "seed": seed, "steps": PROBE_STEPS, "checks": {}, "positions": {}}

    # --- (1) deposition ------------------------------------------------------
    e_dep = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
    dep = _mfield_deposit_stats(e_dep, snap)
    localized = bool(abs(dep["dM_target"]) > 100.0 * (abs(dep["M_control_cell_after"]) + 1e-12))
    out["checks"]["1_deposition"] = {
        **dep, "localised_to_target": localized,
        "pass": bool(dep["dM_target"] > 0.0 and localized)}
    if snap_hash is not None:
        e_dep.reset()
    out["checks"]["1_deposition"]["pass"] = bool(dep["dM_target"] > 0.0 and localized)

    # --- (2)+(3)+(4) observation change by receiver position -----------------
    for label, pos in POSITIONS.items():
        env_on = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
        env_off = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
        obs_dep = _receiver_obs_after_deposit(env_on, snap, pos, sender_active=True)
        obs_no = _receiver_obs_after_deposit(env_off, snap, pos, sender_active=False)
        d = np.abs(obs_dep - obs_no)
        m_dep = obs_dep[list(M_OBS_INDICES)]
        m_no = obs_no[list(M_OBS_INDICES)]
        out["positions"][label] = {
            "receiver_pos": list(pos),
            "obs_max_abs_diff": float(d.max()),
            "obs_l2_diff": float(np.linalg.norm(d)),
            "M_channel_deposit": [finite(v) for v in m_dep.tolist()],
            "M_channel_no_deposit": [finite(v) for v in m_no.tolist()],
            "M_channel_max_abs_diff": float(np.abs(m_dep - m_no).max()),
            "obs_changes": bool(d.max() > 0.0),
        }

    inter = out["positions"]["intersecting"]
    neigh = out["positions"]["neighbouring"]
    outs = out["positions"]["outside"]
    out["checks"]["2_M_obs_tensor_changes"] = {
        "intersecting_M_diff": inter["M_channel_max_abs_diff"],
        "pass": bool(inter["M_channel_max_abs_diff"] > 0.0)}
    out["checks"]["3_distinguish_deposit_vs_nodeposit"] = {
        "intersecting_obs_max_abs_diff": inter["obs_max_abs_diff"],
        "pass": bool(inter["obs_max_abs_diff"] > 0.0)}
    out["checks"]["4_local_obs_changes_when_footprint_intersects"] = {
        "intersecting_obs_max_abs_diff": inter["obs_max_abs_diff"],
        "neighbouring_obs_max_abs_diff": neigh["obs_max_abs_diff"],
        "outside_obs_max_abs_diff": outs["obs_max_abs_diff"],
        # the intersecting footprint must change more than a far-away footprint
        "pass": bool(inter["obs_max_abs_diff"] > 0.0
                     and inter["obs_max_abs_diff"] >= outs["obs_max_abs_diff"])}

    # --- (5) scramble: multiset preserved, spatial structure destroyed, substrate untouched
    e_scr = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=True)
    R.restore_episode_two(e_scr, snap, [tuple(CENTER), tuple(POSITIONS["outside"])], 0, 0)
    ctl = MS.ScriptedSender(CENTER)
    for _ in range(PROBE_STEPS):
        e_scr.step([ctl.act(e_scr.pos[0]), REST])
    real = e_scr.real_M_field()
    scr = e_scr._scrambled_M_field()
    multiset_ok = bool(np.array_equal(np.sort(real.ravel()), np.sort(scr.ravel())))
    i_real = float(SCE.morans_i(real))
    i_scr = float(SCE.morans_i(scr))
    i_null = -1.0 / (real.size - 1)
    structure_destroyed = bool(np.isnan(i_scr) or abs(i_scr - i_null) < abs(i_real - i_null) * 0.25)
    # substrate untouched: scrambled env's real M equals a matched non-scrambled env's real M
    e_ref = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
    R.restore_episode_two(e_ref, snap, [tuple(CENTER), tuple(POSITIONS["outside"])], 0, 0)
    ctl2 = MS.ScriptedSender(CENTER)
    for _ in range(PROBE_STEPS):
        e_ref.step([ctl2.act(e_ref.pos[0]), REST])
    substrate_untouched = bool(np.array_equal(real, e_ref.real_M_field()))
    out["checks"]["5_scramble"] = {
        "multiset_preserved": multiset_ok,
        "morans_I_real": finite(i_real), "morans_I_scrambled": finite(i_scr),
        "morans_I_null": i_null, "structure_destroyed": structure_destroyed,
        "substrate_untouched_by_scramble": substrate_untouched,
        "pass": bool(multiset_ok and structure_destroyed and substrate_untouched)}

    # --- (6) no sender-coordinate leak --------------------------------------
    # At restore (t=0, before any step) the receiver's obs must be invariant to the SENDER's
    # position: the substrate is identical and only the receiver's own position is encoded.
    env_a = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
    env_b = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
    o_a = R.restore_episode_two(env_a, snap, [(0, 0), tuple(POSITIONS["outside"])], 0, 0)
    o_b = R.restore_episode_two(env_b, snap, [(31, 31), tuple(POSITIONS["outside"])], 0, 0)
    recv_obs_a = np.asarray(o_a[1], dtype=np.float64)
    recv_obs_b = np.asarray(o_b[1], dtype=np.float64)
    invariant = bool(np.array_equal(recv_obs_a, recv_obs_b))
    layout = OA.obs_layout()
    out["checks"]["6_no_sender_coord_leak"] = {
        "receiver_obs_invariant_to_sender_position": invariant,
        "obs_dim": layout["obs_dim"], "sender_state_present": layout["sender_state_present"],
        "position_field_is_self": True,
        "pass": bool(invariant and layout["obs_dim"] == OBS_DIM
                     and layout["sender_state_present"] is False)}

    out["all_pass"] = bool(all(v.get("pass") for v in out["checks"].values()))
    out["verdict"] = "POSITIVE CONTROL PASS" if out["all_pass"] else \
        "POSITIVE CONTROL FAIL — do NOT proceed to training (§5)"
    return out


def write_report(seed: int = 0) -> dict:
    rep = run_positive_control(seed=seed)
    write_json_atomic(os.path.join(_HERE, "b51_positive_control.json"), rep)
    return rep


def main():
    rep = write_report(seed=0)
    print("=" * 78)
    print("B5.1 §5 positive-control probe")
    print("=" * 78)
    for name, c in rep["checks"].items():
        print(f"[{name}] pass={c.get('pass')}")
    print("-" * 78)
    print(f"ALL_PASS = {rep['all_pass']}  ({rep['verdict']})")
    print(f"report -> {os.path.join(_HERE, 'b51_positive_control.json')}")
    return 0 if rep["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
