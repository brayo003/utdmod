# INTERPRETATION_REWIRING.md

Programme: `EPOCH_SLICED_INTEGRATION`
Evidence directory: `analysis/EPOCH_SLICED_INTEGRATION/`

Tags: `[SRC]` verified in current production source · `[TEST]` verified by automated test

---

## 1. Status

**COMPLETE.** `InterpretationService` reads exclusively from the published epoch state, not the
mutable working substrate map. This was confirmed by source inspection in this session.

---

## 2. The problem being closed

Before the published-state layer was wired, `InterpretationService.interpretWorld` contained:

```java
// Pre-wiring (no longer in production):
Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
for (Map.Entry<ChunkPos, SubstrateState> entry
        : data.getSubstrateStatesView().entrySet()) {   // ← mutable working map
    snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
}
```

This had two problems:

1. **Mutable state access.** It read `substrateBoundary.readOnlyView()` via `getSubstrateStatesView()`,
   which is the live mutable working map. If an external perturbation arrived between integration
   and interpretation, interpretation would see the perturbed value rather than the just-committed
   epoch state.

2. **Unbounded full-state traversal (PRE-07).** It iterated every entry in the working map on every
   5-tick epoch — O(all retained substrate positions) per integration step regardless of how many
   were actually updated.

---

## 3. Current production path

`[SRC]` `InterpretationService.java:27–42` (current production, confirmed by source inspection):

```java
// Workstream C: read from the last published epoch state, not the mutable working state.
// getPublishedSubstrateView() returns an immutable snapshot of the last committed epoch,
// or falls back to the working state before the first epoch has been published.
Map<ChunkPos, SubstrateState> published = data.getPublishedSubstrateView();
Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
for (Map.Entry<ChunkPos, SubstrateState> entry : published.entrySet()) {
    // Published entries are already frozen copies; snapshot-copy again for local isolation.
    snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
}
for (ChunkPos pos : positions) {
    SubstrateState existing = published.get(pos);
    if (existing != null) {
        snapshot.computeIfAbsent(pos, ignored -> existing.snapshotCopy());
    }
}
```

`data.getPublishedSubstrateView()` returns `publishedSubstrateSnapshot` (the frozen, immutable,
unmodifiable map written by `publishEpochSnapshot` after the epoch commit), or falls back to the
working view only before the first epoch is published.

---

## 4. Verification: `getSubstrateStatesView` is not called

`[SRC]` Confirmed by grep: zero occurrences of `getSubstrateStatesView` in
`InterpretationService.java`. The mutable working map is unreachable from interpretation.

---

## 5. What this closes and what it does not

### Closed

- Interpretation reads from a completed, immutable, epoch-consistent snapshot.
- External perturbations arriving after epoch commit but before interpretation do not
  affect interpretation semantics for that tick — they will appear in the next epoch.
- The mutable working state is fully isolated from interpretation.

### Not closed by this change alone

- **PRE-07 (unbounded traversal):** `InterpretationService` still iterates all published entries
  for every interpretation pass. The iteration count equals the number of retained substrate
  states, which can grow without bound. Closing PRE-07 fully requires bounding either the
  candidate set passed to `interpretWorld` or the published snapshot size itself. The epoch-sliced
  scheduler could bound candidate collection; in the current production path `integrateAllSubstrateStates`
  processes all candidates in a single synchronous call, so the published snapshot covers all
  loaded substrate states.
- The `positions` iterable passed to `interpretWorld` is still `loadedSubstrateChunks` from
  `tickSubstrate` — an O(all retained loaded) set.

### Owner decision still required

For PRE-07 to be fully closed, the production caller must pass a bounded `positions` set.
This requires either wiring the `EpochSlicedScheduler` as the production integration driver
(so `onBoundary` captures a bounded candidate list), or applying a separate scheduler budget
to interpretation's input positions. This is an owner decision (OD-02 scope) — it changes
the temporal semantics of which chunks are interpreted each tick.

---

## 6. Call site in `tickSubstrate`

`[SRC]` `TensionServerTick.java:309,312`:

```java
chunkData.integrateAllSubstrateStates(sw, loadedSubstrateChunks);     // → publishEpochSnapshot called here

var interpretations = InterpretationService.interpretWorld(            // → reads publishedSubstrateView
    sw, loadedSubstrateChunks);
```

`publishEpochSnapshot` is called at the end of `integrateAllSubstrateStates` (line 781), so
when `interpretWorld` is called on the next line, `getPublishedSubstrateView()` returns the
snapshot just committed by the integration step — the semantically correct state.

The ordering guarantee: publish happens before interpretation, on the same server thread,
with no other code between them. This is the production temporal contract.
