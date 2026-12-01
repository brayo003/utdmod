# UTD 1.4.0 — Implementation Diagnosis

**Candidate:** `utdmod-1.4.0-road-ecology.jar`
**SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Source tree:** `/home/lenovo/Git/new_world` at HEAD `6a99775` (tree already dirty at
preflight; **no source was changed by this campaign**)
**Diagnosis basis:** candidate bytecode + the source tree that produced it + read-only
persisted state and live telemetry. No diagnostic build was made.

This report explains each observed behaviour that failed or limited acceptance. It separates
*candidate defects* (D1–D5) from *analysis-tool defects* (A1) and points to the observability
gaps in `INSTRUMENTATION_GAP_REPORT.md`.

---

## Summary

| ID | Finding | Severity | Acceptance impact |
|---|---|---|---|
| D1 | `RegionEcologyManager` and `TensionSpawnEcology` are not registered; succession/recovery never runs | **Critical** | E3/E4 FAIL, E5/C2r not exercisable |
| D2 | One shared per-chunk sampler cursor couples cells; high-eligibility chunks sample only 2–8 of 16 column slots | **High** | RQ2 continuity FAIL |
| D3 | Topmost-non-air surface lookup makes `short_grass`/leaves permanently block soil wear | **High** | RQ2 continuity FAIL (largest single cause) |
| D4 | Worn composition is immutable; late-stage coarse cannot replace an earlier path | **Low/Medium** | RQ3 minor limitation (5.6 % of worn columns) |
| D5 | Persisted regions are not rehydrated as live regions after restart unless local tension re-crosses 0.02 | **High** | P4b FAIL |
| A1 | Campaign composition analyzer tested eligibility before equality, mislabelling all worn columns `blocked:*` | n/a (tooling) | corrected; reports updated |

---

## D1 — Ecology managers are commented out; succession and recovery never run

### Location

`src/main/java/com/utdmod/UTDMod.java` lines 84–89:

```java
// Independent ecology/supplemental spawn systems are disabled in the deterministic substrate validation path.
// TensionSpawnEcology.register();
// RegionEcologyManager.register();
```

### Mechanism

`RegionEcologyManager` owns the only `END_SERVER_TICK` handler that:

1. selects one region every `REGION_STEP = 4` ticks,
2. reads `RegionHistory` deltas since the previous step,
3. runs `DisturbanceInterpreter` (weights: forestry 1.0, mining 0.12, …; `REFERENCE = 6.0`;
   cap `MAX_PER_STEP = 2.0`),
4. calls `SuccessionModel.update` and advances `succession.updated`, `degrade`, `ground`,
   `veg`, `regen`, `stability`,
5. increments `lowTensionTicks` when `meanTension < 0.35` and gates recovery on 40 low-tension
   ticks,
6. applies surface treatment/decorations.

None of that runs when the handler is unregistered. The static recorders still work because
`TensionEvents` calls them directly (`recordMiningHistory`, `recordCropHarvested`,
`recordAnimalKilled`, `recordStructureBuilt`, `recordFireStarted`). That is why the campaign
saw `treesCut` increment and the local unit reclassify to `forestry` while the region-level
succession snapshot stayed frozen at zero.

### Runtime evidence

- Region 2 after 130 s of real felling: `treesCut = 2`, `blocksMined = 128`, but
  `succession.updated = 0`, stage `HEALTHY`, `degrade = 0`, `ground = 0`, `veg = 1.0`.
- Local unit `[3,0]` did change `type: mining → forestry` with `disturbance = 2.0`, proving the
  event path is live and only the region step is missing.
- Recovery window (120 s forest, 248 s C1 lane): `lowTensionTicks = 0` at every checkpoint.
- Every persisted region in the campaign has `succession.updated = 0`.
- **Bytecode check:** `javap -p -c com/utdmod/UTDMod.class` from the candidate JAR contains no
  `invokestatic com/utdmod/ecology/RegionEcologyManager.register` and no
  `TensionSpawnEcology.register` reference. The build matches the commented-out source; this is
  not a stale-source artifact.

### Impact

The headline "ecological succession" capability is not present in gameplay. Forestry damage,
the degradation ladder and recovery cannot be accepted or rejected on behaviour; they are
structurally unavailable. This alone prevents an overall PASS for a road–ecology candidate.

### Why it matters that this is silent

Nothing in the command surface or logs says the subsystem is off. `/utdserver regioninfo`
prints a `succession` block with `HEALTHY/0`, which looks identical to "no disturbance yet".
The comment says "deterministic substrate validation path", which suggests an intentional
validation configuration; but the shipped gameplay build carries no runtime flag, no
`[UTD-ECOLOGY] disabled` line, and no user-facing indication. If the disable is intentional for
this build, it must be declared; if it is accidental, it is a release blocker.

