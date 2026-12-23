"""Statistical-plan implementation verification (synthetic values only).

Implements the frozen tests/thresholds from GATE_DEFINITIONS_AND_STATISTICAL_PLAN.md
and manifests/gates_and_statistical_plan.json.  Nothing here computes or
inspects Stage 3 experimental outcomes; all self-tests use synthetic values.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

import numpy as np

from .common import RESULTS_DIR, write_json

PRIMARY_A_ARMS = ("VACATED_TRACE", "HARVEST_IN_PLACE", "SELF_BUILD", "SENDER_SUPPRESSED")
PROTOCOL_A_CONFIGS = tuple(f"A{i}" for i in range(1, 9))
PROTOCOL_B_CONFIGS = tuple(f"B{i}" for i in range(1, 9))
DEPLOYABLE_OBSERVATION_ARMS = ("RAW", "LOG", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY")


def exact_sign_flip_p(deltas: Sequence[float], alternative: str = "greater") -> Dict:
    """Exact paired sign-flip permutation test over independent unit differences.

    The unit of analysis is the supplied difference vector (one entry per
    independent configuration/seed).  Enumerates all 2^n sign assignments.
    """
    d = np.asarray(list(deltas), dtype=np.float64)
    if d.ndim != 1 or d.size == 0:
        raise ValueError("deltas must be a non-empty 1-D sequence")
    if not np.all(np.isfinite(d)):
        raise ValueError("deltas must be finite")
    n = int(d.size)
    observed = float(np.sum(d))
    if n > 20:
        raise ValueError("exact enumeration limited to n <= 20 independent units")
    stats = []
    for signs in itertools.product((-1.0, 1.0), repeat=n):
        stats.append(float(np.dot(signs, d)))
    stats_arr = np.asarray(stats)
    tol = 1e-12 * max(1.0, abs(observed))
    if alternative == "greater":
        count = int(np.sum(stats_arr >= observed - tol))
    elif alternative == "less":
        count = int(np.sum(stats_arr <= observed + tol))
    elif alternative == "two-sided":
        count = int(np.sum(np.abs(stats_arr) >= abs(observed) - tol))
    else:
        raise ValueError("alternative must be 'greater', 'less', or 'two-sided'")
    n_perm = 2 ** n
    return {
        "n_units": n,
        "n_permutations": n_perm,
        "min_one_sided_p": 1.0 / n_perm,
        "observed_sum": observed,
        "observed_mean": float(np.mean(d)),
        "alternative": alternative,
        "p_value": float(count / n_perm),
        "count_extreme": count,
    }


def exact_sign_flip_ci(deltas: Sequence[float], alpha: float = 0.05,
                       grid_points: int = 401) -> Dict:
    """Exact sign-flip confidence set by inverting the two-sided test.

    Returns a conservative grid-based interval; intended for small-N paired
    reporting alongside the exact p-value.
    """
    d = np.asarray(list(deltas), dtype=np.float64)
    if d.size == 0:
        raise ValueError("deltas must be non-empty")
    mean = float(np.mean(d))
    span = max(float(np.max(d) - np.min(d)), abs(mean), 1.0)
    lo = mean - 2.0 * span
    hi = mean + 2.0 * span
    grid = np.linspace(lo, hi, int(grid_points))
    accepted = []
    for theta in grid:
        p = exact_sign_flip_p(d - theta, alternative="two-sided")["p_value"]
        if p > alpha:
            accepted.append(float(theta))
    if not accepted:
        return {"alpha": alpha, "ci_low": None, "ci_high": None,
                "note": "no grid point accepted (discrete small-N test)"}
    return {"alpha": alpha, "ci_low": min(accepted), "ci_high": max(accepted),
            "grid_points": int(grid_points), "method": "exact sign-flip inversion"}


def fixed_sequence_gatekeeping(p_values: Sequence[float], alpha: float = 0.05,
                               names: Optional[Sequence[str]] = None) -> Dict:
    """Fixed-sequence ordered primary comparisons; stop at first failure."""
    if names is None:
        names = [f"primary_{i + 1}" for i in range(len(p_values))]
    decisions = []
    stopped = False
    for name, p in zip(names, p_values):
        p = float(p)
        if stopped:
            decisions.append({"name": name, "p_value": p, "decision": "not_tested",
                              "rejected": False})
            continue
        rejected = p <= alpha
        decisions.append({"name": name, "p_value": p,
                          "decision": "reject" if rejected else "fail_to_reject",
                          "rejected": bool(rejected)})
        if not rejected:
            stopped = True
    return {
        "alpha": alpha,
        "order": list(names),
        "decisions": decisions,
        "stopped_at_first_failure": bool(stopped),
        "any_rejected": any(x["rejected"] for x in decisions),
        "familywise_error_controlled": True,
    }


def protocol_a_contrasts(returns: Mapping[str, float],
                         invalid_reasons: Optional[Sequence[str]] = None) -> Dict:
    """Compute Protocol A paired contrasts, practical margin and unit success."""
    for arm in PRIMARY_A_ARMS:
        if arm not in returns:
            raise KeyError(f"missing required primary arm {arm}")
    r_vac = float(returns["VACATED_TRACE"])
    r_har = float(returns["HARVEST_IN_PLACE"])
    r_self = float(returns["SELF_BUILD"])
    r_supp = float(returns["SENDER_SUPPRESSED"])
    reasons = list(invalid_reasons or [])
    valid = len(reasons) == 0
    delta_harvest = r_vac - r_har
    delta_selfbuild = r_vac - r_self
    delta_suppressed = r_vac - r_supp
    margin = 0.10 * r_har
    contrasts = {
        "delta_harvest": delta_harvest,
        "delta_selfbuild": delta_selfbuild,
        "delta_suppressed": delta_suppressed,
    }
    meets = {k: bool(v >= margin) for k, v in contrasts.items()}
    success = bool(valid and all(meets.values()))
    return {
        "receiver_returns": {
            "VACATED_TRACE": r_vac,
            "HARVEST_IN_PLACE": r_har,
            "SELF_BUILD": r_self,
            "SENDER_SUPPRESSED": r_supp,
        },
        "contrasts": contrasts,
        "practical_margin": margin,
        "meets_margin": meets,
        "all_three_contrasts_met": bool(all(meets.values())),
        "valid": valid,
        "invalid_reasons": reasons,
        "success": success,
    }


def protocol_a_gate(config_outcomes: Mapping[str, Mapping], alpha: float = 0.05) -> Dict:
    """Aggregate the frozen 7-of-8 Protocol A gate and exact sign-flip tests.

    Only primary scripted arms enter the estimand.  Diagnostic arms (privileged
    oracle, local M reader, scrambled trace, no-recovery control) are ignored
    even if present in the input.
    """
    ids = sorted(config_outcomes.keys())
    if len(ids) != 8:
        raise ValueError(f"Protocol A gate requires exactly 8 configuration units, got {len(ids)}")
    per_config = {}
    effective = {"delta_harvest": [], "delta_selfbuild": [], "delta_suppressed": []}
    for cid in ids:
        raw = config_outcomes[cid]
        if "contrasts" in raw and "success" in raw and "valid" in raw:
            res = dict(raw)
        else:
            returns = raw.get("returns", raw)
            res = protocol_a_contrasts(returns, raw.get("invalid_reasons"))
        per_config[cid] = res
        for key in effective:
            # Invalid runs count as failures: contribute zero evidence of benefit.
            effective[key].append(float(res["contrasts"][key]) if res["valid"] else 0.0)
    successes = [cid for cid in ids if per_config[cid]["success"]]
    invalid = [cid for cid in ids if not per_config[cid]["valid"]]
    tests = {}
    for key in ("delta_harvest", "delta_selfbuild", "delta_suppressed"):
        tests[key] = exact_sign_flip_p(effective[key], alternative="greater")
    order = ("delta_harvest", "delta_selfbuild", "delta_suppressed")
    pvals = [tests[k]["p_value"] for k in order]
    gatekeep = fixed_sequence_gatekeeping(
        pvals, alpha=alpha,
        names=("vs_harvest_in_place", "vs_self_build", "vs_sender_suppressed"),
    )
    return {
        "unit_of_analysis": "frozen configuration A1..A8",
        "n_units": len(ids),
        "per_configuration": per_config,
        "successful_configurations": successes,
        "failed_or_invalid_configurations": [cid for cid in ids if cid not in successes],
        "invalid_configurations": invalid,
        "n_success": len(successes),
        "required_successes": 7,
        "config_count_criterion_met": bool(len(successes) >= 7),
        "sign_flip_tests": tests,
        "fixed_sequence": gatekeep,
        "gate_pass": bool(len(successes) >= 7),
        "oracle_excluded": True,
        "diagnostic_arms_excluded": ["PRIVILEGED_TARGET_ORACLE",
                                     "LOCAL_M_GRADIENT_READER",
                                     "SCRAMBLED_TRACE", "NO_RECOVERY_CONTROL"],
    }


def protocol_b_decomposition(per_generation: Sequence[Mapping]) -> Dict:
    """Sum continuous active/parked rewards and components per generation.

    Each generation record has {'generation', 'active': {...}, 'parked': {...}}
    where component dicts contain total/survival/harvest/degradation/recovery.
    Parked rewards are reported separately and excluded from primary W.
    """
    comps = ("total", "survival", "harvest", "degradation", "recovery")
    active_tot = {k: 0.0 for k in comps}
    parked_tot = {k: 0.0 for k in comps}
    per_gen = []
    for rec in per_generation:
        g = int(rec.get("generation", len(per_gen)))
        a = rec.get("active", {})
        p = rec.get("parked", {})
        a_norm = {k: float(a.get(k, 0.0)) for k in comps}
        p_norm = {k: float(p.get(k, 0.0)) for k in comps}
        for k in comps:
            active_tot[k] += a_norm[k]
            parked_tot[k] += p_norm[k]
        per_gen.append({
            "generation": g,
            "active": a_norm,
            "parked": p_norm,
            "all_agent_total": a_norm["total"] + p_norm["total"],
        })
    all_tot = {k: active_tot[k] + parked_tot[k] for k in comps}
    return {
        "per_generation": per_gen,
        "active_total": active_tot["total"],
        "parked_total": parked_tot["total"],
        "primary_W_active_only": active_tot["total"],
        "all_agent_W_including_parked": all_tot["total"],
        "active_components": active_tot,
        "parked_components": parked_tot,
        "all_agent_components": all_tot,
        "per_agent_slot": {"active": active_tot, "parked": parked_tot},
        "parked_excluded_from_primary_W": True,
    }


def relative_effect(delta: float, w_reset: float, w_inherit: Optional[float] = None) -> Dict:
    """Relative difference with explicit zero-denominator handling."""
    delta = float(delta)
    w_reset = float(w_reset)
    w_inherit = float(w_reset + delta) if w_inherit is None else float(w_inherit)
    if w_reset != 0.0:
        return {
            "absolute_delta": delta,
            "relative_to_reset": float(delta / w_reset),
            "relative_to_inherit": (float(delta / w_inherit) if w_inherit != 0.0 else None),
            "denominator": "W_reset",
            "zero_denominator": False,
            "flagged": False,
        }
    return {
        "absolute_delta": delta,
        "relative_to_reset": None,
        "relative_to_inherit": (float(delta / w_inherit) if w_inherit != 0.0 else None),
        "denominator": "W_inherit_fallback",
        "zero_denominator": True,
        "flagged": True,
        "zero_denominator_rule": "W_reset=0: report absolute delta and require delta>0; relative to reset undefined",
    }


def protocol_b_unit_result(config_id: str, w_inherit: float, w_reset: float,
                           valid: bool = True,
                           invalid_reasons: Optional[Sequence[str]] = None) -> Dict:
    w_inh = float(w_inherit)
    w_res = float(w_reset)
    delta = w_inh - w_res
    rel = relative_effect(delta, w_res, w_inh)
    if w_res > 0.0:
        margin = 0.10 * w_res
        margin_met = bool(delta > 0.0 and delta >= margin)
    elif w_res == 0.0:
        margin = 0.0
        margin_met = bool(delta > 0.0)
    else:
        margin = 0.10 * w_res
        margin_met = bool(delta > 0.0 and delta >= margin)
    reasons = list(invalid_reasons or [])
    is_valid = bool(valid and len(reasons) == 0)
    return {
        "config_id": config_id,
        "W_inherit": w_inh,
        "W_reset": w_res,
        "delta_W_inherit": delta,
        "relative_effect": rel,
        "practical_margin": margin,
        "margin_met": bool(margin_met),
        "valid": is_valid,
        "invalid_reasons": reasons,
        "unit_success": bool(is_valid and margin_met),
    }


def protocol_b_gate(unit_results: Sequence[Mapping], alpha: float = 0.05) -> Dict:
    if len(unit_results) != 8:
        raise ValueError(f"Protocol B gate requires exactly 8 units, got {len(unit_results)}")
    deltas = []
    for u in unit_results:
        deltas.append(float(u["delta_W_inherit"]) if u.get("valid", True) else 0.0)
    test = exact_sign_flip_p(deltas, alternative="greater")
    invalid = [u["config_id"] for u in unit_results if not u.get("valid", True)]
    margin_met = [u["config_id"] for u in unit_results if u.get("margin_met")]
    all_margin = all(u.get("margin_met") for u in unit_results if u.get("valid", True))
    gate_pass = bool(test["p_value"] <= alpha and all_margin and len(invalid) == 0)
    return {
        "n_units": len(unit_results),
        "unit_of_analysis": "independent matched configuration/seed pair",
        "sign_flip_test": test,
        "invalid_units": invalid,
        "margin_met_units": margin_met,
        "all_valid_units_meet_10pct_margin": bool(all_margin),
        "gate_pass": gate_pass,
    }


def _wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> List[Optional[float]]:
    if n == 0:
        return [None, None]
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / denom
    half = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / denom
    return [max(0.0, centre - half), min(1.0, centre + half)]


def gate_b_evaluate(unit_outcomes: Sequence[Mapping],
                    deployable_arms: Sequence[str] = DEPLOYABLE_OBSERVATION_ARMS,
                    blind_arm: str = "BLIND",
                    oracle_arm: str = "PRIVILEGED_TARGET_ORACLE") -> Dict:
    """Gate B over independent configuration/seed discovery units.

    Each row must be one independent (unit_id, arm) binary discovery outcome.
    Duplicate (unit_id, arm) rows are rejected so episodes/steps cannot be
    counted as independent units.
    """
    seen = set()
    by_arm: Dict[str, List[bool]] = {}
    rows = []
    for row in unit_outcomes:
        uid = str(row["unit_id"])
        arm = str(row["arm"])
        key = (uid, arm)
        if key in seen:
            raise ValueError(f"duplicate discovery unit {key}; aggregate within unit first")
        seen.add(key)
        discovered = bool(row["discovered"])
        by_arm.setdefault(arm, []).append(discovered)
        rows.append({"unit_id": uid, "arm": arm, "discovered": discovered})
    arm_stats = {}
    for arm, vals in sorted(by_arm.items()):
        k = int(sum(vals))
        n = len(vals)
        arm_stats[arm] = {
            "n_units": n,
            "discoveries": k,
            "absolute_rate": float(k / n),
            "uncertainty_interval_95_wilson": _wilson_interval(k, n),
        }
    blind = arm_stats.get(blind_arm)
    blind_rate = blind["absolute_rate"] if blind else None
    ratios = {}
    for arm in deployable_arms:
        if arm not in arm_stats:
            continue
        rate = arm_stats[arm]["absolute_rate"]
        if blind_rate is not None and blind_rate > 0.0:
            ratio = float(rate / blind_rate)
        else:
            ratio = None
        ratios[arm] = {
            "absolute_rate": rate,
            "ratio_vs_blind": ratio,
            "ratio_defined": ratio is not None,
            "criterion_2x_blind": (ratio is not None and ratio >= 2.0),
        }
    deployable_rates = [arm_stats[a]["absolute_rate"] for a in deployable_arms if a in arm_stats]
    if blind_rate is not None and blind_rate > 0.0:
        ratio_criterion = any(r["criterion_2x_blind"] for r in ratios.values())
    else:
        ratio_criterion = any(r > 0.0 for r in deployable_rates)
    return {
        "unit_of_analysis": "independent configuration/seed discovery unit",
        "n_rows": len(rows),
        "per_arm": arm_stats,
        "blind_rate": blind_rate,
        "near_zero_blind_baseline": bool(blind_rate is not None and blind_rate < 0.05),
        "ratios_vs_blind": ratios,
        "deployable_arms": list(deployable_arms),
        "oracle_arm": oracle_arm,
        "oracle_excluded_from_deployable_evidence": True,
        "oracle_rate": arm_stats.get(oracle_arm, {}).get("absolute_rate"),
        "ratio_criterion_met": bool(ratio_criterion),
        "passed": bool(ratio_criterion),
        "requires_absolute_rates_and_intervals": True,
        "rows": rows,
    }


def gate_c_evaluate(seed_records: Mapping[str, Mapping],
                    oracle_fraction: float = 0.5,
                    margin: float = 0.10,
                    n_ordered_primaries: int = 1,
                    alpha: float = 0.05) -> Dict:
    """Gate C over independent training seeds (never episodes/steps/rollouts).

    If a seed record supplies `episode_returns`, they are averaged within that
    seed before evaluation and never counted as additional units.
    """
    seed_eval = {}
    n_success = 0
    total_episodes = 0
    for seed_id, rec in sorted(seed_records.items()):
        eps = rec.get("episode_returns")
        if eps is not None:
            eps = [float(x) for x in eps]
            total_episodes += len(eps)
            learned = float(np.mean(eps)) if eps else float(rec.get("learned_return", 0.0))
        else:
            learned = float(rec["learned_return"])
        oracle = float(rec["oracle_return"])
        harvest = rec.get("harvest_only_return")
        oracle_met = bool(oracle > 0.0 and learned >= oracle_fraction * oracle)
        margin_met = None
        if harvest is not None:
            harvest = float(harvest)
            if harvest > 0.0:
                margin_met = bool(learned - harvest >= margin * harvest)
            elif harvest == 0.0:
                margin_met = bool(learned > 0.0)
            else:
                margin_met = bool(learned >= harvest)
        success = bool(oracle_met and (margin_met is None or margin_met))
        if success:
            n_success += 1
        seed_eval[str(seed_id)] = {
            "learned_return": learned,
            "oracle_return": oracle,
            "oracle_fraction_achieved": (learned / oracle if oracle != 0 else None),
            "oracle_fraction_met": oracle_met,
            "harvest_only_return": harvest,
            "margin_met": margin_met,
            "seed_success": success,
            "n_episodes_aggregated": len(eps) if eps is not None else None,
        }
    n_seeds = len(seed_records)
    multiplicity_ok = bool(n_seeds >= 8 or n_ordered_primaries <= 3)
    passed = bool(n_seeds >= 4 and n_success >= 4 and multiplicity_ok)
    return {
        "unit_of_analysis": "independent training seed",
        "n_independent_training_seeds": n_seeds,
        "total_episodes_not_counted_as_units": total_episodes,
        "n_successful_seeds": n_success,
        "required_successful_seeds": 4,
        "oracle_fraction_threshold": oracle_fraction,
        "practical_margin": margin,
        "n_ordered_primaries": n_ordered_primaries,
        "multiplicity_rule": "fixed-sequence <=3 ordered primaries at alpha=0.05 or >=8 independent training seeds",
        "multiplicity_ok": multiplicity_ok,
        "alpha": alpha,
        "per_seed": seed_eval,
        "pseudoreplication_prevented": True,
        "passed": passed,
    }


def synthetic_self_test() -> Dict:
    """Deterministic synthetic verification of statistical implementations."""
    results = {}

    # exact sign-flip known cases (synthetic differences, not experimental)
    all_pos = exact_sign_flip_p([1.0] * 8)
    results["sign_flip_all_positive_8"] = {
        "pass": abs(all_pos["p_value"] - 1.0 / 256.0) < 1e-15 and all_pos["min_one_sided_p"] == 1.0 / 256.0,
        "p_value": all_pos["p_value"],
    }
    all_neg = exact_sign_flip_p([-1.0] * 8)
    results["sign_flip_all_negative_8"] = {
        "pass": all_neg["p_value"] == 1.0,
        "p_value": all_neg["p_value"],
    }
    mixed = exact_sign_flip_p([1.0] * 7 + [-1.0])
    # observed sum = 6; all-positive sign vector (sum 8) plus 7 vectors flipping
    # one +1 while also flipping the -1 entry (sum 6), plus all + (sum 6): 9/256.
    results["sign_flip_seven_positive_one_negative"] = {
        "pass": abs(mixed["p_value"] - 9.0 / 256.0) < 1e-15,
        "p_value": mixed["p_value"],
    }

    # fixed-sequence gatekeeping
    fs = fixed_sequence_gatekeeping([0.01, 0.20, 0.01], names=["p1", "p2", "p3"])
    results["fixed_sequence_stops"] = {
        "pass": (fs["decisions"][0]["rejected"] and not fs["decisions"][1]["rejected"]
                 and fs["decisions"][2]["decision"] == "not_tested"),
        "decisions": fs["decisions"],
    }
    fs2 = fixed_sequence_gatekeeping([0.20, 0.001, 0.001])
    results["fixed_sequence_first_failure_stops_all"] = {
        "pass": (not fs2["decisions"][0]["rejected"] and not fs2["decisions"][1]["rejected"]
                 and not fs2["decisions"][2]["rejected"]),
    }

    # Protocol A contrast/margin/gate + invalid + oracle exclusion
    base_returns = {
        "VACATED_TRACE": 120.0, "HARVEST_IN_PLACE": 100.0,
        "SELF_BUILD": 100.0, "SENDER_SUPPRESSED": 100.0,
        "PRIVILEGED_TARGET_ORACLE": 9999.0,
        "LOCAL_M_GRADIENT_READER": 500.0,
    }
    c = protocol_a_contrasts(base_returns)
    results["protocol_a_margin_and_contrasts"] = {
        "pass": (c["practical_margin"] == 10.0 and c["contrasts"]["delta_harvest"] == 20.0
                 and c["success"]),
        "result": c,
    }
    c_invalid = protocol_a_contrasts(base_returns, invalid_reasons=["receiver cannot reach target"])
    results["protocol_a_invalid_counts_failure"] = {
        "pass": (not c_invalid["valid"] and not c_invalid["success"]
                 and c_invalid["invalid_reasons"]),
    }
    # synthetic 8 configs: 7 pass, 1 fails margin; add oracle huge value and ensure ignored
    outcomes = {}
    for i in range(1, 9):
        ret = dict(base_returns)
        if i == 8:
            ret["VACATED_TRACE"] = 105.0  # delta 5 < margin 10 -> fail
        outcomes[f"A{i}"] = {"returns": ret}
    gate = protocol_a_gate(outcomes)
    results["protocol_a_7_of_8_gate"] = {
        "pass": gate["gate_pass"] and gate["n_success"] == 7 and gate["oracle_excluded"],
        "n_success": gate["n_success"],
        "gate_pass": gate["gate_pass"],
    }
    outcomes_invalid = {k: {"returns": dict(v["returns"])} for k, v in outcomes.items()}
    outcomes_invalid["A1"] = {"returns": dict(outcomes["A1"]["returns"]),
                              "invalid_reasons": ["sender failed to vacate"]}
    gate_inv = protocol_a_gate(outcomes_invalid)
    results["protocol_a_invalid_unit_not_dropped"] = {
        "pass": (not gate_inv["gate_pass"] and "A1" in gate_inv["invalid_configurations"]
                 and gate_inv["n_success"] == 6),
        "n_success": gate_inv["n_success"],
        "invalid": gate_inv["invalid_configurations"],
    }

    # Protocol B decomposition/relative/zero denominator/gate
    per_gen = [
        {"generation": g, "active": {"total": 10.0, "survival": 4.0, "harvest": 5.0,
                                     "degradation": -0.5, "recovery": 1.5},
         "parked": {"total": 4.0, "survival": 4.0, "harvest": 0.0,
                    "degradation": 0.0, "recovery": 0.0}}
        for g in range(4)
    ]
    dec = protocol_b_decomposition(per_gen)
    results["protocol_b_decomposition_parked_excluded"] = {
        "pass": (dec["primary_W_active_only"] == 40.0
                 and dec["parked_total"] == 16.0
                 and dec["all_agent_W_including_parked"] == 56.0
                 and len(dec["per_generation"]) == 4),
        "primary_W": dec["primary_W_active_only"],
    }
    rel_zero = relative_effect(5.0, 0.0, 5.0)
    results["relative_zero_denominator"] = {
        "pass": (rel_zero["zero_denominator"] and rel_zero["relative_to_reset"] is None
                 and rel_zero["relative_to_inherit"] == 1.0 and rel_zero["flagged"]),
    }
    units = [protocol_b_unit_result(f"B{i}", 120.0, 100.0) for i in range(1, 9)]
    gate_b = protocol_b_gate(units)
    results["protocol_b_gate_synthetic"] = {
        "pass": gate_b["gate_pass"] and abs(gate_b["sign_flip_test"]["p_value"] - 1 / 256) < 1e-15,
        "gate_pass": gate_b["gate_pass"],
    }
    units_zero = [protocol_b_unit_result(f"B{i}", 5.0, 0.0) for i in range(1, 9)]
    gate_b_zero = protocol_b_gate(units_zero)
    results["protocol_b_zero_denominator_unit"] = {
        "pass": all(u["margin_met"] and u["relative_effect"]["zero_denominator"] for u in units_zero)
                and gate_b_zero["gate_pass"],
    }

    # Gate B independent discovery units and oracle exclusion
    rows = []
    for i in range(10):
        rows.append({"unit_id": f"U{i}", "arm": "BLIND", "discovered": i < 2})
        rows.append({"unit_id": f"U{i}", "arm": "M_ONLY", "discovered": i < 6})
        rows.append({"unit_id": f"U{i}", "arm": "PRIVILEGED_TARGET_ORACLE", "discovered": True})
    gb = gate_b_evaluate(rows)
    results["gate_b_rates_ratio_oracle_excluded"] = {
        "pass": (gb["per_arm"]["BLIND"]["absolute_rate"] == 0.2
                 and gb["per_arm"]["M_ONLY"]["absolute_rate"] == 0.6
                 and abs(gb["ratios_vs_blind"]["M_ONLY"]["ratio_vs_blind"] - 3.0) < 1e-12
                 and gb["passed"] and gb["oracle_excluded_from_deployable_evidence"]),
        "blind_rate": gb["per_arm"]["BLIND"]["absolute_rate"],
        "m_only_rate": gb["per_arm"]["M_ONLY"]["absolute_rate"],
    }
    try:
        gate_b_evaluate(rows + [rows[0]])
        duplicate_rejected = False
    except ValueError:
        duplicate_rejected = True
    results["gate_b_duplicate_units_rejected"] = {"pass": duplicate_rejected}
    gb_zero = gate_b_evaluate([
        {"unit_id": f"Z{i}", "arm": "BLIND", "discovered": False} for i in range(5)
    ] + [
        {"unit_id": f"Z{i}", "arm": "M_ONLY", "discovered": i < 1} for i in range(5)
    ])
    results["gate_b_zero_blind_flagged"] = {
        "pass": gb_zero["near_zero_blind_baseline"]
                and gb_zero["ratios_vs_blind"]["M_ONLY"]["ratio_defined"] is False,
    }

    # Gate C independent seeds, episodes not units
    seeds = {f"S{i}": {"episode_returns": [70.0] * 10, "oracle_return": 100.0,
                       "harvest_only_return": 50.0} for i in range(4)}
    gc = gate_c_evaluate(seeds)
    results["gate_c_four_seeds_pass"] = {
        "pass": gc["passed"] and gc["n_independent_training_seeds"] == 4
                and gc["total_episodes_not_counted_as_units"] == 40,
        "n_seeds": gc["n_independent_training_seeds"],
    }
    seeds_two = {f"S{i}": {"episode_returns": [70.0] * 50, "oracle_return": 100.0}
                 for i in range(2)}
    gc_two = gate_c_evaluate(seeds_two)
    results["gate_c_episodes_not_inflated"] = {
        "pass": (not gc_two["passed"] and gc_two["n_independent_training_seeds"] == 2
                 and gc_two["total_episodes_not_counted_as_units"] == 100),
        "n_seeds": gc_two["n_independent_training_seeds"],
    }
    seeds_fail_margin = {f"S{i}": {"learned_return": 54.0, "oracle_return": 100.0,
                                   "harvest_only_return": 50.0} for i in range(4)}
    gc_margin = gate_c_evaluate(seeds_fail_margin)
    results["gate_c_margin_applied"] = {
        "pass": (not gc_margin["passed"]
                 and all(not v["margin_met"] for v in gc_margin["per_seed"].values())),
    }

    return {
        "artifact": "STATISTICAL_VALIDATION",
        "classification": "DESIGN_PROPOSAL",
        "evidence_label": "DESIGN PROPOSAL",
        "result_kind": "SYNTHETIC_UNIT_TEST_NOT_EXPERIMENTAL_RESULT",
        "experimental_result": False,
        "tests": results,
        "all_pass": bool(all(v.get("pass", False) for v in results.values())),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(RESULTS_DIR / "statistical_validation.json"))
    args = parser.parse_args()
    res = synthetic_self_test()
    write_json(args.out, res)
    print(json.dumps({"all_pass": res["all_pass"],
                      "failed": [k for k, v in res["tests"].items() if not v.get("pass")]},
                     indent=2))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
