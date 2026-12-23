"""Deterministic unit tests for the frozen scalar field and sender-only preflight.

These tests use synthetic arrays and a short sender-only production trace only;
no receiver actions, receiver rewards, or Stage 3 configurations are executed.
"""
from __future__ import annotations

import numpy as np
import pytest

from preflight.scalar_field import (
    DELTA, DIFFUSION, DECAY, ScalarField,
    _time_series_metrics, _profile_metrics,
    sender_only_persistence_preflight,
)


def test_frozen_parameters_exact_and_not_changed():
    assert DELTA == 0.004497752612825716
    assert DIFFUSION == 0.0006723946508132617
    assert DECAY == 0.9998
    sf = ScalarField()
    assert sf.delta == DELTA and sf.d == DIFFUSION and sf.decay == DECAY
    assert sf.P.shape == (32, 32)
    assert sf.P.dtype == np.float64


def test_initialization_and_reset_zero_field():
    sf = ScalarField(4, 5)
    assert np.array_equal(sf.P, np.zeros((4, 5)))
    sf.P[2, 3] = 7.0
    out = sf.reset()
    assert np.array_equal(out, np.zeros((4, 5)))
    assert np.array_equal(sf.P, np.zeros((4, 5)))
    assert out is not sf.P  # reset returns a copy


def test_harvest_only_unconditional_deposition():
    sf = ScalarField(5, 5)
    # no harvest -> no deposition
    sf.step(None)
    assert sf.P.max() == 0.0
    sf.step([])
    assert sf.P.max() == 0.0
    # HARVEST deposits delta even if yield would be zero (unconditional)
    sf.step([(2, 3)])
    assert sf.value_at((2, 3)) == pytest.approx(DELTA)
    # movement/REST simply pass no positions and deposit nothing new
    sf2 = ScalarField(5, 5)
    sf2.step([(1, 1)])
    assert sf2.value_at((1, 1)) == pytest.approx(DELTA)
    sf2.step(None)
    assert sf2.P.max() < DELTA  # only decayed/diffused, no new deposit
    # multiple harvest positions in one step
    sf3 = ScalarField(5, 5)
    sf3.step([(0, 0), (4, 4)])
    assert sf3.value_at((0, 0)) == pytest.approx(DELTA)
    assert sf3.value_at((4, 4)) == pytest.approx(DELTA)


def test_invalid_parameters_and_positions_rejected():
    with pytest.raises(ValueError):
        ScalarField(0, 5)
    with pytest.raises(ValueError):
        ScalarField(5, 5, d=0.3)
    with pytest.raises(ValueError):
        ScalarField(5, 5, decay=1.1)
    with pytest.raises(ValueError):
        ScalarField(5, 5, delta=-1.0)
    sf = ScalarField(5, 5)
    with pytest.raises(ValueError):
        sf.step([(5, 0)])


def test_four_neighbour_diffusion_exact_stencil_and_decay():
    sf = ScalarField(5, 5)
    sf.P[2, 2] = 1.0
    sf.step(None)
    expected_center = DECAY * (1.0 - 4.0 * DIFFUSION) * 1.0
    expected_neighbour = DECAY * DIFFUSION * 1.0
    assert sf.P[2, 2] == pytest.approx(expected_center)
    for x, y in ((2, 1), (2, 3), (1, 2), (3, 2)):
        assert sf.P[y, x] == pytest.approx(expected_neighbour)
    # diagonal and two-away cells remain zero (no 8-neighbour / jump diffusion)
    assert sf.P[1, 1] == 0.0
    assert sf.P[2, 4] == 0.0
    # total mass after one step = decay * mass (no deposition)
    assert sf.P.sum() == pytest.approx(DECAY)


def test_zero_padded_boundary_no_wraparound():
    sf = ScalarField(4, 4)
    sf.P[0, 0] = 1.0
    sf.step(None)
    assert sf.P[0, 0] == pytest.approx(DECAY * (1.0 - 4.0 * DIFFUSION))
    assert sf.P[1, 0] == pytest.approx(DECAY * DIFFUSION)
    assert sf.P[0, 1] == pytest.approx(DECAY * DIFFUSION)
    # opposite boundaries must receive nothing (no torus wrap)
    assert sf.P[3, 0] == 0.0
    assert sf.P[0, 3] == 0.0
    assert sf.P[3, 3] == 0.0


