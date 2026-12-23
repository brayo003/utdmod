"""Unit tests for UTD observation arms and the matched scalar observation wrapper.

All inputs are synthetic arrays or synthetic local states.  No Stage 3
trajectory or receiver experiment is executed.
"""
from __future__ import annotations

import numpy as np
import pytest

from preflight.scalar_observation_wrapper import (
    UTD_ARMS, UTD_OBS_DIM, UTD_BLOCK_SIZE, UTD_FIELD_INDEX,
    SCALAR_ARMS, SCALAR_OBS_DIM, SCALAR_BLOCK_SIZE,
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W, NEIGHBOUR_ACTIONS,
    log_transform, transform_utd_observation, transform_scalar_observation,
    scalar_observation_at, parse_utd_observation, local_m_values,
    LocalMGradientController, no_privileged_inputs,
)


def synthetic_utd_obs():
    obs = np.zeros(32, dtype=np.float32)
    # five cells: self, N, S, W, E
    vals = [
        [0.1, 0.2, 0.3, 0.4, 0.5, 0.6],
        [0.11, 0.21, 0.31, 0.41, 0.51, 0.61],
        [0.12, 0.22, 0.32, 0.42, 0.52, 0.62],
        [0.13, 0.23, 0.33, 0.43, 0.53, 0.63],
        [0.14, 0.24, 0.34, 0.44, 0.54, 0.64],
    ]
    obs[:30] = np.array(vals, dtype=np.float32).reshape(-1)
    obs[30:32] = [0.25, 0.75]
    return obs


def synthetic_scalar_obs():
    obs = np.zeros(12, dtype=np.float32)
    vals = [[0.5, 0.1], [0.4, 0.2], [0.3, 0.3], [0.2, 0.4], [0.1, 0.5]]
    obs[:10] = np.array(vals, dtype=np.float32).reshape(-1)
    obs[10:12] = [0.25, 0.75]
    return obs


def test_all_utd_arms_registered_including_scrambled():
    assert UTD_ARMS == ("RAW", "LOG", "BLIND", "M_ONLY", "B_ONLY",
                        "A_ONLY", "D_ONLY", "SCRAMBLED")


def test_utd_arm_shapes_dtypes_and_determinism():
    obs = synthetic_utd_obs()
    original = obs.copy()
    for arm in UTD_ARMS:
        out = transform_utd_observation(obs, arm)
        assert out.shape == (UTD_OBS_DIM,)
        assert out.dtype == np.float32
        assert np.all(np.isfinite(out))
        again = transform_utd_observation(obs, arm)
        assert np.array_equal(out, again)
    assert np.array_equal(obs, original)  # never mutates production obs
    with pytest.raises(ValueError):
        transform_utd_observation(obs, "UNKNOWN")
    with pytest.raises(ValueError):
        transform_utd_observation(np.zeros(31, dtype=np.float32), "RAW")


def test_utd_raw_identity_and_log_transform():
    obs = synthetic_utd_obs()
    raw = transform_utd_observation(obs, "RAW")
    assert np.array_equal(raw, obs)
    log = transform_utd_observation(obs, "LOG")
    # first five entries of each block transformed; resource and position unchanged
    for b in range(5):
        s = b * 6
        expected = log_transform(obs[s:s + 5]).astype(np.float32)
        assert np.allclose(log[s:s + 5], expected)
        assert log[s + 5] == obs[s + 5]
    assert np.array_equal(log[30:32], obs[30:32])
    assert log_transform(np.array([0.0]))[0] == 0.0
    assert log_transform(np.array([-1.0]))[0] == -log_transform(np.array([1.0]))[0]


def test_utd_blind_and_single_channel_arms():
    obs = synthetic_utd_obs()
    blind = transform_utd_observation(obs, "BLIND")
    for b in range(5):
        s = b * 6
        assert np.all(blind[s:s + 5] == 0.0)
        assert blind[s + 5] == obs[s + 5]
    assert np.array_equal(blind[30:32], obs[30:32])
    for arm, field in (("M_ONLY", "M"), ("B_ONLY", "B"),
                       ("A_ONLY", "A"), ("D_ONLY", "D")):
        out = transform_utd_observation(obs, arm)
        keep = UTD_FIELD_INDEX[field]
        for b in range(5):
            s = b * 6
            for j in range(5):
                if j == keep:
                    assert out[s + j] == obs[s + j]
                else:
                    assert out[s + j] == 0.0
            assert out[s + 5] == obs[s + 5]
        assert np.array_equal(out[30:32], obs[30:32])


