# S3-G Run Record

## Scope and ordering

This file records direct chronological observations for the S3-G dedicated-server live validation, including both attempts. Only attempt 2 produced current acceptance evidence; attempt 1 is preserved as an invalid protocol attempt.

- Repository working directory: `/home/lenovo/Git/new_world`
- Branch/HEAD: `defect-correction-baseline` / `54b18d47702941e606569c75f870586e5609cfdb`
- Artifact: `build/libs/utdmod-1.4.0-road-ecology.jar`, SHA-256 `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b`
- Server directory: `analysis/AWE_LIVE_VALIDATION/runtime/server`
- Client directory: `analysis/AWE_LIVE_VALIDATION/runtime/client_utd`
- Launcher: `analysis/AWE_LIVE_VALIDATION/runtime/launch_client_local.py`
- Mode: dedicated server via `start_server.sh`; client launched with `UTD_SERVER=localhost`, no graphical launcher/quickPlay.

## Attempt 1 — invalid (unquoted `mineat` block id)

- World: `world_rc_s3g_20261217` (seed `20261205`), run before attempt 2; world snapshot and logs preserved separately.
- Movement window ran 5,000 ticks, but the four scheduled `utdserver mineat -1 -2 minecraft:oak_log 50` batches failed Brigadier parsing because the `:` block id was unquoted:
  `Expected whitespace to end one argument, but found trailing data... minecraft:oak_log 50<--[HERE]`
  Evidence: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/scenarios/s3g_observation_window.txt` lines 16, 20, 26, 32; RCON transcript `.../logs/s3g_window_rcon.txt` lines 460, 726, 1032, 1336.
- Telemetry session `cmt-1797521055503` had `"interrupted":false`; archived under `.../attempt1_invalid_unquoted_mineat/telemetry/`.
- Classification: invalid protocol attempt; not used for S3-G pass/fail except as documented procedure failure.

## Attempt 2 — fresh world `world_rc_s3g_20261217_r2`

### Deployment and launch (direct observations)

- Predeployment runtime mods backed up as `.bak-pre-rc-s3g-f2ac66c2-20261217` (hash `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`).
- RC JAR copied to server and client mod directories; hashes verified identical to build artifact before and after run.
- `server.properties` backed up as `.../deployment/server.properties.before_r2`; only world-selection field changed from `level-name=world_rc_s3g_20261217` to `level-name=world_rc_s3g_20261217_r2`; `level-seed=20261205`; effective diff in `.../deployment/server_properties_r2.diff` / `server.properties.r2_effective`.
- Server started via `setsid ./start_server.sh logs/server.log ...`; log shows `Preparing level "world_rc_s3g_20261217_r2"` at 18:44:30 and `Done` before RCON commands.
- Client launched with `UTD_SERVER=localhost UTD_USERNAME=Dev`; client log shows `Connecting to localhost, 25565`; server log shows `Dev joined the game` at 18:46:06; RCON `list` showed `Dev`.

### Setup and baseline

- Transcript `.../scenarios/r2_setup_and_spawn_baseline.txt` records:
  - `time set day`, `gamerule doDaylightCycle false`, `gamerule doWeatherCycle true`.
  - Effects applied: Haste V, Resistance II, Regeneration I, Saturation I (confirmed in full entity NBT `active_effects`).
  - Items given: netherite axe/pickaxe/shovel/sword, 16 cooked beef, 64 torches.
  - Biome locate: nearest `minecraft:forest` at `[0,75,0]` (0 blocks away); spawn in natural forest surface.
  - `time query gametime` `816` at join, `855` after setup.
- Structure installed at `x=-16..-14`, `z=-32..-30`, `y=90` and `y=-14` (18 red wool blocks):
  - Pre-fill probe found 9 existing non-air blocks at depth `y=-14` at those coordinates; both fill commands reported success (`Successfully filled 9 block(s)` each); verification `structure_red_wool=18/18`.
  - Transcript: `.../scenarios/r2_structure_install.txt`.
  - Note: target chunk and structure are both in chunk `(-1,-2)` per the established coordinates; structure is not in a separate adjacent chunk.
- Region/durable-wear establishment via sustained corridor movement:
  - `.../scenarios/r2_region_formation_continued.txt`, `r2_region_formation_sprint.txt`, `r2_region_formation_sprint2.txt`, `r2_region_formation_sprint3.txt`.
  - Region identity `2` formed at tick `34405` with `T=0.020597` (`sprint3` line 58 `REGION FORMED DURING MOVEMENT`), then dissolved when movement paused and `T` fell below `0.02` formation threshold.
  - Baseline state captured at gametime `35053` (`.../scenarios/r2_baseline_state.txt`): `[UTD-REGION] total=0`; target chunk `T=0.014072`; cells 4–7 `ESTABLISHED_ROAD` with values `98.444 / 827.961 / 911.505 / 387.338`; control chunk `(-2,-1)` absent substrate/ledger; structure `18/18`.
- Baseline census:
  - Target chunk `(-1,-2)`, top 89 / bottom 50, gametime `38096`: grass_block `196`, dirt_path `32`, coarse_dirt `20`, dirt `5`, unresolved unknown `3` (unknown probes resolved 32 as dirt_path; 3 remain unknown, likely non-soil overhead blocks). Covers: short_grass `16`, fern `2`. File: `.../census/r2_baseline_target_m1_m2.json`.
  - Control chunk `(-2,-1)`, top 90 / bottom 50, gametime `39027`: grass_block `248`, dirt `8`; covers short_grass `19`. File: `.../census/r2_baseline_control_m2_m1.json`.

### 5,000-tick observation window (attempt 2)

- Driver script: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/scripts/s3g_r2_campaign_driver.py` (quoted `"minecraft:oak_log"` in RCON `mineat`). Started 19:21:21 local.
- Pre-window at gametime `42948`:
  - Position `(-7.985, 66.9375, -26.5)`.
  - Target chunk `regionalIdentity=3`, `state=DORMANT`, `T=0.046212`, cells 4–7 `ESTABLISHED_ROAD` values `98.444 / 827.961 / 911.505 / 387.338`.
  - Region identity `3`, chunks `1`, age `262`, maturity `0.0282`, `total=1`.
  - Structure `18/18`.
