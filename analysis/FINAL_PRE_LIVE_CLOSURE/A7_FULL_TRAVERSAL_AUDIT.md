# A7 — Full-State Traversal Audit (Inventory)

Tag legend: `[SRC]` `[TEST]` `[MEASURED]` `[INFER]` `[BLOCKED]` `[RUNTIME-UNVERIFIED]`.

Method: production `src/main/java` searched for full-map / full-set iterations, `values()` traversals,
`positionSnapshot()` calls, repeated loaded-chunk scans, unbounded queue drains and per-tick work
proportional to total retained state. Every recurring path is listed; none is declared "fixed" merely
because it runs less frequently. Bound ledger for the whole repository is in
`A7_BOUNDED_EXECUTION_REPORT.md`.

## Inventory

| # | Source location | Frequency | Input cardinality | Worst-case work | Current bound | Proposed replacement | Semantic risk | Verification test |
|---|-----------------|-----------|-------------------|-----------------|---------------|----------------------|----------------|-------------------|
| 1 | `InterpretationService.interpretWorld` `:28` | every 5 ticks | all retained states (deep snapshot copy) | O(N) states + O(positions) | **none** (TickBudget ceiling `UNBOUNDED`) | consume published epoch from B/C instead of re-reading working state | would change what interpretation observes → must go via C contract | `InterpretationEngineTest` (self-consistency only) — boundedness **NOT YET** asserted |
| 2 | `RegionDiagnosticsManager.refresh` `:143` (`RefreshJob`) | 200-tick cadence, resumable | all retained states | O(N) reference copy once + O(budget)/tick | **BOUNDED** 512 entries/tick | incremental per-region aggregate (deferred: satellite/storm records outside mutation boundary) | snapshot freshness — published snapshot kept until atomic completion | `RegionDiagnosticsBoundedWorkTest` |
| 3 | `TensionServerTick.WraithCandidateRebuild.step` `:603` | 400-tick cadence, resumable | all retained states | O(N) reference copy once + O(budget)/tick | **BOUNDED** 256 positions/tick | none (already bounded) | eligibility/ordering preserved (deterministic sort on finish) | `WraithSpawnBoundingTest` |
| 4 | `RegionManager.captureDiscoverySnapshot` `:483` | on job start (≈ every 20 ticks) | all retained states | O(N) state capture once per build | job-staged (once per build, not per tick) | capture incrementally from the dirty set (B) | region identity/merge semantics — must not change | `RegionDiscoveryBoundedWorkTest`, `RegionBoundedDiscoveryEvidence` |
| 5 | `TensionServerTick.collectLoadedIntegrationCandidates` `:300` | every 5 ticks | all retained states | O(N) scan + load filter | **none** — the A7 "per-tick work ∝ retained count" pattern | dirty-candidate queue (Workstream B) | integration/trajectory change → differential + OD-02 approval | `DirtyQueueDivergenceHarness` → `[BLOCKED]` OD-02 |
| 6 | `TensionManager.triggerWraithEvent` `:222`, `triggerSerpentEvent` `:254` | rare (spawn event) | all retained states | O(N) | none | event-frequency only | spawn target selection → must preserve distribution | `SpawnProbabilityTest` |
| 7 | `ChunkTensionData.pruneInactive` `:877` | ~every 5 min | all retained states | O(N) | cadence only | A5 lifecycle pass (bounded) when approved | deleting history → A5 archive guarantees | none bounded (A5 engine tested; not wired) |
| 8 | `TensionServerTick.countWraiths` `:574` | 20-tick cadence | all entities in world (not substrate) | O(E) | cadence only | cached counter | population cap semantics | `WraithSpawnBoundingTest` |
| 9 | `ResearchObserver.tick` / `ExperimentTelemetry.tick` | 1 tick | active positions | O(active) | none | n/a (research/telemetry only) | none (observational) | existing research tests |
| 10 | `RegionEcologyManager` region step | 4-tick cadence | 1 region, `CHUNKS_PER_REGION = 2` | O(1) region | **BOUNDED** (A4 cursor) | none | selection contract preserved | `RegionEcologyManagerTest` |

## Addressed by this programme

- **#2** Region diagnostics — resumable bounded scan (A7.3). `[SRC]` `[TEST]`
- **#3** Wraith candidate rebuild — incremental bounded rebuild (A7.1). `[SRC]` `[TEST]`
- **#4** Region discovery — resumable bounded job (Workstream D, pre-existing). `[SRC]` `[TEST]`

## Not addressed (blocked / deferred)

- **#1** Interpretation (`A7.2`) — **`[BLOCKED]`**: the spec requires it be coordinated with Workstream B
  and the completed-epoch contract (Workstream C); a second dirty queue that conflicts with the
  integration queue is forbidden. Deferred to B/C, which are themselves blocked on OD-02.
- **#5** Integration candidate collection — **`[BLOCKED]`**: this *is* Workstream B; the production
  switch cannot happen without OD-02 approval.
- **#6/#7/#8/#9** — documented residual paths; not "declared fixed". #7's replacement (A5 lifecycle) is
  implemented but not wired pending the A5/OD-01 cardinality decision.

## Residual references (honest)

The bounded paths #2/#3/#4 each still perform **one O(N) reference copy per cycle** (freezing the
position list) before the budgeted per-entry walk. This is *not* the same as the former unbounded
scan: it is a single reference copy with no per-entry simulation work, once per cycle rather than
every tick. It is recorded as a residual in the source javadoc ("Known residual") and here, and is not
claimed as eliminated. `[SRC]`

## No force-loading

`[SRC]` No production traversal force-loads a chunk; every path is guarded by
`ServerWorld.isChunkLoaded(...)` / `ChunkTensionData.isLoaded(...)`.
