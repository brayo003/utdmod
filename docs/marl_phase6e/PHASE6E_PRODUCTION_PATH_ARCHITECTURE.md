# Production path architecture

**Evidence level:** Causally validated — 80-trial Fabric server cohort completed 2026-12-31.

This report maps the Phase 6D Task D source to the production Fabric server pathway exercised
across all 80 trials of the Phase 6E cohort.

---

## Runtime path

1. **Initialization and registration.** `UTDMod.onInitialize()` loads `utd-mod-config.properties`,
   registers entity types through `ModEntities`, and registers `TaskDCommands` and Task D lifecycle
   events via `TaskDLiveRuntime.registerLifecycle()`. No client is started.

2. **Entity construction and role identity.** `/utdtaskd spawn` creates `TaskDProducerEntity`,
   `TaskDRelayEntity`, and `TaskDReceiverEntity` from `ModEntities` with live server-world spawn.
   `/utdtaskd assign <trial> <condition> <seed>` persists experiment ID, trial ID, condition,
   role-specific identity, and assigned position in `TaskDAgentEntity` NBT fields. The UUID
   readiness gate (`pending_spawn_ready`) confirms all three entity UUIDs are live before
   assignment proceeds.

3. **Episode start.** `/utdtaskd start <trial>` checks role/entity identity, condition, assigned
   positions, loaded candidate chunks, config gates, checkpoint presence, and empty objective
   blocks. `TaskDServerCoordinator.start` arms actual stone blocks at the objective targets and
   records `trial_initialized`.

4. **A0 contribution and publication.** The coordinator schedules A0 pulses on END_WORLD_TICK.
   `TaskDProducerEntity.contribute` calls `TaskDSubstrateContributionService` with an operation
   ID. That service writes through the existing `ChunkTensionData.addInstantaneousImpulse`. The
   coordinator integrates candidate chunks using `ChunkTensionData.integrateAllSubstrateStates`
   and records the resulting published epoch and tick.

5. **A1 observation, inference and relay.** After A0 interphase publications,
   `TaskDObservationAdapter.sample` reads the authoritative published Java substrate and constructs
   the 10-feature observation. `TaskDRelayEntity` invokes its bundled frozen `TaskDPolicyModel`.
   The relay action selects its target; the relay entity calls the same production contribution
   service. Each integration creates a new published epoch.

6. **A2 observation and objective action.** After the relay/interphase schedule, A2 independently
   samples a 10-feature observation from the new authoritative published state (epoch > A1's relay
   epoch in all non-delayed conditions), then calls its frozen model through
   `TaskDReceiverController`. The receiver passes the chosen action and only public target
   positions to `TaskDMinecraftObjective.execute`, which checks chunk loading, range, and block
   state, calls `ServerWorld.breakBlock`, and records initial/resulting block IDs and whether the
   world changed.

7. **Outcome and durable records.** `TaskDServerCoordinator` calculates joint outcome from the
   actual objective result and agent action correctness. `TaskDTelemetry` appends
   sequence-numbered JSONL using a file lock and `FileChannel.force(true)`. Each trial produces
   43–51 records including initialization, contributions, publications, observations, decisions,
   objective state, action execution, outcome, and cleanup.

8. **Restart.** `SERVER_STARTED` scans the JSONL ledger and marks unfinished trial IDs
   interrupted with `abort_not_resume`. It does not rebuild the in-memory scheduler. `start`
   rejects any trial ID already present in the ledger. `SERVER_STOPPING` interrupts active
   episodes and flushes telemetry. The `TaskDTelemetry` static `Gson` instance is initialized
   before the singleton scans any existing file (static init order fix applied and regression
   checked).

---

## Cohort evidence

All 80 trials recorded A1 at published epoch 7 and A2 at epoch 13 (or epoch 9 for C_RELAY_DELAYED
where A2 observes before the relay fires). Every trial produced `actual_world_changed=True`.
The TaskDTelemetry static-init crash was reproduced on first restart, diagnosed, fixed by
reordering the `Gson` field declaration, and a regression check added before the full cohort ran.

---

## Evidence classification

| Level | Status |
|-------|--------|
| Implemented | ✓ Full production Task D path, condition hooks, telemetry, restart handling |
| Compiled | ✓ JAR `utdmod-1.4.0-road-ecology.jar` |
| Unit-tested | ✓ `./gradlew build` passed |
| Headless-integrated | ✓ Production Fabric server pathway invoked for all 80 trials |
| Fabric-server-tested | ✓ 80 trials across 10 seeds × 8 conditions |
| Causally validated | ✓ Primary contrast t=6.000, Cohen's d=1.897 |
| Not tested | Client-side protocol steps; live experimental world |

---

## Evidence locations

- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_seed_level_20261231T013928Z.csv`
- `simulation_lab/marl_phase6e/results/phase6e_fabric_cohort_run_20261231T013928Z.txt`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/raw_trials/`
- `simulation_lab/marl_phase6e/results/telemetry_disposable_fabric.jsonl`
