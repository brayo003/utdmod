"""Synthetic tests of the frozen statistical plan implementation.

All values are synthetic; nothing here is an experimental outcome.
"""
from __future__ import annotations

import math
import pytest

from preflight import statistical_validation as sv


def test_exact_sign_flip_known_values():
    r = sv.exact_sign_flip_p([1.0] * 8)
    assert r["n_units"] == 8
    assert r["n_permutations"] == 256
    assert r["min_one_sided_p"] == 1.0 / 256.0
    assert r["p_value"] == pytest.approx(1.0 / 256.0)
    neg = sv.exact_sign_flip_p([-1.0] * 8)
    assert neg["p_value"] == 1.0
    mixed = sv.exact_sign_flip_p([1.0] * 7 + [-1.0])
    assert mixed["p_value"] == pytest.approx(9.0 / 256.0)
    two = sv.exact_sign_flip_p([1.0, -1.0], alternative="two-sided")
    assert two["p_value"] == pytest.approx(1.0)
    with pytest.raises(ValueError):
        sv.exact_sign_flip_p([])
    with pytest.raises(ValueError):
        sv.exact_sign_flip_p([1.0] * 21)
    with pytest.raises(ValueError):
        sv.exact_sign_flip_p([1.0], alternative="bogus")


def test_sign_flip_ci_synthetic():
    ci = sv.exact_sign_flip_ci([1.0] * 8)
    assert ci["ci_low"] is not None and ci["ci_high"] is not None
    assert ci["ci_low"] <= ci["ci_high"]


def test_fixed_sequence_gatekeeping_alpha_and_stopping():
    fs = sv.fixed_sequence_gatekeeping([0.01, 0.02, 0.20], alpha=0.05,
                                       names=["p1", "p2", "p3"])
    assert [d["rejected"] for d in fs["decisions"]] == [True, True, False]
    assert fs["decisions"][2]["decision"] == "fail_to_reject"
    assert fs["stopped_at_first_failure"] is True
    fs2 = sv.fixed_sequence_gatekeeping([0.01, 0.20, 0.01])
    assert fs2["decisions"][1]["rejected"] is False
    assert fs2["decisions"][2]["decision"] == "not_tested"
    fs_stop = sv.fixed_sequence_gatekeeping([0.20, 0.001, 0.001])
    assert all(not d["rejected"] for d in fs_stop["decisions"])
    assert fs_stop["any_rejected"] is False
    # exact alpha boundary rejects
    fs3 = sv.fixed_sequence_gatekeeping([0.05])
    assert fs3["decisions"][0]["rejected"] is True


def test_protocol_a_contrasts_margin_and_invalid():
    returns = {"VACATED_TRACE": 120.0, "HARVEST_IN_PLACE": 100.0,
               "SELF_BUILD": 100.0, "SENDER_SUPPRESSED": 100.0}
    c = sv.protocol_a_contrasts(returns)
    assert c["practical_margin"] == pytest.approx(10.0)
    assert c["contrasts"]["delta_harvest"] == pytest.approx(20.0)
    assert c["contrasts"]["delta_selfbuild"] == pytest.approx(20.0)
    assert c["contrasts"]["delta_suppressed"] == pytest.approx(20.0)
    assert c["success"] is True and c["valid"] is True
    # exactly at margin passes (>=)
    c_edge = sv.protocol_a_contrasts({
        "VACATED_TRACE": 110.0, "HARVEST_IN_PLACE": 100.0,
        "SELF_BUILD": 100.0, "SENDER_SUPPRESSED": 100.0})
    assert c_edge["meets_margin"]["delta_harvest"] is True
    # invalid run fails even with large contrasts
    c_inv = sv.protocol_a_contrasts(returns, invalid_reasons=["sender failed"])
    assert c_inv["valid"] is False and c_inv["success"] is False
    with pytest.raises(KeyError):
        sv.protocol_a_contrasts({"VACATED_TRACE": 1.0})


