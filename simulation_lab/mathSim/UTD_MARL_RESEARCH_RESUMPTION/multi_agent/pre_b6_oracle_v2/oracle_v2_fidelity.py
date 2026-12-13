"""
multi_agent/pre_b6_oracle_v2/oracle_v2_fidelity.py
==================================================
ORACLE V2 — Stage 2 fidelity check.

Establishes (BEFORE any calibration/confirmatory run) that:
  1. IC-0 is a genuinely blank M substrate (A/M/D/B = 0, S = 0.5, resource = 100).
  2. The dwell-then-rest sender matches the production ``ScriptedSender`` bit-for-bit over the
     approach+dwell window; with an unbounded dwell it is bit-identical for the whole episode;
     after the dwell it emits REST only.
  3. The v2 receiver arm R0 reproduces v1 arm A behaviour on the v1 configuration (IC-S, target
     CENTER, receiver start RECEIVER_START) — identical R2 (harvest) endpoint.
  4. Scramble is observation-only (substrate bit-identical); no-sender removes the footprint.

READ-ONLY w.r.t. production.
"""
from __future__ import annotations

import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_V1 = os.path.join(os.path.dirname(_HERE), "pre_b6_oracle_feasibility")
for _p in (_HERE, _V1):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import oracle_v2_common as OC          # noqa: E402
import ma_runner as R                  # noqa: E402
import ma_sender as MS                 # noqa: E402
import stage2b_b_ppo as B              # noqa: E402
from faithful_marl_env import HARVEST, REST  # noqa: E402


# ---------------------------------------------------------------------------- 1. IC-0 blank
def check_ic0_blank(seed: int = 0) -> dict:
    env = OC.make_v2_env("A", seed)
    OC.init_ic0(env, [OC.CENTER, (16, 23)])
    A = OC.a_field(env)
    M = OC.m_field(env)
    S = np.array([[env.grid.states[(x, y)].structuralResistance for x in range(env.w)]
                  for y in range(env.h)])
    D = np.array([[env.grid.states[(x, y)].fieldDepth for x in range(env.w)]
                  for y in range(env.h)])
    Bl = np.array([[env.grid.states[(x, y)].baseline for x in range(env.w)]
                   for y in range(env.h)])
    res_uniform = bool(np.all(env.resource == env.initial_resource))
    ok = (float(M.max()) == 0.0 and float(A.max()) == 0.0 and float(D.max()) == 0.0
          and float(Bl.max()) == 0.0 and float(S.min()) == 0.5 and float(S.max()) == 0.5
          and res_uniform and float(env.initial_resource) == 100.0)
    return {"pass": bool(ok), "max_M": float(M.max()), "max_A": float(A.max()),
            "max_D": float(D.max()), "max_B": float(Bl.max()),
            "S_range": [float(S.min()), float(S.max())], "resource_uniform": res_uniform,
            "initial_resource": float(env.initial_resource)}


# ---------------------------------------------------------------------------- 2. sender fidelity
def _run_sender(ctl, target, steps):
    env = OC.make_v2_env("A", 0)
    OC.init_ic0(env, [OC.CENTER, (16, 23)])
    acts, hashes = [], []
    for _ in range(steps):
        a = ctl.act(env.pos[0])
        acts.append(int(a))
        env.step([a, REST])
        hashes.append(B._env_state_hash(env))
    return acts, hashes


def check_dwell_sender(steps: int = 300) -> dict:
    target = (16, 20)                        # C6 target; sender navigates from CENTER
    arrival = abs(OC.CENTER[0] - target[0]) + abs(OC.CENTER[1] - target[1])
    out = {}

    # (a) finite dwell: equal to ScriptedSender up to the dwell end, then REST.
    T = 150
    s_acts, s_hash = _run_sender(MS.ScriptedSender(target), target, steps)
    d_ctl = OC.DwellThenRestSender(target, T)
    d_acts = []
    env = OC.make_v2_env("A", 0)
    OC.init_ic0(env, [OC.CENTER, (16, 23)])
    d_hash = []
    for _ in range(steps):
        a = d_ctl.act(env.pos[0])
        d_acts.append(int(a))
        env.step([a, REST])
        d_hash.append(B._env_state_hash(env))
    div = next((t for t in range(steps) if d_acts[t] != s_acts[t]), None)
    pre_equal = (div is None) or all(d_acts[t] == s_acts[t] for t in range(div))
    pre_hash_equal = (div is None) or all(d_hash[t] == s_hash[t] for t in range(div))
    post_rest = (div is None) or all(d_acts[t] == REST for t in range(div, steps))
    out["finite_dwell"] = {
        "t_dwell": T, "divergence_step": div, "arrival_steps": arrival,
        "expected_divergence": arrival + T,
        "actions_equal_before_divergence": bool(pre_equal),
        "state_hash_equal_before_divergence": bool(pre_hash_equal),
        "REST_after_divergence": bool(post_rest),
        "dwell_harvests": int(d_ctl.harvests),
        "pass": bool(pre_equal and pre_hash_equal and post_rest
                     and d_ctl.harvests == T and div == arrival + T),
    }

    # (b) unbounded dwell: bit-identical to ScriptedSender for the entire episode.
    big = OC.DwellThenRestSender(target, 10 ** 9)
    b_acts = []
    env2 = OC.make_v2_env("A", 0)
    OC.init_ic0(env2, [OC.CENTER, (16, 23)])
    b_hash = []
    for _ in range(steps):
        a = big.act(env2.pos[0])
        b_acts.append(int(a))
        env2.step([a, REST])
        b_hash.append(B._env_state_hash(env2))
    whole_equal = bool(b_acts == s_acts and b_hash == s_hash)
    out["unbounded_dwell"] = {"steps": steps, "actions_identical": bool(b_acts == s_acts),
                              "state_hash_identical": bool(b_hash == s_hash),
                              "pass": whole_equal}
    out["pass"] = bool(out["finite_dwell"]["pass"] and out["unbounded_dwell"]["pass"])
    return out


