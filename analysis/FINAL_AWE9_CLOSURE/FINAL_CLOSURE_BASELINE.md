# FINAL_CLOSURE_BASELINE.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`
Repository HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
Date: 2026-11-21

---

## 1. Current implementation status (verified against source)

| Component | Status | Source |
|---|---|---|
| `ProductionEpochScheduler` wired into `tickSubstrate` | **DONE** `[SRC]` | `TensionServerTick.java:338` |
| `scheduler.onBoundary` / `scheduler.runSlice` replaces synchronous integration | **DONE** `[SRC]` | `TensionServerTick.java:338-347` |
| `integrateAllSubstrateStates` retained as fallback | **DONE** `[SRC]` | `TensionServerTick.tickSubstrateSynchronous` |
| `DirtyIntegrationQueue` no longer authoritative | **DONE** `[SRC]` | Zero uses in candidate selection |
| `publishEpochSnapshotFromScheduler` (staged-only, O(N_staged)) | **DONE** `[SRC]` | `ChunkTensionData.java:363` |
| `InterpretationService` reads `getPublishedSubstrateView()` | **DONE** `[SRC]` | `InterpretationService.java:31` |
| `TickBudget.PUBLICATION` subsystem | **DONE** `[SRC]` | `TickBudget.java` |
| Backlog observability (`backlogDepth`, `oldestPendingAgeTicks`, etc.) | **DONE** `[SRC]` | `ProductionEpochScheduler` |
| **Bounded interpretation (PRE-07)** | **REMAINING** | O(N) loop still in `interpretWorld`; not sliced |

**Discrepancy found:** `AWE8_GATE_VERDICT.md` says `InterpretationService.interpretWorld:28` reads
`data.getSubstrateStatesView()`. Current source shows it reads `data.getPublishedSubstrateView()`
(line 31). This was fixed by the EPOCH_SLICED_INTEGRATION and PRODUCTION_EPOCH_SLICED_MIGRATION
programmes. The gate verdict is out of date on this point. The mutable-map read is gone.

**Remaining issue (PRE-07, partial):** `InterpretationService.interpretWorld` still iterates the
full `positions` list (O(N_loaded)) in a single call per epoch. The snapshot-copy allocation was
already eliminated. The iteration itself is not yet sliced across ticks.

---

## 2. Current test status

**1,400 tests, 0 failures, 0 errors, 0 skipped.**

Command: `./gradlew test` (last run this session before any changes).

---

## 3. Exact remaining mandatory gates

| Gate | Status | Note |
|---|---|---|
| PRE-07 interpretation bounded | **OPEN** | O(N) iteration not yet sliced |
| OD-01 MSPT threshold | **OPEN** | No owner-approved threshold exists; provisional criterion required |
| Sustained-load cadence test | **OPEN** | Divisor=1 tested only over 60 steps; need sustained run |
| `tickSubstrate` called only every 5 ticks (limits divisor>1) | **DESIGN NOTE** | With divisor=1 this is correct; scheduler ready for per-tick if needed |

---

## 4. Owner decisions

| Decision | Status |
|---|---|
| OD-01 MSPT threshold | Proposal only (`A6_OD01_THRESHOLD_PROPOSAL.md`). **Not approved.** |
| OD-02 epoch-sliced production switch | **Resolved** by EPOCH_SLICED_INTEGRATION + PRODUCTION_EPOCH_SLICED_MIGRATION programmes |
| OD-09 AWE-3 historical guard | Proposal not accepted. PRE-21 blocked. |
| OD-10 AWE-8 preservation anomaly | Investigated, not accepted. PRE-22 blocked. |

OD-09 and OD-10 block PRE-21 and PRE-22 respectively. They do not block the current programme's
mandatory gates — this programme will document them as known outstanding items.

---

## 5. Plan for this programme

1. Implement `BoundedInterpretationScheduler` — sliced, resumable, atomic publication.
2. Wire it into `TensionServerTick` alongside `ProductionEpochScheduler`.
3. Test: publication overlap, interrupted interpretation, stale-state reporting.
4. Run differential harness (17 scenarios, confirm zero divergence).
5. Run sustained-load performance at 4 scales.
6. Document OD-01 with provisional criterion.
7. Write all deliverables.
