# S3-G D1 Corrected Live Validation Report (Paired-Control Version)

## Verdict

- **Overall: NOT REPRODUCED — INCONCLUSIVE, WITH POSITIVE OBSERVATIONAL EVIDENCE.**
- Fresh corrected JAR (`SHA-256 6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`) was deployed to a dedicated server and client; the build, server-runtime and client-runtime copies hash identically (verified independently during the evidence-integrity audit).
- **Observational evidence from the corrected run:** the 5,000-tick observation window (gametime `23665` → `28671`, rel `5006`) ran with continuous sprint/jump corridor movement along lane `z=-27.5` in target chunk `(-1,-2)`. Durable-wear cells 4–7 remained `ESTABLISHED_ROAD` throughout (cell 5: `827.961` pre-window → `1169.128` post-window). The evidence position `(-12,66,-28)` read `coarse_dirt` at all 25 sampled checks; `grass_block` probes failed at every check. Zero `GROUND_RESTORATION` events were recorded in causal telemetry session `cmt-1797729201282`, in the observation window and across the entire session. The same-position `ROAD_WEAR ↔ GROUND_RESTORATION` oscillation observed in the prior uncorrected run did not recur.
- **Causal interpretation (mandated):** the corrected run did not reproduce the original oscillation. The evidence position remained coarse dirt while its durable-wear claim was active. However, no GROUND_RESTORATION events occurred anywhere in the corrected session, so the run does not establish whether the restoration pathway attempted recovery and was blocked, or never became eligible. The result is consistent with the correction working but does not conclusively demonstrate the arbitration behaviour.
- **Separate test-harness limitation:** the synthetic `mineat` intervention was accepted syntactically (quoted block id `minecraft:oak_log`) but mined 0 blocks in all four batches because `ServerSideMiningRunner.executeMining()` scans only `y=60` down to `y=-54`, below the surface oak logs present in the target chunk. Mining interference/degradation progression was therefore not established.
- **Claim expiry was not tested:** no natural claim expiry occurred in the 5,000-tick window (cells 4–7 all remained `ESTABLISHED_ROAD` with changing wear values); expiry behaviour is classified `NOT TESTED` / `INCONCLUSIVE`.
- Structure safety passed: all 18 red wool blocks remained intact at every check, with zero causal mutations at any structure coordinate throughout the session.
- No source files, UTD configuration, or experimental controls were modified **during** the run; no rebuild or attempt-3 rerun was performed. The working tree retains exactly the pre-build two-file correction plus the new unit test (`ResourceRegenerationSurfaceRecoveryTest.java`), as recorded in `DEPLOYMENT_PROVENANCE.md`.

## Artifact and provenance

- Repository branch `defect-correction-baseline`; HEAD commit `54b18d47702941e606569c75f870586e5609cfdb`; build `2026-12-19T11:07:54Z`, `BUILD_EXIT=0`.
- Build artifact `build/libs/utdmod-1.4.0-road-ecology.jar` — `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c`; sources JAR `5b9d26167bb66899bd4f952d39007fdf2e38484e9ad104b67d39637cd6cfe5ca`.
- Embedded manifest: `git.commit=54b18d4…`, `git.branch=defect-correction-baseline`, `git.dirty=true`, `git.dirty.tree=true`, `source.fingerprint=df3d19bd0dc71f69f9f4378205e088394ee2a5edea92f99b4bf1fbd2edadb3f5`, `source.file.count=414`.
- Fresh world `world_rc_s3g_d1_corrected_20261219_r2` (seed `20261205`); only `level-name` changed in server properties.
- Deployed server copy `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` and deployed client copy `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar` — same SHA-256, re-verified independently.
- Full provenance, runtime history, and manifest scope: local `DEPLOYMENT_PROVENANCE.md`.

## Scenario and direct observations

INHERITED EVIDENCE — original artifacts remain in `analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION/` unless noted otherwise.

### Worlds and setup

- Fresh world `world_rc_s3g_d1_corrected_20261219_r2`, seed `20261205`; `minecraft:forest` at spawn/region; dedicated-server mode.
- Player `Dev` joined `localhost:25565`; mandatory effects/items applied (`Haste V`, `Resistance II`, `Regeneration I`, `Saturation I`, netherite axe/pickaxe/shovel/sword, 16 cooked beef, 64 torches); `doDaylightCycle=false`; `doWeatherCycle=true`.
- 18-block red wool structure at `x=-16..-14`, `z=-32..-30`, `y=90` and `y=-14`; verified `18/18` before the window, at every in-window check, and post-window; zero causal mutations at any of the 18 coordinates (raw-file recount: 0).
- Setup deviation (recorded): the structure was placed inside the target chunk `(-1,-2)` itself rather than an adjacent chunk.
- Control chunk `(-2,-1)`: absent substrate/ledger state; `regionalIdentity=none`; `eligible=false` at every control sample.

### Durable-wear establishment and region state

