"""Versioned Stage 5 harvest-capable privileged oracle and calibration runner.

The original Stage 4 PRIVILEGED_TARGET_ORACLE is preserved unchanged in
preflight/stage4_runner.py (navigate via privileged target coordinates, then REST;
mean total return 156.22, harvest 0).  This module defines the new Stage 5
harvest-capable oracle family for calibration only.  The oracle has explicit
privileges: target coordinates, target cell state, target resource, and horizon
step.  It is never used as a receiver input.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from preflight.common import init_production_backend
from preflight.scalar_observation_wrapper import (
    HARVEST,
    REST,
    MOVE_N,
    MOVE_S,
    MOVE_W,
    MOVE_E,
)
from .env_wrapper import (
    DWELL,
    HORIZON,
    TOTAL_STEPS,
    _get_ma_env,
    sender_action,
    step_towards,
    restore_env,
)


def oracle_action(policy: Dict[str, Any], env, target: Tuple[int, int],
                  harvest_count: int, steps_since_arrival: int, horizon_step: int) -> int:
    pos = tuple(env.pos[1])
    if pos != target:
        return step_towards(pos, target)
    kind = policy["kind"]
    if kind == "rest_only":
        return REST
    if kind == "harvest_always":
        return HARVEST
    if kind == "harvest_then_rest":
        return HARVEST if harvest_count < int(policy["k"]) else REST
    if kind == "periodic":
        period = int(policy["period"])
        width = int(policy["width"])
        return HARVEST if (steps_since_arrival % period) < width else REST
    if kind == "resource_threshold":
        th = float(policy["threshold"])
        res = float(env.resource[target[1], target[0]])
        return HARVEST if res >= th else REST
    if kind == "activation_threshold":
        th = float(policy["threshold"])
        st = env.grid.states[target]
        return HARVEST if float(st.activation) < th else REST
    raise ValueError(f"unknown oracle policy kind {kind!r}")


def run_oracle_episode(config: Dict[str, Any], distance: int,
                       snapshot: Dict[str, np.ndarray],
                       policy: Dict[str, Any], env_seed: int = 0) -> Dict[str, Any]:
    ma_env = _get_ma_env()
    env = ma_env.make_ma_env("A", seed=int(env_seed), max_steps=TOTAL_STEPS)
    target = tuple(int(x) for x in config["target"])
    start = tuple(int(x) for x in config[f"start_distance_{distance}"])
    park = tuple(int(x) for x in config["park"])
    restore_env(env, snapshot, target, start)

    harvest_count = 0
    steps_since_arrival = 0
    arrival_step = None
    total = survival = harvest_r = recovery = degradation = 0.0
    harvest_steps = 0
    at_target_steps = 0
    harvest_at_target_steps = 0
    harvest_at_usable_target_steps = 0
    harvest_at_target_reward = 0.0
    harvest_away_reward = 0.0
    eligible_steps = 0
    discovered = False
    first_discovery_step = None
    first_eligible_step = None
    first_arrival_step = None
    action_counts = {int(a): 0 for a in range(6)}
    target_A_hist = []
    target_M_hist = []
    target_D_hist = []
    target_usable_hist = []
    resource_target_hist = []
    reward_hist = []
    action_hist = []
    pos_hist = []
    total_yield = 0.0
    target_start_state = env.grid.states[target]
    initial_target_state = {
        "A": float(target_start_state.activation),
        "M": float(target_start_state.memory),
        "D": float(target_start_state.fieldDepth),
        "B": float(target_start_state.baseline),
        "S": float(target_start_state.structuralResistance),
    }
    initial_target_resource = float(env.resource[target[1], target[0]])

    for h in range(HORIZON):
        pre_pos_r = tuple(env.pos[1])
        if pre_pos_r == target and arrival_step is None:
            arrival_step = h + 1
            first_arrival_step = arrival_step
        if pre_pos_r != target:
            steps_since_arrival = 0
        else:
            if arrival_step is not None and h + 1 > arrival_step:
                steps_since_arrival += 1
        a_r = oracle_action(policy, env, target, harvest_count, steps_since_arrival, h + 1)
        a_s = sender_action(env.t, tuple(env.pos[0]), target, park)
        env.step([int(a_s), int(a_r)])
        post_pos_r = tuple(env.pos[1])
        post_pos_s = tuple(env.pos[0])
        rec = next(r for r in env.last_records if int(r["agent"]) == 1)
        st = env.grid.states[target]
        ta, tm, td, tb, ts = (float(st.activation), float(st.memory), float(st.fieldDepth),
                              float(st.baseline), float(st.structuralResistance))
        usable = bool(ta < 0.01 and tm > 0.1)
        at_target = bool(post_pos_r == target)
        if at_target and first_arrival_step is None:
            first_arrival_step = h + 1
            arrival_step = h + 1
        if at_target and usable and first_discovery_step is None:
            first_discovery_step = h + 1
            discovered = True
        if usable and first_eligible_step is None:
            first_eligible_step = h + 1
        if usable:
            eligible_steps += 1
        if at_target:
            at_target_steps += 1
        if int(a_r) == HARVEST:
            harvest_steps += 1
            harvest_count += 1
            if at_target:
                harvest_at_target_steps += 1
                harvest_at_target_reward += float(rec["harvest"])
                if usable:
                    harvest_at_usable_target_steps += 1
            else:
                harvest_away_reward += float(rec["harvest"])
            total_yield += float(rec["yield"])
        total += float(rec["total"])
        survival += float(rec["survival"])
        harvest_r += float(rec["harvest"])
        recovery += float(rec["recovery"])
        degradation += float(rec["degradation"])
        action_counts[int(a_r)] = action_counts.get(int(a_r), 0) + 1
        target_A_hist.append(ta)
        target_M_hist.append(tm)
        target_D_hist.append(td)
        target_usable_hist.append(usable)
        resource_target_hist.append(float(env.resource[target[1], target[0]]))
        reward_hist.append(float(rec["total"]))
        action_hist.append(int(a_r))
        pos_hist.append(list(post_pos_r))

    st_end = env.grid.states[target]
    final_target_state = {
        "A": float(st_end.activation), "M": float(st_end.memory),
        "D": float(st_end.fieldDepth), "B": float(st_end.baseline),
        "S": float(st_end.structuralResistance),
    }
    return {
        "config_id": config["id"],
        "distance": int(distance),
        "env_seed": int(env_seed),
        "policy": dict(policy),
        "total_reward": total,
        "survival_reward": survival,
        "harvest_reward": harvest_r,
        "recovery_reward": recovery,
        "degradation_reward": degradation,
        "harvest_steps": harvest_steps,
        "harvest_action_frequency": harvest_steps / float(HORIZON),
        "harvest_yield_total": total_yield,
        "harvest_at_target_steps": harvest_at_target_steps,
        "harvest_at_usable_target_steps": harvest_at_usable_target_steps,
        "harvest_at_target_reward": harvest_at_target_reward,
        "harvest_away_reward": harvest_away_reward,
        "at_target_steps": at_target_steps,
        "eligible_steps": eligible_steps,
        "discovered": discovered,
        "first_discovery_step": first_discovery_step,
        "first_eligible_step": first_eligible_step,
        "first_arrival_step": first_arrival_step,
        "initial_target_state": initial_target_state,
        "final_target_state": final_target_state,
        "target_state_change": {
            k: final_target_state[k] - initial_target_state[k] for k in initial_target_state
        },
        "initial_target_resource": initial_target_resource,
        "final_target_resource": float(env.resource[target[1], target[0]]),
        "target_resource_depletion": initial_target_resource - float(
            env.resource[target[1], target[0]]),
        "min_target_resource": float(np.min(resource_target_hist)),
        "max_target_A": float(np.max(target_A_hist)),
        "max_target_M": float(np.max(target_M_hist)),
        "action_counts": action_counts,
        "target_usable_steps": int(np.sum(target_usable_hist)),
        "target_A_trace": target_A_hist,
        "target_M_trace": target_M_hist,
        "target_D_trace": target_D_hist,
        "resource_target_trace": resource_target_hist,
        "reward_trace": reward_hist,
        "action_trace": action_hist,
        "position_trace": pos_hist,
    }


def candidate_policies() -> List[Dict[str, Any]]:
    """Pre-registered oracle candidate grid for Stage 5 calibration."""
    cands: List[Dict[str, Any]] = [
        {"name": "rest_only", "kind": "rest_only"},
        {"name": "harvest_always", "kind": "harvest_always"},
    ]
    for k in (50, 100, 150, 200, 225, 250, 275, 300, 350, 400, 500, 600):
        cands.append({"name": f"harvest_then_rest_k{k}",
                      "kind": "harvest_then_rest", "k": int(k)})
    for period, width in ((2, 1), (3, 1), (5, 1), (10, 1)):
        cands.append({"name": f"periodic_p{period}_w{width}",
                      "kind": "periodic", "period": int(period), "width": int(width)})
    for th in (10.0, 20.0, 40.0, 60.0):
        cands.append({"name": f"resource_threshold_{th:g}",
                      "kind": "resource_threshold", "threshold": float(th)})
    for th in (0.005, 0.01, 0.02):
        cands.append({"name": f"activation_threshold_{th:g}",
                      "kind": "activation_threshold", "threshold": float(th)})
    return cands
