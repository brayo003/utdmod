# UTD 1.4.0 — Post-Campaign Deep Validation: Experiment Ledger

**Campaign date:** 2026-11-17 (UTC+03)
**Candidate:** `utdmod-1.4.0-road-ecology.jar`
**SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
**Evidence root:** `validation/UTD_140_POSTCAMPAIGN_DEEP_VALIDATION/`
**Frozen prior campaign:** `validation/UTD_140_LIVE_BARITONE_20261117/` (unmodified)
**Status vocabulary:** **PASS** / **FAIL** / **INCONCLUSIVE** / **NOT RUN** / **NOT EXERCISED**

This ledger records every experiment performed in this campaign. Each entry states the
objective, hypothesis, initial conditions, actions, measurements, result, evidence path,
limitations and classification. Where a subsystem could not be exercised at all, the entry says
so explicitly instead of inferring a result.

---

## 0. Campaign invariants

| Invariant | Value / check | Evidence |
|---|---|---|
| Candidate JAR byte-identical | `1b5c695e…846cd4e` at start and end | `00_PREFLIGHT/candidate_hashes.txt` |
| Client mod copy identical | same SHA-256 as build output | `00_PREFLIGHT/candidate_client_hash.txt` |
| Git HEAD unchanged | `6a997755b235f5bd84590bc8d583b8cd8560973e` | `00_PREFLIGHT/git_head.txt` |
| Source/build status unchanged during campaign | `git status` for `src/`, `build.gradle`, `gradle.properties` identical to preflight snapshot | `00_PREFLIGHT/git_status_before.txt` vs final check |
| No commit/reset/stash/clean | none performed | command log in conversation record |
| Prior campaign untouched | no writes to `UTD_140_LIVE_BARITONE_20261117/` | file mtimes / directory listing |
| Fresh world only | `/tmp/opencode/utd140pc/server/world`, seed `utd140postcampaign` | `00_PREFLIGHT/environment.txt` |
| No UTD state seeded | no edits to `chunk_tension_data.dat` / `utd_region_state.dat`; all observed state produced by real play | `00_PREFLIGHT/admin_actions.txt` |
| Admin fixtures documented | tool grants, teleports, protection-lane blocks only | `00_PREFLIGHT/admin_actions.txt` |
| Diagnostics read-only | saved-region reader + RCON queries only | `tools/roadstate.py`, `tools/anvil.py` |

**Environment.** Fabric 1.20.4 dedicated server, Java 17, `-Xms768m -Xmx1536m`, G1GC, RCON
25585; Fabric 1.20.4 client with Baritone 1.10.7 and the candidate JAR, `-Xmx1100m`, render
distance 3, simulation distance 4, max FPS 20. Gamerules: daylight/weather cycles off,
mob spawning off, difficulty Peaceful, `randomTickSpeed=3`. Full details in
`00_PREFLIGHT/environment.txt`.

**Admin actions (campaign fixtures, not UTD state manipulation).** Four tool grants
(diamond pickaxe, diamond axe, 16 bread, 64 torches), teleports between real runs, and the
R6 protection-lane block fixture (19 non-soil surface columns + 3-column one-deep water pool).
None of these writes a UTD field, region identity, exposure, wear, succession or ecology
value. Exact commands, times and log lines: `00_PREFLIGHT/admin_actions.txt`.

---

## 1. Preflight

| ID | Objective | Measurement | Result | Classification | Evidence |
|---|---|---|---|---|---|
| P0 | Confirm the candidate is the frozen build | SHA-256 of build output and client copy | both `1b5c695e…846cd4e` | **PASS** | `00_PREFLIGHT/candidate_hashes.txt`, `candidate_client_hash.txt` |
| P1 | Confirm a clean, isolated live environment | process args, mod list, world seed, gamerules, baseline telemetry | one `utdmod` JAR on each side; fresh world; no regions; zero exposure at all planned sites | **PASS** | `00_PREFLIGHT/environment.txt`, `baseline_live_state.txt`, `baseline_regions.txt` |
| P2 | Confirm the Git/source tree is not modified by the campaign | preflight vs final `git status` | identical; HEAD unchanged | **PASS** | `00_PREFLIGHT/git_status_before.txt`, `git_head.txt` |

