# S3-G D1 Corrected Run Record (Paired-Control Version)

Evidence labels: paths under `RC_S3G_D1_CORRECTED_REVALIDATION/` are INHERITED EVIDENCE (original artifacts remain there); runtime/repository paths are EXTERNAL. This directory contains report documents and its manifest only.

## Observation Window

- **Driver script (inherited):** `RC_S3G_D1_CORRECTED_REVALIDATION/scripts/s3g_d1_corrected_campaign_driver.py`
- **T0 (window start):** gametime `23665`
- **Requested end:** gametime `28665` (relative tick 5000)
- **Final observed gametime:** `28671` (relative tick 5006, 6-tick polling overshoot covering the full ≥5,000-tick window)
- **Window elapsed wall time:** ~250 s (`250.3 s` per driver summary)
- **Player movement:** continuous sprint/jump corridor movement along lane `z=-27.5` in target chunk `(-1,-2)`; 58 drift corrections (`CORRECTION #1..#58`; last `#58` at rel `4933`, gametime `28598`); 86 pass reversals; final position `(-13.7, 68.0, -27.5)`
- **Mining interventions:** four batches scheduled at rel `500/900/1300/1700`, issued at rel `516/908/1305/1712` (gametimes `24181/24573/24970/25377`); all returned `mineat chunk=-1,-2 block=minecraft:oak_log mined=0 status=IN_PROGRESS`; degradation `0.0000`; mining stopped at rel `2000` by schedule

## Pre-Window Baseline (inherited)

- **Target-chunk census** (`RC_S3G_D1_CORRECTED_REVALIDATION/census/prewindow_target_m1_m2.json`): gametime `22565`; blocks `grass_block: 171`, `dirt: 6`, `coarse_dirt: 21`, `unknown: 5`; covers `short_grass: 26`, `fern: 7`; elapsed `47.6 s`
- **Control-chunk census** (`census/prewindow_control_m2_m1.json`): gametime `23552`; blocks `grass_block: 248`, `dirt: 8`; covers `short_grass: 19`; elapsed `49.3 s`
- **Wool structure:** `18/18` intact before the window, at every check, and post-window; `bad=[]`
- **Evidence position:** `(-12,66,-28)` block = `coarse_dirt` (coarse_dirt probe PASSED; grass_block probe FAILED)
- **Telemetry session covering the window:** `cmt-1797729201282` (`"interrupted":false`, started `2026-12-20T01:13:21.290Z`; raw file external under `runtime/server/utd_logs/causal_mutations/`)
- **Earlier session:** `cmt-1797728255049` — pre-window durable-wear establishment and post-build, pre-interruption activity; external runtime telemetry tree only

## Observation Window Summary (inherited transcript facts)

- **Continuous movement:** sprint along the corridor inside target chunk `(-1,-2)`, lane `z=-27.5`, with dynamic drift corrections via RCON `tp` when the position left `x ∈ [-13.7, -2.4]` or dropped below `y=62.0`
- **Sampling:** every ~200 ticks (read-only `utdserver chunkinfo`, `regions`, `ecology`, evidence-block probe); control-chunk and wool checks every ~500 ticks
- **Evidence-position block-state checks:** `coarse_dirt` at all 25 recorded samples (gametimes `23666..28465`)
- **Final chunkinfo target:** `[UTD-CHUNK] chunk=-1,-2 exposure=1903.923 axisX=1897.619 axisZ=9.838 corridor=9.048e-72 road=0.000000 traversalThreshold=31.0 eligible=true regionalIdentity=2 state=DORMANT localDisturbance=1903.923 T=0.099465`
- **Final chunkinfo control:** `[UTD-CHUNK] chunk=-2,-1 exposure=0.000 … eligible=false regionalIdentity=none localDisturbance=0.000`
- **Final regions:** `[UTD-REGION] identity=2 chunks=5 age=2247 maturity=0.1863 state=DORMANT total=1`
- **Final wool:** `18/18` intact, `bad=[]`
- **Final evidence block:** `coarse_dirt` at `(-12,66,-28)`
- **Final durable-wear cells 4–7:** `4=ESTABLISHED_ROAD:261.514`, `5=ESTABLISHED_ROAD:1169.128`, `6=ESTABLISHED_ROAD:640.654`, `7=ESTABLISHED_ROAD:361.736`
- **Causal telemetry (window):** 73 causal mutations (ORE 64, FRONTIER 4, ROAD_WEAR 4, COVER 1); **zero GROUND_RESTORATION events**
- **Window result:** **NOT REPRODUCED — INCONCLUSIVE.** Zero GROUND_RESTORATION events were recorded anywhere in the session, the claimed cell persisted, and no oscillation was reproduced. Because no restoration event occurred at any position (claimed or unclaimed), the run does not establish whether the restoration pathway attempted recovery and was blocked, or never became eligible.

