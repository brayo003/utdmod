"""Stage 4 Gate B statistical analysis and scalar-vs-UTD comparison.

Reads the per-unit discovery records produced by `preflight.stage4_runner` and
computes, without modifying any threshold or endpoint:
  * per-arm/distance absolute discovery rates with Wilson 95% intervals
  * paired differences, ratios vs BLIND, paired bootstrap intervals, exact McNemar
  * Gate B evaluation at start distance 6 via frozen `gate_b_evaluate`
  * distance-3 descriptive evaluation (same procedure, not a threshold change)
  * exploitation and discovery secondary metrics
  * scalar-vs-UTD matched comparisons with mismatch disclosures
  * invalid/missing unit accounting
"""
from __future__ import annotations

import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE.parent
if str(WORK) not in sys.path:
    sys.path.insert(0, str(WORK))

from preflight.common import RESULTS_DIR, MANIFESTS_DIR, write_json
from preflight.statistical_validation import gate_b_evaluate

UTD_DEPLOYABLE = ("RAW", "LOG", "M_ONLY", "B_ONLY", "A_ONLY", "D_ONLY")
UTD_BLIND = "BLIND"
SCALAR_COMPARISON = ("SCALAR_RAW", "SCALAR_LOG", "SCALAR_BLIND")
SCALAR_DIAGNOSTIC = ("SCALAR_SCRAMBLED",)
ORACLE = "PRIVILEGED_TARGET_ORACLE"
ALL_ARMS = UTD_DEPLOYABLE + (UTD_BLIND,) + SCALAR_COMPARISON + SCALAR_DIAGNOSTIC + (ORACLE,)
SCALAR_ALL = SCALAR_COMPARISON + SCALAR_DIAGNOSTIC


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> List[float]:
    if n <= 0:
        return [0.0, 1.0]
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return [max(0.0, center - half), min(1.0, center + half)]


def _bootstrap_paired(x: np.ndarray, y: np.ndarray, n_boot: int = 10000,
                      seed: int = 20261223) -> Dict[str, Any]:
    n = len(x)
    if n == 0:
        return {"diff_ci95": None, "ratio_ci95": None}
    rng = np.random.RandomState(seed)
    idx = rng.randint(0, n, size=(n_boot, n))
    xb = x[idx].mean(axis=1)
    yb = y[idx].mean(axis=1)
    diff = xb - yb
    ratios = np.where(yb > 0, xb / np.where(yb > 0, yb, 1.0), np.nan)
    valid = ratios[np.isfinite(ratios)]
    return {
        "diff_ci95": [float(np.percentile(diff, 2.5)), float(np.percentile(diff, 97.5))],
        "ratio_ci95": ([float(np.percentile(valid, 2.5)), float(np.percentile(valid, 97.5))]
                       if len(valid) else None),
        "n_bootstrap": int(n_boot),
    }


def _exact_mcnemar(b: int, c: int) -> Dict[str, Optional[float]]:
    n = b + c
    if n == 0:
        return {"two_sided_p": 1.0, "one_sided_greater_p": 1.0, "n_discordant": 0}
    two = 2.0 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2 ** n)
    one = sum(math.comb(n, k) for k in range(b, n + 1)) / (2 ** n)
    return {
        "two_sided_p": float(min(1.0, two)),
        "one_sided_greater_p": float(min(1.0, one)),
        "n_discordant": int(n),
    }


def _paired_vs_blind(rows_by_arm_unit: Dict[Tuple[str, str], Dict],
                     arm: str, unit_ids: Sequence[str]) -> Dict[str, Any]:
    x = np.array([1.0 if rows_by_arm_unit[(arm, u)]["discovered"] else 0.0
                  for u in unit_ids])
    y = np.array([1.0 if rows_by_arm_unit[(UTD_BLIND, u)]["discovered"] else 0.0
                  for u in unit_ids])
    b = int(np.sum((x == 1) & (y == 0)))
    c = int(np.sum((x == 0) & (y == 1)))
    rate_arm = float(x.mean()) if len(x) else 0.0
    rate_blind = float(y.mean()) if len(y) else 0.0
    ratio = (rate_arm / rate_blind) if rate_blind > 0 else None
    boot = _bootstrap_paired(x, y)
    return {
        "arm": arm,
        "n_paired_units": int(len(unit_ids)),
        "arm_rate": rate_arm,
        "blind_rate": rate_blind,
        "absolute_difference": rate_arm - rate_blind,
        "ratio_vs_blind": ratio,
        "ratio_defined": ratio is not None,
        "discordant_arm_only": b,
        "discordant_blind_only": c,
        "exact_mcnemar": _exact_mcnemar(b, c),
        "paired_bootstrap": boot,
    }


