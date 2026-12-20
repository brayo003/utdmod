# IMPLEMENTATION_REPORT.md
## Decision D1 — Durable Terrain-Wear Arbitration

**Date:** 2026-12-17  
**Scope:** Decision D1 only  
**Branch / commit:** `defect-correction-baseline` @ `316fbffda474d90546cb9016e69de7b84278f557` (uncommitted working tree)

---

## 1. Root cause

Live post-run evidence showed eight positions experiencing repeated `GROUND_RESTORATION` ↔
`ROAD_WEAR` competition, with state changes at the same position as short as 27 ticks apart
(e.g. `(13,68,-12)` and `(10,69,-6)`).

`TerrainMutationSafety.restoreGroundToGrass(ServerWorld, BlockPos)` allowed ecological recovery
to convert `DIRT` and `COARSE_DIRT` back to `GRASS_BLOCK` without consulting the road's durable
wear state. Road wear (`GrassWearActuator` → `SpatialBehaviorHelper.wearColumnTo`) could then
re-wear the same column from `GRASS_BLOCK` to `DIRT`. Neither subsystem checked the other's
persisted claim, so both retained reclaim authority over the same column.

`SpatialTrafficLedger` already stores the exact needed concept: per-cell `durableWear`, persisted
in `ChunkTensionData` NBT, with deterministic cell mapping and slow decay to zero. Decision D1
therefore adds no second wear system and no new persistent state.

---

## 2. Exact source change

### 2.1 `TerrainMutationSafety.java`

Added imports for `ChunkTensionData`, `SpatialTrafficLedger` and `ChunkPos`, amended the class
ownership comment to state the D1 priority, and added these predicates:

- `isRoadClaimedAt(SpatialTrafficLedger ledger, double worldX, double worldZ)`
  - Returns `false` for a missing ledger or non-finite coordinates.
  - Maps the column using `SpatialTrafficLedger.cellIndexAt(worldX, worldZ)`.
  - Returns `true` only when `ledger.getDurableWear(cellIndex) > 0.0`.
- `isRoadClaimedAt(ChunkTensionData data, double worldX, double worldZ)`
  - Resolves the owning chunk with floor division of the floored block coordinates by 16
    (negative coordinates included), reads `data.getSpatialTraffic(chunkPos)`, and applies the
    cell predicate above. Missing ledger/chunk state means no claim.
- `isRoadClaimedAt(ServerWorld world, BlockPos pos)`
  - Resolves `ChunkTensionData.getServerState(world)` and delegates to the chunk/cell predicate.
- `isRestorationAllowed(GroundMaterial material, ChunkTensionData data, double worldX, double worldZ)`
  - Combined gate: `isRecoverableGround(material) && !isRoadClaimedAt(data, worldX, worldZ)`.
- `restoreGroundToGrass(ServerWorld world, BlockPos pos)`
  - Keeps the existing recoverability check (`DIRT`/`COARSE_DIRT` only; `DIRT_PATH` stays
    protected) and the immediate block re-read before writing.
  - Additionally rejects the mutation (returns `false` without writing or emitting
    `GROUND_RESTORATION`) when `isRestorationAllowed(...)` is false because the column has an
    active durable-wear claim.
  - When no claim exists, or wear has decayed to zero, the existing restoration write and
    `WorldMutationAudit` path run unchanged.

All three existing callers in `RegionEcologyManager` (`applyRecoveryStage`, `applyGrowing`,
`applyRecovery`) go through this single method, so the guard applies centrally without changing
ecology scheduling or succession behavior.

### 2.2 Why the ledger semantics are correct

- **Column mapping:** `ChunkPos` is computed by `floorDiv(floor(x), 16)` / `floorDiv(floor(z), 16)`.
  `cellIndexAt` uses `floorMod(..., 16)` and divides by `CELL_SIZE = 4`, matching the ledger's
  existing 4×4 cell attribution for all positive and negative coordinates. The same chunk's
  ledger is selected; a same-index cell in another chunk is not consulted.
- **Claim definition:** `durableWear > 0.0` is the authorized recommended threshold. A ledger
  with zero wear or a missing ledger does not claim the column. This is a read of existing
  persisted state only.
- **Expiry:** `SpatialTrafficLedger.decay(...)` multiplies durable wear by the existing spatial
  half-life factor and snaps values strictly below `WEAR_PRUNE_EPSILON = 0.5` to `0.0`; an
  empty ledger is pruned by `ChunkTensionData.decayTraversalExposure()`. Once wear is zero, the
  predicate returns `false` and restoration resumes automatically without extra flags.
- **Persistence:** `durableWear` is already serialized/deserialized by
  `SpatialTrafficLedger.toNbt()/fromNbt()` inside `ChunkTensionData`; the guard survives chunk
  unload/reload and server restart with no schema change.
- **Road authority and safety:** `canWearAsRoad`, `GrassWearActuator`, `SpatialBehaviorHelper`,
  `RoadWearModel`, `DIRT_PATH` protection, `EXPOSURE_TARGET`, succession coefficients/thresholds,
  disturbance interpretation and all configuration remain untouched. Road wear can still write a
  claimed column; only ecological ground restoration yields.

---

## 3. Changed files (Decision D1)

| File | Change |
|---|---|
| `src/main/java/com/utdmod/core/TerrainMutationSafety.java` | D1 claim predicate/helper methods, comment update, restoration guard |
| `src/test/java/com/utdmod/tension/TerrainWearArbitrationTest.java` | New focused headless regression tests (8 tests) |
| `analysis/AWE_LIVE_VALIDATION/DECISION_D1_IMPLEMENTATION/*` | Five required reports (this directory) |

No other production source, test, configuration or forensic file was changed by D1. Pre-existing
uncommitted Decision A/B changes (`SuccessionModel.java` and two ecology test files) were left
as found and not modified.
