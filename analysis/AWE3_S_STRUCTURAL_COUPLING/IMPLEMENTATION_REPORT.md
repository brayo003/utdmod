# AWE-3 Extension — Direct Endogenous Ecological Coupling to Structural Resistance (S)

**Status:** implemented, compiled, unit-tested. Live Minecraft and the headless reference
harness were **not** run.

Date: 2026-11-29

---

## 1. Summary

The canonical substrate derivative now supports an optional, independently switched ecological
reinforcement of Structural Resistance:

\[
\dot S =
\underbrace{k_S O G_{\mathrm{stability}}G_{\mathrm{coherence}}(1-S)
+ k_{S,\mathrm{eco}}F_S(1-S)}_{\text{build}}
-\underbrace{r_S(S-S_{\mathrm{neutral}})}_{\text{recenter}}
-\underbrace{L_{\mathrm{impulse}}}_{\text{impulse}}
-\underbrace{L_{\mathrm{burst}}}_{\text{burst}}
\]

The new term is additive. It is **disabled by default**, has its own coefficient, and is exactly
zero when disabled or when the ecological signal is zero. The existing organisation build,
stability qualification, coherence gate, impulse damage, burst damage, neutral recentering and
`[0,1]` clamping are unchanged.

---

## 2. Files changed

| File | Change |
|---|---|
| `src/main/java/com/utdmod/coupling/EndogenousSource.java` | Added `structuralResistanceForcing` as a third bounded component; kept the 2-arg constructor and `NONE` exactly compatible. |
| `src/main/java/com/utdmod/coupling/EndogenousCoupling.java` | Added `STRUCTURAL_RESISTANCE_GAIN_PER_STEP` and `structuralResistanceSource(...)`; updated documentation. |
| `src/main/java/com/utdmod/ecology/EcologicalEndogenousCoupling.java` | Added the independent `F_S` structural-integrity mapping and its weights. |
| `src/main/java/com/utdmod/tension/FieldDerivative.java` | Added the optional `g_S` term to `computeUnified`, recorded it in `endogenousStructuralResistance` and in `FieldAttribution`. |
| `src/main/java/com/utdmod/tension/ParameterSet.java` | Added `substrateEcologicalStructuralResistanceEnabled` (default `false`) and `substrateEcologicalStructuralResistanceGain` (default `0.0002`); preserved both in `copy()` and wired them through `runtime()`. |
| `src/main/java/com/utdmod/config/UTDConfig.java` | Added the two configuration keys. |
| `src/test/java/com/utdmod/coupling/EndogenousCouplingTest.java` | Added structural-source zero/saturation/boundedness tests. |
| `src/test/java/com/utdmod/ecology/EcologicalEndogenousCouplingTest.java` | Added mapping, deterioration and M/D-independence tests. |
| `src/test/java/com/utdmod/tension/FieldDerivativeStructuralEcoTest.java` | New: 10 focused derivative tests. |
| `src/test/java/com/utdmod/tension/ParameterSetStructuralEcoTest.java` | New: 3 configuration/reversibility tests. |
| `analysis/AWE3_COUPLING_MODEL.md` | Updated the previously "reject S" statements to describe the optional extension. |
| `analysis/AWE3_S_STRUCTURAL_COUPLING/IMPLEMENTATION_REPORT.md` | This report. |

`RegionEcologyManager` needed **no change**: its single production provider already samples
`EcologicalEndogenousCoupling.signal(local.environment(), local.succession())` once per chunk and
passes the resulting `EndogenousSource` down the canonical substrate path. The third component
therefore flows through the existing lifecycle automatically.

---

## 3. Ecological structural-integrity mapping

### 3.1 Variables actually available

`EnvironmentalState` (all `[0,1]`): `pioneer`, `grass`, `shrub`, `tree`, `nutrients`, `litter`,
`habitatComplexity`.

