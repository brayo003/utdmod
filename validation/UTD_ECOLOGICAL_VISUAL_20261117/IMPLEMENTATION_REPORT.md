# Implementation report — spatially heterogeneous ecological visual system

Campaign: `UTD_ECOLOGICAL_VISUAL_20261117`
Final candidate: `build/libs/utdmod-1.4.0-road-ecology.jar`
SHA-256 `899a62e7d97e2208d9a48405a97003b55f66233cc089d63922be0c2781c45d76`

## 1. Scope

The visual system makes the existing UTD ecological succession **legible in the world** without
changing what the ecology decides. It is an extension of the existing architecture:

| Layer | Owner | Unchanged? |
|---|---|---|
| Disturbance interpretation | `DisturbanceInterpreter` | yes |
| Succession ladders and progression | `SuccessionModel` | yes |
| Local-unit blend and neighbour influence | `SpatialEcology` | yes |
| Region selection, scheduling, actuation | `RegionEcologyManager` | extended |
| Terrain eligibility, road protection, restore | `TerrainMutationSafety` | yes |
| New pure presentation layer | `VisualPattern` | new |

The direction of causality is one-way:

```
player disturbance -> region history and local disturbance -> SuccessionState
                   -> VisualPattern plan -> guarded block write
```

No visual mutation feeds back into `SuccessionModel`, into any policy decision, or into a
counter used by a model.

## 2. What changed in production source

### 2.1 `com.utdmod.ecology.VisualPattern` (new, 25 019 bytes)

Pure, world-free and block-free. No Minecraft imports, no mutable state, no `world.random`.
It exposes:

- `intactnessField(seed, x, z)` — three octaves of bilinear value noise (cells 17/7/3 blocks,
  weights 0.58/0.30/0.12) with a two-channel domain warp of up to ±7 blocks;
- `refugeField(seed, x, z)` — independent salts and cells (23/9), verified independent of the
  intactness high tail (unit-test bound `|r| < 0.5`);
- `degradationPlan(...)` — `thinCover`, `exposeGround`, `deadBush`, `scar` from severity,
  local ground disturbance, local vegetation condition, treatment and the two fields;
- `recoveryPlan(...)` — separate ground and cover fields/salts and separate coverage curves;
- `colonisationGate`, `settledRecoveryGate`, healthy/regrowing/ancient cover palettes;
- `stepSeed` and coordinate hashing (splitmix64) so every decision is a pure function of
  `(world seed, x, z, ecological state)`.

Presentation targets are declared as presentation parameters, not ecological coefficients:

| Target | Values |
|---|---|
| Exposure by severity 0..4 | 0.00 / 0.06 / 0.22 / 0.40 / 0.58 |
| Thinning by severity 0..4 | 0.00 / 0.38 / 0.60 / 0.78 / 0.92 |
| Recovery ground coverage 1..4 | 0.28 / 0.50 / 0.72 / 0.90 |
| Recovery cover coverage 1..4 | 0.10 / 0.26 / 0.46 / 0.68 |

Thinning always exceeds exposure, so every bare patch has a sparse transition band; the
exposure target never reaches 1.0, so a fractured region always keeps intact columns.

### 2.2 `RegionEcologyManager` (extended)

- every degradation/recovery action consults a `VisualPattern` plan; the old `world.random`
  actuation gates are gone (a wiring test asserts the string `world.random.` is absent);
- chunk sampling is deterministic (`VisualPattern.stepSeed`), columns are chosen by coordinate
  hash, with at most four bounded attempts to resolve an eligible ground column;
- cover thinning is limited to `short_grass`, `tall_grass`, `fern`, `large_fern`; flowers are
  never selected for thinning;
- **new in the final candidate:** `flowerAbove()` gates every ground-exposure and
  ground-replacement write. A flower column is left intact, because replacing its supporting
  block destroys it through vanilla support physics even though no code path selects the flower.
  This defect was found in gameplay in the previous candidate; see
  `PRE_FIX_FLOWER_DEFECT.md`;
