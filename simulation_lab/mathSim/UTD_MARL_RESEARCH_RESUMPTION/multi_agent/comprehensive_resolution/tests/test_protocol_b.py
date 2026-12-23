"""Deterministic synthetic tests for the Protocol B four-generation runner."""
from __future__ import annotations

import numpy as np
import pytest

from preflight import protocol_b_runner as pb
from preflight.common import init_production_backend
from preflight.scalar_observation_wrapper import HARVEST, REST, MOVE_E, MOVE_W
from preflight.statistical_validation import (
    protocol_b_decomposition,
    protocol_b_gate,
    protocol_b_unit_result,
    relative_effect,
)
import turnover_handover as th

SYNTH = {
    "id": "SYNTH_B",
    "target": [5, 5],
    "spawn_start": [7, 5],
    "start_distance_manhattan": 2,
    "D_primary": 400,
    "resource_condition": "standard",
    "park": [5, 17],
}


def test_protocol_b_config_loading_exact_b1_b8():
    configs = pb.load_protocol_b_configs()
    assert sorted(configs) == [f"B{i}" for i in range(1, 9)]
    expected = {
        "B1": ((16, 16), (19, 16), 3, "standard", (16, 4)),
        "B2": ((12, 13), (15, 13), 3, "standard", (24, 13)),
        "B3": ((20, 14), (20, 17), 3, "standard", (8, 14)),
        "B4": ((13, 20), (16, 20), 3, "standard", (13, 8)),
        "B5": ((19, 19), (19, 16), 3, "target_zero", (19, 31)),
        "B6": ((16, 20), (22, 20), 6, "standard", (4, 20)),
        "B7": ((12, 20), (12, 14), 6, "standard", (24, 20)),
        "B8": ((20, 19), (20, 13), 6, "standard", (8, 19)),
    }
    for cid, (target, spawn, dist, res, park) in expected.items():
        c = configs[cid]
        assert tuple(c["target"]) == target
        assert tuple(c["spawn_start"]) == spawn
        assert c["start_distance_manhattan"] == dist
        assert c["D_primary"] == 400
        assert c["resource_condition"] == res
        assert tuple(c["park"]) == park
        pb.validate_config(c)
    man = pb.load_protocol_b_manifest()
    assert man["generations"] == 4 and man["steps_per_generation"] == 400
    assert man["arms"] == ["INHERITANCE", "RESET"]
    assert pb.GENERATIONS == 4 and pb.STEPS_PER_GENERATION == 400
    assert pb.CONTROLLERS == ("T1_primary_scripted", "T2_secondary_local_reader")


def test_exactly_13_registered_substrate_fields():
    assert len(pb.STATE_ATTRS) == 13
    assert set(pb.STATE_ATTRS) == set(pb.load_protocol_b_manifest()
                                      ["handover_matching"]["substrate_fields_13"])
    assert len(th.STATE_ATTRS) == 13


def test_four_generation_transition_sequence_and_budget():
    res = pb.run_arm(SYNTH, "INHERITANCE", "T1_primary_scripted",
                     generations=4, steps_per_generation=3)
    assert res["generations"] == 4 and res["steps_per_generation"] == 3
    assert res["total_steps"] == 12
    assert [g["generation"] for g in res["per_generation"]] == [0, 1, 2, 3]
    assert [g["active_idx"] for g in res["per_generation"]] == [0, 1, 0, 1]
    assert [g["parked_idx"] for g in res["per_generation"]] == [1, 0, 1, 0]
    assert [h["boundary"] for h in res["handover_states"]] == ["g0->g1", "g1->g2", "g2->g3"]
    for g in res["per_generation"]:
        assert len(g["active_actions"]) == 3
        assert len(g["parked_actions"]) == 3
        assert all(a == REST for a in g["parked_actions"])
        assert g["parked_forced_rest"] is True
    # T2 generation 0 builder uses HARVEST; later generations use observations
    res_t2 = pb.run_arm(SYNTH, "INHERITANCE", "T2_secondary_local_reader",
                        generations=4, steps_per_generation=3)
    obs_seen = [m["observations_seen"] for m in res_t2["controller_metadata"]]
    assert obs_seen[0] == 0 and obs_seen[1:] == [3, 3, 3]


