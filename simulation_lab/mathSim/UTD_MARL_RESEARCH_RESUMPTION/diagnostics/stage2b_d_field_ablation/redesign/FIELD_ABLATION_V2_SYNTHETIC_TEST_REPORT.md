# FIELD_ABLATION_V2_SYNTHETIC_TEST_REPORT

**Stage 2b-D Per-Field Observation Ablation V2**
**Date:** 2026-12-21
**Test Command:** `python3 field_ablation_v2_tests.py`

## Executive Summary

All 13 required tests passed, confirming the V2 implementation correctly handles synthetic edge cases, historical compatibility, and statistical decision rules.

## Test Results

### 1. All Five Field Effects Zero

**Input:** 9 seeds × 8 conditions, all recovery values equal to BASE (Δ = 0 for all fields)

**Expected:** `INCONCLUSIVE` (no supported field, no integrity failure)

**Result:** ✅ PASS

**Rationale:** All paired differences are zero, so no field achieves mean Δ > 0 with ≥ 7/9 positive seeds. Holm rejection fails (all p-values = 1.0). Decision class is `INCONCLUSIVE`.

---

### 2. One Strong Positive Field (M)

**Input:** M_ZERO reduces recovery by 10.0 units relative to BASE; all other fields have Δ = 0

**Expected:** `POSITIVE_EVIDENCE` (field M supported)

**Result:** ✅ PASS

**Rationale:**
- Mean Δ(M) = -10.0 < 0
- 9/9 seeds have Δ < 0 (all negative)
- One-sided p-value = 2⁻⁹ = 0.001953125
- Holm rejection: p₁ = 0.001953125 ≤ α/5 = 0.01 → reject
- Decision class: `POSITIVE_EVIDENCE`

---

### 3. One Strong Negative Field (S)

**Input:** S_ZERO improves recovery by 10.0 units relative to BASE (i.e., hiding S helps performance)

**Expected:** `NEGATIVE_EVIDENCE` (field S shows opposite-direction evidence)

**Result:** ✅ PASS

**Rationale:**
- Mean Δ(S) = +10.0 > 0
- 9/9 seeds have Δ > 0
- One-sided p-value = 2⁻⁹ = 0.001953125
- Two-sided Holm rejection: p₂ = 0.001953125 ≤ α/5 = 0.01 → reject
- Decision class: `NEGATIVE_EVIDENCE` (classified as opposite direction, never as support for contribution)

---

### 4. Multiple Positive Fields (A and D)

**Input:** A_ZERO and D_ZERO each reduce recovery by 10.0 units; all other fields have Δ = 0

**Expected:** `POSITIVE_EVIDENCE` (fields A and D supported) + multiple-field dependence supported

**Result:** ✅ PASS

**Rationale:**
- Mean Δ(A) = -10.0, Mean Δ(D) = -10.0
- 9/9 seeds have Δ < 0 for both fields
- One-sided p-values = 2⁻⁹ = 0.001953125 ≤ 0.01 → both fields rejected by Holm
- Decision class: `POSITIVE_EVIDENCE`
- Multiple-field rule: at least two fields individually supported → `multiple_field_dependence_supported = True`

---

### 5. Missing Seed (Seed 9 Removed)

**Input:** 8 seeds × 8 conditions (seed 9 omitted)

**Expected:** `INCONCLUSIVE` (missing evaluation units)

**Result:** ✅ PASS

**Rationale:**
- Coverage check: missing units = {8 conditions × seed 9} = 8 units
- Decision class: `INCONCLUSIVE` with reason `missing_evaluation_units`
- No contribution claims permitted

---

### 6. Duplicate Evaluation Unit

**Input:** One unit (BASE_seed0) duplicated in the dataset

**Expected:** `INTEGRITY_FAILURE` (duplicate unit)

**Result:** ✅ PASS

**Rationale:**
- Duplicate detection: `duplicate_unit:BASE_seed0`
- Decision class: `INTEGRITY_FAILURE` with reason `integrity_validation_failed`
- Integrity validation catches the duplicate before statistical analysis

---

### 7. Checkpoint Hash Incorrect

**Input:** BASE_seed0 checkpoint file SHA-256 set to `"WRONG_HASH"`

**Expected:** `INTEGRITY_FAILURE` (checkpoint identity failure)

**Result:** ✅ PASS

**Rationale:**
- Checkpoint validation: `checkpoint_file_sha256_mismatch`
- Decision class: `INTEGRITY_FAILURE`
- Integrity check `checkpoint_identity` fails

---

### 8. Observation Intervention Changes Underlying Substrate

**Input:** A_ZERO_seed0 probe `grid_state_hash` set to `"CHANGED_SUBSTRATE"`

