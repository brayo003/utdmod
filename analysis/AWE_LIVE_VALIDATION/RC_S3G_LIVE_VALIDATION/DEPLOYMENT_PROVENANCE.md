# Deployment Provenance — S3-G Live Validation

## Source and artifact

- Repository: `/home/lenovo/Git/new_world`
- Branch: `defect-correction-baseline`
- HEAD commit: `54b18d47702941e606569c75f870586e5609cfdb`
- Worktree state at capture and after run: no tracked source modifications; `git status --short` showed only untracked `analysis/AWE_LIVE_VALIDATION/...` audit directories. No source edits, rebuild, commit, or push were performed during this validation.
- Build artifact path: `build/libs/utdmod-1.4.0-road-ecology.jar`
- Build artifact SHA-256:
  `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b`

### Embedded JAR provenance (`utd_build_provenance.properties`)

```
provenance.version=1
utd.version=1.4.0-road-ecology
build.id=20261217_151644
build.timestamp=2026-12-17T15:16:44Z
git.commit=54b18d47702941e606569c75f870586e5609cfdb
git.branch=defect-correction-baseline
git.dirty=false
git.dirty.tree=true
source.fingerprint=1a386221e87cc1c0f3ee4937c4a9e75e07f61822908c46a19dc0b97db2a3ac09
source.file.count=414
class.hash.stage=runtime_loaded
```

Interpretation: the embedded build manifest matches the checked-out commit and branch; `git.dirty.tree=true` is consistent with untracked analysis directories present in the worktree. The deployed artifact was not rebuilt.

## Deployed copies and final hash verification

| Location | SHA-256 |
|---|---|
| `build/libs/utdmod-1.4.0-road-ecology.jar` | `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b` |
| `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar` | `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b` |
| `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar` | `c2cd1dbd4730924c97a12bf53a1773e7af63177023c14be37b3e41242d58535b` |

Hashes were verified both before launch and after graceful shutdown; all three remained identical.

## Runtime mod backups

Predeployment old runtime JARs were backed up in place as `.bak-pre-rc-s3g-f2ac66c2-20261217`:

- `analysis/AWE_LIVE_VALIDATION/runtime/server/mods/utdmod-1.4.0-road-ecology.jar.bak-pre-rc-s3g-f2ac66c2-20261217`
  SHA-256 `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`
- `analysis/AWE_LIVE_VALIDATION/runtime/client_utd/mods/utdmod-1.4.0-road-ecology.jar.bak-pre-rc-s3g-f2ac66c2-20261217`
  SHA-256 `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947`

Deployment evidence files: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/deployment/` (`predeployment_jar_backups.sha256`, `installed_jar_hashes.sha256`, `active_utd_jars.txt`, `mods_listing.txt`).

## Server configuration and backups

- Original pre-campaign backup: `analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties.bak-rc-campaign-20261217` (copied to `deployment/server.properties.before_campaign`).
- Attempt-1 pre-change snapshot: `deployment/server.properties.before_r2` (hash recorded in `deployment/server_properties_backup.sha256`).
- Attempt-2 world-selection change only (`server_properties_r2.diff`):
  - `level-name=world_rc_s3g_20261217` → `level-name=world_rc_s3g_20261217_r2`.
- Effective settings during attempt 2 (`deployment/server.properties.r2_effective`):
  - `level-name=world_rc_s3g_20261217_r2`
  - `level-seed=20261205`
  - `gamemode=survival`, `difficulty=easy`, `online-mode=false`
  - `enable-rcon=true`, `rcon.port=25575`, `view-distance=10`, `simulation-distance=10`, `spawn-protection=0`
- No UTD configuration files were changed. Mandatory setup was applied at runtime via RCON and recorded in `scenarios/r2_setup_and_spawn_baseline.txt`:
  `time set day`; `gamerule doDaylightCycle false`; `gamerule doWeatherCycle true`; Haste V, Resistance II, Regeneration I, Saturation I; netherite axe/pickaxe/shovel/sword; 16 cooked beef; 64 torches. `gamerule doDaylightCycle` and `doWeatherCycle` were re-queried and matched.

## Worlds

- Attempt 1 world: `analysis/AWE_LIVE_VALIDATION/runtime/server/world_rc_s3g_20261217` (preserved under `attempt1_invalid_unquoted_mineat/world_snapshot/`).
- Attempt 2 fresh world: `analysis/AWE_LIVE_VALIDATION/runtime/server/world_rc_s3g_20261217_r2`, seed `20261205`.
- Archived final attempt-2 world snapshot: `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt2_quoted_mineat_d1_toggle_defect/world_snapshot/world_rc_s3g_20261217_r2/` (overworld + DIM1 + DIM-1 saved through graceful stop).
- Graceful shutdown confirmed by server log lines `ThreadedAnvilChunkStorage (world_rc_s3g_20261217_r2): All chunks are saved`, `ThreadedAnvilChunkStorage (DIM1): All chunks are saved`, `ThreadedAnvilChunkStorage (DIM-1): All chunks are saved`, and `ThreadedAnvilChunkStorage: All dimensions are saved`.

## Telemetry provenance

- Causal session: `cmt-1797522271364` (`experimentId=UTD_CAUSAL_ATTRIBUTION_002`, started `2026-12-17T15:44:31.365Z`, final `"interrupted":false`).
- Original path: `analysis/AWE_LIVE_VALIDATION/runtime/server/utd_logs/causal_mutations/cmt-1797522271364/{session.json,mutations.jsonl}`.
- Semantic telemetry run: `analysis/AWE_LIVE_VALIDATION/runtime/server/utd_logs/semantic_telemetry/2026-12-17T18-46-06/semantic.jsonl`.
- Experiment run: `analysis/AWE_LIVE_VALIDATION/runtime/server/logs/utd_experiments/2026-12-17T18-44-31/` (`metadata.json`, `summary.json`, `experiment.jsonl`, etc.).
- Archived copies of all attempt-2 telemetry are under `attempt2_quoted_mineat_d1_toggle_defect/telemetry/`.

## Attempt 1 preserved provenance (invalid attempt)

- Attempt 1 artifact was the same committed RC JAR; its run is preserved separately under `analysis/AWE_LIVE_VALIDATION/RC_S3G_LIVE_VALIDATION/attempt1_invalid_unquoted_mineat/` with world snapshot, logs (`server_final.log`, `server_at_first_shutdown.log`, `client.log`), census, telemetry (`session.json` session `cmt-1797521055503`, `mutations.jsonl`, `semantic.jsonl`, `experiment.jsonl`), and driver script. Its mining commands failed due to unquoted block id, so only attempt 2 is used for acceptance evidence.
