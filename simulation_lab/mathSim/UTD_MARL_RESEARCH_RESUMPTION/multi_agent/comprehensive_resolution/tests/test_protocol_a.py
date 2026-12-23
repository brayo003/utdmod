"""Deterministic synthetic/mocked tests for the Protocol A runner.

These tests never execute the frozen A1..A8 configurations on the production
environment.  Config loading is checked from the manifest; runner transitions
use a synthetic MockEnv fixture.
"""
from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np
import pytest

from preflight import protocol_a_runner as pa
from preflight.scalar_observation_wrapper import (
    HARVEST, REST, MOVE_N, MOVE_S, MOVE_E, MOVE_W,
    transform_utd_observation,
)
from preflight.statistical_validation import protocol_a_gate

MOVE_ACTIONS = (MOVE_N, MOVE_S, MOVE_E, MOVE_W)
MOVE_DELTA = {MOVE_N: (0, -1), MOVE_S: (0, 1), MOVE_E: (1, 0), MOVE_W: (-1, 0)}


class MockEnv:
    """Small deterministic production-like environment for runner unit tests."""

    def __init__(self, max_steps=10, suppress_sender=False,
                 eligible_after_step=0, block_receiver=False, block_sender=False):
        self.h = self.w = 32
        self.n_agents = 2
        self.max_steps = int(max_steps)
        self.initial_resource = 100.0
        self.harvest_yield = 0.1
        self.resource_regen_rate = 0.02
        self.impulse_magnitude = 0.12
        self.reward_resource = 1.0
        self.reward_degradation = -0.5
        self.reward_recovery = 0.3
        self.reward_survival = 0.01
        self._suppress = frozenset({0}) if suppress_sender else frozenset()
        self.eligible_after_step = int(eligible_after_step)
        self.block_receiver = bool(block_receiver)
        self.block_sender = bool(block_sender)
        self.step_calls = 0
        self.reset()

    def reset(self):
        self.grid = SimpleNamespace(states={
            (x, y): SimpleNamespace(activation=0.0, memory=0.0, fieldDepth=0.0,
                                    baseline=0.0, structuralResistance=0.5)
            for x in range(self.w) for y in range(self.h)
        })
        self.resource = np.full((self.h, self.w), 100.0, dtype=np.float64)
        self.pos = [(0, 0), (0, 0)]
        self.t = 0
        self.last_records = []
        return [self._obs_single(0), self._obs_single(1)]

    def _obs_single(self, i):
        x, y = self.pos[i]
        parts = []
        for dx, dy in ((0, 0), (0, -1), (0, 1), (-1, 0), (1, 0)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.w and 0 <= ny < self.h:
                st = self.grid.states[(nx, ny)]
                res_norm = float(self.resource[ny, nx]) / 100.0
                parts.append(np.array([st.activation, st.memory, st.fieldDepth,
                                       st.baseline, st.structuralResistance, res_norm],
                                      dtype=np.float32))
            else:
                parts.append(np.zeros(6, dtype=np.float32))
        parts.append(np.array([x / 31.0, y / 31.0], dtype=np.float32))
        return np.concatenate(parts).astype(np.float32)

    def step(self, actions):
        self.step_calls += 1
        proposed = {}
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            if a in MOVE_DELTA:
                dx, dy = MOVE_DELTA[a]
                proposed[i] = (max(0, min(self.w - 1, x + dx)),
                               max(0, min(self.h - 1, y + dy)))
            else:
                proposed[i] = (x, y)
        counts = {}
        for p in proposed.values():
            counts[p] = counts.get(p, 0) + 1
        for i in range(self.n_agents):
            if counts[proposed[i]] == 1:
                if i == 1 and self.block_receiver:
                    continue
                if i == 0 and self.block_sender:
                    continue
                self.pos[i] = proposed[i]

        yields = [0.0, 0.0]
        for i, a in enumerate(actions):
            if a == HARVEST:
                x, y = self.pos[i]
                yv = min(self.harvest_yield, float(self.resource[y, x]))
                self.resource[y, x] -= yv
                yields[i] = yv
                if i not in self._suppress:
                    self.grid.states[(x, y)].memory += self.impulse_magnitude

        # Synthetic eligibility timing: trace cells have high activation until
        # the registered synthetic eligibility step, then activation drops.
        for st in self.grid.states.values():
            if st.memory > 0.0:
                st.activation = 0.5 if (self.t + 1) < self.eligible_after_step else 0.0

        self.resource = np.minimum(self.initial_resource,
                                   self.resource + self.resource_regen_rate)

        rewards = [0.0, 0.0]
        records = []
        for i, a in enumerate(actions):
            x, y = self.pos[i]
            st = self.grid.states[(x, y)]
            r_survival = self.reward_survival
            r_harvest = self.reward_resource * yields[i] if a == HARVEST else 0.0
            r_degrade = 0.0
            eligible = bool(st.activation < 0.01 and st.memory > 0.1)
            r_recovery = self.reward_recovery * st.memory if eligible else 0.0
            r = r_survival + r_harvest + r_degrade + r_recovery
            rewards[i] = r
            records.append({
                "agent": i, "action": int(a), "x": x, "y": y,
                "harvest": float(r_harvest), "degradation": float(r_degrade),
                "recovery": float(r_recovery), "survival": float(r_survival),
                "total": float(r), "yield": float(yields[i]),
                "res_here": float(self.resource[y, x]),
                "M_here": float(st.memory), "A_here": float(st.activation),
                "recovery_eligible": bool(eligible),
            })
        self.last_records = records
        self.t += 1
        done = self.t >= self.max_steps
        return [self._obs_single(0), self._obs_single(1)], rewards, [done, done], {}


def mock_factory(**kwargs):
    return MockEnv(max_steps=kwargs.get("max_steps", 10),
                   suppress_sender=kwargs.get("suppress_sender", False))


SYNTH = {
    "id": "SYNTH_A",
    "target": [5, 5],
    "start": [7, 5],
    "start_distance_manhattan": 2,
    "D": 3,
    "horizon": 10,
    "receiver_release_step": 2,
    "arrival_timing": "synthetic",
    "trace_age_at_release": 2,
    "resource_condition": "standard",
    "park": [5, 17],
}


def test_protocol_a_config_loading_exact_a1_a8():
    configs = pa.load_protocol_a_configs()
    assert sorted(configs) == [f"A{i}" for i in range(1, 9)]
    expected = {
        "A1": ((16, 16), (19, 16), 3, 400, 800, 0, "standard", (16, 4)),
        "A2": ((12, 13), (15, 13), 3, 400, 800, 85, "standard", (24, 13)),
        "A3": ((20, 14), (20, 17), 3, 400, 600, 0, "standard", (8, 14)),
        "A4": ((13, 20), (16, 20), 3, 400, 800, 200, "standard", (13, 8)),
        "A5": ((19, 19), (19, 16), 3, 400, 800, 0, "target_zero", (19, 31)),
        "A6": ((16, 20), (22, 20), 6, 400, 800, 0, "standard", (4, 20)),
        "A7": ((12, 20), (12, 14), 6, 300, 800, 0, "standard", (24, 20)),
        "A8": ((20, 19), (20, 13), 6, 500, 800, 300, "standard", (8, 19)),
    }
    for cid, (target, start, dist, D, horizon, release, res, park) in expected.items():
        c = configs[cid]
        assert tuple(c["target"]) == target
        assert tuple(c["start"]) == start
        assert c["start_distance_manhattan"] == dist
        assert c["D"] == D and c["horizon"] == horizon
        assert c["receiver_release_step"] == release
        assert c["resource_condition"] == res
        assert tuple(c["park"]) == park
        pa.validate_config(c)


def test_arm_registration_and_primary_diagnostic_separation():
    assert tuple(pa.ARMS) == (
        "HARVEST_IN_PLACE", "VACATED_TRACE", "SENDER_SUPPRESSED", "SELF_BUILD",
        "SCRAMBLED_TRACE", "LOCAL_M_GRADIENT_READER", "PRIVILEGED_TARGET_ORACLE",
        "NO_RECOVERY_CONTROL",
    )
    assert set(pa.PRIMARY_ARMS) == {"VACATED_TRACE", "HARVEST_IN_PLACE",
                                    "SELF_BUILD", "SENDER_SUPPRESSED"}
    assert set(pa.DIAGNOSTIC_ARMS) == {"SCRAMBLED_TRACE", "LOCAL_M_GRADIENT_READER",
                                       "PRIVILEGED_TARGET_ORACLE", "NO_RECOVERY_CONTROL"}
    assert set(pa.SUPPRESS_SENDER_ARMS) == {"HARVEST_IN_PLACE", "SENDER_SUPPRESSED", "SELF_BUILD"}
    assert set(pa.TIMELINE_EVENTS) == {
        "last_sender_harvest", "sender_first_move_away", "confirmed_sender_departure",
        "receiver_first_movement", "receiver_arrival", "first_recovery_eligible_step",
        "first_recovery_reward", "last_recovery_eligible_step",
        "receiver_harvest_opportunity", "receiver_movement_cost", "receiver_waiting_cost",
    }


def test_sender_schedule_and_departure():
    assert pa.sender_action(0, (5, 5), SYNTH) == HARVEST
    assert pa.sender_action(2, (5, 5), SYNTH) == HARVEST
    assert pa.sender_action(3, (5, 5), SYNTH) == MOVE_S  # x-first then y to (5,17)
    assert pa.sender_action(3, (5, 17), SYNTH) == REST
    res = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    tl = res["timeline_events"]
    assert tl["last_sender_harvest"] == 3
    assert tl["sender_first_move_away"] == 4
    assert tl["confirmed_sender_departure"] == 4
    # sender reaches park after 12 moves and then rests
    actions = [r["sender_action"] for r in res["time_series"]]
    assert actions[:3] == [HARVEST] * 3
    assert actions[3:15] == [MOVE_S] * 12
    assert tuple(res["time_series"][-1]["sender_pos"]) == tuple(SYNTH["park"])


def test_receiver_release_timing_and_arrival():
    res = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    # release_global = D + release_step = 5 (0-based) -> first free step is 6
    series = res["time_series"]
    for i in range(5):
        assert series[i]["receiver_action"] == REST
    assert series[5]["receiver_action"] == MOVE_W
    assert series[5]["receiver_pos"] == [6, 5]
    assert series[6]["receiver_action"] == MOVE_W
    assert series[6]["receiver_pos"] == [5, 5]
    assert res["timeline_events"]["receiver_first_movement"] == 6
    assert res["timeline_events"]["receiver_arrival"] == 7
    assert res["receiver_window_start_step_1based"] == 6
    assert res["receiver_window_steps"] == SYNTH["horizon"]


def test_harvest_in_place_placement_and_release():
    res = pa.run_arm(SYNTH, "HARVEST_IN_PLACE", env_factory=mock_factory)
    assert res["suppress_sender_impulse"] is True
    series = res["time_series"]
    # receiver stays at start during forced REST, placed at target at release
    assert series[4]["receiver_pos"] == [7, 5]
    assert series[5]["receiver_pos"] == [5, 5]
    assert series[5]["receiver_action"] == HARVEST
    assert res["timeline_events"]["receiver_arrival"] == 6


def test_movement_route_is_stepwise_not_teleport():
    res = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    positions = [r["receiver_pos"] for r in res["time_series"]]
    # receiver stays at start until release, then one grid step per move
    assert positions[4] == [7, 5]
    assert positions[5] == [6, 5]
    assert positions[6] == [5, 5]


def test_resource_condition_standard_and_target_zero():
    env = MockEnv()
    pa._apply_resource_condition(env, SYNTH)
    assert np.allclose(env.resource, 100.0)
    cfg0 = dict(SYNTH, resource_condition="target_zero")
    env2 = MockEnv()
    pa._apply_resource_condition(env2, cfg0)
    assert env2.resource[5, 5] == 0.0
    others = env2.resource.copy()
    others[5, 5] = 100.0
    assert np.allclose(others, 100.0)
    # harvest at zero-resource target yields zero, no negative resource
    env2.pos = [(5, 5), (31, 31)]
    env2.step([HARVEST, REST])
    rec = env2.last_records[0]
    assert rec["yield"] == 0.0 and rec["harvest"] == 0.0
    assert env2.resource[5, 5] >= 0.0


def test_reward_and_resource_accounting_components():
    res = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    comp = res["receiver_components"]
    assert abs(comp["total"] - (comp["survival"] + comp["harvest"]
                                + comp["degradation"] + comp["recovery"])) < 1e-12
    window_total = sum(r["receiver_reward_total"] for r in res["time_series"]
                       if r["in_receiver_window"])
    assert abs(res["receiver_return"] - window_total) < 1e-12
    # full episode return includes pre-release survival too
    assert res["receiver_return_full_episode"] > res["receiver_return"]
    # sender return is separate
    assert res["sender_return_receiver_window"]["total"] > 0.0


def test_no_recovery_control_is_accounting_counterfactual():
    vac = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    no_rec = pa.run_arm(SYNTH, "NO_RECOVERY_CONTROL", env_factory=mock_factory)
    assert vac["receiver_return"] == no_rec["receiver_return"]
    assert no_rec["no_recovery_counterfactual"] == pytest.approx(
        vac["receiver_return"] - vac["receiver_components"]["recovery"])
    assert no_rec["no_recovery_counterfactual"] < vac["receiver_return"]
    assert no_rec["diagnostic_only"] is True


def test_all_eleven_timeline_events_present_and_timestamps():
    res = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    tl = res["timeline_events"]
    assert set(tl.keys()) == set(pa.TIMELINE_EVENTS)
    assert tl["last_sender_harvest"] == 3
    assert tl["sender_first_move_away"] == 4
    assert tl["confirmed_sender_departure"] == 4
    assert tl["receiver_first_movement"] == 6
    assert tl["receiver_arrival"] == 7
    assert tl["first_recovery_eligible_step"] == 4  # after sender departure
    assert tl["first_recovery_reward"] == 7  # arrives at eligible target
    assert tl["last_recovery_eligible_step"] == 15
    assert tl["receiver_harvest_opportunity"]["steps_at_target_with_resource_gt_0"] == 8
    assert tl["receiver_harvest_opportunity"]["summed_potential_yield"] > 0.0
    assert tl["receiver_movement_cost"]["movement_steps"] == 2
    assert tl["receiver_movement_cost"]["foregone_harvest_reward"] == pytest.approx(0.2)
    assert tl["receiver_waiting_cost"]["rest_steps_before_first_recovery_reward"] == 0


def test_waiting_cost_accounting_before_first_recovery_reward():
    def delayed_factory(**kwargs):
        return MockEnv(max_steps=kwargs.get("max_steps", 10),
                       suppress_sender=kwargs.get("suppress_sender", False),
                       eligible_after_step=9)
    res = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=delayed_factory)
    tl = res["timeline_events"]
    assert tl["first_recovery_eligible_step"] == 9
    assert tl["first_recovery_reward"] == 9
    # receiver arrived step 7; REST at target on step 8 strictly before reward
    assert tl["receiver_waiting_cost"]["rest_steps_before_first_recovery_reward"] == 1
    assert tl["receiver_waiting_cost"]["foregone_harvest_reward_vs_harvest"] == pytest.approx(0.1)


