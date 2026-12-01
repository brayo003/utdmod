# Pre-fix defect finding: ecological ground exposure destroyed flowers

Campaign: `UTD_ECOLOGICAL_VISUAL_20261117`
Candidate under test at the time: SHA-256 `941382951eb1409df0683e9d0a906841ab89d74cc91ad89f8586d937898dce20`

## Status

**DEFECT CONFIRMED IN GAMEPLAY.** Not repaired in that candidate. Repaired in the
successor candidate `899a62e7d97e2208d9a48405a97003b55f66233cc089d63922be0c2781c45d76`
(see §4). The pre-fix world and region file are preserved untouched.

## 1. What was observed

Phase 1 of the first gameplay run (genuine Baritone mining of `minecraft:grass_block`,
2 chunks, region identity 5) was compared against the phase-0 baseline snapshot of the
same 80×80 block box (`x -544..-465`, `z -528..-449`).

| Metric | Baseline | Phase 1 |
|---|---|---|
| Flower columns | 54 | 52 |
| Canopy blocks | 769 | 769 |
| Degraded-ground columns | 0 | 354 |
| Dead bush | 0 | 133 |

Exactly two flower columns disappeared:

| Column | Baseline | After phase 1 |
|---|---|---|
| `(-498, -499)` | `grass_block` + `dandelion` | `gravel` at y = 63, no cover |
| `(-497, -502)` | `grass_block` + `cornflower` | `gravel` at y = 64, no cover |

Both columns became **gravel**. Gravel is written only by the ecological visual layer
(`SurfaceTreatment.EXPOSE_GRAVEL`, selected by the mining disturbance type). Baritone
mining a grass block leaves air and drops dirt; it cannot leave gravel at the surface.
The two flowers were therefore destroyed by the visual layer, not by the player.

## 2. Root cause

`RegionEcologyManager.isGroundVegetation` correctly excludes flowers from
`thinCover`, so no code path ever selected a flower for removal. However, every
degradation applier wrote the exposed ground block with
`world.setBlockState(surfacePos, bareGroundFor(treatment))` without consulting the block
above. A flower cannot survive on gravel, so vanilla support physics removed it on the
next update. The flower was destroyed as a side effect of the *ground* write.

Affected sites (all candidate-94138295):

- `applyEarlyDisturbance` ground exposure;
- `applyStrained` ground exposure;
- `applySevereDegradation` ground exposure;
- `applyFractured` ground exposure;
- `applyAncient` coarse-dirt → mossy-cobblestone accent.

## 3. Why this matters to the specification

The specification requires conservative, species-aware mutation: a player-placed or
natural flower is not owned by the ecology system, and the system has no placement
provenance that could justify destroying it. "Flowers are never removed" was true of the
thinning path and false of the ground path, so the earlier acceptance claim would have
been wrong if it had been reported as PASS. It is recorded here as a **FAIL** for
candidate `94138295`.

## 4. Repair in candidate 899a62e7

Added `flowerAbove(ServerWorld, BlockPos)` using `BlockTags.SMALL_FLOWERS` and
`BlockTags.TALL_FLOWERS`, and gated every ground-exposure and ground-replacement write
with `!flowerAbove(world, surfacePos)`. A flower column is now left entirely intact: no
ground exposure, no thinning (flowers were already excluded), no dead bush (the position
is occupied), no rubble (the neighbour is not air), no ancient mossy replacement.

The visual pattern, its targets, scheduling and all ecological coefficients are
unchanged. No values were tuned to make the criterion pass.

Regression coverage: `RegionEcologyVisualWiringTest.flowerColumnsAreProtectedFromGroundExposure`
asserts the guard exists and is consulted at five or more write sites. This is a
structural guard only; gameplay evidence for the repaired candidate is captured
separately in `VISUAL_GAMEPLAY_EXPERIMENTS.md`.

## 5. Preserved pre-fix evidence

- `measurements/phase0_baseline.json`, `phase0_baseline_summary.json`,
  `phase0_baseline_map.png`
- `measurements/phase1_disturbance.json`, `phase1_disturbance_summary.json`,
  `phase1_disturbance_map.png`
- `measurements/phase1_disturbance_telemetry.json`
- `screenshots/phase0_baseline_center_north.png`, `phase0_baseline_center_east.png`
- `screenshots/phase1_disturbance_*.png`
- `raw/PRE_FIX_FLOWERS_r.-1.-1.mca`, SHA-256
  `a78f70bc4e7e6c74b9885b8a6daeef5b242db7ed2db66e26270ed1fb96778546`
  (the region file containing both lost flower columns)
- Pre-fix world remains at `/tmp/opencode/utd_visual/server/world` and was not modified
  after the defect was found.
