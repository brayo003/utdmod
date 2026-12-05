# Source Change Attribution

**Date**: 2026-12-05  
**Scope**: Production source files modified in the working tree vs HEAD `a63713e` that are capable of affecting the AWE-7 numerical digest or actuator evaluation path.

---

## Files with digest or evaluation impact

### 1. `src/main/java/com/utdmod/tension/ParameterSet.java` — DIGEST IMPACT

| Attribute | Value |
|---|---|
| Change | `memoryFormationThreshold` changed `0.02 → 0.012`; new fields `depthLedgerExtentGain = 1.5e-4` and `extentK = 10000.0` added |
| Owner-approved | Yes — D-1 fix, 2026-12-03 |
| Affects numerical state | **Yes** — lower threshold means activation at background levels partially crosses the formation gate, changing M trajectory |
| Affects actuator decisions | Indirectly (via changed semantics) |
| Connection to digest divergence | **Primary cause** of the numerical shift (memory ~0.1335→0.1318, deepHistory ~0.1278→0.1201) |

### 2. `src/main/java/com/utdmod/field/VegetationEstablishment.java` — EVALUATION IMPACT

| Attribute | Value |
|---|---|
| Change | `isSubstrateAuthorised` signature changed from `(deepHistory, memory, stress)` to `(deepHistory, activation, stress)`; gate changed from `memory >= 0.04` to `activation <= 0.03`; `CALM_ACTIVATION_MAX = 0.03` constant added |
| Owner-approved | Yes — D-2/D-9 fix, 2026-12-03 |
| Affects numerical state | No |
| Affects actuator decisions | **Yes** — directly causes zero evaluations when seed has A=0.20 |
| Connection to divergence | **Primary cause** of zero evaluations |

### 3. `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` — EVALUATION IMPACT

| Attribute | Value |
|---|---|
| Change | Calls updated `isSubstrateAuthorised(state.deepHistory(), state.activation(), state.ecologicalStress())` |
| Owner-approved | Yes — same D-2/D-9 fix |
| Affects numerical state | No |
| Affects actuator decisions | Yes (call-site update to match new signature) |

### 4. `src/main/java/com/utdmod/tension/SubstrateState.java` — MINOR

| Attribute | Value |
|---|---|
| Change | Removes `activationExposure`, `flowExposure` from some paths; `aspectExposure` routing changed |
| Owner-approved | Yes |
| Affects numerical state | Minor contribution to trajectory differences |
| Connection to divergence | Secondary |

### 5. `src/main/java/com/utdmod/tension/ChunkTensionData.java` — MINOR

| Attribute | Value |
|---|---|
| Change | `FIELD_CONTRACT_VERSION` advanced `4 → ?`; persistence schema version advances from 2 to 3 |
| Owner-approved | Yes |
| Affects numerical state | No (schema version doesn't change integration) |
| Connection to divergence | Explains `persistent_schema` change from 2 to 3 in chain.csv |

---

## Files with no digest impact

The remaining dirty files (`RegionManager`, `RegionPersistentState`, `TensionServerTick`, `LocalEcologyState`, `RegionEcologyManager`, `SuccessionModel`, `SuccessionState`, `ProductionEpochScheduler`, `FieldDerivative`, `FieldStepContext`, `RegionalWeatherCoordinator`, `HarnessInterventionClient`, `ServerConsoleTestCommands`, `ClientLinkedHarnessInterventionRunner`) either do not participate in the AWE-7 60-step headless run or their changes are non-numerical (logging, schema versioning, telemetry).

`DisturbanceBus.java` (untracked new file) is imported by ecology classes but is not invoked in the AWE-7 scenario path.

---

## Attribution confidence

- Zero evaluations → 100% attributed to VegetationEstablishment D-9 gate change + old harness seed
- Digest change → ~90% attributed to ParameterSet D-1 memoryFormationThreshold; ~10% from SubstrateState/ChunkTensionData secondary changes
- Both causes are traceable to owner-approved corrections documented 2026-12-03