- Window start: `t0=42948`; requested end `t_end=47948`; player teleported to `(-13.5,68.2,-26.5)` then continuous sprint/jump back-and-forth corridor movement was held via xdotool for the entire window.
- Driver used RCON polling and read-only sampling (target `chunkinfo` every ~200 rel ticks, control every ~500, wool check every ~500, mining schedule). Full transcript: `.../scenarios/s3g_r2_observation_window.txt`; RCON transcript: `.../logs/s3g_r2_window_rcon.txt`.
- Mining batches (direct responses):
  - Scheduled rel `500`, issued rel `513`, gametime `43461`: `mineat chunk=-1,-2 block=minecraft:oak_log mined=0 status=IN_PROGRESS`, degradation `0.0000`.
  - Scheduled rel `900`, issued rel `908`, gametime `43856`: same `mined=0 status=IN_PROGRESS`, degradation `0.0000`.
  - Scheduled rel `1300`, issued rel `1305`, gametime `44253`: same `mined=0 status=IN_PROGRESS`, degradation `0.0000`.
  - Scheduled rel `1700`, issued rel `1705`, gametime `44653`: same `mined=0 status=IN_PROGRESS`, degradation `0.0000`.
  - `MINING_STOP rel=2000 g=44948 reason=scheduled_stop_at_2000 final_degradation=0.0000`.
  - Driver calls `utdserver mineat -1 -2 "minecraft:oak_log" 50`; quoted syntax accepted. `mined=0` cause identified in source as `ServerSideMiningRunner.executeMining()` scanning `y=60..-54` only (surface oak logs are above y=60).
- Milestone discrete checks during window (all in transcript):
  - `WOOL_CHECK` at rel `0, 500, 1000, 1502, 2000, 2500, 3000, 3501, 4000, 4501` and post-window: every check `18/18 intact bad=[]`.
  - Restorations and wear mutations are fully enumerated from telemetry in `MUTATION_ARBITRATION_ANALYSIS.md`; notably 126 `ROAD_WEAR`/`GROUND_RESTORATION` pairs at `(-12,66,-28)` every 40 ticks.