# ---------------------------------------------------------------------------- 3. R0 == v1 arm A
def check_receiver_r0_matches_v1(steps: int = OC.STEPS) -> dict:
    import oracle_common as V1                        # v1 module (read-only import)
    v1 = V1.run_oracle_episode("A", "A", 1100, steps=steps,
                               target=OC.CENTER, start=OC.RECEIVER_START)
    v2 = OC.run_v2_episode("A", "R0", target=OC.CENTER, receiver_start=OC.RECEIVER_START,
                           t_dwell=steps, ic="IC-S", seed=1100, ep_key=0, steps=steps)
    ok = (abs(v1["R2_harvest"] - v2["r_harvest"]) <= 1e-12
          and v1["final_state_hash"] == v2["final_state_hash"]
          and v1["final_resource_hash"] == v2["final_resource_hash"])
    return {"pass": bool(ok),
            "v1_R2_harvest": v1["R2_harvest"], "v2_r_harvest": v2["r_harvest"],
            "state_hash_equal": v1["final_state_hash"] == v2["final_state_hash"],
            "resource_hash_equal": v1["final_resource_hash"] == v2["final_resource_hash"],
            "steps": int(steps)}


# ---------------------------------------------------------------------------- 4. control semantics
def check_scramble_semantics(steps: int = 60, seed: int = 0) -> dict:
    plain = OC.make_v2_env("A", seed)
    scr = OC.make_v2_env("A_scramble", seed)
    for e in (plain, scr):
        OC.init_ic0(e, [OC.CENTER, (16, 23)])
    acts = [[HARVEST if i % 3 == 0 else REST, REST] for i in range(steps)]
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
    return {"pass": bool(state_ok and obs_m_diff > 0.0),
            "substrate_bit_identical": bool(state_ok), "max_obs_M_channel_diff": obs_m_diff}


def check_nosender_semantics(steps: int = 200) -> dict:
    with_s = OC.make_v2_env("A", 0)
    no_s = OC.make_v2_env("A_nosender", 0)
    for e in (with_s, no_s):
        OC.init_ic0(e, [OC.CENTER, (16, 23)])
    ctl = MS.ScriptedSender(OC.CENTER)
    for _ in range(steps):
        a = ctl.act(with_s.pos[0])
        with_s.step([a, REST])
        no_s.step([a, REST])
    mw = OC.m_field(with_s)
    mn = OC.m_field(no_s)
    return {"pass": bool(float(mn.sum()) == 0.0 and float(mw.sum()) > 0.0),
            "M_field_sum_with_sender": float(mw.sum()),
            "M_field_sum_no_sender": float(mn.sum())}


# ---------------------------------------------------------------------------- aggregate
def run_all(steps: int = 300) -> dict:
    R.configure_runtime()
    rep = {}
    rep["ic0_blank"] = check_ic0_blank()
    rep["dwell_sender"] = check_dwell_sender(steps=steps)
    rep["receiver_r0_matches_v1"] = check_receiver_r0_matches_v1()
    rep["scramble_semantics"] = check_scramble_semantics()
    rep["nosender_semantics"] = check_nosender_semantics()
    rep["PASS"] = bool(
        rep["ic0_blank"]["pass"]
        and rep["dwell_sender"]["pass"]
        and rep["receiver_r0_matches_v1"]["pass"]
        and rep["scramble_semantics"]["pass"]
        and rep["nosender_semantics"]["pass"])
    return rep


if __name__ == "__main__":
    r = run_all()
    OC.write_json_atomic(os.path.join(_HERE, "ORACLE_V2_FIDELITY.json"), r)
    for k, v in r.items():
        if isinstance(v, dict) and "pass" in v:
            print(f"[{k}] pass={v['pass']}")
    print("FIDELITY_PASS =", r["PASS"])
