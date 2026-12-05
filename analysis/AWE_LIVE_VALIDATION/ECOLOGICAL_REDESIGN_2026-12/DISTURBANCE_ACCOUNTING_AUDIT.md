# Disturbance Accounting Audit — Delivery, Bounds, Persistence, Split/Merge

Status: **AUDIT** (read-only; no source changed)
Recorded: 2026-12-04
Scope: every path by which a player or integration event becomes ecological disturbance, and every
place where that accounting can lose, duplicate, mis-time, or mis-attribute an event.

Evidence tags: `[SOURCE]`, `[DERIVATION]`, `[OBSERVATION]`, `[DESIGN]`.

---

## 1. Causal map

`[SOURCE]`

```
typed vanilla event
  RegionEcologyManager.recordMiningHistory / recordAnimalKilled / recordCropHarvested / ...
        └─ recordHistory(world, pos, type, recorder)              :621
              ├─ region = RegionManager.getRegionForChunk(world, chunk)   :625
              ├─ if region == null → pendingDisturbances[chunk].add(packet)  :627-631
              └─ else:
                    ├─ getOrCreateHistory(regionId).<counter>++          :633-634
                    ├─ local.addDisturbance(weight/REFERENCE, type)      :635-637
                    ├─ drainPendingDisturbances(world, region, chunk)    :639
                    └─ telemetry                                        :640-650

integration boundary
  RegionEcologyManager.recordIntegrationDisturbance(world, chunk, magnitude)  :675
        ├─ region == null → pendingDisturbances[chunk].add(untyped packet)    :682-686
        └─ else:
              ├─ applyIntegrationDisturbance(local, magnitude)                :688-690
              └─ drainPendingDisturbancesLocal(region, chunk, local)          :692
```

Regional ladder consumption (`:1615-1619`):

```
current  = countSnapshot(history)
previous = lastCountersByRegion.put(regionId, current)
energy   = clamp(interpret(previous, current).total(), 0, MAX_PER_STEP)
```

Local ladder consumption (`:1731-1738`):

```
fresh      = local.consumeFreshDisturbance()
active     = fresh + gatedNeighbourPressure
SuccessionModel.update(local.succession(), active, localRecovery, simulationTick)
```

The two ladders therefore see disturbance through **different mechanisms**: the region through a
counter delta, the local unit through a one-shot accumulator. The audit below shows that these
mechanisms disagree in several reachable situations.

---

## 2. Defect catalogue

Severity: **H** = loses or duplicates ecological disturbance in normal play; **M** = wrong under
specific but reachable conditions; **L** = hygiene/observability.

### D-1 — Local ecology depends on region membership (H)

`[SOURCE]` `recordHistory` stamps the local unit only when `getRegionForChunk` returns non-null
(`:625-637`). If the chunk has no region, the event goes to the pending map (`:627-631`) and the
local unit is **not** updated at that moment. The pending entry is only drained later, and only when
another event occurs in the same chunk (`:639`, `:692`). There is no claim-time drain (D-2). So an
event that happens before a region forms can be invisible to the local ladder indefinitely, and a
region that forms later starts with a zero local history.

**Why it matters:** the local ladder is the one that drives per-chunk stage and visuals
(`:1737-1738`, `:1771-1775`). A disturbance in an unclaimed chunk is exactly the case where the
player sees the ground change but the model does not.

### D-2 — No claim-time drain (H)

`[SOURCE]` `RegionManager.applyCommittedRegions` builds new regions from committed components and
publishes them (`RegionManager.java:526-596`). It never calls `RegionEcologyManager` to drain
`pendingDisturbances` for the chunks that just became members. The only drains are event-triggered
(`RegionEcologyManager.java:639,692`). A pending event therefore waits for the *next* event in the
same chunk, not for the region claim.

**Why it matters:** the pending queue is supposed to be a bridge across the "no region yet" gap.
Without a claim hook it is a leak.

### D-3 — Pending tick is ignored (M)

`[SOURCE]` The packet stores `tick` (`:630`, `:685`) but the drain uses the current tick:

```
long tick = TensionServerTick.getTickCounter();   // :717
...
local.addDisturbance(energy, type);                // :734
```

The original event time is discarded. `SuccessionModel.degrade` records `lastDisturbanceTick` from
the step tick, not the event tick (`SuccessionModel.java:395`), so latency/recency logic sees the
drain time, not the event time.

### D-4 — LRU evicts whole chunk entries silently at 256 (H)

