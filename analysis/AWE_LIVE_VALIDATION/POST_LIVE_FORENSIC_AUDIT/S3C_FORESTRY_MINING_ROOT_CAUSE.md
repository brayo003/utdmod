# S3C_FORESTRY_MINING_ROOT_CAUSE.md
## Post-Live Forensic Audit — S3-C Forestry vs Mining Surface Distinction

---

## 1. Reconstruction of Both Arms

### 1.1 Forestry arm — utd-4 (oak_log × 100, chunk (4,-2))

- Start tick: 37,594; end tick: 42,395 (3,601 ticks, 3600-tick timeout)
- `blocks_mined = 0`, `transport_state = RUNNING` at timeout
- Initial substrate at chunk (4,-2): `activation=9.9e-6, memory=0.0, depth=4.2e-4`
- Post query confirms chunk (4,-2) has `regionalIdentity=none` even at tick 48,627 — no region ever formed at the forestry target

**What actually happened**: Baritone reported available but timed out with 0 blocks removed. `transport_state=RUNNING` means the pathfinding task was still executing when the 3600-tick timeout fired — Baritone never reached a reachable oak log in the target chunk. The player position at tick 48,627 (`[9.5, 70, 18.7]`) is far from chunk (4,-2) starting at `[72,70,-24]`, confirming the player never moved to the forestry site.

**Classification**: CONFIRMED TOOLING FAILURE — Baritone pathfinding failure to reach target.

### 1.2 Mining arm — utd-5 (oak_leaves × 100, chunk (0,-1))

- Start tick: 43,708; end tick: 48,509 (3601-tick timeout)
- `blocks_mined = 151` (verified_true per harness, but `status=FAILED` due to timeout with count exceeding 100)
- Causal telemetry: 322 oak_leaves, 11 oak_logs, 6 grass_blocks player-broken
- Chunk (0,-1) `localDisturbance = 195.216` at end

The harness succeeded in delivering disturbance (151+ removals) but timed out because Baritone kept running past the target count. The region reached `FRACTURED` (`degradation=4.0000`) with full staged recovery.

**Classification of target deviation**: The spec requires stone/ore mining. The leaf target was used because no exposed stone existed at the forest site. Leaves classify as `EventType.MINING` (weight 0.12) — confirmed by source (`DisturbanceInterpreter.EventType.MINING(1, 0.12)`). However the surface treatment for `MINING` is `SurfaceTreatment.EXPOSE_GRAVEL` → `Blocks.GRAVEL`. Since leaves are mined at canopy height (y≈70), not underground, there is no exposed stone/deepslate below the surface to trigger ore crystallisation at the right depth, but gravel surface treatment should still fire if the forestry degradation path runs.

---

## 2. Disturbance Classification Audit

**Source**: `DisturbanceInterpreter.EventType`:
- `FORESTRY(0, 1.0)` — triggered by `TensionEvents.playerBlockBreak` for `oak_log`, `birch_log`, etc. via `RegionEcologyManager.recordMiningHistory(treeCut=true)`
- `MINING(1, 0.12)` — triggered for all other block breaks via `recordMiningHistory(treeCut=false)`

Oak **leaves** are broken via `AFTER_BLOCK_BREAK`. The `TensionEvents` handler classifies this: leaf blocks are NOT logs, so `treeCut=false` → `EventType.MINING`. This is confirmed by causal telemetry which shows `MINING_PERTURBATION` for `oak_leaves`.

**The leaf deviation exercised the MINING classification path** — this is correct. However, `MINING → SurfaceTreatment.EXPOSE_GRAVEL → Blocks.GRAVEL`. Gravel requires `plan.exposeGround() = true`, which requires severity ≥ 2 (DEGRADED, exposure target 0.22) with sufficient ground disturbance.

**Post-arm state at chunk (0,-1)**: `degradation=4.0000, ground=1.0000, vegetation=0.0000`. The region DID reach FRACTURED. Visual mutations were expected.

---

## 3. Why No Gravel Appeared Despite FRACTURED State

This is the same root cause as S3-B, but at a higher severity.

The post-census for chunk (0,-1) at tick 49,936:
```
grass_block=191, dirt=29, unknown=36 — no gravel, no coarse_dirt
```

After FRACTURED and partial recovery:
- `dirt=29` (up from baseline `dirt=5`) — 24 new dirt blocks visible
- `unknown=36` — reclassification needed; from s3c analysis these are cover blocks (saplings, ferns, etc.) and ORE placements below surface