- ground exposure writes the treatment material (`gravel` for mining, `dirt` for
  construction/cultivation, `coarse_dirt` for fire/forestry/hunting);
- recovery restores only `dirt`/`coarse_dirt` through `TerrainMutationSafety.restoreGroundToGrass`;
  natural gravel and mining spoil are durable and never restored;
- observational counters and timers: `visual_columns`, `visual_refuges`, `visual_transitional`,
  `visual_thinned`, `visual_exposed`, `visual_dead_bush`, `visual_scars`, `visual_restored`,
  `visual_regrown`, `visual_ancient`, `visual_us_mean`, `visual_us_max`. No decision path reads
  them.

## 3. Canopy and “foliage”

Canopy change is **NOT IMPLEMENTED**, deliberately:

- vanilla 1.20.4 leaves have only `distance`, `persistent` and `waterlogged`; there is no health,
  colour or damage state to express deteriorated foliage;
- wholesale leaf replacement is unowned and irreversible and would destroy player builds and
  tree structure;
- the specification forbids arbitrary tree destruction as a visual shortcut.

The foliage requirement is carried by the ground-cover layer, which does have real degraded and
healthy variants (`dead_bush` versus grass/fern/flowers/moss/mushrooms/saplings). All placed
cover is single-block, so no orphaned upper halves are possible.

## 4. Scheduling and bound

Unchanged bound: one region every 4 ticks, 2 chunks per step, 2 columns per chunk, at most four
column-resolution attempts. At most **4 columns per 4 ticks** (1 column/tick) across the server.
The plan itself is O(1) hashing with no allocation and no extra world scan.

Measured in the 911 s loaded run: 9 840 visual columns, mean 15.6 µs per column, max 3.73 ms,
about 0.154 s total in the plan+apply path — under 0.02 % of wall time. See
`PERFORMANCE_REPORT.md`.

## 5. Repair history

| Candidate | SHA-256 | Gameplay result |
|---|---|---|
| First build | `941382951eb1…dce20` | spatial behaviour good; **FAIL** flower preservation: two flowers destroyed by ground exposure |
| Final build | `899a62e7d97e…45d76` | flower guard added; no flower loss in any phase; full suite 980/980 |

No ecological coefficient, threshold or target was tuned to obtain a verdict. The only source
change between the two candidates is the flower guard and its structural regression test.

## 6. Engineering evidence

- `./gradlew test --offline`: **980 tests, 0 failures, 0 errors, 0 skipped** (127 → 128 test
  classes; one new wiring test).
- `./gradlew verifyReference --offline`: **passed=16 failed=0**.
- Contract refresh: not required. The pinned contract contains 30 production sources and does
  not include `VisualPattern` or `RegionEcologyManager`; the manifest SHA-256 is unchanged at
  `e35513495d9cd41ec0ce1531cda9e78ddba9b268f4692a5501a405f801d9e8d5`.
- Source hashes of the final candidate's changed files are in `logs/ENGINEERING_EVIDENCE.txt`.

## 7. Limitations stated up front

1. **No block-placement provenance.** A player-placed `grass_block` or `dirt` is
   indistinguishable from natural soil by type. The system is conservative by type and position
   (natural soil only, never roads, never non-air cover positions).
2. **Player disturbance and ecology share the same chunks.** Local succession severity comes from
   block-break events in a chunk, so the disturbed chunk is also where the player physically mined.
   Ecological writes are therefore attributed by **material signature** (`gravel`, `coarse_dirt`,
   `dead_bush`, thinned cover) and by observational counters, not by “the ground changed”.
3. **Mining spoil is durable.** `gravel` is never restored to grass, by design. Recovery restores
   dirt/coarse dirt and regrows cover; a fully gravel-capped patch stays capped and is reported as
   such, not as recovered.
4. **Canopy NOT IMPLEMENTED** for the reason in §3.
5. **Two fresh worlds with the same nominal seed produced slightly different baseline flower
   counts** (54 vs 50 in the same box). Comparisons in this campaign are therefore made **within a
   run**, never across the two runs. The cause was not established and is not hidden.
