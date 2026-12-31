# Production path architecture

This report maps the Phase 6D Task D source to the actual disposable Fabric smoke. The production path was exercised for one seed 4105 B_SHARED episode. It is not a Phase 6E-A cohort result.

## Runtime path

1. **Initialization and registration.** `UTDMod.onInitialize()` loads the existing `utd-mod-config.properties` resource, registers the typed entity types through `ModEntities`, and registers `TaskDCommands` plus the Task D lifecycle. `UTDModClient` registers renderers on the client side; no client was started in this exercise.
2. **Entity construction and role identity.** `/utdtaskd spawn` creates `TaskDProducerEntity`, `TaskDRelayEntity`, and `TaskDReceiverEntity` from `ModEntities` and calls server-world spawn. `/utdtaskd assign <trial> <condition> <seed>` persists experiment ID, trial ID, condition, role-specific identity and assigned position in the `TaskDAgentEntity` NBT fields. It loads the frozen role checkpoints before assignment.
3. **Single-trial scheduling.** `/utdtaskd start <trial>` checks role/entity identity, condition, assigned positions, loaded candidate chunks, config gates, checkpoint presence and empty objective blocks. `TaskDServerCoordinator.start` arms the actual objective blocks and records `trial_initialized`. The coordinator is held per `ServerWorld`; `TaskDLiveRuntime.registerLifecycle()` registers one END_WORLD_TICK callback guarded by an `AtomicBoolean`.
4. **A0 contribution and publication.** The coordinator schedules A0 pulses on server ticks. `TaskDProducerEntity.contribute` calls `TaskDSubstrateContributionService` with an operation ID. That service writes through the existing `ChunkTensionData.addInstantaneousImpulse`. The coordinator integrates the actual candidate chunks using `ChunkTensionData.integrateAllSubstrateStates` and records the resulting published epoch/tick.
5. **A1 observation, inference and relay.** After the A0 interphase publications, `TaskDObservationAdapter.sample` reads the authoritative published Java substrate and forms the ten feature observation. `TaskDRelayEntity` invokes its bundled frozen `TaskDPolicyModel` through the relay controller. The effective relay action selects its target; the actual relay entity calls the same production contribution service. Each integration creates another published epoch.
6. **A2 observation and objective action.** After the relay/interphase schedule, A2 independently samples a new ten feature observation from the authoritative published state, then calls its frozen model through `TaskDReceiverController`. The receiver passes the chosen action and only public target positions to `TaskDMinecraftObjective.execute`; the objective has no hidden-bit argument. It checks chunk loading, range and block state, calls `ServerWorld.breakBlock`, and records initial/resulting block IDs and whether the world changed.
7. **Outcome and durable records.** `TaskDServerCoordinator` calculates joint outcome from the actual objective result and agent action correctness. `TaskDTelemetry` appends sequence-numbered JSONL using a file lock and `FileChannel.force(true)`. Events include initialization, contributions, publications, observations, decisions, requests, objective state, action execution, outcome and cleanup.
8. **Restart.** `SERVER_STARTED` scans the JSONL ledger and marks unfinished trial IDs interrupted with `abort_not_resume`. It does not rebuild the in-memory scheduler. Start rejects any trial ID already initialized in the ledger. `SERVER_STOPPING` interrupts active episodes and flushes telemetry.

## Observed evidence

The disposable seed 4105 B_SHARED trial recorded A1 at epoch 7 and A2 at epoch 13, both with ten features. A1 and A2 selected action 2; the objective record reported an actual world change. A separate forced-interruption probe produced one durable interruption and no outcome; retrying the ID was rejected after respawn/reassignment.

The same-world second smoke inherited substrate state from the first trial. That finding is why the prepared cohort driver assigns a fresh `level-name` and identical disposable level seed to every episode. No repeated-world result is treated as independent.

## Evidence levels

Implemented: production code and disposable harness. Compiled: full Gradle build passed. Unit-tested: 1,782 tests passed. Headless-integrated: no separate Phase 6E-A cohort. Fabric-server-tested: one end-to-end smoke plus restart probe. Causally validated: no. Not tested: all eight runtime conditions, all ten seeds, comprehensive lifecycle edge cases and full live readiness.

## Evidence locations

- `simulation_lab/marl_phase6e/results/telemetry_disposable_fabric.jsonl`
- `simulation_lab/marl_phase6e/results/server_logs/`
- `simulation_lab/marl_phase6e/results/runtime_check_transcript.txt`

## Evidence classification

- **Implemented:** Phase 6D production Task D path, condition hooks, telemetry/restart handling, disposable harness, and skeleton audit hooks. The spawn short-circuit fix and detailed entity lookup diagnostic are present.
- **Compiled:** yes; latest Java build completed successfully.
- **Unit-tested:** yes; latest `./gradlew build` passed (full test task; exact suite counts are in the build summary).
- **Headless-integrated:** attempted on the production path, but the fresh-world trial stopped at receiver discovery/assignment.
- **Fabric-server-tested:** yes for server boot, entity construction/spawn calls, earlier bounded Task D smoke, controlled restart abort, and skeleton compatibility HOLD; not for the full current fresh-world pathway.
- **Causally validated:** no. No complete seed-condition matrix or estimate exists.
- **Not tested:** complete fresh-world episode, 80-trial cohort, and any client-only protocol step.