---

## 2. Road formation and quality

Driver: real Baritone `#goto` waypoint chains. Every checkpoint is a read-only reconstruction
from saved chunks plus `chunk_tension_data.dat`. Route definitions live in `tools/road_run.py`.

| ID | Question | Classification |
|---|---|---|
| RQ1 | Does repeated real walking create road wear through the documented stage ladder? | **PASS** |
| RQ2 | Is the resulting road a continuous traversable surface? | **FAIL** |
| RQ3 | Does composition match the final stage's material map? | **PASS with minor limitation** |
| RQ4 | Does a curved route produce a surface that follows the intended polyline? | **PASS** |
| RQ5 | Do branches form and connect to the trunk? | **FAIL (connectivity)** — geometry present |
| RQ6 | Is wear terrain-aware (does not overwrite stone/water/placed blocks)? | **PASS** |
| RQ7 | Is wear monotonic across repeated passes (no regression of worn columns)? | **PASS** |
| RQ8 | Does road geometry/composition survive a clean restart? | **PASS** |

### RQ1 — organic formation and threshold ladder

- **Objective:** confirm wear is produced by real traversal, not by fixture state, and that it
  crosses the documented stage thresholds (20 / 40 / 72 wear units).
- **Hypothesis:** wear accumulates per pass and stage transitions occur progressively.
- **Initial conditions:** pristine plains lane `x=-1272..-1240, z≈1339`; 0 worn columns,
  0 road exposure; baseline `main_a_pass00.json`.
- **Actions:** 22 real Baritone passes, alternating direction, checkpoints at 0/1/2/6/10/14/18/22.
- **Measurements:** worn columns per checkpoint, cell stage histogram, composition counts.
- **Result:** 0 → 20 `dirt` at 6 passes (`INITIAL_WEAR`), first `dirt_path` at 10 passes
  (`ESTABLISHED_TRAIL`), first `ESTABLISHED_ROAD` at 18 passes, 36 worn columns at 22 passes.
  ≈4.7 wear units per pass, consistent with the threshold ladder.
- **Evidence:** `10_ROAD_QUALITY/main_b_pass*.json`, `10_ROAD_QUALITY/ANALYSIS/road_metrics.json`,
  `ANALYSIS/formation_curve.png`.
- **Limitations:** wear-unit values are reconstructed from stage thresholds and composition,
  not read from an in-JAR counter (see IG3/IG4); pass cadence is human-driven.
- **Classification: PASS** (formation causality).

### RQ2 — surface continuity

- **Objective:** determine whether the formed road is a coherent traversable line.
- **Hypothesis:** repeated passes should converge on a continuous worn strip.
- **Initial conditions:** same pristine lane.
- **Actions:** accumulate 22 passes; reconstruct the per-x worn width profile.
- **Measurements:** coverage, width, centre deviation, gap count, longest gap.
- **Result:** 15/33 x-columns covered (45.5 %), mean width 2.40, max 4, centre SD 0.507,
  18 gaps, longest gap 4 columns, 5 separate worn runs. Worn columns: 36 (26 `dirt_path`,
  10 `coarse_dirt`).
- **Evidence:** `10_ROAD_QUALITY/ANALYSIS/ROAD_QUALITY_SUMMARY.md`,
  `ANALYSIS/final_width_profile.png`, `main_b_pass20.json`.
- **Limitations:** acceptance target "continuous" is an analyst criterion; the candidate itself
  does not define a continuity threshold.
- **Classification: FAIL** (not continuous).

### RQ3 — composition

- **Objective:** check whether final materials match the final stage's deterministic
  composition map.
- **Hypothesis:** every worn column should end as `dirt_path` or `coarse_dirt` per the
  density/material hash for its final stage.
- **Initial conditions:** same lane, 22 passes.
- **Actions:** compare actual block against `RoadWearModel.compositionFor(x,z,stage)`;
  recompute status without the checkpoint's stored `status` field (see limitation).