def _exploitation_summary(records: Sequence[Dict]) -> Dict[str, Any]:
    valid = [r for r in records if r.get("valid", False)]
    n = len(valid)
    if n == 0:
        return {"n_valid": 0}
    def vals(key):
        return [float(r.get(key, 0.0)) for r in valid if r.get(key) is not None]
    disc = [r for r in valid if r.get("discovered_effective")]
    times = [float(r["time_to_first_discovery_horizon_steps"]) for r in disc
             if r.get("time_to_first_discovery_horizon_steps") is not None]
    occ_times = [float(r["first_target_occupancy_horizon_step"]) for r in valid
                 if r.get("first_target_occupancy_horizon_step") is not None]
    rewards = vals("receiver_total_reward")
    recovery = [float(r.get("receiver_reward_components", {}).get("recovery", 0.0))
                for r in valid]
    harvest = [float(r.get("receiver_reward_components", {}).get("harvest", 0.0))
               for r in valid]
    survival = [float(r.get("receiver_reward_components", {}).get("survival", 0.0))
                for r in valid]
    degradation = [float(r.get("receiver_reward_components", {}).get("degradation", 0.0))
                   for r in valid]
    false_eps = [r for r in valid if r.get("false_discovery_episode")]
    return {
        "n_valid": n,
        "n_discovered_effective": len(disc),
        "discovery_rate": len(disc) / n,
        "time_to_first_discovery_mean_among_discovered": (
            float(np.mean(times)) if times else None),
        "time_to_first_discovery_median_among_discovered": (
            float(np.median(times)) if times else None),
        "time_to_first_target_occupancy_mean_among_occupiers": (
            float(np.mean(occ_times)) if occ_times else None),
        "n_units_with_target_occupancy": len(occ_times),
        "moves_attempted_mean": float(np.mean(vals("moves_attempted"))),
        "moves_effective_mean": float(np.mean(vals("moves_effective"))),
        "distance_travelled_manhattan_mean": float(np.mean(vals("distance_travelled_manhattan"))),
        "false_discovery_episodes": len(false_eps),
        "false_discovery_episode_rate": len(false_eps) / n,
        "false_discovery_target_steps_total": int(sum(
            int(r.get("false_discovery_target_steps", 0)) for r in valid)),
        "receiver_total_reward_mean": float(np.mean(rewards)),
        "receiver_recovery_reward_mean": float(np.mean(recovery)),
        "receiver_harvest_reward_mean": float(np.mean(harvest)),
        "receiver_survival_reward_mean": float(np.mean(survival)),
        "receiver_degradation_reward_mean": float(np.mean(degradation)),
        "receiver_eligible_steps_mean": float(np.mean(vals("receiver_eligible_steps"))),
    }


