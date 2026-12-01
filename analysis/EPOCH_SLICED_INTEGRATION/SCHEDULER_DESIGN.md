# SCHEDULER_DESIGN

Workstream: **EPOCH_SLICED_INTEGRATION**
Status: `[SRC]` design analysis. No production code was modified to produce this document.

This document specifies the **epoch-sliced full-coverage scheduler** hypothesis from mission §2. It is
a design to be tested by the isolated differential harness (`DIFFERENTIAL_TEST_PLAN.md`); it is not an
approved production change. Per mission §8, production switching happens only if the differential gate
passes.

---

## 1. Design goals and non-goals

**Goals**
1. Replace the synchronous, single-call full-state integration pass with a **bounded per-tick**
   execution that does a fixed maximum number of work units per server tick.
2. **Preserve the full-scan numerical reference** exactly: field values, neighbour interactions,
   commit results, and logical-step count must be unchanged when the scheduler keeps up.
3. Reuse existing infrastructure (`IntegrationEpoch`) rather than duplicating epoch managers,
   snapshots or queues.
4. Introduce an explicit **working vs published** state separation so readers never observe a
   partially committed epoch.
5. Preserve the no-force-load contract and the temporal ordering of external mutations vs integration.

**Non-goals**
- Do **not** use dirty-only candidate selection as the primary design (mission §2; OD-02 divergence is
  unexplained and pervasive).
- Do **not** change substrate equations, coefficients, thresholds, hysteresis, ecological rules or
  actuator behaviour.
- Do **not** create a second independent dirty queue that conflicts with the scheduler.

---

## 2. What is reused vs what is new

| Concern | Reuse | New |
|---|---|---|
| Frozen field snapshot | `IntegrationEpoch.freeze` (deep copy) | — |
| Deterministic cursor / staging | `IntegrationEpoch.stage(maxPositions, stager)` | — |
| Atomic commit + abort | `IntegrationEpoch.commit` / `abort` | — |
| Epoch identity | `nextIntegrationEpochId` in `ChunkTensionData` | — |
| Candidate collection | `collectLoadedIntegrationCandidates` (full coverage) | — |
| **Non-field input freezing** (modal, impulses, endogenous, local tension) | — | `EpochInputSnapshot` |
| **Bounded multi-tick driver** | — | `EpochScheduler` |
| **Published-state layer** | — | `PublishedSubstrateState` |

The mission's instruction "Prefer extending and reusing existing mechanisms" is honoured: the
scheduler is a thin driver over the existing `IntegrationEpoch`, not a replacement for it.

---

## 3. Epoch-input freezing (the missing piece)

`SOURCE_TRACE_AND_SEMANTICS.md §3` showed four inputs are read **live** during staging and are not
frozen by `IntegrationEpoch`:

- (a) `modalStates` aspect exposure per candidate and per neighbour,
- (b) `instantaneousImpulses` per candidate (consumed during staging),
- (c) endogenous ecology `EndogenousCoupling.sample(world, pos)` per candidate,
- (d) local-tension bias per candidate (only when `substrateGameplayTuningEnabled`).

In today's production these are safe because the epoch completes in one server-thread call. A
multi-tick scheduler must capture them at epoch start. The design adds an `EpochInputSnapshot`
captured **once, at the same tick as** `IntegrationEpoch.freeze`:

```
EpochInputSnapshot.capture(data, world, candidates):
    for each candidate pos:
        impulse[pos]     = data.peekInstantaneousImpulse(pos)        // read, do not consume yet
        aspect[pos]      = data.modalMeanExposure(pos)               // live value at epoch start
        endogenous[pos]  = EndogenousCoupling.sample(world, pos)     // live value at epoch start
        localTension[pos]= data.getLocalTension(pos)                 // live value at epoch start
    aspectByNeighbour   = copy of modal exposure for candidate ∪ neighbourhood   // for regional baseline
```

The stager is the production body of `computeNextSubstrateState`, but every live read is replaced by
the frozen input for that position. The behaviour is **identical** to production when the epoch is
single-tick (the frozen values equal the live values), which is the equivalence anchor.

**Impulse consumption ordering.** Production consumes an impulse during staging
(`consumeInstantaneousImpulse`). The scheduler consumes the **snapshot** at epoch start and removes
the consumed impulses from the live map at epoch start (not at commit), so that an impulse arriving
after epoch start is attributed to the **next** epoch. This preserves the production ordering
"impulse before the step → this step; impulse after the step → next step" (mission §4).

---

## 4. The scheduler