`[SOURCE]` `pendingDisturbances` is an access-order `LinkedHashMap` whose `removeEldestEntry`
returns `size() > PENDING_DISTURBANCE_CAPACITY` with `PENDING_DISTURBANCE_CAPACITY=256`
(`:193-199`). Eviction removes the **entire list** for the eldest chunk. There is no counter, log,
or telemetry. On a server with more than 256 unclaimed disturbed chunks, older disturbances vanish
without a trace.

### D-5 — Per-chunk list is unbounded (M)

`[SOURCE]` `entries` is an `ArrayList` (`:629`, `:684`) with no cap. A chunk that stays unclaimed
while receiving many events grows without bound. The 256-entry LRU bounds the *number of chunks*,
not the *number of packets per chunk*, so the total pending memory is unbounded.

### D-6 — Pending map is keyed by `ChunkPos` only, not by world (M)

`[SOURCE]` `Map<ChunkPos, List<PendingDisturbanceEntry>>` (`:193`). `ChunkPos` carries no dimension.
The same `(x,z)` in the Overworld and the Nether collides. On a multi-dimension server an event in
one dimension can be drained into a region in another dimension with the same chunk coordinates.

### D-7 — Integration path deliberately drops regional counters (M, documented)

`[SOURCE]` `recordIntegrationDisturbance` adds only to the local unit (`:688-690`) and never
increments a typed regional counter; the Javadoc says this is deliberate because the API carries a
magnitude, not a type (`:653-668`). Consequence: the **regional** ladder never sees companion
disturbances. If the regional ladder is the authoritative summary, the companion is invisible at
region scale.

### D-8 — Cross-path drain loses typed regional counters (H)

`[SOURCE]` Two drain functions both call `pendingDisturbances.remove(chunk)`:

- `drainPendingDisturbances` (`:714-736`) increments the typed regional counter **and** the local
  accumulator.
- `drainPendingDisturbancesLocal` (`:739-752`) only adds to the local accumulator.

If an integration event arrives in a chunk that has pending **typed** entries,
`recordIntegrationDisturbance` calls `drainPendingDisturbancesLocal` (`:692`), which removes the
typed entries and adds them to local but **does not increment the regional counters**. The reverse
case (a typed event draining untyped integration entries through `drainPendingDisturbances`) is
handled correctly: the `default` branch skips the regional counter by design and still adds the
entry to local. The defect is therefore one-directional: typed pending entries lose their regional
counter if the first drain after the claim is an integration event.

### D-9 — `LocalEcologyState.copy()` drops `lastDisturbanceTick` (M)

`[SOURCE]` `copy()` copies nine succession fields individually (`:195-203`) but never calls
`setLastDisturbanceTick`. Any code path that copies a local unit (spatial snapshot, tests, future
migration) loses the disturbance recency. `SuccessionState.copy()` does copy it, so the loss is
specific to the local wrapper.

### D-10 — `LocalEcologyState.fromNbt()` drops `lastDisturbanceTick` (M)

`[SOURCE]` `fromNbt` loads `SuccessionState.fromNbt` into `loaded` and then copies fields one by one
(`:255-264`), omitting `loaded.lastDisturbanceTick()`. So even though `SuccessionState.toNbt`
persists the key (`SuccessionState.java:214`), the local round-trip discards it. This is a real
persistence loss, not just an in-memory copy issue.

### D-11 — Split/merge transfers only age and maturity (H)

`[SOURCE]` `RegionManager.applyCommittedRegions` constructs each new `Region` with
`assignment.age()` and `assignment.maturity()` only (`RegionManager.java:541-553`). The ecological
caches (`historyByRegion`, `successionByRegion`, `stressByRegion`, `lowTensionTicksByRegion`,
`lastCountersByRegion`, …) are keyed by identity and are **not** transferred to the successor
identity. On a merge, the surviving identity inherits age/maturity but not history, succession,
stress, or low-tension progress. On a split, the new identity starts with empty caches.

### D-12 — New identity's first observation yields zero disturbance (M)

`[SOURCE]` `lastCountersByRegion.put(regionId, current)` returns `null` the first time
(`:1616`). `DisturbanceInterpreter.interpret(null, current)` returns `Breakdown.NONE`
(`DisturbanceInterpreter.java:136-139`). So the first region step after a merge, split, or restart
cannot see any disturbance, even if counters already carry it. The disturbance is not lost forever
(the next step uses the stored snapshot), but it is delayed by one region step (4 ticks) and, on
merge, the pre-merge counters are not carried into the new identity's baseline.

### D-13 — Session tick vs world time mixed (M)

