# S3-G Live Validation Report

## Verdict

- **Overall: FAIL on the Decision D1 arbitration criterion, with additional NOT TESTED / INCONCLUSIVE criteria.**
- The exact committed RC JAR (`utdmod-1.4.0-road-ecology.jar`, SHA-256 `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b`) was deployed unmodified to the dedicated server and client and produced a completed 5,000-tick live observation window.
- **Production defect observed:** at claimed durable-wear column `(-12,66,-28)` in chunk `(-1,-2)` (cell 5, `ESTABLISHED_ROAD`), causal telemetry shows **126 full oscillation cycles = 252 mutations and 251 alternations** between `ROAD_WEAR` and `GROUND_RESTORATION` during the observation window (ticks `42950..47950`, repeating every 40 ticks). This violates Decision D1's zero-same-position oscillation requirement while a durable-wear claim is active.
- **Separate test-harness limitation:** the synthetic `mineat` intervention was accepted syntactically (quoted block id) but mined 0 blocks in all four batches because `ServerSideMiningRunner` scans only `y=60..-54`, below the surface oak logs present in the target chunk. Mining interference/degradation progression was therefore not established.
- **Claim expiry was not tested:** no natural claim expiry occurred in the 5,000-tick window (claims grew and remained positive); expiry behavior is classified `NOT TESTED` / `INCONCLUSIVE`.
- Structure safety passed: all 18 red wool blocks remained intact at all checks and in the archived final world, with 0 causal mutations at structure coordinates.
- No source files, UTD configuration, or experimental controls were modified; no rebuild or corrected attempt-3 rerun was performed. The campaign was stopped for owner review after preserving all evidence.

## Artifact and provenance

- Repository branch: `defect-correction-baseline`
- HEAD commit: `54b18d47702941e606569c75f870586e5609cfdb`
- Build artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`
- SHA-256: `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b`
- Deployed server copy: `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` — same SHA-256
- Deployed client copy: `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar` — same SHA-256
- Embedded JAR manifest (`utd_build_provenance.properties`): `git.commit=54b18d47702941e606569c75f870586e5609cfdb`, `git.branch=defect-correction-baseline`, `git.dirty=false`, `git.dirty.tree=true`, `source.fingerprint=1a386221e87cc1c0f3ee4937c4a9e75e07f61822908c46a19dc0b97db2a3ac09`, `source.file.count=414`.
- Detailed deployment, backup, and config records: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/DEPLOYMENT_PROVENANCE.md` and `.../deployment/`.

## Scenario and direct observations

### Worlds and setup

- Attempt 1 world: `world_rc_s3g_20261217` (seed `20261205`), preserved separately under `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt1_invalid_unquoted_mineat/`. Attempt 1 completed a movement window but all four `mineat` commands failed with unquoted block-id syntax error (`Expected whitespace to end one argument, but found trailing data... minecraft:oak_log 50<--[HERE]`). It is classified as an invalid protocol attempt, not acceptance evidence.
- Attempt 2 world: fresh `world_rc_s3g_20261217_r2`, seed `20261205`, `minecraft:forest` at spawn/region, normal dedicated-server mode. World snapshot preserved at `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt2_quoted_mineat_d1_toggle_defect/world_snapshot/world_rc_s3g_20261217_r2/`.
- Player `Dev` joined `localhost:25565`; mandatory effects/items were applied (Haste V, Resistance II, Regeneration I, Saturation I, netherite axe/pickaxe/shovel/sword, 16 cooked beef, 64 torches). `doDaylightCycle=false`; `doWeatherCycle=true`; all UTD config unchanged. Transcript: `.../scenarios/r2_setup_and_spawn_baseline.txt`.
- Target chunk: `(-1,-2)`; control chunk: `(-2,-1)` (control chunk `chunkinfo` showed absent substrate/ledger state). Baseline target census taken at gametime `38096`; baseline control census at gametime `39027` (`.../census/r2_baseline_target_m1_m2.json`, `.../census/r2_baseline_control_m2_m1.json`).
- 18-block red wool structure installed at `x=-16..-14`, `z=-32..-30`, `y=90` and `y=-14`; pre-fill had 9 existing non-air blocks at the depth layer, fill succeeded, and verification showed `18/18` red wool. Transcript: `.../scenarios/r2_structure_install.txt`.
- **Setup deviation (direct observation):** the structure lies in the target chunk `(-1,-2)` itself, not an adjacent chunk as worded in campaign plan §3.3, because the established scenario coordinates place both target and structure in chunk `(-1,-2)`. This was recorded explicitly and is not hidden.

