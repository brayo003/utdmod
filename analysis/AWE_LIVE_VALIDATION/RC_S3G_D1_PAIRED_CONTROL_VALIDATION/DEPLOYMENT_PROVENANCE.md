# DEPLOYMENT_PROVENANCE.md — S3-G D1 Corrected Revalidation (Paired-Control Version)

## Build Information

- **Build command:** `./gradlew clean build`
- **Build result:** `BUILD SUCCESSFUL in 3m 18s`; `BUILD_EXIT=0`
- **Build log (INHERITED EVIDENCE — original artifact remains in `RC_S3G_D1_CORRECTED_REVALIDATION/`):** `logs/build.log`
- **Build timestamp:** `2026-12-19T11:07:54Z`
- **Branch:** `defect-correction-baseline`
- **HEAD commit:** `54b18d47702941e606569c75f870586e5609cfdb`
- **Git dirty:** `true` — the D1 arbitration correction (`TerrainMutationSafety.java`, `ResourceRegenerationActuator.java`) and the new unit test `ResourceRegenerationSurfaceRecoveryTest.java` were applied to the working tree **before** the build
- **Build ID:** `20261219_110754`

## JAR Artifacts

| Artifact | Path | SHA-256 |
|---|---|---|
| Build output (EXTERNAL) | `build/libs/utdmod-1.4.0-road-ecology.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |
| Sources JAR (EXTERNAL) | `build/libs/utdmod-1.4.0-road-ecology-sources.jar` | `5b9d26167bb66899bd4f952d39007fdf2e38484e9ad104b67d39637cd6cfe5ca` |
| Archived build copy (INHERITED) | `RC_S3G_D1_CORRECTED_REVALIDATION/deployment/utdmod-1.4.0-road-ecology.D1-corrected-20261219.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |
| Deployed server copy (EXTERNAL) | `runtime/server/mods/utdmod-1.4.0-road-ecology.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |
| Deployed client copy (EXTERNAL) | `runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |

All build, server-runtime, client-runtime and archived copies hash identically. Predeployment backups of the prior corrected build hash `65ff39c03374d0a1a8531027d50a486a40c34162051853c1bd68cc6468696303` (`.bak-pre-d1-corrected-20261220_035706`). Historical reference hashes: pre-fix defective build `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b`.

## Build Provenance (embedded in JAR manifest)

```
git.commit=54b18d47702941e606569c75f870586e5609cfdb
git.branch=defect-correction-baseline
git.dirty=true
git.dirty.tree=true
source.fingerprint=df3d19bd0dc71f69f9f4378205e088394ee2a5edea92f99b4bf1fbd2edadb3f5
source.file.count=414
```

INHERITED EVIDENCE — original artifacts remain in `RC_S3G_D1_CORRECTED_REVALIDATION/`: `deployment/build_provenance.json`, `deployment/utd_build_provenance.properties`, `deployment/MANIFEST.MF`, `deployment/DEPLOYED_JAR_HASHES.txt`, `deployment/final_summary.json`.

## Deployment (inherited corrected run; no new deployment occurred for the paired-control stage)

- **Server:** dedicated server, RCON `127.0.0.1:25575`; `level-name=world_rc_s3g_d1_corrected_20261219_r2`, `level-seed=20261205` (INHERITED: `RC_S3G_D1_CORRECTED_REVALIDATION/deployment/server.properties.effective`, `server.properties.before_fresh_world`, `server_properties_fresh_world.diff`).
- **Client:** `KnotClient`, username `Dev`, joined `localhost:25565` (INHERITED: `RC_S3G_D1_CORRECTED_REVALIDATION/logs/client.log`, `logs/client_resume1.log`).
- **Mods directories (EXTERNAL):** server and client runtime mods directories each contain `utdmod-1.4.0-road-ecology.jar` with the hash above; no JAR substitution occurred during the run.

## Source Integrity

- **Git fingerprint (from build manifest):** `df3d19bd0dc71f69f9f4378205e088394ee2a5edea92f99b4bf1fbd2edadb3f5`; source file count 414.
- **Working-tree state at evidence-integrity audit time:** modified tracked files are exactly the two pre-build correction files (`src/main/java/com/utdmod/core/TerrainMutationSafety.java`, `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`); untracked additions are the new unit test `src/test/java/com/utdmod/field/ResourceRegenerationSurfaceRecoveryTest.java` and the evidence directories under `analysis/AWE_LIVE_VALIDATION/`. No source, config, coefficient or harness change was made **during** the live validation run, and none has been made since.
- **Offline unit-test evidence** (Gradle command and captured results for `ResourceRegenerationSurfaceRecoveryTest`) is recorded in this directory's `PRE_LIVE_APPROVAL_REPORT.md`.

## Runtime History (evidence-integrity audit finding)