def test_protocol_a_gate_7_of_8_fixed_sequence_and_invalid():
    outcomes = {}
    for i in range(1, 9):
        returns = {"VACATED_TRACE": 120.0, "HARVEST_IN_PLACE": 100.0,
                   "SELF_BUILD": 100.0, "SENDER_SUPPRESSED": 100.0}
        if i == 8:
            returns["VACATED_TRACE"] = 105.0  # fails margin
        outcomes[f"A{i}"] = {"returns": returns,
                             "PRIVILEGED_TARGET_ORACLE": 1e9}
    g = sv.protocol_a_gate(outcomes)
    assert g["n_units"] == 8
    assert g["n_success"] == 7 and g["gate_pass"] is True
    assert g["config_count_criterion_met"] is True
    assert g["oracle_excluded"] is True
    assert set(g["sign_flip_tests"]) == {"delta_harvest", "delta_selfbuild",
                                         "delta_suppressed"}
    assert g["fixed_sequence"]["alpha"] == 0.05
    # 6 of 8 fails
    outcomes["A7"]["returns"] = dict(outcomes["A8"]["returns"])
    g2 = sv.protocol_a_gate(outcomes)
    assert g2["n_success"] == 6 and g2["gate_pass"] is False
    # invalid counts as failure and is reported
    outcomes3 = {k: {"returns": dict(v["returns"])} for k, v in outcomes.items()}
    outcomes3["A1"] = {"returns": {"VACATED_TRACE": 120.0,
                                   "HARVEST_IN_PLACE": 100.0,
                                   "SELF_BUILD": 100.0,
                                   "SENDER_SUPPRESSED": 100.0},
                       "invalid_reasons": ["sender failed"]}
    # restore A7 so only A1 invalid and A8 fails margin -> 6 successes
    outcomes3["A7"] = {"returns": {"VACATED_TRACE": 120.0,
                                   "HARVEST_IN_PLACE": 100.0,
                                   "SELF_BUILD": 100.0,
                                   "SENDER_SUPPRESSED": 100.0}}
    g3 = sv.protocol_a_gate(outcomes3)
    assert g3["invalid_configurations"] == ["A1"]
    assert g3["n_success"] == 6 and g3["gate_pass"] is False
    # wrong number of configs rejected
    with pytest.raises(ValueError):
        sv.protocol_a_gate({"A1": outcomes["A1"]})


def test_protocol_b_decomposition_and_relative_effect():
    per_gen = [
        {"generation": g,
         "active": {"total": 10.0, "survival": 4.0, "harvest": 5.0,
                    "degradation": -0.5, "recovery": 1.5},
         "parked": {"total": 4.0, "survival": 4.0, "harvest": 0.0,
                    "degradation": 0.0, "recovery": 0.0}}
        for g in range(4)
    ]
    dec = sv.protocol_b_decomposition(per_gen)
    assert dec["primary_W_active_only"] == pytest.approx(40.0)
    assert dec["parked_total"] == pytest.approx(16.0)
    assert dec["all_agent_W_including_parked"] == pytest.approx(56.0)
    assert dec["parked_excluded_from_primary_W"] is True
    assert len(dec["per_generation"]) == 4
    assert dec["active_components"]["harvest"] == pytest.approx(20.0)
    assert dec["parked_components"]["survival"] == pytest.approx(16.0)
    # zero denominator handling
    z = sv.relative_effect(5.0, 0.0, 5.0)
    assert z["zero_denominator"] is True and z["flagged"] is True
    assert z["relative_to_reset"] is None
    assert z["relative_to_inherit"] == pytest.approx(1.0)
    nz = sv.relative_effect(20.0, 100.0, 120.0)
    assert nz["zero_denominator"] is False
    assert nz["relative_to_reset"] == pytest.approx(0.2)
    assert nz["relative_to_inherit"] == pytest.approx(20.0 / 120.0)


def test_protocol_b_unit_margin_and_zero_denominator():
    u = sv.protocol_b_unit_result("B1", 120.0, 100.0)
    assert u["delta_W_inherit"] == pytest.approx(20.0)
    assert u["practical_margin"] == pytest.approx(10.0)
    assert u["margin_met"] is True and u["unit_success"] is True
    # exactly 10% passes
    u_edge = sv.protocol_b_unit_result("B1", 110.0, 100.0)
    assert u_edge["margin_met"] is True
    # below 10% fails
    u_fail = sv.protocol_b_unit_result("B1", 105.0, 100.0)
    assert u_fail["margin_met"] is False and u_fail["unit_success"] is False
    # negative delta fails
    u_neg = sv.protocol_b_unit_result("B1", 90.0, 100.0)
    assert u_neg["margin_met"] is False
    # zero denominator: positive delta passes, negative fails
    u0 = sv.protocol_b_unit_result("B1", 5.0, 0.0)
    assert u0["margin_met"] is True and u0["relative_effect"]["zero_denominator"]
    u0n = sv.protocol_b_unit_result("B1", -1.0, 0.0)
    assert u0n["margin_met"] is False
    # invalid unit fails even with margin
    u_inv = sv.protocol_b_unit_result("B1", 120.0, 100.0, valid=False,
                                      invalid_reasons=["failure"])
    assert u_inv["valid"] is False and u_inv["unit_success"] is False


def test_protocol_b_gate_exact_sign_flip_margin_and_invalid():
    units = [sv.protocol_b_unit_result(f"B{i}", 120.0, 100.0) for i in range(1, 9)]
    g = sv.protocol_b_gate(units)
    assert g["n_units"] == 8
    assert g["sign_flip_test"]["n_permutations"] == 256
    assert g["sign_flip_test"]["p_value"] == pytest.approx(1.0 / 256.0)
    assert g["gate_pass"] is True
    # one unit fails margin -> gate fails
    units2 = [sv.protocol_b_unit_result(f"B{i}", 120.0, 100.0) for i in range(1, 8)]
    units2.append(sv.protocol_b_unit_result("B8", 105.0, 100.0))
    assert sv.protocol_b_gate(units2)["gate_pass"] is False
    # invalid unit -> gate fails and reported
    units3 = [sv.protocol_b_unit_result(f"B{i}", 120.0, 100.0) for i in range(1, 9)]
    units3[0] = sv.protocol_b_unit_result("B1", 120.0, 100.0, valid=False,
                                          invalid_reasons=["forced"])
    g3 = sv.protocol_b_gate(units3)
    assert g3["gate_pass"] is False and g3["invalid_units"] == ["B1"]
    with pytest.raises(ValueError):
        sv.protocol_b_gate(units[:7])