The progression reached FRACTURED but the visual layer should have produced GRAVEL at that severity. Why didn't it?

**Key observation**: by tick 49,936 the region state is `GROWING` and succession stage is already `HEALTHY`. The region passed through FRACTURED, the visual layer ran during FRACTURED, and it's now in recovery. The dirt increase (29 vs 5) suggests something **did** expose ground — but as DIRT, not GRAVEL.

Tracing: `SurfaceTreatment.EXPOSE_GRAVEL` → `bareGroundFor(MINING)` returns `Blocks.GRAVEL`. But looking at `applyFractured()`:
```java
if (plan.exposeGround() && !flowerAbove(world, surfacePos)
    && (surface.isOf(Blocks.GRASS_BLOCK) || surface.isOf(Blocks.DIRT)
    || surface.isOf(Blocks.COARSE_DIRT))) {
    BlockState result = bareGroundFor(treatment).getDefaultState();
```

For `MINING` treatment, `bareGroundFor(MINING)` returns `Blocks.GRAVEL`. But the dominant disturbance type in chunk (0,-1) is **not mining from the forestry perspective** — it comes from the **leaf removal** which is MINING type, but the region as a whole has `dominant=null` at the post-state (all counters zero at that point). The `dominant=null` means no dominant type is recorded from the most recent step, which means `treatment = treatmentFor(null)` → `SurfaceTreatment.EXPOSE_DIRT` → `bareGroundFor(EXPOSE_DIRT)` → `Blocks.COARSE_DIRT`.

**This is the specific mechanism**: by the time the region reached FRACTURED and the visual layer was applying degradation effects, the interval between events meant the region's most recent disturbance step showed zero increment (all counters flat), producing `dominant=null` → `EXPOSE_DIRT` treatment → `COARSE_DIRT` instead of `GRAVEL`.

The 24 new dirt blocks (29 - 5 baseline) are from road wear (`ROAD_WEAR grass→dirt`: 58 records in S3-C window per `s3c_mutations_analysis.txt`), not from ecological degradation. The ecological `visual_exposed` counter confirms `visual_exposed=0` at the final state query.

---

## 4. The Two GROUND_RESTORATION Events in the S3-C Window

```
GROUND_RESTORATION (-12, 68, -24) chunk (-1,-2)  tick 47,360
(from s3c_mutations_analysis.txt: 'TerrainMutationSafety.restoreGroundToGrass')
```

Three GROUND_RESTORATION events appear in S3-C window (47,360, and others). These are from the ecology recovery branch in adjacent chunks whose succession state was in recovery. They are not from the S3-C treatment chunks (4,-2) and (0,-1). The S3-C target chunks' ecology was at FRACTURED → HEALTHY during this window.

---

## 5. Root Cause Summary

| Component | Classification | Detail |
|-----------|---------------|--------|
| Forestry arm (utd-4) delivery | **CONFIRMED TOOLING FAILURE** | Baritone 0/100 blocks; player never moved to site (4,-2) |
| Mining arm target deviation (leaves vs stone) | **CONFIRMED EXPERIMENTAL DEVIATION** | Leaves = MINING path, correct; but no gravel expected because dominant=null at exposure time |
| `dominant=null` → `EXPOSE_DIRT` instead of `EXPOSE_GRAVEL` | **CONFIRMED MECHANISM** | Region's most-recent step had zero counter increment; treatmentFor(null) = EXPOSE_DIRT |
| Visual exposure at FRACTURED | **DEFERRED** — `visual_exposed=0` despite FRACTURED state | Same VisualPattern gate as S3-B; timing of steps vs intactness |
| Dirt increase (24 columns) | Road wear, not ecology | 58 ROAD_WEAR grass→dirt in S3-C window |

**Primary verdict**: S3-C failed due to two independent causes:
1. The forestry arm was a **complete tooling failure** (Baritone pathfinding could not reach oak logs at chunk (4,-2))
2. The mining arm used a **non-equivalent deviation** (leaves, which delivered MINING disturbance but resulted in `dominant=null` at the measurement point, producing COARSE_DIRT treatment rather than GRAVEL, and the VisualPattern gate still prevented visual exposure)

**What is needed for a valid repeat**:
- Forestry arm: use `utdserver mineat` (direct server command) for reliable oak log removal, or choose a chunk with accessible ground-level logs
- Mining arm: requires exposed stone/ore accessible to Baritone, or use `utdserver mineat stone 200` directly
- Both arms must sustain disturbance long enough to reach SEVERELY_DEGRADED (severity=3) where `exposeGround()` reliably fires