**Expected:** `INTEGRITY_FAILURE` (substrate invariance failure)

**Result:** ✅ PASS

**Rationale:**
- Substrate validation: `substrate_grid_changed`
- Decision class: `INTEGRITY_FAILURE`
- Integrity check `substrate_invariance` fails

---

### 9. Observation Intervention Accidentally Changes Reward

**Input:** M_ZERO_seed0 reward probe `reward_components.total` set to 999.0

**Expected:** `INTEGRITY_FAILURE` (reward integrity failure)

**Result:** ✅ PASS

**Rationale:**
- Reward validation: `reward_relevant_reward_components_changed`
- Decision class: `INTEGRITY_FAILURE`
- Integrity check `reward_integrity` fails

---

### 10. Paired Comparison Mismatched Evaluation Geometries

**Input:** B_ZERO_seed3 `E_prim.geometries` set to 31 instead of 32

**Expected:** `INTEGRITY_FAILURE` (geometry match failure)

**Result:** ✅ PASS

**Rationale:**
- Geometry validation: `E_prim_geometry_mismatch`
- Decision class: `INTEGRITY_FAILURE`
- Integrity check `geometry_match` fails

---

### 11. n=9 Attainability Check

**Input:** None (structural check)

**Expected:** 2⁻⁹ = 0.001953125 ≤ α/5 = 0.01 → Holm rejection attainable

**Result:** ✅ PASS

**Rationale:**
- `min_attainable_one_sided_p` = 0.001953125
- `smallest_holm_threshold` = 0.01
- `holm_can_ever_reject` = True
- Note: Attainability is not power; actual rejection depends on observed data

---

### 12. Sham Anchor Constant (501) for Fresh Seeds

**Input:** None (structural check)

**Expected:** Fresh seeds 7–9 return 501; legacy arm-C checkpoints all have episode_index = 501

**Result:** ✅ PASS

**Rationale:**
- `sham_start_for(7)` = 501
- `sham_start_for(8)` = 501
- `sham_start_for(9)` = 501
- `verify_legacy_arm_c_anchor()` returns `all_ok = True` for seeds 0–5
- All six legacy arm-C checkpoints have `episode_index = 501` at `episodes_done = 500`

---

### 13. Historical Nine-Unit Compatibility

**Input:** None (read-only check)

**Expected:** 9/9 units reusable

**Result:** ✅ PASS

**Rationale:**
- All nine legacy units pass file SHA-256, condition, seed, snapshot hash, config fingerprint, zeroed fields, and arm policy checks
- Cross-checks (BASE vs A_ZERO probes) all pass for seeds with both units
- `all_reusable = True`, `n_reusable = 9`, `n_units = 9`

---

## Summary

| Test Category | Total | Passed | Failed |
|---------------|-------|--------|--------|
| Synthetic edge cases (10) | 10 | 10 | 0 |
| Implementation checks (3) | 3 | 3 | 0 |
| **Total** | **13** | **13** | **0** |

**Overall result:** ✅ **ALL TESTS PASSED**

## Test Execution

```bash
cd diagnostics/stage2b_d_field_ablation
python3 field_ablation_v2_tests.py
```

**Output:**
```
[PASS] all_zero: class=INCONCLUSIVE
[PASS] one_strong_positive_M: class=POSITIVE_EVIDENCE
[PASS] one_strong_negative_S: class=NEGATIVE_EVIDENCE
[PASS] multiple_positive_A_D: class=POSITIVE_EVIDENCE
[PASS] multiple_positive_A_D: multiple_field_dependence_supported=True
[PASS] missing_seed_9: class=INCONCLUSIVE reason=missing_evaluation_units
[PASS] duplicate_unit: class=INTEGRITY_FAILURE reason=integrity_validation_failed
[PASS] bad_checkpoint_hash: class=INTEGRITY_FAILURE reason=integrity_validation_failed
[PASS] substrate_changed: class=INTEGRITY_FAILURE reason=integrity_validation_failed
[PASS] reward_changed: class=INTEGRITY_FAILURE reason=integrity_validation_failed
[PASS] geometry_mismatch: class=INTEGRITY_FAILURE reason=integrity_validation_failed
[PASS] n9_attainability
[PASS] sham_anchor_constant(501) and legacy_arm_c_all_501=True
[PASS] legacy_compatibility: 9/9 reusable
{
  "all_tests_pass": true,
  "passed": 13,
  "total": 13
}
```

## Conclusion

The V2 implementation correctly handles all synthetic edge cases, validates integrity checks, and preserves historical compatibility. The statistical decision rules are correctly enforced, and the implementation is ready for authorized execution.