def test_substrate_preservation_and_reset_actual_handover():
    inh = pb.run_arm(SYNTH, "INHERITANCE", "T1_primary_scripted",
                     generations=4, steps_per_generation=60)
    res = pb.run_arm(SYNTH, "RESET", "T1_primary_scripted",
                     generations=4, steps_per_generation=60)
    # after generation-0 harvest, inheritance preserves nonzero trace
    inh_g0_end = inh["per_generation"][0]["end_state"]
    assert inh_g0_end["target_M"] > 0.0
    inh_h = inh["handover_states"][0]["state_after_handover"]
    assert inh_h["target_M"] == pytest.approx(inh_g0_end["target_M"])
    assert inh_h["target_fields_13"] == inh_g0_end["target_fields_13"]
    # reset arm handover substrate is blank production grid
    res_h = res["handover_states"][0]["state_after_handover"]
    assert res_h["target_A"] == 0.0 and res_h["target_M"] == 0.0
    assert res_h["target_D"] == 0.0 and res_h["target_B"] == 0.0
    assert res_h["target_S"] == 0.5
    assert res_h["target_fields_13"] == {
        **{k: 0.0 for k in pb.STATE_ATTRS}, "structuralResistance": 0.5}
    assert len(res_h["target_fields_13"]) == 13


def test_non_substrate_handover_state_matched():
    ma_env = init_production_backend()
    from faithful_marl_env import HARVEST, REST
    e1 = ma_env.make_ma_env("A", seed=0, max_steps=10)
    e2 = ma_env.make_ma_env("A", seed=0, max_steps=10)
    for e in (e1, e2):
        e.reset()
        e.pos = [(16, 16), (16, 4)]
        for _ in range(4):
            e.step([HARVEST, REST])
    pre = th.snapshot_handover_state(e1)
    pre_resource = pre["resource"].copy()
    th.apply_handover(e1, "inherit", reset_resource=False, active_idx=1, parked_idx=0,
                      spawn_pos=(19, 16), park_pos=(16, 4))
    th.apply_handover(e2, "reset", reset_resource=False, active_idx=1, parked_idx=0,
                      spawn_pos=(19, 16), park_pos=(16, 4))
    p1 = th.snapshot_handover_state(e1)
    p2 = th.snapshot_handover_state(e2)
    assert np.array_equal(p1["resource"], p2["resource"])
    assert np.array_equal(p1["resource"], pre_resource)
    assert p1["pos"] == p2["pos"] == [(16, 4), (19, 16)]
    assert p1["t"] == p2["t"] == 0
    assert p1["last_records"] == p2["last_records"] == []
    # only substrate differs
    assert p1["substrate"] != p2["substrate"]
    assert all(p1["substrate"][k] == pre["substrate"][k] for k in pre["substrate"])
    # identical reward on unaffected parked cell
    e1.pos = [(16, 4), (20, 20)]
    e2.pos = [(16, 4), (20, 20)]
    e1.step([REST, REST])
    e2.step([REST, REST])
    assert abs(e1.last_records[0]["total"] - e2.last_records[0]["total"]) < 1e-12


def test_resource_preserve_both_primary_arms():
    for arm in pb.ARMS:
        res = pb.run_arm(SYNTH, arm, "T1_primary_scripted",
                         resource_treatment="preserve",
                         generations=4, steps_per_generation=3)
        for idx, h in enumerate(res["handover_states"]):
            before = res["per_generation"][idx]["end_state"]["resource_sum"]
            after = h["state_after_handover"]["resource_sum"]
            assert after == pytest.approx(before)


def test_resource_reset_both_sensitivity_arms_never_one_arm():
    for arm in pb.ARMS:
        res = pb.run_arm(SYNTH, arm, "T1_primary_scripted",
                         resource_treatment="reset",
                         generations=4, steps_per_generation=3)
        for h in res["handover_states"]:
            assert h["state_after_handover"]["resource_sum"] == pytest.approx(32 * 32 * 100.0)
    # evaluate_configuration applies shared treatment to both arms
    ev = pb.evaluate_configuration(SYNTH, "T1_primary_scripted",
                                   resource_treatment="reset",
                                   generations=2, steps_per_generation=2)
    assert ev["resource_treatment"] == "reset"
    assert ev["resource_treatment_applied_to_both_arms"] is True
    assert ev["arm_results"]["INHERITANCE"]["resource_treatment"] == "reset"
    assert ev["arm_results"]["RESET"]["resource_treatment"] == "reset"
    with pytest.raises(ValueError):
        pb.run_arm(SYNTH, "INHERITANCE", "T1_primary_scripted",
                   resource_treatment="one_arm_only")


def test_controller_reinitialization_and_continuous_accounting():
    res = pb.run_arm(SYNTH, "INHERITANCE", "T1_primary_scripted",
                     generations=4, steps_per_generation=4)
    assert len(res["controller_metadata"]) == 4
    assert all(m["fresh_instance"] for m in res["controller_metadata"])
    assert res["fresh_controller_per_generation"] is True
    assert res["continuous_reward_accounting"] is True
    # continuous total equals sum of per-generation active returns
    per_gen_sum = sum(g["active"]["total"] for g in res["per_generation"])
    assert res["primary_W"] == pytest.approx(per_gen_sum)
    assert res["decomposition"]["primary_W_active_only"] == pytest.approx(per_gen_sum)
    # per-generation components decompose total
    for g in res["per_generation"]:
        a = g["active"]
        assert a["total"] == pytest.approx(a["survival"] + a["harvest"]
                                           + a["degradation"] + a["recovery"])


