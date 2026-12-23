"""Stage 4 Gate B autonomous-discovery runner (production environment).

Implements the frozen Stage 4 execution manifest:
  * 8 registered configurations x distances 3 and 6 x 4 controller seeds = 32
    independent units per distance per arm.
  * Production `make_ma_env("A", seed=0, max_steps=1200)`; no production changes.
  * Sender DwellThenLeave schedule (HARVEST 400 at target, move to park, REST).
  * Receiver released at global step 401 with an 800-step horizon.
  * Deployable UTD observation arms RAW, LOG, M_ONLY, B_ONLY, A_ONLY, D_ONLY;
    BLIND reference; scalar RAW, LOG, BLIND, SCRAMBLED; privileged target oracle
    diagnostic-only.
  * Observation-only OD-LGS controller (frozen in the manifest); no training.

Raw per-episode arrays are written to results/stage4_raw/ and per-unit records
are returned to the master process for aggregation.  Main discovery runs use the
production environment directly (no replay substitution).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .common import (
    RESULTS_DIR,
    MANIFESTS_DIR,
    init_production_backend,
    load_manifest,
    manhattan,
    write_json,
)
from .scalar_field import ScalarField, DELTA, DIFFUSION, DECAY
from .scalar_observation_wrapper import (
    HARVEST,
    REST,
    MOVE_N,
    MOVE_S,
    MOVE_E,
    MOVE_W,
    NEIGHBOUR_ACTIONS,
    scalar_observation_from_env,
    transform_scalar_observation,
    transform_utd_observation,
)

MOVE_ACTIONS = (MOVE_N, MOVE_S, MOVE_W, MOVE_E)
MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}

UTD_DEPLOYABLE = ("RAW", "LOG", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY")
UTD_ARMS = UTD_DEPLOYABLE + ("BLIND",)
SCALAR_COMPARISON = ("SCALAR_RAW", "SCALAR_LOG", "SCALAR_BLIND")
SCALAR_DIAGNOSTIC = ("SCALAR_SCRAMBLED",)
SCALAR_ARMS = SCALAR_COMPARISON + SCALAR_DIAGNOSTIC
ORACLE_ARM = "PRIVILEGED_TARGET_ORACLE"
ALL_ARMS = UTD_ARMS + SCALAR_ARMS + (ORACLE_ARM,)
SCALAR_ARM_SET = set(SCALAR_ARMS)

HORIZON = 800
DWELL = 400
TOTAL_STEPS = DWELL + HORIZON
POTENTIAL_THRESHOLD = 0.0
GRADIENT_EPS = 1e-12
RNG_BASE = 940000


def load_stage4_manifest() -> Dict:
    with open(MANIFESTS_DIR / "stage4_execution_manifest.json", "r", encoding="utf-8") as f:
        return json.load(f)


def configs_by_id(manifest: Optional[Dict] = None) -> Dict[str, Dict]:
    man = manifest or load_stage4_manifest()
    return {c["id"]: c for c in man["configurations"]}


def controller_seed(config_index: int, distance: int, seed_index: int) -> int:
    return int(RNG_BASE + 1000 * int(config_index) + 10 * int(distance) + int(seed_index))


def unit_id(config_id: str, distance: int, seed_index: int) -> str:
    return f"{config_id}_d{distance}_s{seed_index}"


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


def sender_action(step_index: int, sender_pos: Tuple[int, int], target: Tuple[int, int],
                  park: Tuple[int, int]) -> int:
    """Registered DwellThenLeave sender schedule (0-based global step)."""
    if step_index < DWELL:
        return HARVEST
    if tuple(sender_pos) != tuple(park):
        return _step_towards(tuple(sender_pos), tuple(park))
    return REST


def _collision_flag(action: int, pre_pos: Tuple[int, int], post_pos: Tuple[int, int],
                    w: int, h: int) -> bool:
    if action not in MOVE_DELTA:
        return False
    dx, dy = MOVE_DELTA[action]
    proposed = (max(0, min(w - 1, pre_pos[0] + dx)),
                max(0, min(h - 1, pre_pos[1] + dy)))
    return tuple(post_pos) != proposed


class ODLGSController:
    """Frozen Observation-Driven Local Gradient-and-Search controller.

    Uses only the transformed observation vector (never target, sender, or
    global state).  Potential is the per-cell sum of available substrate
    channels: five UTD channels for RAW/LOG, the named channel for *_ONLY,
    scalar P for scalar arms, zero for BLIND.  If signal is absent it performs
    a uniform random walk over the four movement actions; otherwise it ascends
    the local potential gradient or RESTs at a local maximum.
    """

    def __init__(self, arm: str, seed: int):
        if arm not in ALL_ARMS:
            raise ValueError(f"unknown arm {arm!r}")
        self.arm = arm
        self.is_scalar = arm in SCALAR_ARM_SET
        self.transform_arm = (arm[len("SCALAR_"):] if arm.startswith("SCALAR_") else arm)
        self.rng = np.random.RandomState(int(seed))
        self.seed = int(seed)

    def potential_from_obs(self, obs: np.ndarray) -> np.ndarray:
        o = np.asarray(obs, dtype=np.float64)
        if self.is_scalar:
            if o.shape != (12,):
                raise ValueError(f"scalar observation shape {o.shape}")
            blocks = o[:10].reshape(5, 2)
            return blocks[:, 0]
        if o.shape != (32,):
            raise ValueError(f"UTD observation shape {o.shape}")
        blocks = o[:30].reshape(5, 6)
        return blocks[:, :5].sum(axis=1)

    def act_from_potential(self, potential: np.ndarray) -> Tuple[int, Dict[str, Any]]:
        pot = np.asarray(potential, dtype=np.float64)
        max_pot = float(np.max(pot))
        if max_pot <= POTENTIAL_THRESHOLD:
            idx = int(self.rng.randint(0, 4))
            action = int(MOVE_ACTIONS[idx])
            return action, {
                "mode": "random_search",
                "signal_max": max_pot,
                "signal_self": float(pot[0]),
                "best_diff": 0.0,
            }
        diffs = pot[1:] - pot[0]
        best_val = float(np.max(diffs))
        if best_val > GRADIENT_EPS:
            candidates = [i for i in range(4) if abs(float(diffs[i]) - best_val) <= 1e-15]
            if len(candidates) > 1:
                pick = int(self.rng.randint(0, len(candidates)))
                idx = candidates[pick]
            else:
                idx = candidates[0]
            action = int(NEIGHBOUR_ACTIONS[idx])
            return action, {
                "mode": "gradient_ascent",
                "signal_max": max_pot,
                "signal_self": float(pot[0]),
                "best_diff": best_val,
            }
        return int(REST), {
            "mode": "latch_rest",
            "signal_max": max_pot,
            "signal_self": float(pot[0]),
            "best_diff": best_val,
        }


def _get_raw_obs(env, agent_idx: int = 1) -> np.ndarray:
    if hasattr(env, "_obs_single"):
        return np.asarray(env._obs_single(agent_idx), dtype=np.float32)
    raise RuntimeError("production env does not expose _obs_single")


def run_episode(config: Dict, distance: int, arm: str, seed_index: int,
                raw_dir: Path) -> Dict:
    """Run one production episode and write raw arrays; return summary record."""
    ma_env = init_production_backend()
    target = tuple(int(x) for x in config["target"])
    start = tuple(int(x) for x in config[f"start_distance_{distance}"])
    park = tuple(int(x) for x in config["park"])
    config_index = int(str(config["id"])[1:])
    cseed = controller_seed(config_index, distance, seed_index)
    uid = unit_id(config["id"], distance, seed_index)

    env = ma_env.make_ma_env("A", seed=0, max_steps=TOTAL_STEPS)
    env.reset()
    env.pos[0] = target
    env.pos[1] = start

    is_scalar = arm in SCALAR_ARM_SET
    sf = ScalarField(env.h, env.w) if is_scalar else None
    controller = ODLGSController(arm, cseed) if arm != ORACLE_ARM else None

    # Per-horizon arrays
    obs_trans = []
    obs_raw = []
    sender_pos = []
    receiver_pos = []
    sender_actions = []
    receiver_actions = []
    receiver_reward_total = []
    receiver_reward_survival = []
    receiver_reward_harvest = []
    receiver_reward_recovery = []
    receiver_reward_degradation = []
    receiver_collision = []
    sender_collision = []
    receiver_at_target = []
    target_usable = []
    target_A = []
    target_M = []
    target_D = []
    target_B = []
    target_S = []
    target_P = []
    receiver_effective_move = []
    receiver_move_attempt = []
    receiver_dist_to_target = []
    controller_mode = []
    controller_signal_self = []
    controller_signal_max = []
    controller_best_diff = []

    # Running metrics
    discovered = False
    first_discovery_global_step = None
    first_discovery_horizon_step = None
    first_target_occupancy_global_step = None
    first_target_occupancy_horizon_step = None
    first_target_occupancy_usable = None
    false_discovery_episode = False
    false_discovery_target_steps = 0
    moves_attempted = 0
    moves_effective = 0
    distance_travelled = 0
    receiver_total = 0.0
    receiver_survival = 0.0
    receiver_harvest = 0.0
    receiver_recovery = 0.0
    receiver_degradation = 0.0
    eligible_steps = 0
    first_eligible_global_step = None
    first_eligible_horizon_step = None
    action_counts = {int(a): 0 for a in range(6)}
    mode_counts: Dict[str, int] = {}
    sender_positions_all = []
    receiver_positions_all = []
    invalid_reasons: List[str] = []
    error = None

    try:
        for t in range(TOTAL_STEPS):
            pre_pos_s = tuple(env.pos[0])
            pre_pos_r = tuple(env.pos[1])
            pre_target_state = env.grid.states[target]
            pre_target_P = float(sf.value_at(target)) if sf is not None else None

            a_sender = sender_action(t, pre_pos_s, target, park)
            in_horizon = t >= DWELL
            if t < DWELL:
                a_receiver = REST
                obs_r_raw = None
                obs_r_trans = None
                mode_info = None
            else:
                obs_r_raw = _get_raw_obs(env, 1)
                if arm == ORACLE_ARM:
                    # Privileged diagnostic only: uses target coordinates.
                    if pre_pos_r != target:
                        a_receiver = _step_towards(pre_pos_r, target)
                    else:
                        a_receiver = REST
                    obs_r_trans = obs_r_raw
                    mode_info = {"mode": "privileged_oracle", "signal_max": None,
                                 "signal_self": None, "best_diff": None}
                elif is_scalar:
                    obs_scalar = scalar_observation_from_env(env, 1, sf)
                    obs_r_trans = transform_scalar_observation(obs_scalar, controller.transform_arm)
                    pot = controller.potential_from_obs(obs_r_trans)
                    a_receiver, mode_info = controller.act_from_potential(pot)
                else:
                    obs_r_trans = transform_utd_observation(obs_r_raw, controller.transform_arm)
                    pot = controller.potential_from_obs(obs_r_trans)
                    a_receiver, mode_info = controller.act_from_potential(pot)

            pre_positions = [pre_pos_s, pre_pos_r]
            env.step([a_sender, a_receiver])
            post_pos_s = tuple(env.pos[0])
            post_pos_r = tuple(env.pos[1])

            # Scalar P update mirrors production step ordering: movement, then
            # HARVEST deposition at harvesting cells, then diffusion/decay.
            if sf is not None:
                harvest_positions = []
                if a_sender == HARVEST:
                    harvest_positions.append(post_pos_s)
                if a_receiver == HARVEST:
                    harvest_positions.append(post_pos_r)
                sf.step(harvest_positions)

            records = list(getattr(env, "last_records", []))
            rec_s = next((r for r in records if int(r["agent"]) == 0), None)
            rec_r = next((r for r in records if int(r["agent"]) == 1), None)
            if rec_s is None or rec_r is None:
                raise RuntimeError("missing production reward records")
            sender_positions_all.append(list(post_pos_s))
            receiver_positions_all.append(list(post_pos_r))

            if in_horizon:
                hidx = t - DWELL  # 0-based within horizon
                global_step = t + 1
                horizon_step = hidx + 1
                tstate = env.grid.states[target]
                ta = float(tstate.activation)
                tm = float(tstate.memory)
                td = float(tstate.fieldDepth)
                tb = float(tstate.baseline)
                ts = float(tstate.structuralResistance)
                usable = bool(ta < 0.01 and tm > 0.1)
                at_target = bool(post_pos_r == target)

                obs_trans.append(np.asarray(obs_r_trans, dtype=np.float32))
                obs_raw.append(np.asarray(obs_r_raw, dtype=np.float32))
                sender_pos.append(post_pos_s)
                receiver_pos.append(post_pos_r)
                sender_actions.append(int(a_sender))
                receiver_actions.append(int(a_receiver))
                receiver_reward_total.append(float(rec_r.get("total", 0.0)))
                receiver_reward_survival.append(float(rec_r.get("survival", 0.0)))
                receiver_reward_harvest.append(float(rec_r.get("harvest", 0.0)))
                receiver_reward_recovery.append(float(rec_r.get("recovery", 0.0)))
                receiver_reward_degradation.append(float(rec_r.get("degradation", 0.0)))
                receiver_collision.append(bool(_collision_flag(
                    a_receiver, pre_pos_r, post_pos_r, env.w, env.h)))
                sender_collision.append(bool(_collision_flag(
                    a_sender, pre_pos_s, post_pos_s, env.w, env.h)))
                receiver_at_target.append(at_target)
                target_usable.append(usable)
                target_A.append(ta)
                target_M.append(tm)
                target_D.append(td)
                target_B.append(tb)
                target_S.append(ts)
                target_P.append(float(sf.value_at(target)) if sf is not None else np.nan)
                moved = bool(tuple(post_pos_r) != tuple(pre_pos_r))
                receiver_effective_move.append(moved)
                attempt = bool(a_receiver in MOVE_ACTIONS)
                receiver_move_attempt.append(attempt)
                receiver_dist_to_target.append(int(manhattan(post_pos_r, target)))
                if mode_info is not None:
                    controller_mode.append(str(mode_info["mode"]))
                    controller_signal_self.append(
                        float(mode_info["signal_self"])
                        if mode_info["signal_self"] is not None else np.nan)
                    controller_signal_max.append(
                        float(mode_info["signal_max"])
                        if mode_info["signal_max"] is not None else np.nan)
                    controller_best_diff.append(
                        float(mode_info["best_diff"])
                        if mode_info["best_diff"] is not None else np.nan)
                else:
                    controller_mode.append("")
                    controller_signal_self.append(np.nan)
                    controller_signal_max.append(np.nan)
                    controller_best_diff.append(np.nan)

                receiver_total += float(rec_r.get("total", 0.0))
                receiver_survival += float(rec_r.get("survival", 0.0))
                receiver_harvest += float(rec_r.get("harvest", 0.0))
                receiver_recovery += float(rec_r.get("recovery", 0.0))
                receiver_degradation += float(rec_r.get("degradation", 0.0))
                if usable:
                    eligible_steps += 1
                    if first_eligible_global_step is None:
                        first_eligible_global_step = global_step
                        first_eligible_horizon_step = horizon_step
                if attempt:
                    moves_attempted += 1
                if moved:
                    moves_effective += 1
                    distance_travelled += manhattan(pre_pos_r, post_pos_r)
                action_counts[int(a_receiver)] = action_counts.get(int(a_receiver), 0) + 1
                if mode_info is not None:
                    mode_counts[str(mode_info["mode"])] = (
                        mode_counts.get(str(mode_info["mode"]), 0) + 1)
                if at_target and first_target_occupancy_global_step is None:
                    first_target_occupancy_global_step = global_step
                    first_target_occupancy_horizon_step = horizon_step
                    first_target_occupancy_usable = usable
                if at_target and usable and not discovered:
                    discovered = True
                    first_discovery_global_step = global_step
                    first_discovery_horizon_step = horizon_step
                elif at_target and not usable and not discovered:
                    false_discovery_episode = True
                    false_discovery_target_steps += 1
    except Exception as exc:  # report failures, never silently drop
        error = f"{type(exc).__name__}: {exc}"
        invalid_reasons.append(f"production_run_failed:{error}")
        traceback.print_exc()

    # Sender departure confirmation
    confirmed_departure = None
    for idx in range(len(sender_positions_all)):
        if tuple(sender_positions_all[idx]) != target and all(
                tuple(p) != target for p in sender_positions_all[idx:]):
            confirmed_departure = idx + 1
            break
    if confirmed_departure is None or int(confirmed_departure) > DWELL + 1:
        invalid_reasons.append("sender_failed_to_vacate_by_deadline")
    if len(receiver_pos) != HORIZON:
        invalid_reasons.append("receiver_did_not_complete_horizon")
    if first_eligible_global_step is None:
        invalid_reasons.append("target_not_recovery_eligible_within_horizon")
    # Finite-value check
    finite_ok = True
    for arr in (obs_trans, obs_raw, target_A, target_M, receiver_reward_total):
        if len(arr):
            a = np.asarray(arr)
            if not np.all(np.isfinite(a)):
                finite_ok = False
                break
    if not finite_ok:
        invalid_reasons.append("non_finite_recorded_value")

    # Write raw arrays (npz) for this episode.
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{uid}_{arm}.npz"
    try:
        np.savez_compressed(
            raw_path,
            obs_transformed=np.asarray(obs_trans, dtype=np.float32),
            obs_production_raw=np.asarray(obs_raw, dtype=np.float32),
            sender_positions=np.asarray(sender_pos, dtype=np.int16),
            receiver_positions=np.asarray(receiver_pos, dtype=np.int16),
            sender_actions=np.asarray(sender_actions, dtype=np.int8),
            receiver_actions=np.asarray(receiver_actions, dtype=np.int8),
            receiver_reward_total=np.asarray(receiver_reward_total, dtype=np.float32),
            receiver_reward_survival=np.asarray(receiver_reward_survival, dtype=np.float32),
            receiver_reward_harvest=np.asarray(receiver_reward_harvest, dtype=np.float32),
            receiver_reward_recovery=np.asarray(receiver_reward_recovery, dtype=np.float32),
            receiver_reward_degradation=np.asarray(receiver_reward_degradation, dtype=np.float32),
            receiver_collision=np.asarray(receiver_collision, dtype=bool),
            sender_collision=np.asarray(sender_collision, dtype=bool),
            receiver_at_target=np.asarray(receiver_at_target, dtype=bool),
            target_usable=np.asarray(target_usable, dtype=bool),
            target_A=np.asarray(target_A, dtype=np.float32),
            target_M=np.asarray(target_M, dtype=np.float32),
            target_D=np.asarray(target_D, dtype=np.float32),
            target_B=np.asarray(target_B, dtype=np.float32),
            target_S=np.asarray(target_S, dtype=np.float32),
            target_P=np.asarray(target_P, dtype=np.float32),
            receiver_effective_move=np.asarray(receiver_effective_move, dtype=bool),
            receiver_move_attempt=np.asarray(receiver_move_attempt, dtype=bool),
            receiver_distance_to_target=np.asarray(receiver_dist_to_target, dtype=np.int16),
            controller_mode=np.asarray(controller_mode, dtype="U24"),
            controller_signal_self=np.asarray(controller_signal_self, dtype=np.float32),
            controller_signal_max=np.asarray(controller_signal_max, dtype=np.float32),
            controller_best_diff=np.asarray(controller_best_diff, dtype=np.float32),
            metadata_json=np.asarray(json.dumps({
                "config_id": config["id"], "distance": distance, "arm": arm,
                "seed_index": seed_index, "controller_seed": cseed,
                "target": list(target), "start": list(start), "park": list(park),
            })),
        )
    except Exception as exc:
        invalid_reasons.append(f"raw_write_failed:{type(exc).__name__}:{exc}")

    valid = len(invalid_reasons) == 0
    discovered_effective = bool(discovered and valid)
    return {
        "artifact": "STAGE4_DISCOVERY_UNIT_RECORD",
        "unit_id": uid,
        "config_id": config["id"],
        "distance": int(distance),
        "seed_index": int(seed_index),
        "controller_seed": int(cseed),
        "arm": arm,
        "arm_class": (
            "privileged_oracle" if arm == ORACLE_ARM else
            "scalar_diagnostic" if arm in SCALAR_DIAGNOSTIC else
            "scalar_comparison" if arm in SCALAR_COMPARISON else
            "utd_deployable" if arm in UTD_DEPLOYABLE else
            "utd_blind_reference"
        ),
        "deployable": bool(arm in UTD_DEPLOYABLE),
        "privileged": bool(arm == ORACLE_ARM),
        "valid": bool(valid),
        "invalid_reasons": invalid_reasons,
        "error": error,
        "discovered": bool(discovered),
        "discovered_effective": bool(discovered_effective),
        "first_discovery_global_step": first_discovery_global_step,
        "first_discovery_horizon_step": first_discovery_horizon_step,
        "time_to_first_discovery_horizon_steps": first_discovery_horizon_step,
        "first_target_occupancy_global_step": first_target_occupancy_global_step,
        "first_target_occupancy_horizon_step": first_target_occupancy_horizon_step,
        "first_target_occupancy_usable": first_target_occupancy_usable,
        "false_discovery_episode": bool(false_discovery_episode),
        "false_discovery_target_steps": int(false_discovery_target_steps),
        "moves_attempted": int(moves_attempted),
        "moves_effective": int(moves_effective),
        "distance_travelled_manhattan": int(distance_travelled),
        "receiver_total_reward": float(receiver_total),
        "receiver_reward_components": {
            "survival": float(receiver_survival),
            "harvest": float(receiver_harvest),
            "recovery": float(receiver_recovery),
            "degradation": float(receiver_degradation),
        },
        "receiver_eligible_steps": int(eligible_steps),
        "first_eligible_global_step": first_eligible_global_step,
        "first_eligible_horizon_step": first_eligible_horizon_step,
        "sender_confirmed_departure_step": confirmed_departure,
        "receiver_final_position": list(receiver_pos[-1]) if receiver_pos else None,
        "action_counts": {str(k): int(v) for k, v in sorted(action_counts.items())},
        "controller_mode_counts": dict(sorted(mode_counts.items())),
        "receiver_collision_steps": int(sum(bool(x) for x in receiver_collision)),
        "sender_collision_steps": int(sum(bool(x) for x in sender_collision)),
        "raw_file": str(raw_path),
        "horizon_steps_completed": len(receiver_pos),
    }


def _worker_init():
    init_production_backend()


def _run_task(task: Dict) -> Dict:
    try:
        return run_episode(task["config"], task["distance"], task["arm"],
                           task["seed_index"], Path(task["raw_dir"]))
    except Exception as exc:
        return {
            "artifact": "STAGE4_DISCOVERY_UNIT_RECORD",
            "unit_id": task.get("unit_id"),
            "config_id": task["config"]["id"],
            "distance": int(task["distance"]),
            "seed_index": int(task["seed_index"]),
            "arm": task["arm"],
            "valid": False,
            "invalid_reasons": [f"worker_failed:{type(exc).__name__}:{exc}"],
            "error": f"{type(exc).__name__}: {exc}",
            "discovered": False,
            "discovered_effective": False,
        }


def build_tasks(distances: Optional[List[int]] = None,
                arms: Optional[List[str]] = None) -> List[Dict]:
    man = load_stage4_manifest()
    configs = man["configurations"]
    dists = distances if distances is not None else list(man["start_distances"])
    arm_list = arms if arms is not None else list(ALL_ARMS)
    tasks = []
    for distance in dists:
        for cfg in configs:
            ci = int(str(cfg["id"])[1:])
            for si in range(4):
                uid = unit_id(cfg["id"], int(distance), si)
                for arm in arm_list:
                    raw_dir = RESULTS_DIR / "stage4_raw" / f"d{distance}" / arm
                    tasks.append({
                        "config": cfg,
                        "distance": int(distance),
                        "seed_index": int(si),
                        "arm": arm,
                        "unit_id": uid,
                        "controller_seed": controller_seed(ci, int(distance), si),
                        "raw_dir": str(raw_dir),
                    })
    return tasks


def execute_all(workers: int = 4, distances: Optional[List[int]] = None,
                arms: Optional[List[str]] = None,
                out_name: str = "stage4_discovery_records.json") -> Dict:
    tasks = build_tasks(distances=distances, arms=arms)
    print(f"[stage4] executing {len(tasks)} episodes with {workers} workers", flush=True)
    results: List[Dict] = []
    t0 = time.time()
    # Use spawn so each worker initializes the production backend cleanly.
    import multiprocessing as mp
    ctx = mp.get_context("spawn")
    with ProcessPoolExecutor(max_workers=workers, mp_context=ctx,
                             initializer=_worker_init) as ex:
        future_map = {ex.submit(_run_task, task): task for task in tasks}
        done = 0
        for fut in as_completed(future_map):
            task = future_map[fut]
            try:
                rec = fut.result()
            except Exception as exc:
                rec = {
                    "artifact": "STAGE4_DISCOVERY_UNIT_RECORD",
                    "unit_id": task["unit_id"],
                    "config_id": task["config"]["id"],
                    "distance": int(task["distance"]),
                    "seed_index": int(task["seed_index"]),
                    "arm": task["arm"],
                    "valid": False,
                    "invalid_reasons": [f"future_failed:{type(exc).__name__}:{exc}"],
                    "discovered": False,
                    "discovered_effective": False,
                }
            results.append(rec)
            done += 1
            if done % 16 == 0 or done == len(tasks):
                elapsed = time.time() - t0
                print(f"[stage4] {done}/{len(tasks)} episodes elapsed={elapsed:.1f}s", flush=True)
    results.sort(key=lambda r: (int(r.get("distance", 0)), str(r.get("arm")),
                                str(r.get("config_id")), int(r.get("seed_index", 0))))
    payload = {
        "artifact": "STAGE4_DISCOVERY_RECORDS",
        "version": "1.0",
        "classification": "ACTUAL EXPERIMENTAL RESULT",
        "evidence_label": "ACTUAL EXPERIMENTAL RESULT",
        "manifest": "manifests/stage4_execution_manifest.json",
        "n_records": len(results),
        "n_expected": len(tasks),
        "records": results,
        "elapsed_seconds": float(time.time() - t0),
    }
    out_path = RESULTS_DIR / out_name
    write_json(out_path, payload)
    print(f"[stage4] wrote {out_path}", flush=True)
    return payload


def main():
    parser = argparse.ArgumentParser(description="Stage 4 discovery runner")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--distances", default="3,6")
    parser.add_argument("--arms", default=None)
    parser.add_argument("--out", default="stage4_discovery_records.json")
    args = parser.parse_args()
    if not args.execute:
        tasks = build_tasks()
        print(json.dumps({"status": "DRY_RUN_NO_EPISODE_EXECUTED",
                          "n_tasks": len(tasks),
                          "arms": list(ALL_ARMS),
                          "distances": [3, 6]}, indent=2))
        return
    dists = [int(x) for x in args.distances.split(",") if x.strip()]
    arms = [x.strip() for x in args.arms.split(",")] if args.arms else None
    execute_all(workers=args.workers, distances=dists, arms=arms, out_name=args.out)


if __name__ == "__main__":
    main()
