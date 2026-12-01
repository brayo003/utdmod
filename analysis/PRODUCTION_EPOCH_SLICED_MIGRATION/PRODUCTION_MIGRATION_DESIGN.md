# PRODUCTION_MIGRATION_DESIGN.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

---

## 1. Design goals

1. Replace the synchronous O(N)-per-tick `integrateAllSubstrateStates` call with a bounded
   epoch-sliced scheduler that is equivalent in numerical output.
2. Eliminate the O(N) full-map copy in `publishEpochSnapshot`.
3. Eliminate the double O(N) copy in `InterpretationService`.
4. Record integration, publication, and interpretation costs in `TickBudget`.
5. Preserve exact numerical equivalence with the original full-scan reference.
6. Preserve all temporal and lifecycle contracts.

---

## 2. Production scheduler — `ProductionEpochScheduler`

### 2.1 Placement

A new class `src/main/java/com/utdmod/tension/ProductionEpochScheduler.java` is a
production copy of `EpochSlicedScheduler` (which remains in the reference harness unchanged).
It is not a re-implementation — it is the same design moved to `src/main` with:

- `TickBudget.record(SUBSTRATE_INTEGRATION, processed)` calls added.
- `TickBudget.recordDuration` for integration elapsed nanos.
- `SERVER_STOPPING` lifecycle cleanup.
- Dimension-scoped (one instance per `ServerWorld`, owned by `ChunkTensionData`).

### 2.2 Scheduler divisor (work budget)

Default `divisor = 1` — one full slice per tick, completing every epoch in the same tick
it was opened. This is equivalent to the original synchronous path and is the initial
production value. It can be changed via config to distribute work across multiple ticks.

The `divisor` determines `budget = ceil(N / divisor)` per slice. With `divisor = 1`,
`budget = N`, so a single `runSlice` call stages all N candidates and commits immediately.
Backlog depth stays at 0–1. This is the "safe default" that makes the migration transparent.

### 2.3 Integration into `tickSubstrate`

```
OLD (every 5 ticks):
  candidates = collectLoadedIntegrationCandidates
  integrateAllSubstrateStates(sw, candidates)        ← synchronous O(N)
  interpretations = InterpretationService.interpretWorld(sw, candidates)

NEW (every tick, acting every 5 ticks for boundary + slices every tick):
  if (tickCounter % 5 == 0):
    scheduler.onBoundary(stepIndex, tick)             ← captures candidates + inputs
  scheduler.runSlice(tick)                            ← processes budget candidates
  if scheduler committed this tick:
    interpretations = InterpretationService.interpretWorld(sw, scheduler.lastCommittedCandidates)
```

With `divisor = 1`, the slice always completes on the same tick as the boundary, preserving
the original 5-tick cadence exactly.

### 2.4 Scheduler lifecycle

- Created per `ChunkTensionData` instance (per `ServerWorld`).
- Exposed via `ChunkTensionData.getProductionScheduler()`.
- `abort()` called on `SERVER_STOPPING` to prevent partially staged epoch from persisting.
- After abort, `getPublishedSubstrateView()` still returns the last committed published state.

---

## 3. Bounded publication — `publishEpochSnapshot`

### 3.1 Problem

`publishEpochSnapshot` copies every substrate boundary entry on every commit — O(N)
allocation per integration step. For 1,024 regions (~10,000 chunks), this is ~10,000
`snapshotCopy()` calls every 5 ticks (20 TPS → 4,000 copies/second).

### 3.2 Solution

**Copy only the entries that actually changed during the epoch** (staged entries).

The `IntegrationEpoch` already knows which positions were staged (`epoch.stagedPositions()`).
Only staged positions changed their values. All other entries are unchanged from the previous
published snapshot.

New `publishEpochSnapshot` strategy:
1. Start from the previous `publishedSubstrateSnapshot` (if present).
2. For each staged position: replace the entry with a fresh `snapshotCopy()` from working state.
3. For skipped positions: retain the previous published entry (unchanged).
4. Publish the resulting map atomically.