- Window end direct observations:
  - `WINDOW END g=47955 rel=5007 wall_elapsed=250.4s pos=(-4.595, 67.0, -26.5) maxT=0.088030`.
  - `final_gametime=47955`, `requested_end=47948`; movement keys released in driver `finally`.
  - Post-window target `chunkinfo`: `regionalIdentity=3`, `state=DORMANT`, `T=0.089839`; cells 4–7 `ESTABLISHED_ROAD` values `223.629 / 1169.128 / 1250.727 / 573.733`.
  - Post-window regions: `identity=3`, `chunks=3`, `age=514`, `maturity=0.0762`, `state=DORMANT`; regioninfo members `-1,-2 -1,-1 0,-2`.
  - Post-window wool `18/18 bad=[]`.
- Telemetry windows/IDs:
  - Causal telemetry session `cmt-1797522271364`; session start `2026-12-17T15:44:31.365Z`; `session.json` final `"interrupted":false`.
  - Full causal file `.../runtime/server/utd_logs/causal_mutations/cmt-1797522271364/mutations.jsonl` (archived copy under attempt2 archive `telemetry/mutations.jsonl`).
  - Semantic telemetry run directory `2026-12-17T18-46-06` (archived `telemetry/semantic/semantic.jsonl`).
  - Experiment run `2026-12-17T18-44-31` (`runtime_seconds=2899.089`, `final_tick=56677`, `total_perturbations=9499`, `total_actuator_invocations=300426`; archived under `telemetry/experiment/`).

### Final census (taken after window completion, before shutdown)

- Final target census `.../census/r2_final_target_m1_m2.json`, top 89 / bottom 50, gametime `53637`: grass_block `192`, dirt_path `32`, coarse_dirt `20`, dirt `5`, unresolved unknown `7`; covers short_grass `30`, fern `7`.
- Final control census `.../census/r2_final_control_m2_m1.json`, top 90 / bottom 50, gametime `54549`: grass_block `248`, dirt `8`; covers short_grass `19`.
- Direct note: final census was taken at ticks 53637/54549 after the observation window ended (world kept ticking during post-window analysis/capture); it is not a T+5000-exact census. Window post-state itself is captured in the window transcript at gametime `47955`.

### Shutdown and preservation (direct observations)

- 19:31:36 `save-all flush` returned `Saved the game` (`.../logs/r2_shutdown_rcon.txt`).
- Pause menu opened; click `Disconnect` at 19:31:54; server log: `Dev lost connection: Disconnected`, `Dev left the game`; client returned to multiplayer server-list screen (screenshot `screenshots/r2_after_disconnect.png`). Client JVM PID `38662` killed. Pause-menu screenshot `screenshots/r2_pause_menu.png`.
- 19:32:50 RCON `stop` returned `Stopping the server`. Server log confirmed:
  - `Saving worlds`
  - `Saving chunks for level 'ServerLevel[world_rc_s3g_20261217_r2]'/minecraft:overworld`
  - `UTD-PERSIST atomic_save_ok file=utd_region_state.dat bytes=1126`
  - chunk saves for overworld/the_end/the_nether, `All dimensions are saved` at 19:32:56, `Thread RCON Listener stopped`.
- No `FabricServerLauncher` or `KnotClient` processes remained after shutdown.
- Preserved archive: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt2_quoted_mineat_d1_toggle_defect/` (338 MB; 80 files tracked in `archive.sha256`).
- Final JAR hashes after shutdown remained `c2cd1dbd...` on build, server, and client copies. No source changes (`git status` only untracked analysis directories).

## Failures/deviation summary

- Attempt 1: RCON `mineat` unquoted block-id parse failure (invalid attempt).
- Attempt 2:
  - Extraction/analysis discovered production D1 defect: 126 oscillation cycles at claimed column `(-12,66,-28)` (cell 5). No fix or rerun attempted.
  - Mining intervention returned `mined=0` for all 4 batches due to `ServerSideMiningRunner` y-range `60..-54` vs surface logs above y=60; mining/degradation criteria inconclusive/not established.
  - Claim expiry did not occur in window; NOT TESTED/INCONCLUSIVE.
  - Structure placed in target chunk `(-1,-2)` rather than adjacent chunk per plan wording; recorded as setup deviation.
  - Final census timing delayed to ticks 53637/54549; recorded.
  - `ActiveEffects` RCON query in baseline state returns "Found no elements matching ActiveEffects" due to wrong NBT path casing; mandatory effects were verified directly in full entity NBT (`active_effects`) in `r2_setup_and_spawn_baseline.txt`.
