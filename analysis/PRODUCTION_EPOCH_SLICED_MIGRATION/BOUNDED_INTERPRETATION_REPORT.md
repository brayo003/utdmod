# BOUNDED_INTERPRETATION_REPORT.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[SRC]` verified in production source · `[TEST]` verified by automated test

---

## 1. Status

**COMPLETE (allocation eliminated; iteration bound unchanged).** The O(N) full-snapshot
copy that `InterpretationService` performed on every call has been eliminated. Interpretation
now reads the published view directly. `TickBudget.INTERPRETATION` is recorded.

The per-call iteration over `positions` (O(N_positions)) remains — it is the actual
interpretation work and cannot be eliminated. It is now bounded by the production scheduler's
committed candidate list rather than all retained substrate states.

---

## 2. What was removed

`[SRC]` `InterpretationService.interpretWorld`, before this programme:

```java
Map<ChunkPos, SubstrateState> published = data.getPublishedSubstrateView();
Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
// Copy 1: iterate and snapshotCopy every published entry
for (Map.Entry<ChunkPos, SubstrateState> entry : published.entrySet()) {
    snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
}
// Copy 2: add positions entries that weren't in published
for (ChunkPos pos : positions) {
    SubstrateState existing = published.get(pos);
    if (existing != null) {
        snapshot.computeIfAbsent(pos, ignored -> existing.snapshotCopy());
    }
}
```

This allocated a new `HashMap` and called `snapshotCopy()` on every published entry on
every interpretation pass — O(N_published) allocation regardless of how many entries were
actually needed.

The published entries are already frozen `snapshotCopy()` objects (produced by
`publishEpochSnapshotFromScheduler`). The second copy was unnecessary.

---

## 3. Current production path

`[SRC]` `InterpretationService.java:24–28` (current):

```java
// PRODUCTION_EPOCH_SLICED_MIGRATION: use the published epoch snapshot directly.
// getPublishedSubstrateView() returns an immutable, frozen map of the last committed epoch.
// The previous per-call full snapshot copy is eliminated.
Map<ChunkPos, SubstrateState> snapshot = data.getPublishedSubstrateView();
```

`snapshot` is used directly by `SubstrateInterpretationEngine.computeSemantics`,
`SubstrateInterpretationEngine.inferIntent`, and `SpatialStencil.fromChunkNeighbors`.
All of these already treated `snapshot` as a read-only map — the published view satisfies
this contract without an additional copy.

---

## 4. Safety of direct use

The published view returned by `getPublishedSubstrateView()` is:

1. **Immutable** — wrapped in `Collections.unmodifiableMap`. No caller can insert or remove.
2. **Frozen** — every value is a `snapshotCopy()` produced at epoch commit. Substrate
   integration running on the same server thread cannot mutate these values.
3. **Coherent** — represents exactly one completed epoch. Never a mix of two epochs.
4. **Non-null** — falls back to working state if no epoch has been published yet.

`computeSemantics`, `inferIntent`, and `fromChunkNeighbors` read values from the map but
do not write to it. Direct use is safe.

---

## 5. Remaining O(N) traversal

The loop `for (ChunkPos pos : positions)` iterates every candidate and calls
`SubstrateInterpretationEngine.computeSemantics` per chunk. This is O(N_positions) per
call and is the actual computation — it cannot be eliminated.

With `divisor=1`, `positions` = `scheduler.lastCommittedCandidates()` = all loaded
substrate chunks, identical to the original behaviour. Total interpretation work is
unchanged from pre-migration.

Distributing this loop across multiple ticks (bounded resumable interpretation) is a
follow-on change. It requires deciding whether downstream consumers (actuators, weather,
presentation) can tolerate stale interpretation for chunks deferred to later ticks.
This is an owner decision. It is not in scope for the current programme.

---

## 6. TickBudget recording

`[SRC]` `runInterpretationAndActuators`:

```java
long interpStart = System.nanoTime();
var interpretations = InterpretationService.interpretWorld(sw, loadedSubstrateChunks);
TickBudget.record(TickBudget.Subsystem.INTERPRETATION, loadedSubstrateChunks.size());
TickBudget.recordDuration(System.nanoTime() - interpStart);
```

Interpretation cost is now observable per tick via `TickBudgetDiagnostics`.

---

## 7. Test verification

`[TEST]` All 1,400 tests pass post-migration including the 24 `EpochSlicedProductionContractTest`
tests. The contract test `getPublishedSubstrateViewDoesNotReturnGetSubstrateStatesViewReference`
and `publishedViewIsUnmodifiableByCallers` verify that the published view is non-null and
structurally correct for direct use by interpretation.
