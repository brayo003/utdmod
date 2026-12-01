# TEMPORAL_CONTRACT.md

Programme: `PRODUCTION_EPOCH_SLICED_MIGRATION`
Evidence directory: `analysis/PRODUCTION_EPOCH_SLICED_MIGRATION/`

Tags: `[SRC]` verified in production source · `[CONTRACT]` design contract

---

## 1. Logical integration cadence

`[SRC]` Integration occurs every 5 server ticks (`tickCounter % 5 == 0` in `TensionServerTick`).

One logical integration step = one advance of the substrate PDE = one epoch commit.

The epoch-sliced scheduler preserves this: `onBoundary` is called every 5 ticks (capturing
candidates and frozen inputs), and `runSlice` is driven every tick. With `divisor = 1`,
the epoch commits on the same tick the boundary fires. Logical cadence is unchanged.

---

## 2. External perturbations during an epoch

**Current production path (synchronous):**
`[SRC]` `addInstantaneousImpulse` queues an impulse. `computeNextSubstrateState` calls
`consumeInstantaneousImpulse` during staging. Since staging is synchronous within
`integrateAllSubstrateStates`, any impulse added before that call is consumed in the same epoch.
Any impulse added after the call (between integration and the next 5-tick boundary) waits
for the next epoch. `SERVER_TICK` events run on the server thread sequentially, so no
concurrent mutation is possible.

**New production path (epoch-sliced, `divisor = 1`):**
`onBoundary` calls `captureImpulses` which calls `consumeInstantaneousImpulse` for every
candidate. This happens at the same point in the tick as the old integration call. Any impulse
added after `onBoundary` goes to the next epoch. Contract is preserved.

**For `divisor > 1` (future):**
`onBoundary` still consumes all impulses at boundary time. Impulses added between boundary
and final commit belong to the next epoch. This is the documented contract.

**`[CONTRACT]`** An external perturbation's impulse belongs to the epoch whose `onBoundary`
fires after or concurrent with the perturbation. It never belongs to a later epoch.
Integration-generated writes do not re-enqueue impulses because `consumeInstantaneousImpulse`
is called once at boundary capture, not during staging.

---

## 3. Chunk becomes loaded during an epoch

**`[SRC]`** `collectLoadedIntegrationCandidates` runs at `onBoundary`. A chunk that becomes
loaded after `onBoundary` is not in the candidate list and is not staged in the active epoch.

**`[CONTRACT]`** A newly loaded chunk is integrated in the next epoch after its load tick.
This is the same behaviour as the original synchronous path: a chunk loaded between two
5-tick boundaries missed the first integration.

---

## 4. Chunk becomes unloaded during an epoch

**`[SRC]`** The stager checks `world.isChunkLoaded(pos.x, pos.z)` for each candidate.
An unloaded chunk returns `null` from the stager (skipped). Its substrate state remains
in the working map but its frozen snapshot is not committed.

**`[CONTRACT]`** An unloaded chunk is skipped for the epoch in progress. Its substrate state
retains the value it had at boundary time. It will not appear in the next epoch's candidate
list unless it reloads. This is equivalent to the original synchronous path where
`!world.isChunkLoaded` also caused a null return from the stager.

---

## 5. Backlog and missed boundaries

**`[CONTRACT]`** A logical epoch is never silently dropped. If the previous epoch has not
committed when a new boundary fires, the new boundary is queued in the backlog.

With `divisor = 1` (default), each epoch completes in a single slice on the boundary tick,
so backlog depth is always 0 or 1. Backlog depth > 1 indicates the per-tick budget is
insufficient to keep up with the 5-tick cadence — this is a performance measurement, not a
silent failure.

**`[CONTRACT]`** The scheduler never merges two logical steps or reuses one frozen input set
for two epochs. Each `onBoundary` call creates an independent `PreparedStep`.

---

## 6. World / dimension shutdown

**`[CONTRACT]`** On `SERVER_STOPPING`, the active epoch is aborted. The last published state
remains unchanged. The abort discards any partially staged work. On restart, the first new
integration epoch begins from the working state restored from NBT.

**`[SRC]`** This is handled by calling `scheduler.abortActiveOnce` from a `SERVER_STOPPING`
listener. The published state is not affected because `publishEpochSnapshot` is only called
on `epoch.isComplete()`.

---

## 7. Restart recovery

**`[CONTRACT]`** `publishedSubstrateSnapshot` is not persisted to NBT. On restart, it is
null. `getPublishedSubstrateView()` falls back to the working state restored from NBT.

The first successful integration epoch after restart publishes a new snapshot. Until then,
`InterpretationService` reads the working state (consistent with the original pre-publication
fallback contract).

No epoch is reconstructed or replayed on restart. The simulation resumes from the last
persisted substrate state.

---

## 8. Aborted epoch — no partial state leak

**`[CONTRACT]`** An aborted epoch discards all staged values via `epoch.abort()`.
`publishEpochSnapshot` is never called for an aborted epoch. The published state is unchanged.
The working state is also unchanged (commits only happen after full staging).

This is proven by the `interrupt_recovery` scenario in the differential harness: abort +
re-queue + re-freeze produces identical results to uninterrupted integration.

---

## 9. Deterministic candidate ordering

**`[SRC]`** `collectLoadedIntegrationCandidates` iterates `substrateBoundary.positionSnapshot()`
which returns positions in `LinkedHashMap` insertion order. This is the same order as the
original `integrateAllSubstrateStates` path. The epoch-sliced scheduler processes candidates
in the order supplied to `IntegrationEpoch.freeze`. Ordering is preserved.

---

## 10. Integration and interpretation ordering

**`[CONTRACT]`** Integration (epoch commit + publication) always precedes interpretation
in the same tick. `tickSubstrate` runs: integration → (if committed) → interpretation.
This ordering is unchanged from the original path.

Interpretation always reads a published state from the epoch committed in the same or the
immediately preceding tick. It never reads a state from an in-progress epoch.