def test_utd_scrambled_permutes_only_m_channel():
    obs = synthetic_utd_obs()
    out = transform_utd_observation(obs, "SCRAMBLED")
    # permutation (2,0,4,1,3): output block b gets M from input block perm[b]
    perm = (2, 0, 4, 1, 3)
    for b in range(5):
        s = b * 6
        src = perm[b]
        assert out[s + 1] == obs[src * 6 + 1]
        # other channels and position are preserved unchanged; only M is permuted
        assert out[s + 0] == obs[s + 0] and out[s + 2] == obs[s + 2]
        assert out[s + 3] == obs[s + 3] and out[s + 4] == obs[s + 4]
        assert out[s + 5] == obs[s + 5]
    assert np.array_equal(out[30:32], obs[30:32])
    # permuted M multiset equals original M multiset
    assert sorted(out[1:30:6].tolist()) == sorted(obs[1:30:6].tolist())


def test_utd_parse_and_local_m_values():
    obs = synthetic_utd_obs()
    blocks, pos = parse_utd_observation(obs)
    assert blocks.shape == (5, 6) and pos.shape == (2,)
    assert np.array_equal(blocks[0], obs[:6])
    assert np.array_equal(pos, obs[30:32])
    m = local_m_values(obs)
    assert np.allclose(m, [0.2, 0.21, 0.22, 0.23, 0.24])


def test_scalar_arms_shapes_dtypes_determinism_and_no_mutation():
    obs = synthetic_scalar_obs()
    original = obs.copy()
    assert SCALAR_OBS_DIM == 12 and SCALAR_BLOCK_SIZE == 2
    assert SCALAR_ARMS == ("RAW", "LOG", "BLIND", "SCRAMBLED")
    for arm in SCALAR_ARMS:
        out = transform_scalar_observation(obs, arm)
        assert out.shape == (12,) and out.dtype == np.float32
        assert np.array_equal(out, transform_scalar_observation(obs, arm))
    assert np.array_equal(obs, original)
    with pytest.raises(ValueError):
        transform_scalar_observation(obs, "M_ONLY")
    with pytest.raises(ValueError):
        transform_scalar_observation(np.zeros(32, dtype=np.float32), "RAW")


def test_scalar_arm_channel_selection_scaling_and_geometry():
    obs = synthetic_scalar_obs()
    raw = transform_scalar_observation(obs, "RAW")
    assert np.array_equal(raw, obs)
    log = transform_scalar_observation(obs, "LOG")
    for b in range(5):
        idx = b * 2
        assert log[idx] == pytest.approx(np.float32(log_transform(obs[idx:idx + 1])[0]))
        assert log[idx + 1] == obs[idx + 1]  # resource unchanged
    assert np.array_equal(log[10:12], obs[10:12])
    blind = transform_scalar_observation(obs, "BLIND")
    for b in range(5):
        assert blind[b * 2] == 0.0
        assert blind[b * 2 + 1] == obs[b * 2 + 1]
    assert np.array_equal(blind[10:12], obs[10:12])
    scr = transform_scalar_observation(obs, "SCRAMBLED")
    perm = (2, 0, 4, 1, 3)
    for b in range(5):
        assert scr[b * 2] == obs[perm[b] * 2]
        assert scr[b * 2 + 1] == obs[b * 2 + 1]
    assert np.array_equal(scr[10:12], obs[10:12])


def test_scalar_observation_local_geometry_and_boundary_zeros():
    P = np.arange(32 * 32, dtype=np.float64).reshape(32, 32) / 1000.0
    res = np.full((32, 32), 100.0)
    res[5, 5] = 50.0
    obs = scalar_observation_at(P, res, (5, 5), 32, 32, 100.0)
    assert obs.shape == (12,) and obs.dtype == np.float32
    blocks = obs[:10].reshape(5, 2)
    # order: self, N, S, W, E
    expected_cells = [(5, 5), (5, 4), (5, 6), (4, 5), (6, 5)]
    for b, (x, y) in enumerate(expected_cells):
        assert blocks[b, 0] == pytest.approx(P[y, x], abs=1e-5)
        assert blocks[b, 1] == pytest.approx(res[y, x] / 100.0, abs=1e-6)
    assert np.allclose(obs[10:12], [5 / 31, 5 / 31])
    # boundary: N and W out of bounds at (0,0) are zero
    corner = scalar_observation_at(P, res, (0, 0), 32, 32, 100.0)
    cb = corner[:10].reshape(5, 2)
    assert np.all(cb[1] == 0.0)  # N
    assert np.all(cb[3] == 0.0)  # W
    assert np.allclose(cb[0], [P[0, 0], res[0, 0] / 100.0])
    assert np.allclose(cb[2], [P[1, 0], res[1, 0] / 100.0])  # S
    assert np.allclose(cb[4], [P[0, 1], res[0, 1] / 100.0])  # E
    assert np.allclose(corner[10:12], [0.0, 0.0])
    with pytest.raises(ValueError):
        scalar_observation_at(P, res, (32, 0), 32, 32)