`SuccessionState` (all `[0,1]` except stage/tick): `degradationProgress`, `recoveryProgress`,
`groundDisturbance`, `vegetationCondition`, `regenerationPotential`, `ecologicalStability`,
`soilMaturity`.

There is **no root-network variable**. None was invented. No new persisted stock was added.

### 3.2 Implemented signal

\[
F_S = 0.35\,S_m + 0.30\,W + 0.20\,C + 0.15\,L
\]

where

- \(S_m\) = `SuccessionState.soilMaturity()`, the durable load-bearing soil medium.
- \(W = \min(1,\ \text{tree} + 0.5\cdot\text{shrub})\), the standing woody structure.
- \(C\) = `EnvironmentalState.habitatComplexity()`, the derived understory/structural-complexity
  index (`0.50·tree + 0.30·shrub + 0.20·grass` in the succession process).
- \(L\) = `EnvironmentalState.litter()`, the protective surface organic layer.

Weights are non-negative and sum to exactly `1.0`. The result is clamped to `[0,1]` by
`EndogenousSource`; non-finite inputs become `0`.

### 3.3 Why these variables represent structural integrity

- Soil maturity is the persistent medium that resists erosion and supports rooted structure.
- Woody structure is the standing physical capital that directly resists disturbance.
- Habitat complexity adds the understory/grass layer that the Depth mapping deliberately omits;
  it is the main source of information not already present in \(F_M\)/\(F_D\).
- Litter is the surface protection layer that reduces exposure of the soil surface.

### 3.4 Why this is not a copy of the Depth forcing

The existing Depth forcing is \(F_D = 0.65 S_m + 0.35 W\). The new signal adds habitat complexity
and litter with different weights. Since \(F_D\) and \(F_M = 0.60L + 0.40S_m\) are only two
composite values, they cannot in general encode a third, differently weighted combination of
`soil`, `woody`, `complexity` and `litter`. The unit test
`structuralResistanceCarriesInformationNotDeterminedByMemoryAndDepthForcing` constructs two states
with **identical** `F_M` and `F_D` but different `F_S` (extra understory grass raises `C` only).
The signal is therefore genuinely additional, not a duplicate of the M/D forcing values.

---

## 4. Substrate term and implementation

### 4.1 Coupling arithmetic

`EndogenousCoupling.structuralResistanceSource(S, source, gainPerStep)` returns:

```
0                                   if source is null
0                                   if gain is non-finite or <= 0
0                                   if F_S == 0
0                                   if S >= 1
gainPerStep * F_S * (1 - clamp01(S)) otherwise
```

It is an increment per 0.25 s integration step, in the same units as `FieldDerivative`. The
`(1-S)` saturation is applied once. The value is always finite and non-negative and is bounded by
`gainPerStep`.

### 4.2 Canonical derivative

`FieldDerivative.computeUnified(...)` computes the original `dS` exactly as before, then:

```java
double gS = 0.0;
if (parameters.substrateEcologicalStructuralResistanceEnabled) {
    gS = EndogenousCoupling.structuralResistanceSource(
        S, endogenous, parameters.substrateEcologicalStructuralResistanceGain);
}
if (gS != 0.0) {
    dS += gS;
}
```

Because the addition is guarded by `gS != 0.0`, the disabled path performs no floating-point
operation on `dS` at all. The `FieldDerivative` constructor now receives `gS` for
`endogenousStructuralResistance` instead of the previous literal `0.0`.

### 4.3 Attribution

`FieldAttribution` records the S partition as:

- `INTRINSIC` = `organizationBuild + recenter`
- `TRANSPORT` = `0`
- `ENDOGENOUS` = `gS`
- `EXTERNAL` = `-(impulseLoss + rateLoss)`

The new term is therefore reported separately from intrinsic organisation/recentering and from
impulse/burst damage, and the four components reconstruct `dS`.

---

## 5. Configuration and reversibility

`UTDConfig`:

