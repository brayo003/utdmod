# DEPLOYMENT_PROVENANCE.md — S3-G D1 Corrected Revalidation

## Build Information

- **Build command:** `./gradlew clean build`
- **Build result:** `BUILD SUCCESSFUL in 3m 18s`; `BUILD_EXIT=0` (recorded in local `logs/build.log` and `deployment/build_provenance.json`)
- **Build timestamp:** `2026-12-19T11:07:54Z`
- **Branch:** `defect-correction-baseline`
- **HEAD commit:** `54b18d47702941e606569c75f870586e5609cfdb`
- **Git dirty:** `true` — the D1 arbitration correction (`TerrainMutationSafety.java`, `ResourceRegenerationActuator.java`) and the new unit test `src/test/java/com/utdmod/field/ResourceRegenerationSurfaceRecoveryTest.java` were applied to the working tree **before** the build; the manifest records `git.dirty=true` for the built artifact
- **Build ID:** `20261219_110754`

## JAR Artifacts

| Artifact | Path | SHA-256 |
|---|---|---|
| Build output | `build/libs/utdmod-1.4.0-road-ecology.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |
| Sources JAR | `build/libs/utdmod-1.4.0-road-ecology-sources.jar` | `5b9d26167bb66899bd4f952d39007fdf2e38484e9ad104b67d39637cd6cfe5ca` |
| Archived build copy (local) | `deployment/utdmod-1.4.0-road-ecology.D1-corrected-20261219.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |
| Deployed server copy (external) | `runtime/server/mods/utdmod-1.4.0-road-ecology.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |
| Deployed client copy (external) | `runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar` | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` |

All build, server-runtime, client-runtime and archived copies hash identically. Predeployment backups of the prior corrected build hash `65ff39c03374d0a1a8531027d50a486a40c34162051853c1bd68cc6468696303` (`.bak-pre-d1-corrected-20261220_035706`, external runtime mods directories). Historical reference hashes: pre-fix defective build `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b`; prior corrected build `65ff39c0…`.

## Build Provenance (embedded in JAR manifest; local copy in `deployment/utd_build_provenance.properties`, `deployment/MANIFEST.MF`, `deployment/build_provenance.json`)

```
git.commit=54b18d47702941e606569c75f870586e5609cfdb
git.branch=defect-correction-baseline
git.dirty=true
git.dirty.tree=true
source.fingerprint=df3d19bd0dc71f69f9f4378205e088394ee2a5edea92f99b4bf1fbd2edadb3f5
source.file.count=414
```

## Deployment

- **Server (external runtime tree):** dedicated server, RCON `127.0.0.1:25575` (recorded in local `deployment/server.properties.effective`: `level-name=world_rc_s3g_d1_corrected_20261219_r2`, `level-seed=20261205`, `gamemode=survival`, `difficulty=easy`, `online-mode=false`, `enable-rcon=true`, `view-distance=10`, `simulation-distance=10`, `spawn-protection=0`). Pre-fresh-world snapshot and diff are archived locally (`deployment/server.properties.before_fresh_world`, `deployment/server_properties_fresh_world.diff`).
- **Client (external runtime tree):** `KnotClient`, username `Dev`, joined `localhost:25565`; local client logs archived in `logs/client.log`, `logs/client_resume1.log`.
- **Server/client mods:** both runtime mods directories contain only `utdmod-1.4.0-road-ecology.jar` (hash above) plus their predeployment `.bak` copies; the server mods directory also contains the unrelated `baritone.jar`.

## Source Integrity