def test_scalar_observation_no_target_sender_or_global_leakage():
    P = np.zeros((32, 32))
    res = np.full((32, 32), 100.0)
    base = scalar_observation_at(P, res, (5, 5), 32, 32, 100.0)
    # mutating any cell outside self + four neighbours cannot affect the obs
    for (x, y) in [(0, 0), (31, 31), (16, 16), (5, 7), (7, 5), (4, 4)]:
        P2 = P.copy()
        r2 = res.copy()
        P2[y, x] = 123.0
        r2[y, x] = 0.0
        obs2 = scalar_observation_at(P2, r2, (5, 5), 32, 32, 100.0)
        assert np.array_equal(base, obs2), f"leakage from {(x, y)}"
    # observation dimension has no room for global/target/sender fields
    assert base.shape == (12,)


def test_no_privileged_signatures_and_action_compatibility():
    assert no_privileged_inputs() is True
    assert (HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W) == (0, 1, 2, 3, 4, 5)
    assert NEIGHBOUR_ACTIONS == (MOVE_N, MOVE_S, MOVE_W, MOVE_E)


def test_local_m_gradient_controller_operates_only_from_observation():
    def obs_from_m(m_values, resource=0.5):
        obs = np.zeros(32, dtype=np.float32)
        for b, m in enumerate(m_values):  # self, N, S, W, E
            obs[b * 6 + 1] = m
            obs[b * 6 + 5] = resource
        return obs

    # no trace -> HARVEST in place
    c = LocalMGradientController()
    assert c.act(obs_from_m([0.0, 0.0, 0.0, 0.0, 0.0])) == HARVEST
    # strongest neighbour E -> MOVE_E (index 4 in block order -> NEIGHBOUR_ACTIONS[3])
    c = LocalMGradientController()
    assert c.act(obs_from_m([0.01, 0.0, 0.0, 0.0, 0.5])) == MOVE_E
    # strongest N -> MOVE_N
    c = LocalMGradientController()
    assert c.act(obs_from_m([0.01, 0.5, 0.0, 0.0, 0.0])) == MOVE_N
    # strongest S -> MOVE_S
    c = LocalMGradientController()
    assert c.act(obs_from_m([0.01, 0.0, 0.5, 0.0, 0.0])) == MOVE_S
    # strongest W -> MOVE_W
    c = LocalMGradientController()
    assert c.act(obs_from_m([0.01, 0.0, 0.0, 0.5, 0.0])) == MOVE_W
    # local maximum -> REST and latch
    c = LocalMGradientController()
    assert c.act(obs_from_m([0.6, 0.1, 0.1, 0.1, 0.1])) == REST
    assert c.latched is True
    assert c.act(obs_from_m([0.01, 0.9, 0.0, 0.0, 0.0])) == REST
    c.reset()
    assert c.latched is False
    assert c.act(obs_from_m([0.01, 0.9, 0.0, 0.0, 0.0])) == MOVE_N
    # deterministic
    c1 = LocalMGradientController()
    c2 = LocalMGradientController()
    obs = obs_from_m([0.02, 0.03, 0.01, 0.05, 0.04])
    assert c1.act(obs) == c2.act(obs)


def test_deployable_policy_only_requires_12dim_scalar_observation_shape():
    # The scalar wrapper emits the same local geometry as UTD's five-cell block;
    # a deployable controller can be written purely against 12-dim observations.
    P = np.zeros((32, 32))
    res = np.full((32, 32), 100.0)
    obs = scalar_observation_at(P, res, (0, 0), 32, 32, 100.0)
    for arm in SCALAR_ARMS:
        out = transform_scalar_observation(obs, arm)
        assert out.shape == (SCALAR_OBS_DIM,)
        assert out.dtype == np.float32
        assert np.all(np.isfinite(out))
