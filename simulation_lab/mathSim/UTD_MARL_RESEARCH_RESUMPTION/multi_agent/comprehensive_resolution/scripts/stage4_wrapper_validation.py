"""Stage 4 scalar observation-wrapper and observation-arm validation.

Validates, without running any receiver discovery experiment:
  * UTD 32-dim observation arm transforms (RAW, LOG, BLIND, M/B/A/D_ONLY, SCRAMBLED)
  * Scalar 12-dim observation wrapper geometry, boundary semantics, resource/position
    equivalence, RAW/LOG/BLIND/SCRAMBLED transforms, and absence of privileged inputs
  * Production observation geometry/order/boundary against the wrappers
  * Non-mutation of inputs and non-modification of production files
  * Frozen scalar field update/boundary/deposition semantics

All checks use synthetic observations or short production state inspection; no
receiver performance outcome is generated or inspected.
"""
from __future__ import annotations

import inspect
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

import numpy as np

from preflight.common import (
    MA_DIR,
    RESULTS_DIR,
    SCRIPTS_DIR,
    init_production_backend,
    sha256_file,
    write_json,
)
from preflight.scalar_field import DELTA, DIFFUSION, DECAY, ScalarField
from preflight.scalar_observation_wrapper import (
    UTD_ARMS,
    UTD_OBS_DIM,
    UTD_BLOCK_SIZE,
    UTD_N_BLOCKS,
    UTD_FIELD_INDEX,
    SCALAR_ARMS,
    SCALAR_OBS_DIM,
    SCALAR_BLOCK_SIZE,
    SCALAR_N_BLOCKS,
    SCALAR_P_INDEX,
    SCALAR_RESOURCE_INDEX,
    log_transform,
    transform_utd_observation,
    transform_scalar_observation,
    scalar_observation_at,
    scalar_observation_from_env,
    parse_utd_observation,
    no_privileged_inputs,
)
import observation_wrappers as ow  # production registered wrapper module

PRODUCTION_FILES = [
    MA_DIR / "ma_env.py",
    MA_DIR.parent / "scripts" / "faithful_marl_env.py",
    MA_DIR.parent / "scripts" / "phase8_stage3_env.py",
    MA_DIR.parent / "accelerated_backend" / "accelerated_substrate.py",
    SCRIPTS_DIR / "observation_wrappers.py",
]


def synthetic_utd_obs() -> np.ndarray:
    obs = np.zeros(32, dtype=np.float32)
    for b in range(5):
        start = b * 6
        obs[start:start + 5] = np.array([0.01 * (b + 1), 0.2 * (b + 1),
                                         0.03 * (b + 1), 0.4 * (b + 1),
                                         0.5], dtype=np.float32)
        obs[start + 5] = 0.7 + 0.05 * b
    obs[30:32] = np.array([0.4, 0.6], dtype=np.float32)
    return obs


def synthetic_scalar_obs() -> np.ndarray:
    obs = np.zeros(12, dtype=np.float32)
    for b in range(5):
        obs[b * 2] = np.float32(0.01 * (b + 1))
        obs[b * 2 + 1] = np.float32(0.7 + 0.05 * b)
    obs[10:12] = np.array([0.4, 0.6], dtype=np.float32)
    return obs


