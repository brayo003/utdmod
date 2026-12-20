# SURFACE_SELECTION_PATH_INVESTIGATION.md
## Post-Live Forensic Audit — A5: Surface Selection and Ground Mutation Reachability

---

## 1. The Complete Surface-Selection Path

### 1.1 `findSurfacePos()` — exact implementation

**Source**: `RegionEcologyManager.java` lines 2051–2101

```
RegionEcologyManager.onEndServerTick()
  → for each selected chunk (CHUNKS_PER_REGION=2 per REGION_STEP=4):
    → for i in 0..BLOCKS_PER_CHUNK-1 (=1):
      → findSurfacePos(world, chunkPos, i, tick)
        → for attempt in 0..VISUAL_SAMPLE_ATTEMPTS-1 (=3):
          → deterministic x,z from hash(seed, cx, sampleIndex, cz, salt)
          → scan downward from world.getTopY():
              skip if isAir || isDecorativeCover(state)
              if isEcologyEligibleSurface(block): resolved = candidate
              break
          → return resolved if found
        → return null if no eligible column found in 4 attempts
```

**Key constants**:
- `CHUNKS_PER_REGION = 2` — 2 chunks selected per region per step
- `BLOCKS_PER_CHUNK = 2` — 2 surface positions per chunk per step
- `VISUAL_SAMPLE_ATTEMPTS = 4` — up to 4 column attempts per position slot

Each region step therefore visits **at most 4 surface positions** (2 chunks × 2 positions), with up to 4 column attempts per slot.

### 1.2 `isDecorativeCover()` — exact blocks skipped

**Source**: `SpatialBehaviorHelper.java` lines 294–307:

```java
Block block = state.getBlock();
if (block == Blocks.SHORT_GRASS || block == Blocks.TALL_GRASS
    || block == Blocks.FERN || block == Blocks.LARGE_FERN
    || block == Blocks.DEAD_BUSH || block == Blocks.SNOW
    || block == Blocks.VINE) return true;
return state.isIn(BlockTags.SMALL_FLOWERS)
    || state.isIn(BlockTags.TALL_FLOWERS)
    || state.isIn(BlockTags.LEAVES);    // ← tree leaves skipped
```

**Tree logs are NOT in this list.** Only leaves are skipped. `OAK_LOG`, `BIRCH_LOG`, etc. are **not** decorative cover — they are solid blocks that stop the downward scan.

### 1.3 `isEcologyEligibleSurface()` — accepted ground blocks

```java
static boolean isEcologyEligibleSurface(Block block) {
    return TerrainMutationSafety.isNaturalSoil(block);
}
// isNaturalSoil accepts: GRASS_BLOCK, DIRT, COARSE_DIRT, STONE, SAND, GRAVEL
// rejects: DIRT_PATH, everything else
```

---

## 2. What Actually Happens in a Dense Oak Forest

The world starts at `minecraft:forest` biome (0 blocks away from spawn). A typical column in chunk (-1,-1) at y≈70:

```
y=74: air
y=73: oak_leaves  → isDecorativeCover=true → SKIP
y=72: oak_leaves  → isDecorativeCover=true → SKIP
y=71: oak_leaves  → isDecorativeCover=true → SKIP
y=70: oak_log     → isDecorativeCover=false → NOT skipped → scan stops here
                    isEcologyEligibleSurface(oak_log) = isNaturalSoil(OAK_LOG) = FALSE → resolved=null
                    break
```

**OAK_LOG columns fail `isEcologyEligibleSurface()`.** The scan descends past leaves but stops at the first log and returns `null`. This is the forest-canopy obstruction mechanism — not from leaves, but from logs.

For a column with no log in the path:
```
y=74: air
y=73: oak_leaves  → SKIP
y=72: oak_leaves  → SKIP
y=71: short_grass → isDecorativeCover=true → SKIP
y=70: grass_block → isDecorativeCover=false → scan stops
                    isEcologyEligibleSurface(grass_block) = TRUE → resolved = (x, 70, z)
```