def test_parked_rest_and_reward_exclusion_and_all_agent_welfare():
    res = pb.run_arm(SYNTH, "INHERITANCE", "T1_primary_scripted",
                     generations=4, steps_per_generation=4)
    assert res["parked_excluded_from_primary_W"] is True
    for g in res["per_generation"]:
        assert all(a == REST for a in g["parked_actions"])
        assert g["parked"]["total"] == pytest.approx(0.01 * 4)
        assert g["parked"]["harvest"] == 0.0
    assert res["parked_total"] == pytest.approx(4 * 4 * 0.01)
    assert res["primary_W"] == pytest.approx(
        sum(g["active"]["total"] for g in res["per_generation"]))
    assert res["all_agent_W_including_parked"] == pytest.approx(
        res["primary_W"] + res["parked_total"])
    dec = res["decomposition"]
    assert dec["per_agent_slot"]["active"]["total"] == pytest.approx(res["primary_W"])
    assert dec["per_agent_slot"]["parked"]["total"] == pytest.approx(res["parked_total"])


def test_per_generation_return_decomposition_and_recovery_harvest():
    per_gen = [
        {"generation": g,
         "active": {"total": 10.0 + g, "survival": 1.0, "harvest": 7.0 + g,
                    "degradation": -0.5, "recovery": 2.5},
         "parked": {"total": 1.0, "survival": 1.0, "harvest": 0.0,
                    "degradation": 0.0, "recovery": 0.0}}
        for g in range(4)
    ]
    dec = protocol_b_decomposition(per_gen)
    assert dec["primary_W_active_only"] == pytest.approx(sum(10.0 + g for g in range(4)))
    assert dec["parked_total"] == pytest.approx(4.0)
    assert dec["all_agent_W_including_parked"] == pytest.approx(dec["primary_W_active_only"] + 4.0)
    assert dec["active_components"]["recovery"] == pytest.approx(10.0)
    assert dec["active_components"]["harvest"] == pytest.approx(28.0 + 6.0)
    assert [x["generation"] for x in dec["per_generation"]] == [0, 1, 2, 3]
    assert all(x["all_agent_total"] == pytest.approx(x["active"]["total"] + 1.0)
               for x in dec["per_generation"])


def test_delta_w_relative_effect_and_zero_denominator():
    ev = pb.evaluate_configuration(SYNTH, "T1_primary_scripted",
                                   generations=2, steps_per_generation=3)
    u = ev["unit_result"]
    assert u["valid"] is True
    assert u["delta_W_inherit"] == pytest.approx(u["W_inherit"] - u["W_reset"])
    assert u["relative_effect"]["absolute_delta"] == pytest.approx(u["delta_W_inherit"])
    if u["W_reset"] != 0:
        assert u["relative_effect"]["relative_to_reset"] == pytest.approx(
            u["delta_W_inherit"] / u["W_reset"])
    z = relative_effect(5.0, 0.0, 5.0)
    assert z["zero_denominator"] is True and z["flagged"] is True
    assert z["relative_to_reset"] is None
    assert z["relative_to_inherit"] == pytest.approx(1.0)
    u0 = protocol_b_unit_result("Bx", 5.0, 0.0)
    assert u0["margin_met"] is True and u0["unit_success"] is True
    u0_neg = protocol_b_unit_result("Bx", -1.0, 0.0)
    assert u0_neg["margin_met"] is False and u0_neg["unit_success"] is False


def test_exact_paired_sign_flip_protocol_b_gate():
    units = [protocol_b_unit_result(f"B{i}", 120.0, 100.0) for i in range(1, 9)]
    g = protocol_b_gate(units)
    assert g["n_units"] == 8
    assert g["sign_flip_test"]["n_permutations"] == 256
    assert g["sign_flip_test"]["p_value"] == pytest.approx(1 / 256)
    assert g["gate_pass"] is True
    # one unit fails 10% margin -> gate fails
    units2 = [protocol_b_unit_result(f"B{i}", 120.0, 100.0) for i in range(1, 8)]
    units2.append(protocol_b_unit_result("B8", 105.0, 100.0))
    g2 = protocol_b_gate(units2)
    assert g2["gate_pass"] is False and g2["all_valid_units_meet_10pct_margin"] is False
    # invalid unit counted failure
    units3 = [protocol_b_unit_result(f"B{i}", 120.0, 100.0) for i in range(1, 9)]
    units3[0] = protocol_b_unit_result("B1", 120.0, 100.0, valid=False,
                                       invalid_reasons=["forced failure"])
    g3 = protocol_b_gate(units3)
    assert g3["gate_pass"] is False and "B1" in g3["invalid_units"]