`[SOURCE]` `recordHistory` stamps `TensionServerTick.getTickCounter()` (`:626`), the local step uses
`simulationTick` (`:1738`), `lastSuccessionUpdate` uses `tick` (`SuccessionModel.java:318`), and
weather uses `world.getTime()` (`RegionalWeatherCoordinator.java:122`). `LocalEcologyState` has a
`timeBase` migration for this exact hazard (`:286-294`), but the pending packet and
`lastDisturbanceTick` do not carry a time base. Comparing these values across a restart or across
the session/world offset (`35,985` ticks observed) is invalid.

### D-14 — No exactly-once identity for an event (H)

`[SOURCE]` There is no sequence number or idempotency key. If a packet is drained and the drain
path is retried (e.g. a later event re-enters the same chunk before the local accumulator is
consumed), the only protection is `remove(chunk)`, which is all-or-nothing and path-dependent. There
is no way to prove an event was applied exactly once.

---

## 3. Defect summary

| ID | Defect | Severity | Primary evidence |
|---|---|---|---|
| D-1 | Local ecology depends on region membership | H | `RegionEcologyManager.java:625-637` |
| D-2 | No claim-time drain | H | `RegionManager.java:526-596`; `RegionEcologyManager.java:639,692` |
| D-3 | Pending tick ignored | M | `:630,685,717,734` |
| D-4 | LRU evicts whole chunks at 256 silently | H | `:193-199` |
| D-5 | Per-chunk list unbounded | M | `:629,684` |
| D-6 | Pending key lacks world dimension | M | `:193` |
| D-7 | Integration path drops regional counters | M | `:653-693` |
| D-8 | Cross-path drain loses typed regional counters | H | `:714-752` |
| D-9 | `copy()` drops `lastDisturbanceTick` | M | `LocalEcologyState.java:193-211` |
| D-10 | `fromNbt()` drops `lastDisturbanceTick` | M | `LocalEcologyState.java:255-264` |
| D-11 | Split/merge transfers only age/maturity | H | `RegionManager.java:541-553` |
| D-12 | First observation yields zero disturbance | M | `RegionEcologyManager.java:1616`; `DisturbanceInterpreter.java:136-139` |
| D-13 | Session tick vs world time mixed | M | `:626,1738`; `SuccessionModel.java:318` |
| D-14 | No exactly-once identity | H | `:621-752` |

---

## 4. Exactly-once packet design

`[DESIGN]`

### 4.1 Packet

```
record DisturbancePacket(
    long        sequence,   // monotonic, assigned at accept
    long        worldTick,  // world.getTime() at the event
    RegistryKey<World> world,
    ChunkPos    chunk,
    EventType   type,       // nullable for integration boundary
    double      energy,     // weight/REFERENCE, clamped to [0, MAX_PER_STEP]
    boolean     regional    // true if the type maps to a regional counter
) {}
```

### 4.2 Accept

- Assign `sequence` from a single monotonic counter (per world or global).
- Normalize energy **once** at accept.
- Coalesce by `(world, chunk, type, worldTick)` up to a per-chunk cap; coalescing sums energy and
  keeps the maximum `worldTick`.
- Append to the per-chunk bounded queue.
- If the queue is full, drop the **oldest coalescible** packet and increment
  `disturbance_overflow_total{reason=queue_full}`; never silently drop.

### 4.3 Consume exactly once

- Each `(world, chunk)` stores a `consumedThroughSequence` high-water mark, persisted.
- A consumer may process a packet only if `packet.sequence > consumedThroughSequence`; after
  processing it advances the mark.
- Regional consumption and local consumption share the packet. The regional path increments the
  typed counter; the local path adds `energy` to the fresh accumulator. Both are idempotent under
  replay because of the sequence guard.

### 4.4 Claim-time drain

- Add an explicit hook in `RegionManager.applyCommittedRegions` after `publishRegions`:
  `RegionEcologyManager.onChunksClaimed(world, newlyOwnedChunks)`.
- The hook drains pending packets for those chunks into the new region's history **and** local
  units, exactly once, preserving `worldTick`.
- The hook must be bounded: process at most `MAX_CLAIM_DRAIN_PER_REFRESH` chunks per refresh and
  leave the remainder for the next refresh, with telemetry.

### 4.5 Bounds

| Structure | Bound | Overflow behaviour |
|---|---|---|
| Pending chunks | `MAX_PENDING_CHUNKS = 4096` | Evict least-recently-claimed chunk with `disturbance_overflow_total{reason=chunk_capacity}` |
| Packets per chunk | `MAX_PACKETS_PER_CHUNK = 64` | Coalesce same `(type,tick)`; else drop oldest with telemetry |
| Claim drain per refresh | `MAX_CLAIM_DRAIN_PER_REFRESH = 256` | Defer remainder |
| Local fresh accumulator | `MAX_PER_STEP = 2.0` | Existing clamp |