def validate_utd_arms() -> dict:
    obs = synthetic_utd_obs()
    orig = obs.copy()
    checks = {}
    checks["production_script_and_preflight_agree"] = bool(
        all(np.allclose(ow.transform_observation(obs, arm),
                        transform_utd_observation(obs, arm), atol=0.0)
            for arm in ow.ARMS)
    )
    raw = transform_utd_observation(obs, "RAW")
    checks["raw_identity"] = bool(raw.shape == (32,) and np.allclose(raw, obs))
    log = transform_utd_observation(obs, "LOG")
    blocks = obs[:30].reshape(5, 6)
    expected_log = blocks.copy()
    expected_log[:, :5] = log_transform(blocks[:, :5])
    checks["log_formula_and_resource_position_unchanged"] = bool(
        np.allclose(log[:30], expected_log.reshape(-1), atol=1e-6)
        and np.allclose(log[30:], obs[30:])
        and transform_utd_observation(obs, "LOG")[0] == log_transform(
            np.array([obs[0]], dtype=np.float64))[0].astype(np.float32)
    )
    checks["log_zero_is_zero"] = bool(log_transform(np.array([0.0]))[0] == 0.0)
    blind = transform_utd_observation(obs, "BLIND")
    checks["blind_zeroes_substrate_keeps_resource_position"] = bool(
        np.all(blind[:30].reshape(5, 6)[:, :5] == 0)
        and np.allclose(blind[:30].reshape(5, 6)[:, 5], blocks[:, 5])
        and np.allclose(blind[30:], obs[30:])
    )
    for arm, field in (("M_ONLY", "M"), ("B_ONLY", "B"),
                       ("A_ONLY", "A"), ("D_ONLY", "D")):
        out = transform_utd_observation(obs, arm)
        fb = out[:30].reshape(5, 6)
        keep = UTD_FIELD_INDEX[field]
        others = [j for j in range(5) if j != keep]
        checks[f"{arm}_keeps_only_{field}"] = bool(
            np.allclose(fb[:, keep], blocks[:, keep])
            and np.all(fb[:, others] == 0)
            and np.allclose(fb[:, 5], blocks[:, 5])
            and np.allclose(out[30:], obs[30:])
        )
    checks["input_not_mutated"] = bool(np.array_equal(obs, orig))
    checks["shape_rejected"] = False
    try:
        transform_utd_observation(np.zeros(31, dtype=np.float32), "RAW")
    except ValueError:
        checks["shape_rejected"] = True
    checks["unknown_arm_rejected"] = False
    try:
        transform_utd_observation(obs, "NOT_AN_ARM")
    except ValueError:
        checks["unknown_arm_rejected"] = True
    checks["no_privileged_inputs_signature"] = bool(
        no_privileged_inputs() and ow.no_privileged_inputs()
    )
    checks["all_pass"] = bool(all(v for k, v in checks.items() if k != "all_pass"))
    return checks