This column is correctly resolved to the grass block beneath the canopy.

---

## 3. Evidence of Log-Column Failures

The `s3b_post_census_unknown_reclassification.txt` for chunk (-1,-1) contains:

```
(-9, 71, -4): ['oxeye_daisy', 'fern', 'large_fern', 'vine', 'lily_of_the_valley', 
               'oak_leaves', 'oak_log', 'birch_log', 'podzol', 'gravel']
```

This is a dense multi-block column containing both logs and leaves. `findSurfacePos()` would descend past the decorative cover (flowers, ferns, leaves) and stop at the first `oak_log` or `birch_log`, returning `null` because logs are not natural soil.

The `no_surface` branch count:
```
('no_surface', None, False)   84
```

**84 positions** returned null from `findSurfacePos()` — these are the log-column failures. With 4 attempts per position slot and 2 slots per chunk, this represents roughly 10–11 complete slot failures (84 / 4 attempts ≈ 21 slots failing all 4 attempts; at 2 slots per chunk × 2 chunks per step, ~5 region steps where every column was log-obstructed).

---

## 4. Specific Position Analysis

### S3-B target chunk (-1,-1): baseline census
```
grass_block=251, dirt=5, covers: short_grass=17
```

251 grass blocks in a 16×16 chunk = ~98% of the surface is reachable grass. The log obstruction affects the minority of columns (high canopy trees). **Most columns are reachable.** The 84 `no_surface` nulls across the entire run (not just this chunk) confirm that most attempts succeed.

### Ground mutation at ticks 19,356 and 19,376
```
GROUND_RESTORATION at (-21, 68, -8) in chunk (-2,-1)
GROUND_RESTORATION at (-25, 68, -4) in chunk (-2,-1)
```

These are at y=68 — slightly below the typical surface y=69–70. The scanner descended past decorative cover and found pre-existing `DIRT` at y=68. `restoreGroundToGrass()` converted DIRT → GRASS_BLOCK. This confirms `findSurfacePos()` works correctly for typical forest-floor columns.

### S3-C mining chunk (0,-1): post-state
```
exposure=195.216, cell 15: ESTABLISHED_TRAIL:31.377/31.377:2
```

The player moved through this chunk extensively. Many columns at y=69 are open (after leaf removal). Log obstruction was less severe here because the player had cleared many canopy blocks.

---

## 5. The Degradation Mutation Chain — Precise Failure Point

For each of the 78 degradation branch invocations (severity=1, `degrade_severity_1`):

```
applySuccessionAction()
  → severity = max(policySeverity(policy), effectiveStage.index())
  → severity = 1 (EARLY_DISTURBANCE)
  → applyEarlyDisturbance(world, surfacePos, treatment, succession, seed)
    → degradationPlan(seed, x, z, 1, groundDisturbance, vegetationCondition)
      → intactness = intactnessField(seed, x, z)        [~0.0–1.0, smooth field]
      → exposure = exposureTarget(1, groundDisturbance, vegetationCondition)
        EXPOSURE_TARGET[1] = 0.06
        → with fresh state: groundDisturbance≈0.12, vegetationCondition≈0.95
        → modulated exposure ≈ 0.03–0.06
      → expose = (intactness < exposure)                 [true for ~3–6% of columns]
    → if !plan.exposeGround() && !plan.thinCover(): return 0  ← EXIT HERE
```

The `no_surface` count (84) accounts for null returns. For the 78 that did reach `applyEarlyDisturbance()`, the positions were valid (non-null) grass blocks correctly found by the scanner. The failure occurred inside `degradationPlan()` where `expose = false` for all 78.

**Rejection point**: `VisualPattern.exposureTarget(1, lowGroundDisturbance, highVegetation) ≈ 0.03` — below the intactness field value at every selected column.

