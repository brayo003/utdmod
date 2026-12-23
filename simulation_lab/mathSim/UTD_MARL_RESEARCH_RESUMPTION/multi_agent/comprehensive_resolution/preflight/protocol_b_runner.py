"""Isolated Protocol B four-generation turnover runner.

Implements FOUR_GENERATION_INHERITANCE_PROTOCOL.md,
TURNOVER_HANDOVER_STATE_SPEC.md and
manifests/protocol_B_four_generation_inheritance.json.

Handover mechanics delegate to the frozen `scripts/turnover_handover.py`
wrapper.  The production environment is never modified.  Preflight tests use
synthetic configurations and short deterministic fixtures; the actual frozen
B1..B8 configurations are never executed here.
"""
from __future__ import annotations

import argparse
import json
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

import numpy as np

from .common import (
    RESULTS_DIR,
    init_production_backend,
    load_manifest,
    manhattan,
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
)
from .statistical_validation import (
    protocol_b_decomposition,
    protocol_b_gate,
    protocol_b_unit_result,
    relative_effect,
)

# Frozen handover wrapper (existing Stage 2 artifact; not modified).
import turnover_handover as th

GENERATIONS = 4
STEPS_PER_GENERATION = 400
ARMS = ("INHERITANCE", "RESET")
CONTROLLERS = ("T1_primary_scripted", "T2_secondary_local_reader")
RESOURCE_TREATMENTS = ("preserve", "reset")
STATE_ATTRS = tuple(th.STATE_ATTRS)
assert len(STATE_ATTRS) == 13


def load_protocol_b_manifest() -> Dict:
    return load_manifest("protocol_B_four_generation_inheritance.json")


def load_protocol_b_configs() -> Dict[str, Dict]:
    man = load_protocol_b_manifest()
    configs = {c["id"]: dict(c) for c in man["configurations"]}
    if sorted(configs) != [f"B{i}" for i in range(1, 9)]:
        raise ValueError("Protocol B manifest must define exactly B1..B8")
    return configs


def validate_config(config: Mapping[str, Any]) -> None:
    tx, ty = config["target"]
    sx, sy = config["spawn_start"]
    px, py = config["park"]
    for name, (x, y) in (("target", (tx, ty)), ("spawn_start", (sx, sy)), ("park", (px, py))):
        if not (0 <= int(x) < 32 and 0 <= int(y) < 32):
            raise ValueError(f"{name} outside 32x32 grid")
    if manhattan((sx, sy), (tx, ty)) != int(config["start_distance_manhattan"]):
        raise ValueError("start_distance_manhattan mismatch")
    if manhattan((px, py), (tx, ty)) != 12:
        raise ValueError("park must be Manhattan distance 12 from target")
    if config["resource_condition"] not in ("standard", "target_zero"):
        raise ValueError("unknown resource_condition")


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


def _apply_resource_condition(env, config: Mapping[str, Any]) -> None:
    if config["resource_condition"] == "standard":
        env.resource[:, :] = float(env.initial_resource)
    elif config["resource_condition"] == "target_zero":
        env.resource[:, :] = float(env.initial_resource)
        tx, ty = config["target"]
        env.resource[int(ty), int(tx)] = 0.0
    else:
        raise ValueError(f"unknown resource condition {config['resource_condition']!r}")


def _production_env_factory(max_steps: int):
    ma_env = init_production_backend()
    return ma_env.make_ma_env("A", seed=0, max_steps=max_steps)


def _get_obs(env, agent_idx: int) -> Optional[np.ndarray]:
    if hasattr(env, "_obs_single"):
        return np.asarray(env._obs_single(agent_idx), dtype=np.float32)
    if hasattr(env, "obs_for"):
        return np.asarray(env.obs_for(agent_idx), dtype=np.float32)
    return None


