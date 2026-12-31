# Phase 7 — Entity Runtime Report

**Date:** 2026-12-31
**Evidence:** source files listed below; `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`,
`results/phase7_restart_telemetry.json`, `results/phase7_restart_telemetry.jsonl`,
`results/raw_trials/`, `results/server_logs/`, and live run records under `results/live/`.

## 1. Registered Task D entities

Task D uses three real registered Minecraft `Entity` types:

- `TaskDProducerEntity` (`TaskDRole.PRODUCER`)
- `TaskDRelayEntity` (`TaskDRole.RELAY`)
- `TaskDReceiverEntity` (`TaskDRole.DECIDER`)

All three extend `TaskDAgentEntity` in
`src/main/java/com/utdmod/entity/TaskDAgentEntity.java`. They are not invisible marker
data holders: `/utdtaskd spawn` creates real world entities at the contract sites
(`(8, 63, 8)`, `(9, 63, 8)`, `(184, 99, 8)` in the tested disposable worlds) and
`TaskDAgentRenderer` renders each entity using its role name only. The client log also
confirmed registration of the Task D entity renderers
(`taskd_producer`, `taskd_relay`, `taskd_receiver`).

## 2. Authoritative identity and readiness

- Each entity stores its own identity and assignment in custom NBT:
  `TaskDRole`, `TaskDExperimentId`, `TaskDTrialId`, `TaskDConditionId`,
  `TaskDModelIdentity`, `TaskDAssignedX/Y/Z`, and `TaskDCompletedOperations`.
- On NBT load, `TaskDAgentEntity` checks that the persisted `TaskDRole` matches the Java
  entity type (`persistedRoleValid`). A mismatched role refuses further assignment or
  operation claims rather than silently reusing the entity.
- `/utdtaskd ready` resolves all three live UUIDs to typed world entities. The cohort
  runner and auxiliary scripts never assign by elapsed time alone; they poll until
  `ready=true entities=3/3 uuid_lookup=true` (or fail).
- `TaskDAgentEntity.claimOperation(operationId)` records each completed operation before
  its side effect. Producer and relay contributions and receiver objective execution are
  therefore not replayed if the entity is reloaded with the same trial ID. Reusing a
  durable trial ID is refused independently by Task D telemetry.

## 3. Entity lifecycle

- `TaskDProducerEntity.contribute` and `TaskDRelayEntity.contribute` check that the
  entity is server-side, claim the operation, call the shared authoritative
  `TaskDSubstrateContributionService`, and emit contribution telemetry. The producer and
  relay do not own private substrate state.
- `TaskDRelayEntity.infer` and `TaskDReceiverEntity.infer` load the frozen role-specific
  policy model (`TaskDPolicyModel.loadBundled(policySeed, role)`) and run through their
  own `TaskDReceiverController`. The receiver records its model identity on the entity.
- `TaskDReceiverEntity.executeChoice` verifies that the decision belongs to that receiver
  UUID and role, claims the trial-scoped objective operation, and calls
  `TaskDMinecraftObjective.execute`. A second execution attempt returns
  `objective action already executed`.
- `TaskDLiveRuntime` wires entity unload to `TaskDServerCoordinator.entityUnloaded`,
  which cancels an active episode with `taskd_entity_unloaded:<uuid>` instead of
  continuing with a missing agent. World unload and server stopping stop active episodes.
- Entities remain in the world after trial outcome/cleanup until explicitly retired;
  `trial_cleanup` removes only Task D's temporary stone objective blocks, not the agents.
  This is visible in the restart test, where `inspect A` recovered all three entities after
  a server restart.

## 4. Runtime evidence

### Auxiliary restart test

From `results/phase7_restart_telemetry.json` (same-version server restart, Task D enabled):

- After graceful restart, `inspect A` reported all three entities with their persisted
  roles, model identities and completed operation counts (`PRODUCER operations=5`,
  `RELAY operations=4`, `DECIDER operations=1`).
- Reusing completed trial A was refused with
  `trial id already appears in durable telemetry and cannot be reused`.
- After hard-killing the JVM during trial C, the surviving server world recovered the
  entities and ledger cleanly on boot 3; C was marked `trial_interrupted` and produced no
  outcome. A new trial D then ran and completed normally.

### Configuration isolation

From `results/phase7_config_isolation_matrix.json`:

- In `none` and `skeleton_only`, `/utdtaskd spawn`, `ready` and `assign` still created
  and assigned the three entities because Task D's dual gate is enforced at `start`, not
  at entity spawn/assign. `/utdtaskd start` was refused, so no episode ran. This is an
  observed command-surface caveat, not an activation bypass.
- In `taskd_only` and `both`, the entities were ready and a complete trial executed with
  actual objective block change.

### Headless cohort

Every complete trial in the 80-trial fresh-world cohort passed the production readiness
gate (`ready=true entities=3/3 uuid_lookup=true`) and emitted a `trial_initialized`
record identifying three distinct live UUIDs, followed by the expected producer, relay
and receiver events. The independent audit results are reported in
`PHASE7_HEADLESS_INTEGRATION_REPORT.md` and `PHASE7_SEED_LEVEL_RESULTS.md`.

### Live runs

Live Task D validation joins a real repo-local Minecraft client to a dedicated server,
spawns the same three entities on the live server world, and records `/utdtaskd`
status, readiness, spawn, assignment, start, inspect, export, entity telemetry and
screenshots under `results/live/`. Live outcomes are summarized in
`PHASE7_GAMEPLAY_PROTOCOL_REPORT.md` and `PHASE7_LIVE_READINESS_REPORT.md`.

## 5. Limitations and caveats

- **No Task D datafixer:** the custom Task D NBT fields have no registered datafixer.
  Same-version persistence and restart behavior were tested; cross-version save
  migration is not implemented or claimed.
- **Spawn/assign not config-gated:** enabling checks occur at `start`. Operators should
  not treat the presence of Task D entities or assignments as evidence that an episode
  ran.
- **Skeleton controller entities:** Arm B uses ordinary vanilla `minecraft:skeleton`
  entities, not custom registered types. Its state is keyed by entity UUID in
  `MarlSkeletonController` and its telemetry is in-memory; see
  `PHASE7_SKELETON_INTEGRATION_REPORT.md`.

## 6. Evidence locations

- `src/main/java/com/utdmod/entity/TaskDAgentEntity.java`
- `src/main/java/com/utdmod/entity/TaskDProducerEntity.java`
- `src/main/java/com/utdmod/entity/TaskDRelayEntity.java`
- `src/main/java/com/utdmod/entity/TaskDReceiverEntity.java`
- `src/main/java/com/utdmod/marl/taskd/TaskDLiveRuntime.java`
- `simulation_lab/marl_phase7_live/results/phase7_config_isolation_matrix.json`
- `simulation_lab/marl_phase7_live/results/phase7_restart_telemetry.json`
- `simulation_lab/marl_phase7_live/results/raw_trials/`
- `simulation_lab/marl_phase7_live/results/live/`