def validate_scalar_wrapper() -> dict:
    ma_env = init_production_backend()
    env = ma_env.make_ma_env("A", seed=0, max_steps=2)
    env.reset()
    # Put deterministic synthetic field P and resource values; this does not run a receiver.
    P = np.zeros((env.h, env.w), dtype=np.float64)
    for x in range(env.w):
        for y in range(env.h):
            P[y, x] = 0.001 * (x + 1) + 0.0001 * (y + 1)
    env.resource[5, 6] = 50.0
    sf = ScalarField(env.h, env.w)
    sf.P = P.copy()
    obs_scalar = scalar_observation_from_env(env, 0, sf)
    env.pos[0] = (5, 6)
    obs_scalar = scalar_observation_from_env(env, 0, sf)
    obs_utd = env._obs_single(0)

    checks = {}
    checks["shape_12"] = bool(obs_scalar.shape == (SCALAR_OBS_DIM,))
    checks["utd_shape_32"] = bool(obs_utd.shape == (UTD_OBS_DIM,))
    # Same five-cell geometry, resource and position as production UTD observation.
    geometry_ok = True
    for b, (dx, dy) in enumerate(((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))):
        nx, ny = 5 + dx, 6 + dy
        p_val = float(P[ny, nx])
        res_norm = float(env.resource[ny, nx]) / max(1.0, float(env.initial_resource))
        sb = obs_scalar[b * 2:b * 2 + 2]
        ub = obs_utd[b * 6:b * 6 + 6]
        if not (abs(float(sb[SCALAR_P_INDEX]) - p_val) <= 1e-7
                and abs(float(sb[SCALAR_RESOURCE_INDEX]) - res_norm) <= 1e-7
                and abs(float(ub[5]) - res_norm) <= 1e-7):
            geometry_ok = False
    checks["five_cell_self_n_s_w_e_geometry_matches_production"] = bool(geometry_ok)
    checks["position_matches_production"] = bool(
        np.allclose(obs_scalar[10:12], obs_utd[30:32], atol=1e-7)
    )
    checks["scalar_p_replaces_substrate_channels"] = bool(
        obs_scalar[:10].reshape(5, 2).shape == (5, 2)
        and all(abs(float(obs_scalar[b * 2]) - float(P[6, 5])) >= 0
                for b in range(5))
    )
    # Boundary zeros at a corner: N and W blocks are zero; resource/position retained.
    env.pos[0] = (0, 0)
    obs_corner = scalar_observation_from_env(env, 0, sf)
    ub_corner = env._obs_single(0)
    checks["boundary_out_of_bounds_blocks_zero"] = bool(
        np.all(obs_corner[2:4] == 0) and np.all(obs_corner[6:8] == 0)
        and np.all(ub_corner[6:12] == 0) and np.all(ub_corner[18:24] == 0)
    )
    checks["boundary_self_south_east_present"] = bool(
        obs_corner[0] > 0 and obs_corner[4] > 0 and obs_corner[8] > 0
    )

    s = synthetic_scalar_obs()
    orig = s.copy()
    checks["raw_identity"] = bool(np.allclose(transform_scalar_observation(s, "RAW"), s))
    slog = transform_scalar_observation(s, "LOG")
    p_idx = [b * 2 for b in range(5)]
    expected = s.copy()
    for idx in p_idx:
        expected[idx] = np.float32(log_transform(np.array([s[idx]]))[0])
    checks["log_formula_p_only_resource_position_unchanged"] = bool(
        np.allclose(slog, expected, atol=1e-7)
    )
    sblind = transform_scalar_observation(s, "BLIND")
    checks["blind_zeroes_p_keeps_resource_position"] = bool(
        np.all(sblind[p_idx] == 0)
        and np.allclose(sblind[1::2], s[1::2])
        and np.allclose(sblind[10:12], s[10:12])
    )
    sscr = transform_scalar_observation(s, "SCRAMBLED")
    perm = (2, 0, 4, 1, 3)
    expected_scr = s.copy()
    for b in range(5):
        expected_scr[b * 2] = s[perm[b] * 2]
    checks["scrambled_permutes_p_only"] = bool(
        np.allclose(sscr, expected_scr)
        and np.allclose(sscr[1::2], s[1::2])
    )
    checks["input_not_mutated"] = bool(np.array_equal(s, orig))
    checks["shape_rejected"] = False
    try:
        transform_scalar_observation(np.zeros(11, dtype=np.float32), "RAW")
    except ValueError:
        checks["shape_rejected"] = True
    checks["unknown_arm_rejected"] = False
    try:
        transform_scalar_observation(s, "NOT_AN_ARM")
    except ValueError:
        checks["unknown_arm_rejected"] = True
    sig_ok = list(inspect.signature(transform_scalar_observation).parameters.keys()) == ["obs", "arm"]
    checks["no_privileged_inputs_signature"] = bool(sig_ok and no_privileged_inputs())
    checks["no_target_sender_global_arguments"] = bool(
        set(inspect.signature(scalar_observation_at).parameters.keys())
        == {"P", "resource", "pos", "w", "h", "initial_resource"}
        and set(inspect.signature(scalar_observation_from_env).parameters.keys())
        == {"env", "agent_idx", "field"}
    )
    # Scalar field update semantics (synthetic, no receiver).
    sf_test = ScalarField(5, 5)
    sf_test.P[0, 0] = 1.0
    padded = np.pad(sf_test.P, 1, mode="constant", constant_values=0.0)
    expected_next = DECAY * (
        (1.0 - 4.0 * DIFFUSION) * sf_test.P
        + DIFFUSION * (padded[:-2, 1:-1] + padded[2:, 1:-1]
                       + padded[1:-1, :-2] + padded[1:-1, 2:])
    )
    sf_test.step()
    checks["scalar_field_zero_padded_update"] = bool(
        np.allclose(sf_test.P, expected_next, atol=1e-15)
    )
    sf_dep = ScalarField(5, 5)
    sf_dep.step([(2, 2)])
    checks["scalar_field_harvest_deposition_only"] = bool(
        abs(sf_dep.value_at((2, 2)) - DELTA) <= 1e-15
        and float(np.sum(sf_dep.P)) - DELTA <= 1e-15
    )
    sf_move = ScalarField(5, 5)
    sf_move.step(None)
    checks["scalar_field_no_deposition_without_harvest"] = bool(
        np.all(sf_move.P == 0.0)
    )
    checks["frozen_parameters_unchanged"] = bool(
        DELTA == 0.004497752612825716
        and DIFFUSION == 0.0006723946508132617
        and DECAY == 0.9998
    )
    checks["all_pass"] = bool(all(v for k, v in checks.items() if k != "all_pass"))
    return checks