| Key | Default | Meaning |
|---|---|---|
| `substrateEcologicalStructuralResistanceEnabled` | `false` | Enables the optional S contribution. |
| `substrateEcologicalStructuralResistanceGain` | `0.0002` | Per-step gain; documented safe range `[0, 0.01]`. |

`ParameterSet` mirrors both fields and `copy()` preserves them. `runtime()` reads both from
`UTDConfig` **independently of** `substrateGameplayTuningEnabled`, so enabling the S extension does
not silently activate the unrelated gameplay overrides. A non-finite or negative configured gain is
coerced to `0.0`. The existing `sBuildGain`, `sImpulseGain`, `sBurstGain`, `sRecenterRate` and
`sNeutral` are untouched.

Disabling the S coupling does **not** disable the always-on M/D ecological coupling.

---

## 6. Provider and sampling integration

Traced lifecycle:

1. `RegionEcologyManager.register()` installs the single production `EndogenousProvider`.
2. `ProductionEpochScheduler` / `ChunkTensionData` call `EndogenousCoupling.sample(world, pos)`
   once per chunk per integration step.
3. The provider reads the already-owned `LocalEcologyState` via `peekLocal` (never creates state)
   and returns `EcologicalEndogenousCoupling.signal(environment, succession)`.
4. That `EndogenousSource` is passed to `SubstrateState.integrate...`, then to
   `FieldDerivative.computeUnified`, where the third component is read.

No second provider, no additional world scan, no cache and no persistence were introduced. A
missing/uninitialised environment still yields `EndogenousSource.NONE`.

---

## 7. Test results

Commands actually executed:

```
./gradlew compileJava compileTestJava --console=plain
./gradlew test --tests 'com.utdmod.coupling.*' \
  --tests 'com.utdmod.ecology.EcologicalEndogenousCouplingTest' \
  --tests 'com.utdmod.tension.FieldDerivativeStructuralEcoTest' \
  --tests 'com.utdmod.tension.FieldAttributionTest' \
  --tests 'com.utdmod.tension.SubstrateStateEndogenousTest' \
  --tests 'com.utdmod.tension.FieldDerivativeParityTest' \
  --tests 'com.utdmod.tension.ParameterSetStructuralEcoTest'
./gradlew test --console=plain
```

Result: **BUILD SUCCESSFUL**. Full suite: **1486 tests, 0 failures, 0 errors, 0 skipped**.

Focused classes:

| Test class | Tests | Result |
|---|---:|---|
| `FieldDerivativeStructuralEcoTest` | 10 | pass |
| `ParameterSetStructuralEcoTest` | 3 | pass |
| `EndogenousCouplingTest` | 9 | pass |
| `EcologicalEndogenousCouplingTest` | 7 | pass |
| `FieldAttributionTest` | 4 | pass |
| `SubstrateStateEndogenousTest` | 3 | pass |

Coverage of the requested behaviours:

1. **Backward compatibility** — disabled feature is bit-identical; M/D coupling still produces
   positive increments; `EndogenousSource.NONE` remains zero.
2. **Zero ecological structure** — `F_S = 0`, `g_S = 0`, derivative equals baseline exactly.
3. **Mature ecology** — positive, bounded, finite contribution.
4. **Deterioration** — `F_S` and `g_S` fall when soil/woody/litter/complexity fall; no latching.
5. **Saturation** — exact `(1-S)` proportionality at `S = 0, 0.5, 0.99`; exactly zero at `S = 1`.
6. **Independent configuration** — S gain does not change M/D increments; copy preserves settings;
   runtime reads the flag without gameplay tuning.
7. **Impulse damage** — strong impulse still makes `dS < 0` despite a positive ecological term.
8. **Neutral recentering** — still pulls toward `sNeutral` with the feature enabled.
9. **Distinct information** — identical A/M/D/B/S with different `F_S` yields different `dS`; and
   identical `F_M`/`F_D` with different `F_S` is possible.
