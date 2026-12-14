"""
p12a_common.py
==============
Shared utilities for the Phase 12A execution stages (Stage 1 characterization,
Stage 2 fixed-policy benchmark, Stage 3 PPO-readiness).

READ-ONLY w.r.t. every frozen production source and w.r.t. the validated
comparative_stigmergy implementation.  This package only *imports* them.

All new artifacts are written under:
    multi_agent/comparative_stigmergy/phase12a_execution/
"""
from __future__ import annotations

import json
import os
import sys
import time
import hashlib
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)                     # .../comparative_stigmergy
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import cstig_common as C                            # noqa: E402
from comparative_environment import ComparativeEnv, make_substrate, MODELS  # noqa: E402
from observation_adapter import SLOTS, slot_mask   # noqa: E402
import observation_adapter as OA                    # noqa: E402

# ---------------------------------------------------------------------------- output roots
EXEC_DIR = _HERE
RESULTS_DIR = os.path.join(EXEC_DIR, "results")
PLOTS_DIR = os.path.join(EXEC_DIR, "plots")
REPORTS_DIR = os.path.join(EXEC_DIR, "reports")
LOGS_DIR = os.path.join(EXEC_DIR, "logs")
for _d in (RESULTS_DIR, PLOTS_DIR, REPORTS_DIR, LOGS_DIR):
    os.makedirs(_d, exist_ok=True)

STAGE1_DIR = os.path.join(RESULTS_DIR, "stage1")
STAGE2_DIR = os.path.join(RESULTS_DIR, "stage2")
STAGE3_DIR = os.path.join(RESULTS_DIR, "stage3")
for _d in (STAGE1_DIR, STAGE2_DIR, STAGE3_DIR):
    os.makedirs(_d, exist_ok=True)

# ---------------------------------------------------------------------------- model registry
# A1 is the approved primary conventional baseline; A2 is a separately labelled
# quality-dependent adaptation and is never merged with A1.
MODEL_KEYS = ("A1", "A2", "B", "C", "D")
MODEL_LABEL = {
    "A1": "A1 — continuous virtual pheromone (constant deposition)",
    "A2": "A2 — quality-dependent reinforcement (spatialised ACO adaptation)",
    "B": "B — environmental stigmergy (attracted/repulsive, adapted reference)",
    "C": "C — UTD (frozen production substrate)",
    "D": "D — no substrate (independent-agent control)",
}
MODEL_ENV_CODE = {"A1": "A", "A2": "A", "B": "B", "C": "C", "D": "D"}
MODEL_SUBSTRATE_NAME = {
    "A1": "A_pheromone", "A2": "A_pheromone", "B": "B_stigmergy",
    "C": "C_utd", "D": "D_none",
}

# Primary channel used for cross-model headline plots (never for UTD attribution).
PRIMARY_CHANNEL = {
    "A1": "pheromone", "A2": "pheromone", "B": "T_plus",
    "C": "memory", "D": None,
}

CENTER = (16, 16)
GRID = (32, 32)
STEPS = 800
HORIZON_CHARACTERIZATION = 600

# Seeds are frozen here (pre-registered before execution).
STAGE1_SEEDS = (12_000,)
STAGE2_SCENARIO_SEEDS = (12_101, 12_102)
STAGE2_SEEDS = STAGE2_SCENARIO_SEEDS
PARITY_SEED = 2024


# ---------------------------------------------------------------------------- io helpers
def _atomic_json(path: str, obj) -> str:
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(obj, f, indent=2, sort_keys=True, default=_json_default)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return path


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(f"not JSON serializable: {type(o)}")


def write_stage1(name: str, obj) -> str:
    return _atomic_json(os.path.join(STAGE1_DIR, name), obj)


def write_stage2(name: str, obj) -> str:
    return _atomic_json(os.path.join(STAGE2_DIR, name), obj)


def write_stage3(name: str, obj) -> str:
    return _atomic_json(os.path.join(STAGE3_DIR, name), obj)


def report_path(name: str) -> str:
    return os.path.join(REPORTS_DIR, name)