- **Measurements:** applied / material mismatch / pending / decoration-blocked columns.
- **Result:** 33 of 36 worn columns (91.7 %) match the final expected composition; 3 are
  `dirt_path` where `coarse_dirt` was expected. All 3 have material hash in `[0.65,0.80)` —
  the band where `ESTABLISHED_TRAIL` wants a path and `ESTABLISHED_ROAD` wants coarse — and
  were first sampled while the cell was still a trail. There are zero
  `coarse_dirt`-where-path inversions. Across routes: arc 84/88 (95.5 %), branch 85/90
  (94.4 %). Of the 114 expected straight columns, 33 are applied, 3 mismatch, 59 pending and
  19 decoration-blocked.
- **Evidence:** `10_ROAD_QUALITY/ANALYSIS/COMPOSITION_CHECK.json`,
  `tools/composition_check.py`, `ROAD_QUALITY_SUMMARY.md`.
- **Limitations:** the checkpoint JSON stores a `status` field from an earlier analyzer that
  tested "eligible for wear" before "matches expectation", so every worn column was labelled
  `blocked:*`. The corrected audit recomputes from `(x, z, stage, block)` and supersedes those
  labels. The material map is reconstructed in `tools/roadstate.py`; no in-JAR counter exists
  (IG3).
- **Classification: PASS with minor limitation** (late-stage coarse cannot overwrite an
  earlier path; 5.6 % of worn columns across the campaign).

### RQ4 — curved geometry

- **Objective:** measure fidelity of wear to an intended arc.
- **Hypothesis:** wear stays within ~1–2 blocks of the walked polyline.
- **Initial conditions:** pristine arc `(-1216,1300) … (-1184,1307)`; 0 worn.
- **Actions:** 16 real Baritone passes over the polyline.
- **Measurements:** for 64 polyline samples, distance to the nearest worn column.
- **Result:** 88 worn columns (85 path, 3 coarse); 57/64 ≤ 1 block (89.1 %), 62/64 ≤ 2 blocks
  (96.9 %), median 0.361, p90 1.16, max 3.162 at the final hook.
- **Evidence:** `20_ROAD_GEOMETRY/arc_run_pass*.json`, `ANALYSIS/arc_deviation.png`,
  `ANALYSIS/ROAD_GEOMETRY_SUMMARY.md`.
- **Limitations:** single arc, no repeat route shape; the outer bend has higher error.
- **Classification: PASS** (curve fidelity).

### RQ5 — branch geometry and connectivity

- **Objective:** determine whether walking a trunk plus two arms produces connected branches.
- **Hypothesis:** both arms should join the trunk and be continuously walkable.
- **Initial conditions:** existing trunk from RQ1; pristine north/south arms at `x≈-1256`
  and `x≈-1264`.
- **Actions:** 10 real passes trunk → north arm → south arm → trunk.
- **Measurements:** worn columns per region, per-x width profiles, continuity gaps.
- **Result:** 90 worn overall. Trunk 81 (62 path, 19 coarse), north arm 16 (12/4),
  south arm 10 (9/1). North arm has a 2-column break (`z=1333–1334`) between trunk and tip;
  south arm is a dotted line with 2-column gaps (coverage 7/9 x-columns, mean width 2.43).
  Trunk profile: 23/33 covered, mean width 3.39, 10 gaps, longest 3.
- **Evidence:** `20_ROAD_GEOMETRY/branch_run_pass*.json`, `ANALYSIS/branch_formation.png`,
  `ANALYSIS/ROAD_GEOMETRY_SUMMARY.md`.
- **Limitations:** route is short relative to pass count; coarse dirt on the trunk is inherited
  from RQ1 rather than newly formed.
- **Classification: FAIL for connectivity** (branch geometry is recognisable and anchored but
  not continuous).

### RQ6 — terrain-aware protection

- **Objective:** verify wear never overwrites non-soil terrain or established surfaces.
- **Hypothesis:** stone, gravel, cobblestone, sand, water and player-placed planks are left
  unchanged; adjacent grass can still wear.
- **Initial conditions:** lane `z=1360`; 19 surface columns replaced with stone/gravel/
  cobblestone/sand/oak planks/andesite and a 3-column one-deep water pool
  (`20_ROAD_GEOMETRY/protect_setup.json`); plus a natural 5-column stone crossing on the C1
  lane at `x=-1246..-1242, z=1396`.
- **Actions:** 8 real passes over the fixture lane; 12 real passes over the natural crossing
  (C1b).