## Post-Window State and Runtime History

- **Recorded shutdown sequence (inherited logs):** `save-all flush`; client disconnect (`Dev left the game`); graceful RCON stop; world `world_rc_s3g_d1_corrected_20261219_r2` saved with `utd_region_state.dat` and `chunk_tension_data.dat` (external world directory).
- **Final JAR hashes:** build/server/client all `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`.
- **Working-tree state:** no source, config or coefficient change was made during the run. At audit time the tree retains exactly the pre-build two-file correction (`TerrainMutationSafety.java`, `ResourceRegenerationActuator.java`) plus the untracked unit test `ResourceRegenerationSurfaceRecoveryTest.java` and evidence directories; see local `DEPLOYMENT_PROVENANCE.md`.
- **Runtime history after the recorded window stop (~04:28 local):** read-only verification activity continued until approximately 04:47 — world saves around 04:38 and 04:43, `utdserver chunkinfo`/`regioninfo` RCON probes at 04:46:33, and log finalization at 04:47:02. The causal log of session `cmt-1797729201282` was appended until 04:47:02 and contains no new mutation categories. **No paired-control execution occurred, and no new telemetry session was created after `cmt-1797729201282`.**

## Reports

- LOCAL: `S3G_CORRECTED_LIVE_VALIDATION_REPORT.md`, `S3G_CORRECTED_RUN_RECORD.md` (this file), `DEPLOYMENT_PROVENANCE.md`, `MUTATION_ARBITRATION_ANALYSIS.md`, `ACCEPTANCE_MATRIX.md`, `PRE_LIVE_APPROVAL_REPORT.md`, `deployment/archive.sha256`
- INHERITED corrected-run evidence set: `../RC_S3G_D1_CORRECTED_REVALIDATION/`
- Pre-fix failure archive: `../RC_S3G_LIVE_VALIDATION/`


## Paired-Control Execution Record (addendum)

- **Session:** `cmt-1797733866768` (`startedAt 2026-12-20T02:31:06.776Z`, `"interrupted":false`); world reused: `world_rc_s3g_d1_corrected_20261219_r2` (approved fresh world `world_rc_s3g_d1_paired_control_validation` was not created — recorded deviation).
- **Timeline (verified):** server restart ~05:30:45–05:31:06; client restart 05:31:53; client stop 05:57:00; server-side activity continued past 06:00 until the owner-authorized protocol shutdown at **06:16:43 local** (`save-all flush` + RCON `stop` per `gameplay_protocol.md`; log records `All dimensions are saved` and `Thread RCON Listener stopped`; process exit, telemetry quiescence with session hash stable over 45 s, and archived-copy integrity all verified — see `live/deployment/control_execution_record.md`).
- **Session statistics at archive capture (06:00:30):** 23,284 records = 545 causal mutations (`ORE_PLACEMENT` 510, `FRONTIER_MARKER` 35) + 22,739 policy evaluations; `GROUND_RESTORATION` 0; `ROAD_WEAR` 0; events at `(-12,66,-28)` 0; structure-coordinate events 0; ticks `48005..82820`.
- **Probe evidence:** archived client log shows a read-only `utdserver chunkinfo` sweep (05:36:56–05:43:31) including chunk `(-1,-2)` and chunk `0,0`, and one successful block placement (`5,66,5`, 05:42:15); no placement-failure messages; no block-state probes of the evidence column; no ledger snapshots; no surface-recovery attempt traces.
- **Control verdicts:** `CONTROL A: INCONCLUSIVE — NO ELIGIBLE-ATTEMPT EVIDENCE RECORDED.` `CONTROL B: INCONCLUSIVE — NO ELIGIBLE UNCLAIMED TARGET ESTABLISHED.` No criterion is upgraded on absence of events; the wear value `635.996` is not attributed to this execution (absent from its artifacts).
- **Archived evidence (this directory):** `live/telemetry/cmt-1797733866768/` (mutations copy SHA-256 `aee210a7…6355b`; session.json copy `f4a81b47…856b`), `live/logs/control_client_latest.log` (`111f4ad5…5368`), `live/logs/control_server_latest.log` (`7399baf3…30e2e`), `live/deployment/control_execution_record.md`. Semantic (436 MB) and experiment (314 MB) log directories for this session remain external and unarchived (size).
- **Halt:** no retry, new world, or further live validation is authorized; owner confirmation of the server stop is outstanding.