class T1PrimaryScriptedController:
    """Mechanistic privileged scripted controller (NOT deployable discovery)."""

    deployable = False
    uses_target_coordinates = True

    def __init__(self, config: Mapping[str, Any], generation: int, active_idx: int):
        self.config = dict(config)
        self.generation = int(generation)
        self.active_idx = int(active_idx)
        self.target = tuple(self.config["target"])
        self.mode = None
        if self.generation == 0:
            self.mode = "builder_harvest"
        else:
            st = None  # env state inspected on first act() call / at initialization
        self._initialized = self.generation == 0

    def _classify(self, env) -> None:
        st = env.grid.states[self.target]
        if float(st.activation) < 0.01 and float(st.memory) > 0.1:
            self.mode = "route_rest"
        elif float(st.memory) > 0.1:
            self.mode = "wait_harvest"
        else:
            self.mode = "route_harvest"
        self._initialized = True

    def act(self, env, active_idx: int) -> int:
        if self.generation == 0:
            return HARVEST
        if not self._initialized:
            self._classify(env)
        if self.mode == "wait_harvest":
            st = env.grid.states[self.target]
            if float(st.activation) < 0.01 and float(st.memory) > 0.1:
                self.mode = "route_rest"
            else:
                return HARVEST  # harvest at spawn/current cell while waiting
        pos = tuple(env.pos[active_idx])
        if pos != self.target:
            return _step_towards(pos, self.target)
        if self.mode == "route_rest":
            return REST
        if self.mode == "route_harvest":
            return HARVEST
        return HARVEST


class T2SecondaryLocalReaderController:
    """Deployable controller using only the five-cell local observation block."""

    deployable = True
    uses_target_coordinates = False

    def __init__(self, config: Mapping[str, Any], generation: int, active_idx: int):
        self.config = dict(config)
        self.generation = int(generation)
        self.active_idx = int(active_idx)
        self.local_reader = LocalMGradientController()
        self.observations_seen = 0

    def act(self, env, active_idx: int) -> int:
        if self.generation == 0:
            return HARVEST  # registered generation-0 builder schedule
        obs = _get_obs(env, active_idx)
        if obs is None:
            raise RuntimeError("T2 requires the five-cell local observation interface")
        self.observations_seen += 1
        return self.local_reader.act(obs)


def make_controller(name: str, config: Mapping[str, Any], generation: int, active_idx: int):
    if name == "T1_primary_scripted":
        return T1PrimaryScriptedController(config, generation, active_idx)
    if name == "T2_secondary_local_reader":
        return T2SecondaryLocalReaderController(config, generation, active_idx)
    raise ValueError(f"unknown controller {name!r}")


def _empty_components() -> Dict[str, float]:
    return {"total": 0.0, "survival": 0.0, "harvest": 0.0,
            "degradation": 0.0, "recovery": 0.0}


def _add(acc: Dict[str, float], rec: Mapping[str, Any]) -> None:
    for k in acc:
        acc[k] += float(rec.get(k, 0.0))


def _handover_summary(env, target: Tuple[int, int]) -> Dict:
    tx, ty = target
    st = env.grid.states[target]
    fields = {name: float(getattr(st, name)) for name in STATE_ATTRS}
    radial = {}
    for r in range(0, 4):
        vals = []
        for y in range(env.h):
            for x in range(env.w):
                if abs(x - tx) + abs(y - ty) == r:
                    vals.append(float(env.grid.states[(x, y)].memory))
        if vals:
            radial[str(r)] = float(np.mean(vals))
    return {
        "target_fields_13": fields,
        "target_A": fields["activation"],
        "target_M": fields["memory"],
        "target_D": fields["fieldDepth"],
        "target_B": fields["baseline"],
        "target_S": fields["structuralResistance"],
        "recovery_eligible": bool(fields["activation"] < 0.01 and fields["memory"] > 0.1),
        "radial_M_means_0_to_3": radial,
        "resource_sum": float(np.sum(env.resource)),
    }


def run_generation(env, active_idx: int, controller, steps: int) -> Dict:
    """Run one generation; active agent acts, parked agent is forced REST."""
    parked_idx = 1 - active_idx
    active = _empty_components()
    parked = _empty_components()
    active_actions = []
    parked_actions = []
    for _ in range(int(steps)):
        a = int(controller.act(env, active_idx))
        acts = [REST, REST]
        acts[active_idx] = a
        env.step(acts)
        records = list(getattr(env, "last_records", []))
        rec_a = next((r for r in records if int(r["agent"]) == active_idx), None)
        rec_p = next((r for r in records if int(r["agent"]) == parked_idx), None)
        if rec_a is None or rec_p is None:
            raise RuntimeError("missing production reward records in generation")
        _add(active, rec_a)
        _add(parked, rec_p)
        active_actions.append(int(rec_a.get("action", a)))
        parked_actions.append(int(rec_p.get("action", acts[parked_idx])))
    return {
        "active": active,
        "parked": parked,
        "active_actions": active_actions,
        "parked_actions": parked_actions,
        "parked_forced_rest": all(x == REST for x in parked_actions),
    }


