# A6 — Scheduler Test Evidence

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

## Suite

| Suite | Tests | Result | File |
|-------|-------|--------|------|
| `TickBudgetTest` | 12 | 0 failures / 0 errors / 0 skipped | `src/test/java/com/utdmod/core/TickBudgetTest.java` |
| `RegionDiagnosticsBoundedWorkTest` | 4 | 0 failures / 0 errors / 0 skipped | `src/test/java/com/utdmod/core/RegionDiagnosticsBoundedWorkTest.java` |

Commands: `./gradlew test --tests com.utdmod.core.TickBudgetTest` (and `...RegionDiagnosticsBoundedWorkTest`).

## `TickBudgetTest` cases `[TEST]`

| Test method | Requirement covered |
|-------------|---------------------|
| `productionCapsAreDeclaredForEverySubsystem` | every subsystem has a declared ceiling |
| `aggregateCeilingIsTheSumOfFinitePerSubsystemCeilings` | aggregate ceiling = sum of finite ceilings (= 21,313) |
| `beginResetsPerTickAccountingButNotCumulativeStats` | per-tick reset vs cumulative `maxObserved`/`scheduledTicks` |
| `tryConsumeGrantsUpToTheSubsystemCeilingAndDefersTheShortfall` | clamping + deferral recording |
| `exhaustedSubsystemReturnsZeroAndRecordsRejection` | exhausted request → rejection + exhaustion count |
| `unboundedSubsystemIsNotTruncatedByItsOwnCeiling` | an UNBOUNDED subsystem is not truncated by its own ceiling; `record` never truncates |
| `aggregateRemainingTracksConsumption` | aggregate remaining budget accounting |
| `snapshotIsABoundedImmutableView` | `Snapshot` is bounded and immutable |
| `diagnosticsEmitOnlyOnTheBoundedCadence` | observability emits only on the 600-tick cadence |
| `productionTickOpensABudgetWindowAndRecordsDuration` | `TensionServerTick` calls `begin` + `recordDuration` |
| `productionTickReportsPerSubsystemWork` | `TensionServerTick` records `WRAITH_SPAWNING` + `SERPENT_SPAWNING` |
| `diagnosticsClassHasNoUnboundedAccumulators` | diagnostics class has no unbounded accumulator |

## `RegionDiagnosticsBoundedWorkTest` cases `[TEST]` (A6 accounting side of A7.3)

| Test method | Requirement covered |
|-------------|---------------------|
| `refreshUsesAResumableBoundedJobRatherThanASynchronousFullScan` | refresh steps a resumable job, not a synchronous full scan |
| `scanBudgetIsARealFiniteBound` | scan budget is finite and enforced |
| `budgetSeamClampsToPositiveAndResets` | test seam clamps to ≥1 and resets to production budget |
| `refreshIsIdleBeforeAnyRefreshCall` | no work before the first due refresh |

## Result

`[TEST]` All 16 assertions pass. Full repository suite = 173 suites / 1,375 tests / 0 failures /
0 errors / 0 skipped at baseline HEAD `6a99775`.

## Note on scope

These are unit/structural tests of the budget layer and its production wiring. They do **not** measure
live MSPT; that is `[RUNTIME-UNVERIFIED]` and is the subject of OD-01.
