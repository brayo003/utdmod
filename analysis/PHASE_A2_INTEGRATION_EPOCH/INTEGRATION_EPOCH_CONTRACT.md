# Integration Epoch Contract

**Class:** `com.utdmod.tension.IntegrationEpoch`
**Owner:** `com.utdmod.tension.ChunkTensionData` (one epoch at a time per world container)
**Threading:** server thread only.

---

## 1. Purpose

Make one substrate integration step an explicit unit: freeze the tick-start field, compute next
states with a resumable cursor, stage them, then commit atomically. The contract exists so that
later bounded-work phases can slice the compute phase, bound the snapshot and observe backlog
without rewriting the numerical core.

## 2. Lifecycle

```text
freeze(epochId, candidates, liveView, startTick)
        │
        ▼
      OPEN ──stage(max, stager)──▶ (cursor advances, states staged)
        │
        ├── commit(committer, tick) ──▶ COMMITTED   (terminal)
        │
        └── abort() ─────────────────▶ ABORTED     (terminal, staged discarded)
```

Rules:

1. `freeze` copies every live state (`snapshotCopy`) and adds `new SubstrateState()` for each
   candidate that has no state — exactly the previous inline gather phase.
2. `stage` processes candidates in supplied order. A `null` return from the stager records a skip
   and still advances the cursor.
3. `stage` computes before advancing the cursor, so a throwing stager leaves the epoch retryable
   at the same position.
4. `slices` counts only `stage` calls that advanced at least one candidate; empty calls do not
   count.
5. `commit` throws unless `cursor == candidates.size()`. It then applies every staged state once
   through the committer.
6. `stage`, `commit` and `abort` throw once the epoch is `COMMITTED` or `ABORTED`.
7. `ChunkTensionData.finishIntegrationEpoch` rejects an `OPEN` epoch: an epoch must never be
   silently abandoned. Production aborts and rethrows on failure, then closes.

## 3. Determinism and ordering

- The staged map is a `HashMap` populated in candidate order. The previous implementation built a
  `HashMap` of next states in the same order and iterated it during apply. Commit iterates the
  staged map, so apply order is preserved.
- Two epochs frozen from the same snapshot and staged with the same deterministic stager commit
  in the same order with the same values (`commitIsDeterministicAndPassesStagedValuesThrough`).
- Duplicate candidate positions are preserved, not deduplicated, because the previous integration
  loop processed the supplied iterable verbatim.

## 4. Snapshot semantics

- Frozen values are independent copies. Mutating the live `SubstrateState` after `freeze` does not
  change the snapshot; replacing the live map entry does not change the snapshot either.
- `frozenView()` and `Snapshot.asMap()` are structurally unmodifiable. The `SubstrateState`
  values inside them are mutable objects: stagers must treat them as read-only.
- The snapshot covers the whole live map, not only candidates, because spatial stencils,
  transport flux and the regional baseline read neighbours.

## 5. Observability

| Accessor | Meaning |
|---|---|
| `epochId()` | monotonic per-container id |
| `state()` | `OPEN`, `COMMITTED`, `ABORTED` |
| `cursor()` / `remaining()` / `isComplete()` | resumable progress |
| `candidateCount()` / `snapshotSize()` | frozen input size |
| `stagedCount()` / `skippedCount()` | outcome population |
| `stagedPositions()` / `skippedPositions()` | outcome identity |
| `slices()` | non-empty stage calls |
| `startedTick()` / `committedTick()` | tick accounting (`-1` before commit) |
| `Result` | immutable summary returned by `commit` |

Epoch identity and ticks are process-local observability, not persisted state.

## 6. Invariants

1. No staged state is visible to the live field before `commit`.
2. `commit` applies each staged position exactly once.
3. `commit` cannot run on a partially staged epoch.
4. A terminal epoch accepts no further staging, commit or abort.
5. The snapshot is a value copy taken at `freeze` time.
6. An epoch removed from the container is always terminal.
7. The epoch never changes field equations, coefficients, persistence or cadence.

## 7. Non-goals

- Bounded snapshot size or candidate selection by dirtiness (later phase; needs differential
  evidence).
- Multi-tick sliced production driving and backlog budgets (A7).
- Persisting epoch cursors across restarts.
- Parallel or off-thread staging.
- Immutable public DTOs (Phase E).
- Retention enforcement or archiving (A6, OD-02).
