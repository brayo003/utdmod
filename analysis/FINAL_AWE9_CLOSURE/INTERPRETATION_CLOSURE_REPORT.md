# INTERPRETATION_CLOSURE_REPORT.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`

Tags: `[SRC]` verified in production source · `[TEST]` verified by automated test

---

## 1. Status

**COMPLETE. PRE-07 CLOSED.**

`InterpretationService` no longer performs an unbounded full-state traversal in a single tick.
Interpretation is now processed in bounded slices by `BoundedInterpretationScheduler`
(budget = 128 positions/tick). Partial results are never promoted. Stale-state is observable.

---

## 2. What PRE-07 required

AWE-8 gate blocked on: "`InterpretationService.interpretWorld` still iterates
`data.getSubstrateStatesView().entrySet()` every 5-tick epoch."

**Discrepancy with current source:** The mutable-map read (`getSubstrateStatesView`) was already
fixed by the EPOCH_SLICED_INTEGRATION programme. `InterpretationService` already read
`getPublishedSubstrateView()` before this programme started. The AWE-8 gate verdict was out
of date on that point.

**Remaining PRE-07 issue (now closed):** The O(N) iteration over `positions` was performed
in a single synchronous call per epoch — unbounded per-tick work. This is now distributed
across ticks via `BoundedInterpretationScheduler.runSlice`.

---

## 3. Implementation

### 3.1 `BoundedInterpretationScheduler`

`[SRC]` `src/main/java/com/utdmod/interpretation/BoundedInterpretationScheduler.java`

- Per-world instance. Owned by `InterpretationService` via `SCHEDULERS` map.
- `onSubstrateCommit(positions, snapshot, epochId, tick)` — starts or supersedes a job.
- `runSlice(tick)` — processes up to `budget` positions. Returns true when job commits.
- `latest()` — last fully committed `Map<ChunkPos, ChunkInterpretation>`.
- `publishedSubstrateEpoch()` — substrate epoch ID of the last committed result.

### 3.2 Wiring in `TensionServerTick`

`[SRC]` `TensionServerTick.tickSubstrate`:

On substrate epoch commit:
```java
interpSched.onSubstrateCommit(loadedSubstrateChunks, chunkData.getPublishedSubstrateView(),
    chunkData.getPublishedEpochId(), tick);
```

Every tick (after substrate slice):
```java
boolean interpCommitted = interpSched.runSlice(tick);
if (interpCommitted) {
    runActuatorsFromSnapshot(sw, chunkData, scheduler.lastCommittedCandidates(),
        interpSched.latest(), tick);
}
```

### 3.3 Synchronous fallback preserved

`[SRC]` `InterpretationService.interpretWorld` (synchronous) is unchanged and still used:
- In `tickSubstrateSynchronous` (pre-scheduler fallback path).
- In test environments (no world event fires, no scheduler registered).

---

## 4. Test evidence

`[TEST]` `BoundedInterpretationSchedulerTest` — 10 tests, all pass:

| Test | Contract |
|---|---|
| `latestIsEmptyBeforeFirstCommit` | No result before first commit |
| `staleResultRetainedWhileJobIsInProgress` | Previous result retained during in-progress job |
| `supersededJobCountsIncrement` | Supersede counted on new substrate commit mid-job |
| `substrateEpochIdRecordedOnCommit` | Epoch ID propagates to `publishedSubstrateEpoch()` |
| `noMoreThanBudgetPositionsPerSlice` | Full job completes across slices |
| `maxPositionsPerSliceNeverExceedsBudget` | Per-slice limit enforced |
| `latestNotUpdatedMidJob` | `latest()` unchanged while job in progress |
| `clearWorldResetsState` | `clearWorld()` resets job state |
| `multipleSequentialJobsRecordCorrectEpochIds` | Sequential jobs record correct epoch IDs |
| `backlogDepthOneWhenJobActive` | Backlog depth = 1 while active, 0 after commit |

---

## 5. Full regression

`[TEST]` 1,410 tests, 0 failures (1,400 prior + 10 new bounded interpretation tests).

---

## 6. What this does not change

- Substrate equations, coefficients, ecological rules — unchanged.
- `BehaviorSelector` tick accumulation — identical to synchronous path.
- `SubstrateInterpretationEngine.computeSemantics` / `inferIntent` — called with same inputs.
- `FieldActuatorRegistry.actuateAll` — called with same `ChunkInterpretation` values.
- `RegionalWeatherCoordinator` and `WorldPresentationState` — called with same map.
