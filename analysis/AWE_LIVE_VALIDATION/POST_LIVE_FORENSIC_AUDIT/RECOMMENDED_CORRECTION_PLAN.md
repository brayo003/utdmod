# RECOMMENDED_CORRECTION_PLAN.md
## Post-Live Forensic Audit — Recommended Correction Plan

**No implementation is performed by this audit. All items require owner approval before code is written.**

---

## Correction C1 — Decision D: Actuator Arbitration

**Classification**: CONFIRMED PRODUCTION DEFECT  
**Source file**: `src/main/java/com/utdmod/core/TerrainMutationSafety.java`  
**Method**: `restoreGroundToGrass(ServerWorld, BlockPos)`  
**Evidence**: 8 positions toggled GROUND_RESTORATION↔ROAD_WEAR in live run; max 5 mutations at one position within 760 ticks (positions (13,68,-12), (10,69,-6), etc.)  
**Defect mechanism**: `DIRT` and `COARSE_DIRT` are explicitly left unowned by both systems; the existing comment in `TerrainMutationSafety` acknowledges this as the design  
**Correction**: Add `isRoadClaimedAt(ServerWorld, BlockPos)` predicate that reads `SpatialTrafficLedger.getDurableWear(cellIndex)`; call it in `restoreGroundToGrass()` before writing  
**Expected behavior**: while `durableWear > threshold`, ecology skips ground write; road wear retains full authority; when wear decays to zero, ecology resumes  
**Owner decision required**: threshold value (`> 0.0` = any claim, or `> STAGE1_THRESHOLD` = established road only)

**Tests required before implementation**:
1. `durableWear == 0` → restoration permitted (DIRT → GRASS_BLOCK succeeds)
2. `durableWear > threshold` → restoration rejected (DIRT stays DIRT)
3. `DIRT_PATH` unchanged (existing behavior)
4. Road-then-ecology order: no toggling after road claims column
5. Ecology-then-road order: road re-claims after ecology restores (permitted)
6. Persistence: claim survives NBT round-trip via `ChunkTensionData`
7. Expiry: after `durableWear` decays to zero, restoration permitted again
8. Full suite including `TerrainSystemIntegrationTest`, `SpatialRoadWearTest`, `RoadWearCompositionLatticeTest`

**Live acceptance before updating S3-G status**: 5000-tick S3-G replay with new JAR, zero toggled positions at conflict-zone positions

---

## Correction C2 — Experimental Protocol: Replace Baritone with Direct Server Mining

**Classification**: CONFIRMED EXPERIMENTAL DEFECT  
**Not a source-code fix** — a protocol change  
**Evidence**: utd-1: `API_INCOMPATIBLE`; utd-2: 5/100 blocks; utd-3: 0/100 (timeout); utd-4: 0/100 (timeout). All four Baritone-driven forestry runs failed to deliver the required block count  
**Cause**: Baritone pathfinding in a dense forest with elevated canopy logs cannot reach the target blocks within the 3600-tick timeout  
**Required change**:
- For S3-B: use `utdserver mineat <cx> <cz> minecraft:oak_log <count>` to reliably mine logs from the target chunk server-side
- For S3-C forestry arm: same, or select a chunk with ground-level accessible logs
- For S3-C mining arm: use a chunk with exposed stone (not a forest floor), or use `utdserver mineat` on stone

---

## Correction C3 — S3-B Protocol: Target SEVERELY_DEGRADED Before Measuring Surface

**Classification**: CONFIRMED EXPERIMENTAL DEFECT  
**Not a source-code fix** — a protocol target change  
**Evidence**: 78 degradation branches fired with `visual_exposed=0` because `EXPOSURE_TARGET[1]=0.06` at severity=1 is too low for 2 columns/step to reliably produce visible effects  
**Required change**: continue disturbance until `degradationProgress ≥ 3.0` (SEVERELY_DEGRADED). At severity=3: `EXPOSURE_TARGET[3]=0.40` and `THINNING_TARGET[3]=0.78`, meaning 40% of visited columns expose ground per step  
**Verification criterion**: confirm `visual_exposed > 0` and at least one `COARSE_DIRT` block in census before marking degradation surface as demonstrated

---

## Items Not Requiring Correction

| Item | Reason |
|------|--------|
| `findSurfacePos()` logic | Correct — descends past LEAVES, stops at LOG (not soil), returns GRASS_BLOCK for open columns |
| `isDecorativeCover()` | Correct — LEAVES skipped, LOGS not skipped by design |
| `isEcologyEligibleSurface()` | Correct — rejects logs, accepts GRASS_BLOCK/DIRT |
| `flowerAbove()` guard | Correct — protects naturally placed flowers |
| `VisualPattern.EXPOSURE_TARGET` values | Correct by design — sparse exposure at low severity is intentional |
| Succession model | Correct — 1,664 tests pass; staged live recovery confirmed |
| DisturbanceBus | Correct — delivery confirmed throughout session |
| Ore crystallisation trigger | Correct by design — substrate-driven, not action-type-specific (see FINAL verdict §5) |

---

## Sequencing

Steps must be completed in this order to avoid rework:

1. Owner approves Decision D threshold  
2. Implement C1 headlessly → pass all 8 new tests → rebuild JAR  
3. Run S3-G live rerun → no-toggling acceptance → update S3-G to PASS  
4. Run S3-B with C2+C3 → verify COARSE_DIRT appears → update S3-B  
5. Run S3-C with C2 (stone mining + direct forestry) → verify GRAVEL vs COARSE_DIRT → update S3-C  
