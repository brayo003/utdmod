# R1 — the `dirt → grass_block` transition at `(916, 69, -268)`

Campaign: `UTD_ROAD_ECOLOGY_RESIDUALS_20261118`
Status: **residual investigated, mechanism identified, exact intermediate state not captured**
Frozen source campaign: `validation/UTD_ROAD_ECOLOGY_CLOSURE/` (manifest
`37f02b257669cfc52138bb06837721cc54fe53772591f97585ad00a58cba703f`, unmodified)

This document is a **new analysis**. It does not alter, replace or re-interpret any frozen
measurement. Original measurements are quoted and labelled as such. All new numbers come from
`R1/r1_verification.json`, which is reproduced by `tools/verify_residuals.py`
(`logs/VERIFICATION_RUN.txt`).

---

## 1. The residual as recorded in the frozen campaign

From `70_VERDICTS/R2_ANALYSIS.md` (frozen):

> `minecraft:dirt->minecraft:grass_block`: 1

From `70_VERDICTS/D4_VERDICT.md` (frozen):

> The one `dirt → grass_block` transition in the diff is outside the band write set and is
> reported as unexplained rather than silently ignored.

The frozen campaign therefore left one **unexplained** net surface transition. It was not
claimed as a PASS; it was disclosed.

---

## 2. Directly observed data

### 2.1 The transition

| Snapshot | `(916, -268)` surface | y |
|---|---|---|
| `R1_road_final_world.json` (baseline for R2) | `minecraft:dirt` | 69 |
| `R2_road_pass04_world.json` | `minecraft:dirt` | 69 |
| `R2_road_pass08_world.json` | `minecraft:grass_block` | 69 |
| `R2_road_pass12_world.json` | `minecraft:grass_block` | 69 |
| `R2_road_final_world.json` | `minecraft:grass_block` | 69 |

The transition is bracketed between pass04 and pass08. No snapshot captures an intermediate
`coarse_dirt` at this column. `R2_road_pass12_world.json` and `R2_road_final_world.json` are
byte-identical, so nothing changed after pass12.

### 2.2 The column is exactly a resource-regeneration probe column

`chunk = (57, -17)`, `chunk start = (912, -272)`.

`ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl`
(`src/main/java/com/utdmod/field/ResourceRegenerationActuator.java:753–769`) is hard-coded to:

```java
int x = chunkPos.getStartX() + 4;
int z = chunkPos.getStartZ() + 4;
for (int y = 60; y < 100; y++) {
    BlockPos pos = new BlockPos(x, y, z);
    if (world.getBlockState(pos).getBlock() == Blocks.COARSE_DIRT) {
        world.setBlockState(pos, Blocks.GRASS_BLOCK.getDefaultState());
        ...
        return RegenResult.CHANGED;
    }
}
```

For chunk `(57, -17)` that is exactly **`(916, -268)`** — the residual column. The scan starts
at y=60 and converts the **first** coarse dirt it meets. There is no road-ownership check in this
method.

### 2.3 The road target at this column is coarse dirt

Chunk `(57, -17)`, cell index 5, cell coordinate `(229, -67)`, local slot 0.
Final cell stage `ESTABLISHED_ROAD`.

`RoadWearModel.compositionFor` (`RoadWearModel.java:204–222`) for `ESTABLISHED_ROAD`:

```
density < 0.93 ? (material < 0.65 ? DIRT_PATH : COARSE_DIRT) : NONE
```

Measured at `(916, -268)`:

| Quantity | Value |
|---|---|
| material hash | 0.903533 |
| density hash | 0.283526 |
| density `< 0.93` | yes |
| material `< 0.65` | no |
| target composition | **COARSE_DIRT** |

So the road **would** write `COARSE_DIRT` at this column when the slot is sampled at
`ESTABLISHED_ROAD`.

### 2.4 The cell was visited, and it was already ROAD before the grass appeared

`R2_road_pass08_world.json` already shows grass, and the chunkinfo for the same capture already
shows cell 5 at `ESTABLISHED_ROAD` (exposure 73.923 / durable 74.566, cursor 4). At pass04 the
cell was `ESTABLISHED_TRAIL` (exposure 60.315 / durable 60.844, cursor 2). So the cell crossed
into `ESTABLISHED_ROAD` between the capture that still showed dirt and the capture that showed
grass. This is consistent with a coarse write in that interval.

---

## 3. Code-path elimination

The question is which code can produce the observed net change. In the frozen road world the
only two relevant writers of these materials are:

| Write | Code | Active in this run? |
|---|---|---|
| `→ COARSE_DIRT` | `SpatialBehaviorHelper.wearColumnTo` (road wear only) | yes |
| `→ GRASS_BLOCK` | `ResourceRegenerationActuator` line 763 | yes |
| `→ GRASS_BLOCK` | `TerrainMutationSafety.restoreGroundToGrass` (ecology recovery) | no — R2 telemetry reports `regions_processed=0` at every capture |
| `dirt → grass` by vanilla spread | vanilla random tick | no — frozen `level.dat` has `randomTickSpeed=0` |

