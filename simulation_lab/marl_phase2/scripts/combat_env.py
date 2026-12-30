#!/usr/bin/env python3
"""Minecraft-aligned headless skeleton-vs-target combat environment (Phase 2).

This is a controlled 2-D approximation of the Java skeleton controller's
decision-relevant mechanics, NOT a Minecraft simulator. Substrate observations
come read-only from Java-generated traces; Python never integrates UTD state.
"""
from __future__ import annotations

import math
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

from phase2_core import (
    ACTION_NAMES,
    BOW_ACTIONS,
    COMBAT_DIM,
    COMBAT_SCHEMA_ID,
    DEFAULT_DECISION_COOLDOWN_TICKS,
    FIRE_COOLDOWN_TICKS,
    FULL_SCHEMA_ID,
    LOS_ACTIONS,
    MOVEMENT_ACTIONS,
    REASON_ALLOWED,
    REASON_BOW_MISSING,
    REASON_DECISION_COOLDOWN,
    REASON_FIRE_COOLDOWN,
    REASON_HOLD,
    REASON_LOS_MISSING,
    REASON_NAV_UNAVAILABLE,
    REASON_NULL,
    REASON_TARGET_MISSING,
    REASON_VANILLA_ITEM_USE,
    REASON_VANILLA_OWNERSHIP,
    SUBSTRATE_OFFSET,
    TARGET_ACTIONS,
    clip,
    compose_full_observation,
    mask_substrate_in_full_observation,
    substrate_features_from_trace,
    trace_exposure,
)

# Environment constants (also recorded in docs/marl_phase2/HEADLESS_ENVIRONMENT.md)
MAX_STEPS = 90                    # decision steps; each step = 5 server ticks
TICKS_PER_DECISION = 5
TICK_ORIGIN = 1
ARENA_MIN = 0.4
ARENA_MAX = 15.6
OBSTACLE = (7.0, 9.5, 10.5, 13.5)  # x0, x1, z0, z1 solid sight/movement obstacle
LOS_MAX_DISTANCE = 24.0
TARGET_VALID_DISTANCE = 32.0
MELEE_RANGE = 2.6
SKELETON_MAX_HEALTH = 20.0
TARGET_MAX_HEALTH = 18.0
SKELETON_MOVE_SPEED = 1.40
TARGET_BASE_SPEED = 0.35
TARGET_EXPOSURE_SPEED = 0.40
MELEE_BASE_DAMAGE = 1.5
MELEE_EXPOSURE_DAMAGE = 2.5
TARGET_ATTACK_BASE_COOLDOWN = 20
TARGET_ATTACK_EXPOSURE_COOLDOWN = 8
BASE_HIT_PROB = 0.20
EXPOSURE_HIT_PROB = 0.55
AIM_HIT_PROB = 0.35
DISTANCE_HIT_PENALTY = 0.005
ARROW_BASE_DAMAGE = 0.5
ARROW_EXPOSURE_DAMAGE = 8.0

# Reward weights (documented in docs/marl_phase2/REWARD_AND_OBJECTIVE.md)
REWARD_HIT_DAMAGE = 1.0
REWARD_KILL = 8.0
REWARD_DAMAGE_TAKEN = -0.5
REWARD_DEATH = -8.0
REWARD_STEP = -0.02
REWARD_BLOCKED = -1.0
REWARD_MISS = -0.20
REWARD_MOVEMENT_COST = -0.02
REWARD_AIM_COST = -0.01
REWARD_TIMEOUT = -8.0


