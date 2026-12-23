"""Isolated Protocol A runner (single-cell physical/economic attribution).

Implements the frozen Protocol A design in
SINGLE_CELL_ATTRIBUTION_PROTOCOL.md and
manifests/protocol_A_single_cell_attribution.json.

IMPORTANT: This module is implementation-complete for a separately authorized
Stage 3 execution.  Preflight tests use synthetic/mocked environments only and
do not invoke `--execute` on A1..A8.
"""
from __future__ import annotations

import argparse
import json
import math
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from .common import (
    RESULTS_DIR,
    axis_first_path,
    init_production_backend,
    load_manifest,
    manhattan,
    step_towards,
    write_json,
)
from .scalar_observation_wrapper import (
    HARVEST,
    REST,
    MOVE_N,
    MOVE_S,
    MOVE_E,
    MOVE_W,
    LocalMGradientController,
    transform_utd_observation,
)
from .statistical_validation import (
    PRIMARY_A_ARMS,
    protocol_a_contrasts,
    protocol_a_gate,
)

MOVE_ACTIONS = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)
MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}

ARMS = (
    "HARVEST_IN_PLACE",
    "VACATED_TRACE",
    "SENDER_SUPPRESSED",
    "SELF_BUILD",
    "SCRAMBLED_TRACE",
    "LOCAL_M_GRADIENT_READER",
    "PRIVILEGED_TARGET_ORACLE",
    "NO_RECOVERY_CONTROL",
)
PRIMARY_ARMS = ("VACATED_TRACE", "HARVEST_IN_PLACE", "SELF_BUILD", "SENDER_SUPPRESSED")
DIAGNOSTIC_ARMS = ("SCRAMBLED_TRACE", "LOCAL_M_GRADIENT_READER",
                   "PRIVILEGED_TARGET_ORACLE", "NO_RECOVERY_CONTROL")
SUPPRESS_SENDER_ARMS = ("HARVEST_IN_PLACE", "SENDER_SUPPRESSED", "SELF_BUILD")
TIMELINE_EVENTS = (
    "last_sender_harvest",
    "sender_first_move_away",
    "confirmed_sender_departure",
    "receiver_first_movement",
    "receiver_arrival",
    "first_recovery_eligible_step",
    "first_recovery_reward",
    "last_recovery_eligible_step",
    "receiver_harvest_opportunity",
    "receiver_movement_cost",
    "receiver_waiting_cost",
)


def load_protocol_a_manifest() -> Dict:
    return load_manifest("protocol_A_single_cell_attribution.json")


def load_protocol_a_configs() -> Dict[str, Dict]:
    man = load_protocol_a_manifest()
    configs = {c["id"]: dict(c) for c in man["configurations"]}
    if sorted(configs) != [f"A{i}" for i in range(1, 9)]:
        raise ValueError("Protocol A manifest must define exactly A1..A8")
    return configs


def validate_config(config: Mapping[str, Any]) -> None:
    tx, ty = config["target"]
    sx, sy = config["start"]
    px, py = config["park"]
    for name, (x, y) in (("target", (tx, ty)), ("start", (sx, sy)), ("park", (px, py))):
        if not (0 <= int(x) < 32 and 0 <= int(y) < 32):
            raise ValueError(f"{name} outside 32x32 grid")
    if manhattan((sx, sy), (tx, ty)) != int(config["start_distance_manhattan"]):
        raise ValueError("start_distance_manhattan mismatch")
    if manhattan((px, py), (tx, ty)) != 12:
        raise ValueError("park must be Manhattan distance 12 from target")
    if int(config["D"]) <= 0 or int(config["horizon"]) <= 0:
        raise ValueError("D and horizon must be positive")
    if int(config["receiver_release_step"]) < 0:
        raise ValueError("receiver_release_step must be non-negative")
    if config["resource_condition"] not in ("standard", "target_zero"):
        raise ValueError("unknown resource_condition")


def _production_env_factory(max_steps: int, suppress_sender: bool):
    ma_env = init_production_backend()
    return ma_env.make_ma_env(
        "A", seed=0, max_steps=max_steps,
        suppress_agents=(0,) if suppress_sender else (),
    )


def _apply_resource_condition(env, config: Mapping[str, Any]) -> None:
    if config["resource_condition"] == "standard":
        env.resource[:, :] = float(env.initial_resource)
    elif config["resource_condition"] == "target_zero":
        env.resource[:, :] = float(env.initial_resource)
        tx, ty = config["target"]
        env.resource[int(ty), int(tx)] = 0.0
    else:
        raise ValueError(f"unknown resource condition {config['resource_condition']!r}")


