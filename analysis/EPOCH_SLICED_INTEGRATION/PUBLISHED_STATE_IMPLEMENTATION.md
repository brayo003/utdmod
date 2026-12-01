# PUBLISHED_STATE_IMPLEMENTATION.md

Programme: `EPOCH_SLICED_INTEGRATION`
Evidence directory: `analysis/EPOCH_SLICED_INTEGRATION/`

Tags: `[SRC]` verified in current production source · `[TEST]` verified by automated test ·
`[MEASURED]` established by executed measurement

---

## 1. Status

**COMPLETE.** The two-layer working/published state architecture required by Workstream C is fully
implemented and in production. Both the publish call and the interpretation read path were wired by
the previous session and confirmed in this session.

---

## 2. Architecture

### 2.1 Working state

`[SRC]` `ChunkTensionData.substrateBoundary` — the `SubstrateMutationBoundary` that holds the
live mutable substrate map. It is the target of:

- `applyIntegratedSubstrateState` (epoch commit writes)
- `addInstantaneousImpulse` / `consumeInstantaneousImpulse` (external perturbations)
- `getOrCreateSubstrateState` (lazy creation on first touch)
- `SubstrateMutationBoundary.replace` (epoch commit, production path)

Working state is **never** exposed directly to `InterpretationService`.

### 2.2 Published state

`[SRC]` `ChunkTensionData.publishedSubstrateSnapshot` — a `volatile Map<ChunkPos, SubstrateState>`
holding frozen `snapshotCopy()` of every entry in `substrateBoundary` at the moment a completed
epoch is committed.

Declared at `ChunkTensionData.java:123–124`:
```java
private volatile Map<ChunkPos, SubstrateState> publishedSubstrateSnapshot;
private volatile long publishedEpochId;
```

### 2.3 Publication protocol

`[SRC]` `ChunkTensionData.publishEpochSnapshot(long epochId, long tick)` — called at
`ChunkTensionData.java:781`, immediately after `epoch.commit(...)` succeeds inside
`integrateAllSubstrateStates`. Implementation (`ChunkTensionData.java:339–346`):

```java
void publishEpochSnapshot(long epochId, long tick) {
    Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
    for (Map.Entry<ChunkPos, SubstrateState> entry : substrateBoundary.readOnlyView().entrySet()) {
        snapshot.put(entry.getKey(), entry.getValue().snapshotCopy());
    }
    this.publishedSubstrateSnapshot = java.util.Collections.unmodifiableMap(snapshot);
    this.publishedEpochId = epochId;
    this.publishedTick = tick;
}
```

Guarantees:

- Called only when `epoch.stagedCount() > 0` — a zero-candidate epoch does not update
  the published view.
- Called only after `epoch.commit()` completes — an aborted or partial epoch never
  publishes.
- The result is wrapped in `Collections.unmodifiableMap` — readers cannot mutate it.
- The assignment to `publishedSubstrateSnapshot` is a single volatile write — readers
  see either the old complete snapshot or the new complete snapshot, never a partial one.

### 2.4 Read path

`[SRC]` `ChunkTensionData.getPublishedSubstrateView()` (`ChunkTensionData.java:355–361`):

```java
public Map<ChunkPos, SubstrateState> getPublishedSubstrateView() {
    Map<ChunkPos, SubstrateState> snapshot = publishedSubstrateSnapshot;
    return snapshot != null ? snapshot : substrateBoundary.readOnlyView();
}
```

Before the first epoch is committed (server startup, first five ticks), `publishedSubstrateSnapshot`
is `null` and the method falls back to the working state. This is the only case where the
working state is visible to interpretation.

---

## 3. Atomicity guarantee

All three fields (`publishedSubstrateSnapshot`, `publishedEpochId`, `publishedTick`) are written
in `publishEpochSnapshot` on the server thread. `InterpretationService` reads them on the same
server thread inside `tickSubstrate`. There is no concurrent cross-thread reader of these fields
in production, so the volatile write provides a full happens-before guarantee for any subsequent
read on the same thread and correct visibility to any future off-thread diagnostic reader.

Readers never observe a partially committed epoch because:
1. The frozen snapshot map is fully constructed before any field is assigned.
2. The first assignment is `publishedSubstrateSnapshot` which is what readers check first.
3. Only after the assignment can `getPublishedSubstrateView()` return the new snapshot.

---

## 4. Separation contract

| Concern | Location | Access |
|---|---|---|
| In-progress staging | `IntegrationEpoch.stagedView()` | Internal to `integrateAllSubstrateStates` only |
| Committed working state | `substrateBoundary.readOnlyView()` | Internal to `ChunkTensionData` only |
| Published immutable state | `publishedSubstrateSnapshot` | Via `getPublishedSubstrateView()` |
| Interpretation reader | `InterpretationService.interpretWorld:30` | `getPublishedSubstrateView()` only |

No code path outside `ChunkTensionData` can reach the working `substrateBoundary` directly.
`getSubstrateStatesView()` returns `substrateBoundary.readOnlyView()` but is not called by
`InterpretationService` — confirmed by `grep` finding zero uses of `getSubstrateStatesView()`
in `InterpretationService.java`.

---

## 5. Epoch identity

`[SRC]` `publishedEpochId` is set alongside the snapshot at every publish. It is the
`IntegrationEpoch.epochId()` of the committed epoch — a monotonically increasing long assigned
by `beginIntegrationEpoch` from `nextEpochId` (starting at 1). `getPublishedEpochId()` exposes
it for diagnostics and tests.

---

## 6. Restart behaviour

`[SRC]` `publishedSubstrateSnapshot` is a transient in-memory field — it is not persisted to NBT.
On server restart, the field initializes to `null`. `getPublishedSubstrateView()` falls back to
the working state (restored from NBT via `readNbt`) until the first successful `integrateAllSubstrateStates`
call publishes a new snapshot. This is the documented and correct behaviour: published state is
deterministically reconstructed from persisted substrate state within the first 5-tick integration
cycle, not stored separately.

---

## 7. What changed versus the pre-programme state

Before this programme: `publishedSubstrateSnapshot` did not exist. `InterpretationService` called
`data.getSubstrateStatesView().entrySet()` (the mutable working map) on every 5-tick epoch,
performing an unbounded full-state scan of the live boundary.

After this programme:
- `publishedSubstrateSnapshot` declared and published atomically after each commit.
- `InterpretationService` reads only `getPublishedSubstrateView()`.
- The mutable working map is no longer visible to interpretation.
- Full-scan traversal character of interpretation is unchanged (it still iterates all published
  entries) but it no longer traverses the mutable working state.

The remaining bounded-work improvement — bounded iteration over published entries — is an A7.2
deliverable that depends on a scheduler that limits candidate count, which is the production
epoch-sliced scheduler. That scheduler is not yet wired into production (`integrateAllSubstrateStates`
still processes all candidates in a single call). The published-state read path is correct and
complete; the candidate bounding is not yet applied.
