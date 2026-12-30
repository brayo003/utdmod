# Phase 6D registration and lifecycle report

`ModEntities` registers `utdmod:taskd_producer`, `utdmod:taskd_relay`, and `utdmod:taskd_receiver` as `SpawnGroup.MISC` `EntityType`s with concrete constructor references, 0.6×1.8 dimensions, tracking range 10, and tracking interval 1. They extend the real Minecraft `Entity` base and need no living attributes. Spawn is administrative through `/utdtaskd spawn`; there is no natural spawn restriction.

`UTDModClient` registers `TaskDAgentRenderer` for each type. The intentionally headless agents render their visible role label; the renderer registration prevents a missing-renderer client failure. This design is source/build checked only, not launch tested.

`TaskDLiveRuntime.registerLifecycle()` is guarded by an `AtomicBoolean` and registers `END_WORLD_TICK`, entity unload, world unload, and server stopping callbacks once. `TaskDServerCoordinator` uses the exact `ServerWorld` supplied on each world tick, rejects a second episode in that world, aborts on participant unload/world unload, and flushes telemetry on server stopping. It does not persist scheduler state or resume after abrupt process restart. No Fabric server was launched, so runtime callback behavior and entity construction are unverified.