- **Measurements:** block identity of every placed/water/stone column; lane exposure;
  adjacent grass wear; `status` fields `blocked:*`.
- **Result:** 19/19 placed columns and 3/3 water surfaces unchanged;
  `protect_run_pass08.json` marks 1 stone, 3 cobblestone, 1 sand, 1 water and 2 oak-plank
  expectations as `blocked:*`; 5/5 natural stone columns unchanged after 12 passes while
  adjacent grass became `dirt_path`.
- **Evidence:** `20_ROAD_GEOMETRY/protect_run_pass*.json`, `protect_setup.json`,
  `50_COMBINED_SYSTEMS/C1b_pass00/12.json`, `ROAD_GEOMETRY_SUMMARY.md`.
- **Limitations:** the fixture lane only reached `INITIAL_WEAR`, so the fixture alone does not
  demonstrate grass→path contrast; the C1 natural stone crossing supplies that contrast.
- **Classification: PASS.**

### RQ7 — monotonicity across passes

- **Objective:** confirm wear does not regress as passes accumulate.
- **Hypothesis:** worn count is non-decreasing.
- **Initial conditions:** the three road routes.
- **Actions:** compare consecutive checkpoints.
- **Measurements:** worn / path / coarse / dirt series.
- **Result:** straight 0,0,0,0,2,24,26,36; arc 0,4,66,88 (checkpoints 0/8/12/16);
  branch 36,78,86,90. No checkpoint loses a worn column. `dirt` (initial-wear marker)
  decreases as columns promote to path, which is the intended promotion direction.
- **Evidence:** `road_metrics.json` `series` arrays.
- **Limitations:** checkpoints are sparse; a regression between checkpoints could be missed.
- **Classification: PASS.**

### RQ8 — restart persistence

See P4a. **PASS** (0 per-column diffs; identical stage histogram).

---

## 3. Forestry ecology and succession

Site: taiga/forest box `x=32..80, z=0..48`; region bootstrap at natural stone outcrop
`x≈55, z≈12`. All actions real Baritone survival.

| ID | Question | Classification |
|---|---|---|
| E1 | Is the forest site pristine before the experiment? | **PASS** |
| E2 | Does real mining create a region identity/owned chunk? | **PASS** |
| E3 | Does real tree felling drive succession/ground degradation? | **FAIL** |
| E4 | Can the degradation ladder be entered at all? | **FAIL (not connected by construction)** |
| E5 | Does recovery run after disturbance stops? | **NOT EXERCISED** |

### E1 — pristine forest baseline

- **Objective:** establish an untouched control for ecology.
- **Hypothesis:** no region owns the forest chunks and no road/exposure exists there.
- **Initial conditions:** fresh world; forest box unvisited.
- **Actions:** teleport to `(46.5,76,20.5)`, capture baseline.
- **Measurements:** region list, owned chunks, exposure, block census.
- **Result:** no owned forest chunk; only road-site region 1 (`chunk -78,87`) exists; 245
  surface spruce-log columns, 2211 spruce leaves, 1385 grass blocks, 4240 dirt.
- **Evidence:** `30_ECOLOGY_FORESTRY/E1_baseline.json`.
- **Limitations:** a village path contributes 36 baseline `dirt_path` columns inside the box;
  those are excluded from ecology claims.
- **Classification: PASS.**

### E2 — region bootstrap by real mining

- **Objective:** create a genuine region in the forest area without touching UTD state.
- **Hypothesis:** concentrated stone mining raises local tension above 0.02 and forms a region.
- **Initial conditions:** E1 baseline; no forest region.
- **Actions:** teleport to `(55.5,67,12.5)`, `#mine stone` for 80 s.
- **Measurements:** `regions`, `regioninfo`, region history, owned chunk, maturity.
- **Result:** region identity 2, chunk `[3,0]`, 82 blocks mined at checkpoint, maturity 0.0265,
  state `DORMANT`; by the later felling checkpoint it recorded 115 then 128 blocks mined.
- **Evidence:** `E1_mine00.json`, `E1_mine01.json`.
- **Limitations:** the region is small (one chunk) and DORMANT; no attempt to grow it.
- **Classification: PASS.**

### E3 — concentrated real felling

