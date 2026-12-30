# Phase 5 Raw Data Schema (Prospective)

**Status:** schema defined prospectively; **no raw trial data were collected** because
Phase 5 was `BLOCKED` before launch.  
**Dedicated results directory:**
`simulation_lab/marl_phase5_live/results/`  
**Raw-data subdirectory:** `simulation_lab/marl_phase5_live/results/raw/`

## 1. Directory layout (for a future unblocked run)

```
simulation_lab/marl_phase5_live/results/
  baseline_working_tree_status.txt
  environment_snapshot.json
  provenance.json
  raw/
    run_manifest.json
    trials/<condition>/<trial_id>/trial.json
    logs/server.log
    logs/client.log
    logs/rcon_commands.jsonl
    screenshots/<trial_id>_<stage>.png
    telemetry/<trial_id>.jsonl
```

For the blocked run executed today, only the audit/provenance files exist and `raw/README.md`
records that no live raw data exist.

## 2. Run-level provenance record

`run_manifest.json` / `provenance.json` must include:

- schema/phase/status/protocol IDs and creation timestamp (UTC);
- repository root, branch, HEAD, `git status --short` snapshot;
- environment: OS/JDK/Python versions, Minecraft version, Fabric Loader version,
  Fabric API and other relevant mod versions, client/server launcher commands;
- deployed server/client JAR paths and SHA-256 hashes (verify server == client == authorized
  build);
- configuration snapshot(s) of `server.properties` and mod properties/config, including
  world name, seed, difficulty, RCON/port, relevant UTD/MARL/mob-contribution settings;
- world identity/seed, fresh-world provenance/backup, region/telemetry baseline state;
- source/model/policy/protocol hashes (Java production/experimental files, frozen Task D
  model manifest and checkpoints, normalization, fixtures);
- condition list, randomization/order schedule, planned trial IDs and seeds;
- deviations/stop conditions/no-action record and raw file inventory with hashes.

## 3. Per-trial record (`trial.json`)

Required fields (all values from actual live observation, no injected/scripted shortcuts):

- `trial_id`, `condition`, `block/order_index`, `seed`/scenario ID, `started_utc`,
  `ended_utc`, server tick start/end, world name/seed, deployed JAR hash, config hash;
- `producer`: entity UUID/type/position, source role/target chunk, action/timing,
  contribution calls/counts/impulses/published epochs;
- `relay`: independent entity UUID/type/position, observation vector (10-D or authorized
  contract), observation epoch/tick, policy/model hash, action, target chunk, contribution
  calls/counts/impulses/timing;
- `receiver`: independent entity UUID/type/position, pre-decision observation vector,
  published epoch/tick, policy/model hash, decision, timing; evidence of decision-level
  independence from producer/relay private state;
- `substrate`: relevant published SELF/W/E activation/memory snapshots at required stages,
  integration/publication epoch identifiers, raw receiver substrate separate from any
  cleared/constant observation control;
- `outcome`: individual and joint/collective reward/success, task done/termination reason,
  measurable world/entity consequents;
- `integrity`: telemetry checks, expected target verification, invalid/blocked actions,
  server exceptions, deviations/anomalies.

## 4. Raw logs/telemetry/screenshots

- Server/client logs preserved verbatim with timestamps and launch/stop markers.
- RCON command transcript with timestamps and responses.
- Per-trial telemetry JSONL with monotonic sequence numbers and schema IDs; no post-hoc
  optional-field omission. Absence of telemetry must be recorded explicitly, not treated as
  zero.
- Screenshots named deterministically `(trial_id, stage, tick)` with capture time.
- File inventory with SHA-256 hashes written after collection; files must not be overwritten
  in place without a new run/trial ID.

## 5. Current blocked-run raw record

No `trials/`, `logs/`, `screenshots/`, or `telemetry/` files were produced. The only raw-area
content is `raw/README.md` stating that zero live trials were executed due to the mapping
gate. Treating any missing live data as an observation or outcome is prohibited.
