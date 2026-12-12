"""
multi_agent/b5_1_direct_m/b51_fidelity.py
=========================================
B5.1 Gate 0 fidelity verification + observation-adapter unit checks.

WHAT IT VERIFIES
----------------
F1  Subclass-vs-base BIT IDENTITY: `B51DirectMEnv(scramble off)` and
    `ma_env.MATwoAgentEnv` — same snapshot, same positions, same action sequence — produce
    identical per-step observations, identical per-step env-state hashes, and identical
    final resource hashes over N steps.  (Scramble OFF must be a no-op.)
F2  Scramble is OBSERVATION-ONLY: with `scramble_m_obs=True` the observations change but the
    REAL substrate (`real_M_field`) and the env/resource hashes are identical to the
    non-scrambled run (the physics is untouched).
F3  Observation modes: `full` exposes a nonzero M channel after a deposit; `resource_only`
    and `m_ablation` zero it (M indices = 0).
F4  Observation layout: obs length is 32; M positions are (1,7,13,19,25); position is
    (30,31); the channel/pos indices documented in `b51_common` match the live tensor.

READ-ONLY w.r.t. every frozen source.
"""

from __future__ import annotations

import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from b51_common import (  # noqa: E402
    W2, OBS_DIM, M_OBS_INDICES, POS_OBS_INDICES, CENTER, RECEIVER_START,
    write_json_atomic,
)
import b51_obs_adapter as OA  # noqa: E402
import ma_env as ME  # noqa: E402
import ma_runner as R  # noqa: E402
import stage2b_b_ppo as F  # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402


def _base_env(seed: int, obs_mode: str):
    return ME.make_ma_env("A", seed=seed, grid_size=(32, 32), n_agents=2, max_steps=800,
                          impulse_magnitude=0.12, resource_regen_rate=0.02, harvest_yield=0.1,
                          coupling=True, kappa_cap=W2["kappa_cap"], kappa_regen=W2["kappa_regen"],
                          M_ref=W2["M_ref"], obs_mode=obs_mode)


def _action_seq(n: int, seed: int = 7):
    rng = np.random.RandomState(seed)
    return [(int(rng.randint(0, 6)), int(rng.randint(0, 6))) for _ in range(n)]


# ---------------------------------------------------------------------------- F1
def verify_subclass_identity(steps: int = 200, seed: int = 0) -> dict:
    snap, _h = F.build_snapshot()
    a = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
    b = _base_env(seed, "full")
    oa = R.restore_episode_two(a, snap, [CENTER, RECEIVER_START], seed, 0)
    ob = R.restore_episode_two(b, snap, [CENTER, RECEIVER_START], seed, 0)
    obs_ok = bool(np.array_equal(np.asarray(oa), np.asarray(ob)))
    seq = _action_seq(steps)
    first_mismatch = None
    for t, act in enumerate(seq):
        oa, ra, da, _ = a.step(list(act))
        ob, rb, db, _ = b.step(list(act))
        if not (np.array_equal(np.asarray(oa), np.asarray(ob))
                and ra == rb and list(da) == list(db)
                and F._env_state_hash(a) == F._env_state_hash(b)):
            first_mismatch = t
            break
    res_ok = (F._resource_hash(a) == F._resource_hash(b))
    ms_ok = (F._env_state_hash(a) == F._env_state_hash(b))
    return {"pass": bool(obs_ok and first_mismatch is None and res_ok and ms_ok),
            "init_obs_identical": obs_ok, "steps": steps, "first_mismatch_step": first_mismatch,
            "final_state_hash_identical": ms_ok, "final_resource_hash_identical": res_ok,
            "final_state_hash": F._env_state_hash(a)}


