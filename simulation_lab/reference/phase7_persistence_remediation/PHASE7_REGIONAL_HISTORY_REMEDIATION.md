# PHASE 7 REGIONAL HISTORY REMEDIATION

**Defect addressed:** FND-15 — four `RegionHistory` counters had no callers. Only `treesCut` and
`blocksMined` were recorded. `animalsKilled`, `cropsHarvested`, `firesStarted` and `structuresBuilt`
were dead fields.

**Disposition:** `animalsKilled` and `cropsHarvested` are now wired to events with unambiguous
semantics. `firesStarted` and `structuresBuilt` remain deliberately unsupported. Regional history
itself remains in-memory and is **not** claimed to survive save/reload.

---

## 1. Counters and dispositions

| Counter | Event source | Disposition | Exactly-once basis |
|---|---|---|---|
| `treesCut` | Player log break, with existing tree dedup | Implemented (pre-existing) | One accepted tree-cut event |
| `blocksMined` | Player non-log block break | Implemented (pre-existing) | One accepted mining event |
| `animalsKilled` | `ServerLivingEntityEvents.AFTER_DEATH` for `AnimalEntity` killed by a `ServerPlayerEntity` | **Implemented Phase 7** | One protocol death event per entity |
| `cropsHarvested` | Mature vanilla `CropBlock` broken through `PlayerBlockBreakEvents.AFTER` | **Implemented Phase 7** | One player block-break event per block |
| `firesStarted` | None established | **Unsupported** | No production fire-origin event exists |
| `structuresBuilt` | None established | **Unsupported** | Placement events do not distinguish player structures from bulk/terrain placement |

`RegionHistory` still exposes `recordFireStarted()` and `recordStructureBuilt()`, but nothing calls
them. `RegionHistoryCounterTest.unsupportedCountersRemainZero` asserts they stay zero. Wiring them to
an unrelated event would fabricate semantics and was explicitly avoided.

---

## 2. Implementation

### 2.1 History keyed by stable identity

`RegionEcologyManager` previously keyed history by `region.getId()`. Phase 7 keys it by
`region.getIdentityId()` (`RegionEcologyManager.java:108-125`). This is what makes a split sibling
receive a fresh zero history instead of aliasing the predecessor's counts.

`recordHistory(...)` resolves the region for the event chunk and records into that region's identity:

```text
recordHistory(world, pos, recorder)
  -> RegionManager.getRegionForChunk(world, new ChunkPos(pos))
  -> getOrCreateHistory(region.getIdentityId(), tickCounter)
  -> recorder.accept(history)
```

### 2.2 Animal kill wiring

`src/main/java/com/utdmod/event/TensionEvents.java:157-206`

The existing `AFTER_DEATH` handler:

1. ignores client worlds;
2. handles player death separately and returns;
3. ignores deaths not caused by a `ServerPlayerEntity`;
4. applies the existing combat perturbation;
5. if the entity is an `AnimalEntity`, calls `recordAnimalKilled` **once** for that death;
6. emits the existing combat trace.

Passive animals only; hostile mobs and non-player kills do not increment the counter.

### 2.3 Crop harvest wiring

`src/main/java/com/utdmod/event/TensionEvents.java:130-134`

After the player block-break event processes the block:

```java
if (state.getBlock() instanceof CropBlock crop && crop.isMature(state)) {
    RegionEcologyManager.recordCropHarvested(sw, pos);
}
```

Only a mature vanilla `CropBlock` break is a harvest. Breaking an immature crop, a non-crop block, or
a crop through a non-player path does not increment the counter.

### 2.4 Existing counters preserved

`recordMiningHistory(...)` continues to distinguish tree cuts from other mined blocks. The existing
tree-cut deduplication window in `TensionEvents` is preserved; Phase 7 did not rewrite it.

---

## 3. Retired identity caches

`RegionEcologyManager.java:76-86,132-148,261-272`

Transient maps:

- `stressByRegion`
- `historyByRegion`
- `previousStateByRegion`
- `lowTensionTicksByRegion`
- `lastSeenTickByIdentity`

Policy:

- `IDENTITY_CACHE_RETENTION_TICKS = 6000` (~5 minutes at 20 TPS).
- Every live identity is marked seen on each refresh.
- An identity absent for **less than or equal to** the grace window keeps its caches, so a
  temporarily unloaded region can resume.
