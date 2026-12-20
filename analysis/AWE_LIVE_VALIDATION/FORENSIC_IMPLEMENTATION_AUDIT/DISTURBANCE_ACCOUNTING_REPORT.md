# DISTURBANCE_ACCOUNTING_REPORT.md
## UTD Forensic Implementation Audit — Disturbance Accounting

---

## 1. Claim: "Packet bus missing, described only in Milestone 1"

**Finding: FALSE.**

`DisturbanceBus.java` is a 961-line fully implemented production class. It includes:
- Dimension-aware `Key(world, chunkX, chunkZ)` identity
- Monotonic per-chunk `sequence` from `FIRST_SEQUENCE=1`
- Independent `regionalThrough` and `localThrough` acknowledgement marks
- Energy accounting: `acceptedEnergy`, `appliedEnergy`, `retiredEnergy`, `lostEnergy`
- Energy invariant check: `accepted = pending + applied + lost`
- Compaction (merge adjacent same-type runs) and overflow drop with explicit loss accounting
- Full NBT serialization/deserialization with corrupt-record handling
- Cap: `MAX_PENDING_CHUNKS=4096`, `MAX_PACKETS_PER_CHUNK=64`, `MAX_DRAIN_PER_CALL=256`

This class is embedded in `RegionPersistentState` for durable persistence and falls back to a process-local instance for headless harnesses.

---

## 2. Pre-Region Event Delivery (source-verified)

File: `RegionEcologyManager.recordHistory()` and `pump()`

```java
// Accept always (regardless of whether a region exists):
DisturbanceBus.Packet accepted = bus.accept(key, tick, type, type.weight()/REFERENCE, true);

Region region = RegionManager.getRegionForChunk(world, chunk);
pump(world, bus, key, region, tick);
```

`pump()`:
```java
if (region != null) {
    bus.applyRegional(key, packet -> applyRegionalPacket(...));
} else {
    bus.applyRegional(key, null);  // null applier stops at first responsible packet
}
bus.applyLocal(key, packet -> applyLocalPacket(...));
bus.retire(key);
```

When `region == null`:
- Regional consumer: `applyRegional(key, null)` — the bus implementation stops at the first `regionalCounter=true` packet rather than advancing the mark. The packet **stays pending**.
- Local consumer: `applyLocal` — delivers to the chunk's `LocalEcologyState` regardless of region.

This means a chunk can accumulate disturbance in its local ecology state before it belongs to any region. When a region later claims the chunk, `replayPending()` delivers the pending packets to the regional counter.

**Verdict**: Pre-region disturbance is not lost. It is deferred for the regional consumer and immediately delivered to the local consumer. This satisfies the Milestone 1 requirement.

---

## 3. Replay on Region Formation (source-verified)

```java
public static int replayPending(MinecraftServer server) {
    for (DisturbanceBus.Key key : bus.pendingKeys()) {
        Region region = RegionManager.getRegionForChunk(world, chunk);
        if (region != null) {
            ensureRegionalBaseline(region.getIdentityId(), tick);
            handled += bus.applyRegional(key, packet -> applyRegionalPacket(...));
        } else {
            handled += bus.applyRegional(key, null);
        }
        handled += bus.applyLocal(key, packet -> applyLocalPacket(...));
        bus.retire(key);
    }
}
```

`replayPending` is called after each committed epoch snapshot. Any packet that was pending because no region existed is delivered when the region forms.

---

## 4. Duplicate Prevention (source-verified)

In `DisturbanceBus.accept()`:
```java
if (containsSequence(key, sequence)) {
    duplicates++;
    return null;
}
```

Each sequence is monotonic and never reused. The `containsSequence` scan checks the pending queue before issuing a new sequence. After a restore from NBT, the allocator is advanced past the highest known sequence.

---

## 5. Persistence Across Restart (source-verified)

`RegionPersistentState` embeds the bus in `utd_region_state.dat`. `DisturbanceBus.toNbt()` serializes all pending packets, acks, sequence allocators and energy ledgers. `fromNbt()` restores them with explicit corruption guards (`corruptDropped` counter). Session-scoped tick counters are not used for bus identity — world simulation time is used for `worldTick` in packets.

---

## 6. Dimension Isolation (source-verified)

`DisturbanceBus.Key` includes the world registry key string (e.g., `minecraft:overworld`). Two chunks in different dimensions cannot share a key. `worldForKey()` resolves the correct `ServerWorld` for each pending packet by dimension ID.

---

## 7. Energy Invariant

```
accepted = not-yet-applied-pending + applied + lost
```

Checked by `energyInvariantGlobalMismatch()`. Overflow drops move energy explicitly to `lostEnergy` rather than silently discarding it.

---

## 8. Confirmed Correctness

The external analysis states: "The current public source returns immediately when a typed disturbance arrives in a chunk without an associated region. It does not show the pending-disturbance packet bus described in the December 4 Milestone 1 report."

This was true of `main` branch but is **not true** of `defect-correction-baseline`. The bus is fully implemented and the pre-region pending path works as described.

---

## 9. Genuine Gaps (not defects — test coverage gaps)

| Gap | Classification |
|-----|---------------|
| Region split/merge bus behavior | Test gap — not exercised |
| Queue bounds with 4096 chunks simultaneously pending | Test gap — not exercised at scale |
| Bus persistence across actual server restart (live) | Observability gap — only headless persistence tested |

---

## Confidence: HIGH — DisturbanceBus fully implemented, pre-region delivery correct, replay functional
