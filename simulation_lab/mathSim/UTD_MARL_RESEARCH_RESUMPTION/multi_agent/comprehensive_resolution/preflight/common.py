"""Shared path, hashing and geometry helpers for Stage 3 preflight modules."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Iterable, List, Sequence, Tuple

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
MA_DIR = WORK.parent
ROOT = WORK.parents[4]
RESULTS_DIR = WORK / "results"
MANIFESTS_DIR = WORK / "manifests"
SCRIPTS_DIR = WORK / "scripts"
ACC_DIR = MA_DIR.parent / "accelerated_backend"

# Make production imports resolve exactly as the frozen Stage 2 scripts do.
for _p in (str(SCRIPTS_DIR), str(MA_DIR), str(ACC_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

EVIDENCE_LABELS = (
    "VERIFIED FROM SOURCE",
    "INDEPENDENT REPRODUCTION",
    "DESIGN PROPOSAL",
    "NOT TESTED",
    "BLOCKED",
)


def load_manifest(name: str) -> dict:
    with open(MANIFESTS_DIR / name, "r", encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path: os.PathLike | str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: os.PathLike | str, obj: dict) -> None:
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, sort_keys=True)
        f.write("\n")


def init_production_backend():
    """Activate the frozen accelerated backend, single-threaded (production path)."""
    import torch

    torch.set_num_threads(1)
    import ma_env  # noqa: F401  (inserts accelerated_backend on sys.path)
    from stagec_backend import activate, limit_threads

    activate("accelerated")
    limit_threads(1)
    return ma_env


def axis_first_path(start: Tuple[int, int], goal: Tuple[int, int]) -> List[Tuple[int, int]]:
    """Deterministic Manhattan shortest path, x first then y (excludes start)."""
    x, y = int(start[0]), int(start[1])
    gx, gy = int(goal[0]), int(goal[1])
    path: List[Tuple[int, int]] = []
    while x != gx:
        x += 1 if gx > x else -1
        path.append((x, y))
    while y != gy:
        y += 1 if gy > y else -1
        path.append((x, y))
    return path


def step_towards(pos: Tuple[int, int], goal: Tuple[int, int], actions) -> int:
    """Return the production movement action for the next x-then-y step."""
    x, y = pos
    gx, gy = goal
    if x < gx:
        return actions.MOVE_E
    if x > gx:
        return actions.MOVE_W
    if y < gy:
        return actions.MOVE_S
    if y > gy:
        return actions.MOVE_N
    return actions.REST


def manhattan(a: Sequence[int], b: Sequence[int]) -> int:
    return abs(int(a[0]) - int(b[0])) + abs(int(a[1]) - int(b[1]))