- An identity absent for **more than** the grace window is evicted from all transient maps.
- Eviction is separate from durable history. `RegionHistory` has no NBT codec and no world owner, so
  there is no durable history to delete.
- An evicted identity is never reassigned; the allocator is monotonic.
- A new identity starts with zero history and does not inherit the evicted state.

The eviction pass runs in the existing every-200-tick ecology summary block, not on every tick.

---

## 4. Persistence status

**Regional history is transient.** `RegionHistory` is a plain in-memory object owned by a static map
in `RegionEcologyManager`. It is not serialized by `ChunkTensionData`, has no `PersistentState`
owner, and is lost on process exit.

This report does **not** claim that counters survive save/reload or restart. That remains capability
gap FND-18. The cache lifecycle work bounds memory growth; it does not create durability.

Ecology registration remains disabled in `UTDMod`; `RegionEcologyManager` is not activated by this
Phase 7 work.

---

## 5. Tests

### 5.1 `src/test/java/com/utdmod/ecology/RegionHistoryCounterTest.java` — 7 tests

| Test | Assertion |
|---|---|
| `animalKillIncrementsExactlyOnceAndNothingElse` | +1 animal, all other counters unchanged |
| `cropHarvestIncrementsExactlyOnceAndNothingElse` | +1 crop, all other counters unchanged |
| `treeCutAndBlockMinedRemainDistinct` | Existing counters not conflated |
| `unsupportedCountersRemainZero` | Fire/structure counters remain unsupported |
| `countersAreIndependentPerIdentity` | Per-identity isolation |
| `copyPreservesCountersForExplicitLineage` | Explicit copy preserves all counters and age |
| `identityTransitionDoesNotTransferCountsToFreshSibling` | Split sibling starts at zero |

Scope note: these tests exercise counter/identity semantics directly. They do not simulate a
Minecraft death or crop-break event; the event registration itself is structurally inspected.

### 5.2 `src/test/java/com/utdmod/ecology/RegionEcologyCacheLifecycleTest.java` — 5 tests

| Test | Assertion |
|---|---|
| `temporaryAbsenceRetainsCachesWithinGrace` | Grace retains history; returning identity resumes |
| `permanentRetirementEvictsTransientCaches` | Absence beyond grace evicts |
| `liveIdentitiesAreNeverEvicted` | Live identity survives arbitrarily long |
| `evictedStateIsNotReassignedToANewIdentity` | Fresh identity starts at zero |
| `repeatedLifecycleTransitionsRemainBoundedAndSafe` | 50 absence/return cycles remain stable; final retirement evicts |

Targeted execution: **12 tests, 0 failures**.

---

## 6. Status

| Aspect | Status |
|---|---|
| `animalsKilled` wired exactly once | **Implemented / Unit-tested**; event source structurally inspected |
| `cropsHarvested` wired exactly once | **Implemented / Unit-tested**; event source structurally inspected |
| `firesStarted` explicitly unsupported | **Documented / Unit-tested** |
| `structuresBuilt` explicitly unsupported | **Documented / Unit-tested** |
| History keyed by stable identity | **Implemented / Unit-tested** |
| Split sibling does not inherit counters | **Implemented / Unit-tested** |
| Retired transient caches evicted after grace | **Implemented / Unit-tested** |
| Live identities never evicted | **Implemented / Unit-tested** |
| Durable regional history across restart | **Not implemented / Not verified** |
| Live event firing in Minecraft | **Blocked — no authorized runtime session** |

---

## 7. Remaining questions

1. **Durable history design.** Should `RegionHistory` become a world-level `PersistentState` keyed by
   durable regional identity? Phase 7 did not add this architecture.
2. **Identity durability interacts with history durability.** Persisting history without persisting
   identity would re-key history on every restart; persisting identity is the prerequisite.
3. **Fire and structure semantics.** A trustworthy `firesStarted` source must distinguish player
   ignition from natural spread. A trustworthy `structuresBuilt` source must distinguish deliberate
   player builds from bulk placement, terrain decoration and actuator mutations. Neither exists.
4. **Live event verification.** The exact once-per-event behaviour under Minecraft's event ordering,
   cancelled breaks, fake players, and multi-block crop breaks requires an authorized runtime test.
