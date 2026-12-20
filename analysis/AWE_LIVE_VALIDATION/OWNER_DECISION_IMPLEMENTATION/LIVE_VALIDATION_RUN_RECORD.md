# LIVE VALIDATION RUN RECORD — UTD owner-decision artifact

**Date:** 2026-12-17  
**Protocol followed:** `gameplay_protocol.md` (dedicated-server mode §10–§12, GUI §4–§5, shutdown §8)  
**Git baseline:** branch `defect-correction-baseline`, HEAD `316fbffda474d90546cb9016e69de7b84278f557`  
**Commit/push during validation:** none  
**Production code / coefficient / threshold / config changes during live validation:** none

## 1. Artifact and deployment

| Item | Value |
|---|---|
| Tested artifact | `build/libs/utdmod-1.4.0-road-ecology.jar` |
| Tested artifact SHA-256 | `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947` |
| Server deployed JAR SHA-256 | `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947` |
| Client deployed JAR SHA-256 | `f2ac66c2b376a03f414ad7892acedfdc3f1c6961283227b93dfd1cc31e4c0947` |
| Preserved previous deployed artifact SHA-256 | `c62004a8b6cef88f667e19b8907ed036ae1e019b821e53578d45965276cd7605` (kept as `.bak-preserved-c62004a8-20261217`, untouched) |
| Protocol-document recorded hash | `9677fb9de0483cb000351949f9f9ec66ce91a20e1ed2b7fc671ea2e364d37b2f` — **not** used; artifact was not altered to match this obsolete hash |
| Deployment hash evidence | `live_evidence/deployment/jar_sha256_after_deploy.txt`; re-verified after shutdown |

No existing campaign world was touched. A fresh dedicated-server world was created for this run.

## 2. Fresh world and environment

| Item | Value |
|---|---|
| World name | `world_owner_decision_live_20261217` |
| Seed | `20261205` |
| Server directory | `analysis/AWE_LIVE_VALIDATION/runtime/server` |
| Client directory | `analysis/AWE_LIVE_VALIDATION/runtime/client_utd` |
| World snapshot | `live_evidence/world_snapshot/world_owner_decision_live_20261217.tar.gz` |
| Existing campaign/world directories | `world_run1_s3b`, `world_s3b_fresh.pre-run1`, `UTD_CAUSAL_ATTRIBUTION_002` left untouched |

Effective server overrides recorded in `live_evidence/deployment/server_properties_effective.txt`:
`level-name=world_owner_decision_live_20261217`, `level-seed=20261205`, `online-mode=false`, `enable-rcon=true`, `rcon.port=25575`, `rcon.password=awelive`, `server-port=25565`.
Original server properties backed up to `live_evidence/deployment/server.properties.before_owner_decision_live.bak`.

## 3. Launch commands (exact)

Server (from `/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime/server`):

```bash
setsid ./start_server.sh logs/server.log > /dev/null 2>&1 < /dev/null & disown
```

Client (from `/home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/runtime`):

```bash
setsid env DISPLAY=:0 UTD_SERVER=localhost:25565 UTD_USERNAME=Dev \
  python3 launch_client_local.py \
  > /home/lenovo/Git/new_world/analysis/AWE_LIVE_VALIDATION/OWNER_DECISION_IMPLEMENTATION/live_evidence/logs/client_relaunch_2.log 2>&1 < /dev/null & disown
```

The client log path differs from §10.2's historical `S3B_FINAL_GATE_CLEARANCE/logs/client_relaunch.log` so that historical evidence was not overwritten; the launcher and arguments are unchanged. A first client launch (`live_evidence/logs/client_relaunch.log`) failed Baritone execution with `API_INCOMPATIBLE`; see deviations.

## 4. Startup and §12 spawn baseline