def log_line(stage: str, msg: str) -> None:
    path = os.path.join(LOGS_DIR, f"{stage}.log")
    with open(path, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {msg}\n")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_manifest(extra_paths: Optional[Sequence[str]] = None) -> dict:
    files = dict(C.FROZEN_SOURCES)
    for p in (extra_paths or []):
        files[os.path.relpath(p, _ROOT)] = p
    return {name: {"path": p, "sha256": sha256_file(p)} for name, p in files.items()}


# ---------------------------------------------------------------------------- substrate helpers
def make_model(model: str, *, backend: str = "accelerated"):
    """Instantiate a backend.  A2 and A1 share the class with different variants."""
    key = MODEL_ENV_CODE[model]
    if key == "A":
        from virtual_pheromone import VirtualPheromone
        variant = "A1_constant" if model == "A1" else "A2_quality"
        return VirtualPheromone(variant=variant)
    return make_substrate(key, backend=backend)


def field_map(sub) -> Dict[str, np.ndarray]:
    """Current full field snapshot as {channel: (H, W) np.ndarray}.  Model D -> {}."""
    if hasattr(sub, "P"):
        return {"pheromone": np.asarray(sub.P, dtype=np.float64)}
    if hasattr(sub, "Tp"):
        return {"T_plus": np.asarray(sub.Tp, dtype=np.float64),
                "T_minus": np.asarray(sub.Tn, dtype=np.float64)}
    if hasattr(sub, "grid") and getattr(sub, "grid", None) is not None:
        return {k: np.asarray(v, dtype=np.float64) for k, v in sub.get_state().items()}
    return {}


def deposit(sub, pos: Tuple[int, int], *, agent: int = 0,
            action: int = C.HARVEST, harvest_yield: float = C.HARVEST_YIELD) -> None:
    sub.deposit(agent, (int(pos[0]), int(pos[1])), int(action), float(harvest_yield))


def field_stats(arr: np.ndarray) -> dict:
    if arr is None or arr.size == 0:
        return {"mass": 0.0, "peak": 0.0, "mean": 0.0, "min": 0.0, "max": 0.0,
                "nonzero": 0, "shape": list(np.shape(arr) if arr is not None else [])}
    a = np.asarray(arr, dtype=np.float64)
    return {"mass": float(a.sum()), "peak": float(a.max()), "mean": float(a.mean()),
            "min": float(a.min()), "max": float(a.max()),
            "nonzero": int(np.count_nonzero(a > 1e-12)), "shape": list(a.shape)}


def second_moment_radius(arr: np.ndarray, center: Tuple[int, int]) -> float:
    a = np.asarray(arr, dtype=np.float64)
    if a.size == 0 or a.sum() <= 0:
        return 0.0
    yy, xx = np.indices(a.shape)
    r2 = (xx - center[0]) ** 2 + (yy - center[1]) ** 2
    return float(np.sqrt((r2 * a).sum() / a.sum()))


def radial_profile(arr: np.ndarray, center: Tuple[int, int], max_r: int = 16) -> List[float]:
    a = np.asarray(arr, dtype=np.float64)
    if a.size == 0:
        return [0.0] * (max_r + 1)
    yy, xx = np.indices(a.shape)
    r = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2)
    out = []
    bins = np.clip(np.round(r).astype(int), 0, max_r)
    for k in range(max_r + 1):
        m = bins == k
        out.append(float(a[m].mean()) if np.any(m) else 0.0)
    return out


def reach_radius(arr: np.ndarray, center: Tuple[int, int], threshold: float) -> int:
    a = np.asarray(arr, dtype=np.float64)
    if a.size == 0:
        return 0
    yy, xx = np.indices(a.shape)
    r = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2)
    m = a > threshold
    return int(np.ceil(r[m].max())) if np.any(m) else 0


def half_life(series: Sequence[float]) -> Optional[int]:
    """First index at which the series drops to <= 50% of its initial value."""
    if len(series) == 0:
        return None
    s0 = float(series[0])
    if s0 <= 0:
        return None
    for i, v in enumerate(series):
        if float(v) <= 0.5 * s0:
            return int(i)
    return None


def crossing_time(series: Sequence[float], fraction: float = 0.01) -> Optional[int]:
    if len(series) == 0:
        return None
    s0 = float(series[0])
    if s0 <= 0:
        return None
    for i, v in enumerate(series):
        if float(v) <= fraction * s0:
            return int(i)
    return None


def decay_rate(series: Sequence[float], t0: int = 10) -> Optional[float]:
    """Least-squares slope of log(value) vs t, for a positive tail (per step)."""
    xs, ys = [], []
    for i, v in enumerate(series):
        if i < t0 or v <= 1e-12:
            continue
        xs.append(i)
        ys.append(np.log(float(v)))
    if len(xs) < 3:
        return None
    A = np.vstack([xs, np.ones(len(xs))]).T
    slope, _ = np.linalg.lstsq(A, np.array(ys), rcond=None)[0]
    return float(slope)


