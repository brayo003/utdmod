#!/usr/bin/env python3
"""
Shared harness utilities for Workstream E (agent interface / exploitability).
Read-only w.r.t. production UTD/MARL code. Writes only under workstream_E.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

WS_E = Path(__file__).resolve().parents[1]
MATHSIM = Path(__file__).resolve().parents[3]
SIM_LAB = MATHSIM.parent
RAW = WS_E / "raw_data"
PROCESSED = WS_E / "processed_data"

sys.path.insert(0, str(SIM_LAB))
sys.path.insert(0, str(MATHSIM))

from utd_marl_env import (  # noqa: E402
    Action,
    ChunkState,
    UTDEnvConfig,
    UTDParallelEnv,
    _IMPORTED_SIMULATOR_ABS_PATH,
)

IMPULSE = 0.042
LEGACY_FLOOR = 1e-4
OPS_FLOOR = 10 * float(np.finfo(np.float32).eps)  # ~1.19e-6

OBS_LAYOUT = {
    "local": {"A": 0, "M": 1, "D": 2, "B": 3, "S": 4, "resource": 5},
    "neighbors": {
        "N": {"base": 6, "names": ["A", "M", "D", "B", "S", "resource"]},
        "S": {"base": 12, "names": ["A", "M", "D", "B", "S", "resource"]},
        "W": {"base": 18, "names": ["A", "M", "D", "B", "S", "resource"]},
        "E": {"base": 24, "names": ["A", "M", "D", "B", "S", "resource"]},
    },
    "position": {"x_norm": 30, "y_norm": 31},
    "dim": 32,
    "dtype": "float32",
    "normalization": {
        "substrate_vars": "NONE — raw A,M,D,B,S,resource passed through",
        "position": "x/(W-1), y/(H-1)",
        "clipping": "NONE on observation vector (Box(-inf,inf))",
        "OOB_neighbors": "zero-padded (6 zeros)",
    },
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _json_default(o: Any):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def dump_json(obj: Any, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, indent=2, sort_keys=True, default=_json_default)
    path.write_text(text)
    return hashlib.sha256(text.encode()).hexdigest()


def make_env(seed: int = 0, terminate_on_depletion: bool = False) -> UTDParallelEnv:
    cfg = UTDEnvConfig(
        grid_size=(4, 4),
        n_agents=2,
        variant="V0_PRODUCTION",
        max_steps=500,
        impulse_magnitude=IMPULSE,
        seed=seed,
        terminate_on_depletion=terminate_on_depletion,
        include_neighbors=True,
    )
    return UTDParallelEnv(cfg)


def chunk_dict(env: UTDParallelEnv, x: int, y: int) -> Dict[str, float]:
    c = env.chunks[y, x]
    return {
        "A": float(c.A),
        "M": float(c.M),
        "D": float(c.D),
        "B": float(c.B),
        "S": float(c.S),
        "resource": float(c.resource),
    }


def reward_components(env: UTDParallelEnv, agent_id: str, action: int,
                      pre_D: float) -> Dict[str, float]:
    """Mirror production reward assembly (post-substrate) without mutating env."""
    agent = env._agent_states[agent_id]
    x, y = agent.pos
    chunk = env.chunks[y, x]
    cfg = env.config
    # NOTE: production uses fixed harvest_yield, not actual yield_amount.
    resource_reward = cfg.reward_resource * cfg.harvest_yield if action == Action.HARVEST else 0.0
    delta_D = chunk.D - pre_D
    degradation = max(0.0, delta_D)
    degradation_penalty = cfg.reward_degradation * degradation
    survival_bonus = cfg.reward_survival
    recovery_bonus = 0.0
    if chunk.A < 0.01 and chunk.M > 0.1:
        recovery_bonus = cfg.reward_recovery * chunk.M
    total = resource_reward + degradation_penalty + survival_bonus + recovery_bonus
    return {
        "resource_reward": float(resource_reward),
        "degradation_delta_D": float(delta_D),
        "degradation": float(degradation),
        "degradation_penalty": float(degradation_penalty),
        "survival_bonus": float(survival_bonus),
        "recovery_bonus": float(recovery_bonus),
        "total": float(total),
        "actual_resource_remaining": float(chunk.resource),
        "recovery_gate_A_lt_0_01": bool(chunk.A < 0.01),
        "recovery_gate_M_gt_0_1": bool(chunk.M > 0.1),
    }


def step_pair(env: UTDParallelEnv, a0: int, a1: int):
    return env.step({"agent_0": a0, "agent_1": a1})


def place_agents(env: UTDParallelEnv, a_pos: Tuple[int, int], b_pos: Tuple[int, int]):
    """Harness-only placement (not a production edit)."""
    env._agent_states["agent_0"].pos = a_pos
    env._agent_states["agent_1"].pos = b_pos


@dataclass
class PrepSpec:
    name: str
    n_harvest_a: int
    persistence_rest: int = 5
    m_ablation: bool = False
    equalize_resource_to: Optional[float] = None


def prepare_substrate(
    prep: PrepSpec,
    seed: int = 0,
    target: Tuple[int, int] = (0, 2),
    a_spawn: Tuple[int, int] = (0, 2),
    b_spawn: Tuple[int, int] = (2, 2),
) -> Tuple[UTDParallelEnv, Dict[str, Any], np.ndarray]:
    """
    Agent-A script prepares target chunk, then both agents leave A at (0,0)
    and B at target. Returns (env, meta, obs_B).
    """
    env = make_env(seed=seed)
    obs, _ = env.reset(seed=seed)
    place_agents(env, a_spawn, b_spawn)
    obs = {aid: env._get_obs(env._agent_states[aid]) for aid in env.agents}

    # A harvests on target
    for _ in range(prep.n_harvest_a):
        obs, _, _, _, _ = step_pair(env, Action.HARVEST, Action.REST)

    # A departs north ×2 → (0,0) if starting at (0,2)
    for _ in range(2):
        obs, _, _, _, _ = step_pair(env, Action.MOVE_N, Action.REST)

    for _ in range(prep.persistence_rest):
        obs, _, _, _, _ = step_pair(env, Action.REST, Action.REST)

    # B approaches west ×2 → target
    for _ in range(2):
        obs, _, _, _, _ = step_pair(env, Action.REST, Action.MOVE_W)

    assert env._agent_states["agent_1"].pos == target
    assert env._agent_states["agent_0"].pos == (0, 0)

    intervention = {"m_ablation": False, "resource_equalized": False}
    tx, ty = target
    c = env.chunks[ty, tx]

    if prep.m_ablation:
        intervention = {
            "m_ablation": True,
            "M_before": float(c.M),
            "preserved": {
                "A": float(c.A), "D": float(c.D), "B": float(c.B),
                "S": float(c.S), "resource": float(c.resource),
            },
        }
        env.chunks[ty, tx] = ChunkState(
            A=c.A, M=0.0, D=c.D, B=c.B, S=c.S,
            resource=c.resource, external_input=c.external_input,
        )
        c = env.chunks[ty, tx]

    if prep.equalize_resource_to is not None:
        intervention["resource_equalized"] = True
        intervention["resource_before"] = float(c.resource)
        intervention["resource_after"] = float(prep.equalize_resource_to)
        env.chunks[ty, tx] = ChunkState(
            A=c.A, M=c.M, D=c.D, B=c.B, S=c.S,
            resource=float(prep.equalize_resource_to),
            external_input=c.external_input,
        )

    obs_B = env._get_obs(env._agent_states["agent_1"]).astype(np.float32)
    meta = {
        "prep": prep.name,
        "n_harvest_a": prep.n_harvest_a,
        "persistence_rest": prep.persistence_rest,
        "seed": seed,
        "target": list(target),
        "exposure": chunk_dict(env, *target),
        "intervention": intervention,
        "A_pos": list(env._agent_states["agent_0"].pos),
        "B_pos": list(env._agent_states["agent_1"].pos),
    }
    return env, meta, obs_B


def float32_ulp(x: float) -> float:
    """Approximate unit in last place for float32 at magnitude |x|."""
    x = abs(float(x))
    if x == 0.0:
        return float(np.finfo(np.float32).tiny)
    exp = math.frexp(x)[1] - 1
    return math.ldexp(1.0, exp - 23)


PolicyFn = Callable[[np.ndarray, Dict[str, Any]], int]


def decode_local(obs: np.ndarray) -> Dict[str, float]:
    return {
        "A": float(obs[0]),
        "M": float(obs[1]),
        "D": float(obs[2]),
        "B": float(obs[3]),
        "S": float(obs[4]),
        "resource": float(obs[5]),
    }


def neighbor_resource(obs: np.ndarray, idx: int) -> float:
    """idx: 0=N,1=S,2=W,3=E."""
    return float(obs[6 + idx * 6 + 5])


def neighbor_var(obs: np.ndarray, idx: int, offset: int) -> float:
    return float(obs[6 + idx * 6 + offset])
