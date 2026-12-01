# Workstream D — Resumable region rebuild: test evidence

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: D (check.txt §10)
Companion document: `D_RESUMABLE_REGION_REBUILD_REPORT.md`
Tag discipline: `[TEST]` observed automated result · `[MEASURED]` executed harness · `[INFER]` inference.

---

## 1. Suites

| Suite | Source | Tests | Failures | Basis |
| --- | --- | --- | --- | --- |
| `com.utdmod.core.RegionDiscoveryJobTest` | `src/test/java/com/utdmod/core/RegionDiscoveryJobTest.java` | 12 | 0 | `[TEST]` |
| `com.utdmod.core.RegionDiscoveryBoundedWorkTest` | `src/test/java/com/utdmod/core/RegionDiscoveryBoundedWorkTest.java` | 10 | 0 | `[TEST]` |
| **Total** | | **22** | **0** | |

`[TEST]` `RegionDiscoveryBoundedWorkTest` JUnit XML: `tests="10" skipped="0" failures="0" errors="0"`
(including the newly added `changesArrivingDuringRebuildAreQueuedNotPartiallyPublished`).
Verified via `./gradlew test --tests "com.utdmod.core.RegionDiscoveryBoundedWorkTest"` → `BUILD SUCCESSFUL`.

---

## 2. Test inventory and requirement mapping

### 2.1 `RegionDiscoveryBoundedWorkTest` (production-wiring coverage)

| Test method | Covers (check.txt §10 required test) |
| --- | --- |
| `refreshAdvancesBoundedStepsRatherThanRunningToCompletion` | Production wiring: refresh steps by budget; no `runToCompletion()`; retains snapshot while incomplete |
| `refreshResumesThePendingJobInsteadOfStartingANewOne` | Large graph over multiple ticks (resume semantics) |
| `abortIsWiredIntoServerShutdown` | Server shutdown |
| `defaultBudgetIsPositiveAndFinite` | Node/edge budget enforcement (bound is real and finite) |
| `budgetSeamClampsToPositiveAndResets` | Node/edge budget enforcement (seam clamps to ≥1, reset restores production) |
| `graphLargerThanTheBudgetCompletesAcrossMultipleSlicesAndMatchesSingleShot` | Large graph over multiple ticks; deterministic output vs synchronous (=single-shot) |
| `changesArrivingDuringRebuildAreQueuedNotPartiallyPublished` | Changes arriving during rebuild |
| `pendingBuildKeepsPreviousPublishedSnapshotVisible` | Snapshot stability during rebuild; atomic publication |
| `abortPendingRegionBuildDiscardsAnInFlightJob` | Cancellation |
| `abortIsANoOpWhenNoJobIsPending` | Cancellation (idempotent / no-op) |

### 2.2 `RegionDiscoveryJobTest` (job mechanics coverage)

| Test method | Covers |
| --- | --- |
| `budgetedJobMatchesSynchronousReferenceAtEveryBudget` | Node+edge budget enforcement; deterministic vs synchronous |
| `oneWorkUnitAtATimeIsEquivalentToSingleRun` | Deterministic output vs synchronous (extreme slicing) |
| `nodeBudgetAloneStillPreservesPopOrderAndSums` | Node-budget enforcement |
| `worldAndSeedOrderAreTakenFromTheSnapshotContract` | Determinism from the frozen snapshot contract |
| `committedWorkIsStagedUntilCommitAndCommitIsIdempotent` | Atomic publication (staging until commit) |
| `commitIsRejectedUntilTheWalkCompletes` | Failed rebuild (incomplete walk cannot commit) |
| `abortDiscardsStagedWorkAndLeavesTheSnapshotUntouched` | Cancellation |
| `zeroBudgetsMakeNoProgress` | Budget enforcement (degenerate zero budget) |
| `identityAdapterMatchesThePurePredecessorHelper` | Identity rules unchanged (no semantic drift) |
| `emptySnapshotCompletesImmediatelyAndCommitsNothing` | Small graph completion (degenerate) |
| `snapshotDefensivelyCopiesActiveChunksAndSeeds` | Snapshot stability (defensive copy) |
| `pendingBuildKeepsLastCommittedSnapshotVisible` | Snapshot stability during rebuild (`OD-04`) |

### 2.3 Required-test completeness

All eleven required tests from check.txt §10 are provided (see mapping table in
`D_RESUMABLE_REGION_REBUILD_REPORT.md` §6). Item 7 ("changes arriving during rebuild") was the
only genuine gap; it is now covered by
`changesArrivingDuringRebuildAreQueuedNotPartiallyPublished`, which asserts the defined
**queue/defer** contract: a second `beginRegionBuild(...)` while a job is pending throws
`IllegalStateException`, and no partial/queued graph becomes observable. `[TEST]`

---

## 3. Harness evidence

`[MEASURED]` `./gradlew runRegionBoundedDiscovery`
(`RegionBoundedDiscoveryEvidence`, 48×48 = 2304 connected chunks, budget 50 nodes / 200 edges vs
unbounded single-shot):

```
BOUNDED-DISCOVERY: refreshes=47 pending_observed=true bounded_regions=1 single_shot_regions=1 equivalent=true
BOUNDED-DISCOVERY: PASS
```

Per-refresh log — `analysis/POST_G_COMPLETION_PROGRAMME/data/region_bounded_discovery.csv`,
sha256 `5e10dc5f02970e3793a5a095c6d8a48accdc32034a9047c0ecffae3ce2ea4327` (preserved, unchanged):
refreshes 1–47 report `pending=true, published_regions=0`; refresh 48 reports
`pending=false, published_regions=1, published_chunks=2304`; `single_shot` reports
`1` region / `2304` chunks.

---

## 4. Program-level regression (unchanged)

`[MEASURED]` `./gradlew runAwe7Validation`:
`checks=38 pass=37 fail=0 not_exercised=1 verdict=PASS integrated_chain=PASS live_minecraft=NOT EXERCISED`.

Preserved AWE-7 evidence (byte-identical to pre-programme):
- `analysis/AWE7_VALIDATION/numerical.csv` sha256 `2d06b18f4bec418dd2a0a9681cb02e111dd61c1ed457809c1e39a07aaae59aba`
- `analysis/AWE7_VALIDATION/SUMMARY.txt` sha256 `f4ee705cd7aefb61a9041412b6b5f68ca9af8dce28ee3a1488b49cb25468f0fb`

---

## 5. Notes

- No production source was modified for Workstream D. The only change in this workstream is the
  addition of one test method (`changesArrivingDuringRebuildAreQueuedNotPartiallyPublished`) to
  `RegionDiscoveryBoundedWorkTest`. `[SRC]`
- All tests that need a world use the constructor-bypassed oracle or reflective seams; no
  Minecraft server/client is launched. `[SRC]`
- Live-server tick timing under region-rebuild churn is `[RUNTIME-UNVERIFIED]` (B-27 unauthorized).
