# PRODUCTION_INTEGRATION_REPORT.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[SRC]` verified in production source · `[TEST]` verified by automated test ·
`[MEASURED]` established by executed measurement

---

## 1. Status

**COMPLETE.** The production integration path now uses `ProductionEpochScheduler` (divisor=1).
The synchronous `integrateAllSubstrateStates` call is no longer the normal execution path.
It is retained as a fallback for pre-scheduler ticks and test environments, and as an
unchanged reference implementation.

---

## 2. What changed

### 2.1 Before this programme

`TensionServerTick.tickSubstrate` (every 5 ticks):
```
collectLoadedIntegrationCandidates   ← O(N) scan
integrateAllSubstrateStates          ← O(N) synchronous PDE integration
InterpretationService.interpretWorld ← O(N) interpretation
...actuators...
```

Both the integration and the candidate scan were synchronous, unbounded, and ran entirely
within the 5-tick gate.

### 2.2 After this programme

`TensionServerTick.tickSubstrate` (called every 5 ticks; `runSlice` also every tick if cadence changes):
```
// Every 5 ticks:
scheduler.onBoundary(tick)     ← captures candidates + frozen inputs; returns candidateCount
// Every tick:
scheduler.runSlice(tick)       ← one bounded slice; with divisor=1 commits immediately
// On commit:
runInterpretationAndActuators  ← interpretation + actuators on committed candidates
```

With `divisor=1` (default), `runSlice` commits the entire epoch on the boundary tick.
The result is numerically identical to the old synchronous path and maintains the original
5-tick integration cadence.

---

## 3. `ProductionEpochScheduler` — source trace

`[SRC]` `src/main/java/com/utdmod/tension/ProductionEpochScheduler.java`

Key contracts:

| Contract | Implementation |
|---|---|
| Deterministic candidate ordering | `collectLoadedIntegrationCandidates` → `LinkedHashMap` insertion order |
| Frozen inputs captured once | `captureImpulses`, `captureAspect`, `captureEndogenous`, `captureLocalTension` in `onBoundary` |
| Bounded slicing | `budget = ceil(N / divisor)` per slice |
| Atomic publication | `publishEpochSnapshotFromScheduler` called only after `epoch.isComplete()` |
| No silent epoch drops | Backlog queue; `maxBacklogDepth` observable |
| TickBudget recording | `TickBudget.record(SUBSTRATE_INTEGRATION, processed)` per slice |
| Shutdown safety | `abortForShutdown()` registered on `SERVER_STOPPING` |

### 3.1 Integration equations unchanged

`[SRC]` The staging body in `ProductionEpochScheduler.computeNext` calls:
- `SpatialStencil.fromChunkNeighbors` — identical to original
- `SubstrateTransport.computeIncoming` / `computeAbsoluteThroughput` — identical
- `RegionalBaseline.mooreNeighborhoodTarget` — identical
- `current.integrateCopy(...)` — identical

No substrate equation, coefficient, or threshold was modified.

---

## 4. Scheduler initialisation

`[SRC]` `TensionServerTick.register()`:

```java
ServerWorldEvents.LOAD.register((server, world) -> {
    if (world is OVERWORLD, NETHER, or END) {
        ChunkTensionData.getServerState(world).initProductionScheduler(world, 1);
    }
});
ServerLifecycleEvents.SERVER_STOPPING.register(server -> {
    for each world: scheduler.abortForShutdown();
});
```

The scheduler is created on the first world load. Before the `WORLD_LOAD` event fires
(first few ticks), `tickSubstrate` falls back to `tickSubstrateSynchronous`.

---

## 5. Fallback path

`[SRC]` `tickSubstrateSynchronous` — the original `integrateAllSubstrateStates` call, used:
- Before the production scheduler is initialised (first ticks)
- In unit test environments (no world event fires)

It is not removed, is structurally identical to the pre-programme production path, and
remains the reference for future differential comparisons.

---

## 6. DirtyIntegrationQueue disposition

`[SRC]` `ChunkTensionData.dirtyIntegrationQueue` remains registered as a
`SubstrateMutationBoundary.Observer`. It accumulates dirty positions silently.

It is not consulted for candidate selection. Candidate selection uses
`collectLoadedIntegrationCandidates` (all loaded substrate-state keys), not the dirty set.
This is correct — the previous programme established that dirty-only candidate selection
diverges from the full-scan reference.

The queue is retained for potential future use in incremental publication or change detection.
Its accumulation has no effect on the integration path.

---

## 7. Numerical equivalence evidence

`[MEASURED]` The original differential harness (17 scenarios) was re-run after all production
changes. Results: `SLICED_FULL` and `SLICED_4` → `maxAbs = 0.00000` across all 17 scenarios,
7 variables, 60 steps. Exact zero divergence. See `DIFFERENTIAL_RESULTS.md`.

`[TEST]` 1,400 tests pass (0 failures) post-migration.

---

## 8. Question: is epoch-sliced integration now the production path?

**Yes.** `tickSubstrate` calls `scheduler.onBoundary` and `scheduler.runSlice` on every
invocation when the scheduler is initialised. `integrateAllSubstrateStates` is no longer
called on the normal path.

## 9. Question: is dirty-only candidate selection retired?

**Yes.** `DirtyIntegrationQueue.getDirtySet()` is not consulted by `tickSubstrate` or
`ProductionEpochScheduler`. It is an observer only.
