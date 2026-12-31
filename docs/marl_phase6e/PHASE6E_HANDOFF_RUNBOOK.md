# Phase 6E disposable test handoff

The next agent can continue Phase 6E from this checkout. The live campaign was not started, the client was not launched, and the normal Minecraft instance/experimental world were not accessed.

## Current verified state

- Branch `defect-correction-baseline`, HEAD `a1c387582b1a9b2442cc5a59bad9e0d5a9ce6494`.
- `GRADLE_USER_HOME=/tmp/utd-gradle-home ./gradlew build --offline --no-daemon` passed after the Java changes.
- The built artifact SHA-256 is in `simulation_lab/marl_phase6e/results/final_artifact_inventory.sha256`.
- The corrected dedicated server booted from `/tmp/utd-marl-phase6e-server` with the built artifact, Fabric API 0.97.3+1.20.4, Fabric Loader 0.18.1, Minecraft 1.20.4, Java 17.
- The latest disposable preflight server was stopped by the runner. No client has ever been launched. Latest run failed at assignment because world lookup found visible=0 receiver entities; check listeners before continuing.
- Use `simulation_lab/marl_phase6e/results/telemetry_disposable_fabric.jsonl` and `server_logs/` for bounded smoke and restart evidence. These are not cohort results.

## Prepare a disposable config profile

From the repository root:

```bash
GRADLE_USER_HOME=/tmp/utd-gradle-home ./gradlew build --offline --no-daemon
simulation_lab/marl_phase6e/prepare_disposable_server.sh true false
```

Arguments are `TaskD-enabled skeleton-enabled`. Supported examples are `true false`, `false true`, and `true true`. The script refuses to rewrite files while RCON is listening. It only writes `/tmp/utd-marl-phase6e-server`, does not copy/delete world directories, and inserts the test config into a copy of the built JAR.

## Launch and check one disposable trial

The launch command follows `gameplay_protocol.md` §10.1's dedicated Fabric-server method. It uses the isolated test server, not the protocol's existing server directory:

```bash
cd /tmp/utd-marl-phase6e-server
setsid ./start_server.sh logs/phase6e_server.log >/dev/null 2>&1 </dev/null &
```

Wait for `Done (` in the log. RCON is `127.0.0.1:25595`, password `phase6e-disposable-2026`.

```bash
cd /home/lenovo/Git/new_world
python3 simulation_lab/marl_phase6e/run_single_fabric_trial.py \
  --condition B_SHARED --seed 4105 --trial-id phase6e_followup_4105
```

This command does not launch a client. A completed trial can be retired with RCON command `/utdtaskd retire <trialId>`; retirement is allowed only after a durable outcome. Stop the disposable server through RCON `stop` before changing profiles.

## Full disposable cohort

The 80-trial driver is plan-only unless explicitly passed `--execute`. Its fresh-world preflight currently fails at receiver entity assignment even though three spawn UUIDs are logged. Do not start the full cohort until this production lookup/lifecycle defect is fixed and a one-trial run passes. Each execution uses a UTC run ID in each trial ID and output filename; an attempted rerun therefore cannot collide with old trial IDs:

```bash
python3 simulation_lab/marl_phase6e/run_taskd_cohort.py
python3 simulation_lab/marl_phase6e/run_taskd_cohort.py --execute
```

It uses seeds 4101–4110 and all eight corrected conditions. Each trial gets a distinct level name at fixed disposable world seed 6819006. This creates a fresh authoritative substrate baseline per episode and avoids the contamination observed when two trials reused one world. Each world remains under `/tmp/utd-marl-phase6e-server`; each trial JSONL and server log is copied into `simulation_lab/marl_phase6e/results/`. The script verifies the 20 frozen checkpoint hashes against the baseline manifest before and after execution.

Only execute this after a fresh-world preflight passes, reviewing the generated schedule, and confirming RCON is not already active. Failed preflight records are not causal evidence. The run is a disposable software campaign, never live experimental evidence.

After a complete run (use the generated CSV path):

```bash
python3 simulation_lab/marl_phase6e/analyze_cohort.py \
  simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_<run-id>.csv
```

The analysis refuses a missing, partial, duplicate, or incomplete seed-condition matrix.

## Skeleton isolation probe

Stop the disposable server, then prepare the isolated profile:

```bash
simulation_lab/marl_phase6e/prepare_disposable_server.sh false true
```

Start the disposable server and use RCON:

```text
summon minecraft:skeleton 0 64 0
utdmarl status
utdmarl probe 0 0
utdmarl status
```

The historical Stage 5E policy is expected to fail the Minecraft observation/action schema gate and produce HOLD. That is the correct compatibility result; it is not learned combat evidence. Repeat with `true true` to check combined Task D/skeleton config isolation. The source defaults are not to be altered for these checks.

## Current blocker and evidence boundary

The latest runtime diagnostic says `exactly one unassigned TaskDReceiverEntity is required; found 0; visible=0; states=` after `/utdtaskd spawn` records producer, relay, and receiver UUIDs. `TaskDCommands` now reports total visible entities in the failure message. Investigate why the receiver at `[184,99,8]` is not in the server-world entity lookup on the next RCON command, while producer/relay lookup succeeds. Preserve the failed run logs; do not weaken the lifecycle checks or count the attempt as a cohort result.



Do not report Phase 6E-A as passed from the server smoke. Do not report full Phase 6E-B from one seed. Phase 6E-C remains blocked until all Phase 6E-A/B acceptance work, protocol checks and condition coverage are complete. Do not launch the live campaign.
