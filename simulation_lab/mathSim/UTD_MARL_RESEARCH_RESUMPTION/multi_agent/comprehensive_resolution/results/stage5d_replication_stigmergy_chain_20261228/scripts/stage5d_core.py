"""Stage 5D frozen design helpers. No environment import.

The statistical unit is one training seed. Layout rows are nested inside a seed.
Gate C is not redefined here.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

EXPERIMENT_DIR = Path(__file__).resolve().parent.parent
RES_ROOT = EXPERIMENT_DIR.parents[3]  # UTD_MARL_RESEARCH_RESUMPTION

# Scalar-field coefficients copied from the frozen preflight scalar field.
# They are not refit. E and F share them so the contrast is the deposit rule.
P_DELTA = 0.004497752612825716
P_DIFFUSION = 0.0006723946508132617
P_DECAY = 0.9998

DWELL = 400
WAIT_CAP = 500
EXPLOIT_STEPS = 8
LONG_STEPS = 40
REINFORCE_STEPS = 50
EPOCHS = 40
DEPOSITOR_EPOCHS = 15
PRACTICAL_MARGIN = 0.5
FAMILY_ALPHA = 0.05
N_FAMILY = 4
BONFERRONI_ALPHA = FAMILY_ALPHA / N_FAMILY  # four primary channel contrasts
CHAIN_ALPHA = 0.025  # two later-agent contrasts
CAUSAL_ALPHA = 0.05  # one pre-registered intervention contrast

# Eight seeds. An all-positive exact sign-flip has p = 1/256.
# Seven positive seeds of similar magnitude can still fall under 0.05.
# The design is powered for a consistent replication of the Stage 5C gap,
# not for a small or unstable effect.
TRAINING_SEEDS = (1000, 1100, 1200, 1300, 1400, 1500, 1600, 1700)

CONDITIONS = ("A", "B", "C", "D", "E", "F")
PRIMARY_CONTRASTS = (("B", "A"), ("B", "C"), ("B", "E"), ("B", "F"))

# Event-conditioned stigmergy. Yield is resource units removed, not UTD state.
# 0.05 is half the production harvest cap (0.1). Both scheduled sites stay
# above it for a matched 400-step dwell, so F is not given the impulse bit.
F_YIELD_THRESHOLD = 0.05

DIR_NAMES = ("N", "S", "E", "W")
OFFSETS = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}
ORDERED_PAIRS = (
    ("N", "S"), ("S", "N"), ("E", "W"), ("W", "E"),
    ("N", "E"), ("E", "N"), ("N", "W"), ("W", "N"),
    ("S", "E"), ("E", "S"), ("S", "W"), ("W", "S"),
)
TRAIN_ENTRIES = (
    (6, 7), (8, 22), (11, 5), (13, 25), (17, 8), (19, 20),
    (22, 6), (24, 18), (9, 14), (15, 11), (21, 24), (26, 12),
)
TEST_ENTRIES = (
    (7, 19), (10, 8), (12, 23), (14, 6), (16, 21), (18, 9),
    (20, 26), (23, 13), (25, 7), (27, 16), (5, 15), (11, 27),
)
GRID = 32
MARGIN = 4
PARK = ((2, 2), (2, 29), (29, 2), (29, 29))
BLOCK_OFFSETS = ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0))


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


def event_weight(yield_amount: float, harvest_yield: float, threshold: float = F_YIELD_THRESHOLD) -> float:
    """Conventional deposit weight. Reads yield only, never substrate fields."""
    if float(yield_amount) + 1e-12 < float(threshold):
        return 0.0
    if harvest_yield <= 0.0:
        raise ValueError("harvest_yield must be positive")
    return float(yield_amount) / float(harvest_yield)


def apply_condition(obs: np.ndarray, condition: str, perm: Optional[Sequence[int]],
                    trail_blocks: Optional[Sequence[float]]) -> np.ndarray:
    """32-d channel view. Does not modify the world.

    A and C both zero the five substrate fields. They differ only by having
    independent weights. E and F both place one scalar trail in the memory
    slot; the caller passes that trail's five local values.
    """
    if condition not in CONDITIONS:
        raise ValueError(condition)
    out = np.asarray(obs, dtype=np.float64).copy()
    if out.shape != (32,):
        raise ValueError(f"expected 32-d observation, got {out.shape}")
    blocks = out[:30].reshape(5, 6)
    if condition in ("A", "C"):
        blocks[:, :5] = 0.0
    elif condition == "D":
        if perm is None or len(perm) != 5:
            raise ValueError("scramble requires a 5-block permutation")
        substrate = blocks[:, :5].copy()
        blocks[:, :5] = substrate[np.asarray(perm, dtype=int)]
    elif condition in ("E", "F"):
        if trail_blocks is None or len(trail_blocks) != 5:
            raise ValueError("trail condition requires five local values")
        blocks[:, :5] = 0.0
        blocks[:, 1] = np.asarray(trail_blocks, dtype=np.float64)
    out[:30] = blocks.reshape(-1)
    return out


def paired_signflip_greater(diff: Sequence[float]) -> float:
    values = np.asarray(diff, dtype=np.float64)
    n = int(values.size)
    if n == 0:
        return 1.0
    if n > 20:
        raise ValueError("exact sign-flip is limited to n <= 20")
    observed = float(values.sum())
    count = 0
    total = 1 << n
    for mask in range(total):
        signed = 0.0
        for i in range(n):
            signed += values[i] if (mask >> i) & 1 else -values[i]
        if signed >= observed - 1e-9:
            count += 1
    return count / total


def bootstrap_mean_ci(diff: Sequence[float], n_boot: int = 2000, seed: int = 0) -> Tuple[float, float]:
    values = np.asarray(diff, dtype=np.float64)
    if values.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.RandomState(seed)
    idx = rng.randint(0, values.size, size=(n_boot, values.size))
    means = values[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def cohens_dz(diff: Sequence[float]) -> float:
    values = np.asarray(diff, dtype=np.float64)
    if values.size < 2:
        return float("nan")
    sd = float(values.std(ddof=1))
    if sd == 0.0:
        return float("inf") if float(values.mean()) > 0 else 0.0
    return float(values.mean() / sd)


def compare_paired(name: str, left: Sequence[float], right: Sequence[float], alpha: float) -> Dict[str, Any]:
    a = np.asarray(left, dtype=np.float64)
    b = np.asarray(right, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"{name}: shape {a.shape} vs {b.shape}")
    diff = a - b
    lo, hi = bootstrap_mean_ci(diff, seed=sum(ord(ch) for ch in name) % 10000)
    mean = float(diff.mean()) if diff.size else float("nan")
    p = paired_signflip_greater(diff) if diff.size else 1.0
    return {
        "contrast": name,
        "unit": "training_seed",
        "n_seeds": int(diff.size),
        "mean_difference": mean,
        "per_seed_difference": diff.tolist(),
        "ci95": [lo, hi],
        "cohens_dz": cohens_dz(diff),
        "signflip_p_greater": p,
        "margin": PRACTICAL_MARGIN,
        "alpha": alpha,
        "meets_margin_and_alpha": bool(mean > PRACTICAL_MARGIN and p < alpha),
    }


def seed_means(rows: Sequence[Dict[str, Any]], condition: str, seeds: Sequence[int]) -> List[float]:
    """Mean held-out return of one condition, one number per seed."""
    means = []
    for seed in seeds:
        vals = [float(r["return"]) for r in rows
                if int(r["seed"]) == int(seed) and r["condition"] == condition and r["split"] == "test"]
        if not vals:
            raise ValueError(f"no test rows for seed {seed} condition {condition}")
        means.append(float(np.mean(vals)))
    return means


class ScalarField:
    """Frozen four-neighbour pheromone update. Coefficients are not refit."""

    def __init__(self, h: int = GRID, w: int = GRID):
        self.h = h
        self.w = w
        self.P = np.zeros((h, w), dtype=np.float64)

    def _diffuse(self) -> np.ndarray:
        p = self.P
        up = np.zeros_like(p)
        down = np.zeros_like(p)
        left = np.zeros_like(p)
        right = np.zeros_like(p)
        up[1:, :] = p[:-1, :]
        down[:-1, :] = p[1:, :]
        left[:, 1:] = p[:, :-1]
        right[:, :-1] = p[:, 1:]
        return P_DECAY * ((1.0 - 4.0 * P_DIFFUSION) * p + P_DIFFUSION * (up + down + left + right))

    def step(self, harvest_positions: Sequence[Tuple[int, int]]) -> None:
        nxt = self._diffuse()
        for x, y in harvest_positions:
            nxt[int(y), int(x)] += P_DELTA
        self.P = nxt

    def step_weighted(self, deposits: Sequence[Tuple[Tuple[int, int], float]]) -> None:
        nxt = self._diffuse()
        for (x, y), weight in deposits:
            if weight > 0.0:
                nxt[int(y), int(x)] += P_DELTA * float(weight)
        self.P = nxt


class TwoHeadPolicy:
    """Separate linear softmax heads. One object per agent and condition."""

    def __init__(self, seed: int, n_dir: int = 4, n_exploit: int = 2, lr: float = 0.08):
        rng = np.random.RandomState(seed)
        self.seed = int(seed)
        self.n_dir = n_dir
        self.n_exploit = n_exploit
        self.Wd = rng.normal(0.0, 0.01, size=(n_dir, 32))
        self.bd = np.zeros(n_dir)
        self.We = rng.normal(0.0, 0.01, size=(n_exploit, 32))
        self.be = np.zeros(n_exploit)
        self.baseline = 0.0
        self.seen = 0
        self.lr = lr

    @staticmethod
    def _pi(weight: np.ndarray, bias: np.ndarray, obs: np.ndarray) -> np.ndarray:
        z = weight @ obs + bias
        z = z - z.max()
        e = np.exp(np.clip(z, -20.0, 20.0))
        return e / e.sum()

    def sample(self, obs: np.ndarray, head: str, greedy: bool, rng: np.random.RandomState):
        if head == "dir":
            prob = self._pi(self.Wd, self.bd, obs)
        elif head == "exploit":
            prob = self._pi(self.We, self.be, obs)
        else:
            raise ValueError(head)
        if greedy:
            choice = int(np.argmax(prob))
        else:
            choice = int(rng.choice(prob.size, p=prob))
        return choice, prob

    def update(self, obs_d, obs_e, direction, exploit, pd, pe, ret: float) -> None:
        self.seen += 1
        if self.seen == 1:
            self.baseline = float(ret)
        adv = float(np.clip(ret - self.baseline, -5.0, 5.0))
        self.baseline = 0.9 * self.baseline + 0.1 * float(ret)
        oh_d = np.zeros(self.n_dir)
        oh_e = np.zeros(self.n_exploit)
        oh_d[int(direction)] = 1.0
        oh_e[int(exploit)] = 1.0
        self.Wd += self.lr * adv * np.outer(oh_d - pd, obs_d)
        self.bd += self.lr * adv * (oh_d - pd)
        self.We += self.lr * adv * np.outer(oh_e - pe, obs_e)
        self.be += self.lr * adv * (oh_e - pe)


def _in_bounds(x: int, y: int) -> bool:
    return MARGIN <= x < GRID - MARGIN and MARGIN <= y < GRID - MARGIN


def _shift(cell: Sequence[int], direction: str) -> Tuple[int, int]:
    dx, dy = OFFSETS[direction]
    return int(cell[0]) + dx, int(cell[1]) + dy


def build_layouts() -> List[Dict[str, Any]]:
    """Twelve train and twelve test layouts. Entries are not translations."""
    if len(ORDERED_PAIRS) != 12 or len(TRAIN_ENTRIES) != 12 or len(TEST_ENTRIES) != 12:
        raise RuntimeError("layout tables must stay at 12")
    layouts = []
    for split, entries in (("train", TRAIN_ENTRIES), ("test", TEST_ENTRIES)):
        for i, entry in enumerate(entries):
            true_dir, false_dir = ORDERED_PAIRS[i]
            order = "true_first" if i % 2 == 0 else "false_first"
            true_cell = list(_shift(entry, true_dir))
            false_cell = list(_shift(entry, false_dir))
            # Entries stay inside the margin, away from the parked agents.
            # A one-step neighbour may sit on the inner border; it still has
            # an in-grid five-cell window, with zeros only past the map edge.
            if not _in_bounds(*entry):
                raise RuntimeError(f"layout {split}:{i} entry leaves the margin")
            for cell in (true_cell, false_cell):
                if not (0 <= cell[0] < GRID and 0 <= cell[1] < GRID):
                    raise RuntimeError(f"layout {split}:{i} neighbour leaves the grid")
            if tuple(true_cell) in PARK or tuple(false_cell) in PARK:
                raise RuntimeError(f"layout {split}:{i} neighbour lands on a parked agent")
            back = OPPOSITE[true_dir]
            flank = None
            flank_dir = None
            for direction in DIR_NAMES:
                if direction == back:
                    continue
                fx, fy = _shift(true_cell, direction)
                candidate = [fx, fy]
                if candidate == list(entry) or candidate == false_cell:
                    continue
                if not (0 <= fx < GRID and 0 <= fy < GRID):
                    continue
                flank = candidate
                flank_dir = OPPOSITE[direction]
                break
            if flank is None or flank_dir is None:
                raise RuntimeError(f"no flank for {split}:{i}")
            perm_rng = np.random.RandomState(50000 + i + (0 if split == "train" else 100))
            layouts.append({
                "layout_id": f"{split}_{i:02d}_{true_dir}{false_dir}_{order}",
                "split": split,
                "index": i,
                "entry": [int(entry[0]), int(entry[1])],
                "true_dir": true_dir,
                "false_dir": false_dir,
                "true_dir_index": DIR_NAMES.index(true_dir),
                "false_dir_index": DIR_NAMES.index(false_dir),
                "order": order,
                "true_cell": true_cell,
                "false_cell": false_cell,
                "flank": flank,
                "flank_dir": flank_dir,
                "flank_dir_index": DIR_NAMES.index(flank_dir),
                "perm": perm_rng.permutation(5).astype(int).tolist(),
            })
    _assert_layout_design(layouts)
    return layouts


def _assert_layout_design(layouts: Sequence[Dict[str, Any]]) -> None:
    train = [item for item in layouts if item["split"] == "train"]
    test = [item for item in layouts if item["split"] == "test"]
    train_xy = {tuple(item["entry"]) for item in train}
    test_xy = {tuple(item["entry"]) for item in test}
    if train_xy & test_xy:
        raise RuntimeError("train and test entries overlap")
    if len(train_xy) != 12 or len(test_xy) != 12:
        raise RuntimeError("duplicate entries inside a split")
    for split_rows in (train, test):
        counts = {name: 0 for name in DIR_NAMES}
        for item in split_rows:
            counts[item["true_dir"]] += 1
            arrived = _shift(item["flank"], item["flank_dir"])
            if list(arrived) != item["true_cell"]:
                raise RuntimeError("flank move does not reach the true cell")
        if any(counts[name] != 3 for name in DIR_NAMES):
            raise RuntimeError(f"true-direction balance failed: {counts}")


def layouts_by_split(split: str) -> List[Dict[str, Any]]:
    return [item for item in build_layouts() if item["split"] == split]


def git_state(repo: Path) -> Dict[str, str]:
    import subprocess
    def run(args: List[str]) -> str:
        return subprocess.check_output(args, cwd=repo, text=True).strip()
    return {
        "branch": run(["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        "head": run(["git", "rev-parse", "HEAD"]),
        "status": run(["git", "status", "--short"]),
    }
