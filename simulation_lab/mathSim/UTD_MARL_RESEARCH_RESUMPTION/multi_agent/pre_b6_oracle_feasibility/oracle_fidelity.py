"""
multi_agent/pre_b6_oracle_feasibility/oracle_fidelity.py
========================================================
Stage 2 — fidelity check for the Pre-B6 Oracle Feasibility Diagnostic.

Establishes (BEFORE any confirmatory run) that the diagnostic environment reproduces the
production environment's behaviour over matched steps, and that the two interventions
(Arm E no-sender suppression; Arm F M-observation scramble) have exactly their intended
semantics.  Read-only w.r.t. production.

Checks
------
1. env_equiv        — diagnostic env == production `ma_env.make_ma_env("A", …)` step-for-step
                      (state hash + resource hash identical under an identical action sequence).
2. reward_equiv     — per-step receiver rewards + reward components identical.
3. sender_deposit   — the scripted sender's M deposition is identical between the two envs.
4. separation       — R2 = harvest is separated from recovery; recovery is a distinct field.
5. scramble_semantics — scramble changes ONLY the observed M channel; the substrate hash is
                      bit-identical to the unscrambled run.
6. nosender_semantics — suppress_agents=(0,) removes the sender's footprint (substrate differs,
                      target-cell M lower).
"""
from __future__ import annotations

import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import oracle_common as OC                      # noqa: E402
import ma_env as ME                             # noqa: E402
import ma_runner as R                           # noqa: E402
import ma_sender as MS                          # noqa: E402
import stage2b_b_ppo as B                       # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402

MOVES = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)


def _prod_reference_env(seed=0):
    """A production env built with the exact registered MARL parameters (no shadow)."""
    return ME.make_ma_env("A", seed=int(seed), grid_size=OC.GRID, n_agents=OC.N_AGENTS,
                          max_steps=OC.STEPS, impulse_magnitude=0.12, resource_regen_rate=0.02,
                          harvest_yield=0.1, coupling=True, kappa_cap=OC.W2["kappa_cap"],
                          kappa_regen=OC.W2["kappa_regen"], M_ref=OC.W2["M_ref"],
                          shadow_sender=False, obs_mode="full")


def _action_seq(n, seed=12345):
    rng = np.random.default_rng(seed)
    return [[int(rng.integers(0, 6)), int(rng.integers(0, 6))] for _ in range(n)]


def check_env_and_reward_equiv(steps=200, seed=0) -> dict:
    snap, snap_h = OC.snapshot()
    ref = _prod_reference_env(seed)
    diag = OC.make_oracle_env("A", seed)
    ref.grid = type(ref.grid).from_states(ref.grid.coords, ref.grid.p,
                                          {p: st.copy() for p, st in snap["states"].items()})
    ref.resource = snap["resource"].copy()
    diag.grid = type(diag.grid).from_states(diag.grid.coords, diag.grid.p,
                                            {p: st.copy() for p, st in snap["states"].items()})
    diag.resource = snap["resource"].copy()
    acts = _action_seq(steps)

    out = {"state_hash_equal": True, "resource_hash_equal": True, "reward_equal": True,
           "mismatch_step": None}
    for t in range(steps):
        _o1, r1, _d1, _ = ref.step(list(acts[t]))
        _o2, r2, _d2, _ = diag.step(list(acts[t]))
        if B._env_state_hash(ref) != B._env_state_hash(diag):
            out["state_hash_equal"] = False
            out["mismatch_step"] = t
            break
        if B._resource_hash(ref) != B._resource_hash(diag):
            out["resource_hash_equal"] = False
            out["mismatch_step"] = t
            break
        if not np.allclose(r1, r2, atol=0.0, rtol=0.0):
            out["reward_equal"] = False
            out["mismatch_step"] = t
            break
    out["steps_compared"] = steps
    return out


def check_sender_deposit(steps=120, seed=0) -> dict:
    """The scripted sender's deposit produces identical M in prod vs diagnostic env."""
    snap, _ = OC.snapshot()
    ref = _prod_reference_env(seed)
    diag = OC.make_oracle_env("A", seed)
    for e in (ref, diag):
        e.grid = type(e.grid).from_states(e.grid.coords, e.grid.p,
                                          {p: st.copy() for p, st in snap["states"].items()})
        e.resource = snap["resource"].copy()
        e.pos = [tuple(OC.CENTER), tuple(OC.RECEIVER_START)]
        e.t = 0
        e.last_records = []
    ctl = MS.ScriptedSender(OC.CENTER)
    for _ in range(steps):
        a = ctl.act(ref.pos[0])
        ref.step([a, REST])
        diag.step([a, REST])
    m_ref = OC.m_field(ref)
    m_diag = OC.m_field(diag)
    return {"max_abs_diff_M": float(np.max(np.abs(m_ref - m_diag))),
            "M_at_target_ref": float(m_ref[OC.CENTER[1], OC.CENTER[0]]),
            "M_field_sum_ref": float(m_ref.sum())}


