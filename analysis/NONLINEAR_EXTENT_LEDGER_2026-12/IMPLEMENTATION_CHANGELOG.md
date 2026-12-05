# IMPLEMENTATION CHANGELOG

Campaign: UTD Nonlinear Historical Extent Ledger (E)
Date: 2026-12-04  
Branch: `defect-correction-baseline` over HEAD `a63713e`

This changelog describes the nonlinear recalibration of the E ledger introduced
by the prior campaign (`analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/`).
The prior campaign introduced E with a linear accumulation model (K=500). This
campaign replaces that with a nonlinear saturating exponential (K=10000).

---

## Production source changes

### 1. `src/main/java/com/utdmod/tension/ParameterSet.java`

**Before:**
```java
public double extentSaturationBlocks = 500.0;
```

**After:**
```java
public double extentK = 10000.0;
```

The field was renamed from `extentSaturationBlocks` to `extentK` to reflect the
change in semantics: `extentSaturationBlocks` implied a hard saturation at a fixed
block count; `extentK` is a characteristic scale for the exponential model, not a
saturation point. The old `copy()` reference was updated accordingly.

The Javadoc on `depthLedgerExtentGain` was updated to reference the new scale
(`E=0.1 → 950 blocks` rather than `E=0.1 → 50 blocks`).

### 2. `src/main/java/com/utdmod/tension/SubstrateState.java`

**Before:**
```java
// Extent ledger: bounded, monotone, event-driven. No decay, no derivative.
double satBlocks = Math.max(1.0, parameters.extentSaturationBlocks);
extentE = Math.min(1.0, extentE + Math.max(0.0, extentAccruedBlocks) / satBlocks);
```

**After:**
```java
// Extent ledger: bounded, monotone, event-driven. No decay, no derivative.
// Nonlinear (saturating exponential): E_new = 1 - (1 - E_old) * exp(-deltaX / K).
// Equivalent cumulative form: E = 1 - exp(-X/K), where K=extentK=10000.
// With K=0 input or K infinite the term is exactly 0 (no spurious accrual).
double extentDelta = Math.max(0.0, extentAccruedBlocks);
if (extentDelta > 0.0) {
    double K = Math.max(1.0, parameters.extentK);
    extentE = 1.0 - (1.0 - extentE) * Math.exp(-extentDelta / K);
    // Guard against floating-point overshoot near 1.0.
    if (extentE > 1.0) extentE = 1.0;
}
```

The field-level Javadoc on `extentE` was updated to reference the new equation.
The `integrateCopy` Javadoc reference to `extentSaturationBlocks` was updated.

### 3. `src/main/java/com/utdmod/tension/ChunkTensionData.java`

The Javadoc on `addPhysicalExtent()` was updated to reference the nonlinear
model and K=10000. No behavioral change.

---

## NBT contract

**No change.** The NBT contract remains version 5. The key `"sExtent"` stores
a double in [0, 1] and is read/written identically. E values stored by the previous
linear model are loaded without modification — they are correct historical records
under whatever accumulation model was in effect when they were written.

Existing worlds with E values accumulated under the linear model will continue to
function. The E values they contain are simply smaller than they would have been
under the nonlinear model for the same disturbance; going forward, new disturbance
will accumulate via the nonlinear model from whatever E base the world has.

---

## Test changes

### `src/test/java/com/utdmod/tension/CrossLanguageParityTest.java`

The `parameterDefaults_matchPythonVerifier` test asserted `extentSaturationBlocks == 500.0`.
Updated to assert `extentK == 10000.0`.

### `src/test/java/com/utdmod/tension/experiments/Phase7FieldVerification.java`

**v7_1 E saturation assertion:**  
Old: `Math.abs(ePeak - 1.0) < 1e-9` (expected E=1.0 after 18000 blocks)  
New: `ePeak > 0.80` (K=10000: 18000 blocks → E ≈ 0.835, asserting E > 0.80)

**v7_1 long-duration stability seed:**  
Old: 24000 steps × 0.25 b/step = 6000 blocks → E ≈ 0.451  
New: 48000 steps × 0.25 b/step = 12000 blocks → E ≈ 0.699 (ensures D > 0.5)

**v7_2 D-difference assertion:**  
Old: `dH10[0] > dP10[0] + 0.3` (expected large D gap from 400-block history)  
New: `dH10[0] > dP10[0]` (K=10000, 400 blocks → E ≈ 0.039, small but positive D gap)

**v7_4 E distinguishability:**  
Old: `large.getExtent() > medium.getExtent() + 0.1` and `medium > small + 0.1`  
New: `large.getExtent() > medium.getExtent()` and `medium > small` (ordering invariant preserved; absolute gaps smaller at K=10000)

### `src/test/java/com/utdmod/tension/experiments/Phase7PersistenceAndEcologyVerification.java`

**v7_6 ecological authorization:**  
Old: 300-block history to authorize recovery  
New: 5000-block history (K=10000: 300 blocks → E ≈ 0.030, D ≈ 0.035 — below `MIN_DEEP_HISTORY 0.10`; 5000 blocks → E ≈ 0.394, D ≈ 0.37 — above gate)

### `analysis/utd_independent_verification.py`

Updated `extentSaturationBlocks = 500.0` → `extentK = 10000.0` in the parameter
class. The Python verifier is an independent A/M check; E is verified by the Java
experiment suite.

---

## Files NOT changed

- `FieldDerivative.java` — the `depthLedgerExtentGain * ctx.extent` term is unchanged
- `FieldStepContext.java` — the `extent` channel is unchanged
- `ChunkTensionManager.java` — mining and forestry block-equivalent weights unchanged
- `ProductionEpochScheduler.java` — extent capture and integration path unchanged
- `ChunkTensionData.java` (behavioral) — the `addPhysicalExtent/consumePendingExtent` logic is unchanged; only Javadoc updated
- B and S equations — not touched
- Spatial transport and stencils — not touched
- Succession, ecology, vegetation establishment — not touched
- All other coefficients — not changed

## Regression result

`./gradlew test`: **1536 tests, 2 failures, 0 errors**

Both failures are the pre-existing, in-flight owner changes recorded in
`BASELINE_AND_PROVENANCE.md`. No new failures were introduced.