```
EpochScheduler (one per ChunkTensionData / world; server-thread only):
    state: IDLE | STAGING
    activeEpoch : IntegrationEpoch
    activeInputs: EpochInputSnapshot
    startTick   : long
    backlog     : deque<LogicalEpoch>      // logical steps not yet executed

    onLogicalBoundary(tick):               // called when tickCounter % 5 == 0
        backlog.add(new LogicalEpoch(nextIndex++, tick))
        if state == IDLE: beginNext()

    beginNext():
        step = backlog.peek()
        candidates = data.collectLoadedIntegrationCandidates(isLoaded)   // full coverage
        activeEpoch = data.beginIntegrationEpoch(candidates, tick)
        activeInputs = EpochInputSnapshot.capture(data, world, candidates, tick)
        state = STAGING

    onTick()/stepSlice(budget):
        if state != STAGING: return
        n = activeEpoch.stage(budget, (pos, snapshot) ->
                world.isChunkLoaded(pos.x,pos.z)
                    ? computeNextFromFrozenInputs(pos, snapshot, activeInputs)
                    : null)
        // bounded: at most `budget` work units this call
        if activeEpoch.isComplete():
            publish(activeEpoch, activeInputs)         // atomic
            step = backlog.poll()
            state = IDLE
            if !backlog.isEmpty(): beginNext()          // immediate catch-up
```

- **Bounded work**: at most `budget` candidates are computed per invocation (`stage(budget, ...)`).
- **Full coverage**: `candidates` is the full loaded candidate set — no candidate is omitted.
- **Frozen inputs**: all live reads go through `activeInputs` (§3).
- **Atomic publication**: nothing is applied until `isComplete()`; then a single commit.
- **Backlog**: `backlog` records logical steps that arrived while an epoch was in progress. No step is
  discarded, merged or slowed (mission §4).

### 4.1 Why not a rotating cursor over live state

A rotating cursor that reads the **live** map for neighbours would let a partially committed epoch
influence later candidates in the same epoch (a "sweep" update, not Jacobi). That is **not** the
reference. The scheduler must stage from the frozen snapshot only; the rotating cursor is a cursor
over *frozen* candidates, not over the live map. This distinction is enforced structurally: the stager
receives the `Snapshot`, never the live map.

---

## 5. Working state vs published state

Required by mission §5 and Workstream C.

```
WorkingSubstrateState    : the live mutable map (SubstrateMutationBoundary.states).
                           Holds the last committed epoch PLUS any staged-but-uncommitted work.
                           NOT a valid integration result while an epoch is STAGING.

PublishedSubstrateState  : an immutable deep copy of the field taken exactly at each successful
                           commit. Carries `epochId` (monotonic).
                           Ordinary readers read ONLY this.
```

- `publish(epoch, inputs)` builds the `PublishedSubstrateState` from the staged view after commit.
- During `STAGING`, the published state remains the **previous** completed epoch — readers never see
  a partial epoch.
- An aborted epoch leaves the published state untouched.
- `InterpretationService` is rewired to read `PublishedSubstrateState`, not
  `getSubstrateStatesView()` (see `INTERPRETATION_REWIRING.md` — produced only if the differential
  gate passes and production is switched).

**Restart contract** (mission §5): published state is **not** separately persisted; it is
reconstructed deterministically from the persisted substrate field at load (the persisted field is
the working state and equals the last committed epoch). This avoids a second source of truth. The
restart behaviour is a `[TEST]` in `TEST_EVIDENCE.md` (if production is switched).

---

## 6. Rejected alternatives

- **Dirty-only integration** (OD-02): rejected as primary design per mission §2; the harness in
  `analysis/FINAL_PRE_LIVE_CLOSURE/B_OD02_DIVERGENCE_EVIDENCE.md` shows it diverges across all
  comparable chunks and does not decay. Retained only as a comparison baseline in the differential.
- **`DirtyIntegrationQueue` as the scheduler's candidate source**: rejected. `DirtyIntegrationQueue`
  is fed by every boundary write, including the integrator's own apply-writes (self-redirtying,
  §1.5 of the trace). It stays observability-only and out of the numerical candidate-selection path
  (mission §8.3).
- **Parallelising across threads**: rejected. The boundary is explicitly single-threaded; parallel
  staging would change the reference's thread contract.

---

## 7. How the design is validated before any production switch

1. Build the scheduler as an **isolated headless class** in the `reference` source set (no production
   change).
2. Run it against the unmodified full-scan reference on identical inputs (`DIFFERENTIAL_TEST_PLAN.md`).
3. Establish **two anchors**:
   - Anchor A: single-slice scheduler (budget ≥ candidate count) must be **bit-identical** to the
     reference. This proves the frozen-input replication is faithful.
   - Anchor B: multi-slice scheduler must be **bit-identical** to the reference when it keeps up
     (commits before the next logical boundary). Divergence, if any, is attributable to slicing or to
     backlog only.
4. Measure per-tick work and backlog.
5. Gate: switch production only if Anchors A and B hold and required tests pass.