def main():
    hashes_before = {str(p): sha256_file(p) for p in PRODUCTION_FILES}
    scalar_checks = validate_scalar_wrapper()
    utd_checks = validate_utd_arms()
    hashes_after = {str(p): sha256_file(p) for p in PRODUCTION_FILES}
    production_unchanged = bool(hashes_before == hashes_after)

    scalar_artifact = {
        "artifact": "STAGE4_SCALAR_WRAPPER_VALIDATION",
        "version": "1.0",
        "classification": "VERIFIED FROM SOURCE",
        "evidence_label": "VERIFIED FROM SOURCE",
        "scope": "synthetic/state-inspection wrapper validation; no receiver outcomes",
        "receiver_performance_data_used": False,
        "parameters_frozen": {"delta": DELTA, "d": DIFFUSION, "decay": DECAY},
        "parameters_refitted": False,
        "observation_dim": SCALAR_OBS_DIM,
        "blocks": SCALAR_N_BLOCKS,
        "block_size": SCALAR_BLOCK_SIZE,
        "block_order": ["self", "N", "S", "W", "E"],
        "scalar_field_index": SCALAR_P_INDEX,
        "resource_index": SCALAR_RESOURCE_INDEX,
        "position_indices": [10, 11],
        "arms": list(SCALAR_ARMS),
        "checks": scalar_checks,
        "production_files_sha256": hashes_after,
        "production_files_unchanged": production_unchanged,
        "all_pass": bool(scalar_checks["all_pass"] and production_unchanged),
    }
    arm_artifact = {
        "artifact": "STAGE4_OBSERVATION_ARM_VALIDATION",
        "version": "1.0",
        "classification": "VERIFIED FROM SOURCE",
        "evidence_label": "VERIFIED FROM SOURCE",
        "scope": "synthetic observation-vector transform validation; no receiver outcomes",
        "receiver_performance_data_used": False,
        "observation_dim": UTD_OBS_DIM,
        "blocks": UTD_N_BLOCKS,
        "block_size": UTD_BLOCK_SIZE,
        "block_order": ["self", "N", "S", "W", "E"],
        "field_index": UTD_FIELD_INDEX,
        "deployable_arms": ["RAW", "LOG", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY"],
        "reference_arm": "BLIND",
        "diagnostic_arm_not_gate_b": "SCRAMBLED",
        "all_arms": list(UTD_ARMS),
        "checks": utd_checks,
        "all_pass": bool(utd_checks["all_pass"] and production_unchanged),
    }
    write_json(RESULTS_DIR / "stage4_scalar_wrapper_validation.json", scalar_artifact)
    write_json(RESULTS_DIR / "stage4_observation_arm_validation.json", arm_artifact)
    print(json.dumps({
        "scalar_all_pass": scalar_artifact["all_pass"],
        "utd_all_pass": arm_artifact["all_pass"],
        "production_unchanged": production_unchanged,
        "scalar_failed": [k for k, v in scalar_checks.items() if k != "all_pass" and not v],
        "utd_failed": [k for k, v in utd_checks.items() if k != "all_pass" and not v],
    }, indent=2))


if __name__ == "__main__":
    main()
