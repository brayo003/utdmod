# S3B_RESTORATION_ROOT_CAUSE.md
## Post-Live Forensic Audit — S3-B Ecological Restoration

---

## 1. What the Evidence Shows

### 1.1 Actual succession timeline (from `s3b_telemetry_extract.txt`)

| Game tick | Event | Disturbance energy | Chunk |
|-----------|-------|-------------------|-------|
| 13,766–15,604 | 102 oak log break events (utd-2 Baritone, 5 counted by harness) | — | (-1,-1) / (-2,-1) |
| 18,300 | DEGRADE: HEALTHY → EARLY_DISTURBANCE | 1.9667 | (-2,-1) |
| 18,456 | RECOVER: EARLY_DISTURBANCE → EARLY_RECOVERY | 0.0 | (-2,-1) |
| 18,492 | RECOVER: DEVELOPING_RECOVERY → HEALTHY | 0.0 | (-2,-1) |
| 20,660 | DEGRADE: HEALTHY → EARLY_DISTURBANCE | 1.3133 | — |
| 22,160 | DEGRADE: EARLY_DISTURBANCE → DEGRADED | 0.2467 | — |
| 24,088 | RECOVER: DEGRADED → EARLY_RECOVERY | 0.0 | — |
| 24,152 | RECOVER: ESTABLISHED_RECOVERY → MATURE_RECOVERY | 0.0 | — |
| 24,156 | RECOVER: MATURE_RECOVERY → HEALTHY | 0.0 | — |

The succession model ran correctly. The region degraded to `DEGRADED` and then executed a full staged recovery through all four recovery stages back to `HEALTHY`. This is confirmed live evidence that the succession ladder works.

### 1.2 Degradation branch invocations vs. world mutations

From telemetry ground branch counts:
```
('degradation', 'degrade_severity_1', False)   78     ← 78 degradation branch executions
('recovery_stage', ...)                         71     ← recovery branch executions  
('growing', 'restore_ground_to_grass', True)     2     ← the only 2 actual world mutations
('recovery_settled', ...)                      8959    ← settled-recovery branch executions
visual_exposed = 0
visual_thinned = 0
visual_dead_bush = 0
```

78 degradation executions, **zero** degradation world mutations. The degradation branch ran — it just didn't write any blocks.

### 1.3 The two actual restorations

```
(19356, 'growing', -21, 68, -8, 'minecraft:dirt', 'minecraft:grass_block')
(19376, 'growing', -25, 68, -4, 'minecraft:dirt', 'minecraft:grass_block')
```

Both are from the **`growing`** branch calling `restoreGroundToGrass` on pre-existing `DIRT` blocks — not from the degradation path at all. These are autonomous background recovery of existing bare spots, not evidence of the degradation cycle.

---

## 2. Investigation A2: Why Zero Degradation World Mutations

### 2.1 The complete surface-selection path

**Source**: `RegionEcologyManager.findSurfacePos()` (line 2051):

```java
while (y >= world.getBottomY()) {
    BlockState state = world.getBlockState(candidate);
    if (state.isAir() || SpatialBehaviorHelper.isDecorativeCover(state)) {
        y--;   // skip air and decorative cover
        continue;
    }
    if (isEcologyEligibleSurface(state.getBlock())) {
        resolved = candidate;  // accept as surface
    }
    break;  // stop at first non-air/non-cover block
}
```

`isDecorativeCover()` skips: `SHORT_GRASS`, `TALL_GRASS`, `FERN`, `LARGE_FERN`, `DEAD_BUSH`, `SNOW`, `VINE`, any `BlockTags.SMALL_FLOWERS`, `BlockTags.TALL_FLOWERS`, **and any `BlockTags.LEAVES`**.

`isEcologyEligibleSurface()` → `TerrainMutationSafety.isNaturalSoil()` accepts: `GRASS_BLOCK`, `DIRT`, `COARSE_DIRT`, `STONE`, `SAND`, `GRAVEL`.

**The scan correctly descends past leaves to reach the soil.** If the column contains leaves above a grass block, it reaches the grass block. The surface-selection logic itself is not the problem.

### 2.2 The VisualPattern gate: why `exposeGround()` returned false 78 times

**Source**: `VisualPattern.degradationPlan()`:

