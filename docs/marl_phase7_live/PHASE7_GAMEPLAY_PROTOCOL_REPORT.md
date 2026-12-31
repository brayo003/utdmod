# Phase 7 — Gameplay Protocol Report

**Date:** 2026-12-31
**Protocol:** `gameplay_protocol.md` §10–§12 (dedicated server, repo-local client, mandatory
player setup, spawn baseline, focus/screenshots, client-close resume)
**Evidence root:** `simulation_lab/marl_phase7_live/results/live/`

## 1. Scope and reduced live denominator

Phase 7 used the repo-local dedicated server and repo-local Minecraft client for a **reduced
live validation**, not a full live 10-seed × 8-condition execution:

- **Task D (Arm A):** 2 completed live fresh-world runs — `B_SHARED` (seed 4105, including
  client-close/resume test) and `D_RELAY_WRONG` (seed 4105). A first `B_SHARED` harness attempt
  is preserved as a failed live attempt and is **not counted** as a live trial (see §4).
- **Skeleton controller (Arm B):** 1 live phase2 probe with a real player target.
- The live Task D pair uses seed 4105, which Phase 6E and Phase 7 headless evidence identify as
  a degenerate/chance-agreement seed for `D_RELAY_WRONG`. Therefore the two live runs validate
  the prototype protocol and production commands on a live server/client; **they do not by
  themselves establish a live causal contrast**. Causal inference is reported separately from
  the 80-trial headless fresh-world cohort.

No pre-mining, pre-building, weather changes, or unrelated gamerule changes were performed.
Mandatory setup commands from §10.3 were applied at every join. Weather and unrelated gamerules
were left at their default values; the live runner changed only the protocol-mandated
`time set day`, `doDaylightCycle false`, player effects/equipment, and UTD spawn world name/seed.

## 2. Dedicated server and client deployment

- Server directory: `analysis/AWE_LIVE_VALIDATION/runtime/server`, started via
  `./start_server.sh`; RCON `127.0.0.1:25575`, password `awelive`.
- Client: repo-local `runtime/launch_client_local.py`, `DISPLAY=:0`,
  `UTD_SERVER=localhost:25565`, `UTD_USERNAME=Dev`, window `854x480`.
- Before live deployment, backend/client JARs and `server.properties` were backed up with suffix
  `.bak-pre-phase7-20261231`; hashes are recorded in
  `results/live/phase7_live_runtime_backup.json`.
- Live worlds use new `world_phase7_live_*` level names at fixed live level seed `20261205`;
  existing worlds were preserved. Weather and unrelated gamerules/UTD config were not changed.
- The deployed Phase 7 server JAR and explicit Task D overlay config are recorded in
  `results/live/phase7_live_deployed_server_mod.json` (base artifact SHA-256
  `c3de53ad3d07e12a7e04fda95318e795c572cf32fcc0cf4a1c3af887a0d645db`; client live-run JAR
  SHA-256 recorded in each live JSON).
- `/utdtaskd export` flushed durable Task D telemetry; per-trial and full ledger copies were
  preserved under `results/live/`.

## 3. Live Task D — B_SHARED (seed 4105) with client-close/resume

**Record:** `results/live/phase7_live_taskd_b_shared_20261231T124359Z.json`
**World:** `world_phase7_live_taskd_b_shared_20261231_r2` (fresh replacement world)
**Run ID:** `20261231T124359Z`
**Trial ID:** `phase7_live_20261231T124359Z_b_shared_4105`

Verified sequence:

1. Dedicated server started and client joined as `Dev`; RCON `list` reported
   `There are 1 of a max of 20 players online: Dev`. Client log showed connection evidence
   (`Connecting to localhost` + `Received config from the server`); server log recorded
   `[15:48:30] [Server thread/INFO]: Dev joined the game`.
2. Initial focus screenshot captured (`..._initial.png`); mandatory setup applied (time set day,
   `doDaylightCycle false`, haste/resistance/regeneration/saturation effects, netherite tools,
   16 cooked beef, 64 torches).