- **Objective:** test whether real tree removal damages local ecology.
- **Hypothesis:** felling inside an owned chunk increments `treesCut`, feeds the disturbance
  interpreter, and moves succession off `HEALTHY`.
- **Initial conditions:** region 2 owns `chunk [3,0]`; 245 log columns; succession `HEALTHY`,
  `succession.updated=0`.
- **Actions:** `#mine spruce_log` for 130 s from `(56.5,69,8.5)`, checkpoints at 60/120/end.
- **Measurements:** log/leaf census, `treesCut`, `blocksMined`, `succession.*`, local unit type.
- **Result:** 15 log columns removed (245→230) and 62 leaves (2211→2149); `blocksMined`
  115→128; `treesCut` 0→2 (only two cuts fell inside the owned chunk); stage stayed `HEALTHY`,
  `succession.updated` stayed 0, `degrade/ground = 0`, `veg = 1.0`. Local unit `[3,0]`
  changed type `mining → forestry` with disturbance 2.0, but its stage/degrade stayed
  `HEALTHY/0`.
- **Evidence:** `E1_fell00/060/120/end.json`, `ECOLOGY_SUMMARY.md`.
- **Limitations:** Baritone chose the nearest log and dispersed cuts across neighbouring
  chunks, so only 2 cuts were attributed to region 2. A tighter pattern would raise the
  attributed count but cannot change the `succession.updated=0` result (see E4).
- **Classification: FAIL.**

### E4 — degradation ladder

- **Objective:** enter `HEALTHY → EARLY_DISTURBANCE → …`.
- **Hypothesis:** attributed disturbance should call `SuccessionModel.update` and raise
  `degrade` past 1.0.
- **Initial conditions:** E3 end state; region 2 with `treesCut=2`.
- **Actions:** none beyond E3; repeated checkpoints over the felling window.
- **Measurements:** persisted `succession.updated`, `degrade`, `ground`, `veg`, stage.
- **Result:** exactly zero succession updates. Root cause confirmed in source:
  `src/main/java/com/utdmod/UTDMod.java` lines 88–89 comment out both
  `TensionSpawnEcology.register()` and `RegionEcologyManager.register()`. The only consumer of
  `treesCut`/`blocksMined` history and the only caller of `SuccessionModel.update` therefore
  never runs.
- **Evidence:** `ECOLOGY_SUMMARY.md`, `logs/P4_server_pre_restart.log` (no ecology heartbeat),
  persisted `utd_region_state.dat` (`succession.updated=0` for both regions).
- **Limitations:** evidence is runtime + source, not an instrumented in-JAR counter (IG8).
- **Classification: FAIL (subsystem disconnected by construction).**

### E5 — recovery

- **Objective:** observe recovery after disturbance stops.
- **Hypothesis:** with `lowTensionTicks` rising past 40, recovery terms should increase.
- **Initial conditions:** E3/E4 end state.
- **Actions:** stop all activity; observe 120 s.
- **Measurements:** `recover`, `lowTensionTicks`, `succession.updated`, ground/veg.
- **Result:** no change at any checkpoint; `lowTensionTicks=0`, `succession.updated=0`.
- **Evidence:** `E1_recovery_060.json`, `E1_recovery_123.json`.
- **Limitations:** the manager is unregistered, so this is a structural no-op, not a threshold
  miss. 120 s is also far shorter than a full recovery cycle even in a registered build.
- **Classification: NOT EXERCISED** (reported as a failure of availability, not as PASS).

---

## 4. Combined road + ecology

| ID | Question | Classification |
|---|---|---|
| C1 | Does a road form inside a live region, and does the region survive the traffic? | **PASS** |
| C2 | Does the road survive idle/abandonment without decay? | **PASS** |
| C2r | Does the road survive an *active* ecology recovery transition? | **INCONCLUSIVE** |

### C1 — road traffic inside an active region

- **Objective:** test road and region interaction in the same chunk.
- **Hypothesis:** road wear and region identity coexist; traffic does not split/erase the region.
- **Initial conditions:** new grass lane `z=1396`; natural stone crossing at `x=-1246..-1242`;
  no region on the lane.
- **Actions:** bootstrap by real `#mine stone` at `(x≈-1244, z≈1401)` for 100 s; then 12 real
  Baritone passes along `z=1396`, checkpoints at 4/8/12.