def _step_towards(pos: Tuple[int, int], goal: Tuple[int, int]) -> int:
    x, y = int(pos[0]), int(pos[1])
    gx, gy = int(goal[0]), int(goal[1])
    if x < gx:
        return MOVE_E
    if x > gx:
        return MOVE_W
    if y < gy:
        return MOVE_S
    if y > gy:
        return MOVE_N
    return REST


def sender_action(step_index: int, sender_pos: Tuple[int, int],
                  config: Mapping[str, Any]) -> int:
    """Registered DwellThenLeave sender schedule (0-based step index)."""
    D = int(config["D"])
    if step_index < D:
        return HARVEST
    if tuple(sender_pos) != tuple(config["park"]):
        return _step_towards(sender_pos, tuple(config["park"]))
    return REST


def _get_obs(env, agent_idx: int) -> Optional[np.ndarray]:
    if hasattr(env, "_obs_single"):
        return np.asarray(env._obs_single(agent_idx), dtype=np.float32)
    if hasattr(env, "obs_for"):
        return np.asarray(env.obs_for(agent_idx), dtype=np.float32)
    if hasattr(env, "last_obs"):
        return np.asarray(env.last_obs[agent_idx], dtype=np.float32)
    return None


def _collision_flag(action: int, pre_pos: Tuple[int, int], post_pos: Tuple[int, int],
                    w: int, h: int) -> bool:
    if action not in MOVE_DELTA:
        return False
    dx, dy = MOVE_DELTA[action]
    proposed = (max(0, min(w - 1, pre_pos[0] + dx)),
                max(0, min(h - 1, pre_pos[1] + dy)))
    return tuple(post_pos) != proposed


class _ReceiverPolicy:
    def __init__(self, arm: str, config: Mapping[str, Any]):
        if arm not in ARMS:
            raise ValueError(f"unknown Protocol A arm {arm!r}")
        self.arm = arm
        self.config = dict(config)
        self.local_reader = LocalMGradientController()
        self.self_build_harvest_steps = 0
        self.scrambled_obs_seen = 0
        self.last_observation = None

    def reset(self):
        self.local_reader.reset()
        self.self_build_harvest_steps = 0
        self.scrambled_obs_seen = 0
        self.last_observation = None

    def act(self, env, step_index: int, release_global: int) -> int:
        if step_index < release_global:
            return REST
        arm = self.arm
        target = tuple(self.config["target"])
        if arm == "HARVEST_IN_PLACE":
            return HARVEST
        if arm in ("VACATED_TRACE", "SENDER_SUPPRESSED", "SCRAMBLED_TRACE",
                   "NO_RECOVERY_CONTROL", "PRIVILEGED_TARGET_ORACLE"):
            if arm == "SCRAMBLED_TRACE":
                obs = _get_obs(env, 1)
                if obs is not None:
                    self.last_observation = transform_utd_observation(obs, "SCRAMBLED")
                    self.scrambled_obs_seen += 1
            pos = tuple(env.pos[1])
            if pos != target:
                return _step_towards(pos, target)
            return REST
        if arm == "SELF_BUILD":
            pos = tuple(env.pos[1])
            if pos != target:
                return _step_towards(pos, target)
            if self.self_build_harvest_steps < int(self.config["D"]):
                self.self_build_harvest_steps += 1
                return HARVEST
            return REST
        if arm == "LOCAL_M_GRADIENT_READER":
            obs = _get_obs(env, 1)
            if obs is None:
                raise RuntimeError("LOCAL_M_GRADIENT_READER requires an observation interface")
            self.last_observation = np.asarray(obs, dtype=np.float32).copy()
            return self.local_reader.act(obs)
        raise ValueError(f"unhandled arm {arm!r}")


def _empty_components() -> Dict[str, float]:
    return {"total": 0.0, "survival": 0.0, "harvest": 0.0,
            "degradation": 0.0, "recovery": 0.0}


def _add_record(acc: Dict[str, float], rec: Mapping[str, Any]) -> None:
    for k in acc:
        acc[k] += float(rec.get(k, 0.0))