`SpatialBehaviorHelper.java:270–275` is the **only** production site that writes `COARSE_DIRT`
(outside tests). `ResourceRegenerationActuator.java:763` and
`TerrainMutationSafety.java:173` are the only production sites that write `GRASS_BLOCK`; the
latter is reached only by the ecology manager, which was inactive.

The baseline stack at `(916,-268)` is `dirt, dirt, dirt, stone, …` — it contains **no coarse
dirt anywhere in y 60..99**. Therefore the only way the actuator could have written grass at this
column is if a coarse dirt existed there at the moment it ran, and the only writer that could
have put it there is road wear.

This yields a single causal chain consistent with every observation:

```
baseline dirt at y=69
  -> road wear samples slot 0 and writes COARSE_DIRT (target from compositionFor)
  -> ResourceRegenerationActuator's probe at (916,-268) sees COARSE_DIRT in y 60..99
  -> converts it to GRASS_BLOCK
  -> final snapshot: grass at y=69
```

---

## 4. What is observed and what is inferred

| Step | Status |
|---|---|
| Baseline is dirt at y=69 | **observed** (snapshot) |
| Final is grass at y=69 | **observed** (snapshot) |
| Column is the actuator probe for chunk (57,-17) | **observed** (source + coordinates) |
| Road target at the column is coarse dirt | **observed** (hash + source) |
| Cell reached `ESTABLISHED_ROAD` before pass08 | **observed** (chunkinfo) |
| Cell was visited/sampled | **observed** (cursor advanced; see R2 §3) |
| Road actually wrote `COARSE_DIRT` at this slot | **inferred** (only coarse writer; target is coarse; no coarse in baseline) |
| Actuator converted that coarse to grass | **inferred** (only active grass writer at this column) |
| Exact tick/order of the two writes | **not captured** |

The intermediate coarse state is not in any saved snapshot because the actuator runs on its own
cadence and reverts it well before the next pass-level snapshot; pass-level snapshots cannot see
it.

---

## 5. Root cause (cross-subsystem ownership gap)

The actuator is not doing anything outside its own contract: it converts coarse dirt to grass
when the substrate is recovering. The gap is in the shared classification:

* `TerrainMutationSafety.GroundMaterial` maps only `DIRT_PATH` to `ROAD_SURFACE`
  (`TerrainMutationSafety.java:88`, `:98`).
* `COARSE_DIRT` is classified as natural soil (`:84`, `:104`) and as recoverable ground
  (`:127–128`).
* But `RoadWearModel` writes `COARSE_DIRT` as one of the two **durable** materials of an
  `ESTABLISHED_ROAD` (`RoadWearModel.java:217–219`).

So the "coarse half" of a mature road is not road-owned by the safety model, and any
coarse→grass recovery path — the actuator today, and potentially `restoreGroundToGrass`
elsewhere — can erase it. `ResourceRegenerationActuator` additionally bypasses the shared
`TerrainMutationSafety.restoreGroundToGrass` helper entirely and writes `GRASS_BLOCK` directly.

This is a real defect candidate, but **it was not repaired in this campaign**: the task was to
investigate the residual, and the frozen evidence must remain a record of the original
behaviour. A repair belongs in a separate campaign with its own pre-change record and tests.

---

## 6. Verdict

| Criterion | Verdict | Basis |
|---|---|---|
| R1-A: the observed transition is explained by a concrete, active code path | **PASS** | probe coordinate + target + elimination of all other writers |
| R1-B: the intermediate `coarse_dirt` state was directly captured | **INCONCLUSIVE** | no snapshot between pass04 and pass08 |
| R1-C: the exact tick/order of the two writes is known | **INCONCLUSIVE** | no per-application write log survives |
| R1 overall | **INCONCLUSIVE** | mechanism identified with high confidence; direct intermediate evidence absent |

No PASS is claimed for "the road wrote coarse and the actuator reverted it" as a directly
measured sequence. The correct statement is: **the only mechanism consistent with all frozen
observations is the actuator's fixed probe conversion of a transient road-write coarse dirt.**

---

## 7. Recommended follow-up (not performed here)

1. Give `ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl` the same ownership guard the
   road path uses, and preferably route it through a single
   `TerrainMutationSafety` predicate that distinguishes *durable road composition* from
   *recoverable transitional spoil*. Either coarse dirt on a road cell must be road-owned, or the
   actuator must skip cells whose road stage is `ESTABLISHED_ROAD`.
2. Add a regression test that places a road-owned coarse column at a chunk probe offset and
   asserts the actuator leaves it alone.
3. Re-run a short controlled road pass in an isolated world and capture a per-write log (or a
   per-tick snapshot) so the intermediate coarse state is directly observed rather than inferred.

Until (1) and (3) are done, the residual stays **INCONCLUSIVE**.