- Cells 4–7 established as `ESTABLISHED_ROAD` before the window (cell 4 `98.444`, cell 5 `827.961`, cell 6 `911.505`, cell 7 `387.338`); post-window cell 4 `261.514`, cell 5 `1169.128`, cell 6 `640.654`, cell 7 `361.736`.
- Region identity `2` formed during sustained movement and persisted (`age=2247`, maturity `0.1863`, chunks `5`).
- Telemetry sessions: `cmt-1797729201282` (`"interrupted":false`, started `2026-12-20T01:13:21.290Z`) covers the observation window and continued until final shutdown; earlier session `cmt-1797728255049` covers the pre-window establishment phase and post-build, pre-interruption activity (external runtime tree only).

### Observation window and interventions

- Driver script (inherited): `scripts/s3g_d1_corrected_campaign_driver.py`. Window `t0=23665`; requested end `28665`; final observed gametime `28671` (`rel=5006`). 58 drift corrections (`CORRECTION #1..#58`, last at rel `4933`); 86 pass reversals; final position `(-13.7, 68.0, -27.5)`.
- Mining batches scheduled at rel `500/900/1300/1700`, issued at rel `516/908/1305/1712` (gametimes `24181/24573/24970/25377`); every response: `mineat chunk=-1,-2 block=minecraft:oak_log mined=0 status=IN_PROGRESS`; degradation `0.0000` throughout; mining stopped at rel `2000`.
- Evidence position final state `coarse_dirt` (coarse_dirt probe PASSED, grass_block probe FAILED).
- Wool checks every ~500 ticks and post-window: `18/18 intact bad=[]`.
- Causal telemetry: external raw session `cmt-1797729201282`, 35,007 records.

## Mutation telemetry (recomputed from the raw session file)

Session-wide causal mutations (480 total; 34,527 `policy_evaluation` records excluded):

| Category | Count | Distinct positions |
|---|---:|---:|
| `ORE_PLACEMENT` | 356 | 356 |
| `FRONTIER_MARKER` | 31 | 31 |
| `COVER_PLACEMENT` | 63 | 63 |
| `ROAD_WEAR` | 30 | 18 |
| `GROUND_RESTORATION` | **0** | 0 |

Distinct mutation positions: 468; **no position carries more than one category**. Events at `(-12,66,-28)`: 0. Events at the 18 structure coordinates: 0. In-window (ticks `23665..28671`): 73 causal mutations (`ORE_PLACEMENT` 64, `FRONTIER_MARKER` 4, `ROAD_WEAR` 4, `COVER_PLACEMENT` 1), ticks `23735..28640`. Full detail: local `MUTATION_ARBITRATION_ANALYSIS.md`.

## Key finding: no oscillation in the corrected run

- Zero `GROUND_RESTORATION` events exist in the corrected session — in the window and across the full session.
- The evidence position remained `coarse_dirt` across all 25 samples while its cell-5 durable-wear claim stayed active.
- The pre-fix attempt-2 oscillation (126 cycles / 252 mutations / 251 alternations / 40-tick period at this position, window ticks `42950..47950`, session `cmt-1797522271364`) did not recur. Those figures are historical pre-fix results, preserved unchanged under `../RC_S3G_LIVE_VALIDATION/`, and are not attributed to the corrected session anywhere in this report set.
- Unclaimed-cell restoration was not exercised: no `GROUND_RESTORATION` event occurred at any position, claimed or unclaimed. Status: `NOT TESTED` / `INCONCLUSIVE`.

## Source-state note (static observation, not a run result)

The corrected source routes surface restoration through the arbitration gate: `ResourceRegenerationActuator.regenerateSurfaceRecoveryImpl()` → `SurfaceRecoveryAccess.restoreGroundToGrass()` (`ServerWorldSurfaceRecoveryAccess`) → `TerrainMutationSafety.restoreGroundToGrass()` → `isRestorationAllowed()` (`isRecoverableGround && !isRoadClaimedAt`) → `SpatialTrafficLedger.cellIndexAt` / `getDurableWear(cell) > 0.0`, with a TOCTOU re-read before the write and audit emission only after a successful write. This routing is verified in source; the run's zero-event outcome does not by itself demonstrate the gate's runtime behaviour (see the mandated causal interpretation above). Offline unit-test evidence is recorded in this directory's `PRE_LIVE_APPROVAL_REPORT.md`.

## Expiry analysis

- Cells 4–7 remained `ESTABLISHED_ROAD` with changing wear values throughout the window; documented decay half-life multi-hour (~6 hours) versus a ~250 s window. Status: `NOT TESTED` / `INCONCLUSIVE`; no expiry behaviour is claimed or inferred.

## Evidence index

LOCAL (this directory — seven files): `S3G_CORRECTED_LIVE_VALIDATION_REPORT.md` (this report), `S3G_CORRECTED_RUN_RECORD.md`, `DEPLOYMENT_PROVENANCE.md`, `MUTATION_ARBITRATION_ANALYSIS.md`, `ACCEPTANCE_MATRIX.md`, `PRE_LIVE_APPROVAL_REPORT.md`, `deployment/archive.sha256` (manifest covering the six report files; excludes itself).