def test_failure_and_invalid_unit_reporting_not_dropped():
    ma_env = init_production_backend()
    calls = {"n": 0}

    def failing_second_call_factory(max_steps):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("synthetic reset-arm failure")
        return ma_env.make_ma_env("A", seed=0, max_steps=max_steps)

    ev = pb.evaluate_configuration(SYNTH, "T1_primary_scripted",
                                   generations=2, steps_per_generation=2,
                                   env_factory=failing_second_call_factory)
    assert ev["valid"] is False
    assert any("RESET_run_failed" in r for r in ev["invalid_reasons"])
    assert ev["arm_results"]["INHERITANCE"]["primary_W"] is not None
    assert ev["arm_results"]["RESET"]["primary_W"] is None
    assert ev["unit_result"]["valid"] is False
    assert ev["unit_result"]["unit_success"] is False


def test_t1_controller_three_generation_modes():
    ma_env = init_production_backend()
    from faithful_marl_env import HARVEST, REST, MOVE_E, MOVE_W

    class FakeState:
        def __init__(self, a, m):
            self.activation = a
            self.memory = m

    class FakeEnv:
        def __init__(self, target_state, pos):
            self.grid = type("G", (), {"states": {(5, 5): FakeState(*target_state)}})()
            self.pos = [(5, 17), tuple(pos)]  # active slot 1 in generations >= 1

    # generation 0 builder
    c0 = pb.T1PrimaryScriptedController(SYNTH, 0, 0)
    assert c0.act(FakeEnv((0.0, 0.0), (5, 5)), 0) == HARVEST
    assert c0.deployable is False and c0.uses_target_coordinates is True
    # eligible trace: route to target, then REST
    c1 = pb.T1PrimaryScriptedController(SYNTH, 1, 1)
    env = FakeEnv((0.0, 0.2), (7, 5))
    assert c1.act(env, 1) == MOVE_W
    env.pos[1] = (5, 5)
    assert c1.act(env, 1) == REST
    # trace present but activation high: HARVEST at start until eligible, then route/REST
    c2 = pb.T1PrimaryScriptedController(SYNTH, 1, 1)
    env2 = FakeEnv((0.5, 0.2), (7, 5))
    assert c2.act(env2, 1) == HARVEST
    env2.grid.states[(5, 5)].activation = 0.0
    assert c2.act(env2, 1) == MOVE_W
    env2.pos[1] = (5, 5)
    assert c2.act(env2, 1) == REST
    # no usable trace: route to target then HARVEST
    c3 = pb.T1PrimaryScriptedController(SYNTH, 1, 1)
    env3 = FakeEnv((0.0, 0.0), (7, 5))
    assert c3.act(env3, 1) == MOVE_W
    env3.pos[1] = (5, 5)
    assert c3.act(env3, 1) == HARVEST


def test_t2_controller_operates_only_from_local_observation():
    def make_obs(m_values):
        obs = np.zeros(32, dtype=np.float32)
        for b, m in enumerate(m_values):  # self,N,S,W,E
            obs[b * 6 + 1] = m
        return obs

    class OnlyObsEnv:
        def __init__(self, obs):
            self._obs = obs

        def _obs_single(self, idx):
            return self._obs

    c = pb.T2SecondaryLocalReaderController(SYNTH, 1, 1)
    assert c.deployable is True and c.uses_target_coordinates is False
    # max observed M < 1e-3 -> HARVEST in place
    assert c.act(OnlyObsEnv(make_obs([0.0, 0.0, 0.0, 0.0, 0.0])), 1) == HARVEST
    # ascend gradient toward strongest neighbour (E has max)
    c2 = pb.T2SecondaryLocalReaderController(SYNTH, 1, 1)
    assert c2.act(OnlyObsEnv(make_obs([0.01, 0.0, 0.0, 0.0, 0.5])), 1) == MOVE_E
    # local maximum -> REST and latch
    c3 = pb.T2SecondaryLocalReaderController(SYNTH, 1, 1)
    obs_max = make_obs([0.6, 0.1, 0.1, 0.1, 0.1])
    assert c3.act(OnlyObsEnv(obs_max), 1) == REST
    assert c3.local_reader.latched is True
    assert c3.act(OnlyObsEnv(make_obs([0.01, 0.9, 0.0, 0.0, 0.0])), 1) == REST
    # generation 0 builder harvests regardless of observation
    c0 = pb.T2SecondaryLocalReaderController(SYNTH, 0, 0)
    assert c0.act(OnlyObsEnv(make_obs([0.0, 0.0, 0.0, 0.0, 0.0])), 0) == HARVEST