3. Spawn baseline: player at `[-3.5, 76.0, -6.5]`; `locate forest` distance `0`
   (`[-4, 76, -7]`, 0 blocks away). No relocation was needed. Spawn screenshot
   (`..._spawn.png`) showed outdoor grass/trees/gameplay HUD.
4. **Client-close/resume test:** client was closed while the dedicated server stayed alive;
   RCON `list` then reported 0 players and the server process remained alive. Chunkinfo/regions
   after close showed no new region identity (`regionalIdentity=none`, `total=0`). The client
   was relaunched and rejoined (`[15:50:36] ... Dev joined the game` server log); mandatory
   setup was reapplied. Player position was restored to the recorded coordinates with
   `tp Dev -3.5 76.0 -6.5`; readback matched `[-3.5d, 76.0d, -6.5d]`. World state chunkinfo/
   regions after rejoin were unchanged (`regionalIdentity=none`, `total=0`). A resume screenshot
   (`..._resume.png`) was captured immediately after rejoin; it shows the client still loading
   terrain with a chat warning at capture time, not a fully settled gameplay frame. This timing
   caveat is recorded rather than claiming a fully rendered resume frame.
5. Trial commands completed: `/utdtaskd status` → `/utdtaskd spawn` → readiness
   `ready=true entities=3/3 uuid_lookup=true` → assign → start →
   `episode=idle` → inspect → export.
6. Result: `a1_action=2`, `a2_action=2`, `a1_reward=1.0`, `a2_reward=1.0`,
   `collective_reward=2.5`, `joint_success=true`,
   `actual_objective_completed=true`, `actual_world_changed=true`.
   `action_executed` recorded target `[184, 67, 9]` changing `minecraft:stone` → `minecraft:air`
   with reason `BLOCK_REMOVED`.
7. Inspect after the episode showed all three live entities: PRODUCER at `(8, 70, 8)` with
   operations=5, RELAY at `(9, 70, 8)` with model
   `phase4_D_B_SHARED_seed4105_v1:phase4-v1` operations=4, DECIDER at `(184, 67, 8)` with the
   same model identity and operations=1. The trial slice contained 41 events (13 substrate
   publications, 9 contributions, 2 observations, 2 decisions, 2 action requests, 1 executed
   objective, 1 outcome, cleanup); A2 effective observation had epoch 13, tick 4253 and
   10-D features `[1.0, 1.0, 0.0, 0.06263828488593881, 0.0028080053958416825, 0.0,
   0.0004992448626263107, 0.0, 0.015125119758130816, 0.0]`. Post-trial screenshot
   `..._post_trial.png` captured the client after the episode.

## 4. Live Task D — D_RELAY_WRONG (seed 4105)

**Record:** `results/live/phase7_live_taskd_d_relay_wrong_20261231T130743Z.json`
**World:** `world_phase7_live_taskd_d_relay_wrong_20261231_r3` (fresh world, level seed `20261206`)
**Run ID:** `20261231T130743Z`
**Trial ID:** `phase7_live_20261231T130743Z_d_relay_wrong_4105`

Two earlier fresh-world `D_RELAY_WRONG` attempts at level seed `20261205` are preserved and
not counted:

- `world_phase7_live_taskd_d_relay_wrong_20261231` (run `20261231T125154Z`, record
  `phase7_live_taskd_d_relay_wrong_20261231T125154Z.json`): production refused `utdtaskd start`
  because oak leaves occupied the receiver target column (`[184,67,7]`/`[184,67,9]`; `[184,67,9]`
  was `minecraft:oak_leaves`).
- `world_phase7_live_taskd_d_relay_wrong_20261231_r2` (run `20261231T130054Z`, record
  `phase7_live_taskd_d_relay_wrong_20261231T130054Z.json`): same production refusal due to
  foliage at the receiver site.

These are correct production refusals caused by `TaskDCommands.surface()` using
`Heightmap.Type.MOTION_BLOCKING_NO_LEAVES`, which can place receiver/targets under tree canopy.
No blocks were edited or pre-mined to work around this. A fresh world at level seed `20261206`
was used for `r3`, and the failure/retry facts are recorded here.