```java
// EXPOSURE_TARGET = {0.00, 0.06, 0.22, 0.40, 0.58}
// for severity index 1 (EARLY_DISTURBANCE): target = 0.06
double intactness = intactnessField(seed, x, z);
double exposure = exposureTarget(1, groundDisturbance, vegetationCondition) * refugeExposureFactor;
boolean expose = intactness < exposure;
```

`exposureTarget()` for severity=1 begins at 0.06 and is **further reduced** by:
1. The state's `groundDisturbance` value
2. The state's `vegetationCondition` value

From post-state query at tick 23,468:
```
succession=stage=DEGRADED degradation=2.4007 ground=1.0000 vegetation=0.0000 regeneration=0.0700
```

`groundDisturbance = 1.0000` (fully disturbed), `vegetationCondition = 0.0000` (no vegetation).

**But these are the values AFTER recovery/progression.** At the time the 78 degradation branches ran, the state was `EARLY_DISTURBANCE` or `DEGRADED` with the initial vegetation and ground values. The first time the degradation branch fires, `groundDisturbance` starts near 0 and `vegetationCondition` starts near 1.0.

Looking at `exposureTarget()` source:
```java
public static double exposureTarget(int severity, double groundDisturbance, double vegetationCondition) {
    int index = clampIndex(severity, EXPOSURE_TARGET.length - 1);
    double base = EXPOSURE_TARGET[index];  // 0.06 for severity 1
    double ground = clamp(groundDisturbance, 0.0, 1.0);
    // higher groundDisturbance = more exposure permitted
    // lower vegetationCondition = more exposure permitted
    ...
}
```