- Server reached `Done (50.034s)!` and RCON responded; startup log saved to `live_evidence/logs/server_startup.log`.
- Client connected to `localhost:25565`; server log recorded `Dev joined the game`; later RCON `list` showed `Dev` (`live_evidence/logs/server_join_evidence.txt`, `rcon_list_startup.txt`, `rcon_list_after_join.txt`).
- Spawn recorded: `[-4.5d, 77.0d, -6.5d]`.
- `locate biome minecraft:forest` → 0 blocks away; natural spawn was already an acceptable forest biome. No relocation and no `setworldspawn` change.
- §10.3 / §12.2 setup applied via RCON and re-applied after client relaunch: `time set day`, `gamerule doDaylightCycle false`, Haste V / Resistance II (and Regen I / Saturation I), netherite axe/pickaxe/shovel/sword, cooked beef, torches.
- `doWeatherCycle` remained `true`; no weather/gamerule override other than the protocol's canonical `doDaylightCycle false`; no UTD configuration edit.
- Transcript: `live_evidence/scenarios/setup_and_spawn_baseline.txt`; screenshots `01_join_initial_spawn.png`, `02_setup_and_chat_probe.png`.

## 5. Scenario execution summary

### S3-B (forestry disturbance / restoration-recovery)
- Target baseline chunk `(-1,-1)` at gametime ≈5354: `grass_block=251`, `dirt=5`, `short_grass=17`.
- Harness attempts:
  - `utd-1-mining`: `CANCELLED`, `API_INCOMPATIBLE` (Baritone duplicate standalone jar).
  - `utd-2-mining`: `FAILED`; report `blocks_mined=5` of 100 requested; causal telemetry recorded 102 `TensionEvents.playerBlockBreak` oak-log events during its interval.
  - `utd-3-mining`: `FAILED` (intervention exceeded 3600 ticks); report `blocks_mined=0`, `transport_state=RUNNING`.
- Region identity `1` formed; region progression observed:
  `HEALTHY → EARLY_DISTURBANCE` (tick 18300) `→ DEGRADED` (tick 22160), then recovery `EARLY_RECOVERY → DEVELOPING_RECOVERY → ESTABLISHED_RECOVERY → MATURE_RECOVERY → HEALTHY` (ticks 24088–24156).
- Ground telemetry: degradation branch invoked 78× with 0 mutations; `GROUND_EXPOSURE`/`COARSE_DIRT`/`GRAVEL` absent; `visual_exposed=0`, `visual_thinned=0`; `COVER_PLACEMENT` events present; 2 world-mutated `GROUND_RESTORATION` (`dirt → grass_block`) at ticks 19356 and 19376 in chunk `(-2,-1)`.
- Post census chunk `(-1,-1)` at gt 22863: `grass_block=239`, `dirt=4`, `unknown=13`, covers `short_grass=37`, `fern=9`.
- Post census chunk `(-2,-1)` at gt 23467: `grass_block=245`, `dirt=1`, `unknown=10`, covers `short_grass=37`, `fern=13`.
- `unknown` columns were not coarse dirt/gravel by census probe; spot re-probe found mostly `moss_carpet`, flowers, ferns/leaves/logs (`s3b_unknown_block_probe.txt`; broader reclassification probe has a repeated-response artifact and is non-authoritative for that one multi-match row).
- Evidence: `live_evidence/scenarios/s3b_*`, `live_evidence/telemetry/s3b_telemetry_extract.txt`, harness reports in `live_evidence/logs/utd_harness/`.

### S3-C (mining vs forestry distinguishing surface)
- Chose fresh adjacent forest chunks `(4,-2)` and `(5,-2)`; baseline censuses both `grass_block=251`, `dirt=5`.
- Teleported Dev to `[72.5,70,-23.5]`; forestry arm `utd-4-mining` targeting `minecraft:oak_log x100` timed out `FAILED`, `blocks_mined=0`, player did not move.
- Teleported Dev to `[8.5,69.9375,-7.5]`; because forest had no exposed stone, ran documented-deviation mining arm `utd-5-mining` targeting `minecraft:oak_leaves x100`.
  - Harness report: `FAILED` on timeout, `blocks_mined=151`, verification `verified=true` for target leaf removals.
  - Causal telemetry: 322 `oak_leaves` + 11 `oak_log` + 6 `grass_block` player-break events from tick 43700 onward; `localDisturbance` reached `195.216` in chunk `(0,-1)`.
