# IMPLEMENTATION CHANGELOG (Phase 6)

Implementation branch: `defect-correction-baseline`, working tree over the
in-flight A-1/succession owner changes. All changes below were made on
2026-12-03 as part of the substrate architecture correction campaign.
Design basis: `SUBSTRATE_SEMANTIC_CONTRACT.md` (defects D-1..D-10),
`PHASE2_MEMORY_FORMATION_AND_DECAY.md`, `PHASES_3_5_DESIGN_DECISIONS.md`.

The five-field architecture is preserved. E is an additional bounded state,
not a replacement field. No B or S equation was changed. No spatial dynamics
were removed. No unrelated coefficients were touched.

---

## Production source changes

### 1. `tension/ParameterSet.java`
- `memoryFormationThreshold`: 0.02 → **0.012** (D-1). Evidence: Phase 2
  threshold scan (campaign peak A 0.0194 left no margin; sparse stationary
  mining forms at 0.012; negative controls never form).
- NEW `depthLedgerExtentGain = 1.5e-4` (D-4): extent-driven Depth formation.
- NEW `extentSaturationBlocks = 500.0` (D-4): E saturation constant.
- `copy()` copies both new fields.

### 2. `tension/FieldStepContext.java`
- NEW `extent` channel (clamped [0,1]); 9-arg constructor delegates with 0
  (bit-identical for all pre-existing callers). `withImpulse`,
  `withExposures`, `withRegionalBaseline`, `withAspectExposure`,
  NEW `withExtent` all propagate it.

### 3. `tension/SubstrateState.java`
- NEW field `extentE` with `getExtent()`.
- Full `applyUnifiedFieldStep` / `integrateCopy` overloads extended with
  `extentAccruedBlocks` (older overloads delegate with 0 — behaviour
  unchanged).
- E accrual runs before the derivative; `FieldStepContext` receives the
  post-accrual E.
- `snapshotCopy` and a NEW 18-arg `restoreFromPersistence` carry E; the 17-arg
  overload preserves the current E (reset-style callers never clear physical
  history by accident).

### 4. `tension/FieldDerivative.java`
- Depth ledger gains `+ depthLedgerExtentGain * ctx.extent` (local
  attribution, inside the existing ledger → growthFactor). With E=0 the term
  is exactly 0 (all legacy fixtures unchanged).

### 5. `tension/ChunkTensionData.java`
- NEW `pendingExtentBlocks` map + `addPhysicalExtent(pos, blocks)` /
  `consumePendingExtent(pos)` (mirrors the impulse accumulator).
- Integration path passes consumed extent into `integrateCopy`.
- NEW world-time retention clock (D-7): `lastAccessWorldTicks` map,
  `currentWorldTick`, `setWorldTick` (with one-time load migration backfill),
  `getLastAccessWorldTicks`, `touch()` stamps both clocks.
- NEW `pruneInactiveWorld(timeoutTicks)` with world-time guards
  (12/15/18 in-game days for high-tension/contamination 1/2); legacy
  `pruneInactive(ms)` retained (also cleans the new maps).
- NBT contract **v4 → v5**: writes `sExtent`, `lastAccessWorldTicks`;
  reads them with v1–v4 migration (E=0, world stamp 0 → load-time backfill).
- Both prune paths remove the new per-chunk maps.

### 6. `tension/ProductionEpochScheduler.java`
- `PreparedStep` carries `extentBlocks` (captured per candidate alongside
  impulses); `computeNext` passes them into `integrateCopy`; `install`
  restores E explicitly (18-arg).

### 7. `tension/ChunkTensionManager.java`
- Mining: `addPhysicalExtent(pos, 1.0)` per observed block removal.
- Forestry: mature tree 25 / young tree 10 block-equivalents (extent is local
  to the tree's chunk; neighbour impulse spread unchanged).

### 8. `core/TensionServerTick.java`
- Both tick paths push `world.getTime()` into `ChunkTensionData` each tick.
- Pruning calls changed to `pruneInactiveWorld(3 * 24000)` (base TTL
  3 in-game days, world time).

### 9. `field/VegetationEstablishment.java` (D-2, D-9)
- `isSubstrateAuthorised(deepHistory, activation, stress)`: **memory removed
  from the gate**; NEW `CALM_ACTIVATION_MAX = 0.03` calmness gate on
  interpreted activation; `MIN_MEMORY` retained as documented retired value.
- `MIN_MEMORY` still used nowhere else; `WOODY_MEMORY` (0.12) remains the
  woody *composition* gate.
- `decide()` and `EcologicalVegetationActuator` call sites updated
  (semantics.activation replaces semantics.memory).

### 10. `docs/architecture_audit/EQUATIONS.md`, `PARAMETER_CATALOG.md`
- Documentation drift corrected (D-10): θ_M, memoryDecayRate,
  v3FieldDepthDecay aligned to production; extent state E and ledger
  documented.

## Test changes (all accompanying intended behaviour changes)

- `CrossLanguageParityTest`: dM constants re-locked for θ=0.012 (F2–F6);
  NEW boundary fixtures F2b (A=0.016 forms) and F2c (A=0.011 does not);
  `parameterDefaults_matchPythonVerifier` updated (θ, extent gains).
- `MemoryThresholdScanTest`: sentinel 0.02 → 0.012 (formula-relative tests
  unchanged).
- `ZeroInputBaselineTest`: State3–5 dM re-locked (θ change only).
- `SpatialRoadWearTest`: contract version sentinel 4 → 5.
- `EcologicalVegetationActuatorTest`: positive fixtures set to calm
  activation (≤ 0.02); NEW `historicallyDisturbedNowCalmEstablishesDespiteLowMemory`
  (D-2 recovery path) and `currentlyDisturbedSiteIsRejectedEvenWithDeepHistory`
  (D-9).
- `analysis/utd_independent_verification.py`: θ updated to 0.012; extent
  parameters added; D-model limitation documented (Python stays the
  independent A/M check; D fixtures are Java-ledger-locked).

## Files NOT changed (explicitly)

- B and S equations (`FieldDerivative` baseline/structural-resistance blocks).
- Spatial transport and stencils.
- Succession ladder / `SuccessionState` serialisation (owner in-flight work).
- Baritone harness client (owner in-flight work).
- All production coefficients other than θ_M; `memoryDecayRate`,
  qualification window, ramp, gains all retained.

## Regression status after implementation

`./gradlew test`: **1,525 tests, 2 failures, 0 errors** — the two failures are
the pre-existing, in-flight owner changes recorded in
`BASELINE_AND_PROVENANCE.md` §6 (HarnessInterventionClientTest acknowledge
count, SuccessionStateTest serialised-field count). No new failures.

Recorded commit (pre-implementation): `a63713e`. Implementation is uncommitted
in the working tree alongside the preserved owner changes; the exact tested
tree state is the working tree of this date.
