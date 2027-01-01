# Phase 8 — Environment Setup (updated)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Verified live environment

- Dedicated Fabric server script `analysis/AWE_LIVE_VALIDATION/runtime/server/start_server.sh <log>` with RCON `127.0.0.1:25575`, password `awelive`.
- Repo-local client started via `analysis/AWE_LIVE_VALIDATION/runtime/launch_client_local.py` with `DISPLAY=:0`, `UTD_USERNAME=Dev`, `UTD_SERVER=localhost:25565`.
- Client mods include `baritone-api-fabric-1.10.4.jar`; client startup log confirms `baritone 1.10.4` loaded and Baritone cache under `client_utd/baritone/...`. Baritone commands were accepted via client chat in E7 r5.
- Mod jar `utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` deployed to server/client; pre-Phase 8 backups `*.jar.bak-pre-phase8-20270101` retained.
- Fresh disposable world `world_phase8_live_skeleton_20270101`; original `world_phase7_live_skeleton_20261231` retained.
- Config overlay mechanism: bundled `utd-mod-config.properties` then optional `-Dutd.config=<path>` or cwd `config/utd-mod-config.properties` override, loaded at startup. Because startup-only, each live condition used separate server/client restart with disposable overlay; overlay removed after campaign.

## 2. Player/skeleton setup commands used

- Setup gamerules: `time set midnight`, `doDaylightCycle false`, `doMobSpawning false`, `doWeatherCycle false`, `doFireTick false`, `keepInventory true`, `difficulty easy`, `weather clear`.
- Player: `gamemode survival Dev`, clear effects, resistance/regeneration infinite 255, knockback resistance 1.0, max health 100, instant health infinite 255, teleport to activity area.
- Skeleton spawning: `summon minecraft:skeleton <x> <y> <z> {Tags:["phase8-exp","phase8-exp-A"],PersistenceRequired:1b}` (and B tag), bow equipped via `item replace entity ... weapon.mainhand with minecraft:bow`, `effect give ... slowness infinite 255 true`, `resistance infinite 255 true`, optional `attribute ... limit=1 ... movement_speed base set 0.0`.
- Leftover cleanup: `forceload add -16 -16 32 32`, kill skeletons/armor stands, `forceload remove all`. This removed leftover skeletons from earlier attempts (E7 r5 contains only the two fresh UUIDs).

## 3. Restored runtime state after campaign

- `analysis/AWE_LIVE_VALIDATION/runtime/server/server.properties` restored from `results/artifacts/server.properties.pre-phase8` (diff only timestamp? verified level-name returns to `world_phase7_live_skeleton_20261231`).
- Disposable `analysis/AWE_LIVE_VALIDATION/runtime/server/config/utd-mod-config.properties` removed.
- No live `KnotClient`/`FabricServerLauncher` processes remain.
- Evidence preserved under `simulation_lab/marl_phase8_skeleton_live/results/` and docs under `docs/marl_phase8_skeleton_live/`.
