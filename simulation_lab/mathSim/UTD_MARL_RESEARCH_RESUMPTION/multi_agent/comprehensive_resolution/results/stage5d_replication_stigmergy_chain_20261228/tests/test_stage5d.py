"""Pure tests for the Stage 5D design. They do not start the backend."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from stage5d_core import (  # noqa: E402
    DIR_NAMES, OFFSETS, TRAINING_SEEDS, apply_condition, build_layouts,
    event_weight, paired_signflip_greater, seed_means,
)


def test_layouts_are_balanced_and_disjoint():
    layouts = build_layouts()
    train = [item for item in layouts if item["split"] == "train"]
    test = [item for item in layouts if item["split"] == "test"]
    assert len(train) == 12 and len(test) == 12
    assert {tuple(item["entry"]) for item in train}.isdisjoint({tuple(item["entry"]) for item in test})
    for rows in (train, test):
        counts = {name: 0 for name in DIR_NAMES}
        perms = []
        for item in rows:
            counts[item["true_dir"]] += 1
            true = item["true_cell"]
            entry = item["entry"]
            dx, dy = OFFSETS[item["true_dir"]]
            assert [entry[0] + dx, entry[1] + dy] == true
            fx, fy = item["flank"]
            ox, oy = OFFSETS[item["flank_dir"]]
            assert [fx + ox, fy + oy] == true
            assert item["flank"] != item["entry"]
            assert item["flank"] != true
            for cell in (true, item["false_cell"], item["flank"], entry):
                assert 0 <= cell[0] < 32 and 0 <= cell[1] < 32
            perms.append(tuple(item["perm"]))
        assert counts == {name: 3 for name in DIR_NAMES}
        assert len(set(perms)) > 1


def test_condition_channels():
    obs = np.arange(32, dtype=np.float64)
    perm = np.array([1, 0, 2, 3, 4])
    trail = np.array([0.2, 0.0, 0.0, 0.4, 0.0])
    zeroed = apply_condition(obs, "A", None, None)
    assert np.allclose(zeroed[:30].reshape(5, 6)[:, :5], 0.0)
    assert np.allclose(apply_condition(obs, "C", None, None), zeroed)
    scrambled = apply_condition(obs, "D", perm, None)
    original = obs[:30].reshape(5, 6)[:, :5]
    assert np.allclose(scrambled[:30].reshape(5, 6)[:, :5], original[perm])
    placed = apply_condition(obs, "F", None, trail)
    assert np.allclose(placed[:30].reshape(5, 6)[:, 1], trail)
    assert np.allclose(placed[:30].reshape(5, 6)[:, 0], 0.0)
    untouched = apply_condition(obs, "B", None, None)
    assert np.allclose(untouched, obs)


def test_event_weight_ignores_substrate():
    assert event_weight(0.04, 0.1) == 0.0
    assert event_weight(0.1, 0.1) == 1.0
    assert abs(event_weight(0.05, 0.1) - 0.5) < 1e-12


def test_signflip_and_seed_unit():
    assert paired_signflip_greater([1.0, 1.0, 1.0]) == 1 / 8
    rows = []
    for seed in TRAINING_SEEDS:
        for layout in ("p", "q"):
            rows.append({"seed": seed, "condition": "B", "split": "test", "return": 2.0, "layout_id": layout})
            rows.append({"seed": seed, "condition": "A", "split": "test", "return": 1.0, "layout_id": layout})
            rows.append({"seed": seed, "condition": "B", "split": "train", "return": 99.0, "layout_id": layout})
    means = seed_means(rows, "B", TRAINING_SEEDS)
    assert means == [2.0] * 8
    assert len(means) == len(TRAINING_SEEDS)


if __name__ == "__main__":
    test_layouts_are_balanced_and_disjoint()
    test_condition_channels()
    test_event_weight_ignores_substrate()
    test_signflip_and_seed_unit()
    print("ok")
