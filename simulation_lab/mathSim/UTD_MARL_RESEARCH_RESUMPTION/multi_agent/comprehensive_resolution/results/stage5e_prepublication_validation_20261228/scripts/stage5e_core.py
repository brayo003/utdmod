"""Stage 5E pre-publication design. No environment import.

The statistical unit is one training seed. Layouts are nested inside a seed.
Stage 5D constants that this design inherits are imported, not rewritten.
Gate C is not redefined. UTD coefficients are not set here.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

EXPERIMENT_DIR = Path(__file__).resolve().parent.parent
STAGE5D_SCRIPTS = EXPERIMENT_DIR.parent / "stage5d_replication_stigmergy_chain_20261228" / "scripts"
if str(STAGE5D_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(STAGE5D_SCRIPTS))

from stage5d_core import (  # noqa: E402
    BONFERRONI_ALPHA, CHAIN_ALPHA, CONDITIONS, DIR_NAMES, EPOCHS, EXPLOIT_STEPS,
    FAMILY_ALPHA, OFFSETS, OPPOSITE, PRACTICAL_MARGIN, WAIT_CAP, DWELL,
    apply_condition, cohens_dz, compare_paired, event_weight, paired_signflip_greater,
)

# New training seeds so these runs cannot be mistaken for Stage 5D checkpoints.
TRAINING_SEEDS = (2000, 2100, 2200, 2300, 2400, 2500, 2600, 2700)

# Radius 1: the candidate cell is inside the receiver's orthogonal window.
# Stage 5D kept a suppressed neighbour of an impulse cell below the
# eligibility threshold. Smoke must confirm that still holds when three
# neighbours are suppressed. Do not raise DWELL or move the cells after
# seeing campaign returns.
RADIUS = 1
MOVE_REPEAT = 1
INVALID_STOP_FRACTION = 0.25
DECODER_CHANCE = 0.25
DECODER_TOLERANCE = 0.10
RATE_MARGIN = 0.25
C2_ALPHA = 0.05
D3_ALPHA = 0.025  # two pre-registered D3 contrasts
D2_ALPHA = 0.05

TRAIN_ENTRIES = ((6, 7), (8, 22), (11, 5), (13, 25))
TEST_ENTRIES = ((7, 19), (10, 8), (12, 23), (14, 6))
GRID = 32
DISTANT_CELL = (28, 28)
BLOCK_OF_DIR = {"N": 1, "S": 2, "W": 3, "E": 4}  # observation block order

# Full-run chain lengths. Smoke uses the short counterparts and must not
# be quoted as the confirmatory measurement.
DECAY_STEPS = (200, 600)
REMOVAL_STEPS = 40
DISTANT_STEPS = 80
COMPETE_DWELL = DWELL


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(obj, handle, indent=2, sort_keys=True, default=_json_default)
        handle.write("\n")


def _json_default(value: Any):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(type(value))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 16), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cell_at(entry: Sequence[int], direction: str, radius: int = RADIUS) -> Tuple[int, int]:
    dx, dy = OFFSETS[direction]
    return int(entry[0]) + dx * radius, int(entry[1]) + dy * radius


def harvest_order(target: str, slot: int) -> List[str]:
    """Place the impulse target at `slot`. Other cells keep compass order.

    Slot is the harvest-time index. It is balanced against target so the
    last-harvested cell, which carries the stronger pheromone, is not the target
    more often than chance.
    """
    if target not in DIR_NAMES:
        raise ValueError(target)
    if slot not in (0, 1, 2, 3):
        raise ValueError(slot)
    others = [name for name in ("N", "E", "S", "W") if name != target]
    order = list(others)
    order.insert(slot, target)
    if len(order) != 4 or len(set(order)) != 4:
        raise RuntimeError(order)
    return order


def scramble_perm(entry: Sequence[int], slot: int) -> List[int]:
    """Layout permutation. Depends on entry and harvest slot, never on target."""
    rng = np.random.RandomState(10007 + int(entry[0]) * 100 + int(entry[1]) * 7 + int(slot) * 13)
    return rng.permutation(5).astype(int).tolist()


def _chebyshev(a: Sequence[int], b: Sequence[int]) -> int:
    return max(abs(int(a[0]) - int(b[0])), abs(int(a[1]) - int(b[1])))


def build_specs(split: str) -> List[Dict[str, Any]]:
    """Four entries x four targets x four harvest slots. Entries are disjoint."""
    entries = TRAIN_ENTRIES if split == "train" else TEST_ENTRIES
    if split not in ("train", "test"):
        raise ValueError(split)
    specs = []
    for ei, entry in enumerate(entries):
        cells = {name: list(cell_at(entry, name)) for name in DIR_NAMES}
        for cell in cells.values():
            if not (0 <= cell[0] < GRID and 0 <= cell[1] < GRID):
                raise RuntimeError(f"{split} entry {entry} leaves the grid")
        pair_cells = list(cells.values())
        for i in range(len(pair_cells)):
            for j in range(i + 1, len(pair_cells)):
                if _chebyshev(pair_cells[i], pair_cells[j]) < 1:
                    raise RuntimeError("candidate cells coincide")
        for ti, target in enumerate(DIR_NAMES):
            for slot in range(4):
                order = harvest_order(target, slot)
                specs.append({
                    "layout_id": f"{split}_e{ei}_{target}_s{slot}",
                    "split": split,
                    "entry": [int(entry[0]), int(entry[1])],
                    "target": target,
                    "true_dir": target,
                    "true_dir_index": DIR_NAMES.index(target),
                    "slot": slot,
                    "order": order,
                    "cells": cells,
                    "true_cell": cells[target],
                    "false_cell": cells[order[(slot + 1) % 4]],
                    "perm": scramble_perm(entry, slot),
                    "family": "A",
                })
    _assert_specs(specs, split)
    return specs


def _assert_specs(specs: Sequence[Dict[str, Any]], split: str) -> None:
    if len(specs) != 64:
        raise RuntimeError(f"{split} expected 64 specs, got {len(specs)}")
    entries = {tuple(item["entry"]) for item in specs}
    if len(entries) != 4:
        raise RuntimeError("entry count")
    for entry in entries:
        rows = [item for item in specs if tuple(item["entry"]) == entry]
        if len(rows) != 16:
            raise RuntimeError("entry is missing a target/slot pair")
        perms = {}
        for item in rows:
            perms.setdefault(item["slot"], set()).add(tuple(item["perm"]))
        for slot, group in perms.items():
            if len(group) != 1:
                raise RuntimeError("scramble perm depends on target")
    targets = {name: 0 for name in DIR_NAMES}
    slots = {i: 0 for i in range(4)}
    for item in specs:
        targets[item["target"]] += 1
        slots[item["slot"]] += 1
        if item["order"][item["slot"]] != item["target"]:
            raise RuntimeError("target is not in its harvest slot")
    if any(v != 16 for v in targets.values()) or any(v != 16 for v in slots.values()):
        raise RuntimeError(f"balance {targets} {slots}")


def build_d2_specs(split: str) -> List[Dict[str, Any]]:
    """Opposite-cell competition. The relevant cell is harvested first."""
    entries = TRAIN_ENTRIES if split == "train" else TEST_ENTRIES
    axes = (("N", "S"), ("E", "W"))
    specs = []
    for ei, entry in enumerate(entries):
        for axis_i, axis in enumerate(axes):
            for relevant in axis:
                distractor = OPPOSITE[relevant]
                cells = {name: list(cell_at(entry, name)) for name in DIR_NAMES}
                specs.append({
                    "layout_id": f"d2_{split}_e{ei}_{relevant}{distractor}",
                    "split": split,
                    "entry": [int(entry[0]), int(entry[1])],
                    "target": relevant,
                    "true_dir": relevant,
                    "true_dir_index": DIR_NAMES.index(relevant),
                    "distractor": distractor,
                    "slot": 0,
                    "order": [relevant, distractor],
                    "cells": cells,
                    "true_cell": cells[relevant],
                    "false_cell": cells[distractor],
                    "perm": scramble_perm(entry, axis_i),
                    "family": "D2",
                })
    if len(specs) != 16:
        raise RuntimeError(len(specs))
    return specs


def eligible_pure(stats: Dict[str, float]) -> bool:
    return float(stats["activation"]) < 0.01 and float(stats["memory"]) > 0.1


def trace_metrics(stats_by_dir: Dict[str, Dict[str, float]], original: str) -> Dict[str, Any]:
    if original not in stats_by_dir:
        raise KeyError(original)
    orig = stats_by_dir[original]
    others = {name: stats for name, stats in stats_by_dir.items() if name != original}
    memories = {name: float(stats["memory"]) for name, stats in stats_by_dir.items()}
    argmax = max(memories, key=memories.get)
    other_eligible = [name for name, stats in others.items() if eligible_pure(stats)]
    return {
        "original_memory": float(orig["memory"]),
        "original_activation": float(orig["activation"]),
        "original_eligible": bool(eligible_pure(orig)),
        "other_eligible": other_eligible,
        "n_other_eligible": len(other_eligible),
        "unique_original_eligible": bool(eligible_pure(orig) and not other_eligible),
        "argmax_memory_dir": argmax,
        "argmax_is_original": bool(argmax == original),
        "max_other_memory": float(max(float(stats["memory"]) for stats in others.values())),
    }


def mechanism_flags(before: Dict[str, Any], after: Dict[str, Any]) -> Dict[str, bool]:
    """Independent flags. A later state can carry more than one.

    Decay: the original trace is still the unique eligible cell and the memory
    peak, but its memory has fallen.
    Interference: some other cell's memory has risen and the original cell is
    still eligible, so a second signal is competing with a surviving trace.
    Overwrite: the original cell is no longer the unique eligible cell.
    """
    memory_drop = float(before["original_memory"]) - float(after["original_memory"])
    other_rise = float(after["max_other_memory"]) - float(before["max_other_memory"])
    decay = bool(
        memory_drop > 0.05
        and after["unique_original_eligible"]
        and after["argmax_is_original"]
    )
    interference = bool(
        other_rise > 0.05
        and after["original_eligible"]
        and (not after["argmax_is_original"] or float(after["max_other_memory"]) > 0.5 * float(after["original_memory"]))
    )
    overwrite = bool(before["original_eligible"] and not after["unique_original_eligible"])
    return {"decay": decay, "interference": interference, "overwrite": overwrite}


def neighbor_memory(obs: Sequence[float]) -> Dict[str, float]:
    arr = np.asarray(obs, dtype=np.float64)
    if arr.shape != (32,):
        raise ValueError(arr.shape)
    column = arr[:30].reshape(5, 6)[:, 1]
    return {name: float(column[index]) for name, index in BLOCK_OF_DIR.items()}


def ridge_predict(x_train: np.ndarray, y_train: Sequence[str], x_test: np.ndarray,
                  l2: float = 1e-2) -> List[str]:
    """One-versus-rest linear decoder. Ties take the first class in sorted order."""
    classes = sorted(set(y_train))
    if not classes:
        return []
    train = np.asarray(x_train, dtype=np.float64)
    test = np.asarray(x_test, dtype=np.float64)
    design = np.concatenate([train, np.ones((train.shape[0], 1))], axis=1)
    gram = design.T @ design + l2 * np.eye(design.shape[1])
    probe = np.concatenate([test, np.ones((test.shape[0], 1))], axis=1)
    scores = []
    labels = np.asarray(list(y_train))
    for name in classes:
        target = (labels == name).astype(np.float64)
        coef = np.linalg.solve(gram, design.T @ target)
        scores.append(probe @ coef)
    stacked = np.stack(scores, axis=1)
    return [classes[int(i)] for i in stacked.argmax(axis=1)]


def decoder_accuracy(x_train, y_train, x_test, y_test) -> float:
    pred = ridge_predict(x_train, y_train, x_test)
    truth = list(y_test)
    if not truth:
        return float("nan")
    return float(np.mean([a == b for a, b in zip(pred, truth)]))


def ordinary_features(obs: Sequence[float]) -> np.ndarray:
    """Resource of the five blocks plus the two position features. No substrate."""
    arr = np.asarray(obs, dtype=np.float64)
    blocks = arr[:30].reshape(5, 6)
    return np.concatenate([blocks[:, 5], arr[30:32]])


def substrate_features(obs: Sequence[float]) -> np.ndarray:
    arr = np.asarray(obs, dtype=np.float64)
    return arr[:30].reshape(5, 6)[:, :5].reshape(-1)


def seed_rate(rows: Sequence[Dict[str, Any]], condition: str, seeds: Sequence[int],
              key: str = "correct_choice") -> List[float]:
    means = []
    for seed in seeds:
        vals = [1.0 if r[key] else 0.0 for r in rows
                if int(r["seed"]) == int(seed) and r["condition"] == condition and r["split"] == "test"]
        if not vals:
            raise ValueError(f"no test rows for seed {seed} condition {condition}")
        means.append(float(np.mean(vals)))
    return means


def protocol_dict() -> Dict[str, Any]:
    return {
        "programme": "stage5e_prepublication_validation",
        "statistical_unit": "training_seed",
        "layouts_nested_in_seed": True,
        "training_seeds": list(TRAINING_SEEDS),
        "n_seeds": len(TRAINING_SEEDS),
        "epochs": EPOCHS,
        "dwell": DWELL,
        "wait_cap": WAIT_CAP,
        "exploit_steps": EXPLOIT_STEPS,
        "radius": RADIUS,
        "move_repeat": MOVE_REPEAT,
        "practical_margin_return": PRACTICAL_MARGIN,
        "rate_margin": RATE_MARGIN,
        "family_alpha": FAMILY_ALPHA,
        "bonferroni_alpha": BONFERRONI_ALPHA,
        "chain_alpha": CHAIN_ALPHA,
        "d2_alpha": D2_ALPHA,
        "d3_alpha": D3_ALPHA,
        "c2_alpha": C2_ALPHA,
        "invalid_stop_fraction": INVALID_STOP_FRACTION,
        "decoder_chance": DECODER_CHANCE,
        "decoder_tolerance": DECODER_TOLERANCE,
        "conditions": list(CONDITIONS),
        "train_entries": [list(item) for item in TRAIN_ENTRIES],
        "test_entries": [list(item) for item in TEST_ENTRIES],
        "n_train_worlds_A": 64,
        "n_test_worlds_A": 64,
        "n_train_worlds_D2": 16,
        "n_test_worlds_D2": 16,
        "decay_steps": list(DECAY_STEPS),
        "removal_steps": REMOVAL_STEPS,
        "distant_steps": DISTANT_STEPS,
        "distant_cell": list(DISTANT_CELL),
        "learned_depositor": False,
        "utd_equations_modified": False,
        "gate_c_redefined": False,
    }


def git_state(repo: Path) -> Dict[str, str]:
    import subprocess
    def run(args: List[str]) -> str:
        return subprocess.check_output(args, cwd=repo, text=True).strip()
    return {
        "branch": run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "head": run(["git", "rev-parse", "HEAD"]),
        "status_short_count": str(len(run(["git", "status", "--short"]).splitlines())),
    }