- **Measurements:** region identity/chunks/state, worn columns, location of worn columns.
- **Result:** region identity 1, chunk `[-78,87]`, 130 blocks mined, `DORMANT`; after 12 passes
  22 `dirt_path` columns, 3 inside the owned chunk; identity and chunk present at every
  checkpoint (ages 115/175/265/355).
- **Evidence:** `50_COMBINED_SYSTEMS/C1b_mine01.json`, `C1b_pass*.json`, `C1_C2_SUMMARY.md`.
- **Limitations:** only 3 worn columns fell inside the owned chunk, so the interaction is real
  but spatially small; a failed first bootstrap at the old road centre (`C1_mine00/01.json`)
  is retained as a negative control (Baritone stalled at y=65, `regions total=0`).
- **Classification: PASS.**

### C2 — idle persistence / abandonment window

- **Objective:** check whether formed paths revert while no one walks.
- **Hypothesis:** paths persist; no decay without traffic.
- **Initial conditions:** C1 end state (22 path columns).
- **Actions:** stop traffic; idle 248 s with checkpoints every ~60 s.
- **Measurements:** path count, region identity, `lowTensionTicks`, succession fields.
- **Result:** 22 → 25 path columns immediately after stopping (late sampler passes), then stable
  at 25 for 248 s; region identity/chunk unchanged; `lowTensionTicks=0`,
  `succession.updated=0` throughout.
- **Evidence:** `C1b_recovery_060/123/185/248.json`.
- **Limitations:** no path reversion is expected in a build with ecology disabled, so the
  "recovery cannot erase a road" claim is not tested.
- **Classification: PASS for idle persistence; C2r (active recovery) INCONCLUSIVE.**

---

## 5. Performance

### P3 — server tick health

- **Objective:** measure server tick health idle vs under real gameplay.
- **Hypothesis:** active Baritone mining stays within the 50 ms tick budget and 20 TPS.
- **Initial conditions:** server run 3, one player, loaded world.
- **Actions:** sample RCON `tick query` every 2 s for 60 s idle, then 60 s during
  `#mine spruce_log`.
- **Measurements:** mean tick time, P50/P95/P99, target TPS (100-tick vanilla window).
- **Result:** idle mean 7.70 ms (worst 8.9, P99 worst 49.3); loaded mean 8.87 ms (worst 13.8,
  P99 worst 52.3); 20.0 TPS in every sample.
- **Evidence:** `60_PERFORMANCE/P3_idle.json`, `P3_loaded.json`, `P3_SUMMARY.md`.
- **Limitations:** `tick query` is a short rolling window, not a long histogram; client FPS is
  capped at 20 by design and is out of scope.
- **Classification: PASS.**

---

## 6. Persistence

| ID | Question | Classification |
|---|---|---|
| P4a | Do saved blocks, stages, region records and local units rehydrate exactly? | **PASS** |
| P4b | Do persisted regions remain live regions after restart? | **FAIL** |

### P4a — saved-data fidelity

- **Objective:** verify a clean restart preserves all measured state.
- **Hypothesis:** geometry, stages, histories and local units are byte-for-byte identical.
- **Initial conditions:** main/branch/C1/forest boxes populated; two persisted regions.
- **Actions:** `save-all flush` → RCON `stop` → restart same JVM/world → reconnect → capture
  the same four boxes.
- **Measurements:** worn/path/coarse/stages per box, per-column solid diff, region records,
  local units.
- **Result:** main 85 worn (66/19) unchanged; branch 90 (71/19) unchanged; C1 25 path
  unchanged; forest unchanged; **0 per-column solid differences** in the main box; regions 1
  and 2 and both local units identical.
- **Evidence:** `70_PERSISTENCE/PS_before_restart.json`, `PS_after_restart.json`,
  `P4_SUMMARY.md`, `logs/P4_server_pre_restart.log`.
- **Limitations:** one restart, one world; no crash-during-write test.
- **Classification: PASS.**

### P4b — live-region continuity

- **Objective:** verify persisted regions become live again when their chunk loads.
- **Hypothesis:** loading an owned chunk rehydrates the region.
- **Initial conditions:** after restart; regions 1 and 2 in `utd_region_state.dat`; both
  `DORMANT`.