def test_trace_eligibility_detection_and_suppression():
    vac = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    sup = pa.run_arm(SYNTH, "SENDER_SUPPRESSED", env_factory=mock_factory)
    assert vac["eligible_steps_in_window"] > 0
    assert vac["timeline_events"]["first_recovery_eligible_step"] is not None
    assert sup["eligible_steps_in_window"] == 0
    assert sup["timeline_events"]["first_recovery_eligible_step"] is None
    assert sup["suppress_sender_impulse"] is True
    assert vac["suppress_sender_impulse"] is False
    # self-build receiver deposits its own trace at target
    sb = pa.run_arm(SYNTH, "SELF_BUILD", env_factory=mock_factory)
    assert sb["suppress_sender_impulse"] is True
    assert sb["eligible_steps_in_window"] > 0


def test_invalid_run_classification_reasons():
    # blocked receiver -> no arrival and no eligibility in window
    def blocked_factory(**kwargs):
        return MockEnv(max_steps=kwargs.get("max_steps", 10),
                       suppress_sender=kwargs.get("suppress_sender", False),
                       block_receiver=True)
    res = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=blocked_factory)
    reasons = pa.classify_invalid_run(SYNTH, res)
    assert "receiver_cannot_reach_target_in_primary_arm" in reasons
    assert "target_not_recovery_eligible_within_horizon" not in reasons
    # never-eligible target trace -> target_not_recovery_eligible reason
    def never_eligible_factory(**kwargs):
        return MockEnv(max_steps=kwargs.get("max_steps", 10),
                       suppress_sender=kwargs.get("suppress_sender", False),
                       eligible_after_step=999)
    res_ne = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=never_eligible_factory)
    reasons_ne = pa.classify_invalid_run(SYNTH, res_ne)
    assert "target_not_recovery_eligible_within_horizon" in reasons_ne
    assert "receiver_cannot_reach_target_in_primary_arm" not in reasons_ne
    # blocked sender never vacates
    def blocked_sender_factory(**kwargs):
        return MockEnv(max_steps=kwargs.get("max_steps", 10),
                       suppress_sender=kwargs.get("suppress_sender", False),
                       block_sender=True)
    res2 = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=blocked_sender_factory)
    reasons2 = pa.classify_invalid_run(SYNTH, res2)
    assert "sender_failed_to_vacate_by_deadline" in reasons2
    # valid run has no reasons
    res3 = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    assert pa.classify_invalid_run(SYNTH, res3) == []