def main():
    manifest = json.load(open(MANIFESTS_DIR / "stage4_execution_manifest.json", encoding="utf-8"))
    rec_path = RESULTS_DIR / "stage4_discovery_records.json"
    payload = json.load(open(rec_path, encoding="utf-8"))
    records = payload["records"]
    config_ids = [c["id"] for c in manifest["configurations"]]
    seed_indices = list(range(4))
    expected_units = [f"{cid}_d{d}_s{si}"
                      for d in (3, 6) for cid in config_ids for si in seed_indices]
    units_by_distance = {
        d: [f"{cid}_d{d}_s{si}" for cid in config_ids for si in seed_indices]
        for d in (3, 6)
    }
    expected_keys = {(d, arm, u) for d in (3, 6) for arm in ALL_ARMS
                     for u in units_by_distance[d]}
    record_map: Dict[Tuple[int, str, str], Dict] = {}
    duplicate_keys = []
    for r in records:
        key = (int(r.get("distance", 0)), str(r.get("arm")), str(r.get("unit_id")))
        if key in record_map:
            duplicate_keys.append(list(key))
        record_map[key] = r
    missing_keys = sorted(expected_keys - set(record_map))
    extra_keys = sorted(set(record_map) - expected_keys)
    invalid_records = []
    for key in sorted(expected_keys):
        r = record_map.get(key)
        if r is None:
            invalid_records.append({
                "distance": key[0], "arm": key[1], "unit_id": key[2],
                "valid": False, "invalid_reasons": ["missing_record"],
                "discovered": False, "discovered_effective": False,
            })
        elif not r.get("valid", False):
            invalid_records.append({
                "distance": key[0], "arm": key[1], "unit_id": key[2],
                "valid": False, "invalid_reasons": list(r.get("invalid_reasons", [])),
                "error": r.get("error"),
                "discovered": bool(r.get("discovered", False)),
                "discovered_effective": False,
            })

    # Complete effective outcome maps (missing/invalid count as failures for Gate B).
    rows_by_arm_unit: Dict[Tuple[str, str], Dict] = {}
    by_distance_arm_records: Dict[Tuple[int, str], List[Dict]] = defaultdict(list)
    for d in (3, 6):
        for arm in ALL_ARMS:
            for u in units_by_distance[d]:
                r = record_map.get((d, arm, u))
                if r is None:
                    eff = False
                    raw_disc = False
                    valid = False
                    reasons = ["missing_record"]
                    r_for_summary = {
                        "unit_id": u, "config_id": u.split("_")[0], "distance": d,
                        "arm": arm, "seed_index": int(u.split("_s")[-1]),
                        "valid": False, "invalid_reasons": reasons,
                        "discovered": False, "discovered_effective": False,
                    }
                else:
                    valid = bool(r.get("valid", False))
                    raw_disc = bool(r.get("discovered", False))
                    eff = bool(r.get("discovered_effective", raw_disc and valid))
                    r_for_summary = r
                rows_by_arm_unit[(arm, u)] = {
                    "unit_id": u, "arm": arm, "distance": d,
                    "discovered": bool(eff), "raw_discovered": raw_disc,
                    "valid": valid, "record": r_for_summary,
                }
                by_distance_arm_records[(d, arm)].append(r_for_summary)

    gate_b_by_distance = {}
    arm_descriptive = {}
    for d in (3, 6):
        unit_outcomes = []
        for arm in ALL_ARMS:
            for u in units_by_distance[d]:
                row = rows_by_arm_unit[(arm, u)]
                unit_outcomes.append({
                    "unit_id": u, "arm": arm, "discovered": row["discovered"],
                })
        gb = gate_b_evaluate(
            unit_outcomes,
            deployable_arms=UTD_DEPLOYABLE,
            blind_arm=UTD_BLIND,
            oracle_arm=ORACLE,
        )
        # Add paired comparisons and absolute rates for all arms.
        paired = {arm: _paired_vs_blind(rows_by_arm_unit, arm, units_by_distance[d])
                  for arm in UTD_DEPLOYABLE}
        scalar_paired = {}
        for arm in SCALAR_ALL:
            # Pair scalar arm against matching UTD arm where names align.
            match = arm[len("SCALAR_"):] if arm.startswith("SCALAR_") else None
            if match in ("RAW", "LOG", "BLIND"):
                x = np.array([1.0 if rows_by_arm_unit[(arm, u)]["discovered"] else 0.0
                              for u in units_by_distance[d]])
                y = np.array([1.0 if rows_by_arm_unit[(match, u)]["discovered"] else 0.0
                              for u in units_by_distance[d]])
                b = int(np.sum((x == 1) & (y == 0)))
                c = int(np.sum((x == 0) & (y == 1)))
                scalar_paired[arm] = {
                    "utd_match": match,
                    "n_paired_units": len(x),
                    "scalar_rate": float(x.mean()),
                    "utd_rate": float(y.mean()),
                    "scalar_minus_utd": float(x.mean() - y.mean()),
                    "discordant_scalar_only": b,
                    "discordant_utd_only": c,
                    "exact_mcnemar": _exact_mcnemar(b, c),
                    "paired_bootstrap": _bootstrap_paired(x, y),
                }
            else:
                scalar_paired[arm] = {
                    "utd_match": None,
                    "n_paired_units": len(units_by_distance[d]),
                    "scalar_rate": gb["per_arm"].get(arm, {}).get("absolute_rate"),
                    "note": "diagnostic scalar arm has no matched UTD SCRAMBLED run",
                }
        arm_desc = {}
        for arm in ALL_ARMS:
            recs = by_distance_arm_records[(d, arm)]
            k = sum(1 for r in recs if bool(r.get("discovered_effective")))
            n = len(recs)
            arm_desc[arm] = {
                "n_expected": len(units_by_distance[d]),
                "n_records": sum(1 for r in recs if r.get("artifact") == "STAGE4_DISCOVERY_UNIT_RECORD"),
                "n_valid": sum(1 for r in recs if r.get("valid", False)),
                "n_invalid_or_missing": sum(1 for r in recs if not r.get("valid", False)),
                "discoveries_effective": k,
                "absolute_rate_effective": (k / n if n else 0.0),
                "wilson_95": _wilson(k, n),
                "raw_discoveries_before_invalid_filter": sum(
                    1 for r in recs if r.get("discovered", False)),
                "exploitation_and_secondary": _exploitation_summary(recs),
                "per_unit_effective": [
                    {"unit_id": r["unit_id"], "config_id": r.get("config_id"),
                     "seed_index": r.get("seed_index"), "valid": bool(r.get("valid", False)),
                     "discovered_effective": bool(r.get("discovered_effective", False)),
                     "raw_discovered": bool(r.get("discovered", False))}
                    for r in recs
                ],
            }
        gate_b_by_distance[str(d)] = {
            "gate_b_evaluate": {k: v for k, v in gb.items() if k != "rows"},
            "paired_vs_blind": paired,
            "scalar_paired_vs_utd": scalar_paired,
            "arm_descriptive": arm_desc,
        }

    # Scalar vs UTD exploitation metric comparison at both distances.
    scalar_vs_utd = {}
    for d in (3, 6):
        pairs = {}
        for scalar_arm, utd_arm in (("SCALAR_RAW", "RAW"),
                                    ("SCALAR_LOG", "LOG"),
                                    ("SCALAR_BLIND", "BLIND")):
            s = gate_b_by_distance[str(d)]["arm_descriptive"][scalar_arm]["exploitation_and_secondary"]
            u = gate_b_by_distance[str(d)]["arm_descriptive"][utd_arm]["exploitation_and_secondary"]
            pairs[f"{scalar_arm}_vs_{utd_arm}"] = {
                "scalar_discovery_rate": s.get("discovery_rate"),
                "utd_discovery_rate": u.get("discovery_rate"),
                "scalar_total_reward_mean": s.get("receiver_total_reward_mean"),
                "utd_total_reward_mean": u.get("receiver_total_reward_mean"),
                "scalar_recovery_reward_mean": s.get("receiver_recovery_reward_mean"),
                "utd_recovery_reward_mean": u.get("receiver_recovery_reward_mean"),
                "scalar_harvest_reward_mean": s.get("receiver_harvest_reward_mean"),
                "utd_harvest_reward_mean": u.get("receiver_harvest_reward_mean"),
                "scalar_matches_or_outperforms_utd_discovery": bool(
                    (s.get("discovery_rate") or 0.0) >= (u.get("discovery_rate") or 0.0)),
                "scalar_matches_or_outperforms_utd_total_reward": bool(
                    (s.get("receiver_total_reward_mean") or 0.0)
                    >= (u.get("receiver_total_reward_mean") or 0.0)),
            }
        scalar_vs_utd[str(d)] = pairs

    gate_b = gate_b_by_distance["6"]["gate_b_evaluate"]
    distance3 = gate_b_by_distance["3"]["gate_b_evaluate"]
    statistics = {
        "artifact": "STAGE4_STATISTICS",
        "version": "1.0",
        "classification": "ACTUAL EXPERIMENTAL RESULT",
        "evidence_label": "ACTUAL EXPERIMENTAL RESULT",
        "manifest": "manifests/stage4_execution_manifest.json",
        "records_file": "results/stage4_discovery_records.json",
        "n_records": len(records),
        "n_expected_records": len(expected_keys),
        "duplicate_record_keys": duplicate_keys,
        "missing_record_keys_count": len(missing_keys),
        "extra_record_keys_count": len(extra_keys),
        "invalid_or_missing_units_count": len(invalid_records),
        "unit_of_analysis": "independent (configuration, controller_seed) pair",
        "units_per_distance_per_arm": 32,
        "thresholds": {
            "gate_b_distance": 6,
            "gate_b_criterion": ">= 2x BLIND discovery rate by at least one deployable interface",
            "deployable_arms": list(UTD_DEPLOYABLE),
            "oracle_excluded": True,
            "threshold_changed": False,
        },
        "gate_b_decision": {
            "distance": 6,
            "passed": bool(gate_b["passed"]),
            "blind_rate": gate_b["blind_rate"],
            "near_zero_blind_baseline": gate_b["near_zero_blind_baseline"],
            "ratios_vs_blind": gate_b["ratios_vs_blind"],
            "oracle_rate_diagnostic_only": gate_b["oracle_rate"],
            "oracle_excluded_from_deployable_evidence": True,
            "deployable_rates": {
                arm: gate_b_by_distance["6"]["arm_descriptive"][arm]["absolute_rate_effective"]
                for arm in UTD_DEPLOYABLE
            },
            "deployable_wilson_95": {
                arm: gate_b_by_distance["6"]["arm_descriptive"][arm]["wilson_95"]
                for arm in UTD_DEPLOYABLE
            },
        },
        "distance_3_descriptive": {
            "passed_same_criterion_descriptively": bool(distance3["passed"]),
            "blind_rate": distance3["blind_rate"],
            "near_zero_blind_baseline": distance3["near_zero_blind_baseline"],
            "ratios_vs_blind": distance3["ratios_vs_blind"],
            "oracle_rate_diagnostic_only": distance3["oracle_rate"],
            "note": "Distance 3 is reported descriptively; Gate B primary criterion is distance 6.",
        },
        "scalar_vs_utd": scalar_vs_utd,
        "scalar_mismatch_disclosure": {
            "temporal_shape_mismatch": "disclosed in results/stage4_scalar_persistence_validation.json",
            "broader_far_tail_beyond_radius_3": True,
            "parameters_refitted": False,
            "post_outcome_tuning": False,
        },
        "by_distance": gate_b_by_distance,
        "invalid_or_missing_records": invalid_records,
    }
    write_json(RESULTS_DIR / "stage4_statistics.json", statistics)
    write_json(RESULTS_DIR / "stage4_invalid_runs.json", {
        "artifact": "STAGE4_INVALID_RUNS",
        "version": "1.0",
        "classification": "ACTUAL EXPERIMENTAL RESULT",
        "evidence_label": "ACTUAL EXPERIMENTAL RESULT",
        "n_expected_records": len(expected_keys),
        "n_records_present": len(records),
        "n_invalid_or_missing": len(invalid_records),
        "handling": "invalid/missing discovery units count as failures for Gate B and are listed here; no selective retry",
        "invalid_or_missing": invalid_records,
        "duplicate_record_keys": duplicate_keys,
        "missing_record_keys": [list(k) for k in missing_keys],
        "extra_record_keys": [list(k) for k in extra_keys],
    })
    print(json.dumps({
        "n_records": len(records),
        "invalid_or_missing": len(invalid_records),
        "gate_b_distance6_passed": gate_b["passed"],
        "distance6_blind_rate": gate_b["blind_rate"],
        "distance6_rates": statistics["gate_b_decision"]["deployable_rates"],
        "distance6_oracle_rate": gate_b["oracle_rate"],
        "distance3_blind_rate": distance3["blind_rate"],
        "distance3_rates": {
            arm: gate_b_by_distance["3"]["arm_descriptive"][arm]["absolute_rate_effective"]
            for arm in UTD_DEPLOYABLE
        },
        "scalar_vs_utd": scalar_vs_utd,
    }, indent=2))


if __name__ == "__main__":
    main()