- **Actions:** `/utdserver regions`; teleport into chunk `[-78,87]` and wait 10 s; teleport
  into chunk `[3,0]` and wait 8 s; query `regions`/`chunkinfo`.
- **Measurements:** live region count, `regionIdentity` in `chunkinfo`, persisted `live` flag.
- **Result:** `total=0` at every step; `chunkinfo` reports `regionIdentity=none`; the records
  were later rewritten with `live=0`. `RegionManager.refresh` only rebuilds live regions from
  loaded chunks whose local tension is `> 0.02`; it does not rebuild from a persisted record.
- **Evidence:** `P4_SUMMARY.md`, `70_PERSISTENCE/PS_after_restart.json`, RCON transcript in the
  campaign session record.
- **Limitations:** the regions were already `DORMANT`/low-tension; a high-tension region might
  rehydrate. The campaign did not produce one at shutdown, so the exact boundary is not mapped.
- **Classification: FAIL** (live continuity not provided/not specified).

---

## 7. Regression and log review

### RG1 — runtime log review

- **Objective:** detect UTD exceptions, contract violations or crash-class regressions.
- **Hypothesis:** normal play produces no UTD-owned error.
- **Initial conditions:** all campaign runs.
- **Actions:** grep server/client logs; inspect crash-reports; compare candidate hash at end.
- **Measurements:** exception frames, crash reports, hash.
- **Result:** no `com.utdmod` exception frame, no UTD crash report. Benign noise only:
  missing DFU data fixers for two entities, a Baritone `BlockOptionalMeta` NPE during a
  resource reload (mining continued), offline-auth 401s, a clamped simulation-distance
  warning, two host client deaths, and one pre-experiment server exit at tick 960 with no
  stack trace (preserved).
- **Evidence:** `80_REGRESSION/RG1_LOG_REVIEW.md`, `logs/00_SERVER_RUN1_UNCLEAN_EXIT.log`.
- **Limitations:** client deaths are inferred as host OOM; no coredump/high-water evidence.
- **Classification: PASS** (no UTD-owned runtime defect).

---

## 8. Classification roll-up

| Area | PASS | FAIL | INCONCLUSIVE / NOT EXERCISED |
|---|---|---|---|
| Preflight | P0, P1, P2 | — | — |
| Road | RQ1, RQ3 (with limitation), RQ4, RQ6, RQ7, RQ8 | RQ2, RQ5 | — |
| Ecology | E1, E2 | E3, E4 | E5 |
| Combined | C1, C2 | — | C2r |
| Performance | P3 | — | — |
| Persistence | P4a | P4b | — |
| Regression | RG1 | — | — |

**Overall campaign verdict: FAIL as a road–ecology acceptance candidate.** The road subsystem
forms real, terrain-safe, persistent geometry with a largely correct composition, but it does
not produce a continuous traversable road. The ecology/succession subsystem is disconnected in
the candidate build, so forestry damage, succession and recovery cannot be accepted or rejected
on gameplay grounds — they do not run.

No inconclusive observation in this ledger is counted as PASS.

---

## 9. Evidence map

| Area | Primary evidence |
|---|---|
| Preflight/admin | `00_PREFLIGHT/` (12 files) |
| Straight road | `10_ROAD_QUALITY/main_*.json`, `ANALYSIS/` |
| Arc/branch/protection | `20_ROAD_GEOMETRY/*.json`, `ANALYSIS/` |
| Ecology | `30_ECOLOGY_FORESTRY/E1_*.json`, `ECOLOGY_SUMMARY.md` |
| Combined | `50_COMBINED_SYSTEMS/C1b_*.json`, `C1_C2_SUMMARY.md` |
| Performance | `60_PERFORMANCE/P3_*.json` |
| Persistence | `70_PERSISTENCE/PS_*.json`, `P4_SUMMARY.md` |
| Regression | `80_REGRESSION/RG1_LOG_REVIEW.md`, `logs/` |
| Instrumentation gaps | `90_INSTRUMENTATION/INSTRUMENTATION_GAPS.md` |
| Screenshots | `screenshots/` (47 PNG) |

See `EVIDENCE_INDEX.md` for file-level inventory and hashes.