def test_gate_b_independent_units_rates_uncertainty_ratio_oracle():
    rows = []
    for i in range(10):
        rows.append({"unit_id": f"U{i}", "arm": "BLIND", "discovered": i < 2})
        rows.append({"unit_id": f"U{i}", "arm": "M_ONLY", "discovered": i < 6})
        rows.append({"unit_id": f"U{i}", "arm": "PRIVILEGED_TARGET_ORACLE",
                     "discovered": True})
    gb = sv.gate_b_evaluate(rows)
    assert gb["per_arm"]["BLIND"]["absolute_rate"] == pytest.approx(0.2)
    assert gb["per_arm"]["M_ONLY"]["absolute_rate"] == pytest.approx(0.6)
    lo, hi = gb["per_arm"]["M_ONLY"]["uncertainty_interval_95_wilson"]
    assert 0.0 <= lo <= 0.6 <= hi <= 1.0
    assert gb["ratios_vs_blind"]["M_ONLY"]["ratio_vs_blind"] == pytest.approx(3.0)
    assert gb["ratios_vs_blind"]["M_ONLY"]["criterion_2x_blind"] is True
    assert gb["oracle_excluded_from_deployable_evidence"] is True
    assert gb["oracle_rate"] == pytest.approx(1.0)
    assert "PRIVILEGED_TARGET_ORACLE" not in gb["ratios_vs_blind"]
    # duplicate (unit, arm) rejected: prevents pseudoreplication
    with pytest.raises(ValueError):
        sv.gate_b_evaluate(rows + [rows[0]])
    # zero blind baseline flagged and ratio undefined
    rows_zero = ([{"unit_id": f"Z{i}", "arm": "BLIND", "discovered": False}
                  for i in range(5)]
                 + [{"unit_id": f"Z{i}", "arm": "M_ONLY", "discovered": i < 1}
                    for i in range(5)])
    gbz = sv.gate_b_evaluate(rows_zero)
    assert gbz["near_zero_blind_baseline"] is True
    assert gbz["ratios_vs_blind"]["M_ONLY"]["ratio_defined"] is False
    assert gbz["ratios_vs_blind"]["M_ONLY"]["ratio_vs_blind"] is None


def test_gate_c_independent_seeds_no_pseudoreplication_and_margin():
    seeds = {f"S{i}": {"episode_returns": [70.0] * 10,
                       "oracle_return": 100.0,
                       "harvest_only_return": 50.0} for i in range(4)}
    gc = sv.gate_c_evaluate(seeds)
    assert gc["unit_of_analysis"] == "independent training seed"
    assert gc["n_independent_training_seeds"] == 4
    assert gc["total_episodes_not_counted_as_units"] == 40
    assert gc["n_successful_seeds"] == 4
    assert gc["passed"] is True
    # many episodes from only two seeds are not four independent units
    seeds_two = {f"S{i}": {"episode_returns": [70.0] * 50,
                           "oracle_return": 100.0} for i in range(2)}
    gc2 = sv.gate_c_evaluate(seeds_two)
    assert gc2["n_independent_training_seeds"] == 2
    assert gc2["total_episodes_not_counted_as_units"] == 100
    assert gc2["passed"] is False
    # margin failure
    seeds_margin = {f"S{i}": {"learned_return": 54.0, "oracle_return": 100.0,
                              "harvest_only_return": 50.0} for i in range(4)}
    gc3 = sv.gate_c_evaluate(seeds_margin)
    assert gc3["passed"] is False
    assert all(not v["margin_met"] for v in gc3["per_seed"].values())
    # multiplicity: >3 ordered primaries requires >=8 seeds
    seeds_4 = {f"S{i}": {"learned_return": 70.0, "oracle_return": 100.0}
               for i in range(4)}
    assert sv.gate_c_evaluate(seeds_4, n_ordered_primaries=4)["passed"] is False
    seeds_8 = {f"S{i}": {"learned_return": 70.0, "oracle_return": 100.0}
               for i in range(8)}
    assert sv.gate_c_evaluate(seeds_8, n_ordered_primaries=4)["passed"] is True


def test_synthetic_self_test_all_pass_and_labeled_non_experimental():
    res = sv.synthetic_self_test()
    assert res["result_kind"] == "SYNTHETIC_UNIT_TEST_NOT_EXPERIMENTAL_RESULT"
    assert res["experimental_result"] is False
    assert res["all_pass"] is True
    failed = [k for k, v in res["tests"].items() if not v["pass"]]
    assert failed == []
