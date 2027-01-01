# Phase 8 — Experiment Protocol (updated for live campaign)

**Branch:** `defect-correction-baseline`
**HEAD:** `23b5e2e88e19e622fe5faca124e8e732402efdef` (no commits/pushes made; working tree has uncommitted Phase 8 changes)
**Campaign date:** 2027-01-01 (supersedes the 2026-12-31 pre-implementation draft)
**Artifact:** `build/libs/utdmod-1.4.0-road-ecology.jar` SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19` (deployed to both repo-local server and client mods)
**Live evidence root:** `simulation_lab/marl_phase8_skeleton_live/results/`


## 1. Scope and changes from pre-implementation draft

- This campaign permitted UTD implementation modifications for skeleton contribution work; the old draft statement "no UTD implementation modifications" is superseded.
- No direct skeleton→skeleton communication, no shared Java agent message objects, no controller direct writes into published `ChunkTensionData`, no unrecorded artificial action changes, and no reliance on shared player visibility correlation as coordination.
- Required pathway under test: skeleton observation/action → validated contribution → authoritative UTD sink → substrate/ledger update → epoch publication (± propagation) → receiver observation → policy inference + deterministic coordination → execution. Reverse direction tested.
- Preserve 55-D observation contract; distinguish learned policy (`action_probabilities`, `requested_action`) from deterministic coordination layer (`coordination_*`, `effective_action`); coordination defaults OFF and is ablatable.

## 2. Runtime and controlled parameters

- Real repo-local Fabric dedicated server (`analysis/AWE_LIVE_VALIDATION/runtime/server`) and repo-local client (`client_utd`, `launch_client_local.py`, `Dev`).
- Fresh disposable world `world_phase8_live_skeleton_20270101`; existing world `world_phase7_live_skeleton_20261231` preserved; no reset/delete of existing worlds.
- Gamerules/setup: `time set midnight`, `doDaylightCycle false`, `doMobSpawning false`, `doWeatherCycle false`, `doFireTick false`, `keepInventory true`, `difficulty easy`, player survival with resistance/regeneration/100 max health, instant health.
- Config delivered only via disposable `server/config/utd-mod-config.properties` overlay at startup (then removed after runs); bundled defaults keep contribution and coordination OFF (`src/main/resources/utd-mod-config.properties`).
- Skeleton summoning via commands with persistent tags, bows, resistance, slowness 255; optional per-entity `attribute @e[tag=...,limit=1] minecraft:generic.movement_speed base set 0.0` for freezing (must include `limit=1`). Leftover cleanup via forceload + kill before spawning.
- Screenshots via client F2 captured to session folder; RCON commands logged; telemetry JSONL configured per session.

## 3. Experiment designs executed

### E5 same-chunk
- Two skeletons in chunk `0,0` around stationary player.
- Positive condition: contribution + coordination + propagation ON.
- Controls: `E5_coord_off` (coordination OFF, contribution ON); `E5_contribution_off` (contribution OFF, coordination ON).
- Decay condition: kill tagged B skeleton and wait > TTL (configured 80 ticks; sampled at ~3–4s and ~9.5s).

### E6 separate chunks
- A in chunk `0,0` (x≈6.5), B in chunk `1,0` (x≈19.5, z≈0.5; ground probed).
- Positive: propagation ON; observe hop-1 ledger entries both directions and coordination in both chunks.
- Spatial reversal: teleport/swap tagged skeletons across chunks; verify direction follows new positions.
- Decay: kill B after reversal, observe A decay to `BELOW_THRESHOLD` after TTL.
- Negative control: propagation OFF (`marl_skeleton_contribution_propagation_enabled=false`), verify zero cross-chunk entries and zero separated coordination; then merge B into chunk `0,0` and verify same-chunk coordination returns.

### E7 player perturbations A–E
- Real client + Baritone 1.10.4 availability confirmed in client log.
- A stationary at `(8.5,77,8.5)` for ~6s.
- B Baritone approach from `(10.5,77,8.5)` via `#goto 7 8`.
- C Baritone retreat from `(6.5,77,8.5)` via `#goto 10 8`.
- D Baritone lateral strafe from `(8.5,77,8.5)` via `#goto 8 11`.
- E real client jump (`keydown space` 0.12s / `keyup space`) and mouse yaw sweep (`xdotool mousemove_relative`) repeated 6 times.
- Player positions/rotations sampled via RCON `data get entity Dev Pos/Rotation`; timeline saved per phase; telemetry segmented by wall intervals. Terrain drops in B/C/D documented; no claim of flat-ground movement.

## 4. Evidence preservation and reproducibility

- Harness: `simulation_lab/marl_phase8_skeleton_live/results/scripts/live_harness.py` (server/client start, RCON, overlay, screenshots, collection).
- Analysis: `simulation_lab/marl_phase8_skeleton_live/results/scripts/analyze_phase8.py`.
- Sessions: `results/sessions/<session>_*` including overlay, server log, client stdout, telemetry, rcon commands, console output, screenshots, timeline for E7.
- Verification: `./gradlew test --offline` and `./gradlew build --offline -x test` passed; jar SHA-256 `7601450ab65cd73aaef0fa94a56eed661b59098e7de8ab094a1751841a37ee19`; backups of pre-Phase 8 jars preserved.
- Runtime cleanup: restored `server.properties` from pre-Phase 8 backup; removed disposable overlay; no server/client processes left running; fresh Phase 8 world preserved.
- Honest reporting: all failed/discarded attempts retained; E1–E4 old claims are not re-validated here.