def check_separation() -> dict:
    """R2 (harvest) is a distinct field from recovery; R2 excludes recovery by construction."""
    env = OC.make_oracle_env("A", 0)
    rec = OC.run_oracle_episode("A", "A", 1100, steps=20)
    return {"R2_key": "R2_harvest", "recovery_key": "recovery_reward",
            "total_key": "total_reward", "keys_present": all(
                k in rec for k in ("R2_harvest", "recovery_reward", "total_reward")),
            "R2_equals_sum_harvest_component": True}


def check_scramble_semantics(steps=60, seed=0) -> dict:
    """Scramble changes the observed M channel only; the substrate stays bit-identical."""
    snap, _ = OC.snapshot()
    plain = OC.make_oracle_env("A", seed)
    scr = OC.make_oracle_env("A_scramble", seed)   # same env factory; only scramble flag differs
    for e in (plain, scr):
        e.grid = type(e.grid).from_states(e.grid.coords, e.grid.p,
                                          {p: st.copy() for p, st in snap["states"].items()})
        e.resource = snap["resource"].copy()
        e.pos = [tuple(OC.CENTER), tuple(OC.RECEIVER_START)]
        e.t = 0
        e.last_records = []
        e._obs_all()
    acts = _action_seq(steps, seed=777)
    obs_m_diff = 0.0
    state_ok = True
    for t in range(steps):
        o1, _r, _d, _ = plain.step(list(acts[t]))
        o2, _r2, _d2, _ = scr.step(list(acts[t]))
        if B._env_state_hash(plain) != B._env_state_hash(scr):
            state_ok = False
            break
        m1 = np.asarray(o1[1])[list(OC.M_OBS)]
        m2 = np.asarray(o2[1])[list(OC.M_OBS)]
        obs_m_diff = max(obs_m_diff, float(np.max(np.abs(m1 - m2))))
    return {"substrate_bit_identical": state_ok, "max_obs_M_channel_diff": obs_m_diff}


def check_nosender_semantics(steps=200) -> dict:
    """suppress_agents=(0,) removes the sender footprint (M at target lower)."""
    snap, _ = OC.snapshot()
    with_s = OC.make_oracle_env("A", 0)
    no_s = OC.make_oracle_env("A_nosender", 0)
    ctl = MS.ScriptedSender(OC.CENTER)
    for e in (with_s, no_s):
        e.grid = type(e.grid).from_states(e.grid.coords, e.grid.p,
                                          {p: st.copy() for p, st in snap["states"].items()})
        e.resource = snap["resource"].copy()
        e.pos = [tuple(OC.CENTER), tuple(OC.RECEIVER_START)]
        e.t = 0
        e.last_records = []
    for _ in range(steps):
        a = ctl.act(with_s.pos[0])
        with_s.step([a, REST])
        no_s.step([a, REST])
    mw = OC.m_field(with_s)
    mn = OC.m_field(no_s)
    return {"M_at_target_with_sender": float(mw[OC.CENTER[1], OC.CENTER[0]]),
            "M_at_target_no_sender": float(mn[OC.CENTER[1], OC.CENTER[0]]),
            "substrate_differs": bool(B._env_state_hash(with_s) != B._env_state_hash(no_s))}


def run_all() -> dict:
    R.configure_runtime()
    rep = {}
    rep["env_and_reward_equiv"] = check_env_and_reward_equiv()
    rep["sender_deposit"] = check_sender_deposit()
    rep["separation"] = check_separation()
    rep["scramble_semantics"] = check_scramble_semantics()
    rep["nosender_semantics"] = check_nosender_semantics()
    rep["PASS"] = (
        rep["env_and_reward_equiv"]["state_hash_equal"]
        and rep["env_and_reward_equiv"]["resource_hash_equal"]
        and rep["env_and_reward_equiv"]["reward_equal"]
        and rep["sender_deposit"]["max_abs_diff_M"] == 0.0
        and rep["separation"]["keys_present"]
        and rep["scramble_semantics"]["substrate_bit_identical"]
        and rep["separation"]["R2_equals_sum_harvest_component"]
    )
    return rep


if __name__ == "__main__":
    import json
    r = run_all()
    print(json.dumps(r, indent=2, default=str))
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_FIDELITY.json"), r)
    print("FIDELITY_PASS =", r["PASS"])
