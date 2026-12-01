# Substrate Mutation Boundary — Contract

**Class:** `com.utdmod.tension.SubstrateMutationBoundary`
**Owner:** `com.utdmod.tension.ChunkTensionData` (one boundary per per-world persistent-state instance)
**Threading:** server thread only; not synchronised.

---

## 1. Purpose

Provide the single structural write path for the per-chunk substrate field, plus a versioned and typed change signal that later bounded-work phases can consume without re-scanning retained state.

## 2. Event model

```text
MutationEvent(
  MutationType type,          // CREATED | UPDATED | RESTORED | REMOVED | LOADED | UNLOADED
  ChunkPos position,
  long version,               // monotonic, assigned at emission
  RetentionClass retentionClass, // null after REMOVED
  boolean statePresent,       // false after REMOVED
  String cause                // stable diagnostic label
)
```

Emission rules:

| Operation | Type | Retention after | Notes |
|---|---|---|---|
| `createIfAbsent` on absent key | `CREATED` | `TRANSIENT` | No event when the key already exists. |
| `replace` | `UPDATED` (or `CREATED` if absent) | `LIVE` | Used by the integration apply phase. |
| `restore` | `RESTORED` | `DORMANT` | Used by NBT load. |
| `remove` | `REMOVED` | `null` | No event when nothing was present. |
| `markLoaded` with state | `LOADED` | `LIVE` | Suppressed if already `LIVE`. |
| `markUnloaded` with state | `UNLOADED` | `DORMANT` | Suppressed if already `DORMANT`. |
| `recordInPlaceMutation` | `UPDATED` | unchanged | Used by the live state listener. |

## 3. Version semantics

- `currentVersion()` starts at `0` and increments once per emitted event.
- It is monotonic for the boundary's lifetime; it does not reset on a save or on state removal.
- `versionOf(pos)` is the version of the last event for that position, or `0`.
- Removal drops the per-position version entry; the removal event itself carries the final version.
- Load/unload events advance the global version only when a retained state actually changes class.
- Versions are **not** persisted. They are process-local observability, not part of the save contract.

## 4. Retention lifecycle

```text
                 createIfAbsent
        (none) ────────────────▶ TRANSIENT
                                    │
                         integrate / replace
                                    ▼
   markLoaded ────────────────▶  LIVE  ◀──────────── restore (world load)
        ▲                           │                     (DORMANT)
        │                           │ markUnloaded
        │                           ▼
        └──────────────────────  DORMANT
                                    │
                                remove
                                    ▼
                                 (none)
```

- `TRANSIENT`: runtime-only, queued input or a pre-integration chunk.
- `LIVE`: loaded and participating in integration.
- `DORMANT`: retained but not loaded, pending reload or TTL pruning.

`retentionCounts()` is maintained incrementally and sums to `size()`. This is classification for later policy, **not** enforcement.

## 5. Read exposure

- `readOnlyView()` is structurally immutable. Attempts to `put`, `remove`, `clear`, etc. throw `UnsupportedOperationException`.
- `positionSnapshot()` is an immutable copy of the key set and is safe to iterate while the boundary changes.
- The `SubstrateState` values are live field objects. Callers must treat them as read-only. In-place mutation is the integration/persistence path's responsibility and is observed through the state listener.
- `getSubstrateState` / `getLocalTension` remain live reads for existing production consumers. Immutable companion DTOs are a later public-API phase.

## 6. Observer contract

- Observers run synchronously after the map change, in registration order.
- They must not mutate the boundary re-entrantly.
- A thrown `RuntimeException` is caught and ignored: observability cannot abort or corrupt the authoritative mutation.
- Registration returns an idempotent-ish removal handle (calling it more than once is safe).
- An observer may be registered or removed while events are being delivered; delivery uses a copy-on-write list.

## 7. Invariants

1. Every structural change to the substrate map passes through the boundary.
2. `version` increases by exactly one per emitted event.
3. `retentionCounts` equals the actual population by class.
4. A removed position has no retention entry and no per-position version.
5. `statePresent == (retentionClass != null)`.
6. A duplicate create or duplicate class-preserving load/unload emits nothing.
7. The boundary never alters field values, equations, persistence schema or integration order.
8. Observer failure cannot change the outcome of a mutation.

## 8. Non-goals

- Bounded integration, dirty queues or resumable work (A2–A5).
- State cardinality caps, admission rejection, archiving or eviction (A6).
- Per-tick scheduler budgets or backlog metrics (A7).
- Immutable public DTOs or companion adapters (Phase E).
- Thread safety; the boundary is a server-thread structure.
- Governing satellite records (classification, modal, traffic, TTL, pending impulses).

## 9. Compatibility notes

- `getSubstrateStatesView()` changed from a mutable map to an unmodifiable view. No production caller mutated it; tests only read it.
- `getActiveChunkPositions()` changed from a live key set to an immutable snapshot. Callers iterate only.
- `SubstrateState.setBaseline` now fires the transient listener. With no listener attached (the default) behaviour is unchanged.
- `FieldDerivative`, `SubstrateTransport`, `RegionalBaseline`, interpretation and actuator code are untouched.
