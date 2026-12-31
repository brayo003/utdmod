# Phase 7 — Fabric Server Setup Report

**Date:** 2026-12-31
**Repository:** `/home/lenovo/Git/new_world`
**Artifact under test:** `build/libs/utdmod-1.4.0-road-ecology.jar`
SHA-256 `c3de53ad3d07e12a7e04fda95318e795c572cf32fcc0cf4a1c3af887a0d645db`

## 1. Disposable Task D cohort server (Phase 7C)

A separate disposable server was prepared at `/tmp/utd-marl-phase7-server` using
`simulation_lab/marl_phase7_live/prepare_disposable_server.sh`. It does not share worlds, ports,
or player data with the historical live runtime server.

- Source server inputs copied from the repo-local verified runtime:
  `fabric-server-launch.jar` SHA-256 `8ccb0a2071893ce0e0d84c1a397d318b0c185e5fc0295d22461c02b17743d6c5`,
  `server.jar`, `fabric-server-launcher.properties`, Fabric API
  `fabric-api-0.97.3+1.20.4.jar` SHA-256 `5c11c93b21e0fbcd83dd11c6059479143f3d422bceac4153c3e55806ba9371f1`.
- The Phase 7 built artifact was copied into the disposable server and only the explicit
  `utd-mod-config.properties` MARL keys were overlaid. Resulting disposable server JAR SHA-256:
  `ae6080433fadb650d545e1cd6f7c0a8e7254bfc071fb958bd98f2da9025b6189`
  (`results/prepare_disposable_server.txt`).
- Overlay settings: `marl_taskd_enabled=true`,
  `marl_taskd_task_activation_enabled=true`, `marl_taskd_telemetry_enabled=true`,
  producer role `PRODUCER`, receiver role `DECIDER`, relay placement `correct`, policy seed
  `4105`, `marl_skeleton_controller_enabled=false`. The bundled base properties omit the Task D
  keys; `TaskDConfig.load` supplies safe off defaults when they are absent.
- Server properties: localhost-only `127.0.0.1`, game port `25585`, RCON port `25595`, RCON
  password `phase7-disposable-2026`, `online-mode=false`, `allow-cheats=true`,
  `spawn-protection=0`, `view-distance=6`, `simulation-distance=6`, `max-tick-time=-1`,
  `sync-chunk-writes=true`, `generate-structures=false`, `spawn-monsters=true`,
  `spawn-animals=false`, `spawn-npcs=false`, fixed `level-seed=6819006`.
- Each trial in the 80-trial cohort is launched as a separate JVM and separate `level-name`,
  never reusing a world directory. This guarantees authoritative `ChunkTensionData` begins at
  publication epoch zero and avoids cross-trial world carry-over.
- No existing historical world or runtime file was copied into or removed by the disposable
  preparation.

## 2. Auxiliary disposable server (configuration isolation, skeleton, restart)

A second disposable server path `/tmp/utd-marl-phase7-aux` is used for non-cohort runtime checks
without touching the cohort server or its worlds:

- Game port `25586`, RCON port `25596`, RCON password `phase7-disposable-2026`, localhost-bound,
  `level-seed=6819006`, fixed `/tmp/utd-marl-phase7-aux` guard in `prepare_aux_server.sh`.
- Prepared separately for each check with explicit `taskd`, `skeleton`, and `policy_mode`
  overlays, verifying that configuration combinations do not enable one another.
- Auxiliary server logs are copied to
  `simulation_lab/marl_phase7_live/results/aux_server_logs/` after each run.

## 3. Live dedicated-server deployment

The historical runtime server/client JARs were SHA-256
`6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` (both paths). Before live
deployment, `simulation_lab/marl_phase7_live/live_lib.py` backs up the runtime server/client JARs
and `server.properties` with suffix `.bak-pre-phase7-20261231` and records hashes in
`results/live/phase7_live_runtime_backup.json`. Existing worlds remain in place and are not
modified; live validation uses newly named `world_phase7_live_*` level directories.

The live deployment uses the repository `start_server.sh` and repo-local
`launch_client_local.py` exactly as specified in `gameplay_protocol.md` §10. The deployed Phase 7
server JAR and overlay config are recorded in
`results/live/phase7_live_deployed_server_mod.json`; client jar hash is recorded in each live run
JSON. Live runs preserve their logs, telemetry ledgers, screenshots and command transcripts under
`simulation_lab/marl_phase7_live/results/live/`.

## 4. Reproduction commands

```bash
# disposable cohort server (already prepared; reruns need an empty /tmp server path)
bash simulation_lab/marl_phase7_live/prepare_disposable_server.sh true false
# 80-trial fresh-world cohort (explicit --execute required)
python3 simulation_lab/marl_phase7_live/run_taskd_cohort.py --execute
# auxiliary profile checks
python3 simulation_lab/marl_phase7_live/run_skeleton_smoke.py
python3 simulation_lab/marl_phase7_live/run_config_isolation.py
python3 simulation_lab/marl_phase7_live/run_restart_telemetry.py
```

## 5. Evidence locations

- `results/prepare_disposable_server.txt`
- `results/artifact_sha256.txt`
- `results/aux_server_logs/`
- `results/live/phase7_live_runtime_backup.json`
- `results/live/phase7_live_deployed_server_mod.json`
