# CURRENT_STATE_RECONCILIATION.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`
Repository HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
Date: 2026-11-21

Tags: `[SRC]` verified in current production source · `[TEST]` verified by automated test ·
`[MEASURED]` established by executed measurement · `[INFER]` architectural inference ·
`[PENDING]` work remaining in this programme

---

## 1. What the previous programmes completed

### EPOCH_SLICED_INTEGRATION (prior programme)

`[SRC]` `[TEST]` Confirmed in source and tests:

- `IntegrationEpoch` — freeze/stage/commit/abort with deterministic cursor, frozen snapshot,
  bounded slicing, atomic commit. Fully tested (existing `IntegrationEpochTest`).
- `ChunkTensionData.publishEpochSnapshot()` — called at line 781 after every successful
  `integrateAllSubstrateStates` commit. Copies every substrate boundary entry as frozen
  `snapshotCopy()` into an unmodifiable map; replaces `publishedSubstrateSnapshot` atomically.
- `ChunkTensionData.getPublishedSubstrateView()` — returns `publishedSubstrateSnapshot`
  or falls back to working state if null (startup path).
- `InterpretationService.interpretWorld()` — reads `data.getPublishedSubstrateView()` at
  line 30. Does NOT call `getSubstrateStatesView()`.
- `EpochSlicedScheduler` — validated headless reference implementation in
  `simulation_lab/reference/java/com/utdmod/reference/epoch/`.
- Differential result: `SLICED_FULL` and `SLICED_4` → maxAbs = 0.000000000 across 17 scenarios.
- 24 production-contract tests in `EpochSlicedProductionContractTest`.
- Full regression at programme close: **1,400 tests, 0 failures**.

### FINAL_PRE_LIVE_CLOSURE (prior programme)

`[SRC]` `[TEST]` Also confirmed still in place:

- `TickBudget` / `TickBudgetDiagnostics` — wired at tick start/end. Subsystems:
  `SUBSTRATE_INTEGRATION` (UNBOUNDED), `GLOBAL_METRICS` (UNBOUNDED), `REGION_DISCOVERY` (20480),
  `REGION_DIAGNOSTICS` (512), `INTERPRETATION` (UNBOUNDED), `WRAITH_SPAWNING`, `SERPENT_SPAWNING`.
- Resumable `WraithCandidateRebuild` (256 positions/tick) and `RegionDiagnosticsManager`
  resumable refresh (512 entries/tick).
- Resumable `RegionDiscoveryJob` wired into `RegionManager.refresh`.
- `SubstrateRetentionManager` infrastructure (implemented but not wired into tick loop).

---

## 2. Current production execution path (`tickSubstrate`)

`[SRC]` `TensionServerTick.tickSubstrate` (every 5 ticks):

```
1. collectLoadedIntegrationCandidates (full substrate-state key scan)
2. integrateAllSubstrateStates (synchronous: freeze → stageRemaining → commit → publishEpochSnapshot)
3. InterpretationService.interpretWorld (full published-snapshot copy + full-candidate interpretation)
4. RegionalWeatherCoordinator.applyWorldWeather
5. WorldPresentationState.update
6. FieldActuatorRegistry.actuateAll (per loaded candidate)
7. updateChunkStateFromMetric (per loaded candidate)
8. tickContaminationMemory (per loaded candidate)
```

**Critical observation:** Steps 2 and 3 both perform O(N) traversals of all retained substrate
states in a single tick, where N = loaded substrate chunks. For large N, this is unbounded
per-tick work.

---

## 3. What is implemented but NOT connected to production

| Component | Location | Status |
|---|---|---|
| `EpochSlicedScheduler` | `simulation_lab/reference/epoch/` | Headless harness only — not in `src/main` |
| `SubstrateRetentionManager` | `src/main/java/com/utdmod/tension/` | Infrastructure, not in tick loop |
| `TickBudget.SUBSTRATE_INTEGRATION` cap | `TickBudget.java:71` | Set to `UNBOUNDED` — no enforcement |
| `TickBudget.INTERPRETATION` cap | `TickBudget.java:75` | Set to `UNBOUNDED` — no enforcement |

---

## 4. What remains incomplete — exact scope for this programme

### 4.1 Production integration path — not yet sliced `[PENDING]`

