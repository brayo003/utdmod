"""Pure checks for observation channels and the sign-flip helper."""
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import stage5c_experiment as exp


def test_ablation_zeros_substrate_and_keeps_resource_and_position():
    obs = np.arange(32, dtype=np.float64)
    out = exp.apply_condition(obs, "A", None, None)
    blocks = out[:30].reshape(5, 6)
    assert np.all(blocks[:, :5] == 0.0)
    assert np.allclose(blocks[:, 5], obs[:30].reshape(5, 6)[:, 5])
    assert np.allclose(out[30:], obs[30:])
    out_c = exp.apply_condition(obs, "C", None, None)
    assert np.allclose(out, out_c)


def test_scramble_preserves_substrate_multiset_and_resource():
    rng = np.random.RandomState(0)
    obs = rng.normal(size=32)
    perm = np.array([2, 0, 4, 1, 3])
    out = exp.apply_condition(obs, "D", perm, None)
    src = obs[:30].reshape(5, 6)
    dst = out[:30].reshape(5, 6)
    assert np.allclose(dst[:, :5], src[perm, :5])
    assert np.allclose(dst[:, 5], src[:, 5])
    assert np.allclose(sorted(dst[:, 0].tolist()), sorted(src[:, 0].tolist()))


def test_stigmergy_writes_only_the_memory_slot():
    obs = np.ones(32)
    pher = np.array([0.1, 0.2, 0.3, 0.4, 0.5])
    out = exp.apply_condition(obs, "E", None, pher)
    blocks = out[:30].reshape(5, 6)
    assert np.allclose(blocks[:, 1], pher)
    assert np.all(blocks[:, 0] == 0.0)
    assert np.all(blocks[:, 2:5] == 0.0)
    assert np.all(blocks[:, 5] == 1.0)


def test_signflip_detects_a_consistent_positive_difference():
    p = exp.paired_signflip_greater([1.0, 1.0, 1.0, 1.0])
    assert p == 1 / 16
    assert exp.paired_signflip_greater([1.0, -1.0]) == 0.75


def test_scalar_field_deposits_on_harvest_and_diffuses():
    field = exp.ScalarField(8, 8)
    field.step([(3, 3)])
    assert field.P[3, 3] == exp.P_DELTA
    field.step([])
    assert field.P[3, 3] < exp.P_DELTA
    assert field.P[3, 4] > 0.0
