# INTERPRETATION_TEMPORAL_CONTRACT.md

Programme: `FINAL_AWE9_CLOSURE`
Evidence directory: `analysis/FINAL_AWE9_CLOSURE/`

Tags: `[SRC]` verified in production source · `[CONTRACT]` design contract

---

## 1. Stale-state contract

The following contract governs what consumers of `InterpretationService.latestForWorld()`,
`InterpretationService.get()`, and `BoundedInterpretationScheduler.latest()` may observe.

**C-1.** Consumers always receive the last **fully completed** interpretation snapshot.
A partially interpreted epoch is never promoted to current.

**C-2.** A newer substrate publication (new `publishEpochSnapshotFromScheduler` call) triggers
a new interpretation job. If a job was already in progress, it is superseded — discarded
without committing. The previously completed snapshot remains current until the new job commits.

**C-3.** The substrate epoch ID from which the last committed interpretation was derived is
recorded in `BoundedInterpretationScheduler.publishedSubstrateEpoch()`. Consumers may compare
this against `ChunkTensionData.getPublishedEpochId()` to determine whether their interpretation
is stale (behind the latest substrate publication).

**C-4.** `BoundedInterpretationScheduler.isActive()` and `currentJobProgress()` expose whether
an interpretation job is currently in progress. `currentJobAgeTicks()` exposes how long the
active job has been running.

**C-5.** `maxBacklogDepth()` and `supersededJobs()` expose accumulated scheduling pressure.

**C-6.** A chunk that becomes unloaded after `onSubstrateCommit` is skipped by the slice loop
(`isLoadedPredicate` returns false). It does not appear in the committed result map. The
previous committed value for that chunk (if any) remains in `latest()` until the next job
commits — it is not evicted. Consumers should check `world.isChunkLoaded` before acting on a
stale entry.

**C-7.** A chunk that becomes loaded after `onSubstrateCommit` is not in the job's position
list. It appears in the next job's candidate list (driven by the next substrate epoch commit).

**C-8.** On `SERVER_STOPPING`, the active job is discarded via `clearWorld()`. No partial
interpretation result is promoted. The last committed snapshot is accessible until the
server unloads.

---

## 2. Ordering guarantee

`[SRC]` `TensionServerTick.tickSubstrate`:

```
// On substrate epoch commit:
interpSched.onSubstrateCommit(candidates, snapshot, epochId, tick)   // starts new job

// Every tick:
interpSched.runSlice(tick)   // processes budget positions

// On interpretation job commit:
runActuatorsFromSnapshot(...)   // actuators + state transitions
```

Integration always precedes interpretation: `onSubstrateCommit` is called only when
`scheduler.runSlice` returns `committed=true`, which requires a completed substrate epoch.
Interpretation always reads from the frozen substrate snapshot captured at boundary time.
Actuators run only after the interpretation job fully commits — they never see partial results.

---

## 3. Budget and cadence

Default budget: `BoundedInterpretationScheduler.DEFAULT_BUDGET = 128` positions/tick.

At 128 positions/tick and divisor=1 (all candidates per epoch), interpretation completes in:
- 144 chunks (16 regions): 2 ticks (ceil(144/128) = 2)
- 576 chunks (64 regions): 5 ticks
- 2304 chunks (256 regions): 18 ticks
- 9216 chunks (1024 regions): 72 ticks

For the default scale (≤256 regions), interpretation completes within ~18 ticks of the substrate
epoch it follows. At 1024 regions it lags by ~72 ticks. This is the documented worst-case lag.

Consumers that need fresher interpretation should use a higher budget or accept stale results
for chunks not yet processed in the current job.

---

## 4. What this contract does not change

- Interpretation equations and rules are identical to `InterpretationService.interpretWorld`.
- `SubstrateInterpretationEngine.computeSemantics` / `inferIntent` read from the frozen
  substrate snapshot. No numerical difference.
- `BehaviorSelector` state is shared per-world — the selector accumulates tick history
  identically to the synchronous path.
- `FieldActuatorRegistry.actuateAll` is called with the same `ChunkInterpretation` values
  regardless of whether interpretation ran synchronously or via the bounded scheduler.
