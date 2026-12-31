# Phase 7 — Objective Execution Report

**Date:** 2026-12-31
**Evidence:** `src/main/java/com/utdmod/world/taskd/TaskDMinecraftObjective.java`,
`src/main/java/com/utdmod/marl/taskd/TaskDServerCoordinator.java`,
`src/main/java/com/utdmod/entity/TaskDReceiverEntity.java`,
`simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`,
`results/phase7_restart_telemetry.json`, `results/raw_trials/`,
`results/phase7_cohort_audit.json/.txt`, and `results/live/`.

## 1. Objective contract

Each Task D episode has two real Minecraft objective blocks at the receiver site:

- `target_0` = receiver position plus `(0, 0, -1)`
- `target_1` = receiver position plus `(0, 0, 1)`

At `/utdtaskd start`, the coordinator requires both target blocks to be loaded and air
at the assigned receiver site, then arms both with real `minecraft:stone` blocks. It
records the baseline/armed block identities in `objective_state` and
`trial_initialized` telemetry. If arming fails, the coordinator cleans the blocks and
refuses to start the episode.

The receiver's frozen DECIDER policy selects one of three actions:

- action `0` (`NOOP`): no block is broken (`requested=true`, `executed=false`,
  `world_changed=false`)
- action `1` (`CHOOSE_0`): target 0 is selected for breaking
- action `2` (`CHOOSE_1`): target 1 is selected for breaking

`TaskDMinecraftObjective.targetIndexForAction` maps actions to targets. The objective
method receives no hidden-bit or correct-answer parameter; the hidden answer lives only
in the coordinator and is used after objective execution to score whether the chosen
target matched.

## 2. Execution path and independent measurement

`TaskDReceiverEntity.executeChoice` verifies the decision belongs to that receiver
UUID and role, claims the per-trial operation `trialId + ":A2:objective"` exactly once,
then calls `TaskDMinecraftObjective.execute`.

`TaskDMinecraftObjective.execute` performs these checks before any world mutation:

1. valid world, receiver, and both target positions;
2. valid action mapping (`0` -> NOOP; `1`/`2` -> corresponding target);
3. selected target chunk is loaded (`TARGET_CHUNK_UNLOADED`);
4. receiver is within squared distance `<= 36.0` of target center
   (`TARGET_OUT_OF_REACH`);
5. pre-state is not air (`TARGET_ALREADY_EMPTY`);
6. actual mutation via `world.breakBlock(target, true, receiver)`;
7. read back the resulting block state and compare identities.

The returned result records `requested`, `executed`, `changedWorld`, action, target
coordinates, before/after block IDs and a reason (`BLOCK_REMOVED` on success, otherwise
an explicit failure code). `action_executed` and `objective_state` telemetry are written
with `world_changed`, `objective_completed`, `initial_block`, `resulting_block` and
`reason`.

The coordinator computes outcome fields from independent evidence:

- `actual_objective_completed = worldAction.executed()`
- `actual_world_changed = worldAction.changedWorld()`
- action correctness from comparing the effective action's selected target with the
  hidden bit; `a2_success` requires both correctness and actual execution/world change;
- `joint_success = a1_success && a2_success`;
- `collective_reward` from the A1/A2 rewards, documented as `2.5` for a joint success
  in the observed `B_SHARED` seed 4105 trials.

`action_executed` is emitted only when an action was requested (including NOOP), and the
cohort validator requires exactly one `action_executed` per trial whose objective/world
flags match the durable outcome. Cleanup after outcome removes only Task D's own
remaining stone marker blocks (`TaskDMinecraftObjective.cleanup`); it does not modify
other world blocks.

## 3. Observed execution evidence

### Auxiliary configuration-isolation trials

In `results/phase7_config_isolation_matrix.json`, the `taskd_only` and `both` profiles
ran complete real Task D trials (seed 4105, `B_SHARED`):

- `a1_action=2`, `a2_action=2`;
- `actual_objective_completed=true`;
- `actual_world_changed=true`;
- `joint_success=true`;
- `collective_reward=2.5`;
- ledger contained `objective_state`, `action_executed`, `outcome` and `trial_cleanup`.

In the `taskd_only` profile the recorded executed event shows the target block changing
from `minecraft:stone` to `minecraft:air` with reason `BLOCK_REMOVED`. In the disabled
profiles (`none`, `skeleton_only`), `start` was refused before any objective block was
armed.

### Restart and hard-kill trials

In `results/phase7_restart_telemetry.json`, trials A, B and D each executed a real
objective with one outcome and `actual_objective_completed=true`,
`actual_world_changed=true`, reward `2.5`. Trial C was hard-killed after
`trial_initialized` and before outcome; its startup recovery produced a
`trial_interrupted` record and zero outcomes, with no fabricated objective success.

### Headless cohort

Every fresh-world cohort trial executes the production coordinator's objective step.
The cohort runner verifies each trial has exactly one `action_executed` event, that its
`objective_completed`/`world_changed` flags match the durable outcome, and that the
event chain has unique sequence numbers. The independent audit re-checks these raw files
across the full cohort; exact counts are in
`PHASE7_HEADLESS_INTEGRATION_REPORT.md` and `PHASE7_SEED_LEVEL_RESULTS.md`. The raw
per-trial files under `results/raw_trials/` retain the full before/after objective records.

### Live Task D runs

Live runs execute the same coordinator on the dedicated server world with the real
client joined. The live run JSON and event slice record `objective_state`,
`action_executed`, `outcome`, `inspect` and `export` replies, and screenshots taken
before/after the trial; those results are summarized in
`PHASE7_GAMEPLAY_PROTOCOL_REPORT.md` and `PHASE7_LIVE_READINESS_REPORT.md`.

## 4. Caveats and limitations

- The objective is an actual `ServerWorld.breakBlock` on armed stone blocks, not a
  simulated reward-only event. The before/after block identity is read back from the
  world after mutation and stored independently in telemetry.
- A NOOP action is a requested, valid action that intentionally produces no world
  change; therefore not every trial is expected to have
  `actual_world_changed=true`. The cohort audit distinguishes this from an execution
  failure by matching outcome fields to the logged `action_executed` result and reason.
- Live validation used a reduced paired subset of conditions rather than the full
  10-seed × 8-condition live cohort; live claims are limited to the conditions actually
  run (see `PHASE7_DECISION_REPORT.md`).
- No Task D datafixer exists for cross-version world migration; same-version objective
  execution and persistence were tested.

## 5. Evidence locations

- `src/main/java/com/utdmod/world/taskd/TaskDMinecraftObjective.java`
- `src/main/java/com/utdmod/marl/taskd/TaskDServerCoordinator.java`
- `src/main/java/com/utdmod/entity/TaskDReceiverEntity.java`
- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/phase7_cohort_audit.json`
- `simulation_lab/marl_phase7_live/results/live/`
