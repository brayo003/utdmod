# Dirty Candidate Design

**Class:** `com.utdmod.tension.DirtyIntegrationQueue`
**Source of truth:** Phase A1 `SubstrateMutationBoundary` events.

---

## 1. Problem

Integration candidate discovery currently iterates every retained substrate key and tests
`world.isChunkLoaded` for each. That cost scales with retained world size, not with change, and it
is one of the scans the AWE-9 audit identified as unbounded. A trustworthy change signal was the
missing prerequisite; Phase A1 supplies it.

## 2. Event mapping

| Boundary event | Meaning for candidates |
|---|---|
| `CREATED` | new position must be considered |
| `UPDATED` | field changed, position is dirty |
| `RESTORED` | position came back from NBT, must be considered |
| `REMOVED` | position no longer exists; consumers filter it |
| `LOADED` | retained position became eligible for integration |
| `UNLOADED` | position left the loaded set; retained state stays |

The queue records **all** events, including removals, so a consumer can observe lifecycle
transitions. `ChunkTensionData.drainPresentDirtyIntegrationPositions()` filters removals by asking
the boundary whether the position still exists.

## 3. Coalescing

Repeated changes to one position collapse into one entry:

```text
DirtyEntry(
  position,
  firstVersion,   // boundary version of the first change since the last drain
  latestVersion,  // boundary version of the most recent change
  types           // all mutation types observed since the last drain
)
```

`observedEvents()` counts every event including coalesced repeats. `drain()` returns positions in
first-dirty order and clears the queue. Ordering is insertion order, not version order, so it is
stable and cheap.

## 4. Production status in A2

**The queue does not select production candidates yet.** Production still integrates all loaded
substrate positions every five ticks.

Rationale: a substrate position participates in its neighbours' stencils, transport flux and
regional baseline even when its own value did not change. Restricting the candidate set to dirty
positions would silently drop those dependencies and change numerical results. The programme rule
is explicit: no simulation-semantics change without differential evidence.

So A2 delivers:

1. a correct, tested, coalescing dirty set that tracks the authoritative boundary;
2. the epoch vehicle that a bounded driver will use;
3. no change to the active candidate set or numerics.

## 5. Path to bounded integration (later phase)

When a bounded mode is authorised, the intended shape is:

1. at epoch start, take `drainPresentDirtyIntegrationPositions()` (plus a policy-defined
   neighbourhood closure), bounded by a per-epoch budget;
2. freeze only the states that the chosen candidates can read;
3. stage with the same `PositionStager` contract;
4. commit atomically;
5. record backlog (`remaining`, `slices`) and budget usage.

Open prerequisites:

- **OD-02** — retention/admission policy (what may be evicted, archived or rejected).
- **OD-03** — integration epoch visibility policy (how much epoch state is exposed).
- Differential evidence that a bounded candidate set reproduces the full-candidate results within
  a stated tolerance, or a documented decision to accept divergence.

## 6. Invariants

1. Every structural substrate change is recorded; the queue subscribes to the only write path.
2. Coalescing never loses the fact that a position is dirty.
3. `latestVersion` never decreases for a dirty position.
4. `drain()` clears exactly the entries it returns.
5. `detach()` stops future observation without touching already-recorded entries.
6. A faulty external observer cannot prevent the queue from recording (the boundary isolates all
   observers).
7. `drainPresent...` never returns a position with no live substrate state.

## 7. Non-goals

- Changing the production candidate set in A2.
- Priority, ageing or fairness of dirty entries.
- Cross-world dirty aggregation.
- Persisting the dirty set across restarts (a restart re-populates it from NBT restore events).