`integrateAllSubstrateStates` still processes all candidates synchronously in one call.
`EpochSlicedScheduler` must be moved to `src/main` and wired into `tickSubstrate` to replace
the synchronous call.

**Files to modify:**
- `src/main/java/com/utdmod/core/TensionServerTick.java` (wire scheduler, drive slices)
- `src/main/java/com/utdmod/tension/ChunkTensionData.java` (expose scheduler lifecycle hooks)
- New: `src/main/java/com/utdmod/tension/ProductionEpochScheduler.java` (production copy of scheduler)

### 4.2 `DirtyIntegrationQueue` still registered as boundary observer `[PENDING]`

`[SRC]` `ChunkTensionData.java:115-116`: `dirtyIntegrationQueue` is instantiated and registered
with `substrateBoundary`. It accumulates dirty positions on every mutation but its dirty set
is never consumed as the integration candidate list in production.

The queue itself is harmless as-is (candidate collection still uses `collectLoadedIntegrationCandidates`),
but its observability role and uses must be audited before the scheduler is wired.

**Uses of `getDirtyIntegrationQueue()`:** checked — zero external callers in `src/main` other
than `ChunkTensionData.java:244` declaration. The queue is an observer only.

### 4.3 `publishEpochSnapshot` copies every substrate state on every integration step `[PENDING]`

`[SRC]` `ChunkTensionData.java:339-347`: iterates all of `substrateBoundary.readOnlyView()` and
calls `snapshotCopy()` on every entry. For N loaded substrate chunks, this is O(N) allocation
every 5 ticks. At 1,024 regions (~10,000 chunks) this is a significant GC pressure source.

Must be bounded or replaced. See §5 (bounded publication).

### 4.4 `InterpretationService` still copies full published snapshot `[PENDING]`

`[SRC]` `InterpretationService.java:30-39`: calls `published.entrySet()` and `snapshotCopy()`
on every published entry, then iterates all `positions`. Both loops are O(N).

Must be bounded. See §6 (bounded interpretation).

### 4.5 `TickBudget.SUBSTRATE_INTEGRATION` and `INTERPRETATION` caps are UNBOUNDED `[PENDING]`

Both subsystems have `UNBOUNDED` caps because "bounded by Workstream B / C / OD-02". This
programme closes those workstreams, so finite caps must be computed and set.

### 4.6 `InterpretationService` performs a double snapshot-copy `[PENDING]`

Lines 31-37: copies every published entry into `snapshot`, then line 36 also copies entries
from `positions` that weren't in the published map. The double-copy is unnecessary — the
published entries are already immutable frozen copies.

---

## 5. Owner decisions

| Decision | Status | Note |
|---|---|---|
| OD-01 MSPT threshold | Proposal only, not approved | AWE-9 gate requires this |
| OD-02 dirty/epoch production switch | **Resolved** — epoch design validated, published state wired | This programme wires the production path |
| OD-09 AWE-3 guard | Proposal, not accepted | Unchanged |
| OD-10 AWE-8 anomaly | Investigated, not accepted | Unchanged |

---

## 6. Remaining scope — programme task map

| Task | Description |
|---|---|
| T1 | Move `EpochSlicedScheduler` to `src/main`, create `ProductionEpochScheduler` |
| T2 | Wire `ProductionEpochScheduler` into `tickSubstrate`, retire synchronous `integrateAllSubstrateStates` as the normal path |
| T3 | Bound `publishEpochSnapshot` — eliminate unnecessary full-map copy |
| T4 | Bound `InterpretationService` — eliminate double snapshot copy, add budget recording |
| T5 | Set finite `TickBudget` caps for `SUBSTRATE_INTEGRATION` and `INTERPRETATION` |
| T6 | Add `PUBLICATION` subsystem to `TickBudget` |
| T7 | Re-run differential harness with added production-migration scenarios |
| T8 | Performance campaign at 16/64/256/1024 regions |
| T9 | Full regression |
| T10 | Deliverable documents and manifest |

---

## 7. What this programme must NOT do

- Change substrate equations, coefficients, ecological rules, or actuator logic.
- Reinvent `IntegrationEpoch` (already validated).
- Discard the original `integrateAllSubstrateStates` path before equivalence is confirmed.
- Launch Minecraft. B-27 remains unauthorized.
- Overwrite or regenerate historical manifests.
