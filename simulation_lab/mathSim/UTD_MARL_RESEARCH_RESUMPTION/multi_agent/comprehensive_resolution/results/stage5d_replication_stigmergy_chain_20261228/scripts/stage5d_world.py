"""Production-backend adapter for Stage 5D.

Arm "A" in make_ma_env is the shared UTD substrate. It is not condition A.
UTD equations and reward coefficients are the production defaults.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from stage5d_core import (
    BLOCK_OFFSETS, DIR_NAMES, DWELL, EXPLOIT_STEPS, PARK, WAIT_CAP,
    ScalarField, TwoHeadPolicy, apply_condition, event_weight,
)

_BACKEND = None


def load_backend():
    """Import the production env and activate the accelerated grid once."""
    global _BACKEND
    if _BACKEND is not None:
        return _BACKEND
    from stage5d_core import RES_ROOT
    for path in (RES_ROOT / "scripts", RES_ROOT / "multi_agent", RES_ROOT / "accelerated_backend"):
        entry = str(path)
        if entry not in sys.path:
            sys.path.insert(0, entry)
    import torch
    torch.set_num_threads(1)
    import ma_env
    from stagec_backend import activate, limit_threads
    activate("accelerated")
    limit_threads(1)
    _BACKEND = ma_env
    return _BACKEND


def make_env(seed: int = 0):
    ma = load_backend()
    env = ma.make_ma_env(
        "A", seed=seed, n_agents=4, max_steps=8000, coupling=False, obs_mode="full",
    )
    return env


def reward_coefficients(env) -> Dict[str, float]:
    return {
        "reward_resource": float(env.reward_resource),
        "reward_degradation": float(env.reward_degradation),
        "reward_recovery": float(env.reward_recovery),
        "reward_survival": float(env.reward_survival),
        "harvest_yield": float(env.harvest_yield),
        "impulse_magnitude": float(env.impulse_magnitude),
        "initial_resource": float(env.initial_resource),
        "grid_type": type(env.grid).__name__,
    }


def cell_stats(env, x: int, y: int) -> Dict[str, float]:
    state = env.grid.states[(int(x), int(y))]
    return {
        "activation": float(state.activation),
        "memory": float(state.memory),
        "fieldDepth": float(state.fieldDepth),
        "resource": float(env.resource[int(y), int(x)]),
    }


def eligible(stats: Dict[str, float]) -> bool:
    return stats["activation"] < 0.01 and stats["memory"] > 0.1


def trail_blocks(field: ScalarField, x: int, y: int) -> np.ndarray:
    out = np.zeros(5, dtype=np.float64)
    for i, (dx, dy) in enumerate(BLOCK_OFFSETS):
        xx, yy = int(x) + dx, int(y) + dy
        if 0 <= xx < field.w and 0 <= yy < field.h:
            out[i] = float(field.P[yy, xx])
    return out


def _advance(env, field_e: ScalarField, field_f: ScalarField, actions: Sequence[int]) -> None:
    ma = load_backend()
    env.step(list(actions))
    harvests = []
    weighted = []
    for i, action in enumerate(actions):
        if action != ma.HARVEST:
            continue
        pos = (int(env.pos[i][0]), int(env.pos[i][1]))
        harvests.append(pos)
        record = env.last_records[i]
        weight = event_weight(float(record["yield"]), float(env.harvest_yield))
        if weight > 0.0:
            weighted.append((pos, weight))
    field_e.step(harvests)
    field_f.step_weighted(weighted)


def _move_toward(src: Tuple[int, int], dst: Tuple[int, int], ma) -> int:
    x, y = src
    tx, ty = dst
    if x < tx:
        return ma.MOVE_E
    if x > tx:
        return ma.MOVE_W
    if y < ty:
        return ma.MOVE_S
    if y > ty:
        return ma.MOVE_N
    return ma.REST


def go_to(env, field_e, field_f, agent: int, target: Tuple[int, int]) -> None:
    ma = load_backend()
    for _ in range(64):
        if (int(env.pos[agent][0]), int(env.pos[agent][1])) == tuple(target):
            return
        actions = [ma.REST] * env.n_agents
        actions[agent] = _move_toward((int(env.pos[agent][0]), int(env.pos[agent][1])), target, ma)
        _advance(env, field_e, field_f, actions)
    raise RuntimeError(f"agent {agent} did not reach {target}")


def dwell(env, field_e, field_f, steps: int, harvest: bool, suppress: bool) -> None:
    ma = load_backend()
    env._suppress = frozenset({0}) if suppress else frozenset()
    actions = [ma.REST] * env.n_agents
    actions[0] = ma.HARVEST if harvest else ma.REST
    for _ in range(int(steps)):
        _advance(env, field_e, field_f, actions)
    env._suppress = frozenset()


def snapshot(env, field_e: ScalarField, field_f: ScalarField, meta: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "src": np.array(env.grid._src, copy=True),
        "resource": np.array(env.resource, copy=True),
        "pos": [(int(p[0]), int(p[1])) for p in env.pos],
        "t": int(env.t),
        "P_e": np.array(field_e.P, copy=True),
        "P_f": np.array(field_f.P, copy=True),
        "meta": meta,
    }


def restore(env, field_e: ScalarField, field_f: ScalarField, snap: Dict[str, Any]) -> None:
    env.grid._src[:] = snap["src"]
    env.grid._dst[:] = snap["src"]
    env.grid._sync_to_states(env.grid._src)
    env.resource[:] = snap["resource"]
    env.pos = [tuple(p) for p in snap["pos"]]
    env.t = int(snap["t"])
    env._suppress = frozenset()
    env._private_grids = None
    env._shadow_grid = None
    field_e.P[:] = snap["P_e"]
    field_f.P[:] = snap["P_f"]


def save_snap(path: Path, snap: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        src=snap["src"], resource=snap["resource"], P_e=snap["P_e"], P_f=snap["P_f"],
        pos=np.asarray(snap["pos"], dtype=np.int64),
        t=np.asarray([snap["t"]], dtype=np.int64),
        meta=np.asarray([json.dumps(snap["meta"])]),
    )


def load_snap(path: Path) -> Dict[str, Any]:
    with np.load(path, allow_pickle=False) as data:
        return {
            "src": np.array(data["src"], copy=True),
            "resource": np.array(data["resource"], copy=True),
            "P_e": np.array(data["P_e"], copy=True),
            "P_f": np.array(data["P_f"], copy=True),
            "pos": [tuple(int(v) for v in p) for p in data["pos"]],
            "t": int(data["t"][0]),
            "meta": json.loads(str(data["meta"][0])),
        }


def _park(env) -> None:
    env.pos = [tuple(p) for p in PARK[:env.n_agents]]


def _annotate(env, field_e, field_f, layout: Dict[str, Any], meta: Dict[str, Any]) -> Dict[str, Any]:
    true = tuple(layout["true_cell"])
    false = tuple(layout["false_cell"])
    true_post = cell_stats(env, *true)
    false_post = cell_stats(env, *false)
    entry = tuple(layout["entry"])
    env.pos[1] = entry
    raw = np.asarray(env._obs_single(1), dtype=np.float64)
    meta.update({
        "true_after": true_post,
        "false_after": false_post,
        "true_eligible": eligible(true_post),
        "false_eligible": eligible(false_post),
        "pheromone_e_true": float(field_e.P[true[1], true[0]]),
        "pheromone_e_false": float(field_e.P[false[1], false[0]]),
        "pheromone_f_true": float(field_f.P[true[1], true[0]]),
        "pheromone_f_false": float(field_f.P[false[1], false[0]]),
        "decision_obs_checksum": float(raw.sum()),
        "t": int(env.t),
        "obs_dim": int(raw.shape[0]),
    })
    return meta


def prepare_scheduled(env, field_e, field_f, layout: Dict[str, Any], deposit: bool = True,
                      dwell_steps: int = DWELL) -> Dict[str, Any]:
    """Scheduled depositor. Suppress withholds UTD impulse on the false cell only."""
    ma = load_backend()
    env.reset()
    field_e.P[:] = 0.0
    field_f.P[:] = 0.0
    _park(env)
    true = tuple(layout["true_cell"])
    false = tuple(layout["false_cell"])
    impulse = {true: 0, false: 0}
    waited = 0
    if deposit:
        phases = [true, false] if layout["order"] == "true_first" else [false, true]
        for cell in phases:
            go_to(env, field_e, field_f, 0, cell)
            suppress = cell == false
            dwell(env, field_e, field_f, dwell_steps, harvest=True, suppress=suppress)
            if not suppress:
                impulse[cell] += int(dwell_steps)
        while waited < WAIT_CAP and not eligible(cell_stats(env, *true)):
            _advance(env, field_e, field_f, [ma.REST] * env.n_agents)
            waited += 1
    else:
        go_to(env, field_e, field_f, 0, true)
        dwell(env, field_e, field_f, dwell_steps, harvest=False, suppress=False)
    true_pre = cell_stats(env, *true)
    false_pre = cell_stats(env, *false)
    _park(env)
    env.resource[:] = float(env.initial_resource)
    meta = {
        **layout,
        "deposit": bool(deposit),
        "depositor": "scheduled",
        "waited": int(waited),
        "dwell": int(dwell_steps),
        "impulse_steps_true": int(impulse[true]),
        "impulse_steps_false": int(impulse[false]),
        "true_before_equalize": true_pre,
        "false_before_equalize": false_pre,
    }
    meta = _annotate(env, field_e, field_f, layout, meta)
    if deposit:
        meta["valid"] = bool(meta["true_eligible"] and not meta["false_eligible"])
        if not meta["true_eligible"]:
            meta["exclusion_reason"] = "true cell never became recovery-eligible"
        elif meta["false_eligible"]:
            meta["exclusion_reason"] = "false cell became recovery-eligible"
        else:
            meta["exclusion_reason"] = None
    else:
        meta["valid"] = bool(not meta["true_eligible"] and not meta["false_eligible"])
        meta["exclusion_reason"] = None if meta["valid"] else "no-deposition world became eligible"
    return snapshot(env, field_e, field_f, meta)


def _channel(env, field_e, field_f, agent: int, condition: str, perm) -> np.ndarray:
    raw = np.asarray(env._obs_single(agent), dtype=np.float64)
    if condition == "E":
        trail = trail_blocks(field_e, int(env.pos[agent][0]), int(env.pos[agent][1]))
    elif condition == "F":
        trail = trail_blocks(field_f, int(env.pos[agent][0]), int(env.pos[agent][1]))
    else:
        trail = None
    return apply_condition(raw, condition, perm, trail)


def _dir_action(index: int):
    ma = load_backend()
    return (ma.MOVE_N, ma.MOVE_S, ma.MOVE_E, ma.MOVE_W)[int(index)]


def rollout_receiver(env, field_e, field_f, snap: Dict[str, Any], policy: TwoHeadPolicy,
                     condition: str, agent: int, greedy: bool, rng: np.random.RandomState,
                     forced_direction: Optional[int] = None,
                     forced_exploit: Optional[int] = None,
                     start: str = "entry") -> Dict[str, Any]:
    """One committed move, then a repeated exploit action. Real env.step."""
    ma = load_backend()
    meta = snap["meta"]
    restore(env, field_e, field_f, snap)
    _park(env)
    origin = tuple(meta["entry"] if start == "entry" else meta["flank"])
    env.pos[agent] = origin
    perm = meta["perm"]
    obs_d = _channel(env, field_e, field_f, agent, condition, perm)
    if forced_direction is None:
        direction, pd = policy.sample(obs_d, "dir", greedy, rng)
    else:
        direction = int(forced_direction)
        pd = np.zeros(4)
        pd[direction] = 1.0
    rewards: List[float] = []
    actions: List[int] = []
    positions: List[List[int]] = []
    recovery = 0.0

    def one(action: int) -> None:
        nonlocal recovery
        step_actions = [ma.REST] * env.n_agents
        step_actions[agent] = int(action)
        _advance(env, field_e, field_f, step_actions)
        rec = env.last_records[agent]
        rewards.append(float(rec["total"]))
        recovery += float(rec["recovery"])
        actions.append(int(action))
        positions.append([int(env.pos[agent][0]), int(env.pos[agent][1])])

    one(_dir_action(direction))
    obs_e = _channel(env, field_e, field_f, agent, condition, perm)
    if forced_exploit is None:
        exploit, pe = policy.sample(obs_e, "exploit", greedy, rng)
    else:
        exploit = int(forced_exploit)
        pe = np.array([1.0, 0.0] if exploit == 0 else [0.0, 1.0])
    exploit_action = ma.HARVEST if exploit == 0 else ma.REST
    for _ in range(EXPLOIT_STEPS):
        one(exploit_action)
    true_index = int(meta["true_dir_index"] if start == "entry" else meta["flank_dir_index"])
    true_cell = tuple(meta["true_cell"])
    arrived = tuple(positions[-1]) if positions else None
    return {
        "return": float(sum(rewards)),
        "recovery": float(recovery),
        "rewards": rewards,
        "actions": actions,
        "positions": positions,
        "direction": int(direction),
        "exploit": int(exploit),
        "correct_choice": bool(direction == true_index),
        "arrived": bool(arrived == true_cell),
        "obs_d": obs_d,
        "obs_e": obs_e,
        "pd": np.asarray(pd, dtype=np.float64),
        "pe": np.asarray(pe, dtype=np.float64),
        "layout_id": meta["layout_id"],
        "split": meta["split"],
        "condition": condition,
        "true_dir": meta["true_dir"],
    }


def train_receiver(env, field_e, field_f, snaps: Sequence[Dict[str, Any]], condition: str,
                   epochs: int, seed: int, start: str = "entry") -> TwoHeadPolicy:
    policy = TwoHeadPolicy(seed=seed)
    rng = np.random.RandomState(seed + (0 if start == "entry" else 17))
    usable = [s for s in snaps if s["meta"].get("valid") and s["meta"]["split"] == "train"]
    if not usable:
        raise RuntimeError(f"no valid training layouts for condition {condition}")
    for _ in range(int(epochs)):
        order = rng.permutation(len(usable))
        for j in order:
            episode = rollout_receiver(
                env, field_e, field_f, usable[int(j)], policy, condition,
                agent=1, greedy=False, rng=rng, start=start,
            )
            if episode["split"] != "train":
                raise RuntimeError("held-out layout entered training")
            policy.update(
                episode["obs_d"], episode["obs_e"], episode["direction"], episode["exploit"],
                episode["pd"], episode["pe"], episode["return"],
            )
    return policy


def save_policy(path: Path, policy: TwoHeadPolicy) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path, Wd=policy.Wd, bd=policy.bd, We=policy.We, be=policy.be,
        baseline=np.asarray([policy.baseline]), seen=np.asarray([policy.seen]),
        seed=np.asarray([policy.seed]),
    )


def load_policy(path: Path, lr: float = 0.08) -> TwoHeadPolicy:
    with np.load(path, allow_pickle=False) as data:
        policy = TwoHeadPolicy(seed=int(data["seed"][0]), n_dir=int(data["Wd"].shape[0]), lr=lr)
        policy.Wd = np.array(data["Wd"], copy=True)
        policy.bd = np.array(data["bd"], copy=True)
        policy.We = np.array(data["We"], copy=True)
        policy.be = np.array(data["be"], copy=True)
        policy.baseline = float(data["baseline"][0])
        policy.seen = int(data["seen"][0])
        return policy


def save_episode(path: Path, episode: Dict[str, Any], extra: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "layout_id": episode["layout_id"],
        "split": episode["split"],
        "condition": episode["condition"],
        "true_dir": episode.get("true_dir"),
        "seed": extra.get("seed"),
        "experiment": extra.get("experiment"),
        "tag": extra.get("tag"),
    }
    np.savez_compressed(
        path,
        rewards=np.asarray(episode["rewards"], dtype=np.float64),
        actions=np.asarray(episode["actions"], dtype=np.int64),
        positions=np.asarray(episode["positions"], dtype=np.int64),
        obs_d=np.asarray(episode["obs_d"], dtype=np.float64),
        obs_e=np.asarray(episode["obs_e"], dtype=np.float64),
        ret=np.asarray([episode["return"]], dtype=np.float64),
        recovery=np.asarray([episode["recovery"]], dtype=np.float64),
        direction=np.asarray([episode["direction"]], dtype=np.int64),
        exploit=np.asarray([episode["exploit"]], dtype=np.int64),
        correct_choice=np.asarray([1 if episode["correct_choice"] else 0], dtype=np.int64),
        arrived=np.asarray([1 if episode["arrived"] else 0], dtype=np.int64),
        record=np.asarray([json.dumps(record)]),
    )


def learned_depositor_episode(env, field_e, field_f, layout: Dict[str, Any], policy: TwoHeadPolicy,
                              greedy: bool, rng: np.random.RandomState,
                              dwell_steps: int = DWELL) -> Dict[str, Any]:
    """The depositor learns the site and harvest-versus-rest. Duration stays fixed.

    It receives only its own environmental reward. The suppress flag is never set.
    """
    ma = load_backend()
    env.reset()
    field_e.P[:] = 0.0
    field_f.P[:] = 0.0
    _park(env)
    env.pos[0] = tuple(layout["entry"])
    # A blank observation. Condition B is the depositor's own channel.
    obs_d = _channel(env, field_e, field_f, 0, "B", layout["perm"])
    direction, pd = policy.sample(obs_d, "dir", greedy, rng)
    rewards: List[float] = []

    def one(action: int) -> None:
        actions = [ma.REST] * env.n_agents
        actions[0] = int(action)
        _advance(env, field_e, field_f, actions)
        rewards.append(float(env.last_records[0]["total"]))

    one(_dir_action(direction))
    obs_e = _channel(env, field_e, field_f, 0, "B", layout["perm"])
    exploit, pe = policy.sample(obs_e, "exploit", greedy, rng)
    action = ma.HARVEST if exploit == 0 else ma.REST
    for _ in range(int(dwell_steps)):
        one(action)
    chosen = (int(env.pos[0][0]), int(env.pos[0][1]))
    waited = 0
    if exploit == 0:
        while waited < WAIT_CAP and not eligible(cell_stats(env, *chosen)):
            one(ma.REST)
            waited += 1
    chosen_stats = cell_stats(env, *chosen)
    _park(env)
    env.resource[:] = float(env.initial_resource)
    meta = {
        **layout,
        "deposit": bool(exploit == 0),
        "depositor": "learned",
        "depositor_direction": int(direction),
        "depositor_exploit": int(exploit),
        "depositor_return": float(sum(rewards)),
        "chosen_cell": [chosen[0], chosen[1]],
        "waited": int(waited),
        "dwell": int(dwell_steps),
        "impulse_steps_true": int(dwell_steps) if exploit == 0 and chosen == tuple(layout["true_cell"]) else 0,
        "impulse_steps_false": int(dwell_steps) if exploit == 0 and chosen == tuple(layout["false_cell"]) else 0,
    }
    meta = _annotate(env, field_e, field_f, layout, meta)
    # For a learned depositor the relevant trace is the chosen cell, which may
    # be neither the scheduled true nor false cell. Validity follows that cell.
    meta["chosen_eligible"] = eligible(chosen_stats)
    meta["valid"] = bool(exploit == 0 and meta["chosen_eligible"])
    meta["exclusion_reason"] = None if meta["valid"] else "learned depositor left no recovery-eligible cell"
    snap = snapshot(env, field_e, field_f, meta)
    episode = {
        "return": float(sum(rewards)),
        "rewards": rewards,
        "direction": int(direction),
        "exploit": int(exploit),
        "obs_d": obs_d,
        "obs_e": obs_e,
        "pd": pd,
        "pe": pe,
        "snap": snap,
        "split": layout["split"],
    }
    return episode


def train_depositor(env, field_e, field_f, layouts: Sequence[Dict[str, Any]], epochs: int,
                    seed: int, dwell_steps: int = DWELL) -> TwoHeadPolicy:
    policy = TwoHeadPolicy(seed=seed)
    rng = np.random.RandomState(seed + 91)
    train = [item for item in layouts if item["split"] == "train"]
    for _ in range(int(epochs)):
        order = rng.permutation(len(train))
        for j in order:
            episode = learned_depositor_episode(
                env, field_e, field_f, train[int(j)], policy, greedy=False, rng=rng,
                dwell_steps=dwell_steps,
            )
            policy.update(
                episode["obs_d"], episode["obs_e"], episode["direction"], episode["exploit"],
                episode["pd"], episode["pe"], episode["return"],
            )
    return policy


def capture_after_actor(env, field_e, field_f, meta: Dict[str, Any]) -> Dict[str, Any]:
    """Park the actors and equalize resources without integrating the substrate.

    The next agent then cannot use leftover depletion as an ordinary cue.
    Substrate arrays are left as the preceding actor wrote them.
    """
    _park(env)
    env.resource[:] = float(env.initial_resource)
    annotated = _annotate(env, field_e, field_f, meta, dict(meta))
    return snapshot(env, field_e, field_f, annotated)


def apply_intervention(env, field_e, field_f, snap: Dict[str, Any], kind: str) -> Dict[str, Any]:
    """Scripted successor interaction. Does not change reward coefficients."""
    ma = load_backend()
    meta = dict(snap["meta"])
    restore(env, field_e, field_f, snap)
    _park(env)
    true = tuple(meta["true_cell"])
    false = tuple(meta["false_cell"])
    other = None
    entry = tuple(meta["entry"])
    for name in DIR_NAMES:
        dx, dy = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}[name]
        cell = (entry[0] + dx, entry[1] + dy)
        if cell != true and cell != false:
            other = cell
            break
    if kind == "rest_k":
        go_to(env, field_e, field_f, 0, true)
        dwell(env, field_e, field_f, EXPLOIT_STEPS, harvest=False, suppress=False)
    elif kind == "rest_long":
        go_to(env, field_e, field_f, 0, true)
        dwell(env, field_e, field_f, 40, harvest=False, suppress=False)
    elif kind == "harvest_k":
        go_to(env, field_e, field_f, 0, true)
        dwell(env, field_e, field_f, EXPLOIT_STEPS, harvest=True, suppress=False)
    elif kind == "harvest_long":
        go_to(env, field_e, field_f, 0, true)
        dwell(env, field_e, field_f, 40, harvest=True, suppress=False)
    elif kind == "reinforce":
        go_to(env, field_e, field_f, 0, true)
        dwell(env, field_e, field_f, 50, harvest=True, suppress=False)
    elif kind == "conflict":
        if other is None:
            raise RuntimeError("no third neighbour for the conflict intervention")
        go_to(env, field_e, field_f, 0, other)
        dwell(env, field_e, field_f, 50, harvest=True, suppress=False)
    elif kind == "recover":
        go_to(env, field_e, field_f, 0, true)
        dwell(env, field_e, field_f, EXPLOIT_STEPS, harvest=True, suppress=False)
        waited = 0
        while waited < WAIT_CAP and not eligible(cell_stats(env, *true)):
            _advance(env, field_e, field_f, [ma.REST] * env.n_agents)
            waited += 1
        meta["recover_waited"] = waited
    else:
        raise ValueError(kind)
    _park(env)
    # Resource equalization stays the pre-receiver control from the base snapshot
    # only when the intervention itself did not harvest. Harvest interventions
    # leave the depleted resource in place so the consequence is visible, then
    # equalize so the next receiver's ordinary channel still lacks a resource cue.
    env.resource[:] = float(env.initial_resource)
    meta = _annotate(env, field_e, field_f, meta, meta)
    meta["intervention"] = kind
    meta["depositor"] = "scheduled_plus_" + kind
    return snapshot(env, field_e, field_f, meta)


def concurrent_episode(env, field_e, field_f, snap: Dict[str, Any],
                       entry_policy: TwoHeadPolicy, flank_policy: TwoHeadPolicy,
                       condition: str, greedy: bool, rng: np.random.RandomState,
                       force_both_correct: bool = False) -> Dict[str, Any]:
    """Two agents, separate weights, same condition, simultaneous steps."""
    ma = load_backend()
    meta = snap["meta"]
    restore(env, field_e, field_f, snap)
    _park(env)
    env.pos[1] = tuple(meta["entry"])
    env.pos[2] = tuple(meta["flank"])
    perm = meta["perm"]
    obs1 = _channel(env, field_e, field_f, 1, condition, perm)
    obs2 = _channel(env, field_e, field_f, 2, condition, perm)
    if force_both_correct:
        d1 = int(meta["true_dir_index"])
        d2 = int(meta["flank_dir_index"])
        p1 = np.zeros(4); p1[d1] = 1.0
        p2 = np.zeros(4); p2[d2] = 1.0
    else:
        d1, p1 = entry_policy.sample(obs1, "dir", greedy, rng)
        d2, p2 = flank_policy.sample(obs2, "dir", greedy, rng)
    actions = [ma.REST] * env.n_agents
    actions[1] = _dir_action(d1)
    actions[2] = _dir_action(d2)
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
    obs1b = _channel(env, field_e, field_f, 1, condition, perm)
    obs2b = _channel(env, field_e, field_f, 2, condition, perm)
    if force_both_correct:
        e1, e2 = 1, 1
        pe1 = np.array([0.0, 1.0])
        pe2 = np.array([0.0, 1.0])
    else:
        e1, pe1 = entry_policy.sample(obs1b, "exploit", greedy, rng)
        e2, pe2 = flank_policy.sample(obs2b, "exploit", greedy, rng)
    a1 = ma.HARVEST if e1 == 0 else ma.REST
    a2 = ma.HARVEST if e2 == 0 else ma.REST
    ret1 = float(env.last_records[1]["total"])
    ret2 = float(env.last_records[2]["total"])
    for _ in range(EXPLOIT_STEPS):
        step = [ma.REST] * env.n_agents
        step[1] = a1
        step[2] = a2
        same = tuple(env.pos[1]) == tuple(env.pos[2])
        collided = collided or same
        _advance(env, field_e, field_f, step)
        ret1 += float(env.last_records[1]["total"])
        ret2 += float(env.last_records[2]["total"])
    return {
        "return_entry": ret1,
        "return_flank": ret2,
        "joint_return": ret1 + ret2,
        "collided": bool(collided),
        "direction_entry": int(d1),
        "direction_flank": int(d2),
        "exploit_entry": int(e1),
        "exploit_flank": int(e2),
        "obs_entry": obs1,
        "obs_flank": obs2,
        "obs_entry_arrival": obs1b,
        "obs_flank_arrival": obs2b,
        "pd_entry": np.asarray(p1),
        "pd_flank": np.asarray(p2),
        "pe_entry": np.asarray(pe1),
        "pe_flank": np.asarray(pe2),
        "layout_id": meta["layout_id"],
        "split": meta["split"],
        "condition": condition,
    }


def train_concurrent(env, field_e, field_f, snaps, epochs: int, seed: int, condition: str = "B"):
    entry_policy = TwoHeadPolicy(seed=seed)
    flank_policy = TwoHeadPolicy(seed=seed + 1009)
    if np.shares_memory(entry_policy.Wd, flank_policy.Wd):
        raise RuntimeError("concurrent policies share memory")
    rng = np.random.RandomState(seed + 3)
    usable = [s for s in snaps if s["meta"].get("valid") and s["meta"]["split"] == "train"]
    for _ in range(int(epochs)):
        order = rng.permutation(len(usable))
        for j in order:
            episode = concurrent_episode(
                env, field_e, field_f, usable[int(j)], entry_policy, flank_policy,
                condition, greedy=False, rng=rng,
            )
            entry_policy.update(
                episode["obs_entry"], episode["obs_entry_arrival"], episode["direction_entry"],
                episode["exploit_entry"], episode["pd_entry"], episode["pe_entry"],
                episode["return_entry"],
            )
            flank_policy.update(
                episode["obs_flank"], episode["obs_flank_arrival"], episode["direction_flank"],
                episode["exploit_flank"], episode["pd_flank"], episode["pe_flank"],
                episode["return_flank"],
            )
    return entry_policy, flank_policy
