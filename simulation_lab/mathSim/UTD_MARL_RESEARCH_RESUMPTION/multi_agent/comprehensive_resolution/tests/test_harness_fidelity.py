"""Tests for the source-grounded harness fidelity audit."""
from __future__ import annotations

import pytest

from preflight import harness_fidelity as hf


@pytest.fixture(scope="module")
def audit():
    return hf.run_fidelity_audit()


def test_all_source_checks_found(audit):
    assert audit["all_source_checks_pass"] is True
    missing = [c["check"] for c in audit["source_checks"] if not c["needle_found"]]
    assert missing == []
    for c in audit["source_checks"]:
        assert c["evidence_label"] == "VERIFIED FROM SOURCE"


def test_all_actual_path_checks_pass(audit):
    assert audit["all_path_checks_pass"] is True
    failed = [k for k, v in audit["path_checks"].items() if not v["pass"]]
    assert failed == []
    expected = {
        "initialization_grid_substrate_resource",
        "movement_collision_boundary",
        "harvest_reward_resource_substrate_and_suppression",
        "rest_and_recovery_eligibility_reward",
        "episode_termination",
        "observation_generation_and_wrappers",
        "protocol_b_handover_actual_path",
    }
    assert expected <= set(audit["path_checks"])


def test_no_blocking_fidelity_defects_and_overall_pass(audit):
    assert audit["blocking_fidelity_defects"] == []
    assert audit["overall_pass"] is True
    assert audit["stage3_configurations_executed"] is False
    assert audit["result_kind"] == "SOURCE_GROUNDED_FIDELITY_AUDIT"


def test_differences_classified_from_allowed_categories(audit):
    allowed = {
        "required_experimental_intervention",
        "harmless_implementation_detail",
        "potential_confound",
        "blocking_fidelity_defect",
    }
    assert audit["differences"]
    for d in audit["differences"]:
        assert d["classification"] in allowed
        assert d["area"] and d["detail"]
    areas = {d["area"] for d in audit["differences"]}
    # all required audit areas covered
    for area in (
        "environment_initialization", "grid_dimensions", "substrate_initialization",
        "resource_initialization", "agent_initialization", "movement",
        "collision_resolution", "harvest_semantics", "rest_semantics",
        "substrate_updates", "recovery_eligibility", "reward_calculation",
        "episode_termination", "observation_generation",
    ):
        assert area in areas


def test_scalar_tail_mismatch_disclosed_as_potential_confound(audit):
    by_area = {d["area"]: d for d in audit["differences"]}
    assert "scalar_field_tail_and_temporal_shape" in by_area
    assert by_area["scalar_field_tail_and_temporal_shape"]["classification"] == "potential_confound"


def test_handover_actual_path_checks(audit):
    c = audit["path_checks"]["protocol_b_handover_actual_path"]
    assert c["inheritance_preserves_all_13_fields"] is True
    assert c["reset_yields_blank_production_grid"] is True
    assert c["non_substrate_state_matched"] is True
    assert c["matched_resource_reset_both_arms"] is True
    assert c["exactly_13_fields"] is True


def test_observation_path_checks(audit):
    c = audit["path_checks"]["observation_generation_and_wrappers"]
    assert c["production_obs_shape_dtype_boundary"] is True
    assert c["all_utd_arms_shape_dtype"] is True
    assert c["no_mutation_of_production_obs"] is True
    assert c["scalar_local_boundary_zeros"] is True
    assert c["scalar_no_global_leakage"] is True
    assert c["no_privileged_signatures"] is True


def test_suppression_withholds_impulse_only(audit):
    c = audit["path_checks"]["harvest_reward_resource_substrate_and_suppression"]
    assert c["harvest_reward_formula"] is True
    assert c["suppression_withholds_impulse_only"] is True
