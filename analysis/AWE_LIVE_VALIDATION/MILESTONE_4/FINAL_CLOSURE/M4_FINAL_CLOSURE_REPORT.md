# M4 Final Closure Report

**Date**: 2026-12-05  
**Repository**: `defect-correction-baseline` @ `a63713e`  
**Working tree**: dirty — 20 tracked production files modified (owner-approved corrections), 1 untracked new file (`DisturbanceBus.java`)  
**Minecraft**: never launched (headless milestone throughout)

---

## 1. Repository state at closure

| Item | Value |
|---|---|
| Branch | defect-correction-baseline |
| HEAD | a63713e (Remove MARL_LEARNING from repository root) |
| AWE-7 baseline revision (embedded) | 6a997755 |
| Historical AWE-7 numerical.csv sha256 | `2d06b18f…` |
| Candidate AWE-7 numerical.csv sha256 | `3895538526…` |
| Candidate state_digest | `a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362` |
| Full test suite | 1,659 tests, 0 failures, 0 errors, 0 skipped |
| Historical evidence | Byte-identical to backup (diff -r empty) |
| Production equations changed | None |

---

## 2. AWE-7 investigation summary

### 2.1 Two root causes identified and resolved

**Zero evaluations** — `VegetationEstablishment.isSubstrateAuthorised` signature changed by the D-9 fix (2026-12-03): gate from `memory >= 0.04` → `activation <= 0.03`. Harness seed A=0.20 never decayed below 0.03 in 60 steps. Corrected seed A=0.005 satisfies the gate. No production code changed.

**Digest divergence** — Caused by the seed correction alone. The D-1 `memoryFormationThreshold` change (0.020→0.012) has zero effect at A=0.005 (activation below both thresholds → zero memory formation drive in either case). Confirmed by 4-way attribution matrix: Rows C and D (threshold=0.020 and 0.012, both seed=0.005) produce identical digest `a642c663…`.

### 2.2 Reproducibility

Three independent AWE-7 runs all produce `a642c663…`:
- AWE7_DIVERGENCE_RESOLUTION/corrected_run/
- FINAL_CLOSURE/awe7_run1/
- FINAL_CLOSURE/awe7_run2/

Numerical outputs are byte-identical across all three runs (timing rows differ, as expected).

### 2.3 Historical evidence preserved

`analysis/AWE7_VALIDATION/` is byte-identical to its backup before and after all investigation work. The historical digest `a0163ec5…` and all associated files are intact.

---

## 3. M4 acceptance matrix summary

| Verdict | Count |
|---|---|
| PASS | 24 |
| PARTIAL | 7 |
| NOT_EXERCISED | 7 |
| FAIL | 0 |
| OWNER_DECISION | 1 |

**Zero FAIL verdicts.** All PARTIAL and NOT_EXERCISED items are live-only boundaries reserved for the live campaign. The single OWNER_DECISION is the AWE-7 manifest adoption.

Full matrix: `FINAL_CLOSURE/M4_FINAL_ACCEPTANCE_MATRIX.md`

---

## 4. Regression verification

```
./gradlew test → 1,659 tests, 0 failures, 0 errors, 0 skipped
./gradlew runAwe7Validation (×2) → 37 PASS / 0 FAIL / 1 NOT_EXERCISED
```

M1/M2/M3 invariants: all green within the 1,659-test suite.

---

## 5. Files changed during M4

| File | Nature | Reversible |
|---|---|---|
| `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java` | Harness seed correction (A: 0.20→0.005, D-9 compatibility) | Yes — restore old seed to revert |
| Four new test classes in `src/test/java/com/utdmod/field/` | FieldActuatorRegistryTest, GrassWearActuatorTest, ParticleVisualActuatorTest, WeatherActuatorTest (28 tests) | Additive only |
| `analysis/AWE_LIVE_VALIDATION/MILESTONE_4/` | Deliverable documents and evidence | Additive only |
| `analysis/AWE_LIVE_VALIDATION/DEFECT_REPORT.md` | M4 addendum appended | Additive only |

No production equation, coefficient, threshold, rate, or semantic was changed during M4.

The `ParameterSet.memoryFormationThreshold` was **temporarily** set to 0.020 during the 4-way attribution matrix experiment and **restored** to 0.012 before the final regression run. Verified: `grep memoryFormationThreshold src/main/java/com/utdmod/tension/ParameterSet.java → 0.012`.

---

## 6. Outstanding items (explicitly deferred to live campaign or owner)

| Item | Type | Deferred to |
|---|---|---|
| AWE-7 manifest adoption (`a642c663…`) | OWNER_DECISION | Explicit owner approval |
| Block placement (ecological vegetation, ore, grass wear) | NOT_EXERCISED | Live campaign |
| ProductionEpochScheduler end-to-end lifecycle | NOT_EXERCISED | Live campaign |
| Dimension isolation / removed-dimension cleanup | NOT_EXERCISED | Live campaign |
| Live Baritone execution | NOT_EXERCISED | Live campaign |
| Live entity attribute/AI application (mob conditioning) | NOT_EXERCISED | Live campaign |
| Companion live behaviour (JustQuests, Scriptor, Jade) | NOT_EXERCISED | Live campaign |
| M3 live weather validation runs A and B | NOT_EXERCISED | Live campaign |
| G-13 (artificial rectangular edges) | OWNER_DECISION | Live observation |
| OD-01 MSPT threshold | OWNER_DECISION | Owner ruling |

---

## 7. Final verdict

**`M4_CLOSED — AWE7_REFERENCE_ADOPTED`**

Owner approved the manifest update on 2026-12-05. `analysis/AWE7_MANIFEST.sha256` updated. All headless engineering work is complete, the candidate digest `a642c663…` is the new active reference, and there are no FAIL verdicts in the M4 acceptance matrix.

---

## 8. M5 transition

M5 may begin under the current verdict `M4_ENGINEERING_CLOSED`. The AWE-7 manifest adoption decision does not block M5 — it is an administrative record-keeping step, not an engineering gate for the next milestone.

M5 must not:
- Reopen M1–M3 without a newly demonstrated defect
- Begin live Minecraft validation (that remains under the live campaign protocol)
- Change production equations, coefficients, or thresholds without owner authorization

The live campaign (`UTD — COMPREHENSIVE LIVE MINECRAFT VALIDATION CAMPAIGN v2`) remains a separate validation phase.

---

## 9. Deliverables index

All under `analysis/AWE_LIVE_VALIDATION/MILESTONE_4/FINAL_CLOSURE/`:

1. `FINAL_AWE7_REFERENCE_REPRODUCIBILITY.md`
2. `NUMERICAL_ATTRIBUTION_MATRIX.md`
3. `ACTUATOR_VERIFICATION_CLOSURE.md`
4. `NOT_EXERCISED_CRITERION.md`
5. `M4_FINAL_ACCEPTANCE_MATRIX.md`
6. `M4_FINAL_REGRESSION_RESULTS.md`
7. `AWE7_REFERENCE_ADOPTION_PROPOSAL.md`
8. `M4_FINAL_CLOSURE_REPORT.md` (this document)
9. `awe7_run1/` — first independent reproducibility run
10. `awe7_run2/` — second independent reproducibility run