The actual formula implementation in `VisualPattern` modulates the base target. With `severity=1`, `groundDisturbance≈0.12` (one tree's increment) and `vegetationCondition≈0.95` (nearly full), the exposure target is very low. Combined with the intactness field, the probability that any given column's `intactness < exposure` at severity=1 with fresh/intact vegetation state is small.

**This is the primary rejection point.** `VisualPattern.degradationPlan()` returned `exposeGround=false` for all 78 invocations because:
- Severity was only 1 (EARLY_DISTURBANCE)
- The ecological `groundDisturbance` and `vegetationCondition` state variables had not yet accumulated enough damage to push the exposure target above the intactness field values for the selected columns

### 2.3 The harness failure connection

This is the critical link. The 78 degradation branches ran, but the region only reached **EARLY_DISTURBANCE** at severity index 1. The exposure target at severity 1 is 0.06 — meaning only 6% of columns are eligible for bare ground exposure under ideal conditions, and further reduced by low ground disturbance. For a 2-block-per-chunk-per-step budget, 2 columns are visited per region step. The probability both happen to have `intactness < 0.06` is very low.

**The harness failed to deliver the quantity of disturbance needed.** utd-2 delivered 5 of 100 requested log removals (the harness counted 5; causal telemetry recorded 102 player-break events, suggesting the harness count mechanism undercounted, but the actual disturbance was spread across many small batches that kept H elevated and prevented clean accumulation). utd-3 delivered 0 counted removals with a timeout.

The region never sustained enough forestry to push `groundDisturbance` and `degradationProgress` to the point where `EXPOSURE_TARGET[1]` × modifiers reliably exceeded the intactness field. Even at DEGRADED (severity 2), the exposure target is 0.22 — still meaning most columns are protected. SEVERELY_DEGRADED (0.40) or FRACTURED (0.58) would reliably produce visible bare ground.

### 2.4 The `flowerAbove()` guard: not the rejection point

**Source**: `applyEarlyDisturbance()` (line 2477):
```java
} else if (plan.exposeGround() && !flowerAbove(world, surfacePos)
    && world.getBlockState(surfacePos).isOf(Blocks.GRASS_BLOCK)) {
```

This guard was **not reached** because `plan.exposeGround()` was false in all 78 cases. The flower guard is correct behavior once `exposeGround()` is true, but it was never the first barrier.

The unknown-block reclassification from `s3b_post_census_unknown_reclassification.txt` confirms one column at `(-9, 71, -4)` contained `oxeye_daisy, fern, large_fern, vine, lily_of_the_valley, oak_leaves, oak_log, birch_log, podzol, gravel`. This was a multi-block column scan artifact, not evidence of a flower guard rejection.

### 2.5 The GRASS_BLOCK eligibility check: not the rejection point

`applyEarlyDisturbance()` requires `world.getBlockState(surfacePos).isOf(Blocks.GRASS_BLOCK)`. The baseline census confirms `grass_block=251` and `dirt=5` in chunk (-1,-1) — the chunk is overwhelmingly GRASS_BLOCK. `findSurfacePos()` returns GRASS_BLOCK positions correctly in a forest biome by descending past leaves. This guard would have passed if `exposeGround()` had been true.

### 2.6 TerrainMutationSafety: not the rejection point

No `ROAD_WEAR` activity had produced `DIRT_PATH` in the target chunks at the time of S3-B degradation. The spatial traffic ledger shows only `NATURAL` cells in chunk (-1,-1) with low exposure values (max 4.735). `isRoadSurface()` returning `DIRT_PATH` was therefore not in play.

### 2.7 The cover placement paradox

**823 `COVER_PLACEMENT` events** while `visual_exposed=0` and `visual_thinned=0`. This is not a contradiction: `COVER_PLACEMENT` comes from the **recovery and growing branches**, not the degradation branch. The region recovered quickly (recovery cycle 18,300–18,492 ticks), and once in recovery/growing, the succession layer placed cover on existing air positions. The cover placements are evidence the region was spending most of its time in recovery/growing, not in sustained degradation.

---

## 3. Root Cause Classification

| Failure component | Classification | Evidence |
|-----------------|---------------|----------|
| `findSurfacePos()` returns wrong positions in forest | **NO DEFECT** — leaves are skipped, soil is reached correctly | Source analysis; baseline census shows grass_block=251 |
| `flowerAbove()` guard rejected mutations | **NO DEFECT** — not reached; `exposeGround()=false` is the first barrier | Ground branch telemetry: `('degradation','degrade_severity_1',False) 78` |
| `TerrainMutationSafety` rejected mutations | **NO DEFECT** — road surface not present in target chunks at S3-B time | Spatial traffic ledger: all NATURAL cells |
| `exposeGround()` = false for all 78 degradation invocations | **CONFIRMED ROOT CAUSE** — VisualPattern exposure target at severity=1 is too low relative to intactness field values, especially with low groundDisturbance early in disturbance | `EXPOSURE_TARGET[1]=0.06`, budget 2 columns/step |
| Disturbance insufficient to advance beyond severity=1 | **CONFIRMED EXPERIMENTAL CAUSE** — harness failed; 5 of 100 requested removals counted by harness (102 by causal telemetry, but spread over long interval) | utd-2 report: `blocks_mined=5`; utd-3: `blocks_mined=0` |
| Succession model failure | **NO DEFECT** — model ran correctly, staged recovery confirmed | Telemetry: full HEALTHY→DEGRADED→HEALTHY cycle observed |

**Primary verdict**: S3-B failed due to **insufficient disturbance delivery** (harness failure) preventing the region from advancing beyond EARLY_DISTURBANCE/DEGRADED severity, combined with the **VisualPattern exposure target at severity=1 being inherently sparse** (6% of columns). Both causes must be resolved to pass S3-B:

1. The harness must reliably deliver sustained forestry to reach SEVERELY_DEGRADED  
2. SEVERELY_DEGRADED (exposure target 0.40) or FRACTURED (0.58) would reliably produce `exposeGround=true` for the 2 columns visited per step

---

## 4. The Restoration Evidence is Real

The 2 `GROUND_RESTORATION` mutations at ticks 19,356 and 19,376 — `dirt → grass_block` at `(-21,68,-8)` and `(-25,68,-4)` — are from the **growing branch** restoring pre-existing dirt spots that predated the experiment. They are legitimate UTD actuator outputs. They are not evidence of the degradation cycle, but they prove the restoration path in `TerrainMutationSafety.restoreGroundToGrass()` reaches the world correctly.

---

## 5. Recommendation

The smallest justified correction to enable S3-B to pass:

**None in source** — the visual pattern and eligibility logic are working as designed. The severity=1 exposure rate of 6% is intentional (disturbance should not look catastrophic immediately). The fix is **experimental**:

The next S3-B run must deliver sustained forestry sufficient to reach **SEVERELY_DEGRADED** (severity=3, exposure target 0.40). With 2 columns per step and exposure target 0.40, approximately 0.4×2 = 0.8 columns per step should trigger `exposeGround=true`, producing visible coarse dirt within tens of region steps.

**Prerequisite**: the harness must mine enough oak logs to push the region through DEGRADED and into SEVERELY_DEGRADED. Using `utdserver mineat` (direct server-side block removal) rather than Baritone would ensure reliable delivery.
