# Ecological visual architecture

Campaign: `UTD_ECOLOGICAL_VISUAL_20261117`
Candidate: `utdmod-1.4.0-road-ecology.jar`, SHA-256 `899a62e7d97e2208d9a48405a97003b55f66233cc089d63922be0c2781c45d76`

The predecessor build `941382951eb1409df0683e9d0a906841ab89d74cc91ad89f8586d937898dce20`
was rejected for a gameplay defect: ecological ground exposure destroyed two flower columns
through vanilla support physics. The repair is described in §7 and recorded in full in
`PRE_FIX_FLOWER_DEFECT.md`.

## 1. Purpose and non-goals

The visual layer makes the existing UTD ecological state **legible in the world**. It does not
decide ecology, does not advance succession and does not replace the succession model. The
single direction of causality is:

```
disturbance events -> RegionHistory -> local/regional SuccessionState -> visual plan -> block mutation
```

There is no path from a visual mutation back into `SuccessionModel.update` or into any counter.

The system is an extension of the existing architecture:

- `DisturbanceInterpreter` still defines what disturbance energy an event is worth.
- `SuccessionModel` still owns the two ladders and every progression variable.
- `SpatialEcology` still owns the local-unit blend and neighbour influence.
- `RegionEcologyManager` still owns scheduling, treatment selection and block actuation.
- `TerrainMutationSafety` still owns terrain eligibility, road-surface protection and restore
  authorisation.

The only new production class is `com.utdmod.ecology.VisualPattern`: a pure, world-free,
block-free presentation layer.

## 2. Why the old behaviour could not satisfy the specification

The pre-existing actuation path was already local in its *state* (per-chunk
`LocalEcologyState`) but region-uniform in its *selection*:

- `findSurfacePos` chose a column with `world.random`;
- every actuation gate (`world.random.nextInt(n)`) was an independent per-visit coin flip, not a
  spatial field;
- a degraded chunk therefore thinned and exposed columns as scattered noise, and a sufficiently
  long run converged toward an increasingly uniform degraded surface;
- nothing preserved a refuge, and the boundary of a degraded area had no relationship to its
  interior.

The visible outcome was driven by sampling history, not by a persistent spatial structure.

## 3. The spatial fields

`VisualPattern` derives every visual decision from two independent, low-frequency value fields
over **stable world coordinates**:

### 3.1 Intactness field

`intactnessField(worldSeed, x, z) -> [0, 1]`

- three octaves of bilinear value noise:
  - primary cell 17 blocks, weight 0.58;
  - secondary cell 7 blocks, weight 0.30;
  - tertiary cell 3 blocks, weight 0.12;
- domain warp: coordinates are displaced by up to ±7 blocks by two independent noise channels
  (cell 29), so patch boundaries are not lattice-aligned and do not form rectangles;
- high value = intact ground, low value = susceptible tail.

Exposure and thinning both read this field. Thinning uses a **larger** threshold than exposure,
which produces a nested structure:

```
intact vegetation  |  sparse transition band  |  bare patch core
       (high)              (middle)                 (low)
```

The transitional band is not painted separately: it is the region between the two thresholds, so
its width varies naturally with the local field gradient.

### 3.2 Refuge field

`refugeField(worldSeed, x, z) -> [0, 1]`

- independent salts and cell sizes (23 and 9 blocks, weights 0.7/0.3), i.e. **not** the high tail
  of the intactness field (unit test bounds |r| < 0.5);
- high value = a refuge. A refuge multiplies the exposure target by as little as 0.10 and the
  thinning target by as little as 0.45. Refuges are resilient, not absolutely immune, so an
  extreme state still thins their cover but rarely strips their ground.

### 3.3 Recovery fields

Recovery deliberately uses **different** fields and different salts from degradation:

- ground restoration: primary-cell noise with a recovery salt;
- cover regrowth: secondary-cell noise with a different salt.

Ground coverage and cover coverage are separate curves, and cover coverage is always lower than
ground coverage at the same recovery stage. Ground therefore recovers first, in patches, and
undergrowth follows on a different front. The two fronts do not coincide, which prevents a
"painted stripe" boundary.

