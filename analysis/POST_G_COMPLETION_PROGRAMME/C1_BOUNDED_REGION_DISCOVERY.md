# C1 — Resumable Region-Discovery Production Wiring

**Workstream:** C (Bounded-work remediation), C1
**Specification:** `check.txt` §6 C1 and §2 OD-04 ("Region state remains the previous published
snapshot until an atomic commit")
**Date:** 2026-11-21
**Execution mode:** Headless engineering only. No Minecraft launch. Git read-only.

---

## 1. Problem

`RegionManager.refresh()` previously called `RegionDiscoveryJob.runToCompletion()`, which walks the
whole loaded-chunk graph synchronously in a single server tick. For a large connected region this is
unbounded tick-time work: the audit recorded a single synchronous walk over up to 4096 nodes / 16384
edges per call.

## 2. Change

`[SRC]` `RegionManager.java`:

- `refresh(server, tick)` now persists the in-flight job in `activeJob` between ticks and advances it
  by an explicit budget per call:

  ```java
  RegionDiscoveryJob job = activeJob;
  if (job == null) {
      RegionDiscoverySnapshot snapshot = captureDiscoverySnapshot(server, tick);
      job = beginRegionBuild(snapshot);
  }
  job.step(discoveryNodeBudget, discoveryEdgeBudget);
  if (!job.isComplete()) {
      return; // retain the previous published snapshot (OD-04), resume next refresh tick
  }
  RegionDiscoveryJob.Commit committed = job.commit();
  applyCommittedRegions(server, tick, committed);
  ```

- Per-refresh bound: `DEFAULT_DISCOVERY_NODE_BUDGET = 4096`,
  `DEFAULT_DISCOVERY_EDGE_BUDGET = 16384`. Work per refresh is therefore
  **O(nodeBudget + edgeBudget)**, never O(N).
- `beginRegionBuild` / `endRegionBuild` manage the single in-flight job; a fresh job only starts when
  none is pending, so repeated refresh requests resume rather than restart.
- Publication stays atomic: `commit() -> applyCommittedRegions()` runs in the same call as the final
  slice, so lifecycle events fire exactly once and in the same order as the old synchronous builder.
- `abortPendingRegionBuild()` discards an in-flight `OPEN` job (no-op if none/committed). Wired into
  `ServerLifecycleEvents.SERVER_STOPPING` in `[SRC]` `UTDMod.java` line 123.

OD-04 is respected exactly: until the job commits, `getRegionForChunk(...)` / `getRegions()` keep
returning the last atomically published snapshot; a partially constructed graph is never exposed.

## 3. Verification

### 3.1 Unit tests — `[TEST]`

`src/test/java/com/utdmod/core/RegionDiscoveryBoundedWorkTest.java` (8 tests), covering the spec's
required cases:

| Spec requirement | Test |
|------------------|------|
| Bounded advancement, not run-to-completion | `refreshAdvancesBoundedStepsRatherThanRunningToCompletion` |
| Resume the in-flight job | `refreshResumesThePendingJobInsteadOfStartingANewOne` |
| World unload / server shutdown | `abortIsWiredIntoServerShutdown` |
| Real, positive budget | `defaultBudgetIsPositiveAndFinite`, `budgetSeamClampsToPositiveAndResets` |
| Large graph / multi-tick completion / budget exhaustion / deterministic output | `graphLargerThanTheBudgetCompletesAcrossMultipleSlicesAndMatchesSingleShot` (70×70 = 4900 chunks) |
| Atomic publication / no partial graph exposed (OD-04) | `pendingBuildKeepsPreviousPublishedSnapshotVisible` |
| Job invalidation | `abortPendingRegionBuildDiscardsAnInFlightJob`, `abortIsANoOpWhenNoJobIsPending` |

Region split / merge and event ordering are exercised by the pre-existing region lifecycle tests
(unchanged); the C1 slice does not alter component-matching order.

### 3.2 End-to-end reference harness — `[TEST]`

`simulation_lab/reference/java/com/utdmod/reference/region/RegionBoundedDiscoveryEvidence.java`, run
headlessly via `./gradlew runRegionBoundedDiscovery`. It drives the **production**
`RegionManager.refresh` through the constructor-bypassed `RegionProductionOracle` (no server or
client started) over a single 48×48 = 2304-chunk connected component with a deliberately tiny
budget (nodes=50, edges=200).

Result (`analysis/POST_G_COMPLETION_PROGRAMME/data/region_bounded_discovery.csv`):

- `[TEST]` A first refresh with the small budget leaves the build **pending** and publishes
  **nothing** (`pending=true, published_regions=0`).
- `[TEST]` The build requires **47 refresh calls** to complete (proving genuine multi-tick
  resumability, not a single-shot walk).
- `[TEST]` The final published result is **field-level equivalent** to an unbounded single-shot
  refresh of the same frozen inputs: 1 region, 2304 chunks, identical membership, mean/max tension
  and state. Determinism is preserved.
- Harness prints `BOUNDED-DISCOVERY: PASS`.

## 4. Disposition

- `[SRC]` Production behaviour of region *content* is unchanged; only the *timing* of publication
  changed (it may now span multiple refresh ticks). This is the intended OD-04 behaviour.
- `[TEST]` The budget was **not** increased to force any test to pass; the multi-slice test uses the
  existing production budget and the harness uses an artificially small one.
- `[RUNTIME-UNVERIFIED]` No live in-game measurement of MSPT was performed (live validation is
  prohibited in this programme); C1 establishes bounded per-call work and textual determinism only.

## 5. Evidence tags

- `[SRC]` `RegionManager.refresh`, `abortPendingRegionBuild`, budget constants, `UTDMod` shutdown hook.
- `[TEST]` 8 unit tests + `runRegionBoundedDiscovery` CSV.
- `[INFER]` per-refresh O(budget) complexity argument.
- `[RUNTIME-UNVERIFIED]` live tick-time effect.