def run_arm(config: Mapping[str, Any], arm: str, controller_name: str,
            resource_treatment: str = "preserve",
            env_factory: Optional[Callable[..., Any]] = None,
            generations: int = GENERATIONS,
            steps_per_generation: int = STEPS_PER_GENERATION) -> Dict:
    """Run one four-generation arm.  Resource treatment is always shared across arms."""
    if arm not in ARMS:
        raise ValueError(f"unknown Protocol B arm {arm!r}")
    if controller_name not in CONTROLLERS:
        raise ValueError(f"unknown controller {controller_name!r}")
    if resource_treatment not in RESOURCE_TREATMENTS:
        raise ValueError(f"unknown resource treatment {resource_treatment!r}")
    validate_config(config)
    target = tuple(config["target"])
    spawn = tuple(config["spawn_start"])
    park = tuple(config["park"])
    factory = env_factory or _production_env_factory
    env = factory(max_steps=steps_per_generation)
    env.reset()
    env.pos[0] = target
    env.pos[1] = park
    _apply_resource_condition(env, config)
    env.t = 0
    if hasattr(env, "last_records"):
        env.last_records = []

    per_gen_records = []
    handover_states = []
    controller_metadata = []
    total_active = _empty_components()
    total_parked = _empty_components()

    for g in range(int(generations)):
        active_idx = g % 2
        parked_idx = 1 - active_idx
        if g == 0:
            env.pos[active_idx] = target
            env.pos[parked_idx] = park
            env.t = 0
            if hasattr(env, "last_records"):
                env.last_records = []
        else:
            # Only substrate preservation/reset differs by arm; every other
            # handover state is produced by the same call in both arms.
            th.apply_handover(
                env,
                arm="inherit" if arm == "INHERITANCE" else "reset",
                reset_resource=(resource_treatment == "reset"),
                active_idx=active_idx,
                parked_idx=parked_idx,
                spawn_pos=spawn,
                park_pos=park,
            )
            handover_states.append({
                "boundary": f"g{g - 1}->g{g}",
                "arm": arm,
                "active_idx": active_idx,
                "parked_idx": parked_idx,
                "state_after_handover": _handover_summary(env, target),
            })
        controller = make_controller(controller_name, config, g, active_idx)
        gen = run_generation(env, active_idx, controller, steps_per_generation)
        if not gen["parked_forced_rest"]:
            raise RuntimeError("parked agent was not forced REST")
        per_gen_records.append({
            "generation": g,
            "active_idx": active_idx,
            "parked_idx": parked_idx,
            "active": gen["active"],
            "parked": gen["parked"],
            "active_actions": gen["active_actions"],
            "parked_actions": gen["parked_actions"],
            "parked_forced_rest": gen["parked_forced_rest"],
            "end_state": _handover_summary(env, target),
        })
        controller_metadata.append({
            "generation": g,
            "controller": controller_name,
            "deployable": bool(getattr(controller, "deployable", False)),
            "uses_target_coordinates": bool(getattr(controller, "uses_target_coordinates", False)),
            "fresh_instance": True,
            "observations_seen": int(getattr(controller, "observations_seen", 0)),
        })
        for k in total_active:
            total_active[k] += gen["active"][k]
            total_parked[k] += gen["parked"][k]

    decomposition = protocol_b_decomposition(per_gen_records)
    result = {
        "artifact": "PROTOCOL_B_ARM_RUN",
        "classification": "DESIGN_PROPOSAL",
        "evidence_label": "DESIGN PROPOSAL",
        "config_id": config.get("id"),
        "arm": arm,
        "controller": controller_name,
        "resource_treatment": resource_treatment,
        "generations": int(generations),
        "steps_per_generation": int(steps_per_generation),
        "total_steps": int(generations * steps_per_generation),
        "primary_W": float(decomposition["primary_W_active_only"]),
        "all_agent_W_including_parked": float(decomposition["all_agent_W_including_parked"]),
        "parked_total": float(decomposition["parked_total"]),
        "decomposition": decomposition,
        "per_generation": per_gen_records,
        "handover_states": handover_states,
        "controller_metadata": controller_metadata,
        "continuous_reward_accounting": True,
        "fresh_controller_per_generation": True,
        "parked_excluded_from_primary_W": True,
    }
    return result


