# Straight-route road quality (RQ1–RQ3, RQ8)

Site: plains, main corridor `x=-1272..-1240`, `z≈1339`, box `(-1276,1333)-(-1237,1346)`.
Driver: real Baritone `#goto` waypoints, 22 cumulative passes (8 checkpoints).
All metrics are read-only reconstructions from saved chunks plus `chunk_tension_data.dat`.

## Formation timeline

| Cumulative passes | Worn columns | dirt_path | coarse_dirt | dirt | Cell stages |
|---:|---:|---:|---:|---:|---|
| 0 | 0 | 0 | 0 | 0 | none |
| 1 | 0 | 0 | 0 | 0 | none |
| 2 | 0 | 0 | 0 | 0 | none |
| 6 | 0 | 0 | 0 | 20 | 8 × INITIAL_WEAR |
| 10 | 2 | 2 | 0 | 18 | 7 × INITIAL_WEAR, 1 × ESTABLISHED_TRAIL |
| 14 | 24 | 24 | 0 | 10 | 8 × ESTABLISHED_TRAIL |
| 18 | 26 | 24 | 2 | 9 | 7 × ESTABLISHED_TRAIL, 1 × ESTABLISHED_ROAD |
| 22 | 36 | 26 | 10 | 4 | 1 × ESTABLISHED_TRAIL, 7 × ESTABLISHED_ROAD |

Stage thresholds are 20 / 40 / 72 wear units and the observed crossings at ≈6 / ≈10 / ≈18
passes correspond to ≈4.7 wear per pass. Formation is therefore **causally real** and follows
the expected threshold ladder (RQ1 PASS).

## Final geometry (22 passes)

| Metric | Value |
|---|---|
| Route x-columns | 33 |
| Covered x-columns | 15 (45.5 %) |
| Mean width | 2.40 blocks |
| Max width | 4 blocks |
| Centre standard deviation | 0.507 blocks |
| Separate worn runs | 5 |
| Gaps (x with no worn column) | 18 |
| Longest gap | 4 blocks |

The centre line is stable (widths 2–4, centre SD 0.51), but the surface is **not continuous**:
18 of 33 travelled x-columns have no worn block, including runs of four consecutive columns.
Treating "a coherent traversable road" as the acceptance target, RQ2 **FAIL**.

## Why the surface is incomplete

At the final checkpoint the measured box contains 114 columns for which the cell stage expects
a wear composition:

| Outcome | Columns |
|---|---:|
| `applied` (actual == expected) | 33 |
| material mismatch (expected coarse, already `dirt_path`) | 3 |
| `pending` (eligible grass/dirt, never sampled) | 59 |
| blocked by `short_grass` at the surface | 19 |

The earlier `status` field stored inside the checkpoint JSON labelled every already-worn column
`blocked:*` because the analyzer checked "is this block eligible for wear?" before "does it
match the expected composition?". The corrected audit is
`ANALYSIS/COMPOSITION_CHECK.json` (`tools/composition_check.py`); it recomputes from
`(x, z, stage, actual block)` and does not use the stored status. The composition table above
uses the corrected classification. The continuity conclusion is unchanged: 78 of the 114
expected columns are still unworn.

Two independent defects are visible:

1. **Bounded sampler coverage.** `GrassWearActuator.wearSpatialTraffic` calls the *single
   per-chunk* `SpatialTrafficLedger.nextSampleCursor(2)` once for every eligible cell. When a
   chunk has `E` eligible cells, the cursor advances by `2E` per tick. The number of column
   slots each cell can ever visit is `2 · 16 / gcd(2E,16)`: 8/16 for E=2, **4/16 for E=4**,
   8/16 for E=6, **2/16 for E=8**. The source comment and the unit test
   (`samplingCursorCyclesWithinBounds`) assume one cursor per cell, so this coupling is not
   tested. The straight route's worst chunk, `(-79,83)`, has E=4 and 36 of 60 expected columns
   still pending after 22 passes.
2. **Surface decoration shadowing.** `SpatialBehaviorHelper.findSurfaceBlock` returns the
   topmost non-air block; `canWearAsRoad` accepts only grass/dirt. A `short_grass`/`tall_grass`
   tuft therefore hides the soil and blocks that column forever, even under a `CREATE_ROAD`
   intent. This accounts for the 19 permanently blocked columns (and 47 on the curved route).

## Composition (RQ3) — PASS with a late-stage limitation

`wearColumnTo` is idempotent: once a column is `dirt_path` or `coarse_dirt` it is never
re-targeted. The final snapshot nevertheless matches the stage map for almost every worn
column:

| Route | Worn | Applied at final stage | Mismatch | Accuracy |
|---|---:|---:|---:|---:|
| Straight | 36 | 33 | 3 | 91.7 % |
| Arc | 88 | 84 | 4 | 95.5 % |
| Branch | 90 | 85 | 5 | 94.4 % |

All 12 mismatches across the three routes are `dirt_path` where `coarse_dirt` was expected, and
**every one has a material hash in `[0.65, 0.80)`** — the overlap band where
`ESTABLISHED_TRAIL` wants a path (`material < 0.80`) and `ESTABLISHED_ROAD` wants coarse
(`material >= 0.65`). Those columns were first sampled while the cell was still a trail and
cannot be upgraded after the cell becomes a road. There are zero `coarse_dirt`-where-path
inversions. Composition is therefore deterministic and correct for 92–95 % of worn columns,
with a small, mechanistically explained immutability artifact. RQ3 **PASS with limitation**;
the earlier "0 applied" reading was an analyzer defect, corrected here.

## Persistence (RQ8)

`70_PERSISTENCE/PS_before_restart.json` vs `PS_after_restart.json`: worn 85, `dirt_path` 66,
`coarse_dirt` 19, stage histogram unchanged in the same box, and 0 per-column solid diffs
across a clean server stop/start. RQ8 PASS.