### Durable-wear establishment and region state

- Durable-wear claims were established in target-chunk cells 4–7 (`ESTABLISHED_ROAD`) before the observation window. Pre-window values at gametime `42948`: cell 4 `98.444`, cell 5 `827.961`, cell 6 `911.505`, cell 7 `387.338`.
- Region identity `2` formed during sustained movement at tick `34405` with `T=0.020597`; it later dissolved when movement paused and `T` fell below the `0.02` formation threshold (`.../scenarios/r2_region_formation_sprint3.txt`; baseline state at tick `35053` showed `[UTD-REGION] total=0` and `T=0.014072`).
- Region identity `3` was active before the window and persisted through and after the window. Pre-window region summary at gametime `42948`: `identity=3`, `chunks=1`, `age=262`, `state=DORMANT`, `total=1`. Post-window at gametime `47955`: `identity=3`, `chunks=3`, `age=514`, members `-1,-2  -1,-1  0,-2`, `state=DORMANT`.
- Post-window durable-wear values: cell 4 `223.629`, cell 5 `1169.128`, cell 6 `1250.727`, cell 7 `573.733` — claims strengthened and did not expire.

### Observation window and interventions

- Driver: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/scripts/s3g_r2_campaign_driver.py` (quoted `mineat` block id).
- Window start `t0=42948`; requested end `47948`; final observed gametime `47955` (`rel=5007`, a 7-tick polling overshoot, so the full >=5,000-tick window was covered). Movement was continuous back-and-forth with sprint/jumps in the target-chunk corridor for the full window and stopped at window end. Transcript: `.../scenarios/s3g_r2_observation_window.txt`.
- Synthetic mining batches scheduled at relative ticks 500/900/1300/1700; issued at rel `513/908/1305/1705` (gametimes `43461/43856/44253/44653`). Each command `utdserver mineat -1 -2 "minecraft:oak_log" 50` returned:
  `[UTD Server] SYNTHETIC_INTERVENTION mineat chunk=-1,-2 block=minecraft:oak_log mined=0 status=IN_PROGRESS`
  Degradation remained `0.0000` throughout; mining stopped at rel `2000` by schedule (`MINING_STOP rel=2000 g=44948 reason=scheduled_stop_at_2000 final_degradation=0.0000`).
- Cause of `mined=0` (source path): `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java` `serverMineAt(...)` invokes `src/main/java/com/utdmod/experiment/harness/ServerSideMiningRunner.java` `executeMining()`, whose loop searches `y=60` down to `y=-54` (`for (int y = 60; y >= -54 ...)`), while the target-chunk surface oak logs are above y=60. This is a test-harness/protocol intervention limitation, not evidence about production mining degradation.
- Structure checks every ~500 ticks and post-window: `18/18` red wool intact at every check; zero causal mutations at any of the 18 structure coordinates.

## Key finding: same-position ROAD_WEAR ↔ GROUND_RESTORATION oscillation

Direct telemetry observations from `.../attempt2_quoted_mineat_d1_toggle_defect/telemetry/mutations.jsonl` for ticks `42948..47955`:

- Total in-window records: `5,307` (`4,927` `policy_evaluation` + `380` `causal_mutation`).
- Mutation categories: `ROAD_WEAR=142`, `GROUND_RESTORATION=126`, `COVER_PLACEMENT=84`, `ORE_PLACEMENT=24`, `FRONTIER_MARKER=4`.
- Same-position overlap: **only one position**, `(-12,66,-28)`, contained both `ROAD_WEAR` and `GROUND_RESTORATION`.
- At that position: 126 `ROAD_WEAR` events (`grass_block -> coarse_dirt`, method `SpatialBehaviorHelper.wearColumnTo`) and 126 `GROUND_RESTORATION` events (`coarse_dirt -> grass_block`, method `ResourceRegenerationActuator.regenerateSurfaceRecovery`) at ticks `42950, 42990, 43030, ..., 47950` (40-tick period), alternating on the same tick `ROAD_WEAR` then `GROUND_RESTORATION`.
- Counts: 252 mutations, 126 oscillation cycles, **251 category alternations**.
- Full ordered sequence: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/scenarios/r2_oscillation_sequence.tsv` (archived copy in `attempt2_quoted_mineat_d1_toggle_defect/scenarios/`).
- Claim status at the affected column: local coordinates in chunk `(-1,-2)` are `(4,4)`, i.e. 4×4 cell grid index `5` (`(lz/4)*4 + (lx/4)` via `SpatialTrafficLedger.cellIndexAt`). Cell 5 was `ESTABLISHED_ROAD` with positive durable wear before, during, and after the window (`827.961 -> 1169.128`). Thus the toggling occurred on an **actively claimed** column.
- Unclaimed-cell restoration was not demonstrated in-window: all 126 `GROUND_RESTORATION` events occurred at the single claimed column. Status: `NOT TESTED` / `INCONCLUSIVE`.
- At analysis time after window end, `execute if block -12 66 -28 minecraft:grass_block` passed (final state after last cycle); the toggle was captured in the mutation ledger and block state was in grass phase at sampling.