def test_decay_and_diffusion_over_multiple_steps_numerical_stability():
    sf = ScalarField(9, 9)
    sf.P[4, 4] = 1.0
    for _ in range(500):
        sf.step(None)
        assert np.all(np.isfinite(sf.P))
        assert sf.P.min() >= 0.0
        assert sf.P.max() <= 1.0
    # Zero-padded diffusion leaks mass at boundaries, so total mass is
    # non-increasing and bounded above by pure decay; all values stay finite.
    assert 0.0 < sf.P.sum() <= DECAY ** 500 + 1e-12
    assert sf.P.sum() < DECAY ** 500  # some mass reached and leaked at boundary


def test_deterministic_reproducibility():
    a = ScalarField(8, 8)
    b = ScalarField(8, 8)
    positions = [(1, 1), (2, 2), (6, 6)]
    for t in range(20):
        p = [positions[t % len(positions)]] if t % 3 == 0 else None
        a.step(p)
        b.step(p)
    assert np.array_equal(a.P, b.P)
    c = a.copy()
    assert np.array_equal(c.P, a.P)
    c.step([(0, 0)])
    assert not np.array_equal(c.P, a.P)  # copy is independent


def test_spatial_profile_metrics_and_radial_means():
    M = np.zeros((11, 11))
    P = np.zeros((11, 11))
    target = (5, 5)
    for y in range(11):
        for x in range(11):
            r = abs(x - 5) + abs(y - 5)
            M[y, x] = 1.0 / (1.0 + r)
            P[y, x] = 1.0 / (1.0 + r)
    met = _profile_metrics(M, P, target, radius=3)
    assert met["rmse"] == 0.0
    assert met["r2"] == 1.0
    assert met["max_abs_residual"] == 0.0
    assert met["pearson_r"] == pytest.approx(1.0)
    assert met["n_cells"] == 25  # diamond radius 3 = 1+4+8+12
    assert set(met["radial_means"].keys()) == {str(r) for r in range(4)}
    assert met["radial_means"]["0"]["n"] == 1
    assert met["radial_means"]["1"]["n"] == 4
    assert met["radial_means"]["2"]["n"] == 8
    assert met["radial_means"]["3"]["n"] == 12
    # radial means decrease away from target
    vals = [met["radial_means"][str(r)]["M_mean"] for r in range(4)]
    assert all(vals[i] > vals[i + 1] for i in range(3))


def test_time_series_metrics_identity_and_residuals():
    m = np.array([1.0, 2.0, 3.0])
    p = np.array([1.0, 2.0, 3.0])
    ident = _time_series_metrics(m, p)
    assert ident["rmse"] == 0.0 and ident["r2"] == 1.0
    assert ident["max_abs_residual"] == 0.0
    shifted = _time_series_metrics(m, p + 1.0)
    assert shifted["rmse"] == pytest.approx(1.0)
    assert shifted["max_abs_residual"] == pytest.approx(1.0)
    assert shifted["r2"] < 0.0


def test_sender_only_preflight_short_trace_no_receiver_data():
    res = sender_only_persistence_preflight(D=5, leave=2, horizon=10)
    assert res["classification"] == "INDEPENDENT REPRODUCTION"
    assert res["receiver_performance_data_used"] is False
    assert res["parameters_refitted"] is False
    assert res["parameters_frozen"] == {
        "delta": DELTA, "d": DIFFUSION, "decay": DECAY}
    assert "receiver" not in res["scope"].lower() or "no receiver" in res["scope"].lower()
    ts = res["target_time_series"]
    n = 5 + 2 + 10
    assert len(ts["step_1based"]) == n
    assert ts["step_1based"][0] == 1 and ts["step_1based"][-1] == n
    assert len(ts["utd_M"]) == n and len(ts["scalar_P"]) == n
    assert res["boundary_behavior"]["zero_padded_no_wrap"] is True
    assert res["boundary_behavior"]["final_state_reference_update_max_abs_error"] < 1e-15
    assert res["mismatch_disclosure"]["parameters_changed"] is False