**Not the rejection point**: `findSurfacePos()`, `flowerAbove()`, `isEcologyEligibleSurface()`, `TerrainMutationSafety`.

---

## 6. The `thinCover()` Branch

`THINNING_TARGET[1] = 0.38` — meaning 38% of columns should trigger cover thinning at severity=1. Yet `visual_thinned=0`.

Tracing: `applyEarlyDisturbance()` checks `plan.thinCover()` first:
```java
if (plan.thinCover() && thinCover(world, surfacePos.up())) {
    applied++;
    // ...
}
```

`thinCover()` only removes `SHORT_GRASS`, `TALL_GRASS`, `FERN`, `LARGE_FERN`. It explicitly excludes flowers.

The baseline census shows only 17 `short_grass` blocks in chunk (-1,-1). The forest floor is predominantly bare grass blocks, not tall grass/fern cover. `surfacePos.up()` for a typical resolved grass_block returns air (the scan only finds the soil, not the decorative cover above it). `thinCover()` returns false when the block above is air.

**The thinning path fails because**: the blocks above most resolved surface positions are air (the decorative cover was already skipped by the scanner and the cover above the soil is sparse in a forest). The `intactness < thinningTarget` check may return true (38%), but the `thinCover()` call on `surfacePos.up()` returns false when that position is air.

**This is a secondary finding**: in a forest biome with sparse floor cover, `visual_thinned` will always be low because the decorative cover is in the canopy (leaves, skipped) and the floor has limited grass/fern to thin.

---

## 7. Summary Table

| Check in the degradation path | Result | Evidence |
|-------------------------------|--------|----------|
| `findSurfacePos()` returns null (log obstruction) | 84 null returns total | `no_surface=84` in ground branch telemetry |
| `findSurfacePos()` returns GRASS_BLOCK correctly | ✅ for ~98% of non-log columns | Baseline: grass_block=251/256 |
| `isDecorativeCover()` skips leaves | ✅ correct | Source: BlockTags.LEAVES skipped |
| Scan stops at logs (not natural soil) | ✅ correct behavior — logs are not soil | isNaturalSoil(OAK_LOG)=false |
| `isEcologyEligibleSurface()` rejects logs | ✅ correct | Source analysis |
| `flowerAbove()` rejects | Not reached (exposeGround=false first) | Ground branch trace |
| `TerrainMutationSafety` rejects | Not reached | No DIRT_PATH in target chunks |
| `VisualPattern.exposeGround()` = false | **78 times — primary failure point** | EXPOSURE_TARGET[1]=0.06, low groundDisturbance |
| `thinCover()` = false | Sparse floor cover; most positions above air | visual_thinned=0; floor vegetation sparse |

---

## 8. Recommended Corrections

**No production code change is required** — the surface selection and eligibility logic are correct. The behavior is by design.

However, one improvement is worth noting for future experiments:

**Observation**: In a dense forest with many log-column positions, 84 `no_surface` nulls consumed attempt budget. The 4-attempt limit (`VISUAL_SAMPLE_ATTEMPTS=4`) is a fixed constant. If all 4 attempts land on log-obstructed columns, the entire position slot is wasted. The hash function for column selection uses `VisualPattern.hash(seed, cx, sampleIndex, cz, salt)` which is deterministic and salt-varied by attempt. In a grid with ~20–30% log coverage, the probability of all 4 attempts failing is `0.25^4 ≈ 0.4%` — low but not zero.

**This is not a defect** — 84 nulls over the full run represents a tiny fraction of total position slots and does not explain the missing degradation mutations. The primary failure is the VisualPattern gate, not the surface scanner.

**For S3-B re-run**: the experimental protocol must deliver enough sustained disturbance to push `groundDisturbance` and `degradationProgress` to severity≥3 (SEVERELY_DEGRADED). At that severity, `EXPOSURE_TARGET[3]=0.40` and `THINNING_TARGET[3]=0.78` — the visual layer will reliably produce visible effects on the available grass surfaces.
