# Phase 6D architecture design and implementation map

The current source path is:

1. `TaskDProducerEntity` receives a scheduled operation from `TaskDServerCoordinator.Episode.producerPulse()` and contributes via `TaskDSubstrateContributionService` to the authoritative `ChunkTensionData`.
2. The coordinator calls `TaskDLiveRuntime.integrate()` on the candidate chunks, then records the published epoch/tick.
3. `TaskDRelayEntity` receives only a `TaskDObservation` from `TaskDObservationAdapter`, loads its frozen A1 model and infers a relay action. Its action selects a relay chunk; the relay entity contributes there through the same authoritative service.
4. The coordinator integrates/publishes again and `TaskDReceiverEntity` independently samples the 10-D A2 observation, loads its frozen A2 model, and infers one action.
5. `TaskDMinecraftObjective` maps A2 action 1/2 to two locally assigned stone target blocks and calls `ServerWorld.breakBlock`. The coordinator measures actual block-state change and records outcome using its private seeded hidden bit. The answer is not passed into either entity, controller, observation, or objective method.
6. JSONL telemetry records identities, observation/model/decision, contribution/publication, action, objective state, and outcome.

The coordinator schedules one live episode per `ServerWorld`, enforces the order and contract delays, requires all candidate chunks loaded, and aborts on missing observations. It supports the primary matched conditions `B_SHARED` and `D_RELAY_WRONG`. The six secondary corrected control conditions are not yet wired into the live coordinator, and no server integration or causal cohort has been run. Entity unload aborts and cleans up the active trial; persisted entity identities and operation keys do not yet let the coordinator resume an interrupted episode after unload or server restart.
