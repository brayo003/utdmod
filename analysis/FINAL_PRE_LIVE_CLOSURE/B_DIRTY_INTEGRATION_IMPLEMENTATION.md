# B — Dirty-candidate integration queue: implementation status

Programme: POST_G_COMPLETION_PROGRAMME — Final Engineering Closure
Workstream: B (check.txt §8)
Evidence directory: `analysis/FINAL_PRE_LIVE_CLOSURE/`
Tag discipline: `[SRC]` · `[TEST]` · `[BLOCKED]` · `[RUNTIME-UNVERIFIED]`.

This document fulfils check.txt §8 (`B_DIRTY_INTEGRATION_IMPLEMENTATION.md`). It records the
existing infrastructure, the intended wiring, and the reason the production switch is **not**
applied.

---

## 1. Objective (check.txt §8)

> Connect the existing `DirtyIntegrationQueue` to the production substrate integration path.
> Historical evidence indicates that the production integrator still scans all loaded candidate
> chunks every five ticks. The dirty queue exists but is not consumed by the production
> integration path.

---

## 2. What already exists (infrastructure)

`[SRC]` `DirtyIntegrationQueue` (`src/main/java/com/utdmod/tension/DirtyIntegrationQueue.java`):
change-driven candidate set subscribed to `SubstrateMutationBoundary`; coalescing; first-dirty
order; `drain()` returns dirty positions and clears; bounded by distinct positions.

`[SRC]` `IntegrationEpoch` + `ChunkTensionData` epoch lifecycle
(`ChunkTensionData.java#L235-L322`): `beginIntegrationEpoch(candidates, startTick)` freezes a
tick-start snapshot; `finishIntegrationEpoch(epoch)` closes it; epoch ids increase monotonically
(`getLastIntegrationEpoch()`).

`[SRC]` `ChunkTensionData` owns a `DirtyIntegrationQueue` subscribed to its own
`substrateBoundary` (`ChunkTensionData.java#L115-L116`) and exposes it via
`getDirtyIntegrationQueue()` (`#L238`).

`[SRC]` Production integration is expressed as an epoch already
(`ChunkTensionData.java#L679-L774`): `integrateAllSubstrateStates(...)` begins an epoch over the
supplied candidates, stages `computeNextSubstrateState(...)` per candidate from the frozen
snapshot, and commits atomically.

`[SRC]` **The queue is observability only.** The queue's own Javadoc
(`DirtyIntegrationQueue.java#L23-L27`) states: *"Production integration still consumes the full
loaded candidate list, because restricting it to dirty positions would change numerical
semantics."*

---

## 3. Current production path (full scan)

`[SRC]` `TensionServerTick.tickSubstrate(MinecraftServer)` (`TensionServerTick.java#L295-L309`),
once per `substrate` cadence (5 ticks):

```java
List<ChunkPos> loadedSubstrateChunks =
    chunkData.collectLoadedIntegrationCandidates((x, z) -> sw.isChunkLoaded(x, z));
chunkData.integrateAllSubstrateStates(sw, loadedSubstrateChunks);
```

`[SRC]` `ChunkTensionData.collectLoadedIntegrationCandidates(...)`
(`ChunkTensionData.java#L627-L636`) iterates `substrateBoundary.positionSnapshot()` — the **full**
retained substrate key set — filtered by loaded-ness. This is the O(all retained states) traversal
Workstream B targets (also inventoried as row #5 in `A7_FULL_TRAVERSAL_AUDIT.md`).

---

## 4. Intended wiring (NOT applied)

The designed wiring would replace the full-scan candidate collection with a drain of the
change-driven set, e.g.:

- Primary site: `ChunkTensionData.collectLoadedIntegrationCandidates(...)` and the caller in
  `TensionServerTick.tickSubstrate(...)` (`analysis/PHASE_B_DIRTY_CANDIDATE_WIRING/PHASE_B_BLOCKED.md` §1).
- Candidate set: `getDirtyIntegrationQueue().drain()` (external-mutation positions) instead of
  `positionSnapshot()`.
- Safety obligations from check.txt §8 B4: preserve deterministic scheduling; preserve
  loaded-chunk safety; preserve neighbour interactions; preserve lifecycle cleanup; ensure queue
  overflow cannot silently discard meaningful work; ensure newly-dirty chunks are not lost while a
  previous epoch is underway.

`[SRC]` **This wiring is deliberately NOT applied.** No production source was modified for
Workstream B. The full-scan reference remains authoritative.

---

## 5. Why the switch is blocked

`[SRC]` check.txt §8 B3: *"Do not switch production integration to the dirty queue until the owner
approves a measured divergence tolerance."* §8 B4: *"Only after approval …"*

`[TEST]` The differential measurement (`B_OD02_DIVERGENCE_EVIDENCE.md`) shows pervasive,
non-decaying divergence (≈70–90% relative mean error on Activation/Baseline; no material
improvement from widening the neighbourhood closure). No tolerance has been approved. See
`B_OD02_APPROVAL_RECORD.md`.

`[BLOCKED]` Therefore B4 (production wiring) and B5 (post-wiring regression) cannot be executed.

---

## 6. Structural constraint recorded for any future OD-02 design

`[SRC]` `applyIntegratedSubstrateState` re-enters the same `SubstrateMutationBoundary` via
`SubstrateMutationBoundary.replace`, so a naive "drain and integrate the drained set" wiring would
re-mark every integrated chunk dirty on the same step, and the drained set would converge to the
last integrated set rather than bounding per-step work. Any bounded scheduler must separate
*external* mutations (the change signal) from the integrator's own apply-writes. `[SRC]`

This is a design constraint for OD-02, not a measured number.

---

## 7. Status summary

| B stage | check.txt | Status |
| --- | --- | --- |
| B1 baseline capture | §8 B1 | **DONE** — `FULL` reference captured in the differential harness; deterministic digests via the epoch commit path |
| B2 differential measurement | §8 B2 | **DONE** — `B_DIFFERENTIAL_TEST_EVIDENCE.md`, `B_OD02_DIVERGENCE_EVIDENCE.md` |
| B3 OD-02 approval | §8 B3 | **BLOCKED** — no tolerance approved |
| B4 production wiring | §8 B4 | **BLOCKED** — gated on B3 |
| B5 post-wiring regression | §8 B5 | **NOT RUN** — gated on B4 |

`[RUNTIME-UNVERIFIED]` No live-server measurement; headless reference only. B-27 unauthorized.
