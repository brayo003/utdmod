# SCHEDULER_WORKLOAD_REPORT.md
## UTD Forensic Implementation Audit — Scheduler Workload

---

## 1. Production Divisor (source-verified)

File: `src/main/java/com/utdmod/tension/ProductionEpochScheduler.java`

```java
public ProductionEpochScheduler(ChunkTensionData data, ServerWorld world, int divisor) {
    this.divisor = Math.max(1, divisor);
}
```

The scheduler is instantiated in `TensionServerTick`. The analysis claims divisor=1 (synchronous-equivalent). Verified correct: with divisor=1, `budget = ceil(N/1) = N`, and every epoch completes in a single slice on the boundary tick.

---

## 2. Pipeline (source-verified)

```
onBoundary(tick) [called every 5 server ticks]
  ├── collectLoadedIntegrationCandidates()     ← O(all loaded chunks)
  ├── captureImpulses(candidates)              ← O(N): consumes per-chunk impulses
  ├── captureExtent(candidates)                ← O(N): consumes pending block removals
  ├── captureAspect(candidates)                ← O(N × 9): 3×3 Moore neighbourhood lookup
  ├── captureEndogenous(candidates)            ← O(N): ecology provider per chunk
  ├── captureLocalTension(candidates)          ← O(N): per-chunk tension bias
  └── PreparedStep → backlog.addLast()
  └── beginNext() if active == null

runSlice(tick) [called each tick after boundary]
  ├── epoch.stage(budget, computeNext)         ← O(budget): substrate integration
  └── if epoch.isComplete(): commitActive(tick)
        ├── epoch.commit(install)              ← O(staged): write states back
        ├── data.publishEpochSnapshotFromScheduler() ← O(staged): snapshot publication
        └── beginNext() if backlog not empty
```

---

## 3. What "Bounded" Actually Means Here

With divisor=1 and N candidates, the entire integration runs in one slice. The analysis correctly identifies that "the scheduler architecture exists but its production configuration is synchronous-equivalent."

This is true. The scheduler is not currently spreading work across multiple ticks. The claim that it provides "bounded work per tick" is only true if divisor > 1, which it is not in production.

However, the boundary operations (`onBoundary`) remain O(N × 9) for aspect capture regardless of divisor. Even with divisor=100, aspect capture runs every 5 ticks for all N chunks. This is the unbounded-work-on-boundary concern the external analysis raises.

---

## 4. Specific Workload Calls on Boundary

```java
private Map<ChunkPos, Double> captureAspect(List<ChunkPos> candidates) {
    Map<ChunkPos, Double> map = new HashMap<>();
    for (ChunkPos pos : candidates) {
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                ChunkPos p = new ChunkPos(pos.x + dx, pos.z + dz);
                map.computeIfAbsent(p, this::meanExposureOf);
            }
        }
    }
    return map;
}
```

This visits up to 9 unique positions per candidate (with overlap). For N candidates, worst-case is O(9N) map lookups. `meanExposureOf` reads `data.getModalState(pos)` — an in-memory lookup.

For 64 chunks: ≈ 576 map lookups. At 20 TPS / 5-tick cadence: 4 times per second. This is bounded in practice for a small number of regions but would scale poorly.

The external analysis is correct that this is not genuinely bounded: calling it "O(N)" with divisor=1 and a small N is fine, but the architecture does not prevent O(N) on-boundary work from increasing proportionally with world size.

---

## 5. Backlog Behavior

The backlog is designed for cases where divisor > 1 and an epoch spans multiple ticks. With divisor=1, the backlog never accumulates more than 1 pending step (the current active epoch). `maxBacklogDepth` observable confirms this.

`abortForShutdown()` aborts the active epoch and clears the backlog. Partial state is never published — `publishEpochSnapshotFromScheduler` runs only after a successful commit.

---

## 6. Pending Work at Shutdown (S4-D gap)

`abortForShutdown()` is called on `SERVER_STOPPING`. The last published snapshot state is unaffected. Uncommitted epoch work (between `onBoundary` and `commitActive`) is discarded — it was never published and is therefore never stale.

However, the **disturbance bus** may have pending packets that were never delivered because the server stopped mid-tick. These are persisted in `RegionPersistentState` and will be replayed on restart via `replayPending()`. So pending disturbance survives restart correctly.

The concern about "pending work at shutdown" is primarily about whether integration state can be corrupted — it cannot, because the epoch commit is atomic relative to publication.

---

## 7. Classification

| Issue | Classification |
|-------|----------------|
| divisor=1 means synchronous-equivalent | **Confirmed fact** — not a defect, but means no work spreading |
| `onBoundary` O(N×9) aspect capture | **Architecture concern** — unbounded with world size; not currently a problem at campaign scale |
| Backlog accumulation | ✅ Not an issue with divisor=1 |
| Atomic publish (no partial state) | ✅ Correctly implemented |
| Shutdown abort | ✅ Correctly implemented; pending disturbance survives via bus |
| Scheduler lifecycle evidence (S4-F) | Test/observability gap — no live validation of epoch commit/backlog at load |

---

## 8. Recommendation

The scheduler's bounded-work claim is currently only partially true: slicing is bounded (divisor controls it) but boundary capture is not. For the current campaign scale (small number of regions, ≤64 chunks), this is not a practical problem. If the system is intended to run at large scale (hundreds of regions), `captureAspect` and `captureEndogenous` need their own budget mechanism.

Do not change divisor from 1 without first profiling what `runSlice` actually costs per tick at target scale — the synchronous-equivalent behavior is correct and predictable. Increasing divisor risks introducing latency between disturbance input and substrate response.

**Confidence: HIGH** — all scheduler internals verified from source; claims about bounded work are qualified correctly.
