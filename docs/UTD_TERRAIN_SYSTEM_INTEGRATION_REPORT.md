# UTD Terrain System Integration Report — Organic Road Formation + Progressive Ecological Succession

**Project:** UTD — Minecraft Fabric 1.20.4
**Repository HEAD:** `6a997755b235f5bd84590bc8d583b8cd8560973e` (branch `main`)
**Candidate JAR:** `build/libs/utdmod-1.4.0-road-ecology.jar`
**Candidate SHA-256:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`

## Status legend

`IMPLEMENTED` · `AUTOMATED-TEST VALIDATED` · `PRELIMINARY RUNTIME VALIDATED` ·
`NOT TESTED — FINAL GAMEPLAY DEFERRED` · `FAIL` · `BLOCKED`

This document is the consolidated integration report required by spec PART IX A. It is an
**implementation-closure** report, not a final gameplay acceptance. The comprehensive gameplay
campaign is explicitly deferred (spec PART VII).

---

## 1. Road subsystem architecture

Layered and world-free where it matters:

- `tension.SpatialTrafficLedger` — a 4×4 grid of cells per chunk (`GRID = 4`, `CELL_SIZE = 4`).
  Each cell holds `exposure`, `axisX`, `axisZ` and `durableWear`. Movement segments are
  interpolated at 0.25 blocks (capped at 128 samples) so nothing is skipped; exposure decays with
  the validated 30-minute traversal half-life while durable wear decays over multiple hours.
- `field.RoadWearModel` — the pure decision layer: stage ladder
  `NATURAL / INITIAL_WEAR / ESTABLISHED_TRAIL / ESTABLISHED_ROAD` (thresholds 20/40/72,
  downgrade hysteresis 4.0), effective wear value `max(exposure, durableWear)` + bounded neighbour
  smoothing, and a deterministic coordinate-hashed `Composition`
  (`NONE / EXPOSED_DIRT / DIRT_PATH / COARSE_DIRT`).
- `tension.ChunkTensionData` — owns one ledger per chunk, clips segments to the chunk, applies
  decay, and persists the ledger.
- `field.GrassWearActuator.wearSpatialTraffic` — applies stages to real blocks, bounded to
  `COLUMNS_PER_CELL = 2` columns per eligible cell, via `SpatialBehaviorHelper.wearColumnTo`.
- `field.RoadWearMetrics` — observational instrumentation.

## 2. Ecological succession architecture

- `ecology.SuccessionModel` — pure ladders and transition rules (degradation
  `HEALTHY → EARLY_DISTURBANCE → DEGRADED → SEVERELY_DEGRADED → FRACTURED`; recovery
  `EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → MATURE_RECOVERY`; `ANCIENT`
  is a distinct mature condition outside both ladders).
- `ecology.SuccessionState` — clamped progression variables + NBT, optional-field migration.
- `ecology.DisturbanceInterpreter` — six counters → normalized energy + per-type breakdown
  (`REFERENCE = 6.0`, `MAX_PER_STEP = 2.0`; weights FORESTRY 1.0, FIRE 2.0, MINING 0.12,
  CONSTRUCTION 0.08, HUNTING 0.25, FARMING 0.08).
- `ecology.LocalEcologyState` + `ecology.SpatialEcology` — chunk-level state, region aggregation,
  transition blending and bounded neighbour influence (`NEIGHBOUR_INFLUENCE_MAX = 0.5`,
  `MAX_NEIGHBOURS = 4`).
- `ecology.RegionEcologyManager` — event stamping, exactly one region and one local unit stepped per
  `REGION_STEP = 4` ticks, and world mutation.
- `core.RegionPersistentState` — durable region + local-unit state.

## 3. Shared mutation ownership — IMPLEMENTED, AUTOMATED-TEST VALIDATED

`core.TerrainMutationSafety` is the single shared contract both subsystems defer to:

| Surface (`GroundMaterial`) | Road wear (`canWearAsRoad`) | Ecology mutate (`canEcologicallyMutate`) | Ecology recover (`isRecoverableGround`) |
|---|---|---|---|
| `GRASS_BLOCK` | yes | yes | no |
| `DIRT` | yes | yes | yes |
| `COARSE_DIRT` | no | yes | yes |
| `STONE` / `SAND` / `GRAVEL` | no | yes | no |
| `ROAD_SURFACE` (`DIRT_PATH`) | **no** | **no** | **no** |
| `OTHER` (protected/valuable/fluid/player-placed) | no | no | no |

Ownership rules: the established road surface (`DIRT_PATH`) is **road-owned** and neither
ecologically rewritten nor reclaimed; `DIRT`/`COARSE_DIRT` are transitional materials reclaimable
by both; `OTHER` is untouchable. `classify(Block)` is the only member that reads the block registry;
all rules are pure and block-free, which is what allows the integration test to run in the JUnit
source set (where `net.minecraft.block.Blocks` cannot be initialised).

## 4. Cross-system conflict prevention — IMPLEMENTED, AUTOMATED-TEST VALIDATED

- **No conflicting rewrites.** Both subsystems branch on the same `TerrainMutationSafety`
  predicates, so the road never wears a surface ecology owns and ecology never rewrites a
  road-owned surface.
- **No accidental road removal.** `TerrainMutationSafety.restoreGroundToGrass` accepts only
  `DIRT`/`COARSE_DIRT` and returns `false` for `DIRT_PATH`.
- **TOCTOU-safe writes.** `SpatialBehaviorHelper.wearColumnTo` and
  `TerrainMutationSafety.restoreGroundToGrass` re-read the target block immediately before writing
  and refuse if it changed.
- **No system-generated event double-counting.** Road wear writes blocks directly and emits no
  disturbance events; ecological mutation likewise does not stamp player-traffic events. Ecological
  topology is not misread as road traffic.

## 5. Event provenance and deduplication — IMPLEMENTED, AUTOMATED-TEST VALIDATED

Disturbance is derived from **counter increments**, never lifetime totals, so re-observing the same
counters adds zero energy (asserted in `TerrainSystemIntegrationTest`). The first observation of a
region yields no disturbance. The dominant type is a deterministic enum-ordinal tie-break. Neither
subsystem writes through an event hook, so no subsystem-generated change can be re-ingested as a
player action.

## 6. Persistence architecture and schema changes — IMPLEMENTED, AUTOMATED-TEST VALIDATED

- `RegionPersistentState` (overworld-attached): `SCHEMA_VERSION = 2`,
  `MIN_SUPPORTED_SCHEMA_VERSION = 1`, `RETENTION_GRACE_MS = 7 days`, `MAX_RECORDS = 4096`,
  `MAX_LOCAL_UNITS = 32768`. Stores region metadata + `SuccessionState`, plus chunk-local
  `LocalEcologyState` units keyed by world + `ChunkPos` (so local condition survives split/merge).
- `SuccessionState`/`LocalEcologyState` treat every field as optional and clamp on load —
  pre-succession/pre-local saves migrate to healthy defaults; unknown stages derive from progress;
  uninterpretable records are quarantined and re-emitted verbatim.
- Road: `ChunkTensionData` persists `SpatialTrafficLedger` sparsely under the per-chunk
  `spatialTraffic` key, riding the existing save path.
- Save atomicity (`temp → force → atomic move`) is preserved from Phase 9.1.

## 7. Scheduling and performance — IMPLEMENTED, INSTRUMENTED, PRELIMINARY

- Ecology: one region and one local unit per `REGION_STEP = 4` ticks; bounded caps; neighbour
  sampling ≤ 4; local-disturbance decay `0.5`; no per-tick full scans or unbounded queues.
- Road: per-cell bounded work (`COLUMNS_PER_CELL = 2`), rotating persisted sample cursor; no
  full-chunk scans.
- Instrumentation: `RoadWearMetrics` (movement samples, chunks/cells, mutation attempts/completed,
  invalid surfaces skipped, last/worst-case duration, persistence cost) and the existing ecology
  instrumentation. Road-wear mutation counters were observed to increment during the smoke run.

## 8. Automated test results — AUTOMATED-TEST VALIDATED

Command: `./gradlew test`.
Result (from `build/test-results/test/*.xml`, 114 suites): **tests=860, failures=0, errors=0,
skipped=0**; `BUILD SUCCESSFUL`.

Static/parity gates (all executed, all PASS):

| Gate | Command | Observed |
|---|---|---|
| Reference self-test | `./gradlew verifyReference` | `SELF-TEST SUMMARY: passed=16 failed=0` |
| Phase 2 arithmetic | `./gradlew verifyPhase2Arithmetic` | `passed=14 failed=0` |
| Production parity | `./gradlew verifyProductionParity` | `CONTRACT OK entries=30 manifestSha256=390fdd18…` `PARITY SUMMARY: fixtures=28 status=PASS` |
| Phase 3 | `./gradlew verifyPhase3` | `PHASE 3 SUMMARY: failures=0` |

Integration suite: `core.TerrainSystemIntegrationTest` — 9 tests covering exclusive natural-substrate
eligibility, ecology excluding the road surface, recovery never removing the road surface, road wear
never rewriting the road surface, transitional-material reclaimability, no disturbance
double-counting, deterministic dominant-type tie-break, and coexistence of road + ecology persistence
for the same chunk.

## 9. Preliminary runtime checks — PRELIMINARY RUNTIME VALIDATED (bounded, non-gameplay)

A bounded, disposable Fabric server (under `/tmp`, not the repository) loaded the candidate:
server log `Loading 43 mods: ... - utdmod 1.4.0-road-ecology`. The server reached READY and the
commands `utdserver perf reset`, `perf`, `utdserver regions` (`total=0`) and `utdheadless report`
(`Server tick: 28057`) responded. This establishes that the candidate loads and its command paths
are operational. It exercised **no** road formation or ecological succession gameplay.

> **Evidence-clobber disclosure (mandatory).** That smoke run wrote its transcript through a script
> that hard-codes the Phase 9.1 raw-log directory, and therefore **overwrote** two historical files:
> `simulation_lab/reference/phase9_1_release_closure/raw_logs/battery_smoke.log` and
> `…/battery_smoke_dat_hashes.json`. Their original contents are **not recoverable**. The overwrite
> and the before/after hashes are documented in
> `simulation_lab/reference/terrain_system_integration/PROVENANCE/PHASE9_1_EVIDENCE_CORRECTION.md`.
> This is reported as a known deviation, not hidden. All other Phase 9/9.1 artifacts are intact
> (the Phase 9 and 9.1 JARs still hash to `afb53985…` and `9fdde33e…`).

## 10. Deferred gameplay validation — NOT TESTED — FINAL GAMEPLAY DEFERRED

The following are deferred and **not** claimed as PASS: extended human walking; full
initial-wear → trail → mature road progression; curved/branching/obstacle-avoidance gameplay; full
terrain-diversity campaign; long-duration abandonment/recovery; full multi-stage ecological
succession gameplay; comprehensive fire/farming/hunting/construction campaigns; mosaic/transition
demonstrations; neighbouring-region influence experiments; extended combined interaction testing;
final visual evidence; final full-stack acceptance.

## 11. Remaining implementation gaps

- All road thresholds, smoothing weights and succession/disturbance rates are **provisional** and
  require controlled runtime calibration (deferred).
- No in-game visual/behavioural confirmation of geometry, width, branches, mosaics or transition
  zones.
- No before-and-after screenshots (prohibited to fabricate).
- `RoadWearMetrics` are cumulative-only and not yet surfaced through a dedicated diagnostic command.
- `SpatialBehaviorHelper`/`RegionEcologyManager` are not part of the pinned
  `source_hashes.txt` contract; the pinned contract was refreshed (see §12).

## 12. Exact changed-file inventory

Scope note: this inventory lists the files attributable to the road + ecology workstreams. The
working tree also contains unrelated pre-existing uncommitted changes (client, command, experiment
harness, replay, research, diag, api, mixin deletions) that were **preserved untouched**. Exactly
**10 pre-existing staged changes** (9 `docs/architecture_audit/* → docs/archive/*` renames + 1
deletion) are preserved.

New production files (10):
`core/RegionPersistentState.java`, `core/TerrainMutationSafety.java`,
`ecology/DisturbanceInterpreter.java`, `ecology/LocalEcologyState.java`, `ecology/SpatialEcology.java`,
`ecology/SuccessionModel.java`, `ecology/SuccessionState.java`, `field/RoadWearMetrics.java`,
`field/RoadWearModel.java`, `tension/SpatialTrafficLedger.java`

Modified production files (6):
`core/RegionManager.java`, `core/TensionServerTick.java`, `field/GrassWearActuator.java`,
`tension/ChunkTensionData.java`, `ecology/RegionEcologyManager.java`,
`interpretation/SpatialBehaviorHelper.java`

New test files: `core/TerrainSystemIntegrationTest.java`, `core/RegionPersistentStateTest.java`,
`core/RegionPersistentStateSuccessionTest.java`, `core/RegionPersistentStateLocalEcologyTest.java`,
`core/RegionIdentityTest.java`, `core/MovementDiscontinuityTest.java`,
`ecology/SuccessionModelTest.java`, `ecology/SuccessionStateTest.java`, `ecology/EcologySuccessionTest.java`,
`ecology/LocalEcologyStateTest.java`, `ecology/SpatialEcologyTest.java`,
`ecology/RegionEcologyDisturbanceTest.java`, `ecology/RegionEcologyLocalLifecycleTest.java`,
`ecology/RegionEcologyCacheLifecycleTest.java`, `ecology/RegionHistoryCounterTest.java`,
`tension/SpatialRoadWearTest.java`, `tension/TraversalLedgerTest.java`

Build/contract: `build.gradle` (version → `1.4.0-road-ecology`),
`simulation_lab/reference/contract/source_hashes.txt` (refreshed; see below).

The pinned production contract was refreshed because four PINNED files had drifted due to Stages 1–4:
`core/RegionManager.java`, `core/TensionServerTick.java`, `field/GrassWearActuator.java`,
`tension/ChunkTensionData.java`. The pre-refresh manifest is preserved at
`simulation_lab/reference/terrain_system_integration/PROVENANCE/contract_source_hashes_before_refresh.txt`;
the refreshed manifest hashes to `390fdd1837803cc90509a4195114ffddbeba5b143ac7d6d70ecaa297643d31a1`.

## 13. Candidate artifact and SHA-256

- Candidate: `build/libs/utdmod-1.4.0-road-ecology.jar` —
  `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`
- Sources: `build/libs/utdmod-1.4.0-road-ecology-sources.jar` —
  `0b98c60660bf0a5641c2260404391589d8c05a9d366fbbf48666458c56f0b279`
- Baselines (untouched): `utdmod-1.3.jar` = `afb539853c60a34df1ce1b0bdca074d9540f779d07749ee41993ac4edf31d57a`;
  `utdmod-1.3.1-phase9.1.jar` = `9fdde33e26747b4452ee6b7ff7d1fd29939e069de322db26dfc6e04f0089148d`.

---

## PART VIII — Regression and preservation record

| Metric | Phase 9.1 baseline | This candidate | Δ |
|---|---|---|---|
| Test classes (suites) | 104 | **114** | +10 |
| Tests | 725 | **860** | +135 |
| Failures | 0 | **0** | 0 |
| Errors | 0 | **0** | 0 |
| Skipped | 0 | **0** | 0 |

- **Exact commands:** `./gradlew test`; `./gradlew verifyReference verifyPhase2Arithmetic
  verifyProductionParity verifyPhase3`.
- **Build result:** `BUILD SUCCESSFUL`.
- **Candidate JAR hash:** `1b5c695ebe678a3a47f06d97732cd055e9a3b7404d1175145174ac954846cd4e`.
- Movement detection, traversal exposure, forestry, fire/placement events, resource regeneration,
  region identity, split/merge, multi-region persistence, Nether/End persistence, schema migration,
  atomic save and existing substrate integration are all exercised by the passing suite.
- A passing unit test is **not** proof of Minecraft gameplay behaviour; gameplay remains
  `NOT TESTED — FINAL GAMEPLAY DEFERRED`.
