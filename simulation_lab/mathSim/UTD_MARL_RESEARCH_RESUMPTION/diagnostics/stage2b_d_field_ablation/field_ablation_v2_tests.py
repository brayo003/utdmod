"""
field_ablation_v2_tests.py
==========================

Local synthetic + historical validation for the Stage 2b-D field-ablation V2 implementation.

This script is read-only with respect to historical artifacts; synthetic fixtures live only in
memory (no evaluation units are created on disk).  It is NOT an experiment runner.
"""
from __future__ import annotations

import copy
import json
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import field_ablation_config_v2 as CFG          # noqa: E402
import field_ablation_stats as S                # noqa: E402
import field_ablation_integrity as INT          # noqa: E402

SEEDS = CFG.SEEDS
CONDS = CFG.CONDITIONS
EXP_PRIM = [[[16, 16], [3, 1]], [[12, 13], [1, 3]]]
EXP_GEN = [[[19, 19], [4, 0]]]


def _base_obs():
    # 32-dim: five 6-vectors (A,M,D,B,S,res) + position.  All fields = 1.0; res = 0.5; pos=(0.25,0.75)
    v = []
    for _ in range(5):
        v.extend([1.0, 1.0, 1.0, 1.0, 1.0, 0.5])
    v.extend([0.25, 0.75])
    return v


BASE_OBS = _base_obs()


def _obs_for(cond):
    v = list(BASE_OBS)
    if cond == "BASE":
        return v
    if cond == "SPATIAL_SHAM":
        # permute only substrate block fields (indices 0..4 of each block); keep res (5) and pos
        for b in range(5):
            for i in range(5):
                v[6 * b + i] = float((b + i + 1) % 7)
        return v
    idx = CFG.expected_zero_indices(cond) or ()
    for i in idx:
        v[i] = 0.0
    return v


def make_unit(seed, cond, recovery, manifest):
    obs = _obs_for(cond)
    reward_components = {"harvest": 0.0, "degradation": 0.0, "recovery": 1.0,
                         "survival": 1.0, "total": 2.0}
    probe = {
        "obs_agent1": obs,
        "grid_state_hash": f"grid{seed}",
        "resource_hash": f"res{seed}",
        "agent_cell_fields": {"A": 0.0, "M": 0.0, "D": 1.0, "B": 1.0, "S": 1.0,
                              "res": 5.0, "recovery_eligible": True},
        "probe_centre": [16, 16], "probe_offset": [3, 1],
    }
    reward_probe = {
        "state_hash_after": f"rgrid{seed}",
        "resource_hash_after": f"rres{seed}",
        "reward_components": dict(reward_components),
        "initial_state_hash": f"igrid{seed}",
        "initial_resource_hash": f"ires{seed}",
    }
    eprim = {
        "sampled": {"recovery_mean": float(recovery), "discovery_rate": 1.0,
                    "entropy_mean": 0.5, "action_dist": [1.0, 0, 0, 0, 0]},
        "greedy": {"recovery_mean": float(recovery), "discovery_rate": 1.0,
                   "entropy_mean": 0.5, "action_dist": [1.0, 0, 0, 0, 0]},
        "geometries": EXP_PRIM,
        "sampled_records": [],
        "greedy_records": [],
    }
    egen = copy.deepcopy(eprim)
    egen["geometries"] = EXP_GEN
    return {
        "condition": cond,
        "seed": int(seed),
        "arm_policy": "B",
        "checkpoint": CFG.checkpoint_relpath(seed),
        "checkpoint_actor_hash": manifest[str(seed)]["actor_hash"],
        "checkpoint_file_sha256": manifest[str(seed)]["file_sha256"],
        "snapshot_hash": CFG.SNAPSHOT_HASH,
        "config_fingerprint": CFG.CONFIG_FINGERPRINT,
        "zeroed_block_fields": list(CFG.expected_zero_fields(cond)),
        "zeroed_absolute_indices": ("ALL_5_FIELDS_VIA_SHAM" if cond == "SPATIAL_SHAM"
                                    else list(CFG.expected_zero_indices(cond) or ())),
        "probe": probe,
        "reward_probe": reward_probe,
        "E_prim": eprim,
        "E_gen": egen,
    }


