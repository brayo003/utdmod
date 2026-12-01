# S3-B Observational Instrumentation — Test Report

Covers §8 (instrumentation verification) and §9 (build and regression verification). All results are
**fixture/unit scope**; live-server emission is out of scope (§12).

---

## 1. Test inventory

| Class | Tests | Failures | Errors | Skipped | Covers |
|---|---|---|---|---|---|
| `com.utdmod.ecology.S3BInstrumentationTelemetryTest` | 16 | 0 | 0 | 0 | §8 cases 1–12, 14 + disabled-path + §8.1 equivalence |
| `com.utdmod.replay.S3BInstrumentationQueueOverflowTest` | 2 | 0 | 0 | 0 | §8 case 13 |
| `com.utdmod.ecology.S3BRecoveryCorrectionTest` | 20 | 0 | 0 | 0 | Rules N/M/R focused regression (semantics pinned) |
| `com.utdmod.ecology.RegionEcologyVisualWiringTest` | 5 | 0 | 0 | 0 | Rule R routing wiring |
| `com.utdmod.field.PathGateTelemetryTest` | 4 | 0 | 0 | 0 | Existing actuator path-gate telemetry |
| `com.utdmod.experiment.ExperimentLoggerAccountingTest` | 3 | 0 | 0 | 0 | Existing logger accounting |

Focused subtotal: **50 tests, 0 failures.**

Source: `build/test-results/test/TEST-*.xml` (timestamps 2026-11-24T17:37).

---

## 2. §8 requirement → test mapping

| §8 requirement | Test(s) | Result |
|---|---|---|
| 1. Branch records identify recover / degrade / hold | `successionBranchesAreRecordedFromTheReturnedValueNotInferred` | PASS |
| 2. Pre-state and post-state correct | `preAndPostStateAreCapturedFaithfully` | PASS |
| 3. Recovery-progress reset recorded without changing the reset | `recoveryProgressResetIsRecordedWithoutAlteringTheReset` | PASS |
| 4. Fresh disturbance and memory recorded separately | `freshDisturbanceAndDecayingMemoryAreRecordedSeparately` | PASS |
| 5. Neighbour pressure before/after gating recorded | `neighbourPressureBeforeAndAfterGatingIsRecorded` | PASS |
| 6. Recovery support/regeneration recorded without changing calc | `recoverySupportAndRegenerationAreRecordedWithGateReasons` | PASS |
| 7. Ground-restoration eligibility + rejection reasons captured | `groundRestorationEligibilityAndRejectionAreCaptured` | PASS |
| 8. AWE-5 records the exact rejecting gate | `awe5RecordsTheExactRejectingGate` | PASS |
| 9. Scheduler records do not change scheduling | `schedulerSelectionIsRecordedWithoutTouchingPolicy` | PASS |
| 10. Terrain mutation and persistence outcomes distinguishable | `terrainMutationAndPersistenceOutcomesAreDistinguishable` | PASS |
| 11. Missing values remain null/unavailable (not zero) | `missingValuesRemainNullRatherThanZero` | PASS |
| 12. Logging failure does not alter ecological decisions | `loggingFailureDoesNotAlterEcologicalDecisions` | PASS |
| 13. Queue overflow is observable | `s3bEventsDropOldestAndIncrementTheObservableCounter`, `productionCapacityBoundIsSharedAndNonNull` | PASS |
| 14. Logger shutdown preserves accepted records | `shutdownPreservesEveryAcceptedRecord` | PASS |
| (extra) Disabled path allocates nothing and emits nothing | `disabledPathAllocatesNothingAndEmitsNothing` | PASS |
| §8.1 Behavioural equivalence (succession) | `instrumentedAndUninstrumentedSuccessionRunsAreIdentical` | PASS |
| §8.1 Behavioural equivalence (local disturbance) | `instrumentedAndUninstrumentedLocalDisturbanceRunsAreIdentical` | PASS |

### 2.1 Notable assertions

- **Branch is the model's return value, not a snapshot delta** (§8.1): the test asserts the recorded
  `branch` equals the `SuccessionModel.Transition` returned by `SuccessionModel.update` for DEGRADE,
  RECOVER, HOLD and MATURE, and that `branch_reason` is derived from the returned branch + inputs.
- **Reset is observed, not caused** (§8.3): after the DEGRADE update the state's `recoveryProgress()`
  is `0.0` (the production reset still happened) while the record reports
  `recovery_progress_reset=true` with `pre.recovery_progress > 0`.
- **Null ≠ zero** (§8.11): a disturbance-decomposition record with all-null inputs keeps every field
  key present with a `null` value; an unavailable succession state **suppresses** the record rather
  than fabricating a zero state.