# ---------------------------------------------------------------------------- environment helpers
def set_positions(env: ComparativeEnv, positions: Sequence[Tuple[int, int]]):
    env.pos = [tuple(map(int, p)) for p in positions]


def set_resource_field(env: ComparativeEnv, spec: str, seed: int = 0):
    """Scenario resource layouts.  Applied identically to every backend."""
    h, w = env.h, env.w
    if spec == "uniform":
        env.resource[:, :] = env.initial_resource
    elif spec == "center_patch":
        env.resource[:, :] = 0.0
        cx, cy = CENTER
        env.resource[cy - 2:cy + 3, cx - 2:cx + 3] = env.initial_resource
    elif spec == "scarce_patch":
        env.resource[:, :] = 0.0
        cx, cy = CENTER
        env.resource[cy - 1:cy + 2, cx - 1:cx + 2] = 5.0
    elif spec == "two_patches":
        env.resource[:, :] = 0.0
        env.resource[8:12, 6:10] = env.initial_resource
        env.resource[20:24, 22:26] = env.initial_resource
    else:
        raise ValueError(spec)


STAGE2_SCENARIOS = {
    # name: (resource layout, agent starts)
    "open_uniform":    ("uniform",       ((8, 16), (24, 16))),
    "center_patch":    ("center_patch",  ((8, 16), (24, 16))),
    "scarce_patch":    ("scarce_patch",  ((10, 16), (22, 16))),
    "adjacent_start":  ("uniform",       ((15, 16), (17, 16))),
}


def make_env(model: str, *, tier: str = "common", seed: int = 0,
             max_steps: int = STEPS, backend: str = "accelerated",
             substrate=None) -> ComparativeEnv:
    env = ComparativeEnv(MODEL_ENV_CODE[model], tier=tier, grid_size=GRID, n_agents=2,
                         max_steps=max_steps, seed=seed, backend=backend,
                         variant=("A2_quality" if model == "A2" else "A1_constant"),
                         substrate=substrate)
    return env


class DepositFilter:
    """Transparent substrate proxy that can withhold selected agents' deposits.

    Used only as a Stage-2 matched/ablation control.  It never changes the underlying
    substrate equations; it merely skips `deposit()` calls for the filtered agent ids.
    """

    def __init__(self, inner, suppress: Sequence[int] = ()):
        self.inner = inner
        self.suppress = set(int(i) for i in suppress)
        self.name = inner.name
        self._grid_size = inner._grid_size
        self.grid = getattr(inner, "grid", None)

    def reset(self, *, seed, grid_size):
        out = self.inner.reset(seed=seed, grid_size=grid_size)
        self.grid = getattr(self.inner, "grid", None)
        return out

    def deposit(self, agent_id, position, action, harvest_yield):
        if int(agent_id) in self.suppress:
            return None
        return self.inner.deposit(agent_id, position, action, harvest_yield)

    def evolve(self):
        return self.inner.evolve()

    def channels(self):
        return self.inner.channels()

    def value(self, x, y, channel):
        return self.inner.value(x, y, channel)

    def observe(self, position, radius=1):
        return self.inner.observe(position, radius)

    def get_state(self):
        return self.inner.get_state()

    def diagnostics(self):
        return self.inner.diagnostics()

    def field_array(self, channel):
        return self.inner.field_array(channel)

    def memory_field(self):
        return self.inner.memory_field()

    def inhibition_fields(self, x, y):
        return self.inner.inhibition_fields(x, y)


# ---------------------------------------------------------------------------- observation parsing
def parse_observation(obs: np.ndarray, model: str, mode: str) -> dict:
    """Extract (resources[5], substrate signals[5], position) from either observation mode.

    Cells are in `C.VON_NEUMANN` order: centre, N, S, W, E.
    """
    obs = np.asarray(obs, dtype=np.float64)
    if mode == "cc":
        res = [float(obs[k * 6 + 0]) for k in range(5)]
        slots = SLOTS[MODEL_SUBSTRATE_NAME[model]]
        sig = []
        for k in range(5):
            v = 0.0
            for s, ch in enumerate(slots):
                if ch is None:
                    continue
                val = float(obs[k * 6 + 1 + s])
                if model in ("A1", "A2"):
                    v = val
                elif model == "B":
                    v += val if s == 0 else -val
                elif model == "C":
                    # use memory as the persistent signal; activation is short-lived
                    if ch == "memory":
                        v = val
                # D: no signal
            sig.append(v)
        pos = (float(obs[30]), float(obs[31]))
    elif mode == "native":
        res = [float(obs[k]) for k in range(5)]
        nch = {"A1": 1, "A2": 1, "B": 2, "C": 5, "D": 0}[model]
        base = 5
        sig = []
        for k in range(5):
            block = obs[base + k * nch: base + (k + 1) * nch]
            if model in ("A1", "A2"):
                v = float(block[0]) if nch else 0.0
            elif model == "B":
                v = float(block[0] - block[1])
            elif model == "C":
                # production native block order: A, M, D, B, S
                v = float(block[1])
            else:
                v = 0.0
            sig.append(v)
        pos = (float(obs[-2]), float(obs[-1]))
    else:
        raise ValueError(mode)
    return {"resources": res, "signals": sig, "pos": pos}