### Minimal remediation

- Register both managers for the gameplay build (or gate them on an explicit config/flag that
  defaults to enabled for gameplay and disabled only for harness runs).
- Add a one-line startup log: `[UTD-ECOLOGY] RegionEcologyManager registered|disabled`.
- If the deterministic path must keep them off, expose `/utdserver ecology` status so the
  absence is observable.

### Verification

With the manager registered, repeat E3: real felling inside an owned chunk should raise
`succession.updated`, move `degrade` off 0 and (with enough cuts) cross
`EARLY_DISTURBANCE` at `degrade >= 1.0`. Then stop activity and confirm `lowTensionTicks`
advances and recovery terms increase.

---

## D2 — One shared sampler cursor couples all cells in a chunk

### Location

- `src/main/java/com/utdmod/field/GrassWearActuator.java:197` — one
  `ledger.nextSampleCursor(RoadWearModel.COLUMNS_PER_CELL)` call per **eligible cell**.
- `src/main/java/com/utdmod/tension/SpatialTrafficLedger.java:184-188` — advances a single
  per-chunk `sampleCursor` by `advance` modulo `GRID*GRID` (16).
- `src/main/java/com/utdmod/field/RoadWearModel.java:66` — `COLUMNS_PER_CELL = 2`.
- `src/test/java/com/utdmod/tension/SpatialRoadWearTest.java:329` — the unit test calls
  `nextSampleCursor` in a loop *without* interleaving other cells, so it verifies cursor
  cycling, not per-cell reachability.

### Mechanism

The ledger is 4×4 cells of 4×4 columns. Each cell therefore owns 16 column slots. For each
eligible cell, the actuator takes the current cursor and samples two consecutive slots, then
advances the cursor by 2. When a chunk has `E` eligible cells, the cursor advances by `2E` per
tick. A given cell's starting slot therefore advances by `2E (mod 16)` each tick, so it can
reach only

```
2 · 16 / gcd(2E, 16)
```

of its 16 slots:

| Eligible cells E | Cursor step | Reachable slots per cell |
|---:|---:|---:|
| 1 | 2 | 16/16 |
| 2 | 4 | 8/16 |
| 4 | 8 | **4/16** |
| 6 | 12 | 8/16 |
| 8 | 16 | **2/16** |

The cursor is persisted (`spatialTraffic.cursor`) and survives restart, so the deficit is not
reset by reloading a chunk.

### Runtime evidence

- Straight route, final checkpoint, chunk `(-79,83)`: `E = 4`, 36 of 60 expected columns still
  `pending` after 22 passes.
- Chunk `(-75,80)` on the arc has `E = 8`: 26 of 79 expected columns pending.
- Chunk `(-80,83)` has `E = 2`: only 12 of 28 pending (better, consistent with 8/16).
- Across the campaign, 59 straight columns, 40 arc columns and 49 branch columns remain
  `pending` despite repeated passes over the same cells.

### Impact

Wear is sparse and depends on how many other cells in the same chunk are simultaneously
eligible. A traversed route can never fully wear while its chunk has several active cells. This
is the primary *new* cause of incompleteness; decoration shadowing (D3) is the other.

### Minimal remediation

- Give each cell its own cursor (store 16 cursors per chunk, or derive the start slot from
  `(cellIndex * something + tick)`), or
- advance the cursor by a per-cell stride coprime with 16 (e.g. 1, 3, 5) instead of 2, or
- sample `ceil(16/COLUMNS_PER_CELL)` columns per pass so every slot is reachable regardless of
  `E`.
- Replace the unit test with one that simulates `E > 1` cells sharing a ledger and asserts full
  slot coverage after the expected number of ticks.

### Verification

After the fix, a chunk with `E = 4` should reach all 16 slots within 8 ticks and the straight
route's pending count should fall toward zero over 20 passes (subject to D3).

---

## D3 — Surface decoration shadows the soil and blocks wear permanently

### Location

- `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java:279-293` —
  `findSurfaceBlock` scans from `world.getTopY()` down to the first non-air block.
- `src/main/java/com/utdmod/core/TerrainMutationSafety.java:119-121` —
  `canWearAsRoad` accepts only `GRASS_BLOCK` and `DIRT`.
- `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java:210-232` —
  `wearColumnTo` returns `-1` when the topmost block is not eligible.

### Mechanism