def evaluate_configuration(config: Mapping[str, Any],
                           controller_name: str = "T1_primary_scripted",
                           resource_treatment: str = "preserve",
                           env_factory: Optional[Callable[..., Any]] = None,
                           generations: int = GENERATIONS,
                           steps_per_generation: int = STEPS_PER_GENERATION) -> Dict:
    """Run matched INHERITANCE/RESET pair and compute ΔW and unit outcome."""
    if resource_treatment not in RESOURCE_TREATMENTS:
        raise ValueError("resource treatment must be 'preserve' or 'reset'")
    arm_results = {}
    invalid_reasons = []
    for arm in ARMS:
        try:
            arm_results[arm] = run_arm(
                config, arm, controller_name, resource_treatment=resource_treatment,
                env_factory=env_factory, generations=generations,
                steps_per_generation=steps_per_generation,
            )
        except Exception as exc:  # failures are reported, never silently dropped
            invalid_reasons.append(f"{arm}_run_failed:{type(exc).__name__}:{exc}")
            arm_results[arm] = {
                "artifact": "PROTOCOL_B_ARM_RUN",
                "arm": arm,
                "error": f"{type(exc).__name__}: {exc}",
                "primary_W": None,
            }
    valid = len(invalid_reasons) == 0
    if valid:
        w_inh = float(arm_results["INHERITANCE"]["primary_W"])
        w_res = float(arm_results["RESET"]["primary_W"])
        unit = protocol_b_unit_result(config.get("id"), w_inh, w_res,
                                      valid=True, invalid_reasons=[])
    else:
        w_inh = arm_results["INHERITANCE"].get("primary_W")
        w_res = arm_results["RESET"].get("primary_W")
        unit = {
            "config_id": config.get("id"),
            "W_inherit": w_inh,
            "W_reset": w_res,
            "delta_W_inherit": None,
            "relative_effect": None,
            "practical_margin": None,
            "margin_met": False,
            "valid": False,
            "invalid_reasons": invalid_reasons,
            "unit_success": False,
        }
    return {
        "artifact": "PROTOCOL_B_CONFIG_EVALUATION",
        "classification": "DESIGN_PROPOSAL",
        "evidence_label": "DESIGN PROPOSAL",
        "config_id": config.get("id"),
        "controller": controller_name,
        "resource_treatment": resource_treatment,
        "resource_treatment_applied_to_both_arms": True,
        "arm_results": arm_results,
        "unit_result": unit,
        "valid": bool(unit["valid"]),
        "invalid_reasons": invalid_reasons,
    }


def main():
    parser = argparse.ArgumentParser(description="Protocol B runner (Stage 3 execution gate)")
    parser.add_argument("--execute", action="store_true",
                        help="required explicit flag to execute a frozen configuration")
    parser.add_argument("--config", default=None, help="configuration id B1..B8")
    parser.add_argument("--controller", default="T1_primary_scripted", choices=CONTROLLERS)
    parser.add_argument("--resource-treatment", default="preserve", choices=RESOURCE_TREATMENTS)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    configs = load_protocol_b_configs()
    if not args.execute:
        print(json.dumps({"status": "DRY_RUN_NO_CONFIGURATION_EXECUTED",
                          "configs": sorted(configs),
                          "controllers": list(CONTROLLERS),
                          "resource_treatments": list(RESOURCE_TREATMENTS)}, indent=2))
        return
    if args.config not in configs:
        raise SystemExit("--config must be one of B1..B8 with --execute")
    res = evaluate_configuration(configs[args.config], controller_name=args.controller,
                                 resource_treatment=args.resource_treatment)
    out = args.out or str(RESULTS_DIR / f"protocol_b_{args.config}.json")
    write_json(out, res)
    print("wrote", out)


if __name__ == "__main__":
    main()