10. **Numerical safety** — NaN/inf forcing clamps to zero; NaN/negative gain yields zero; `dS`
    stays finite.
11. **Attribution** — endogenous S contribution recorded separately; sum reconstructs `dS`.

---

## 8. Numerical bounds

- `F_S ∈ [0, 1]` by construction and `EndogenousSource` clamping.
- `g_S ∈ [0, gainPerStep]`; with the default `0.0002`, the maximum possible S increment from
  ecology is `0.0002` per 0.25 s step.
- The final `S` is still clamped to `[0,1]` by `SubstrateState`.
- The contribution cannot overcome impulse damage: impulse loss is quadratic in the excess and
  is unchanged.

---

## 9. Backward-compatibility evidence

- `FieldDerivativeStructuralEcoTest.disabledFeatureIsBitIdentical...` compares the disabled path
  against the no-source path with zero tolerance for all five derivatives.
- `FieldAttributionTest` and `SubstrateStateEndogenousTest` continue to pass unchanged.
- The 2-argument `EndogenousSource` constructor delegates to the 3-argument constructor with a
  zero third component, so every existing fixture behaves identically.
- `EndogenousSource.NONE` is constructed with three explicit zeros.
- Default configuration leaves the feature off.

---

## 10. Verification status

| Item | Status |
|---|---|
| Source implementation | **Implemented** |
| Compilation (`compileJava`, `compileTestJava`) | **Compiled successfully** |
| Focused unit tests | **Unit-tested, pass** |
| Full unit suite | **Unit-tested, pass (1486/1486)** |
| Headless reference harness (`./gradlew runAwe3Validation`) | **Run: 35/37 checks pass; 2 pre-existing drift failures unrelated to this change** |
| Provider code path | **Integration traced in source**; not exercised against a live `ServerWorld` |
| Live Minecraft / live experiment | **Not run** (explicitly out of scope) |

A successful compilation and unit suite are not claimed as proof of live runtime behaviour.

### Reference harness result

`./gradlew runAwe3Validation` completed headlessly (no Minecraft launch) and wrote
`analysis/AWE3_VALIDATION/`. It reported `checks=37 failures=2`.

Passing checks include the zero-coupling fixed point, attribution partition, boundedness,
long-term stability, exactly-one-sample-per-step lifecycle, positive source evaluation, and all
controls. The two failures are:

- `C12_awe25_regression.production_sources_unchanged` — compares `SuccessionProcess.java` and
  `SuccessionState.java` against `analysis/AWE25_MANIFEST.sha256`. Neither file was changed by
  this task, but the workspace `SuccessionProcess.java` already had a different hash before the
  extension (`3205…` actual vs `8656…` manifest).
- `C13_persistence.no_new_nbt_keys` — expects the older key list
  `[dist, env, envtick, s, tick, type]`. The current `LocalEcologyState` already persists the
  pre-existing AWE-6 `fresh` and `tbase` keys, so the harness expectation is stale.

The harness predates the S extension, so it does not exercise `F_S` or `g_S`; it validates that the
existing AWE-3 M/D path still behaves as before.

---

## 11. Remaining limitations

- The `EndogenousCouplingSnapshot` public API record still exposes only the M/D forcings. Extending
  that record would break its existing constructor arity, so it was left unchanged to preserve
  source compatibility. The S forcing is available internally via
  `EndogenousSource.structuralResistanceForcing()`.
- The mapping uses `habitatComplexity` as the understory structural term. In production this value
  is derived from cover, so it is not an independent persisted variable; it is a legitimate
  existing state field, but it is correlated with woody cover by construction.
- No live provider/integration test was added because constructing a valid `ServerWorld` is outside
  the unit-test seam used by this project.
- The feature remains experimental and off by default; enabling it is a production decision that
  still requires the coupled/uncoupled comparison experiments described in the task guidance.