### Source attribution (interpretation)

- The road-wear side `SpatialBehaviorHelper.wearColumnTo` (`src/main/java/com/utdmod/interpretation/SpatialBehaviorHelper.java:212-241`) converts natural `grass_block` to the target worn material (`coarse_dirt`) when the column is eligible, emitting `ROAD_WEAR`. It does not itself perform restoration.
- The restoration side `ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl` (`src/main/java/com/utdmod/field/ResourceRegenerationActuator.java:759-780`) fixes a single column at `chunkPos.getStartX()+4`, `chunkPos.getStartZ()+4` (`-12,-28` for chunk `-1,-2`), scans `y=60..99`, and converts **any** `COARSE_DIRT` it finds to `GRASS_BLOCK` without consulting durable-wear claims. It emits `GROUND_RESTORATION`.
- `TerrainMutationSafety` already defines the intended D1 arbitration contract (`isRoadClaimedAt(...)`, `isRestorationAllowed(...)` at `src/main/java/com/utdmod/core/TerrainMutationSafety.java:156-192`, and `restoreGroundToGrass(...)` at lines `231-250`), but this `ResourceRegenerationActuator` path does not call it.
- Because the same fixed column `(-12,66,-28)` is both the restoration target and a claimed durable-wear cell (`cell 5`), and both actuators act on it, the claim does not suppress restoration. The observed same-tick ordering `ROAD_WEAR` then `GROUND_RESTORATION` and 40-tick repetition accounts for all 252 records.

### Defect versus test-protocol failure

- **Production defect:** the `ROAD_WEAR ↔ GROUND_RESTORATION` oscillation on claimed cell 5 arises from production actuator code paths (`ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl` not honoring `TerrainMutationSafety` road claims). It was observed during live movement with a durable-wear claim present; it is not caused by the mining command failure or by RCON quoting.
- **Test-protocol/harness failures (separate):**
  1. Attempt 1 unquoted block id in `mineat` caused Brigadier parse failure (`Expected whitespace ...`).
  2. Attempt 2 quoted `mineat` was accepted but mined 0 blocks because `ServerSideMiningRunner` scans only `y=60..-54`, missing surface oak logs above y=60.