Any non-air block above the soil — `short_grass`, `tall_grass`, a flower, a leaf block, a snow
layer, water, a placed plank — becomes "the surface". Since only grass/dirt can be worn, the
soil underneath is unreachable. There is no "clear decoration then wear" step and no
`CREATE_ROAD` intent that bypasses the check. The column is blocked for the lifetime of the
decoration.

This is the same rule that correctly protects stone, water and player-placed blocks (RQ6). The
defect is that *clearable vegetation* is treated identically to *permanent terrain*.

### Runtime evidence

- Straight route: 19 columns with expected wear have `short_grass` as the topmost block;
  `status = blocked:minecraft:short_grass`.
- Arc: 47 `short_grass` + 1 `oak_leaves` blocked columns.
- Branch: 37 `short_grass` blocked columns.
- The protected stone/water fixture columns are also blocked, as intended, so the predicate is
  behaving consistently — the classification of vegetation is the problem.

### Impact

Together with D2 this explains the road's 45.5 % x-column coverage and 18 gaps. Grass tufts are
ubiquitous in the tested plains/taiga, so a "road" will always be perforated unless vegetation
is handled.

### Minimal remediation

- For a `CREATE_ROAD`/wear intent, treat `short_grass`, `tall_grass`, ferns and flowers as
  clearable: remove the decoration (or replace it with air) and then wear the soil, respecting
  the same TOCTOU re-read.
- Keep stone, water, logs, leaves, placed blocks and containers blocked. Leaves are debatable:
  clear them only if the trunk/ground beneath is eligible, otherwise leave the column.
- Add a metric for "decoration cleared" vs "permanent surface skipped" so the two are
  distinguishable (IG3).

### Verification

Repeat the straight route; blocked-by-`short_grass` columns should drop to zero and continuity
should improve. Re-run the protection fixture to confirm stone/water/planks are still untouched.

---

## D4 — Worn composition is immutable, so late-stage coarse never replaces an earlier path

### Location

- `src/main/java/com/utdmod/field/GrassWearActuator.java:203-217` — target chosen from the
  current cell stage, then `wearColumnTo`.
- `src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java:218-224` — returns `-1`
  if `existing == target` or `existing` is not path-eligible; `dirt_path`/`coarse_dirt` are not
  path-eligible.
- `src/main/java/com/utdmod/field/RoadWearModel.java:147-162` — stage map:
  `ESTABLISHED_TRAIL` → path if material `< 0.80`, else dirt;
  `ESTABLISHED_ROAD` → path if material `< 0.65`, else coarse.

### Mechanism

A column first sampled at `ESTABLISHED_TRAIL` with material in `[0.65, 0.80)` becomes
`dirt_path`. When the cell later reaches `ESTABLISHED_ROAD`, the map wants `coarse_dirt` for
that material, but `wearColumnTo` refuses to re-target a path. The reverse transition is also
possible in principle (coarse then trail), though none was observed here.

The overlap band `[0.65, 0.80)` is exactly where the two stages disagree, which is why the
artifact is deterministic and rare rather than random.

### Runtime evidence (corrected composition audit)

| Route | Worn | Match | Mismatch | Rate |
|---|---:|---:|---:|---:|
| Straight | 36 | 33 | 3 | 91.7 % |
| Arc | 88 | 84 | 4 | 95.5 % |
| Branch | 90 | 85 | 5 | 94.4 % |

All 12 mismatches are `dirt_path` where `coarse_dirt` was expected; every material hash lies in
`[0.65,0.80)`; zero coarse-where-path inversions. Details:
`10_ROAD_QUALITY/ANALYSIS/COMPOSITION_CHECK.json`.

### Impact

Minor visual/compositional inconsistency, not a functional or persistence defect. It was
initially over-reported because of analyzer defect A1.

### Minimal remediation

Either:

- allow an explicit upgrade `dirt_path → coarse_dirt` when the stage becomes road (a narrow,
  idempotent exception to immutability), or
- declare composition time-dependent and accept the artifact, documenting the `[0.65,0.80)`
  band.

Do not relax immutability generally: it is what prevents thrash between path and coarse and
protects established surfaces.

---

## D5 — Persisted regions do not become live regions after restart

### Location

- `src/main/java/com/utdmod/core/RegionManager.java:255-280` — `refresh` builds
  `activeChunks` only from **loaded** substrate chunks whose
  `SubstrateObservationModel.computeLocalTension(state) > CHUNK_REGION_FORMATION_THRESHOLD`
  (0.02).
- `src/main/java/com/utdmod/core/RegionPersistentState.java:259-305` — `capture` writes live
  regions and marks absent identities `live = 0`.