The corrected run's recorded shutdown occurred at approximately 04:28 local time. Runtime logs subsequently show read-only verification activity until approximately 04:47: world saves around 04:38 and 04:43, `utdserver chunkinfo/regioninfo` RCON probes at 04:46:33, and log finalization at 04:47:02 (`runtime/logs/latest.log`, `runtime/server/logs/latest.log`, world-file mtimes). No new causal-mutation telemetry session was created after `cmt-1797729201282`, whose log was appended until 04:47:02 with no new mutation categories. **No paired-control execution occurred.** These probes are read-only verification activity, not paired-control execution, and are reported as such in `PRE_LIVE_APPROVAL_REPORT.md`.

## Archive Provenance

- **Local manifest:** `deployment/archive.sha256` — regenerated during the evidence-integrity repair; covers the six local report files (`S3G_CORRECTED_LIVE_VALIDATION_REPORT.md`, `S3G_CORRECTED_RUN_RECORD.md`, `DEPLOYMENT_PROVENANCE.md`, `MUTATION_ARBITRATION_ANALYSIS.md`, `ACCEPTANCE_MATRIX.md`, `PRE_LIVE_APPROVAL_REPORT.md`) and excludes the manifest file itself. Verified with `sha256sum -c` from the repository root.
- **Local inventory:** exactly seven files — the six report files above plus `deployment/archive.sha256`. This directory contains **no** telemetry copies, logs, scenarios, census data, screenshots, scripts, world snapshots, or JAR copies.
- **Inherited evidence** (original artifacts remain in `RC_S3G_D1_CORRECTED_REVALIDATION/`, with its archive gaps documented in that directory's `DEPLOYMENT_PROVENANCE.md`): deployment records, run logs, scenarios, census, screenshots, scripts, and the partial telemetry copy.
- **External raw evidence:** runtime tree (`runtime/server/utd_logs/causal_mutations/cmt-1797729201282/` full 35,007-record session, `cmt-1797728255049/`, semantic/experiment logs, world directory `world_rc_s3g_d1_corrected_20261219_r2/`) and the repository source at commit `54b18d4…`.
- The manifest does **not** claim coverage of inherited or external evidence; those files are not hashed by it.


## Paired-Control Execution Addendum (offline reconciliation)

- The authorized paired-control execution ran on session `cmt-1797733866768` (started `2026-12-20T02:31:06.776Z`) using the existing world `world_rc_s3g_d1_corrected_20261219_r2` — a recorded deviation from the approved fresh-world design (`world_rc_s3g_d1_paired_control_validation`, not created). No retrospective approval is implied.
- Verified timeline: server restart ~05:30:45–05:31:06; client restart 05:31:53; client stop 05:57:00; server-side activity continued past 06:00 until the owner-authorized protocol shutdown at 06:16:43 local, after which process exit, telemetry quiescence (session hash stable over 45 s) and archived-copy integrity were verified.
- Session statistics at archive capture (06:00:30): 23,284 records = 545 causal mutations (`ORE_PLACEMENT` 510, `FRONTIER_MARKER` 35) + 22,739 policy evaluations; `GROUND_RESTORATION` 0; `ROAD_WEAR` 0; no events at `(-12,66,-28)` or the structure coordinates; ticks `48005..82820`. The runtime originals kept growing after capture; copies are capture-time snapshots.
- Control verdicts: `CONTROL A: INCONCLUSIVE — NO ELIGIBLE-ATTEMPT EVIDENCE RECORDED.` `CONTROL B: INCONCLUSIVE — NO ELIGIBLE UNCLAIMED TARGET ESTABLISHED.` The "world-generation restrictions" rationale is withdrawn (one block placement succeeded at `5,66,5`, 05:42:15; no placement-failure evidence exists), and the wear value `635.996` is not attributed to this execution.
- New local archive contents (byte copies, originals untouched): `live/telemetry/cmt-1797733866768/mutations.jsonl` (`aee210a72622e64d0b3dff70ae46ea8b3919e223f653bb659c15778f83b5635b`), `live/telemetry/cmt-1797733866768/session.json` (`f4a81b472851d6ac4657b61de4d64e61c376669e78cbca74d1a9dae12e89156b`), `live/logs/control_client_latest.log` (`111f4ad5f071c9029942ef979e61544de14d252f9366245e2ba1eabc7bba5368`), `live/logs/control_server_latest.log` (`7399baf30a2118a1661daa6f23953ed9005feb3a9768675689d26ad185830e2e`), `live/deployment/control_execution_record.md` (verified-fact register, including the unavailable-evidence list).
- External, not copied (size): semantic telemetry dir `runtime/server/utd_logs/semantic_telemetry/2026-12-20T05-31-27/` (436 MB) and experiment dir `runtime/server/logs/utd_experiments/2026-12-20T05-31-06/` (314 MB).
- Unavailable (never produced; not reconstructed): per-control transcripts, at-attempt ledger snapshots, evidence-column block-state probes, eligibility-state records at probe sites, surface-recovery attempt traces.
- The manifest scope statement below is superseded by the regenerated manifest covering the six report files plus the `live/` archive copies listed above (the manifest lists its exact entries; it still covers no inherited or external evidence).