def run_arm(config: Mapping[str, Any], arm: str,
            env_factory: Optional[Callable[..., Any]] = None) -> Dict:
    """Run one arm of one configuration using the production environment path."""
    if arm not in ARMS:
        raise ValueError(f"unknown Protocol A arm {arm!r}")
    validate_config(config)
    D = int(config["D"])
    release_step = int(config["receiver_release_step"])
    horizon = int(config["horizon"])
    target = tuple(config["target"])
    start = tuple(config["start"])
    park = tuple(config["park"])
    release_global = D + release_step  # 0-based first free receiver step
    total_steps = release_global + horizon
    suppress = arm in SUPPRESS_SENDER_ARMS
    factory = env_factory or _production_env_factory
    env = factory(max_steps=total_steps, suppress_sender=suppress)
    env.reset()
    env.pos[0] = target
    env.pos[1] = start
    _apply_resource_condition(env, config)

    policy = _ReceiverPolicy(arm, config)
    policy.reset()

    receiver_window = _empty_components()
    sender_window = _empty_components()
    receiver_full = _empty_components()
    sender_full = _empty_components()
    timeline = {k: None for k in TIMELINE_EVENTS}
    harvest_opportunity_count = 0
    harvest_opportunity_yield_sum = 0.0
    movement_steps = 0
    movement_foregone_harvest_value = 0.0
    movement_actual_reward = 0.0
    waiting_rest_steps = 0
    waiting_actual_reward = 0.0
    waiting_foregone_harvest_value = 0.0
    first_recovery_reward_found = False
    first_recovery_eligible_step = None
    eligible_steps_in_window = 0
    last_recovery_eligible_step = None
    receiver_arrival = None
    receiver_first_movement = None
    sender_first_move_away = None
    last_sender_harvest = None
    receiver_positions: List[Tuple[int, int]] = []
    sender_positions: List[Tuple[int, int]] = []
    time_series = []

    for t in range(total_steps):
        pre_pos = [tuple(env.pos[0]), tuple(env.pos[1])]
        tx, ty = target
        pre_resource_target = float(env.resource[ty, tx])
        rx, ry = pre_pos[1]
        pre_resource_receiver = float(env.resource[ry, rx])
        pre_target_state = env.grid.states[target]
        pre_target = {
            "A": float(pre_target_state.activation),
            "M": float(pre_target_state.memory),
            "D": float(pre_target_state.fieldDepth),
            "B": float(pre_target_state.baseline),
            "S": float(pre_target_state.structuralResistance),
        }

        if t == release_global and arm == "HARVEST_IN_PLACE":
            env.pos[1] = target
            pre_pos[1] = target
            rx, ry = target
            pre_resource_receiver = float(env.resource[ry, rx])

        a_sender = sender_action(t, pre_pos[0], config)
        a_receiver = policy.act(env, t, release_global)

        # Pre-step receiver opportunity/cost accounting within the matched window.
        in_window = t >= release_global
        if in_window:
            if tuple(pre_pos[1]) == target and pre_resource_target > 0.0:
                harvest_opportunity_count += 1
                harvest_opportunity_yield_sum += min(float(env.harvest_yield), pre_resource_target)
            if a_receiver in MOVE_ACTIONS:
                movement_steps += 1
                if pre_resource_receiver > 0.0:
                    movement_foregone_harvest_value += min(float(env.harvest_yield),
                                                           pre_resource_receiver)

        env.step([a_sender, a_receiver])
        records = list(getattr(env, "last_records", []))
        rec_s = next((r for r in records if int(r["agent"]) == 0), None)
        rec_r = next((r for r in records if int(r["agent"]) == 1), None)
        if rec_s is None or rec_r is None:
            raise RuntimeError("production reward records missing for sender or receiver")
        post_pos = [tuple(env.pos[0]), tuple(env.pos[1])]
        sender_positions.append(post_pos[0])
        receiver_positions.append(post_pos[1])

        # Event timestamps (1-based step numbers).
        if a_sender == HARVEST:
            last_sender_harvest = t + 1
        if (sender_first_move_away is None and t >= D
                and a_sender in MOVE_ACTIONS and pre_pos[0] == target):
            sender_first_move_away = t + 1
        if (receiver_first_movement is None and in_window
                and a_receiver in MOVE_ACTIONS):
            receiver_first_movement = t + 1
        if receiver_arrival is None and in_window and post_pos[1] == target:
            receiver_arrival = t + 1

        target_state = env.grid.states[target]
        post_target = {
            "A": float(target_state.activation),
            "M": float(target_state.memory),
            "D": float(target_state.fieldDepth),
            "B": float(target_state.baseline),
            "S": float(target_state.structuralResistance),
        }
        eligible = bool(post_target["A"] < 0.01 and post_target["M"] > 0.1)
        if t >= D and eligible and first_recovery_eligible_step is None:
            first_recovery_eligible_step = t + 1
        if in_window and eligible:
            eligible_steps_in_window += 1
            last_recovery_eligible_step = t + 1

        if in_window:
            _add_record(receiver_window, rec_r)
            _add_record(sender_window, rec_s)
            positive_recovery = float(rec_r.get("recovery", 0.0)) > 0.0
            if positive_recovery and not first_recovery_reward_found:
                first_recovery_reward_found = True
                if timeline["first_recovery_reward"] is None:
                    timeline["first_recovery_reward"] = t + 1
            if a_receiver in MOVE_ACTIONS:
                movement_actual_reward += float(rec_r.get("total", 0.0))
            # REST waiting steps strictly before the first positive recovery reward.
            if (not first_recovery_reward_found) and (not positive_recovery) and a_receiver == REST:
                waiting_rest_steps += 1
                waiting_actual_reward += float(rec_r.get("total", 0.0))
                if pre_resource_receiver > 0.0:
                    waiting_foregone_harvest_value += min(float(env.harvest_yield),
                                                          pre_resource_receiver)
        _add_record(receiver_full, rec_r)
        _add_record(sender_full, rec_s)

        collision_s = _collision_flag(a_sender, pre_pos[0], post_pos[0], env.w, env.h)
        collision_r = _collision_flag(a_receiver, pre_pos[1], post_pos[1], env.w, env.h)
        time_series.append({
            "step": t + 1,
            "in_receiver_window": bool(in_window),
            "sender_pos": list(post_pos[0]),
            "receiver_pos": list(post_pos[1]),
            "sender_action": int(a_sender),
            "receiver_action": int(a_receiver),
            "target_A": post_target["A"],
            "target_M": post_target["M"],
            "target_D": post_target["D"],
            "target_B": post_target["B"],
            "target_S": post_target["S"],
            "resource_at_target": float(env.resource[ty, tx]),
            "receiver_reward_total": float(rec_r.get("total", 0.0)),
            "receiver_reward_survival": float(rec_r.get("survival", 0.0)),
            "receiver_reward_harvest": float(rec_r.get("harvest", 0.0)),
            "receiver_reward_recovery": float(rec_r.get("recovery", 0.0)),
            "receiver_reward_degradation": float(rec_r.get("degradation", 0.0)),
            "receiver_recovery_eligible": bool(rec_r.get("recovery_eligible", eligible)),
            "collision_sender": bool(collision_s),
            "collision_receiver": bool(collision_r),
            "receiver_obs_scrambled": bool(arm == "SCRAMBLED_TRACE"
                                           and policy.last_observation is not None),
        })

    # confirmed_sender_departure: first step after which sender stays off target.
    confirmed_departure = None
    for idx in range(len(sender_positions)):
        if sender_positions[idx] != target and all(p != target for p in sender_positions[idx:]):
            confirmed_departure = idx + 1
            break

    timeline.update({
        "last_sender_harvest": last_sender_harvest,
        "sender_first_move_away": sender_first_move_away,
        "confirmed_sender_departure": confirmed_departure,
        "receiver_first_movement": receiver_first_movement,
        "receiver_arrival": receiver_arrival,
        "first_recovery_eligible_step": first_recovery_eligible_step,
        "first_recovery_reward": timeline["first_recovery_reward"],
        "last_recovery_eligible_step": last_recovery_eligible_step,
        "receiver_harvest_opportunity": {
            "steps_at_target_with_resource_gt_0": harvest_opportunity_count,
            "summed_potential_yield": float(harvest_opportunity_yield_sum),
        },
        "receiver_movement_cost": {
            "movement_steps": int(movement_steps),
            "foregone_harvest_yield": float(movement_foregone_harvest_value),
            "foregone_harvest_reward": float(movement_foregone_harvest_value),
            "actual_reward_on_movement_steps": float(movement_actual_reward),
            "definition": "receiver movement steps in window and foregone harvest yield/reward at origin relative to staying",
        },
        "receiver_waiting_cost": {
            "rest_steps_before_first_recovery_reward": int(waiting_rest_steps),
            "actual_reward_on_waiting_rest_steps": float(waiting_actual_reward),
            "foregone_harvest_reward_vs_harvest": float(waiting_foregone_harvest_value),
            "definition": "receiver REST steps in window strictly before first positive recovery reward; reward relative to harvesting at the same cell",
        },
    })

    receiver_total = float(receiver_window["total"])
    result = {
        "artifact": "PROTOCOL_A_ARM_RUN",
        "classification": "DESIGN_PROPOSAL",
        "evidence_label": "DESIGN PROPOSAL",
        "config_id": config.get("id"),
        "arm": arm,
        "is_primary_arm": arm in PRIMARY_ARMS,
        "is_diagnostic_arm": arm in DIAGNOSTIC_ARMS,
        "diagnostic_only": arm in DIAGNOSTIC_ARMS,
        "suppress_sender_impulse": bool(suppress),
        "receiver_return": receiver_total,
        "receiver_components": receiver_window,
        "sender_return_receiver_window": sender_window,
        "receiver_return_full_episode": float(receiver_full["total"]),
        "sender_return_full_episode": float(sender_full["total"]),
        "receiver_window_start_step_1based": release_global + 1,
        "receiver_window_end_step_1based": total_steps,
        "receiver_window_steps": horizon,
        "eligible_steps_in_window": int(eligible_steps_in_window),
        "timeline_events": timeline,
        "time_series": time_series,
        "oracle_diagnostic_only": bool(arm == "PRIVILEGED_TARGET_ORACLE"),
        "local_reader_diagnostic_only": bool(arm == "LOCAL_M_GRADIENT_READER"),
        "scrambled_obs_seen": int(policy.scrambled_obs_seen),
        "no_recovery_counterfactual": (
            float(receiver_total - receiver_window["recovery"])
            if arm == "NO_RECOVERY_CONTROL" else None
        ),
    }
    return result


