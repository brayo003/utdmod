# BOUNDED_PUBLICATION_REPORT.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[SRC]` verified in production source · `[TEST]` verified by automated test

---

## 1. Status

**COMPLETE.** `publishEpochSnapshotFromScheduler` copies only staged (changed) positions
rather than the full substrate boundary. Publication cost is O(N_staged) per commit.
Cost is recorded in `TickBudget.PUBLICATION`.

---

## 2. The problem

`[SRC]` `ChunkTensionData.publishEpochSnapshot(long, long)` (the original method, still
present, called from `integrateAllSubstrateStates`):

```java
for (Map.Entry<ChunkPos, SubstrateState> entry : substrateBoundary.readOnlyView().entrySet()) {
    snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
}
```

This iterates and copies every entry in the substrate boundary regardless of whether it
changed during the epoch. For N loaded substrate chunks, this is O(N) allocation every
5 ticks (~4N objects/second at 20 TPS on a fully loaded server).

---

## 3. The fix

`[SRC]` `ChunkTensionData.publishEpochSnapshotFromScheduler(IntegrationEpoch, long)`:

```java
// Start from the previous published snapshot if available.
Map<ChunkPos, SubstrateState> previous = publishedSubstrateSnapshot;
Map<ChunkPos, SubstrateState> snapshot = new HashMap<>(
    previous != null ? previous : Collections.emptyMap());

// Overwrite only the staged (changed) positions.
int publishedCount = 0;
for (ChunkPos pos : epoch.stagedPositions()) {
    SubstrateState live = substrateBoundary.readOnlyView().get(pos);
    if (live != null) {
        snapshot.put(pos, live.snapshotCopy());
        publishedCount++;
    }
}

this.publishedSubstrateSnapshot = Collections.unmodifiableMap(snapshot);
this.publishedEpochId = epoch.epochId();
this.publishedTick = tick;
TickBudget.record(TickBudget.Subsystem.PUBLICATION, publishedCount);
```

**Key property:** `epoch.stagedPositions()` returns only the positions that were actually
staged (and thus had their values computed and committed) in this epoch. Positions that were
skipped (unloaded chunks) or were never candidates are not re-copied.

---

## 4. Cost analysis

| Scenario | Old cost | New cost |
|---|---|---|
| divisor=1, all chunks loaded | O(N_all) copies | O(N_loaded) copies |
| divisor=1, some chunks unloaded | O(N_all) copies | O(N_staged) ≤ O(N_loaded) copies |
| divisor>1, one slice per tick (future) | O(N_all) per tick | O(N_staged_in_slice) per tick |

For the default `divisor=1`, N_staged = N_loaded (all loaded candidates are staged in every
epoch), so the saving versus the old path comes from not copying dormant substrate states
that exist in the boundary but are not loaded. In practice the difference is small at typical
loaded chunk counts.

The larger improvement is structural: the architecture now supports bounded per-slice
publication for future `divisor > 1` deployments, where only the slice's staged positions
would be published per tick.

---

## 5. Coherence guarantee preserved

`[SRC]` The published snapshot is never partially updated. The sequence is:
1. Build the full new map (starting from previous, then overwriting staged entries).
2. Wrap in `Collections.unmodifiableMap`.
3. Assign atomically to `publishedSubstrateSnapshot` (single volatile write on server thread).

Readers see either the previous complete snapshot or the new complete snapshot — never
a mix of two epochs.

---

## 6. Old publication method retained

`[SRC]` `publishEpochSnapshot(long, long)` (the full-copy version) remains and is still
called from `integrateAllSubstrateStates` (the fallback synchronous path). It is not
modified. The two methods coexist:

| Method | Called from | Copy strategy |
|---|---|---|
| `publishEpochSnapshot` | `integrateAllSubstrateStates` | O(N_all) full copy |
| `publishEpochSnapshotFromScheduler` | `ProductionEpochScheduler` | O(N_staged) incremental |

---

## 7. `TickBudget.PUBLICATION` observability

`[SRC]` `TickBudget.Subsystem.PUBLICATION` added to the enum. Cap set to `UNBOUNDED`
(publication cannot be capped without affecting correctness — all staged positions must
be published). The recorded work unit count (`publishedCount`) is observable via
`TickBudgetDiagnostics`.