def action_toward_signal(signals: Sequence[float], own_signal: float) -> int:
    """Move toward the neighbour with the highest signal; stay if the centre wins."""
    # VON_NEUMANN order: centre, N, S, W, E
    order = [C.MOVE_N, C.MOVE_S, C.MOVE_W, C.MOVE_E]
    vals = [signals[1], signals[2], signals[3], signals[4]]
    best = int(np.argmax(vals))
    if vals[best] > own_signal + 1e-12:
        return order[best]
    return C.REST


def action_toward_resource(resources: Sequence[float]) -> int:
    order = [C.MOVE_N, C.MOVE_S, C.MOVE_W, C.MOVE_E]
    vals = [resources[1], resources[2], resources[3], resources[4]]
    best = int(np.argmax(vals))
    if vals[best] > resources[0] + 1e-12:
        return order[best]
    return C.HARVEST


# ---------------------------------------------------------------------------- fixed policies
POLICIES = ("harvest_in_place", "harvest_rest_cycle", "resource_forager",
            "substrate_ascent", "trace_follow_rest")


def policy_action(name: str, obs: np.ndarray, model: str, mode: str, t: int,
                  *, phase_len: int = 40, explore_steps: int = 200) -> int:
    p = parse_observation(obs, model, mode)
    res, sig = p["resources"], p["signals"]
    if name == "harvest_in_place":
        return C.HARVEST
    if name == "harvest_rest_cycle":
        return C.HARVEST if (t % (2 * phase_len)) < phase_len else C.REST
    if name == "resource_forager":
        return action_toward_resource(res)
    if name == "substrate_ascent":
        if model == "D":
            return C.HARVEST
        if sig[0] > max(sig[1:]) and res[0] > 0:
            return C.HARVEST
        return action_toward_signal(sig, sig[0])
    if name == "trace_follow_rest":
        if t < explore_steps:
            return C.HARVEST
        if model == "D":
            return C.REST
        if sig[0] > max(sig[1:]) + 1e-12:
            return C.REST
        return action_toward_signal(sig, sig[0])
    raise ValueError(name)


POLICY_DESCRIPTION = {
    "harvest_in_place": "Independent resource acquisition: HARVEST every step.",
    "harvest_rest_cycle": "Multi-agent/self-conditioning: 40 HARVEST then 40 REST, repeated.",
    "resource_forager": "Resource-responsive: HARVEST at own cell, else move toward the "
                        "highest local resource cell.",
    "substrate_ascent": "Substrate-responsive: HARVEST when own substrate signal is the local "
                        "maximum and resource is present, else move up the substrate gradient.",
    "trace_follow_rest": "Deposit-following: harvest 200 steps, then move to the strongest "
                         "local substrate signal and REST (exploit a trace).",
}


def policy_is_substrate_dependent(name: str, model: str) -> bool:
    if model == "D":
        return False
    return name in ("substrate_ascent", "trace_follow_rest")


# ---------------------------------------------------------------------------- statistics
def exact_sign_flip_p(diffs: Sequence[float]) -> float:
    """Exact one-sided paired sign-flip p-value (descriptive; n small)."""
    d = np.asarray([float(x) for x in diffs if x is not None], dtype=np.float64)
    if d.size == 0:
        return 1.0
    obs = float(d.mean())
    n = d.size
    # enumerate all 2^n sign assignments (n <= 12 in this design)
    from itertools import product
    count = 0
    for signs in product((1, -1), repeat=n):
        if float((d * np.asarray(signs)).mean()) >= obs - 1e-15:
            count += 1
    return count / float(2 ** n)


def summarize(values: Sequence[float]) -> dict:
    v = np.asarray([float(x) for x in values if x is not None], dtype=np.float64)
    if v.size == 0:
        return {"n": 0}
    return {"n": int(v.size), "mean": float(v.mean()), "sd": float(v.std(ddof=0)),
            "min": float(v.min()), "max": float(v.max()),
            "median": float(np.median(v))}