- **Failure isolation** (§8.12): forcing a persist-writer initialisation failure increments
  `persistIoFailures()` and the decision + state mutation are unchanged.
- **Overflow** (§8.13): with capacity `4` and `10` records, the buffer stays at `4`, `droppedCount()`
  becomes `6`, and the retained window is the newest (`event_seq` 6…9) — FIFO drop-oldest, no silent
  loss.
- **Shutdown** (§8.14): `17` accepted records persisted as `19` durable lines (2 session headers +
  17 records), all records carry the session id, and `persistIoFailures()==0` on clean shutdown.

---

## 3. §8.1 Behavioural equivalence

Summarized here; detailed in `S3B_BEHAVIOURAL_EQUIVALENCE_REPORT.md`.

Two deterministic scenarios are run once with telemetry **disabled** and once **enabled**, and all
simulation outputs are compared with **zero tolerance** (`delta == 0.0`, no relaxation). Both pass:
identical stage, degradation progress, recovery progress, regeneration potential, ground disturbance,
vegetation condition, ecological stability, soil maturity, last-succession-update, and (for the local
scenario) local disturbance.

---

## 4. §9 Build and regression verification

| §9 item | Command | Outcome |
|---|---|---|
| 1. Full suite offline | `./gradlew test --offline` | BUILD SUCCESSFUL — **178 classes, 1455 tests, 0 failures, 0 errors, 0 skipped** |
| 2. Focused ecological suite | `./gradlew test --offline --tests …` (6 classes) | **50 tests, 0 failures** |
| 3. Isolated AWE-7 | throwaway `/tmp` workspace (symlinked caches) | BUILD SUCCESSFUL — 38 checks, 37 PASS, 0 FAIL, 1 NOT EXERCISED |
| 4. AWE-7 state digest | `numerical.csv` line 11 | `a0163ec5cbe98a2f106b25f8ea473041982ab369d88b826e9486f76843e1810f` — MATCH |
| 5. `numerical.csv` byte-identical | `sha256sum` | `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba` — MATCH |
| 6. Behavioural equivalence | §3 above | PASS |
| 7. Isolated smoke fixture | `./gradlew runS3BTelemetrySmoke --offline` | BUILD SUCCESSFUL (see §5) |
| 8. Every §6 event type emitted | smoke output | 7/7 = true |
| 9. Required fields present/correct | coverage matrix | 0 mandatory fields missing |
| 10. Shutdown preserves accepted records | §2 row 14 | PASS |
| 11. Build ID / fingerprint / JAR / Git | `generateBuildProvenance` + `sha256sum` | recorded (`S3B_INSTRUMENTATION_BUILD_PROVENANCE.md`) |

The full suite count (178 / 1455 / 0 / 0 / 0) is unchanged from the pre-task baseline, confirming the
instrumentation introduced no regression.

---

## 5. §9.7 / §9.8 Telemetry smoke fixture

Command: `./gradlew runS3BTelemetrySmoke --offline`
Fixture: `simulation_lab/reference/java/com/utdmod/ecology/S3BTelemetrySmokeFixture.java` (headless;
does **not** launch Minecraft and never touches a world).

Output (`S3B_TELEMETRY_SMOKE_TEST.jsonl`, refreshed 2026-11-24, session `2026-11-24T20-36-53`):

```
S3B_SMOKE accepted_records=17
S3B_SMOKE durable_lines=19
S3B_SMOKE event_present semantic_succession_transition=true
S3B_SMOKE event_present semantic_disturbance_decomposition=true
S3B_SMOKE event_present semantic_recovery_support=true
S3B_SMOKE event_present semantic_ground_restoration=true
S3B_SMOKE event_present semantic_scheduler_selection=true
S3B_SMOKE event_present semantic_terrain_persistence=true
S3B_SMOKE event_present semantic_vegetation_actuator=true
S3B_SMOKE persist_io_failures=0
```

Durable artifact composition (19 lines): 1 × `semantic_run_meta` + 1 × `semantic_provenance`
headers + 17 §6 records
(succession ×4, disturbance ×2, recovery ×3, ground ×2, scheduler ×2, terrain ×2, vegetation ×2).

All **seven** §6 event types are emitted (§9.8). The durable lines exceed the accepted count, which
is the expected header + records relationship; `persist_io_failures=0`.

---

## 6. Verdict

All §8 instrumentation tests (14 cases + disabled path + 2 behavioural-equivalence tests), the §8.13
overflow tests, the §9 build/regression checks and the §9.7/§9.8 smoke fixture **pass**. The AWE-7
state digest and `numerical.csv` are byte-identical to the §2 baseline; the full suite is unchanged.
The instrumentation is **verified at fixture/unit scope** and **not** verified against a live server
(§12); no live claim is made.
