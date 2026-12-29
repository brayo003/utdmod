"""Stage 5E adapter. Reuses the Stage 5D production backend wrapper.

Deposition, reward, and the UTD update are the existing functions.
This module only chooses where those functions are applied.
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
STAGE5D_SCRIPTS = SCRIPT_DIR.parent.parent / "stage5d_replication_stigmergy_chain_20261228" / "scripts"
for entry in (str(SCRIPT_DIR), str(STAGE5D_SCRIPTS)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from stage5d_core import DIR_NAMES, DWELL, EXPLOIT_STEPS, WAIT_CAP  # noqa: E402
from stage5d_world import (  # noqa: E402
    _advance, _park, cell_stats, dwell, eligible, load_backend, make_env,
    restore, rollout_receiver, save_episode, save_snap, snapshot, train_receiver,
)
from stage5e_core import (  # noqa: E402
    BLOCK_OF_DIR, DISTANT_CELL, RADIUS, cell_at, neighbor_memory, trace_metrics,
)


def prepare_world(env, field_e, field_f, spec: Dict[str, Any], dwell_steps: int = DWELL,
                  observer: bool = False, wait: bool = True) -> Dict[str, Any]:
    """Harvest every candidate for the same dwell. Impulse only on the target.

    The depositor is placed on the cell. It does not path through the entry,
    so a resting observer at the entry is not a collision. Placement is the
    same agent-entry convention Stage 5D uses for the receiver.
    """
    ma = load_backend()
    env.reset()
    field_e.P[:] = 0.0
    field_f.P[:] = 0.0
    _park(env)
    phases = []
    target = spec["target"]
    for direction in spec["order"]:
        cell = tuple(spec["cells"][direction])
        env.pos[0] = cell
        if observer:
            env.pos[1] = tuple(spec["entry"])
        suppress = direction != target
        dwell(env, field_e, field_f, dwell_steps, harvest=True, suppress=suppress)
        phase = {
            "direction": direction,
            "impulse": not suppress,
            "cell": cell_stats(env, *cell),
        }
        if observer:
            phase["observer_memory"] = neighbor_memory(np.asarray(env._obs_single(1), dtype=np.float64))
        phases.append(phase)
    waited = 0
    target_cell = tuple(spec["true_cell"])
    if wait:
        while waited < WAIT_CAP and not eligible(cell_stats(env, *target_cell)):
            _advance(env, field_e, field_f, [ma.REST] * env.n_agents)
            waited += 1
    _park(env)
    env.resource[:] = float(env.initial_resource)
    meta = dict(spec)
    meta.update(_measure(env, field_e, field_f, spec, waited, dwell_steps, phases, observer))
    return snapshot(env, field_e, field_f, meta)


def prepare_d2(env, field_e, field_f, spec: Dict[str, Any], dwell_steps: int = DWELL) -> Dict[str, Any]:
    """Relevant cell first, then a later impulse on the opposite cell.

    The later cell is the recency cue for the pheromone. Both dwells use a
    real impulse. The neighbour impulse lifts activation on the earlier cell
    back above the production eligibility cutoff, so that cell is given a
    second rest. The rest stops if the later cell reaches the same cutoff.
    """
    ma = load_backend()
    env.reset()
    field_e.P[:] = 0.0
    field_f.P[:] = 0.0
    _park(env)
    relevant = tuple(spec["true_cell"])
    distractor = tuple(spec["false_cell"])
    env.pos[0] = relevant
    dwell(env, field_e, field_f, dwell_steps, harvest=True, suppress=False)
    waited = 0
    while waited < WAIT_CAP and not eligible(cell_stats(env, *relevant)):
        _advance(env, field_e, field_f, [ma.REST] * env.n_agents)
        waited += 1
    env.pos[0] = distractor
    dwell(env, field_e, field_f, dwell_steps, harvest=True, suppress=False)
    waited_after = 0
    while waited_after < WAIT_CAP and not eligible(cell_stats(env, *relevant)):
        if eligible(cell_stats(env, *distractor)):
            break
        _advance(env, field_e, field_f, [ma.REST] * env.n_agents)
        waited_after += 1
    _park(env)
    env.resource[:] = float(env.initial_resource)
    meta = dict(spec)
    meta.update(_measure(env, field_e, field_f, spec, waited, dwell_steps, [], False))
    meta["d2_wait_before_distractor"] = int(waited)
    meta["d2_wait_after_distractor"] = int(waited_after)
    meta["d2_relevant_eligible"] = bool(meta["eligible"][spec["target"]])
    meta["d2_distractor_eligible"] = bool(meta["eligible"][spec["distractor"]])
    meta["valid"] = bool(meta["d2_relevant_eligible"] and not meta["d2_distractor_eligible"])
    if not meta["d2_relevant_eligible"]:
        meta["exclusion_reason"] = "relevant cell never became recovery-eligible"
    elif meta["d2_distractor_eligible"]:
        meta["exclusion_reason"] = "distractor cell became recovery-eligible"
    else:
        meta["exclusion_reason"] = None
    return snapshot(env, field_e, field_f, meta)


def _measure(env, field_e, field_f, spec, waited, dwell_steps, phases, observer) -> Dict[str, Any]:
    stats = {name: cell_stats(env, *spec["cells"][name]) for name in DIR_NAMES}
    entry = tuple(spec["entry"])
    radius1 = {}
    for name in DIR_NAMES:
        cell = cell_at(entry, name, radius=1)
        radius1[name] = cell_stats(env, *cell)
    env.pos[1] = entry
    raw = np.asarray(env._obs_single(1), dtype=np.float64)
    eligible_map = {name: bool(eligible(stats[name])) for name in DIR_NAMES}
    pheromone_e = {name: float(field_e.P[spec["cells"][name][1], spec["cells"][name][0]]) for name in DIR_NAMES}
    pheromone_f = {name: float(field_f.P[spec["cells"][name][1], spec["cells"][name][0]]) for name in DIR_NAMES}
    target = spec["target"]
    decoy_hit = [name for name, flag in eligible_map.items() if flag and name != target]
    target_ok = bool(eligible_map[target])
    valid = bool(target_ok and not decoy_hit)
    if not target_ok:
        reason = "target cell never became recovery-eligible"
    elif decoy_hit:
        reason = "decoy cell became recovery-eligible: " + ",".join(decoy_hit)
    else:
        reason = None
    resources = env.resource.ravel()
    return {
        "depositor": "scheduled_balanced",
        "observer_during_deposition": bool(observer),
        "waited": int(waited),
        "dwell": int(dwell_steps),
        "phases": phases,
        "stats": stats,
        "radius1": radius1,
        "eligible": eligible_map,
        "pheromone_e": pheromone_e,
        "pheromone_f": pheromone_f,
        "decision_obs_checksum": float(raw.sum()),
        "neighbor_memory": neighbor_memory(raw),
        "resource_min": float(resources.min()),
        "resource_max": float(resources.max()),
        "valid": valid,
        "exclusion_reason": reason,
        "t": int(env.t),
    }


def scripted_rollout(env, field_e, field_f, snap: Dict[str, Any], direction: int,
                     exploit: int, condition: str = "B") -> Dict[str, Any]:
    from stage5d_core import TwoHeadPolicy
    policy = TwoHeadPolicy(seed=0)
    rng = np.random.RandomState(0)
    return rollout_receiver(
        env, field_e, field_f, snap, policy, condition, agent=1,
        greedy=True, rng=rng, forced_direction=int(direction), forced_exploit=int(exploit),
    )


def apply_transform(env, field_e, field_f, snap: Dict[str, Any], kind: str,
                    steps: Optional[int] = None) -> Dict[str, Any]:
    """Scripted post-deposition change. Reward coefficients stay at production values."""
    ma = load_backend()
    meta = dict(snap["meta"])
    restore(env, field_e, field_f, snap)
    _park(env)
    spec = meta
    target = tuple(spec["true_cell"])
    if kind == "readonly":
        env.pos[0] = tuple(spec["entry"])
        dwell(env, field_e, field_f, EXPLOIT_STEPS if steps is None else steps, harvest=False, suppress=False)
    elif kind == "destroy":
        env.pos[0] = target
        dwell(env, field_e, field_f, 40 if steps is None else steps, harvest=True, suppress=False)
    elif kind == "compete":
        decoy_name = next(name for name in spec["order"] if name != spec["target"])
        env.pos[0] = tuple(spec["cells"][decoy_name])
        dwell(env, field_e, field_f, DWELL if steps is None else steps, harvest=True, suppress=False)
        waited = 0
        decoy = tuple(spec["cells"][decoy_name])
        while waited < WAIT_CAP and not eligible(cell_stats(env, *decoy)):
            _advance(env, field_e, field_f, [ma.REST] * env.n_agents)
            waited += 1
        meta["compete_waited"] = waited
        meta["compete_cell"] = decoy_name
    elif kind == "distant":
        env.pos[0] = DISTANT_CELL
        dwell(env, field_e, field_f, 80 if steps is None else steps, harvest=True, suppress=False)
    elif kind == "removal":
        env.pos[0] = target
        dwell(env, field_e, field_f, 40 if steps is None else steps, harvest=True, suppress=False)
    elif kind.startswith("decay"):
        n = int(kind.split("_")[1]) if steps is None else steps
        _advance_rest(env, field_e, field_f, n)
    else:
        raise ValueError(kind)
    _park(env)
    env.resource[:] = float(env.initial_resource)
    measured = _measure(env, field_e, field_f, spec, meta.get("waited", 0), meta.get("dwell", DWELL), [], False)
    meta.update(measured)
    meta["transform"] = kind
    meta["depositor"] = "scheduled_plus_" + kind
    return snapshot(env, field_e, field_f, meta)


def _advance_rest(env, field_e, field_f, steps: int) -> None:
    ma = load_backend()
    for _ in range(int(steps)):
        _advance(env, field_e, field_f, [ma.REST] * env.n_agents)


def c2_step(env, field_e, field_f, snap: Dict[str, Any], direction_1: int,
            direction_2: int, exploit: int = 1) -> Dict[str, Any]:
    """Two receivers step at once from different neighbours of the target.

    A correct pair both propose the target cell. The production collision rule
    then leaves both where they are. Identification and collision are separate
    records. Identification is not treated as coordination.
    """
    ma = load_backend()
    meta = snap["meta"]
    restore(env, field_e, field_f, snap)
    _park(env)
    target = tuple(meta["true_cell"])
    entry = tuple(meta["entry"])
    side = _side_cell(target, entry)
    env.pos[1] = entry
    env.pos[2] = side["cell"]
    actions = [ma.REST] * env.n_agents
    actions[1] = _dir_action(direction_1)
    actions[2] = _dir_action(direction_2)
    proposed = {}
    for idx in (1, 2):
        x, y = env.pos[idx]
        action = actions[idx]
        if action in ma.MOVE_DELTA:
            dx, dy = ma.MOVE_DELTA[action]
            proposed[idx] = (x + dx, y + dy)
        else:
            proposed[idx] = (x, y)
    collided = proposed[1] == proposed[2]
    _advance(env, field_e, field_f, actions)
    exploit_action = ma.HARVEST if exploit == 0 else ma.REST
    ret1 = float(env.last_records[1]["total"])
    ret2 = float(env.last_records[2]["total"])
    for _ in range(EXPLOIT_STEPS):
        step = [ma.REST] * env.n_agents
        step[1] = exploit_action
        step[2] = exploit_action
        collided = collided or tuple(env.pos[1]) == tuple(env.pos[2])
        _advance(env, field_e, field_f, step)
        ret1 += float(env.last_records[1]["total"])
        ret2 += float(env.last_records[2]["total"])
    return {
        "return_1": ret1,
        "return_2": ret2,
        "joint_return": ret1 + ret2,
        "collided": bool(collided),
        "identified_1": bool(direction_1 == int(meta["true_dir_index"])),
        "identified_2": bool(direction_2 == side["dir_index"]),
        "pos_1": [int(env.pos[1][0]), int(env.pos[1][1])],
        "pos_2": [int(env.pos[2][0]), int(env.pos[2][1])],
        "side_cell": list(side["cell"]),
        "side_dir_index": side["dir_index"],
    }


def _dir_action(index: int):
    ma = load_backend()
    return (ma.MOVE_N, ma.MOVE_S, ma.MOVE_E, ma.MOVE_W)[int(index)]


def _side_cell(target: Sequence[int], entry: Sequence[int]) -> Dict[str, Any]:
    """A second orthogonal neighbour of the target, not the entry."""
    tx, ty = int(target[0]), int(target[1])
    for index, name in enumerate(DIR_NAMES):
        cell = cell_at((tx, ty), name, radius=1)
        if list(cell) == [int(entry[0]), int(entry[1])]:
            continue
        if 0 <= cell[0] < 32 and 0 <= cell[1] < 32:
            # The agent stands on `cell` and must step back toward the target.
            return {
                "cell": cell,
                "dir_index": DIR_NAMES.index({"N": "S", "S": "N", "E": "W", "W": "E"}[name]),
                "name": name,
            }
    raise RuntimeError(f"no side cell for target {target}")


def metrics_from_snap(snap: Dict[str, Any]) -> Dict[str, Any]:
    stats = snap["meta"]["stats"]
    return trace_metrics(stats, snap["meta"]["target"])


__all__ = [
    "apply_transform", "c2_step", "make_env", "metrics_from_snap", "prepare_d2",
    "prepare_world", "save_episode", "save_snap", "scripted_rollout", "train_receiver",
]