- Region reached `FRACTURED` (`degradation=4.0000`) and recovery began at tick 50396; final region state at shutdown was `GROWING`, `stage=HEALTHY`, `degradation=0.0000`, `trees=24`, `mined=435`.
- Post census chunk `(0,-1)` at gt 49936: `grass_block=191`, `dirt=29`, `unknown=36`, covers `short_grass=28`, `fern=14`; chunk `(-1,-1)` at gt 50833: `grass_block=234`, `dirt=4`, `unknown=18`, covers `short_grass=38`, `fern=11`. No `coarse_dirt`/`gravel` found.
- Overlap/toggling analysis: full run has 8 positions mutated by both `GROUND_RESTORATION` and `ROAD_WEAR`; 2 within the S3-C interval 43700–51000 (`(10,69,-6)`, `(12,69,-3)`), with sequences such as `ROAD_WEAR grass→dirt`, then `GROUND_RESTORATION dirt→grass`, then `ROAD_WEAR grass→dirt` again within 12–27 ticks.
- Evidence: `live_evidence/scenarios/s3c_*`.

### S3-G (combined actuator interference/safety)
- Chunk `(-1,-2)`; placed two 3×3 `red_wool` structures at y=90 and y=-14 over x=-16..-14, z=-32..-30; verified 9/9 each before and after.
- Injected `utdserver mineat -1 -2 "minecraft:stone" 200` → `mined=200 status=COMPLETED` at gt≈29334.
- Observation window `t0=29346 → t_end=34499` (5000-tick target) with `runtime/s3g_window_live.py`.
- Window result: 18/18 wool intact; 0 mutation records at structure positions; 0 repeated/multi-category positions/toggles inside this 5000-tick window; 376 mutation records at 376 distinct positions: `COVER_PLACEMENT 179`, `ORE_PLACEMENT 172`, `FRONTIER_MARKER 18`, `ROAD_WEAR 6`, `SETTLEMENT_MARKER 1`. Only 4 actuator families fired (resource re-gen, grass wear, ecological vegetation, settlement); mob/village/weather/particle_visual did not. 0 error/exception lines in window.
- Evidence: `live_evidence/scenarios/s3g_*`, screenshot `05_s3g_after_window.png`.

## 6. Shutdown and final state (§8)

- `save-all flush` returned `Saved the game`; server log recorded `ThreadedAnvilChunkStorage: All dimensions are saved` at `05:50:08`.
- Client pause menu → `Disconnect`; server log recorded `Dev lost connection: Disconnected` and `Dev left the game` at `05:51:07`.
- Client returned to the multiplayer server-list screen rather than the title screen; after confirming the player had left and chunks were saved, client JVM PID `339155` was terminated.
- Server stopped via RCON `stop`; server log recorded `Stopping server`, `Saving worlds`, and `All dimensions are saved` at `05:51:50`; server JVM PID `334892` exited.
- Final check: no `FabricServerLauncher` or `KnotClient` processes; deployed JAR hashes still `f2ac66c2…`.
- Causal session metadata: `session.json` → `"interrupted":false`.
- World snapshot retained at `live_evidence/world_snapshot/world_owner_decision_live_20261217.tar.gz`.

## 7. Evidence preservation

- Live server logs: `live_evidence/logs/server_full_live.log`, `server_latest_live.log`.
- Harness reports and records: `live_evidence/logs/utd_harness/utd-{1..5}-mining/`.
- Experiment metadata: `live_evidence/logs/experiment_meta/`.
- Full raw telemetry remains in `analysis/AWE_LIVE_VALIDATION/runtime/server/utd_logs/` and `logs/utd_experiments/2026-12-17T05-04-51/`; relative paths and SHA-256 recorded in `live_evidence/logs/live_telemetry_sha256.txt`.
- Screenshots `01`–`09` under `live_evidence/screenshots/`.
- Scenario command outputs/censuses/monitors under `live_evidence/scenarios/`.