- No source fix, rebuild, or parameter-altered rerun was made. The defect was identified during post-window telemetry analysis after the five-minute window had already completed; the server/client were stopped gracefully and all evidence preserved for owner review.

## Expiry behavior

- No natural claim expiry occurred in the 5,000-tick window. Durable-wear values in cells 4–7 all increased (e.g. cell 5 `827.961 -> 1169.128`), and the documented decay half-life is multi-hour (about 6 hours), far longer than 5,000 ticks (~250 s at 20 TPS).
- **Status: NOT TESTED / INCONCLUSIVE.** No expiry restoration behavior is claimed or inferred.

## Acceptance criteria summary

See `ACCEPTANCE_MATRIX.md` for full evidence links. Highlights:

| Criterion | Status |
|---|---|
| Exact RC JAR hash (build/server/client) | PASS |
| Correct fresh world/seed/baseline (with structure-adjacency deviation noted) | PASS (setup deviation recorded) |
| Full 5,000-tick observation window | PASS (covered 5,007 ticks) |
| Zero same-position `GROUND_RESTORATION ↔ ROAD_WEAR` oscillations while claims active | **FAIL** (126 cycles / 252 mutations / 251 alternations at claimed column `(-12,66,-28)`) |
| Claim integrity / durable-wear priority | **FAIL** (restoration occurred on claimed cell 5) |
| Unclaimed-cell restoration behavior | NOT TESTED / INCONCLUSIVE (no unclaimed restoration events observed) |
| Mining disturbance / degradation >= 1.5 | NOT TESTED / INCONCLUSIVE (`mined=0` in all batches; harness y-range limitation) |
| 18-block wool structure intact | PASS (18/18 at all checks and final; 0 structure-coordinate mutations) |
| No unexpected exceptions / telemetry interruption | PASS (`session.json` `"interrupted":false`; no in-window exceptions) |
| Claim expiry restoration behavior | NOT TESTED / INCONCLUSIVE |
| Evidence preservation / reproducibility | PASS (`archive.sha256`, world snapshot, logs, full telemetry, sequence TSV) |
| Graceful shutdown and world save | PASS (`All dimensions are saved`, disconnect and stop logged) |

## Evidence index

Primary preserved archive:
`analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt2_quoted_mineat_d1_toggle_defect/`

- `world_snapshot/world_rc_s3g_20261217_r2/` — final saved world
- `telemetry/mutations.jsonl`, `telemetry/session.json`, `telemetry/semantic/semantic.jsonl`, `telemetry/experiment/` — causal, semantic, and experiment telemetry
- `logs/server.log`, `logs/s3g_r2_client.log`, `logs/s3g_r2_window_rcon.txt`, `logs/r2_shutdown_rcon.txt`
- `scenarios/s3g_r2_observation_window.txt`, `r2_setup_and_spawn_baseline.txt`, `r2_structure_install.txt`, `r2_baseline_state.txt`, `r2_region_formation_sprint3.txt`, `r2_oscillation_sequence.tsv`, `r2_mutation_analysis.json`
- `census/r2_baseline_target_m1_m2.json`, `r2_baseline_control_m2_m1.json`, `r2_final_target_m1_m2.json`, `r2_final_control_m2_m1.json`
- `screenshots/r2_spawn_baseline.png`, `r2_pause_menu.png`, `r2_after_disconnect.png`
- `archive.sha256` — SHA-256 manifest of archived files (80 files)

Attempt 1 invalid archive:
`analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt1_invalid_unquoted_mineat/`

Other reports in this directory:
- `S3G_LIVE_VALIDATION_REPORT.md` (this file)
- `S3G_RUN_RECORD.md`
- `DEPLOYMENT_PROVENANCE.md`
- `MUTATION_ARBITRATION_ANALYSIS.md`
- `ACCEPTANCE_MATRIX.md`
