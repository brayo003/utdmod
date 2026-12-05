# AWE-7 Divergence Resolution Report

**Date**: 2026-12-05  
**Repository**: `/home/lenovo/Git/new_world`  
**Branch / HEAD**: `defect-correction-baseline` @ `a63713e`  
**Working tree**: dirty (owner-approved in-progress corrections)

---

## 1. Initial repository state

| Item | Value |
|---|---|
| HEAD commit | `a63713e` (Remove MARL_LEARNING from repository root) |
| AWE-7 baseline revision | `6a997755` (embedded in SUMMARY.txt: `code_revision=6a997755b235f5bd84590bc8d583b8cd8560973e`) |
| Historical evidence digest | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` |
| Failed rerun digest (pre-correction) | `84204c360c9f7f109bcf3136c49d14adf79d52c436c380d326732de09067de66` |
| Corrected run digest | `a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362` |
| Dirty production source files | 20 (see SOURCE_CHANGE_ATTRIBUTION.md) |
| Untracked new production file | `src/main/java/com/utdmod/ecology/DisturbanceBus.java` |

## 2. Historical evidence integrity

Historical evidence at `analysis/AWE7_VALIDATION/` was verified byte-identical to the backup at `/tmp/AWE7_VALIDATION_backup/` before and after all investigation work. The backup was confirmed from the previous M4 session. `diff -r` returns empty output; the directory is restored and unchanged.

The historical numerical.csv sha256: `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba`

## 3. Exact reproduction commands

| Run | Command | Output location |
|---|---|---|
| Historical baseline | `./gradlew runAwe7Validation` at clean `6a997755` | `analysis/AWE7_VALIDATION/` (preserved) |
| Failed rerun (pre-correction) | `./gradlew runAwe7Validation` at dirty `a63713e` | `MILESTONE_4/AWE7_RERUN_2026-12-05/` |
| Corrected run | `./gradlew runAwe7Validation` at dirty `a63713e` after harness fix | `MILESTONE_4/AWE7_DIVERGENCE_RESOLUTION/corrected_run/` |

## 4. Root causes — two independent divergences

### 4A. Zero actuator evaluations (chain check `6_actuator_evaluation / actuator_decision_path_executed`)

**Root cause**: The D-9 fix (2026-12-03) changed `VegetationEstablishment.isSubstrateAuthorised` from gating on `memory >= MIN_MEMORY (0.04)` to gating on `activation <= CALM_ACTIVATION_MAX (0.03)`. The harness `seedSubstrate` seeded activation at A=0.20 and ran 60 integration steps (3 simulated seconds). With the activation dissipation rate in the current substrate equations, A does not decay from 0.20 to below 0.03 within 60 steps — so `isSubstrateAuthorised` returns false for every chunk on every pass, leaving `ecological_vegetation_evaluations = 0`.

Under the historical equations (clean `6a997755`) the gate was `memory >= 0.04` and memory started at M=0.15, which always passed.

**Classification**: Test-harness incompatibility caused by an owner-approved production correction (D-9). No production defect.

### 4B. Numerical digest change

**Root cause**: `ParameterSet.memoryFormationThreshold` was lowered from `0.02` to `0.012` (D-1 fix, 2026-12-03). This threshold governs whether activation drives memory formation — with a lower threshold, activation at 0.005 (the corrected seed) now partially crosses the threshold and drives slightly different memory trajectories. Additional new parameters (`depthLedgerExtentGain`, `extentK`) were added to `ParameterSet` but are not exercised in the AWE-7 scenario because no extent ledger accumulation occurs in the 60-step headless run.

Concretely, deepHistory shifted from ~0.1278 → ~0.1201, memory from ~0.1335 → ~0.1318, stress from ~0.477 → ~0.473. All values remain finite, bounded, and physically consistent. The substrate correctness checks all pass.

**Classification**: Expected consequence of an owner-approved production correction (D-1). The corrected working tree produces different — but correct — numerical output.

## 5. Earliest checkpoint of divergence

The divergence occurs at the first integration step. The seed value A=0.005 (corrected harness) versus A=0.20 (old harness) produces a different substrate trajectory from tick 0. No intermediate checkpoint matches the historical baseline because the scenario represents a physically different initial condition.

This is intentional: the corrected harness seed represents a "historically-disturbed, now-calm" chunk — the scenario the D-9 fix was designed to authorize. The historical seed represented an actively-disturbed chunk, which the corrected gate now correctly rejects.

## 6. Harness correction applied

**File**: `simulation_lab/reference/java/com/utdmod/ecology/Awe7Evidence.java`  
**Method**: `seedSubstrate`  
**Change**: A seed value changed from `0.20` to `0.005`. M=0.15, D=0.12 (transport, baseline) unchanged.  

The new seed represents:
- A=0.005: activation has decayed to background level (chunk is calm — below CALM_ACTIVATION_MAX=0.03)
- M=0.15: memory remains from prior disturbance
- D=0.12: structural depth elevated (deepHistory ≥ MIN_DEEP_HISTORY=0.10 — authorization gate passes)

No production class, equation, coefficient, or threshold was modified.

## 7. Corrected run results

```
checks=38  pass=37  fail=0  not_exercised=1  verdict=PASS
actuator_decision_path_executed: PASS  evaluations=9  plans=9
state_digest: a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362
repeat_run_byte_identical: PASS
```

The single NOT_EXERCISED is `block_placement` — block registry not bootstrapped in a headless JVM, unchanged from the historical baseline.

## 8. Scientific invariant preservation

No production equation, coefficient, or threshold was changed. The only modified file is `Awe7Evidence.java` (test harness infrastructure). The full 1,659-test regression suite passes with 0 failures.

## 9. Final disposition

**Outcome 2 — Intentional Numerical Evolution Established — Owner Approval Required**

The digest changed from `a0163ec5…` to `a642c663…` because:
- The harness scenario seed was corrected to match the new authorization semantics (harness-side change, authorized)
- The substrate equations changed in the working tree via owner-approved D-1/D-9 fixes (production-side change, already approved)

The proposed new reference digest is `a642c663c4d691bfd556c4d0fcf6e274afd4b987c1fffb0b30a3df2100fdc362`. This requires explicit owner approval before replacing the historical reference in `analysis/AWE7_MANIFEST.sha256` or `analysis/AWE_LIVE_MANIFEST.sha256`.

Evidence supporting the new digest is in `corrected_run/` alongside this document.
