# Terrain Compatibility Report (road side)

**Status:** IMPLEMENTED · AUTOMATED-TEST VALIDATED

Shared contract: `com.utdmod.core.TerrainMutationSafety` (see the integration report §3 and
`terrain_system_integration/SUMMARY.json`). Both the road and the ecology subsystems branch on the
same predicates, which is what prevents conflicting rewrites.

---

## 1. Eligibility table (road view)

| Surface | `GroundMaterial` | `canWearAsRoad` |
|---|---|---|
| Grass block | `GRASS_BLOCK` | yes |
| Dirt | `DIRT` | yes |
| Coarse dirt | `COARSE_DIRT` | no |
| Stone / sand / gravel | `STONE`/`SAND`/`GRAVEL` | no |
| Dirt path | `ROAD_SURFACE` | **no** (already a road surface) |
| Protected / valuable / functional / fluid / player-placed | `OTHER` | no |

## 2. Protection guarantees

- `classify(Block)` is the only member that reads the block registry; all other rules are pure and
  block-free (which is why the integration test runs without initialising `net.minecraft.block.Blocks`).
- `SpatialBehaviorHelper.wearColumnTo` re-reads the target block **immediately before writing**
  (TOCTOU-safe) and refuses ineligible/`DIRT_PATH` surfaces.
- Protected blocks (ore, bedrock, fluids, player-placed, functional) classify as `OTHER` and are
  never worn. This preserves the Phase 9 crystallization-host restrictions and terrain protection.

## 3. Composition palette

`RoadWearModel.Composition` maps to the existing palette only:
`DIRT_PATH` / `COARSE_DIRT` / exposed ground. No new block types are introduced.

## 4. Evidence

- `com.utdmod.core.TerrainSystemIntegrationTest` — external eligibility, road surface exclusion,
  protected blocks untouched.
- `com.utdmod.tension.SpatialRoadWearTest` — invalid surfaces skipped (`RoadWearMetrics
  .recordInvalidSurfaceSkipped`).

## 5. Residual

- No gameplay-scale terrain-diversity campaign was run (deferred). Composition quality across real
  biomes/terrain is **NOT TESTED — FINAL GAMEPLAY DEFERRED**.
