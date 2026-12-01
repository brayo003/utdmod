# R2 — the road-stage composition miss at `(884, -268)` and the corrected D4 census

Campaign: `UTD_ROAD_ECOLOGY_RESIDUALS_20261118`
Status: **original "unsampled" explanation falsified; corrected census produced; exact cause still INCONCLUSIVE**
Frozen source campaign: `validation/UTD_ROAD_ECOLOGY_CLOSURE/` (manifest
`37f02b257669cfc52138bb06837721cc54fe53772591f97585ad00a58cba703f`, unmodified)

This is a new analysis. The frozen `33/34` verdict and its `R2_ANALYSIS.md` text are quoted, not
rewritten. Every new number is in `R2/r2_verification.json`, reproduced by
`tools/verify_residuals.py`.

---

## 1. The residual as recorded in the frozen campaign

From `70_VERDICTS/R2_ANALYSIS.md` (frozen), D4 restricted to `ESTABLISHED_ROAD` cells:

> band columns in road-stage cells: 34
> band → coarse_dirt: 33
> band → dirt_path: 0
> band → other: 1

From `70_VERDICTS/D4_VERDICT.md` (frozen):

> **Gameplay: PASS** — 33/34 band columns at the final lattice material, zero downgrades.
> The single unsampled band column is disclosed.

The frozen explanation for the one miss was that the column **never received a band write; left
unsampled**.

---

## 2. Falsification of "left unsampled"

The residual column `(884, -268)` is in chunk `(55, -17)`, cell index 5, cell coordinate
`(221, -67)`, local slot 0. The frozen ledger records the cell's sampling cursor at each
labelled capture:

| Capture | Cursor (stored) | Cell stage | Exposure / durable |
|---|---|---|---|
| `R2_road_pass04` | 0 | `ESTABLISHED_TRAIL` | 44.302 / 44.510 |
| `R2_road_pass08` | 4 | `ESTABLISHED_TRAIL` | 58.179 / 58.451 |
| `R2_road_pass12` | 14 | `ESTABLISHED_ROAD` | 71.627 / 71.963 |
| `R2_road_final` | 6 | `ESTABLISHED_ROAD` | 71.324 / 71.938 |

The cursor **advanced through multiple positions**, including 0. `GrassWearActuator` selects
`COLUMNS_PER_CELL = 2` slots per eligible cell per pass:

```java
int cursor = ledger.nextSampleCursor(index, RoadWearModel.COLUMNS_PER_CELL);
for (int c = 0; c < COLUMNS_PER_CELL; c++) {
    int slot = Math.floorMod(cursor + c, slotSize);   // slotSize = 4*4 = 16
    int x = startX + gx*4 + (slot % 4);
    int z = startZ + gz*4 + (slot / 4);
```

`(884, -268)` is local slot 0, so it is sampled whenever the cursor is 0 or 15. After the
pass12 capture (stored cursor 14) the cycle continues 14 → 0 → 2 → 4 → 6; the call that returns
0 samples slots **0 and 1**, i.e. it samples `(884, -268)` while the cell is already
`ESTABLISHED_ROAD`.

Therefore the cell was not "left unsampled". The frozen wording is a hypothesis that the cursor
data contradicts. **(Falsified.)**

---

## 3. The corrected D4 definition

The frozen band was defined as:

```
material ∈ [0.65, 0.80) and density < 0.93
```

The production model does not use that interval. `RoadWearModel.compositionFor`
(`RoadWearModel.java:204–222`) targets:

| Stage | Condition | Target |
|---|---|---|
| `ESTABLISHED_ROAD` | `density < 0.93 && material < 0.65` | `DIRT_PATH` |
| `ESTABLISHED_ROAD` | `density < 0.93 && material ≥ 0.65` | `COARSE_DIRT` |
| `ESTABLISHED_TRAIL` | `density < 0.74 && material < 0.80` | `DIRT_PATH` |
| `ESTABLISHED_TRAIL` | `density < 0.74 && material ≥ 0.80` | `EXPOSED_DIRT` |
| `INITIAL_WEAR` | `density < 0.30` | `EXPOSED_DIRT` |

So the production coarse target is **`material ≥ 0.65`**, not `[0.65, 0.80)`. The frozen `34`
band columns are a strict subset of the production coarse-target set. The `33/34` metric is
therefore a **partial metric**, not a count of every column the production lattice asked to be
coarse.

The corrected census below uses the production target directly, over the same route box and the
same final `ESTABLISHED_ROAD` cells.

---

## 4. Corrected production census (new)

Route box `x ∈ [864, 927]`, `z ∈ [-272, -263]`; only columns whose final cell stage is
`ESTABLISHED_ROAD`; only columns whose production target is not `NONE`.