def make_manifest(seeds=SEEDS):
    return {str(s): {"exists": True, "file_sha256": f"ckptsha{s}", "actor_hash": f"actor{s}"}
            for s in seeds}


def make_dataset(effects=None, manifest=None):
    """effects: dict field-or-condition -> recovery drop relative to BASE (positive = drop)."""
    effects = effects or {}
    manifest = manifest or make_manifest()
    units = []
    for seed in SEEDS:
        base_rec = 50.0 + 0.25 * (seed % 5)
        for cond in CONDS:
            if cond == "BASE":
                rec = base_rec
            elif cond in ("RESOURCE_ONLY", "SPATIAL_SHAM"):
                rec = base_rec - effects.get(cond, 0.0)
            else:
                fld = cond[0]
                rec = base_rec - effects.get(fld, effects.get(cond, 0.0))
            units.append(make_unit(seed, cond, rec, manifest))
    return units, manifest


def evaluate(units, manifest):
    return S.evaluate_v2(units, seeds=SEEDS, conditions=CONDS,
                         expected_prim=EXP_PRIM, expected_gen=EXP_GEN,
                         checkpoint_manifest=manifest, allow_legacy_missing_sha=False)


def run_case(name, units, manifest, expect_class, expect_fields=None, expect_check=None):
    d = evaluate(units, manifest)
    ok = d["decision_class"] == expect_class
    details = []
    if expect_fields is not None:
        got = d.get("contribution_supported_fields") if expect_class == "POSITIVE_EVIDENCE" \
            else d.get("classified", {}).get("positive_fields")
        if expect_class == "NEGATIVE_EVIDENCE":
            got = d.get("classified", {}).get("negative_fields")
        if set(got or []) != set(expect_fields):
            ok = False
            details.append(f"fields got {got} expected {expect_fields}")
    if expect_check:
        chk = d.get("integrity_validation", {}).get("checks", {})
        if chk.get(expect_check) is not False:
            ok = False
            details.append(f"check {expect_check} was {chk.get(expect_check)}")
    print(f"[{'PASS' if ok else 'FAIL'}] {name}: class={d['decision_class']} "
          + (f"reason={d.get('reason')} " if d.get("reason") else "")
          + (f"details={details}" if details else ""))
    return ok, d


