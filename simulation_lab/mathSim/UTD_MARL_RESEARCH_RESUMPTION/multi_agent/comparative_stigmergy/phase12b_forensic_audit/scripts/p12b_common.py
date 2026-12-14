"""
p12b_common.py
==============
Phase 12B forensic audit helpers.

READ-ONLY with respect to every frozen production source, the validated
comparative_stigmergy implementation, and the complete phase12a_execution
evidence tree.  This module only *imports* them and writes artifacts under
phase12b_forensic_audit/.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_B2 = os.path.dirname(_HERE)                      # .../phase12b_forensic_audit
_CS = os.path.dirname(_B2)                        # .../comparative_stigmergy
_P12A = os.path.join(_CS, "phase12a_execution")

for _p in (_P12A, _CS, os.path.join(_CS, "environment"),
           os.path.join(_CS, "models"), os.path.join(_CS, "interfaces")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import p12a_common as P          # noqa: E402  (imports create phase12a dirs; already exist)
import cstig_common as C         # noqa: E402
import observation_adapter as OA # noqa: E402
from comparative_environment import ComparativeEnv  # noqa: E402

MODELS = ("A1", "A2", "B", "C", "D")
SCENARIOS = ("open_uniform", "center_patch", "adjacent_start")
SEEDS = (12_101, 12_102)
POLICIES = P.POLICIES
MODES = ("native", "cc")

B2_RESULTS = os.path.join(_B2, "results")
B2_LOGS = os.path.join(_B2, "logs")
B2_REPORTS = os.path.join(_B2, "reports")
for _d in (B2_RESULTS, B2_LOGS, B2_REPORTS):
    os.makedirs(_d, exist_ok=True)


# ---------------------------------------------------------------------------- io
def atomic_json(name: str, obj) -> str:
    path = os.path.join(B2_RESULTS, name)
    fd, tmp = tempfile.mkstemp(dir=B2_RESULTS, suffix=".tmp")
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


def log(stage: str, msg: str) -> None:
    path = os.path.join(B2_LOGS, f"{stage}.log")
    with open(path, "a") as f:
        f.write(msg + "\n")


def sha256_array(a: np.ndarray) -> str:
    a = np.ascontiguousarray(np.asarray(a, dtype=np.float64))
    return hashlib.sha256(a.tobytes()).hexdigest()


# ---------------------------------------------------------------------------- env setup
def make_env(model: str, *, tier: str = "common", seed: int = 0,
             max_steps: int = P.STEPS) -> ComparativeEnv:
    return P.make_env(model, tier=tier, seed=seed, max_steps=max_steps)


def setup_scenario(env: ComparativeEnv, scenario: str, seed: int) -> None:
    spec, positions = P.STAGE2_SCENARIOS[scenario]
    P.set_positions(env, positions)
    P.set_resource_field(env, spec, seed)


def substrate_state(env: ComparativeEnv) -> Dict[str, np.ndarray]:
    return P.field_map(env.substrate)


def state_digest(env: ComparativeEnv) -> Dict[str, str]:
    fm = substrate_state(env)
    return {k: sha256_array(v) for k, v in fm.items()}


def state_mass(env: ComparativeEnv) -> Dict[str, float]:
    fm = substrate_state(env)
    return {k: float(np.sum(v)) for k, v in fm.items()}


# ---------------------------------------------------------------------------- observation capture
def obs_channel_report(obs: np.ndarray, model: str, mode: str) -> dict:
    """Structural report of one observation: dim, finiteness, parsed channels, mask."""
    obs = np.asarray(obs)
    p = P.parse_observation(obs, model, mode)
    rep = {
        "dim": int(obs.size),
        "dtype": str(obs.dtype),
        "finite": bool(np.all(np.isfinite(obs))),
        "resources": [float(x) for x in p["resources"]],
        "signals": [float(x) for x in p["signals"]],
        "pos": [float(x) for x in p["pos"]],
        "raw": [float(x) for x in obs],
    }
    if mode == "cc":
        rep["slot_mask"] = list(OA.slot_mask(P.MODEL_SUBSTRATE_NAME[model]))
    return rep


# ---------------------------------------------------------------------------- primary channel probe
# Documented primary persistent / attractive channel per substrate:
#   A pheromone (CC slot s=0), B T+ (s=0), C memory (s=1), D none.
_PRIMARY_SLOT = {"A1": 0, "A2": 0, "B": 0, "C": 1, "D": None}


def primary_signals(obs: np.ndarray, model: str, mode: str) -> List[float]:
    """Read each substrate's documented primary persistent/attractive channel.

    Unlike `parse_observation`'s scalar B valence (T+ - T-, which is structurally
    non-positive because every harvest also deposits an equal T-), this reads the
    channels the observation adapter actually delivers.  It is the fair substrate
    probe used by the Stage-B diagnostic policy.
    """
    obs = np.asarray(obs, dtype=np.float64)
    out: List[float] = []
    if mode == "cc":
        slot = _PRIMARY_SLOT[model]
        if slot is None:
            return [0.0] * 5
        for k in range(5):
            out.append(float(obs[k * 6 + 1 + slot]))
        return out
    nch = {"A1": 1, "A2": 1, "B": 2, "C": 5, "D": 0}[model]
    base = 5
    for k in range(5):
        block = obs[base + k * nch: base + (k + 1) * nch]
        if model in ("A1", "A2", "B"):
            out.append(float(block[0]))
        elif model == "C":
            out.append(float(block[1]))          # UTD block order: A, M, D, B, S
        else:
            out.append(0.0)
    return out


# ---------------------------------------------------------------------------- replay
def replay_episode(model: str, scenario: str, seed: int, policy: str, mode: str,
                   tier: str = "common", actions: Optional[Sequence[Sequence[int]]] = None,
                   max_steps: int = P.STEPS, capture_obs_at: Sequence[int] = ()) -> dict:
    """Deterministically replay one episode and record per-timestep details.

    If `actions` is provided the episode replays that fixed action sequence (used to
    hold the action stream constant across backends); otherwise the named policy
    chooses actions from the delivered observation.
    """
    env = make_env(model, tier=tier, seed=seed, max_steps=max_steps)
    setup_scenario(env, scenario, seed)

    rewards = np.zeros((max_steps, 2), dtype=np.float64)
    harvest = np.zeros((max_steps, 2), dtype=np.float64)
    actions_log: List[List[int]] = []
    obs_log: Dict[int, dict] = {}
    obs_hashes: List[str] = []
    state_hashes: List[Dict[str, str]] = []
    state_masses: List[Dict[str, float]] = []

    for t in range(max_steps):
        obs = [env.observe(i, mode) for i in range(2)]
        obs_hashes.append(sha256_array(np.concatenate([np.asarray(o, np.float64) for o in obs])))
        if t in capture_obs_at:
            obs_log[t] = [obs_channel_report(obs[i], model, mode) for i in range(2)]
        if actions is not None:
            acts = [int(actions[t][0]), int(actions[t][1])]
        else:
            acts = [P.policy_action(policy, obs[i], model, mode, t) for i in range(2)]
        actions_log.append(acts)

        pre_res = [float(env.resource[p[1], p[0]]) for p in env.pos]
        _, r, done, _ = env.step(acts)
        rewards[t] = r
        post_pos = [tuple(p) for p in env.pos]
        for i in range(2):
            if acts[i] == C.HARVEST:
                harvest[t, i] = float(min(env.harvest_yield, pre_res[i]))

        state_hashes.append(state_digest(env))
        state_masses.append(state_mass(env))
        if done[0]:
            break

    n = len(actions_log)
    return {
        "model": model, "scenario": scenario, "seed": int(seed), "policy": policy,
        "mode": mode, "tier": tier, "steps_run": n,
        "actions": actions_log,
        "rewards": rewards[:n].tolist(),
        "harvest": harvest[:n].tolist(),
        "reward_totals": [float(rewards[:n, i].sum()) for i in range(2)],
        "harvest_totals": [float(harvest[:n, i].sum()) for i in range(2)],
        "obs_hashes": obs_hashes,
        "state_hashes": state_hashes,
        "state_mass": state_masses,
        "obs_captured": {str(k): v for k, v in obs_log.items()},
        "final_field_stats": {k: P.field_stats(v) for k, v in substrate_state(env).items()},
        "resource_final_mean": float(env.resource.mean()),
    }


def load_stage2_run(model: str, scenario: str, seed: int, policy: str, mode: str,
                    tier: str = "common") -> dict:
    key = f"{tier}__{model}__{scenario}__{seed}__{policy}__{mode}"
    path = os.path.join(P.STAGE2_DIR, "runs", key + ".json")
    with open(path) as f:
        return json.load(f)