## 4. Decision pipeline

For each processed column:

1. `RegionEcologyManager` resolves an ecologically eligible ground position
   (`findSurfacePos`), deterministically, with up to 4 bounded attempts.
2. The local `SuccessionState` (thinning/exposure) or the effective recovery index (recovery)
   is read. No visual decision is taken from the region-wide flag alone.
3. `VisualPattern` computes a plan:
   - `DegradationPlan(intactness, refuge, thinCover, exposeGround, deadBush, scar)`;
   - `RecoveryPlan(restoreGround, clearDeadBush, cover)`.
4. The manager re-reads the current block immediately before writing and applies only what the
   plan authorises and the block state permits.
5. Observational counters record the outcome and the nanoseconds spent in this path.

### 4.1 Severity

Degradation severity is still `max(policySeverity(policy), effectiveStage.index())`:

- broad `EcologyPolicy` (`STRAINED` = 2, `FRACTURED` = 4) remains authoritative when the region
  condition is severe;
- the local effective stage (after `SpatialEcology.effectiveStage` neighbour blending) raises
  severity where the local unit is worse;
- a local recovery-family stage routes to the recovery path, producing a recovering perimeter.

The visual layer only turns that severity into a **fraction of columns** plus a spatial field; it
never changes the severity.

## 5. Presentation targets

All constants below are **visual presentation parameters**, not physical or ecological
coefficients. They are not fitted to measurements and are not read by any model.

| Parameter | Value |
|---|---|
| Exposure target by severity 0..4, at ground=1, veg=0 | 0.00, 0.06, 0.22, 0.40, 0.58 |
| Thinning target by severity 0..4, at veg=0 | 0.00, 0.38, 0.60, 0.78, 0.92 |
| Exposure mult. for ground disturbance | 0.55 + 0.45·ground |
| Exposure mult. for vegetation loss | 0.75 + 0.25·(1−vegetation) |
| Thinning mult. for vegetation loss | 0.60 + 0.40·(1−vegetation) |
| Refuge exposure suppression | up to 0.90 |
| Refuge thinning suppression | up to 0.55 |
| Recovery ground coverage by index 1..4 | 0.28, 0.50, 0.72, 0.90 |
| Recovery cover coverage by index 1..4 | 0.10, 0.26, 0.46, 0.68 |
| Recovery mult. for regeneration | 0.55 + 0.45·regeneration |
| Recovery mult. for stability | 0.60 + 0.40·stability |
| Dead-bush chance by severity 2..4 | 0.10, 0.22, 0.34 |
| Rubble chance at severity 4 | 0.22 mining / 0.08 other |

The exposure target never reaches 1.0, even at `FRACTURED`. A fractured region therefore always
retains intact and transitional columns by construction, not by accident.

## 6. Block palette and what "foliage" means here

Verified against Minecraft 1.20.4 block states:

- Leaves have **no health, colour or damage block state**. Vanilla leaf blocks carry only
  `distance`, `persistent` and `waterlogged`; there is no block-level "diseased" or "brown"
  variant.
- The system therefore does **not** mutate leaves or canopy blocks at all. Doing so would be an
  unowned, irreversible change with no ecological state to express it, and would violate the
  mutation-safety contract.
- "Foliage" in this implementation is the **undergrowth and ground-cover layer**, which has
  genuine degraded and healthy variants in the 1.20.4 palette:
  - degraded: absent cover, `dead_bush`;
  - healthy: `short_grass`, `fern`, flowers (`dandelion`, `poppy`, `cornflower`, `oxeye_daisy`),
    `moss_carpet`, mushrooms;
  - regenerating: a staged subset, with `oak_sapling` only in the latest recovery stage.

Every placed cover block is a **single-block** plant. Double-height plants are never placed by
the visual layer, so it cannot leave an orphaned upper half behind.

Canopy-density change is recorded as **NOT IMPLEMENTED** with that reason. No tree is destroyed
by the visual layer.

## 7. Ownership and mutation safety

The visual layer does not introduce a competing mutation framework. It reuses
`TerrainMutationSafety`:

