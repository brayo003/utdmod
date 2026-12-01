# TEST_EVIDENCE.md

Programme: `EPOCH_SLICED_INTEGRATION`
Evidence directory: `analysis/EPOCH_SLICED_INTEGRATION/`

Tags: `[TEST]` verified by automated test · `[SRC]` verified in current production source

---

## 1. Summary

**24 new production-path tests added. 1,400 total tests, 0 failures.**

Pre-programme baseline: 1,376 tests, 0 failures (from `analysis/FINAL_PRE_LIVE_CLOSURE/`).
This programme adds 24 tests in `EpochSlicedProductionContractTest`.
Post-programme: **1,400 tests, 0 failures, 0 errors, 0 skipped**.

Command: `./gradlew test --offline --rerun-tasks`
Result: `BUILD SUCCESSFUL`

---

## 2. New test file

`src/test/java/com/utdmod/tension/EpochSlicedProductionContractTest.java` — 24 tests.

---

## 3. Test inventory against §9 requirements

| §9 requirement | Test method | Verdict |
|---|---|---|
| Deterministic candidate ordering | `frozenEpochPreservesCandidateOrderAcrossIdenticalInputs` | PASS |
| Bounded slice execution | `boundedSlicingCoversAllCandidatesExactlyOnce`, `zeroBudgetStagesNothing`, `singleLargeSliceCoversManyChunks` | PASS |
| Complete candidate coverage | `boundedSlicingCoversAllCandidatesExactlyOnce`, `logicalStepNotSilentlyDropped_stagedCountEqualsCommittedCount` | PASS |
| No candidate silently omitted | `logicalStepNotSilentlyDropped_stagedCountEqualsCommittedCount` | PASS |
| No duplicate processing within an epoch | `boundedSlicingCoversAllCandidatesExactlyOnce` | PASS |
| Frozen-input semantics | `frozenSnapshotIsolatedFromLiveMutations`, `stagerReceivesFrozenSnapshotNotLiveMap` | PASS |
| Neighbour consistency | `allCandidatesSeeSameNeighbourValuesWithinOneEpoch` | PASS |
| Atomic publication | `publishedStateNotUpdatedUntilEpochCommits`, `publishedStateNullBeforeFirstCommit` | PASS |
| Previous published state retained during incomplete epoch | `previousPublishedStateRetainedWhenEpochIsPartiallyStaged` | PASS |
| Aborted epoch isolation | `abortedEpochDoesNotChangePublishedState` | PASS |
| External mutation handling | `instantaneousImpulseConsumedBeforeEpochNotDuplicatedInCommit`, `multipleImpulsesToSameChunkAccumulateBeforeConsumption` | PASS |
| Integrator writes not self-redirtying | `instantaneousImpulseConsumedBeforeEpochNotDuplicatedInCommit` | PASS |
| Loaded-chunk safety | `stagerReturnsNullForUnloadedChunkAndAdvancesCursor`, `noForcedChunkLoading_allCandidatesMustBeExplicitlyPresent` | PASS |
| No forced chunk loading | `noForcedChunkLoading_allCandidatesMustBeExplicitlyPresent` | PASS |
| Logical-time backlog accounting | `epochIdentityMonotonicallyIncreases`, `logicalStepNotSilentlyDropped_stagedCountEqualsCommittedCount` | PASS |
| Restart recovery | `getPublishedSubstrateViewFallsBackToWorkingStateBeforeFirstPublish` | PASS |
| Interpretation reading only published state | `getPublishedSubstrateViewDoesNotReturnGetSubstrateStatesViewReference`, `publishedViewIsUnmodifiableByCallers` | PASS |
| Full-scan differential equivalence | `singleSliceEpochProducesIdenticalResultToFullCommit`, `multipleSlicesProduceSameResultAsOneFullSlice` | PASS |
| Downstream region/ecology equivalence | `committedValuesMatchStagedValues`, `skippedCandidatesAreNotPassedToCommitter` | PASS |

---

## 4. §9 requirements not covered by unit tests (documented gaps)

| §9 requirement | Reason not covered | Evidence elsewhere |
|---|---|---|
| Catch-up behaviour under live backlog | Requires `EpochSlicedScheduler` running over multiple ticks — covered by `backlog_catchup` and `SLICED_10` scenarios in the differential harness | `DIFFERENTIAL_RESULTS.md §4.4` |
| Restart recovery with persisted NBT | Requires a full world save/load cycle; production NBT persistence tests cover substrate field persistence | `D_REGION_REBUILD_TEST_EVIDENCE.md`, existing persistence tests |
| Tests must fail when epoch is incomplete but incorrectly published | The `publishedStateNotUpdatedUntilEpochCommits` test covers this; `IntegrationEpoch.commit` throws on incomplete epoch so incorrect publication is structurally prevented | `IntegrationEpochTest.commitRequiresAFullyStagedEpoch` |
| Tests must fail when a logical step is silently dropped | `logicalStepNotSilentlyDropped_stagedCountEqualsCommittedCount` covers equal count; harness `SLICED_FULL` committed=60/60 for all 17 scenarios | `DIFFERENTIAL_RESULTS.md §4.2` |

---

## 5. All 24 test names (confirmed PASS)

```
publishedStateNullBeforeFirstCommit
stagerReceivesFrozenSnapshotNotLiveMap
allCandidatesSeeSameNeighbourValuesWithinOneEpoch
frozenSnapshotIsolatedFromLiveMutations
multipleSlicesProduceSameResultAsOneFullSlice
logicalStepNotSilentlyDropped_stagedCountEqualsCommittedCount
skippedCandidatesAreNotPassedToCommitter
publishedStateNotUpdatedUntilEpochCommits
instantaneousImpulseConsumedBeforeEpochNotDuplicatedInCommit
previousPublishedStateRetainedWhenEpochIsPartiallyStaged
singleLargeSliceCoversManyChunks
zeroBudgetStagesNothing
boundedSlicingCoversAllCandidatesExactlyOnce
abortedEpochDoesNotChangePublishedState
getPublishedSubstrateViewFallsBackToWorkingStateBeforeFirstPublish
multipleImpulsesToSameChunkAccumulateBeforeConsumption
getPublishedSubstrateViewDoesNotReturnGetSubstrateStatesViewReference
epochIdentityMonotonicallyIncreases
frozenEpochPreservesCandidateOrderAcrossIdenticalInputs
singleSliceEpochProducesIdenticalResultToFullCommit
stagerReturnsNullForUnloadedChunkAndAdvancesCursor
committedValuesMatchStagedValues
noForcedChunkLoading_allCandidatesMustBeExplicitlyPresent
publishedViewIsUnmodifiableByCallers
```

---

## 6. Cross-system regression

`[TEST]` `./gradlew test --offline --rerun-tasks` → **BUILD SUCCESSFUL**
**1,400 tests, 0 failures, 0 errors, 0 skipped**

No existing test was broken by this programme's changes. The 24 new tests add coverage
exclusively for epoch-sliced integration and published-state contracts.