def classify_invalid_run(config: Mapping[str, Any], primary_result: Mapping[str, Any]) -> List[str]:
    """Frozen invalid-run conditions for a configuration's primary arm."""
    reasons: List[str] = []
    D = int(config["D"])
    deadline = D + 1  # registered immediate move-away step after D dwell steps
    timeline = primary_result["timeline_events"]
    departure = timeline.get("confirmed_sender_departure")
    if departure is None or int(departure) > deadline:
        reasons.append("sender_failed_to_vacate_by_deadline")
    if timeline.get("receiver_arrival") is None:
        reasons.append("receiver_cannot_reach_target_in_primary_arm")
    if timeline.get("last_recovery_eligible_step") is None or \
            int(primary_result.get("eligible_steps_in_window", 0)) == 0:
        reasons.append("target_not_recovery_eligible_within_horizon")
    return reasons


def evaluate_configuration(config: Mapping[str, Any],
                           env_factory: Optional[Callable[..., Any]] = None) -> Dict:
    """Run all eight arms for one configuration and compute Protocol A contrasts."""
    arm_results = {}
    for arm in ARMS:
        arm_results[arm] = run_arm(config, arm, env_factory=env_factory)
    returns = {arm: arm_results[arm]["receiver_return"] for arm in PRIMARY_ARMS}
    invalid_reasons = classify_invalid_run(config, arm_results["VACATED_TRACE"])
    contrast = protocol_a_contrasts(returns, invalid_reasons)
    return {
        "artifact": "PROTOCOL_A_CONFIG_EVALUATION",
        "classification": "DESIGN_PROPOSAL",
        "evidence_label": "DESIGN PROPOSAL",
        "config_id": config.get("id"),
        "arm_results": arm_results,
        "primary_returns": returns,
        "contrasts": contrast,
        "invalid_reasons": invalid_reasons,
        "valid": bool(contrast["valid"]),
        "success": bool(contrast["success"]),
        "diagnostic_arms_separate": True,
        "no_recovery_counterfactual": arm_results["NO_RECOVERY_CONTROL"]["no_recovery_counterfactual"],
    }


def main():
    parser = argparse.ArgumentParser(description="Protocol A runner (Stage 3 execution gate)")
    parser.add_argument("--execute", action="store_true",
                        help="required explicit flag to execute a frozen configuration")
    parser.add_argument("--config", default=None, help="configuration id A1..A8")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    configs = load_protocol_a_configs()
    if not args.execute:
        print(json.dumps({"status": "DRY_RUN_NO_CONFIGURATION_EXECUTED",
                          "configs": sorted(configs)}, indent=2))
        return
    if args.config not in configs:
        raise SystemExit("--config must be one of A1..A8 with --execute")
    res = evaluate_configuration(configs[args.config])
    out = args.out or str(RESULTS_DIR / f"protocol_a_{args.config}.json")
    write_json(out, res)
    print("wrote", out)


if __name__ == "__main__":
    main()