- a column is selected only if its surface is `isNaturalSoil` and not an established road
  surface;
- `DIRT_PATH` is never selected (`findSurfacePos` returns `null` for it), so ecology cannot erode
  a road;
- ground restoration uses `restoreGroundToGrass`, which re-reads the block immediately before the
  write and restores only `DIRT`/`COARSE_DIRT`; `GRAVEL` is never restored, so natural gravel and
  mine spoil are not turned into grass;
- cover is placed only where the target position is air; an existing block (player construction,
  container, sapling, mod block) is never replaced;
- cover is removed only for natural ground cover (`short_grass`, `tall_grass`, `fern`,
  `large_fern`). **Flowers are deliberately preserved** even though the old code removed them,
  because flowers are a common player-placed decorative block and there is no placement
  provenance to distinguish them;
- **flower columns are protected against ground exposure as well as against thinning.** Excluding
  flowers from `thinCover` is not sufficient: replacing the supporting block with gravel/coarse
  dirt destroys the flower through vanilla support physics, even though no code path ever
  selects the flower. The final candidate therefore calls
  `flowerAbove(world, surfacePos)` (`BlockTags.SMALL_FLOWERS` / `BlockTags.TALL_FLOWERS`) before
  every ground-exposure and ground-replacement write, and leaves the whole column intact when a
  flower is above it. This rule was added after the predecessor build failed the flower criterion
  in gameplay; see `PRE_FIX_FLOWER_DEFECT.md`;
- rubble is placed only in an air position adjacent to an already-thinned column.

The known shared limitation remains and is not hidden: with no block-placement provenance, a
player-placed `GRASS_BLOCK` or `DIRT` cannot be distinguished from natural soil by type. The
system is conservative by type and by position, and the campaign records rejected mutations.

## 8. Persistence and determinism

No visual state is persisted. This is deliberate:

- the plan is a pure function of `(world seed, x, z, SuccessionState)`;
- `SuccessionState` is already persisted by `RegionPersistentState` (regional) and by the
  per-chunk local-unit records;
- therefore the same column can be re-derived after chunk unload, server restart, region split or
  merge without any additional ownership metadata;
- mutated blocks persist in the ordinary chunk save, so the visible result also survives.

Sampling **order** is deterministic but not persisted: chunk rotation uses
`VisualPattern.stepSeed(worldSeed, identity, step)`, and column sampling uses a coordinate hash of
`(worldSeed, chunk, sampleIndex, tick, attempt)`. Sampling order decides only *when* a column is
visited; the outcome at that column is field-determined.

This also means two different runs over the same world and same state produce the same pattern,
and a reload cannot "flicker" a column between degraded and healthy.

## 9. Scheduling and performance

Unchanged bound:

- one region per `REGION_STEP = 4` ticks;
- `CHUNKS_PER_REGION = 2` chunks per step;
- `BLOCKS_PER_CHUNK = 2` columns per chunk;
- at most 4 columns per 4 ticks (1 column/tick) across the whole server;
- at most 4 column-resolution attempts per sample, each a downward scan from the world top;
- each column's visual decision is O(1): a bounded number of 64-bit hashes (no allocation, no
  world scan beyond the block writes).

New observational timers:

- `visual_columns` — columns visited;
- `visual_us_mean`, `visual_us_max` — nanoseconds spent in the plan+apply path per visited column;
- `visual_refuges`, `visual_transitional`, `visual_thinned`, `visual_exposed`,
  `visual_dead_bush`, `visual_scars`, `visual_restored`, `visual_regrown`, `visual_ancient`.

The timers are read-only; no decision path reads them.

## 10. Evidence strategy

Unit tests prove field determinism, coherence, independence, monotonicity, heterogeneity and
recovery ordering. They cannot prove gameplay. The campaign therefore separates:

- **engineering** verdicts (suite, contract, candidate, wiring tests);
- **gameplay** verdicts (world composition, patch metrics, screenshots, reload, renewal,
  performance).

No gameplay criterion is marked PASS from unit tests, counters, equations or class existence
alone.