def main():
    results = []

    # 1. all five field effects zero
    u, m = make_dataset({})
    results.append(run_case("all_zero", u, m, "INCONCLUSIVE", expect_fields=[])[0])

    # 2. one strong positive field (M)
    u, m = make_dataset({"M": 10.0})
    results.append(run_case("one_strong_positive_M", u, m, "POSITIVE_EVIDENCE",
                            expect_fields=["M"])[0])

    # 3. one strong negative field (S: hiding S improves performance -> negative Delta)
    u, m = make_dataset({"S": -10.0})
    results.append(run_case("one_strong_negative_S", u, m, "NEGATIVE_EVIDENCE",
                            expect_fields=["S"])[0])

    # 4. multiple positive fields (A and D)
    u, m = make_dataset({"A": 10.0, "D": 10.0})
    ok, d = run_case("multiple_positive_A_D", u, m, "POSITIVE_EVIDENCE",
                     expect_fields=["A", "D"])
    multi_ok = d.get("classified", {}).get("multiple_field_dependence", {}) \
        .get("multiple_field_dependence_supported") is True
    print(f"[{'PASS' if multi_ok else 'FAIL'}] multiple_positive_A_D: "
          f"multiple_field_dependence_supported={multi_ok}")
    results.append(ok and multi_ok)

    # 5. missing seed (seed 9 removed)
    u, m = make_dataset({"M": 10.0})
    u_missing = [x for x in u if x["seed"] != 9]
    results.append(run_case("missing_seed_9", u_missing, m, "INCONCLUSIVE")[0])

    # 6. duplicate evaluation unit
    u, m = make_dataset({"M": 10.0})
    u_dup = u + [copy.deepcopy(u[0])]
    results.append(run_case("duplicate_unit", u_dup, m, "INTEGRITY_FAILURE")[0])

    # 7. checkpoint hash incorrect
    u, m = make_dataset({"M": 10.0})
    for x in u:
        if x["condition"] == "BASE" and x["seed"] == 0:
            x["checkpoint_file_sha256"] = "WRONG_HASH"
    results.append(run_case("bad_checkpoint_hash", u, m, "INTEGRITY_FAILURE",
                            expect_check="checkpoint_identity")[0])

    # 8. observation intervention changes underlying substrate
    u, m = make_dataset({"M": 10.0})
    for x in u:
        if x["condition"] == "A_ZERO" and x["seed"] == 0:
            x["probe"]["grid_state_hash"] = "CHANGED_SUBSTRATE"
    results.append(run_case("substrate_changed", u, m, "INTEGRITY_FAILURE",
                            expect_check="substrate_invariance")[0])

    # 9. observation intervention accidentally changes reward
    u, m = make_dataset({"M": 10.0})
    for x in u:
        if x["condition"] == "M_ZERO" and x["seed"] == 0:
            x["reward_probe"]["reward_components"]["total"] = 999.0
    results.append(run_case("reward_changed", u, m, "INTEGRITY_FAILURE",
                            expect_check="reward_integrity")[0])

    # 10. paired comparison mismatched evaluation geometries
    u, m = make_dataset({"M": 10.0})
    for x in u:
        if x["condition"] == "B_ZERO" and x["seed"] == 3:
            x["E_prim"]["geometries"] = EXP_PRIM[:-1]
    results.append(run_case("geometry_mismatch", u, m, "INTEGRITY_FAILURE",
                            expect_check="geometry_match")[0])

    # Additional implementation checks
    # config / resolution enforce n=9 attainability
    reslim = S.resolution_limit(9, 5)
    att_ok = (reslim["min_attainable_one_sided_p"] == 2.0 ** -9
              and reslim["holm_can_ever_reject"] is True)
    print(f"[{'PASS' if att_ok else 'FAIL'}] n9_attainability")
    results.append(att_ok)

    # sham anchor for fresh seeds is the pre-registered constant; legacy ckpts all 501
    anchor_ok = True
    try:
        fresh_anchor = L = __import__("field_ablation_lib").sham_start_for(7)
        if fresh_anchor != 501:
            anchor_ok = False
        legacy_check = INT.verify_legacy_arm_c_anchor()
        if not legacy_check.get("all_ok"):
            anchor_ok = False
        print(f"[{'PASS' if anchor_ok else 'FAIL'}] sham_anchor_constant(501) and "
              f"legacy_arm_c_all_501={legacy_check.get('all_ok')}")
    except Exception as exc:
        anchor_ok = False
        print(f"[FAIL] sham_anchor check raised {exc!r}")
    results.append(anchor_ok)

    # Historical nine-unit compatibility (read-only)
    compat = INT.check_legacy_units_v2()
    compat_ok = bool(compat["all_reusable"] and compat["n_units"] == 9
                     and compat["n_reusable"] == 9)
    print(f"[{'PASS' if compat_ok else 'FAIL'}] legacy_compatibility: "
          f"{compat['n_reusable']}/{compat['n_units']} reusable")
    results.append(compat_ok)

    all_ok = all(results)
    print(json.dumps({"all_tests_pass": bool(all_ok), "passed": sum(results),
                      "total": len(results)}, indent=2))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