INHERITED EVIDENCE — original artifacts remain in `analysis/AWE_LIVE_VALIDATION/RC_S3G_D1_CORRECTED_REVALIDATION/`: deployment records (`deployment/…`), run logs (`logs/…`), window and setup transcripts (`scenarios/…`, including `s3g_d1_corrected_mutation_analysis.json` and `all_mutations.tsv`), baseline censuses (`census/…`), screenshots, scripts, and the partial telemetry copy (`telemetry/cmt-1797729201282_prewindow/`) — with that directory's archive gaps documented in its own `DEPLOYMENT_PROVENANCE.md`.

EXTERNAL: raw sessions `runtime/server/utd_logs/causal_mutations/cmt-1797729201282/mutations.jsonl` (35,007 records) and `cmt-1797728255049/mutations.jsonl` (4,835 records); runtime world `world_rc_s3g_d1_corrected_20261219_r2/`; repository source. Pre-fix failure archive: `../RC_S3G_LIVE_VALIDATION/`.

## Overall decision

- **D1 live acceptance for the corrected run: NOT REPRODUCED — INCONCLUSIVE, WITH POSITIVE OBSERVATIONAL EVIDENCE.** The corrected run did not reproduce the original oscillation. The evidence position remained coarse dirt while its durable-wear claim was active. However, no GROUND_RESTORATION events occurred anywhere in the corrected session, so the run does not establish whether the restoration pathway attempted recovery and was blocked, or never became eligible. The result is consistent with the correction working but does not conclusively demonstrate the arbitration behaviour.
- The pre-fix attempt-2 FAIL (126-cycle oscillation) is preserved separately as a historical, independently documented result; pre-fix and corrected statistics are kept strictly separate throughout this report set.
- Mining/degradation and expiry criteria remain `NOT TESTED` / `INCONCLUSIVE` (harness `mined=0`; no natural expiry in-window).
- Resolving the INCONCLUSIVE D1 rows requires the paired controls defined in this directory's `PRE_LIVE_APPROVAL_REPORT.md`, which drive the production actuator entry point on claimed and unclaimed cells. That gate remains **HALTED — AWAITING OWNER APPROVAL**; no paired-control execution has begun.


## Paired-control execution outcome (post-gate addendum; offline reconciliation)

An authorized live paired-control execution took place after the approval gate, on telemetry session `cmt-1797733866768`. Verified outcome (full detail and artifact hashes in `live/deployment/control_execution_record.md` and `MUTATION_ARBITRATION_ANALYSIS.md`):

- `CONTROL A: INCONCLUSIVE — NO ELIGIBLE-ATTEMPT EVIDENCE RECORDED.` The control session contains zero `GROUND_RESTORATION` and zero `ROAD_WEAR` events, no surface-recovery attempt trace, no at-attempt durable-wear claim snapshot, and no target block-state observation. Zero events do not establish blocking, and no report describes the safety gate as having confirmed blocking behaviour. The previously cited wear value `635.996` is not attributed to this control session — it appears in no runtime artifact of the execution.
- `CONTROL B: INCONCLUSIVE — NO ELIGIBLE UNCLAIMED TARGET ESTABLISHED.` The archived client log demonstrates a read-only chunk probe sweep (target-site search), including repeated probes of chunk `(-1,-2)` and chunk `0,0`, and one successful block placement (`5,66,5`, 05:42:15). No record establishes any probed site satisfying the actuator's combined eligibility conditions, and no `GROUND_RESTORATION` event occurred, so no successful unclaimed restoration can be claimed. The earlier "world-generation restrictions" rationale is withdrawn as unsupported.
- Session statistics at archive capture (06:00:30): 23,284 records = 545 causal mutations (`ORE_PLACEMENT` 510, `FRONTIER_MARKER` 35) + 22,739 policy evaluations; `GROUND_RESTORATION` 0; events at `(-12,66,-28)` 0; structure-coordinate events 0; ticks `48005..82820`. The runtime file was still growing at capture time.

Execution deviations from the approved design (documented, not retroactively approved): the fresh world `world_rc_s3g_d1_paired_control_validation` was not created — the execution reused `world_rc_s3g_d1_corrected_20261219_r2`; no per-control session archive was produced during execution (copies archived only during reconciliation); reports/manifest were not updated after execution until this addendum. Halt status at reconciliation: client stopped 05:57:00; the server was subsequently stopped by the owner-authorized protocol shutdown at 06:16:43 local (process exit, telemetry quiescence and archived-copy integrity verified — see `live/deployment/control_execution_record.md`).

The three historical findings remain distinct and unmerged: pre-fix attempt-2 FAIL (126-cycle oscillation, session `cmt-1797522271364`); corrected revalidation NOT REPRODUCED — INCONCLUSIVE (session `cmt-1797729201282`); paired-control execution BOTH CONTROLS INCONCLUSIVE (session `cmt-1797733866768`). Overall D1 verdict is unchanged: **NOT REPRODUCED — INCONCLUSIVE, WITH POSITIVE OBSERVATIONAL EVIDENCE.**