# ---------------------------------------------------------------------------- F2
def verify_scramble_is_observation_only(steps: int = 120, seed: int = 0) -> dict:
    snap, _h = F.build_snapshot()
    real = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=False)
    scr = OA.make_b51_env("A", seed=seed, obs_mode="full", scramble_m_obs=True)
    o_real = R.restore_episode_two(real, snap, [CENTER, RECEIVER_START], seed, 0)
    o_scr = R.restore_episode_two(scr, snap, [CENTER, RECEIVER_START], seed, 0)
    # substrate must start identical
    sub_init_ok = bool(np.array_equal(real.real_M_field(), scr.real_M_field()))
    # drive an identical deposit-producing action sequence
    ctl = MS_scripted(CENTER)
    obs_diff_any = False
    for _ in range(steps):
        a_send = ctl.act(real.pos[0])
        o_real, _r, _d, _ = real.step([a_send, REST])
        o_scr, _r2, _d2, _ = scr.step([a_send, REST])
        if not np.array_equal(o_real[1], o_scr[1]):
            obs_diff_any = True
    sub_final_ok = bool(np.array_equal(real.real_M_field(), scr.real_M_field()))
    res_ok = (F._resource_hash(real) == F._resource_hash(scr))
    state_ok = (F._env_state_hash(real) == F._env_state_hash(scr))
    return {"pass": bool(sub_init_ok and sub_final_ok and res_ok and state_ok and obs_diff_any),
            "substrate_initial_identical": sub_init_ok, "substrate_final_identical": sub_final_ok,
            "resource_hash_identical": res_ok, "state_hash_identical": state_ok,
            "observations_differ": obs_diff_any, "steps": steps}


def MS_scripted(target):
    import ma_sender as _MS
    return _MS.ScriptedSender(tuple(target))


# ---------------------------------------------------------------------------- F3 / F4
def verify_obs_modes(steps: int = 120, seed: int = 0) -> dict:
    snap, _h = F.build_snapshot()
    out = {}
    for mode in ("full", "resource_only", "m_ablation"):
        env = OA.make_b51_env("A", seed=seed, obs_mode=mode, scramble_m_obs=False)
        R.restore_episode_two(env, snap, [CENTER, RECEIVER_START], seed, 0)
        ctl = MS_scripted(CENTER)
        obs = None
        for _ in range(steps):
            obs, _r, _d, _ = env.step([ctl.act(env.pos[0]), REST])
        recv = np.asarray(obs[1], dtype=np.float64)
        m_vals = recv[list(M_OBS_INDICES)]
        out[mode] = {
            "obs_len": int(recv.size),
            "M_channel": [float(x) for x in m_vals.tolist()],
            "M_channel_absmax": float(np.abs(m_vals).max()),
        }
    full_ok = out["full"]["obs_len"] == OBS_DIM and out["full"]["M_channel_absmax"] > 0.0
    res_ok = out["resource_only"]["M_channel_absmax"] == 0.0
    abl_ok = out["m_ablation"]["M_channel_absmax"] == 0.0
    return {"pass": bool(full_ok and res_ok and abl_ok), "modes": out,
            "full_exposes_M": full_ok, "resource_only_zeros_M": res_ok,
            "m_ablation_zeros_M": abl_ok}


def verify_layout() -> dict:
    lay = OA.obs_layout()
    ok = (lay["obs_dim"] == 32 and tuple(lay["M_global_indices"]) == tuple(M_OBS_INDICES)
          and tuple(lay["position_indices"]) == tuple(POS_OBS_INDICES)
          and lay["sender_state_present"] is False)
    return {"pass": bool(ok), "layout": lay}


# ---------------------------------------------------------------------------- aggregate
def run_all(steps: int = 200, obs_steps: int = 120) -> dict:
    out = {"F1_subclass_identity": verify_subclass_identity(steps=steps),
           "F2_scramble_observation_only": verify_scramble_is_observation_only(steps=obs_steps),
           "F3_observation_modes": verify_obs_modes(steps=obs_steps),
           "F4_layout": verify_layout()}
    out["all_pass"] = bool(all(v.get("pass") for v in out.values()))
    return out


def write_report(steps: int = 200, obs_steps: int = 120) -> dict:
    rep = run_all(steps=steps, obs_steps=obs_steps)
    write_json_atomic(os.path.join(_HERE, "b51_fidelity.json"), rep)
    return rep


def main():
    rep = write_report()
    print("=" * 78)
    print("B5.1 Gate 0 fidelity verification")
    print("=" * 78)
    for name, c in rep.items():
        if isinstance(c, dict) and "pass" in c:
            print(f"[{name}] pass={c['pass']}")
    print("-" * 78)
    print(f"ALL_PASS = {rep['all_pass']}")
    print(f"report -> {os.path.join(_HERE, 'b51_fidelity.json')}")
    return 0 if rep["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
