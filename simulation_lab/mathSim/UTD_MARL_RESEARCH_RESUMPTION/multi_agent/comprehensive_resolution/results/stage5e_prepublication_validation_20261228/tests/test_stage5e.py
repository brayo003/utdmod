"""Pure tests for the Stage 5E design. They do not start the backend."""
import sys
from pathlib import Path

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
STAGE5D = SCRIPTS.parents[1] / "stage5d_replication_stigmergy_chain_20261228" / "scripts"
sys.path.insert(0, str(STAGE5D))
sys.path.insert(0, str(SCRIPTS))

from stage5d_core import TwoHeadPolicy, apply_condition  # noqa: E402
from stage5e_core import (  # noqa: E402
    BONFERRONI_ALPHA, DECODER_CHANCE, DIR_NAMES, DWELL, PRACTICAL_MARGIN, RATE_MARGIN,
    TRAINING_SEEDS, build_d2_specs, build_specs, decoder_accuracy, harvest_order,
    mechanism_flags, protocol_dict, ridge_predict, scramble_perm, trace_metrics,
)


def test_specs_are_balanced_and_disjoint():
    train = build_specs("train")
    test = build_specs("test")
    assert len(train) == 64 and len(test) == 64
    assert {item["layout_id"] for item in train}.isdisjoint({item["layout_id"] for item in test})
    assert {tuple(item["entry"]) for item in train}.isdisjoint(
        {tuple(item["entry"]) for item in test}
    )
    for rows in (train, test):
        targets = {name: 0 for name in DIR_NAMES}
        slots = {i: 0 for i in range(4)}
        for item in rows:
            targets[item["target"]] += 1
            slots[item["slot"]] += 1
            assert item["order"][item["slot"]] == item["target"]
            assert item["order"] == harvest_order(item["target"], item["slot"])
            assert tuple(item["perm"]) == tuple(scramble_perm(item["entry"], item["slot"]))
        assert targets == {name: 16 for name in DIR_NAMES}
        assert slots == {i: 16 for i in range(4)}
    same_entry = [item for item in train if item["slot"] == 1 and item["entry"] == train[0]["entry"]]
    assert len({tuple(item["perm"]) for item in same_entry}) == 1
    assert len({item["target"] for item in same_entry}) == 4


def test_d2_pairs_are_opposites():
    specs = build_d2_specs("train") + build_d2_specs("test")
    assert len(specs) == 32
    for item in specs:
        assert item["order"] == [item["target"], item["distractor"]]
        assert item["target"] != item["distractor"]


def test_mechanism_flags_are_independent():
    before = trace_metrics(
        {name: {"activation": 0.2, "memory": 0.05} for name in DIR_NAMES}
        | {"N": {"activation": 0.001, "memory": 0.8}},
        "N",
    )
    decayed = trace_metrics(
        {name: {"activation": 0.2, "memory": 0.05} for name in DIR_NAMES}
        | {"N": {"activation": 0.001, "memory": 0.6}},
        "N",
    )
    flags = mechanism_flags(before, decayed)
    assert flags == {"decay": True, "interference": False, "overwrite": False}
    overwritten = trace_metrics(
        {name: {"activation": 0.001, "memory": 0.4} for name in DIR_NAMES},
        "N",
    )
    flags = mechanism_flags(before, overwritten)
    assert flags["overwrite"] is True
    assert flags["decay"] is False


def test_decoder_chance_and_separable():
    labels = ["N", "S", "E", "W"]
    constant = np.ones((4, 3))
    pred = ridge_predict(constant, labels, constant)
    assert pred == ["E", "E", "E", "E"]
    assert abs(decoder_accuracy(constant, labels, constant, labels) - DECODER_CHANCE) < 1e-12
    eye = np.eye(4)
    assert decoder_accuracy(eye, labels, eye, labels) == 1.0


def test_protocol_matches_inherited_constants():
    protocol = protocol_dict()
    assert protocol["dwell"] == DWELL == 400
    assert protocol["practical_margin_return"] == PRACTICAL_MARGIN == 0.5
    assert protocol["rate_margin"] == RATE_MARGIN == 0.25
    assert abs(protocol["bonferroni_alpha"] - BONFERRONI_ALPHA) < 1e-15
    assert protocol["bonferroni_alpha"] == 0.0125
    assert protocol["training_seeds"] == list(TRAINING_SEEDS)
    assert protocol["learned_depositor"] is False
    assert protocol["utd_equations_modified"] is False
    assert protocol["gate_c_redefined"] is False


def test_ordinary_and_ablation_zero_the_same_fields():
    obs = np.arange(32, dtype=np.float64)
    assert np.allclose(apply_condition(obs, "A", None, None), apply_condition(obs, "C", None, None))


def test_policy_update_changes_weights_on_a_later_return():
    policy = TwoHeadPolicy(seed=3)
    before = policy.Wd.copy()
    obs = np.ones(32)
    pd = np.full(4, 0.25)
    pe = np.array([0.5, 0.5])
    policy.update(obs, obs, 0, 1, pd, pe, 1.0)
    assert np.allclose(policy.Wd, before)
    policy.update(obs, obs, 0, 1, pd, pe, 3.0)
    assert not np.allclose(policy.Wd, before)


if __name__ == "__main__":
    test_specs_are_balanced_and_disjoint()
    test_d2_pairs_are_opposites()
    test_mechanism_flags_are_independent()
    test_decoder_chance_and_separable()
    test_protocol_matches_inherited_constants()
    test_ordinary_and_ablation_zero_the_same_fields()
    test_policy_update_changes_weights_on_a_later_return()
    print("ok")
