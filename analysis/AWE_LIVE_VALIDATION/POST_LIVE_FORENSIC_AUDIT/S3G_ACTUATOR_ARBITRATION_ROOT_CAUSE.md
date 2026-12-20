# S3G_ACTUATOR_ARBITRATION_ROOT_CAUSE.md
## Post-Live Forensic Audit — S3-G Actuator Arbitration

---

## 1. What the Evidence Establishes

### 1.1 S3-G window (ticks 29,346–34,499)

From `s3g_post_and_mutation_analysis.txt`:
```
total in-window records: 376 at 376 distinct positions
COVER_PLACEMENT 179 | ORE_PLACEMENT 172 | FRONTIER_MARKER 18 | ROAD_WEAR 6 | SETTLEMENT_MARKER 1
positions mutated >1 time: 0
positions with >1 category: 0
max flips at one position: 0
```

This window was clean. Zero toggles, zero structure mutations, zero exceptions.

**What passed**: Structure safety (18/18 wool intact), no toggling within this window, no exceptions.

**What failed**: 4 of 8 actuator families fired (`resource_regen`, `grass_wear`, `ecological_veg`, `settlement`). `mob_behavior`, `village`, `weather`, `particle_visual` did not fire.

### 1.2 Full-run overlap analysis (ticks 0–end)

From `s3c_overlap_toggle_analysis.txt`, full run:
```
8 positions with BOTH GROUND_RESTORATION and ROAD_WEAR
Category toggling distribution: {1: 8, 2: 7}
```

**8 confirmed conflict positions**. The two most severe examples:

**Position (13, 68, -12)** — 5 mutations:
```
46290 ROAD_WEAR    grass_block → dirt
48290 ROAD_WEAR    grass_block → dirt  (note: grass_block again = restoration already happened)
50850 ROAD_WEAR    grass_block → dirt
51028 GROUND_RESTORATION  dirt → grass_block
51050 ROAD_WEAR    grass_block → dirt
```

**Position (10, 69, -6)** — 5 mutations:
```
46315 ROAD_WEAR    grass_block → dirt
46955 ROAD_WEAR    grass_block → dirt
47995 ROAD_WEAR    grass_block → dirt
50808 GROUND_RESTORATION  dirt → grass_block
50835 ROAD_WEAR    grass_block → dirt
```

The pattern is consistent: road wear converts grass to dirt multiple times; ecology restores dirt to grass; road wear immediately re-converts the restored grass to dirt within 15–27 ticks.

---

## 2. Why Both Actuators Modified the Same Positions

### 2.1 The source-level permission

From `TerrainMutationSafety.java`:
```java
// DIRT and COARSE_DIRT are transitional materials produced by BOTH systems
// (road wear and ecological bare ground). Either may reclaim them without erasing
// the other's persisted state: the road's durable-wear ledger and the ecological
// unit state are independent
```

This comment is the explicit statement of the design: **both systems are permitted to reclaim transitional soil**. `DIRT_PATH` is protected (`isRoadSurface()` returns true); `DIRT` and `COARSE_DIRT` are not. No ownership, priority, or cooldown check is shared between the two systems.

### 2.2 The execution path

**Road wear path** (`GrassWearActuator` → `SpatialBehaviorHelper.wearColumnTo`):
- Reads current block; if `GRASS_BLOCK`, writes `DIRT` or `DIRT_PATH` based on `RoadWearModel.compositionFor()`
- No check against ecological restoration state
- Re-runs every region-step cadence as long as `SpatialTrafficLedger` cell has wear

**Ecology restoration path** (`RegionEcologyManager.applyGrowing/applyRecovery` → `TerrainMutationSafety.restoreGroundToGrass`):
- Reads current block; if `isRecoverableGround()` = `DIRT` or `COARSE_DIRT`, writes `GRASS_BLOCK`
- No check against road durable-wear state
- Re-runs every region-step as long as succession state is in recovery/growing

Both read-then-write immediately before writing (TOCTOU guards), but they run on the same server thread at different cadence points and neither consults the other's state.

### 2.3 The timing pattern

The 27-tick gap between GROUND_RESTORATION at tick 50,808 and ROAD_WEAR at 50,835 for position (10,69,-6) corresponds to:
- Ecology step runs (restores DIRT → GRASS_BLOCK)
- Road wear runs ≈27 ticks later (converts fresh GRASS_BLOCK → DIRT again)
- Next ecology step runs (restores again)