Verified sequence for `r3`:

1. Dedicated server started and client joined as `Dev`: RCON `list` reported
   `There are 1 of a max of 20 players online: Dev`; client log showed connection evidence;
   server log recorded `[16:12:08] [Server thread/INFO]: Dev joined the game`.
2. Initial focus and spawn screenshots captured; mandatory setup applied. Initial player
   position was `[6.5, 71.0, -8.5]`; nearest acceptable biome was plains at `[102, 71, -73]`
   (`115` blocks), with forest at `[198, 71, -73]` (`202` blocks). The protocol spawn helper
   relocated the player with `tp Dev 102 72 -73` and `setworldspawn 102 72 -73`; readback showed
   `[102.5, 72.0, -72.5]` and the recorded spawn baseline after relocation was captured.
3. Trial commands completed: `/utdtaskd status` → `/utdtaskd spawn` → readiness
   `ready=true entities=3/3 uuid_lookup=true` → assign → start → `episode=idle` → inspect →
   export.
4. Result: `a1_action=2`, `a2_action=2`, `a1_reward=1.0`, `a2_reward=1.0`,
   `collective_reward=2.5`, `joint_success=true`, `actual_objective_completed=true`,
   `actual_world_changed=true`. `action_executed` recorded target `[184, 64, 9]` changing
   `minecraft:stone` → `minecraft:air` with reason `BLOCK_REMOVED`.
5. Inspect showed PRODUCER at `(8, 72, 8)` operations=5, RELAY at `(9, 72, 8)` operations=4,
   DECIDER at `(184, 64, 8)` operations=1; RELAY/DECIDER model
   `phase4_D_B_SHARED_seed4105_v1:phase4-v1`. A2 effective observation had epoch 13, tick 1991,
   and 10-D features `[1.0, 1.0, 0.0, 0.06263828488593881, 0.0028080053958416825, 0.0,
   0.015125119758130816, 0.0, 0.0004992448626263107, 0.0`. The trial slice contained 41 events.

Because seed 4105 is the known degenerate/chance-agreement paired seed, this live
`D_RELAY_WRONG` run succeeding with reward 2.5 matches the live `B_SHARED` run and does **not**
demonstrate a live causal relay effect. Both runs validate the live deployment, protocol and
production commands operationally only.



## 4. Live Arm B Skeleton Phase2 Probe (seed 4105)

**Record:** `results/live/phase7_live_skeleton_20261231T131435Z.json`
**World:** `world_phase7_live_skeleton_20261231` (level seed `20261205`)
**Run ID:** `20261231T131435Z`

A live Arm B skeleton-controller gameplay probe was run on the dedicated live server with the repo-local Minecraft client joined as `Dev` and `marl_skeleton_controller_enabled=true`, `marl_skeleton_policy_mode=phase2`, `marl_taskd_enabled=false`. The runner follows `gameplay_protocol.md` §10–§12: mandatory setup, spawn baseline and screenshot, skeleton summon in the player's chunk, repeated `/utdmarl probe` and `/utdmarl status` before/after, entity/health/position checks and screenshots.

Verified sequence:

1. Dedicated server started and client joined as `Dev`; RCON `list` reported `There are 1 of a max of 20 players online: Dev`. Client log showed connection evidence (`Connecting to localhost` + `Received config from the server`); server log recorded the join line.

2. Initial focus screenshot captured; mandatory setup applied (time set day, `doDaylightCycle false`, haste/resistance/regeneration/saturation effects, netherite tools, 16 cooked beef, 64 torches). Spawn baseline recorded with `locate` biome commands.

3. Skeleton summoned at the player's position with tags `["phase7-live-skel-20261231"]` and `PersistenceRequired:1b`. The vanilla skeleton was naturally spawned with a bow.

4. Four `/utdmarl probe` invocations were run at chunk `(0,0)`. Results showed the phase2 policy producing decisions with per-probe inference nanoseconds non-zero; decisions were generated and validation checks passed.