| Target | Outcome | Baseline eligibility | Columns |
|---|---|---|---|
| `COARSE_DIRT` | coarse dirt | eligible soil | **63** |
| `COARSE_DIRT` | grass block | eligible soil | **2** (`884,-268`, `916,-268`) |
| `COARSE_DIRT` | oak log | non-soil baseline | **2** (`873,-267`, `892,-265`) |
| `DIRT_PATH` | dirt path | eligible soil | **141** |
| `DIRT_PATH` | oak log | non-soil baseline | **3** (`864,-265`, `870,-265`, `888,-266`) |

Totals:

| Metric | Value |
|---|---|
| production-target columns | 211 |
| columns at the requested target | 204 |
| misses | **7** |
| misses that are structurally ineligible (surface is a tree trunk) | **5** |
| misses on eligible soil | **2** |
| eligible misses that are actuator probe columns | **2 / 2** |

The five oak-log misses are not refusals of the lattice: `SpatialBehaviorHelper.wearColumnTo`
resolves the surface via `findSurfaceBlock`, finds a non-soil trunk, and `canProgress` refuses
non-soil. They are outside the mutation contract by design.

The two eligible misses are **both** the fixed resource-regeneration probe columns of their
chunks:

| Column | Chunk | Probe | Baseline | Final |
|---|---|---|---|---|
| `884, -268` | `55, -17` | `55*16+4, -17*16+4` = `884, -268` | grass @ 67 | grass @ 67 |
| `916, -268` | `57, -17` | `57*16+4, -17*16+4` = `916, -268` | dirt @ 69 | grass @ 69 |

This is the same actuator discussed in `R1/R1_ANALYSIS.md`: it scans y=60..99 at the probe
column and converts the first `COARSE_DIRT` to `GRASS_BLOCK`.

---

## 5. What happened at `(884, -268)`

`(884, -268)` is special because its baseline surface was already grass. The sequence consistent
with all data is:

```
baseline grass at y=67
  -> road wear reaches ESTABLISHED_ROAD and samples slot 0 (cursor 0)
  -> writes COARSE_DIRT (target: material 0.727 ≥ 0.65, density 0.745 < 0.93)
  -> actuator probe at (884,-268) converts COARSE_DIRT -> GRASS_BLOCK
  -> final snapshot: grass at y=67
```

Because the net change is grass → grass, the column does **not** appear in the world diff's
`changed_columns` (which only lists net transitions). It is visible only through the
composition census, which compares the *expected* lattice target to the final material. That is
why the frozen analysis saw "1 band → other" and inferred "never written".

The cursor evidence shows the cell was visited and slot 0 was sampled while the cell was
`ESTABLISHED_ROAD`; the road target is coarse; the only code that can turn coarse back into grass
at that column is the actuator's probe. So the "unsampled" explanation is not merely
unsupported — it is contradicted by the cursor sequence.

What is **not** provable from the frozen artifacts is the exact per-write order (whether the
actuator ran between the road write and the next snapshot, or whether the road write was refused
for a chunk-load/TOCTOU reason on that specific call). No per-application write log survives.
The final world snapshot is byte-identical to pass12, so any coarse write in the final interval
was reverted before the save.

---

## 6. Verdict

| Criterion | Verdict | Basis |
|---|---|---|
| R2-A: the frozen "left unsampled" explanation is correct | **FAIL** | cursor advanced through 0; slot 0 was sampled while the cell was ROAD |
| R2-B: the corrected production census is reproducible | **PASS** | re-derived from frozen snapshots + source constants; `R2/r2_verification.json` |
| R2-C: the frozen `33/34` metric covers the whole production coarse target | **FAIL** | production uses `material ≥ 0.65`, frozen band was `[0.65,0.80)`; corrected set is 67 coarse-target columns, not 34 |
| R2-D: the exact cause of the one eligible miss is directly observed | **INCONCLUSIVE** | no per-write log; actuator mechanism is the only consistent one |
| R2 overall | **INCONCLUSIVE** | original explanation refuted; mechanism identified; timeline not captured |

The correct restatement of D4 is therefore:

> In the road-stage cells the production lattice requested 65 coarse-dirt columns on eligible
> soil and 141 dirt-path columns. 63 coarse and all 141 path columns ended at the requested
> material. The 2 coarse misses are the resource-regeneration probe columns of chunks
> `(55,-17)` and `(57,-17)`; a third coarse and three path columns had tree-trunk surfaces and
> are outside the mutation contract. No downgrade was observed.

That restatement is stronger and more honest than "33/34, one unsampled". It does not change the
frozen verdict's engineering result (zero downgrades), but it removes the unsupported
"unsampled" explanation and records the actuator interaction.

---

## 7. Recommended follow-up (not performed here)

1. Resolve the ownership gap described in `R1/R1_ANALYSIS.md` §5 so a durable road coarse
   column is not treated as recoverable ground.
2. Re-run the 12-pass road protocol with a per-write or per-tick log at the six probe columns so
   the intermediate states are observed directly.
3. If the gap is fixed, re-derive D4 with the production target set defined in §3; the `33/34`
   band metric should be retired as a partial metric.