This reduces publication cost from O(N_all) to O(N_staged) per commit.

For the initial production default (`divisor = 1`), all loaded candidates are staged in every
epoch, so the cost remains O(N_loaded) — but N_loaded ≤ N_all and unstaged dormant entries
are not re-copied. At `divisor > 1`, only the slice's staged positions are updated per tick.

### 3.3 Public API preservation

`getPublishedSubstrateView()` signature and semantics are unchanged. Readers still see a
coherent completed-epoch snapshot.

---

## 4. Bounded interpretation

### 4.1 Problem

`InterpretationService.interpretWorld`:
- Line 31–37: copies **all** published entries into `snapshot` — O(N_published) allocation.
- Line 44–76: interprets each position in `positions` — O(N_positions) CPU.

The first copy is unnecessary: the published entries are already immutable `snapshotCopy()`
objects. The second loop is the real work and cannot be eliminated, but it can be bounded.

### 4.2 Solution

**Eliminate the full-snapshot copy** (lines 31–37). Use `getPublishedSubstrateView()` directly
as the substrate map — it is already frozen and immutable. This reduces the per-call allocation
from O(N_published) to 0 extra copies.

The `snapshot` variable used by `computeSemantics` and `fromChunkNeighbors` can be the
published view directly, since it is already unmodifiable.

**Add `TickBudget.record(INTERPRETATION, positions_processed)`** to make interpretation cost
observable.

**Set `TickBudget.INTERPRETATION` to a finite cap** equal to the scheduler's candidate count
(or a configured maximum). With `divisor = 1`, this equals `N_loaded`.

The iteration over `positions` remains O(N_positions) per call. At `divisor = 1`, this is
unchanged from the original. For future `divisor > 1` slicing, interpretation would also
need to be driven by a cursor — but that is a follow-on change. This programme removes the
unnecessary allocation and adds budget observability.

---

## 5. `TickBudget` changes

Add `PUBLICATION` subsystem for measuring `publishEpochSnapshot` cost.

Set finite caps:
- `SUBSTRATE_INTEGRATION`: `N_candidates` per epoch (reported, not enforced — enforcement would
  skip candidates, changing numerical output). Cap = configuration maximum for observability.
- `INTERPRETATION`: same as integration candidate count.
- `PUBLICATION`: `N_staged` per publish (new subsystem).

---

## 6. `DirtyIntegrationQueue` disposition

The `DirtyIntegrationQueue` is a `SubstrateMutationBoundary.Observer` that accumulates dirty
positions on every mutation. It was originally designed as a candidate-selection mechanism.

**Findings:**
- It is registered at `ChunkTensionData.java:116` and accumulates silently.
- Zero callers consume its dirty set for integration candidate selection in production.
- The epoch-sliced scheduler uses `collectLoadedIntegrationCandidates` (all loaded substrate
  keys), not the dirty set.

**Disposition:**
- Leave the queue registered. It accurately tracks which positions changed in an epoch.
- Do NOT remove it: it may be useful for future incremental publication or change detection.
- Do NOT use it as the integration candidate list (prior divergence evidence proves this is wrong).
- Document this explicitly in source comment.

---

## 7. Differential validation additions

The existing 17 scenarios (from `EPOCH_SLICED_INTEGRATION`) remain the numerical baseline.
Add:

1. `production_cadence` — multiple epochs, `divisor = 1`, confirms synchronous-equivalent.
2. `production_sliced_4` — `divisor = 4` over 60 steps, confirms keep-up correctness.
3. `external_mutation_during_epoch` — impulse added between `onBoundary` and `runSlice`.
4. `chunk_load_during_epoch` — chunk becomes loaded after `onBoundary`.
5. `chunk_unload_during_epoch` — chunk becomes unloaded before its slice processes it.
6. `restart_during_epoch` — abort triggered mid-epoch, verify last published state unchanged.
7. `publication_incremental` — verify only staged positions are updated in published view.
8. `interpretation_no_copy` — verify interpretation output identical before/after copy elimination.