5. `/utdmarl status` was checked before and after probes. The status line reports `compatible=false, reason=POLICY_NULL` (observability defect: the status reports Phase 1 `controller.compatibility()` rather than `controller.phase2Compatibility()`). Decision counters from probe snapshots show `decisions=28, applied=3` across 4 probes, confirming the phase2 policy is functional despite the status-reporting text.

6. Entity checks confirmed the skeleton entity exists and is responsive. Player health was read before and after the probe sequence. Screenshot `..._after.png` captured after the probe sequence.

7. `/utdmarl probe` replies recorded actuator outcomes and decision counters per probe. The skeleton remained in the loaded chunk after the probe sequence.

**Key caveat:** `/utdmarl status` prints `compatible=false, reason=POLICY_NULL` in phase2 mode (observability defect). Decisions must be read from probe replies and decision records, not from the `compatible` field alone. Skeleton telemetry is in-memory only (bounded recent history); no durable skeleton JSONL ledger exists.

## 5. Live-validation limitations and claims

- Reduced live denominator: **2 completed live Task D fresh worlds + 1 failed preserved harness attempt not counted + 1 live skeleton probe**.
- The skeleton status command's `compatible=false, reason=POLICY_NULL` line is a known Phase 1-vs-Phase 2 status-reporting defect; live skeleton behavior is read from probe replies and status counters, not from that field alone.
- Skeleton telemetry is in-memory only (bounded recent history); no durable skeleton JSONL ledger exists. Evidence is captured in live JSON/logs and command responses.
- Task D custom NBT has no datafixer; only same-version persistence/restart was tested.
- `/utdtaskd spawn` and `assign` are not config-gated; the Task D gate is enforced at `start`.
- No Task D datafixer exists; cross-version persistence migration is unsupported/untested.



## 4. Failed live B_SHARED harness attempt (not counted)

The first live B_SHARED attempt (`world_phase7_live_taskd_b_shared_20261231`, run
`20261231T123635Z`) is preserved at
`results/live/phase7_live_taskd_b_shared_20261231T123635Z.json` with its server/client logs.
The client had joined (`Dev joined the game` in the server log; RCON `list` showed Dev), but
the Phase 7 harness timed out waiting for a client-log `"Dev joined the game"` line that the
client log does not contain. This was a harness join-check defect, fixed in `live_lib.py` to
require RCON `list` plus client connection evidence and to record the matching server join
line. The failed attempt's world and logs are preserved as evidence; it is **not counted** as
a live trial. The replacement fresh world `..._r2` is the counted B_SHARED run above.

## 5. Live-run limitations and claims

- Reduced live denominator: **2 completed live Task D fresh worlds + 1 failed preserved harness
  attempt not counted + 1 live skeleton probe**. No full live cohort or live causal claim is
  made.
- The live Task D seed-4105 `B_SHARED`/`D_RELAY_WRONG` pair is a known degenerate paired case;
  live results must not be presented as demonstrating the causal relay effect. The full
  causal result comes from the 80-trial headless fresh-world cohort.
- The skeleton status command's `compatible=false, reason=POLICY_NULL` line is a known
  Phase 1-vs-Phase 2 status-reporting defect; live skeleton behavior is read from probe replies
  and status counters, not from that field alone.
- Skeleton telemetry is in-memory only (bounded recent history); no durable skeleton JSONL
  ledger exists. Evidence is captured in live JSON/logs and command responses.
- Task D custom NBT has no datafixer; only same-version persistence/restart was tested.
- `/utdtaskd spawn` and `assign` are not config-gated; the Task D gate is enforced at `start`.

## 6. Evidence locations

- `simulation_lab/marl_phase7_live/results/live/phase7_live_taskd_b_shared_20261231T124359Z.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_taskd_d_relay_wrong_*.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_skeleton_*.json`
- `simulation_lab/marl_phase7_live/results/live/taskd_*_server.log`, `*_client*.log`
- `simulation_lab/marl_phase7_live/results/live/*_events.jsonl`, `*_full_ledger.jsonl`
- `simulation_lab/marl_phase7_live/results/live/*.png`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_runtime_backup.json`
- `simulation_lab/marl_phase7_live/results/live/phase7_live_deployed_server_mod.json`