def validate_action(requested: Optional[int], ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Exact mirror of Java SkeletonActionContract.validate (order preserved)."""

    def fallback(reason: str) -> Dict[str, Any]:
        return {"allowed": False, "effective": 0, "reason": reason, "status": "FALLBACK"}

    if ctx is None:
        return fallback(REASON_NULL)
    if requested is None or not isinstance(requested, (int, np.integer)) or not (0 <= int(requested) <= 6):
        return fallback(REASON_NULL)
    requested = int(requested)
    if requested == 0:
        return {"allowed": True, "effective": 0, "reason": REASON_HOLD, "status": "HOLD"}
    if ctx["current_tick"] < ctx["decision_ready_tick"]:
        return fallback(REASON_DECISION_COOLDOWN)
    if requested in TARGET_ACTIONS and not ctx["has_target"]:
        return fallback(REASON_TARGET_MISSING)
    if requested in LOS_ACTIONS and not ctx["has_los"]:
        return fallback(REASON_LOS_MISSING)
    if requested in BOW_ACTIONS and not ctx["has_bow"]:
        return fallback(REASON_BOW_MISSING)
    if requested == 5 and ctx["current_tick"] < ctx["fire_ready_tick"]:
        return fallback(REASON_FIRE_COOLDOWN)
    if requested in MOVEMENT_ACTIONS:
        if not ctx["navigation_available"]:
            return fallback(REASON_NAV_UNAVAILABLE)
        if ctx["vanilla_owns_navigation"]:
            return fallback(REASON_VANILLA_OWNERSHIP)
    if requested in (4, 5) and ctx["vanilla_using_item"]:
        return fallback(REASON_VANILLA_ITEM_USE)
    return {"allowed": True, "effective": requested, "reason": REASON_ALLOWED, "status": "APPLIED"}


def _segment_intersects_aabb(x0: float, z0: float, x1: float, z1: float,
                             rect: Sequence[float]) -> bool:
    """Liang-Barsky segment/AABB clipping test."""
    rx0, rx1, rz0, rz1 = rect
    dx = x1 - x0
    dz = z1 - z0
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x0 - rx0), (dx, rx1 - x0), (-dz, z0 - rz0), (dz, rz1 - z0)):
        if abs(p) < 1e-12:
            if q < 0.0:
                return False
        else:
            t = q / p
            if p < 0:
                if t > t1:
                    return False
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return False
                if t < t1:
                    t1 = t
    return t0 <= t1


def _inside_obstacle(x: float, z: float) -> bool:
    x0, x1, z0, z1 = OBSTACLE
    return x0 <= x <= x1 and z0 <= z <= z1


def _move_point(x: float, z: float, dx: float, dz: float) -> tuple[float, float]:
    def clip_pos(px: float, pz: float) -> tuple[float, float]:
        return clip(px, ARENA_MIN, ARENA_MAX), clip(pz, ARENA_MIN, ARENA_MAX)

    cx, cz = clip_pos(x + dx, z + dz)
    if not _inside_obstacle(cx, cz):
        return cx, cz
    # Slide along one axis around the solid obstacle.
    sx, sz = clip_pos(x + dx, z)
    if not _inside_obstacle(sx, sz):
        return sx, sz
    sx, sz = clip_pos(x, z + dz)
    if not _inside_obstacle(sx, sz):
        return sx, sz
    return x, z


class CombatEnv:
    def __init__(self, traces: List[Dict[str, Any]], condition: str = "B",
                 max_steps: int = MAX_STEPS,
                 observation_transform: Optional[Callable[[np.ndarray], np.ndarray]] = None,
                 dynamics_coupled: bool = True):
        if condition not in ("A", "B", "C", "D"):
            raise ValueError("condition must be A, B, C or D")
        if not traces:
            raise ValueError("trace list is empty")
        self.traces = traces
        self.condition = condition
        self.max_steps = max_steps
        self.observation_transform = observation_transform
        self.dynamics_coupled = dynamics_coupled
        self.done = True
        self._rng: Optional[np.random.RandomState] = None

    def reset(self, seed: int, trace_index: int = 0, trace_offset: int = 0) -> np.ndarray:
        if not (0 <= trace_index < len(self.traces)):
            raise ValueError("trace_index out of range")
        trace = self.traces[trace_index]
        steps = len(trace["presence_mask"])
        if trace_offset < 0 or trace_offset + self.max_steps > steps:
            raise ValueError(
                f"trace_offset {trace_offset} + max_steps {self.max_steps} exceeds trace steps {steps}")
        self._rng = np.random.RandomState(int(seed) & 0xFFFFFFFF)
        self.trace = trace
        self.trace_index = int(trace_index)
        self.trace_offset = int(trace_offset)
        self.episode_seed = int(seed)
        self.step_count = 0
        self.tick = TICK_ORIGIN
        self.done = False
        # Spawn jitter (deterministic per episode seed); LOS initially clear.
        self.sx = float(self._rng.uniform(2.6, 4.2))
        self.sz = float(self._rng.uniform(4.6, 7.4))
        self.tx = float(self._rng.uniform(11.0, 13.2))
        self.tz = float(self._rng.uniform(4.6, 9.6))
        self.theta = float(self._rng.uniform(0.0, 2.0 * math.pi))
        self.skeleton_health = SKELETON_MAX_HEALTH
        self.target_health = TARGET_MAX_HEALTH
        self.next_decision_tick = -10_000_000
        self.next_fire_tick = -10_000_000
        self.next_target_attack_tick = 0
        self.action_counts = [0] * 7
        self.requested_counts = [0] * 7
        self.blocked_counts: Dict[str, int] = {}
        self.hits = 0
        self.shots = 0
        self.damage_dealt = 0.0
        self.damage_taken = 0.0
        self.target_killed = False
        self.skeleton_dead = False
        self.timed_out = False
        self.total_reward = 0.0
        self._sample_step_flags()
        return self._observe()

    def _current_trace_step(self) -> int:
        return self.trace_offset + self.step_count

    def _sample_step_flags(self) -> None:
        # Vanilla arbitration approximation: occasional vanilla ownership / item use.
        self.vanilla_owns_navigation = bool(self._rng.random_sample() < 0.06)
        self.vanilla_using_item = bool(self._rng.random_sample() < 0.04)

    def _exposure(self) -> float:
        if not self.dynamics_coupled:
            return 0.0
        return trace_exposure(self.trace, self._current_trace_step())

    def _distance(self) -> float:
        return math.hypot(self.tx - self.sx, self.tz - self.sz)

    def _has_los(self) -> bool:
        if self.target_health <= 0:
            return False
        dist = self._distance()
        if dist > LOS_MAX_DISTANCE:
            return False
        return not _segment_intersects_aabb(self.sx, self.sz, self.tx, self.tz, OBSTACLE)

    def _context(self) -> Dict[str, Any]:
        dist = self._distance()
        target_alive = self.target_health > 0.0
        target_valid = bool(target_alive and dist <= TARGET_VALID_DISTANCE)
        has_target = bool(target_alive)
        has_los = self._has_los() if target_alive else False
        return {
            "has_target": has_target,
            "target_valid": target_valid,
            "has_los": has_los,
            "has_bow": True,
            "navigation_available": True,
            "vanilla_owns_navigation": self.vanilla_owns_navigation,
            "vanilla_using_item": self.vanilla_using_item,
            "current_tick": self.tick,
            "decision_ready_tick": self.next_decision_tick,
            "fire_ready_tick": self.next_fire_tick,
        }

    def _combat_features(self) -> np.ndarray:
        dist = self._distance()
        target_alive = self.target_health > 0.0
        valid = bool(target_alive and dist <= TARGET_VALID_DISTANCE)
        has_target = bool(target_alive)
        has_los = self._has_los() if target_alive else False
        dx = self.tx - self.sx
        dz = self.tz - self.sz
        if valid and dist > 1e-9:
            ux, uz = dx / dist, dz / dist
            alignment = clip(math.cos(self.theta) * ux + math.sin(self.theta) * uz, -1.0, 1.0)
        else:
            alignment = 0.0
        fire_frac = clip((self.next_fire_tick - self.tick) / float(FIRE_COOLDOWN_TICKS), 0.0, 1.0)
        feats = np.array([
            1.0 if has_target else 0.0,
            1.0 if valid else 0.0,
            min(dist, 32.0) / 32.0,
            clip(dx / 32.0, -1.0, 1.0),
            clip(dz / 32.0, -1.0, 1.0),
            1.0 if has_los else 0.0,
            1.0,  # has_bow
            1.0 if self.vanilla_using_item else 0.0,
            1.0,  # navigation_available
            1.0 if self.vanilla_owns_navigation else 0.0,
            1.0 if self.tick >= self.next_decision_tick else 0.0,
            1.0 if self.tick >= self.next_fire_tick else 0.0,
            fire_frac,
            clip(self.skeleton_health / SKELETON_MAX_HEALTH, 0.0, 1.0),
            clip(self.target_health / TARGET_MAX_HEALTH, 0.0, 1.0),
            alignment,
            math.cos(self.theta),
            math.sin(self.theta),
        ], dtype=np.float64)
        assert feats.shape == (COMBAT_DIM,) and np.all(np.isfinite(feats))
        return feats

    def _observe(self) -> np.ndarray:
        combat = self._combat_features()
        if self.condition == "A":
            return combat
        sub = substrate_features_from_trace(
            self.trace, self._current_trace_step(), self.sx, self.sz, chunk_x=0, chunk_z=0)
        full = compose_full_observation(combat, sub["features32"], sub["presence_bits"])
        if self.condition == "C":
            full = mask_substrate_in_full_observation(full)
        if self.observation_transform is not None:
            transformed = self.observation_transform(full)
            full = np.asarray(transformed, dtype=np.float64)
            if full.shape != (len(full),) or not np.all(np.isfinite(full)):
                raise ValueError("observation transform produced invalid observation")
        return full

    def observation_schema_id(self) -> str:
        return COMBAT_SCHEMA_ID if self.condition == "A" else FULL_SCHEMA_ID

    def step(self, requested_action: int) -> tuple[np.ndarray, float, bool, Dict[str, Any]]:
        if self.done:
            raise RuntimeError("step called on a terminated episode; call reset()")
        if not isinstance(requested_action, (int, np.integer)):
            requested_action = -1
        requested = int(requested_action)
        if 0 <= requested <= 6:
            self.requested_counts[requested] += 1
        ctx = self._context()
        validation = validate_action(requested, ctx)
        effective = int(validation["effective"])
        status = validation["status"]
        reason = validation["reason"]
        blocked = status == "FALLBACK"
        if 0 <= effective <= 6:
            self.action_counts[effective] += 1

        exposure = self._exposure()
        reward = REWARD_STEP
        if blocked:
            reward += REWARD_BLOCKED
            self.blocked_counts[reason] = self.blocked_counts.get(reason, 0) + 1

        hit = False
        damage_dealt_step = 0.0
        damage_taken_step = 0.0

        if status == "APPLIED":
            self.next_decision_tick = self.tick + DEFAULT_DECISION_COOLDOWN_TICKS
            if effective == 5:
                self.next_fire_tick = self.tick + FIRE_COOLDOWN_TICKS
            if effective == 1:  # APPROACH
                dist = self._distance()
                if dist > 1e-9:
                    self.sx, self.sz = _move_point(
                        self.sx, self.sz,
                        (self.tx - self.sx) / dist * SKELETON_MOVE_SPEED,
                        (self.tz - self.sz) / dist * SKELETON_MOVE_SPEED)
                reward += REWARD_MOVEMENT_COST
            elif effective == 2:  # RETREAT
                dist = self._distance()
                ax = (self.sx - self.tx) / dist if dist > 1e-9 else 1.0
                az = (self.sz - self.tz) / dist if dist > 1e-9 else 0.0
                self.sx, self.sz = _move_point(
                    self.sx, self.sz, ax * SKELETON_MOVE_SPEED, az * SKELETON_MOVE_SPEED)
                reward += REWARD_MOVEMENT_COST
            elif effective == 3:  # REPOSITION (perpendicular strafe, deterministic side +1)
                dist = self._distance()
                if dist > 1e-9:
                    ux, uz = (self.tx - self.sx) / dist, (self.tz - self.sz) / dist
                else:
                    ux, uz = 1.0, 0.0
                px, pz = -uz, ux
                self.sx, self.sz = _move_point(
                    self.sx, self.sz, px * SKELETON_MOVE_SPEED, pz * SKELETON_MOVE_SPEED)
                reward += REWARD_MOVEMENT_COST
            elif effective == 4:  # AIM
                if ctx["has_target"]:
                    self.theta = math.atan2(self.tz - self.sz, self.tx - self.sx)
                reward += REWARD_AIM_COST
            elif effective == 5:  # FIRE
                self.shots += 1
                dist = self._distance()
                dx, dz = self.tx - self.sx, self.tz - self.sz
                alignment = 0.0
                if dist > 1e-9:
                    alignment = clip(
                        math.cos(self.theta) * dx / dist + math.sin(self.theta) * dz / dist,
                        -1.0, 1.0)
                p_hit = clip(
                    BASE_HIT_PROB + EXPOSURE_HIT_PROB * exposure
                    + AIM_HIT_PROB * max(0.0, alignment)
                    - DISTANCE_HIT_PENALTY * dist,
                    0.03, 0.95)
                if self._rng.random_sample() < p_hit:
                    hit = True
                    self.hits += 1
                    raw_damage = ARROW_BASE_DAMAGE + ARROW_EXPOSURE_DAMAGE * exposure
                    damage_dealt_step = min(raw_damage, self.target_health)
                    self.target_health = max(0.0, self.target_health - damage_dealt_step)
                    self.damage_dealt += damage_dealt_step
                    reward += REWARD_HIT_DAMAGE * damage_dealt_step
                    if self.target_health <= 0.0 and not self.target_killed:
                        self.target_killed = True
                        reward += REWARD_KILL
                else:
                    reward += REWARD_MISS
            elif effective == 6:  # EVADE: away + perpendicular (Java uses 4:4 diagonal)
                dist = self._distance()
                if dist > 1e-9:
                    ax, az = (self.sx - self.tx) / dist, (self.sz - self.tz) / dist
                    ux, uz = -az, ax
                    vx, vz = ax + ux, az + uz
                    norm = math.hypot(vx, vz)
                    if norm > 1e-9:
                        vx, vz = vx / norm, vz / norm
                else:
                    vx, vz = 1.0, 0.0
                self.sx, self.sz = _move_point(
                    self.sx, self.sz, vx * SKELETON_MOVE_SPEED, vz * SKELETON_MOVE_SPEED)
                reward += REWARD_MOVEMENT_COST

        # Advance world time by one decision step.
        world_tick_after = self.tick + TICKS_PER_DECISION

        # Target movement and melee attack (only while alive).
        if self.target_health > 0.0:
            dist = self._distance()
            if dist > 1.8:
                t_speed = TARGET_BASE_SPEED + TARGET_EXPOSURE_SPEED * exposure
                ux = (self.sx - self.tx) / dist
                uz = (self.sz - self.tz) / dist
                self.tx, self.tz = _move_point(self.tx, self.tz, ux * t_speed, uz * t_speed)
            dist = self._distance()
            if dist <= MELEE_RANGE and world_tick_after >= self.next_target_attack_tick:
                melee_damage = MELEE_BASE_DAMAGE + MELEE_EXPOSURE_DAMAGE * exposure
                damage_taken_step = min(melee_damage, self.skeleton_health)
                self.skeleton_health = max(0.0, self.skeleton_health - damage_taken_step)
                self.damage_taken += damage_taken_step
                reward += REWARD_DAMAGE_TAKEN * damage_taken_step
                cooldown = int(round(
                    TARGET_ATTACK_BASE_COOLDOWN - TARGET_ATTACK_EXPOSURE_COOLDOWN * exposure))
                self.next_target_attack_tick = world_tick_after + max(4, cooldown)

        self.tick = world_tick_after
        self.step_count += 1

        # Terminal conditions.
        if self.target_health <= 0.0:
            self.done = True
            self.target_killed = True
        elif self.skeleton_health <= 0.0:
            self.done = True
            self.skeleton_dead = True
            reward += REWARD_DEATH
        elif self.step_count >= self.max_steps:
            self.done = True
            self.timed_out = True
            reward += REWARD_TIMEOUT
        else:
            self._sample_step_flags()

        self.total_reward += reward
        info = {
            "tick": self.tick,
            "requested_action": requested,
            "requested_action_name": ACTION_NAMES[requested] if 0 <= requested <= 6 else "INVALID",
            "effective_action": effective,
            "effective_action_name": ACTION_NAMES[effective],
            "status": status,
            "reason": reason,
            "blocked": blocked,
            "hit": hit,
            "damage_dealt": damage_dealt_step,
            "damage_taken": damage_taken_step,
            "exposure": exposure,
            "distance": self._distance(),
            "has_los": ctx["has_los"],
            "self_health": self.skeleton_health,
            "target_health": self.target_health,
            "done": self.done,
            "target_killed": self.target_killed,
            "skeleton_dead": self.skeleton_dead,
            "timed_out": self.timed_out,
        }
        if self.done:
            obs = self._terminal_placeholder_observation()
        else:
            obs = self._observe()
        return obs, float(reward), self.done, info

    def _terminal_placeholder_observation(self) -> np.ndarray:
        # Terminal observations are never fed to the policy in training/eval;
        # return zeros of the contract dimension for API completeness.
        return np.zeros(COMBAT_DIM if self.condition == "A" else 55, dtype=np.float64)

    def episode_summary(self) -> Dict[str, Any]:
        return {
            "episode_seed": self.episode_seed,
            "trace_index": self.trace_index,
            "trace_offset": self.trace_offset,
            "condition": self.condition,
            "steps": self.step_count,
            "total_reward": self.total_reward,
            "target_killed": self.target_killed,
            "skeleton_dead": self.skeleton_dead,
            "timed_out": self.timed_out,
            "self_health": self.skeleton_health,
            "target_health": self.target_health,
            "damage_dealt": self.damage_dealt,
            "damage_taken": self.damage_taken,
            "shots": self.shots,
            "hits": self.hits,
            "action_counts": list(self.action_counts),
            "requested_counts": list(self.requested_counts),
            "blocked_counts": dict(self.blocked_counts),
        }