def test_invalid_configuration_counts_as_failure_not_dropped():
    def blocked_factory(**kwargs):
        return MockEnv(max_steps=kwargs.get("max_steps", 10),
                       suppress_sender=kwargs.get("suppress_sender", False),
                       block_receiver=True)
    ev = pa.evaluate_configuration(SYNTH, env_factory=blocked_factory)
    assert ev["valid"] is False
    assert ev["success"] is False
    assert ev["contrasts"]["valid"] is False
    assert "receiver_cannot_reach_target_in_primary_arm" in ev["invalid_reasons"]


def test_contrasts_margin_and_gate_aggregation_with_mock_returns():
    # evaluate_configuration with MockEnv computes contrasts from arm returns
    ev = pa.evaluate_configuration(SYNTH, env_factory=mock_factory)
    returns = ev["primary_returns"]
    c = ev["contrasts"]
    assert c["practical_margin"] == pytest.approx(0.10 * returns["HARVEST_IN_PLACE"])
    assert c["contrasts"]["delta_harvest"] == pytest.approx(
        returns["VACATED_TRACE"] - returns["HARVEST_IN_PLACE"])
    assert c["contrasts"]["delta_selfbuild"] == pytest.approx(
        returns["VACATED_TRACE"] - returns["SELF_BUILD"])
    assert c["contrasts"]["delta_suppressed"] == pytest.approx(
        returns["VACATED_TRACE"] - returns["SENDER_SUPPRESSED"])
    # synthetic gate: 7 of 8 pass, oracle huge value ignored
    outcomes = {}
    for i in range(1, 9):
        r = {"VACATED_TRACE": 120.0, "HARVEST_IN_PLACE": 100.0,
             "SELF_BUILD": 100.0, "SENDER_SUPPRESSED": 100.0}
        if i == 8:
            r["VACATED_TRACE"] = 105.0
        outcomes[f"A{i}"] = {
            "returns": r,
            "PRIVILEGED_TARGET_ORACLE": 1e6,
            "LOCAL_M_GRADIENT_READER": 1e6,
        }
    g = protocol_a_gate(outcomes)
    assert g["gate_pass"] is True and g["n_success"] == 7
    assert g["oracle_excluded"] is True