- **Git fingerprint (from build manifest):** `df3d19bd0dc71f69f9f4378205e088394ee2a5edea92f99b4bf1fbd2edadb3f5`; source file count 414.
- **Working-tree state at evidence-integrity audit time:** modified tracked files are exactly the two pre-build correction files (`src/main/java/com/utdmod/core/TerrainMutationSafety.java`, `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java`); untracked additions are the new unit test `src/test/java/com/utdmod/field/ResourceRegenerationSurfaceRecoveryTest.java` and the evidence directories under `analysis/AWE_LIVE_VALIDATION/`. No source, config, coefficient or harness change was made **during** the live validation run.
- Offline unit-test evidence for the corrected arbitration seam is recorded in `../RC_S3G_D1_PAIRED_CONTROL_VALIDATION/PRE_LIVE_APPROVAL_REPORT.md` (Gradle command and captured results).

## Archive Provenance (accurate inventory — no manifest is claimed for this directory)

- **No `archive.sha256` manifest exists in this directory.** The only report-set manifest is `../RC_S3G_D1_PAIRED_CONTROL_VALIDATION/deployment/archive.sha256`, which covers that directory's six report files only.
- **Local inventory (58 files):** five report documents (`S3G_CORRECTED_LIVE_VALIDATION_REPORT.md`, `S3G_CORRECTED_RUN_RECORD.md`, `DEPLOYMENT_PROVENANCE.md`, `MUTATION_ARBITRATION_ANALYSIS.md`, `ACCEPTANCE_MATRIX.md`); `deployment/` — `build_provenance.json`, `final_summary.json`, `DEPLOYED_JAR_HASHES.txt`, `MANIFEST.MF`, `PREBUILD_STATE.txt`, `utd_build_provenance.properties`, archived JAR copy, server-property snapshots and diff, jar-backup path records; `logs/` — `build.log`, `client.log`, `client_resume1.log`, `durable_wear_console.log`, `durable_wear_rcon.txt`, `durable_wear_resume_console.log`, `durable_wear_resume_rcon.txt`, `s3g_d1_corrected_window_console.log`, `s3g_d1_corrected_window_rcon.txt`; `scenarios/` — 11 transcripts/TSVs/JSON artifacts; `census/` — 4 census files plus `.done` marker; `screenshots/` — 2 PNG files; `scripts/` — 9 Python drivers/scanners; `telemetry/cmt-1797729201282_prewindow/` — 2 files.
- **Recorded archive gaps (documented, not reconstructed):**
  1. `archive/` and `world_snapshot/` subdirectories exist and are **empty** — no world snapshot is archived here.
  2. `telemetry/cmt-1797729201282_prewindow/mutations.jsonl` is a **partial copy**: the first 8,820 records of the 35,007-record session file (SHA-256 `0ac85c55…` vs the full external file's `0b402f6e…`); the copy covers the pre-window prefix only. Its `session.json` is byte-identical to the runtime session file (`2b3ac92e…`).
  3. Telemetry session **`cmt-1797728255049` is not archived** in this directory; it exists only under the external runtime tree (`runtime/server/utd_logs/causal_mutations/cmt-1797728255049/`, 4,835 records, ticks `2355..13840`).
  4. No semantic or experiment telemetry copies exist in this directory; the raw semantic/experiment logs remain external under `runtime/server/utd_logs/`.
- Independent reconstruction of the run therefore requires, in addition to this directory, the external runtime tree (`runtime/server/`, `runtime/logs/`) and the repository source at commit `54b18d4…` with the two-file correction applied.


## Provenance Addendum (later paired-control execution)

A later owner-authorized paired-control execution reused the world and runtime tree of this corrected run: session `cmt-1797733866768` (started `2026-12-20T02:31:06.776Z`; server restart ~05:31; client restart 05:31:53; client stop 05:57:00; server-side activity continued past 06:00, stop unconfirmed at reconciliation time). Its evidence and verdicts are recorded separately under `../RC_S3G_D1_PAIRED_CONTROL_VALIDATION/` (`live/deployment/control_execution_record.md`, report addenda, regenerated manifest). No artifact in this directory was altered by that execution, and all corrected-run provenance statements above stand unchanged; the later session is referenced here only to keep the provenance chain consistent.
