# REGRESSION_RESULTS.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[TEST]` verified by automated test

---

## 1. Summary

**PASS. 1,400 tests, 0 failures, 0 errors, 0 skipped.**

Command: `./gradlew test --offline --rerun-tasks`
Result: `BUILD SUCCESSFUL`

Pre-programme baseline (from `EPOCH_SLICED_INTEGRATION`): 1,400 tests, 0 failures.
Post-migration: 1,400 tests, 0 failures. No test was broken.

---

## 2. What the regression covers

The existing test suite was not modified in this programme. It covers:

- Substrate integration equations (activation, memory, depth, baseline, structural resistance,
  transport) — `IntegrationEpochTest`, substrate unit tests
- Published-state contracts — `EpochSlicedProductionContractTest` (24 tests)
- Region lifecycle — region reconstruction and classification tests
- Persistence (NBT save/load) — persistence audit tests
- Ecology and actuator semantics — interpretation and actuator tests
- Server-thread restrictions and dimension isolation — thread safety tests
- Existing AWE-7 historical digest — digest integrity check
- API contracts — public API surface tests

---

## 3. Changes made in this programme

The following production files were modified. No existing test was changed.

| File | Change |
|---|---|
| `src/main/java/com/utdmod/tension/ProductionEpochScheduler.java` | New file — production scheduler |
| `src/main/java/com/utdmod/tension/ChunkTensionData.java` | Added `publishEpochSnapshotFromScheduler`, `initProductionScheduler`, `getProductionScheduler` |
| `src/main/java/com/utdmod/core/TensionServerTick.java` | Replaced `tickSubstrate` body with scheduler-driven path; added `tickSubstrateSynchronous` fallback; added `runInterpretationAndActuators` helper; added world-load and server-stopping lifecycle hooks |
| `src/main/java/com/utdmod/core/TickBudget.java` | Added `PUBLICATION` subsystem; updated comments on `SUBSTRATE_INTEGRATION` and `INTERPRETATION` caps |
| `src/main/java/com/utdmod/interpretation/InterpretationService.java` | Eliminated full-snapshot copy; uses `getPublishedSubstrateView()` directly |

---

## 4. Why no existing tests broke

- `integrateAllSubstrateStates` is unchanged — tests that call it directly still pass.
- `getPublishedSubstrateView` semantics are unchanged — `EpochSlicedProductionContractTest` still passes.
- `InterpretationService.interpretWorld` still accepts the same inputs and returns the same
  types — the snapshot copy was an internal detail not visible through the API.
- `TickBudget` adding a new enum value does not change existing subsystem ordinals in a way
  that breaks existing tests (the array is re-initialized in the static block and in
  `resetForTesting`).
- `TensionServerTick.tickSubstrate` is not directly unit-tested — it runs only in a live
  server context. The scheduler fallback to `tickSubstrateSynchronous` preserves test
  environment behaviour.