The current 256-chunk LRU is replaced by an explicit, observable capacity with a counter, not a
silent `removeEldestEntry`.

### 4.6 Persistence

- Persist `consumedThroughSequence` per `(world, chunk)`.
- Persist pending packets for unclaimed chunks (bounded), so a restart does not erase them.
- On load, replay packets with `sequence > consumedThroughSequence`; ignore older ones.
- Store `worldTick` and a `timeBase` marker so D-13 cannot silently compare clocks.

### 4.7 Split/merge rules

`[DESIGN]`

| Quantity | Kind | Rule |
|---|---|---|
| Six regional counters (`treesCut`, `blocksMined`, …) | extensive | Sum over predecessors. |
| `SuccessionState` `D`, `R`, `P`, `S_e`, `soilMaturity` | intensive | Area-weighted mean by predecessor chunk count. |
| `groundDisturbance` `H` | intensive | Area-weighted mean. |
| `lastDisturbanceTick` | recency | `max` over predecessors (most recent event wins). |
| `lowTensionTicks` | duration | `max` (conservative: do not reset recovery eligibility). |
| Pending packets | event | Move to the successor chunk queue; never duplicate. |
| Retired identities | identity | Never reused; caches pruned after retention (`:1522-1545`). |

A split assigns each predecessor's counters proportionally to the successor's share of predecessor
chunks (extensive), and copies the intensive state unchanged (all successors inherit the same
condition) until their own steps differentiate them.

---

## 5. Tests (production classes, not mocks only)

`[DESIGN]` These must run against `RegionEcologyManager`, `LocalEcologyState`, `SuccessionState`,
`RegionManager`, and `RegionPersistentState` directly.

| Test | Setup | Assertion |
|---|---|---|
| `pendingThenClaimDrainsOnce` | record event with no region; form region; claim | regional counter +1 and local fresh energy == event energy; second claim does nothing |
| `duplicateSequenceIsNoOp` | replay same packet twice | one counter increment, one local energy |
| `pendingTickPreserved` | event at tick `T`, claim at `T+100` | `lastDisturbanceTick == T`, not `T+100` |
| `queueOverflowIsCounted` | insert `MAX+1` packets | overflow counter increments; no silent loss |
| `perChunkCapCoalesces` | 100 same-type same-tick events | ≤ cap packets, energy sum preserved |
| `worldDimensionIsolation` | same `(x,z)` in two worlds | packets do not cross |
| `integrationTypedCrossPath` | typed pending + integration event | typed regional counter still increments |
| `copyPreservesLastDisturbanceTick` | `copy()` | value equal |
| `nbtRoundTripPreservesLastDisturbanceTick` | `toNbt`/`fromNbt` | value equal |
| `mergeSumsCountersAndWeightsIntensive` | merge two regions | counters sum; `D` is area-weighted; `lastDisturbanceTick` max |
| `splitPreservesLocalUnits` | split region | chunk-keyed local units survive |
| `firstObservationAfterMerge` | merge then step | pre-merge counters produce the correct delta, not zero |
| `clockBaseMismatchRejected` | session tick vs world tick | packet rejected/migrated, not compared |

Acceptance: all tests green on the implementation branch; the deployed baseline is expected to fail
D-1, D-2, D-4, D-8, D-10, D-11, D-14 by construction.

---

## 6. Conclusion

`[DERIVATION]` The accounting layer is not a single bug but a **structural split** between a
counter-delta regional path and a one-shot local path, with no shared event identity. The deployed
baseline loses disturbances on unclaimed chunks, on claim, on LRU eviction, on split/merge, and on
the local NBT round-trip; it can also lose typed regional counters through the cross-path drain.
The redesign must adopt the exactly-once packet and the claim hook before any ecological calibration
is meaningful, because otherwise the calibration would be fitting a lossy delivery channel.

---

## 7. References

- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java:193-199,621-752,1471-1545,1600-1767`
- `src/main/java/com/utdmod/ecology/LocalEcologyState.java:193-296`
- `src/main/java/com/utdmod/ecology/SuccessionState.java:205-299`
- `src/main/java/com/utdmod/ecology/DisturbanceInterpreter.java:136-157`
- `src/main/java/com/utdmod/core/RegionManager.java:526-615`
- `src/main/java/com/utdmod/core/RegionPersistentState.java`
- `analysis/AWE_LIVE_VALIDATION/S3B_ARCHITECTURAL_REACHABILITY_AUDIT/AUDIT_REPORT.md`