- Commands `/utdserver regions` / `regioninfo` read `RegionManager.getRegions()` (live only).

### Mechanism

Hydration loads records and identity allocation, but a `Region` object is only constructed from
currently active chunks. A persisted region that was `DORMANT` at shutdown (mean tension below
0.02, or simply decayed during the restart gap) has no path back to live status when its chunk
loads. The next periodic capture (every 600 ticks / ~30 s) rewrites the record with
`live = 0`.

This is not data loss: geometry, identity ids, histories and local units survive. It is a
*live-continuity* gap: the region stops being an active entity and there is no command that
shows the persisted record, so `/utdserver regions total=0` looks like deletion.

### Runtime evidence

After the clean restart:

- `/utdserver regions` → `total=0` immediately, and after 8 s standing in chunk `[3,0]`
  (forest) and 10 s in chunk `[-78,87]` (C1 lane).
- `chunkinfo -78 87` → `regionIdentity=none`, exposure 95.1.
- `utd_region_state.dat` still held identities 1 and 2; a later read showed both `live=0`.

### Impact

Acceptance claim "regions persist across restart" is only true at the record level, not at the
live-system level. Any feature keyed on a live region (ecology, storms, commands, HUD) silently
stops after a restart until fresh disturbance re-forms a region. Because the ecology manager is
also off (D1), the gameplay consequence is currently masked; once D1 is fixed this becomes a
visible "my forest region forgot me" bug.

### Minimal remediation

Choose and document a policy:

- **Rehydrate:** on chunk load, if a persisted record exists for that chunk, reconstruct a live
  `Region` with its stored history/succession and let normal decay apply from there.
- **Decay explicitly:** keep the current behavior but expose records and the last-seen tick, and
  state that a region must be re-formed by new substrate activity.

Either way, `/utdserver regions` should be able to show persisted-but-not-live records
(IG1/IG2).

### Verification

Restart a world with a DORMANT region, load its owned chunk, and assert the chosen policy:
either `regions total>=1` with identical identity/history, or `total=0` with a visible
`record state=DORMANT live=false` and a documented re-formation requirement.

---

## A1 — Campaign composition analyzer mislabelled worn columns (tooling, corrected)

`tools/roadstate.py` originally evaluated:

```python
if exp is None:              no_expectation
elif not eligible:           blocked:<block>
elif solid == exp:           applied
...
```

Because `dirt_path`/`coarse_dirt` are not "eligible" for further wear, the second branch fired
before the equality branch, labelling every worn column `blocked:*`. This produced the first
reading "0/114 applied, 26 path-where-coarse, 10 coarse-where-path". The corrected audit
(`tools/composition_check.py`) recomputes from `(x, z, stage, block)` and finds 33/36 matching
for the straight route (91.7 %), 84/88 for the arc, 85/90 for the branch. The tool was fixed so
future captures classify correctly; the checkpoint JSON's stored `status` field is left as
recorded and is superseded by `COMPOSITION_CHECK.json`.

This was an evidence-generation bug, not a candidate defect. It is recorded because the
campaign's initial reports used the wrong numbers and were corrected.

---

## What was *not* diagnosed as a defect

| Observation | Why it is not a candidate defect |
|---|---|
| `dirt` remaining on the straight lane (4 columns at final) | `EXPOSED_DIRT` is a legitimate `INITIAL_WEAR` product; those columns sit in cells that did not reach a later stage. |
| `coarse_dirt` appearing on the trunk | Correct `ESTABLISHED_ROAD` composition for material `>= 0.65`. |
| Region maturity hovering around 0.03–0.08 | These are one-chunk `DORMANT` regions with low mean tension; no threshold was crossed. |
| Local unit `disturbance = 2.0` while region `degrade = 0` | Expected consequence of D1: local layer updates, region step does not. |
| `/utdserver regions total=0` at baseline | No region had formed at that site; `/utdserver chunkinfo` also showed exposure 0. |
| Client render/simulation warning | Client option clamped after host-memory tuning; server-side metrics unaffected. |

---

## Source and artifact integrity

- Candidate JAR: `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
  (build output and client copy identical, verified before and after the campaign).
- Git HEAD: `6a997755b235f5bd84590bc8d583b8cd8560973e`; `git status` for `src/`,
  `build.gradle`, `gradle.properties` identical to the preflight snapshot.
- No source/config/threshold edit, no commit/reset/stash/clean, no diagnostic build.
- Bytecode evidence extracted read-only to `/tmp/opencode/utdjar` with `unzip` + `javap`.
