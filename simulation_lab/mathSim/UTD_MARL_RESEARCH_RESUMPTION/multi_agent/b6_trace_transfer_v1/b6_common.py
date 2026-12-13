"""
b6_common.py
============
B6 Trace Transfer v1 — shared foundation.

READ-ONLY w.r.t. every frozen production source. This module reuses:
  b51_obs_adapter.make_b51_env  (production env with W2 coupling)
  oracle_v2_common.DwellThenRestSender / R0-R3 / init_ic0 / CONFIGURATIONS
  ma_sender.ScriptedSender
  faithful_marl_env action constants

New in this module:
  RestSender — sender that RESTSs for the whole episode (true no-footprint control)
  B6LearnedReceiver — thin wrapper to run a trained PPO checkpoint as a receiver
  make_b6_env — arm-specific env factory (addresses Item-D: Arm B uses RestSender, not suppress)
  run_b6_episode — single-episode runner returning per-step records + summary
  gate_e_oracle_check — privileged oracle feasibility gate

Registered spec: B6_TRACE_TRANSFER_SPEC.md / .json
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from typing import Optional, Sequence, Tuple

import numpy as np

# ---------------------------------------------------------------------------- paths
_HERE = os.path.dirname(os.path.abspath(__file__))
_MA   = os.path.dirname(_HERE)
_RES  = os.path.dirname(_MA)
_B51  = os.path.join(_MA, 'b5_1_direct_m')
_V2   = os.path.join(_MA, 'pre_b6_oracle_v2')
_SCRIPTS = os.path.join(_RES, 'scripts')
_ACC     = os.path.join(_RES, 'accelerated_backend')
_CAL     = os.path.join(_RES, 'UTD_STAGE_C_CALIBRATION', 'scripts')
_CAL_ML  = os.path.join(_CAL, 'MARL_LEARNING')

for _p in (_B51, _V2, _SCRIPTS, _ACC, _CAL_ML, _CAL):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import b51_common as C          # noqa: E402
import b51_obs_adapter as OA    # noqa: E402
import oracle_v2_common as V2C  # noqa: E402
from faithful_marl_env import HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W  # noqa: E402

# Activate the validated accelerated backend (AccelGrid replaces the reference Grid).
# This is the same adoption used by the production Stage C / B5 / B5.1 campaigns.
# SHA-256 of accelerated_substrate.py is verified in source_hash_manifest.json.
try:
    import stagec_backend as _sb
    _sb.activate('accelerated')
except Exception as _e:
    import warnings
    warnings.warn(f'[b6_common] accelerated backend unavailable, falling back to reference: {_e}')

# ---------------------------------------------------------------------------- registered constants
GRID        = C.GRID            # (32, 32)
N_AGENTS    = C.N_AGENTS        # 2
STEPS       = C.STEPS           # 800
W2          = dict(C.W2)        # {kappa_cap:0.5, kappa_regen:1.0, M_ref:0.05}
OBS_DIM     = C.OBS_DIM         # 32
M_OBS       = tuple(C.M_OBS_INDICES)   # (1,7,13,19,25)
RES_OBS     = tuple(6 * b + 5 for b in range(5))

T_DWELL_PRIMARY   = 400
T_DWELL_SECONDARY = 300

RECOVERY_COEF = 0.3
A_LOW  = 0.01
M_REC  = 0.1

CONFIGURATIONS = V2C.CONFIGURATIONS   # 8 frozen (target, receiver_start) pairs

OUT_DIR   = _HERE
SPEC_JSON = os.path.join(_HERE, 'B6_TRACE_TRANSFER_SPEC.json')
HASH_FILE = os.path.join(_HERE, 'source_hash_manifest.json')


# ---------------------------------------------------------------------------- source integrity
def verify_sources() -> dict:
    """Verify SHA-256 hashes of all protected source files against the registered manifest.

    Paths in the manifest are relative to the mathSim root directory.
    """
    # mathSim root = four levels up from _HERE (b6_trace_transfer_v1/multi_agent/UTD_.../mathSim)
    _mathsim = os.path.normpath(os.path.join(_HERE, '..', '..', '..'))
    with open(HASH_FILE) as f:
        manifest = json.load(f)
    result = {'all_ok': True, 'checks': {}}
    for name, entry in manifest['sources'].items():
        rel_path = entry['path']
        abs_path = os.path.join(_mathsim, rel_path)
        expected = entry['sha256']
        if not os.path.exists(abs_path):
            result['checks'][name] = {'ok': False, 'reason': 'file_missing', 'path': abs_path}
            result['all_ok'] = False
            continue
        with open(abs_path, 'rb') as f:
            got = hashlib.sha256(f.read()).hexdigest()
        ok = (got == expected)
        result['checks'][name] = {'ok': ok, 'expected': expected[:16]+'...', 'got': got[:16]+'...'}
        if not ok:
            result['all_ok'] = False
    return result


# ---------------------------------------------------------------------------- RestSender
class RestSender:
    """Sender that RESTSs for the entire episode.

    This is the correct no-footprint control (Arm B). It removes BOTH substrate impulse
    AND resource depletion — unlike suppress_agents=(0,) which only withholds the impulse
    while still allowing the sender to deplete resources (source audit Item D).
    """
    name = 'RestSender'

    def act(self, pos) -> int:
        return REST


# ---------------------------------------------------------------------------- DwellThenRestSender (re-export)
DwellThenRestSender = V2C.DwellThenRestSender


# ---------------------------------------------------------------------------- env factory
def make_b6_env(arm: str, seed: int = 0, t_dwell: int = T_DWELL_PRIMARY):
    """Build the production two-agent env for a B6 arm.

    Arms:
      A  SENDER_TRACE_FULL         full obs, real sender
      B  NO_SENDER_FOOTPRINT       full obs, rest sender (no impulse, no resource depletion)
      C  SENDER_TRACE_RESOURCE_ONLY resource_only obs, real sender
      D  SENDER_TRACE_M_ABLATION   m_ablation obs (A/D/B/S visible, M zeroed), real sender
      E  SENDER_TRACE_PRIVILEGED   full obs + privileged raw state access, real sender
      F  SENDER_TRACE_OBS_SCRAMBLE full obs + M observation spatially permuted, real sender

    Returns (env, sender) tuple. The sender is a fresh instance per call.
    Note: Arm B uses RestSender — do NOT use suppress_agents for the no-sender control.
    """
    obs_mode_map = {
        'A': 'full', 'B': 'full', 'C': 'resource_only',
        'D': 'm_ablation', 'E': 'full', 'F': 'full',
    }
    assert arm in obs_mode_map, f'unknown arm {arm!r}'
    obs_mode  = obs_mode_map[arm]
    scramble  = (arm == 'F')
    # NO suppress_agents in any arm: Arm B achieves no-footprint via RestSender.
    env = OA.make_b51_env(
        'A', seed=int(seed),
        obs_mode=obs_mode,
        scramble_m_obs=scramble,
        suppress_agents=None,   # intentionally None — see Item D note
        shadow_sender=False,
        w2=W2,
    )
    return env


def make_sender(arm: str, target, t_dwell: int = T_DWELL_PRIMARY):
    if arm == 'B':
        return RestSender()
    return DwellThenRestSender(target=target, t_dwell=t_dwell)


# ---------------------------------------------------------------------------- IC-0 initialiser
def init_ic0(env, sender_pos, receiver_pos):
    """Reset env to IC-0 (blank substrate) and place agents at registered positions."""
    env.reset()
    env.pos = [list(sender_pos), list(receiver_pos)]
    env.t = 0
    if hasattr(env, 'last_records'):
        env.last_records = []
    obs = env._obs_all()
    return obs


# ---------------------------------------------------------------------------- R0 / R3 (re-export)
R0LocalHarvest   = V2C.R0LocalHarvest
R3EconomicBound  = V2C.R3EconomicBound


# ---------------------------------------------------------------------------- episode runner
def run_b6_episode(arm: str, *, config: dict, seed: int = 0,
                   t_dwell: int = T_DWELL_PRIMARY,
                   receiver=None,
                   record_steps: bool = False) -> dict:
    """Run one complete B6 episode for the given arm and configuration.

    Parameters
    ----------
    arm        : one of A/B/C/D/E/F
    config     : dict with keys 'target' and 'receiver_start'
    seed       : env seed
    t_dwell    : sender dwell steps (default T_DWELL_PRIMARY=400)
    receiver   : a receiver object with .act(env, obs)->int method.
                 If None, uses R0LocalHarvest.
    record_steps: if True, include per-step substrate snapshots in result

    Returns
    -------
    dict with keys:
      arm, config_id, seed, t_dwell,
      r_harvest_total, r_recovery_total, r_survival_total, r_degrade_total, r_total,
      recovery_eligible_steps, harvest_steps, rest_steps, move_steps,
      M_at_target_final, A_at_target_final,
      receiver_final_pos, sender_final_pos,
      steps (optional per-step records)
    """
    target         = tuple(config['target'])
    receiver_start = tuple(config['receiver_start'])
    config_id      = config.get('config_id', config.get('id', '?'))

    env    = make_b6_env(arm, seed=seed, t_dwell=t_dwell)
    sender = make_sender(arm, target=target, t_dwell=t_dwell)
    if receiver is None:
        receiver = R0LocalHarvest()

    # V2-faithful placement: the registered DwellThenRestSender schedule starts the
    # sender at CENTER and walks axis-first to the target before dwelling.  The earlier
    # harness defect placed the sender directly on the target, which shifted the
    # activation-decay window and removed the travel-path impulses (diagnosed in
    # b6_gate_e_diagnostic.py; corrected here, inside b6_trace_transfer_v1 only).
    obs = init_ic0(env, sender_pos=CENTER, receiver_pos=receiver_start)
    obs_sender, obs_receiver = obs[0], obs[1]

    r_harvest_total = r_recovery_total = r_survival_total = r_degrade_total = 0.0
    recovery_eligible_steps = harvest_steps = rest_steps = move_steps = 0

    steps_data = [] if record_steps else None

    for _t in range(STEPS):
        a_sender   = sender.act(tuple(env.pos[0]))
        a_receiver = receiver.act(env, obs_receiver)

        obs, rewards, dones, _ = env.step([a_sender, a_receiver])
        obs_sender, obs_receiver = obs[0], obs[1]

        rec = env.last_records[1] if hasattr(env, 'last_records') and env.last_records else {}
        r_h = float(rec.get('harvest', 0.0))
        r_r = float(rec.get('recovery', 0.0))
        r_s = float(rec.get('survival', 0.0))
        r_d = float(rec.get('degradation', 0.0))
        r_harvest_total   += r_h
        r_recovery_total  += r_r
        r_survival_total  += r_s
        r_degrade_total   += r_d

        if bool(rec.get('recovery_eligible', False)):
            recovery_eligible_steps += 1
        if a_receiver == HARVEST:
            harvest_steps += 1
        elif a_receiver == REST:
            rest_steps += 1
        else:
            move_steps += 1

        if record_steps:
            x_t, y_t = target
            st = env.grid.states[(x_t, y_t)]
            steps_data.append({
                't': int(env.t),
                'a_receiver': int(a_receiver),
                'r_harvest': r_h, 'r_recovery': r_r,
                'M_target': float(st.memory),
                'A_target': float(st.activation),
                'recv_pos': list(env.pos[1]),
            })

        if all(dones):
            break

    # final substrate at target
    xt, yt = target
    st_final = env.grid.states[(xt, yt)]

    result = {
        'arm': arm,
        'config_id': config_id,
        'seed': seed,
        't_dwell': t_dwell,
        'r_harvest_total': round(r_harvest_total, 6),
        'r_recovery_total': round(r_recovery_total, 6),
        'r_survival_total': round(r_survival_total, 6),
        'r_degrade_total': round(r_degrade_total, 6),
        'r_total': round(r_harvest_total + r_recovery_total, 6),  # survival excluded per spec
        'recovery_eligible_steps': recovery_eligible_steps,
        'harvest_steps': harvest_steps,
        'rest_steps': rest_steps,
        'move_steps': move_steps,
        'M_at_target_final': round(float(st_final.memory), 8),
        'A_at_target_final': round(float(st_final.activation), 8),
        'receiver_final_pos': list(env.pos[1]),
        'sender_final_pos': list(env.pos[0]),
    }
    if record_steps:
        result['steps'] = steps_data
    return result


# ---------------------------------------------------------------------------- Gate E feasibility check
def gate_e_oracle_check(t_dwell: int = T_DWELL_PRIMARY, seed: int = 0,
                         verbose: bool = True) -> dict:
    """Run the privileged oracle (Arm E / R3) against the no-sender baseline (Arm B / R0)
    across all 8 registered configurations.

    Gate E threshold (registered):
      mean(R3_total - B_total) >= 5.0
      positive in >= 5/8 configurations

    Returns gate_pass bool plus per-config data.
    """
    results_E = []
    results_B = []

    for cfg in CONFIGURATIONS:
        config_id = cfg.get('config_id', cfg.get('id', '?'))
        target         = tuple(cfg['target'])
        receiver_start = tuple(cfg['receiver_start'])

        # Arm E: privileged oracle R3
        # t_ready = first step where eligible (from V2 calibration)
        # For T_dwell=400 eligible window opens ~step 484; conservative: use step 484
        t_ready_map = {300: 384, 400: 484}
        t_ready = t_ready_map.get(t_dwell, 484)

        r3 = R3EconomicBound(t_ready=t_ready)
        res_E = run_b6_episode('E', config=cfg, seed=seed,
                                t_dwell=t_dwell, receiver=r3)

        r0_b = R0LocalHarvest()
        res_B = run_b6_episode('B', config=cfg, seed=seed,
                                t_dwell=t_dwell, receiver=r0_b)

        results_E.append(res_E)
        results_B.append(res_B)

        delta = res_E['r_total'] - res_B['r_total']
        if verbose:
            print(f'  {config_id}: E={res_E["r_total"]:.3f}  B={res_B["r_total"]:.3f}'
                  f'  delta={delta:+.3f}'
                  f'  M_final={res_E["M_at_target_final"]:.4f}'
                  f'  elig_steps={res_E["recovery_eligible_steps"]}')

    deltas = [e['r_total'] - b['r_total'] for e, b in zip(results_E, results_B)]
    mean_delta = float(np.mean(deltas))
    n_positive = int(sum(d > 0 for d in deltas))

    gate_pass = (mean_delta >= 5.0) and (n_positive >= 5)

    summary = {
        'gate': 'E',
        't_dwell': t_dwell,
        'mean_delta': round(mean_delta, 4),
        'n_positive': n_positive,
        'n_configs': len(CONFIGURATIONS),
        'threshold_mean_delta': 5.0,
        'threshold_n_positive': 5,
        'gate_pass': gate_pass,
        'per_config': [
            {
                'config_id': CONFIGURATIONS[i]['config_id'],
                'E_total': results_E[i]['r_total'],
                'B_total': results_B[i]['r_total'],
                'delta': round(deltas[i], 4),
                'M_at_target_final': results_E[i]['M_at_target_final'],
                'recovery_eligible_steps': results_E[i]['recovery_eligible_steps'],
            }
            for i in range(len(CONFIGURATIONS))
        ],
    }
    return summary


if __name__ == '__main__':
    print('B6 source integrity check...')
    chk = verify_sources()
    for name, r in chk['checks'].items():
        status = 'OK' if r['ok'] else 'FAIL'
        print(f'  {name}: {status}')
    print(f'All OK: {chk["all_ok"]}')
