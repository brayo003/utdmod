# S3-G D1 Corrected Run Record

## Observation Window

- **Driver script:** `scripts/s3g_d1_corrected_campaign_driver.py`
- **T0 (window start):** gametime `23665`
- **Requested end:** gametime `28665` (relative tick 5000)
- **Final observed gametime:** `28671` (relative tick 5006, 6-tick polling overshoot covering the full ≥5,000-tick window)
- **Window elapsed wall time:** ~250 s (`250.3 s` per driver summary)
- **Player movement:** continuous sprint/jump corridor movement along lane `z=-27.5` in target chunk `(-1,-2)`; 58 drift corrections (`CORRECTION #1..#58`; last `#58` at rel `4933`, gametime `28598`); 86 pass reversals; final position `(-13.7, 68.0, -27.5)`
- **Mining interventions:** four batches scheduled at rel `500/900/1300/1700`, issued at rel `516/908/1305/1712` (gametimes `24181/24573/24970/25377`); all returned `mineat chunk=-1,-2 block=minecraft:oak_log mined=0 status=IN_PROGRESS`; degradation `0.0000`; mining stopped at rel `2000` by schedule (`MINING_STOP rel=2000`)

## Pre-Window Baseline

- **Baseline target-chunk census** (`census/prewindow_target_m1_m2.json`): gametime `22565`; blocks `grass_block: 171`, `dirt: 6`, `coarse_dirt: 21`, `unknown: 5`; covers `short_grass: 26`, `fern: 7`; elapsed `47.6 s`
- **Baseline control-chunk census** (`census/prewindow_control_m2_m1.json`): gametime `23552`; blocks `grass_block: 248`, `dirt: 8`; covers `short_grass: 19`; elapsed `49.3 s`
- **Wool structure:** `18/18` red wool intact before the window, at every in-window check, and post-window; `bad=[]`
- **Evidence position:** `(-12,66,-28)` block = `coarse_dirt` (coarse_dirt probe PASSED; grass_block probe FAILED)
- **Telemetry session covering the window:** `cmt-1797729201282` (`"interrupted":false`, started `2026-12-20T01:13:21.290Z`)
- **Earlier session:** `cmt-1797728255049` — pre-window durable-wear establishment and post-build, pre-interruption activity; preserved in the runtime telemetry tree, not archived in this directory

## Observation Window Summary

- **Continuous movement:** sprint along the corridor inside target chunk `(-1,-2)`, lane `z=-27.5`, with dynamic drift corrections via RCON `tp` when the position left `x ∈ [-13.7, -2.4]` or dropped below `y=62.0`
- **Sampling:** every ~200 ticks (read-only `utdserver chunkinfo`, `regions`, `ecology`, evidence-block probe); control-chunk checks and wool checks every ~500 ticks
- **Evidence-position block-state checks:** every ~200 ticks; recorded states were `coarse_dirt` at all 25 samples (window transcript `evidence_states`, gametimes `23666..28465`)
- **Drift corrections:** 58 total; last correction `#58` at rel `4933` from `(-2.336,67.000,-27.500)` to `(-3.000,68.2,-27.5)`
- **Final chunkinfo target:** `[UTD-CHUNK] chunk=-1,-2 exposure=1903.923 axisX=1897.619 axisZ=9.838 corridor=9.048e-72 road=0.000000 traversalThreshold=31.0 eligible=true regionalIdentity=2 state=DORMANT localDisturbance=1903.923 T=0.099465`
- **Final chunkinfo control:** `[UTD-CHUNK] chunk=-2,-1 exposure=0.000 … eligible=false regionalIdentity=none localDisturbance=0.000`
- **Final regions:** `[UTD-REGION] identity=2 chunks=5 age=2247 maturity=0.1863 state=DORMANT total=1`
- **Final ecology:** `registered=true region_steps=9809 regions_processed=9805 regional_succession_updates=9805 local_succession_updates=19330 blocks_applied=63 spatial_exchange_pairs=8556 spatial_litter_moved=1.2488 … visual_regrown=63`
- **Final wool:** `18/18` intact, `bad=[]`
- **Final evidence block:** `coarse_dirt` at `(-12,66,-28)`
- **Final durable-wear cells 4–7:** `4=ESTABLISHED_ROAD:261.514`, `5=ESTABLISHED_ROAD:1169.128`, `6=ESTABLISHED_ROAD:640.654`, `7=ESTABLISHED_ROAD:361.736`
- **Causal telemetry (window):** 73 causal mutations (ORE 64, FRONTIER 4, ROAD_WEAR 4, COVER 1); **zero GROUND_RESTORATION events**
- **Window result:** **NOT REPRODUCED — INCONCLUSIVE.** Zero GROUND_RESTORATION events were recorded anywhere in the session, the claimed cell persisted, and no oscillation was reproduced. Because no restoration event occurred at any position (claimed or unclaimed), the run does not establish whether the restoration pathway attempted recovery and was blocked, or never became eligible.

## Post-Window State and Runtime History

- **Recorded shutdown sequence:** `save-all flush`; client disconnect (`Dev left the game`); graceful RCON stop; world `world_rc_s3g_d1_corrected_20261219_r2` saved with `utd_region_state.dat` and `chunk_tension_data.dat`.
- **Final JAR hashes:** build/server/client all `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`.
- **Working-tree state:** no source, config or coefficient change was made during the run. At audit time the tree retains exactly the pre-build two-file correction (`TerrainMutationSafety.java`, `ResourceRegenerationActuator.java`) plus the untracked unit test `ResourceRegenerationSurfaceRecoveryTest.java` and evidence directories; see `DEPLOYMENT_PROVENANCE.md`.
- **Runtime history after the recorded window stop (~04:28 local):** read-only verification activity continued until approximately 04:47 — world saves around 04:38 and 04:43, `utdserver chunkinfo`/`regioninfo` RCON probes at 04:46:33, and log finalization at 04:47:02. The causal log of session `cmt-1797729201282` was appended until 04:47:02 and contains no new mutation categories. **No paired-control execution occurred, and no new telemetry session was created after `cmt-1797729201282`.**

## Reports Generated

- `S3G_CORRECTED_LIVE_VALIDATION_REPORT.md` — validation report with the corrected D1 verdict
- `DEPLOYMENT_PROVENANCE.md` — deployment provenance, JAR hashes, archive inventory and gaps
- `MUTATION_ARBITRATION_ANALYSIS.md` — recomputed corrected-session mutation statistics
- `ACCEPTANCE_MATRIX.md` — 14-criterion matrix with mandated interpretation
- Paired-control approval gate: `../RC_S3G_D1_PAIRED_CONTROL_VALIDATION/PRE_LIVE_APPROVAL_REPORT.md` (**HALTED — AWAITING OWNER APPROVAL**)


## Provenance Addendum (later paired-control execution)

After the corrected run documented above, an owner-authorized paired-control execution (telemetry session `cmt-1797733866768`, started `2026-12-20T02:31:06.776Z`) reused this world, `world_rc_s3g_d1_corrected_20261219_r2`. That execution and its verdicts (`CONTROL A: INCONCLUSIVE — NO ELIGIBLE-ATTEMPT EVIDENCE RECORDED.`; `CONTROL B: INCONCLUSIVE — NO ELIGIBLE UNCLAIMED TARGET ESTABLISHED.`) are reported exclusively in `../RC_S3G_D1_PAIRED_CONTROL_VALIDATION/` (see its `live/deployment/control_execution_record.md`). All corrected-run session facts in this record (`cmt-1797729201282`, `cmt-1797728255049`) are unchanged by that later execution; no historical finding is merged across sessions.