The `SpatialTrafficLedger` for chunk (0,-1) at tick 48,627 shows cells 7, 10, 11, 14 as `INITIAL_WEAR` or `ESTABLISHED_TRAIL` with durableWear values 18.756–31.377. These cells contain the toggled positions. The road wear system sees an active durable wear claim; the ecology system sees a succession state in recovery/growing. Neither knows the other exists for this column.

---

## 3. Evaluation of Decision D1 Policy

**D1**: Ecology restoration skips ground write when `SpatialTrafficLedger` cell for the position has `durableWear > 0` (or owner-specified threshold).

| Question | Answer |
|----------|--------|
| Can existing `SpatialTrafficLedger` represent the durable-wear claim? | **Yes** — `getDurableWear(cellIndex)` exists, persisted in `ChunkTensionData` NBT, survives reload |
| Is decay behavior sufficient? | **Yes** — durable wear decays by spatial-wear half-life; when it reaches `WEAR_PRUNE_EPSILON`/zero, claim expires and ecology becomes eligible again |
| Can restoration check the claim before mutation? | **Yes** — `ChunkTensionData.getServerState(world).getSpatialTraffic(chunkPos)` retrieves the ledger; `SpatialTrafficLedger.cellIndexAt(x, z)` maps position to cell; `getDurableWear(index)` reads the claim |
| Is the policy deterministic across reloads? | **Yes** — `durableWear` is persisted |
| Can two actuators race within the same tick? | **No** — both run on the server thread; the claim check is a synchronous read-before-write |
| Does the policy risk permanently suppressing ecological restoration? | **No** — durableWear decays; abandoned road surfaces are reclaimed when wear drops below threshold |
| What happens when durable wear expires? | Ecology becomes eligible to restore; this is the correct recovery behavior |
| Does D1 require new persisted fields? | **No** — reuses existing `durableWear` from `SpatialTrafficLedger` |

**D1 is technically sound and implementable with minimal changes.**

---

## 4. Exact Implementation Plan for D1

Three production files, no new persistence schema:

**1. `TerrainMutationSafety.java`** — add one predicate:
```java
public static boolean isRoadClaimedAt(ServerWorld world, BlockPos pos) {
    if (world == null || pos == null) return false;
    ChunkPos chunk = new ChunkPos(pos);
    SpatialTrafficLedger ledger = 
        com.utdmod.tension.ChunkTensionData.getServerState(world).getSpatialTraffic(chunk);
    if (ledger == null) return false;
    int index = SpatialTrafficLedger.cellIndexAt(pos.getX(), pos.getZ());
    return ledger.getDurableWear(index) > 0.0;  // threshold configurable by owner
}
```

**2. `TerrainMutationSafety.restoreGroundToGrass(ServerWorld, BlockPos)`** — add claim check:
```java
public static boolean restoreGroundToGrass(ServerWorld world, BlockPos pos) {
    if (!isRecoverableGround(world.getBlockState(pos).getBlock())) return false;
    if (isRoadClaimedAt(world, pos)) return false;  // ADD THIS
    // ... existing write path
}
```

**3. No changes to `GrassWearActuator`** — road wear retains full write authority.

This change affects 3 existing call sites in `RegionEcologyManager` (`applyRecoveryStage`, `applyGrowing`, `applyRecovery`) all of which call `TerrainMutationSafety.restoreGroundToGrass()`, so the fix is centralised.

**Required tests before implementation**:
1. Headless: `durableWear == 0` → restoration permitted  
2. Headless: `durableWear > 0` → restoration rejected  
3. Headless: `DIRT_PATH` unchanged (existing test coverage)  
4. Both call orders: road-then-ecology and ecology-then-road, no toggling after claim active  
5. Persistence: claim survives NBT round-trip  
6. Expiry: after durableWear decay to 0, restoration permitted again  
7. Full suite including `TerrainSystemIntegrationTest`, `SpatialRoadWearTest`

---

## 5. S3-G Acceptance Verdict

| Criterion | Result |
|-----------|--------|
| Test structure intact after 5000 ticks | **PASS** — 18/18 wool, 0 structure mutations |
| No block toggling in the 5000-tick window | **PASS** — 0 toggled positions in this window |
| Each actuator fired at least once | **FAIL** — 4/8 families; mob/village/weather/particle_visual absent |
| No exceptions | **PASS** — 0 exceptions in window |
| No-toggling (globally) | **FAIL** — 8 positions toggled in full run; observed within S3-C window |
| Decision D arbitration implemented | **FAIL** — not yet implemented |

**Overall S3-G: FAIL.** Safety criterion passed strongly. Full acceptance blocked by incomplete actuator coverage and unimplemented Decision D.
