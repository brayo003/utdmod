# SOURCE_TRACE_AND_SEMANTICS

Workstream: **EPOCH_SLICED_INTEGRATION**
Status: `[SRC]` source-verified (this document is analysis; no production code was modified to produce it).

This document traces the production substrate-integration path and answers, in source, the questions
posed by §3 of the mission. Every answer is tagged:

- `[SRC]` — verified directly in source (file:line cited).
- `[TEST]` — verified by an existing or new automated test.
- `[INFER]` — a logical consequence of verified facts (not directly asserted by code).
- `[RUNTIME-UNVERIFIED]` — would require a live client/server to confirm.

No inference is presented as verified fact.

---

## 1. The complete production path

Entry point — [`TensionServerTick.onEndServerTick`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java):

```
tickCounter % 5 == 0  ->  tickSubstrate(server)
```

`[SRC]` `tickSubstrate(ServerWorld)` at
[TensionServerTick.java#L294-L336](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L294-L336):

1. `chunkData.collectLoadedIntegrationCandidates((x,z) -> sw.isChunkLoaded(x,z))` — candidate list.
2. `ExperimentLogger.logIntegrationStep(...)`.
3. `chunkData.integrateAllSubstrateStates(sw, loadedSubstrateChunks)` — substrate PDE step.
4. `InterpretationService.interpretWorld(sw, loadedSubstrateChunks)` — semantics/intents.
5. `RegionalWeatherCoordinator.applyWorldWeather`, `WorldPresentationState.update`.
6. Per candidate: `FieldActuatorRegistry.actuateAll`, `updateChunkStateFromMetric`,
   `tickContaminationMemory`.
7. Every ~5 min: `chunkData.pruneInactive(45 min)`.

The candidate list for integration **and** interpretation is the **same** `List<ChunkPos>` (step 1).

### 1.1 Candidate collection

`[SRC]` [`ChunkTensionData.collectLoadedIntegrationCandidates`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L627-L636):

```
for (ChunkPos pos : substrateBoundary.positionSnapshot()) {
    if (isChunkLoaded == null || isChunkLoaded.test(pos.x, pos.z)) out.add(pos);
}
```

`[SRC]` [`SubstrateMutationBoundary.positionSnapshot`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SubstrateMutationBoundary.java#L115-L117)
returns `Collections.unmodifiableSet(new LinkedHashSet<>(states.keySet()))`, where `states` is a
`HashMap` (line 86). Therefore:

- candidate **order** = the `HashMap` key-iteration order of the retained `SubstrateState` map,
  filtered by loaded membership. `[SRC]`
- this is a full traversal of the **retained** position set — it includes DORMANT (unloaded)
  positions, which are then filtered out. This is the unbounded-work site PRE-09. `[SRC]`

### 1.2 Integration

`[SRC]` [`ChunkTensionData.integrateAllSubstrateStates`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L683-L771):

1. Build `candidates` (copy of the argument list).
2. `beginIntegrationEpoch(candidates, TensionTraceClock.getServerTick())`.
3. `recentMiningRate.replaceAll(rate * 0.980)` + prune `< 0.01`  (per **step**, not per tick).
4. `decayTraversalExposure()` (per step).
5. `epoch.stageRemaining((pos, snapshot) -> world.isChunkLoaded(...) ? computeNextSubstrateState(...) : null)`.
6. `epoch.commit((pos, next) -> applyIntegratedSubstrateState(...), telemetryTick)`.
7. `finally finishIntegrationEpoch(epoch)`.
8. If `UTDConfig.modalEnabled`: modal integration pass (default **false**).
9. If `SemanticTelemetry.isEnabled()`: record field snapshots (default **false**).

`[SRC]` [`beginIntegrationEpoch`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L286-L296)
throws if another epoch is still `OPEN`, then calls
`IntegrationEpoch.freeze(nextIntegrationEpochId++, candidates, substrateBoundary.readOnlyView(), startTick)`.

`[SRC]` [`finishIntegrationEpoch`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L312-L323)
moves `activeIntegrationEpoch -> lastIntegrationEpoch`; it throws if the epoch is still `OPEN`
("an epoch must never be silently abandoned").

### 1.3 The frozen snapshot

`[SRC]` [`IntegrationEpoch.freeze`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/IntegrationEpoch.java#L123-L145):

```
for (Map.Entry<ChunkPos, SubstrateState> e : liveView.entrySet())
    frozen.put(e.getKey(), e.getValue().snapshotCopy());     // deep copy of EVERY live state
for (ChunkPos pos : candidates)
    frozen.computeIfAbsent(pos, ignored -> new SubstrateState());
```

- The snapshot copies the **entire** live substrate map, not just candidates. `[SRC]`
- `snapshotCopy()` ([SubstrateState.java#L96-L104](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SubstrateState.java#L96-L104))
  copies all 12 fields plus the 5 history auxiliaries. `[SRC]`

`[SRC]` [`IntegrationEpoch.stage`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/IntegrationEpoch.java#L155-L178):
compute-then-advance; null return → skipped; non-null → `staged.put(pos, next)`.
`commit` ([L192-L206](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/IntegrationEpoch.java#L192-L206))
**requires** `isComplete()` (cursor ≥ candidate count) and then iterates `staged.entrySet()`.

### 1.4 Per-candidate computation

`[SRC]` [`computeNextSubstrateState`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L779-L810):

```
current = snapshot.get(pos)                    // frozen copy
stencil = SpatialStencil.fromChunkNeighbors(pos, current, snapshot)          // radius 1 (4-neighbour)
incomingTransport = SubstrateTransport.computeIncoming(pos, current, params, snapshot)
absoluteThroughput = SubstrateTransport.computeAbsoluteThroughput(pos, current, params, snapshot)
aspectLookup = samplePos -> modalStates.get(samplePos).meanExposure()        // LIVE modal map
regionalBaseline = RegionalBaseline.mooreNeighborhoodTarget(pos, current, snapshot::get, aspectLookup,
                        params.baselineAspectHistoryWeight, params.baselineRegionRadius)
aspectExposure = modalStates.get(pos).meanExposure()                          // LIVE modal map
externalInput = consumeInstantaneousImpulse(pos)                              // MUTATES impulse map
if (UTDConfig.substrateGameplayTuningEnabled) externalInput += 0.04 * getLocalTension(pos)  // LIVE
endogenous = EndogenousCoupling.sample(world, pos)                            // LIVE world
return current.integrateCopy(externalInput, incomingTransport, absoluteThroughput,
                             regionalBaseline, aspectExposure, stencil, parameters, endogenous);
```

`[SRC]` The three spatial operators read **only** from the passed `snapshot` map:

- [`SpatialStencil.fromChunkNeighbors`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SpatialStencil.java#L49-L108)
  reads `substrateStates.get(neighborPos)` for the 4 cardinal neighbours.
- [`SubstrateTransport.computeIncoming`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SubstrateTransport.java#L24-L33)
  → `accumulateEdgeFlux` reads `lookup.get(neighborPos)` over a search radius
  `1 + floor(v3FieldDepthRadius)`. `[SRC]` default `v3FieldDepthRadius = 0.0` →
  radius 1, distance ≤ 1 → 4 cardinal neighbours
  ([ParameterSet.java#L232](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ParameterSet.java#L232)).
- [`RegionalBaseline.mooreNeighborhoodTarget`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/RegionalBaseline.java#L83-L113)
  reads `lookup.get(samplePos)` over a Chebyshev radius `baselineRegionRadius`
  ([ParameterSet.java#L186](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ParameterSet.java#L186), default 1 → 3×3).

Therefore **all neighbour reads come from the frozen snapshot**; the live map is not consulted for
neighbours. `[SRC]`

### 1.5 Apply / commit

`[SRC]` [`applyIntegratedSubstrateState`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L816-L832):

```
previous = substrateBoundary.replace(pos, next, "integration_apply");
previous.setMutationListener(null);
TensionManager.removeMetricContribution(metricContributions.remove(pos));
trackMetricContribution(pos, next);
touch(pos);
ExperimentLogger.logSubstrateSnapshot(...);
```

`[SRC]` [`SubstrateMutationBoundary.replace`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/SubstrateMutationBoundary.java#L198-L206)
records a `CREATED`/`UPDATED` event; every observer (including `DirtyIntegrationQueue`) is notified
synchronously. This is the **self-redirtying** mechanism: the integrator's own apply-writes re-enter
the boundary and re-mark their own positions dirty. `[SRC]`

---

## 2. Answers to the §3 questions

**Q1. What exact logical time does each five-tick integration step represent?**
`[SRC]` One Euler step with `INTEGRATION_DT_SECONDS = 0.25 s`
([ParameterSet.java#L117](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ParameterSet.java#L117)),
executed once per 5 server ticks (20 TPS). The step index is `floor(tickCounter / 5)`. The
`recentMiningRate` and traversal decays are per-**step** (applied once per call), not per tick. `[SRC]`

**Q2. Does each candidate's next value depend on other candidates' old values?**
Yes. `[SRC]` Neighbour values are read exclusively from the frozen tick-start snapshot (§1.4), i.e.
the pre-epoch values. The centre's own next value depends on neighbours' *old* values → classic
Jacobi (double-buffer) semantics. `[SRC]`

**Q3. Does the integration computation read `ServerWorld` during candidate processing?**
Yes, twice per candidate: `world.isChunkLoaded(x,z)` (stager gate) and
`EndogenousCoupling.sample(world, pos)` ([L806](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/ChunkTensionData.java#L806)).
Additionally `getLocalTension(pos)` reads the live boundary map, but only when
`substrateGameplayTuningEnabled` (default **false**). `[SRC]`

**Q4. Is neighbour state captured or read dynamically?**
Captured. `[SRC]` The frozen snapshot is a deep copy made once at epoch start
([IntegrationEpoch.java#L129-L141](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/IntegrationEpoch.java#L129-L141)). `[TEST]`
New tests assert that mutating the live map during an open epoch does not change staged results.

**Q5. Does candidate ordering affect results?**
No for **field values**. `[SRC]` Each candidate is staged independently from the frozen snapshot
(`staged.put(pos, next)`), and `commit` performs an independent per-position `replace`
([L199-L201](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/tension/IntegrationEpoch.java#L199-L201)).
Order affects only the **sequence** of boundary mutation events / dirty-queue entries, not field
values. `[SRC]`
Note: the class Javadoc claims staged states are "held in a HashMap populated in candidate order,
exactly like the previous inline gather/apply implementation, so commit iteration order is
preserved". A `HashMap` does **not** preserve insertion order; the claim is inaccurate but
numerically irrelevant because commit is order-independent. `[INFER]`

**Q6. Is the current full scan deterministic under identical conditions?**
Yes, given identical live-map contents and identical insertion/removal history (which fixes the
`HashMap` bucket layout, hence `positionSnapshot()` order). `[SRC]` + `[INFER]` The staged results
are order-independent (§Q5). `[SRC]`

**Q7. What happens when an external perturbation occurs during an integration epoch?**
In **production today**, an epoch does not span ticks: `stageRemaining` + `commit` execute in one
server-thread call, so no external mutation can interleave. An impulse added **before** the call is
consumed by that step (`consumeInstantaneousImpulse`); an impulse added **after** the call is
consumed by the next step. `[SRC]` This is the ordering the new design must preserve. `[SRC]`

**Q8. What happens when a chunk loads or unloads during an epoch?**
`[SRC]` The stager skips a candidate whose chunk is unloaded at stage time (`return null`) but the
cursor still advances. The freeze copies the whole live map, so a candidate's frozen state exists
even if the chunk later unloads. In production (single call) load/unload cannot interleave;
for a multi-tick design these must be handled per slice.

**Q9. Can an epoch safely span multiple server ticks?**
`IntegrationEpoch` structurally supports it (`stage(maxPositions, stager)` + `cursor` + `slices`).
`[SRC]` Production does **not** use it that way today. `[SRC]` Whether it is *semantically* safe is
the subject of §4 of the mission and this workstream's differential experiment.

**Q10. Does the current implementation have a hidden dependence on the server tick at which
calculation occurs?**
`[SRC]` The staging arithmetic (`stencil`, transport, baseline, `integrateCopy`) does **not** read
the tick. Tick values are used only to **stamp** output (`TensionTraceClock.getServerTick()` in
`commit`/telemetry). The one live, tick-coupled input is `EndogenousCoupling.sample(world, pos)`
(reads ecological world state), plus — when enabled — `getLocalTension(pos)`. `[SRC]` So the
numerical result is tick-dependent only through those two external inputs.

---

## 3. Inputs NOT frozen by `IntegrationEpoch` (critical finding)

`IntegrationEpoch.freeze` freezes the **substrate field** only. During staging, four other inputs are
read from **live mutable state**:

| # | Input | Source read | Read/mutated during staging | Frozen by epoch? |
|---|-------|-------------|-----------------------------|------------------|
| a | `modalStates` (aspect exposure) | `aspectLookup` + `localModal` | read | **No** `[SRC]` |
| b | `instantaneousImpulses` | `consumeInstantaneousImpulse` | **removed** (consumed) | **No** `[SRC]` |
| c | endogenous ecology | `EndogenousCoupling.sample(world,pos)` | read (live world) | **No** `[SRC]` |
| d | local tension bias | `getLocalTension(pos)` | read (live boundary) | **No** `[SRC]` (only if tuning enabled) |

In production today these are safe **only because the epoch completes within a single server-thread
call** — nothing can change them mid-epoch. `[SRC]` A scheduler that slices an epoch across ticks
**must** capture (a)–(d) at epoch start, or the staged results would depend on *when* each slice
runs. This is the central design constraint carried into `SCHEDULER_DESIGN.md` and
`TEMPORAL_AND_MUTATION_CONTRACT.md`.

---

## 4. Interpretation path (the §8 rewiring target)

`[SRC]` [`InterpretationService.interpretWorld`](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/interpretation/InterpretationService.java#L24-L73):

- Line 28: full traversal `for (... : data.getSubstrateStatesView().entrySet())` deep-copies the
  **entire** live substrate map into a local `snapshot`. This is the unbounded-work site PRE-07. `[SRC]`
- It then iterates the passed `positions` and, per loaded position, builds a `ChunkInterpretation`
  from `snapshot`, incl. `SpatialStencil.fromChunkNeighbors(pos, substrate, snapshot)` (radius 1).
- Interpretation therefore reads the **live working** substrate map (just after commit, in the same
  call today), not a published immutable state. `[SRC]`

`[SRC]` Because interpretation currently runs in the same call as the commit, it observes the
just-committed epoch. Any scheduler that defers the commit across ticks changes what interpretation
observes unless interpretation is rewired to the last **published** epoch.

---

## 5. Summary of verified invariants (to be preserved by any replacement)

- `[SRC]` Integration is Jacobi/double-buffered: neighbours are read from a frozen snapshot.
- `[SRC]` Candidate order does not affect field values.
- `[SRC]` `recentMiningRate`/traversal decays are per integration **step**.
- `[SRC]` An epoch must be fully staged before commit; an open epoch is never abandoned.
- `[SRC]` The integrator's apply-writes re-enter the mutation boundary (self-redirtying).
- `[SRC]` Four non-field inputs (modal, impulses, endogenous, local tension) are read live during
  staging and are **not** frozen by the epoch.
- `[SRC]` Interpretation currently reads the live working map and performs a full-state traversal.

These invariants are the acceptance surface for the differential experiment in
`DIFFERENTIAL_TEST_PLAN.md` / `DIFFERENTIAL_RESULTS.md`.