def test_oracle_and_local_reader_diagnostic_separation():
    oracle = pa.run_arm(SYNTH, "PRIVILEGED_TARGET_ORACLE", env_factory=mock_factory)
    assert oracle["oracle_diagnostic_only"] is True
    assert oracle["is_primary_arm"] is False and oracle["is_diagnostic_arm"] is True
    # oracle never harvests
    assert all(r["receiver_action"] != HARVEST for r in oracle["time_series"])
    reader = pa.run_arm(SYNTH, "LOCAL_M_GRADIENT_READER", env_factory=mock_factory)
    assert reader["local_reader_diagnostic_only"] is True
    assert reader["is_primary_arm"] is False and reader["is_diagnostic_arm"] is True
    # local reader never teleports and receives an observation only from local block
    assert all(abs(r["receiver_pos"][0] - 7) <= SYNTH["horizon"]
               for r in reader["time_series"])


def test_scrambled_trace_uses_permuted_observation():
    vac = pa.run_arm(SYNTH, "VACATED_TRACE", env_factory=mock_factory)
    scr = pa.run_arm(SYNTH, "SCRAMBLED_TRACE", env_factory=mock_factory)
    assert scr["scrambled_obs_seen"] == SYNTH["horizon"]
    assert scr["receiver_return"] == pytest.approx(vac["receiver_return"])
    assert any(r["receiver_obs_scrambled"] for r in scr["time_series"]
               if r["in_receiver_window"])
