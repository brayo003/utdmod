# Phase 10C Production Integration Trace and Plan

**Scope:** read-only trace of the current production lifecycle and a dependency-ordered integration plan. No source code, configuration, model, checkpoint, test, or Git state was modified for this review. The separate report file is the only new artifact from this turn.

## Repository state inspected

- Root: `/home/lenovo/Git/new_world`
- Branch: `defect-correction-baseline`
- HEAD: `e8bc5f52c00e285158137e7f87e4f536466c802e`
- The pre-existing tracked Phase 10C edits and untracked Phase 10B artifacts/reports remain present and untouched.
- Current candidate hashes checked: seed-101002 `f04e794f5528f51a426b74760606214d723803797c27a3b80ad3ca9990c83758`; episode-1664 `2c60698ae3d54c504d52b345fe112f25a75d8fd591ad039383c0aaa1419c16a2`.

## 1. Production server lifecycle and ownership point

`UTDMod.onInitialize` registers the relevant systems in this order (`src/main/java/com/utdmod/UTDMod.java:120-134`): `MarlSkeletonService.registerLifecycle()`, then `TensionServerTick.register()`, then Phase 9 and Phase 10 execution tracker END_SERVER_TICK callbacks. `TensionServerTick.register()` owns the production substrate tick callback and world load/stop hooks (`src/main/java/com/utdmod/core/TensionServerTick.java:155-187`). Its tick runs substrate boundary/slices and interpretation/actuator work (`TensionServerTick.tickSubstrate`, lines 354-412).

**Correct ownership point:** a server-scoped `Phase10ReciprocalRuntime` should be owned by the MARL service layer, with activation delegated from an explicit operator/test API. Register its post-tick callback in `UTDMod.onInitialize` immediately after `Phase10ExecutionTracker.tick` is registered, or register it after tracker callbacks from a single MARL-owned lifecycle registration that is invoked after `TensionServerTick.register`. Ordering matters: the runtime must observe tracker completions in the same tick and poll state already published by the earlier TensionServerTick callback. Entity unload and server stop should abort any episode before assignments are removed. `TaskDLiveRuntime.registerLifecycle` demonstrates existing use of `ServerWorldEvents.UNLOAD` for world-scoped cleanup (`src/main/java/com/utdmod/marl/taskd/TaskDLiveRuntime.java:43-49`).

`MarlSkeletonService.registerLifecycle` already receives entity unload and server stopping (`MarlSkeletonService.java:129-139`), but currently only removes controller state, stage registry assignment and contribution-service per-entity state. `clear()` clears controller/tracker/registry (`MarlSkeletonService.java:141-149`). This is the natural integration boundary for abort/cleanup, while the coordinator must remain authoritative and no public direct `Phase10StageRegistry.set` call should be needed to activate an episode.

## 2. Skeleton navigation executor extension point

The policy path is `MarlSkeletonService.actuateChunk` (`MarlSkeletonService.java:259-323`): it samples live combat features, builds the Phase 10 observation, asks `MarlSkeletonController.decidePhase10`, and calls `VanillaSkeletonActionExecutor.apply(mob, action, target)` at lines 314-320. The existing executor translates APPROACH/RETREAT/REPOSITION/EVADE into target-relative coordinates (`VanillaSkeletonActionExecutor.java:18-49`). The assignment destination is passed to telemetry but not to the executor.

Smallest safe extension: add an overload such as `applyToDestination(MobEntity mob, double x, double y, double z, double speed)` in `VanillaSkeletonActionExecutor`. Validate finite coordinates, loaded destination chunk, alive mob and available navigation; dispatch via `mob.getNavigation().startMovingTo(x, y, z, speed)`. Call this overload only when `Phase10ReciprocalRuntime` confirms the UUID owns the active stage. Keep the current target-based `apply` unchanged for all ordinary policies/entities. Stage/action-to-destination mapping belongs in the runtime/task geometry, not in generic combat executor code.

## 3. Measured arrival callback

`Phase10ExecutionTracker.recordCommand` creates a pending execution record containing episode/stage, entity UUID, command, world, start position and destination (`Phase10ExecutionTracker.java:70-89`). Its `tick` finds the live entity, samples position, checks arrival within 1.5 blocks, and emits timeout after 100 ticks (`Phase10ExecutionTracker.java:91-132`). This is the existing measured physical evidence path, but today it only emits telemetry and removes the pending item.

Smallest extension: add an immutable `ExecutionResult` with decision/execution/episode/stage/entity IDs, command acceptance, measured displacement, final position, `destinationReached`, and terminal failure reason. Add a one-shot completion callback or a completion queue drained by the server-owned runtime. Emit exactly once when arrival or terminal timeout/entity-unavailable is detected. Do not treat “physical response observed” alone as arrival. Invalid destination and immediate navigation rejection should produce a terminal result at dispatch time. The runtime consumes the result and validates that it still matches the active episode/stage/agent before any transition.

## 4. Contribution submission to production publication

After measured arrival, runtime submits a `SkeletonContributionPayload` through `SkeletonContributionService.submit(world, payload)` (`SkeletonContributionService.java:57-97`). The service ensures the contributor source is registered and invokes `SubstrateEventSink.apply`. The sink checks server-thread and dimension and accepts the payload into the working contribution ledger, returning its ledger ID (`SubstrateEventSink.java:56-113`). No coordinator write to `ChunkTensionData` is needed or allowed.

Production processing then occurs through `ProductionEpochScheduler.onBoundary` (`ProductionEpochScheduler.java:116-134`), which advances skeleton contributions and freezes the epoch inputs; `runSlice` commits when complete, calling `commitActive` (`:141-160`, `:214-230`). The commit publishes the ledger/snapshot using `ChunkTensionData.publishEpochSnapshotFromScheduler`, which invokes `skeletonContributions.publish(epoch.epochId(), tick)` (`ChunkTensionData.java:369-407`). TensionServerTick drives this lifecycle and then interpretation from the committed snapshot (`TensionServerTick.java:354-412`).

The coordinator should store the accepted ledger ID, contributor UUID, origin chunk, episode ID, sender stage ID and accepted tick. Since the current payload schema does not contain experiment/stage IDs, episode/stage provenance should be held in this authoritative coordinator record and telemetry keyed by that accepted ledger ID; do not change the contribution payload semantics unless a compatibility-preserving schema decision is separately justified.

## 5. Tie receiver observation to exact published ledger ID

`Phase9ObservationAdapter.sample` rejects an unpublished epoch (`Phase9ObservationAdapter.java:50-60`), reads only `getPublishedSubstrateView()` and published contributions, filters unpublished/stale/future-epoch entries and the receiver's own UUID, and records ledger IDs (`:100-106`, `:141-145`). `Phase10ObservationAdapter.sample` copies the Phase 9 features/provenance and adds the stage bit (`Phase10ObservationAdapter.java:12-25`). `Phase10Observation.observedContributionIds()` returns that published provenance.

Before calling the policy for a receive stage, the runtime should require all of:

1. The receiver UUID is the currently eligible role and stage.
2. The expected contribution ID is in the constructed observation's `observedContributionIds`.
3. `observation.publishedEpochId()` is at least the sender's verified publication epoch.
4. Looking up that ID among published entries in the adapter's spatial observation window returns a published, non-stale entry with `entry.contributorId()` equal to the expected sender and `entry.epochId() <= observation.publishedEpochId()` (and at/after the accepted publication epoch according to ledger semantics).
5. The receiver is not the contributor and the active episode's private association for that ledger ID matches the expected sender stage.

Only then call `decidePhase10`. The observation adapter currently exposes IDs but not an ID-to-entry map; exact provenance can be verified using the published entries returned by `ChunkTensionData.getPublishedSkeletonContributions` in the same block-offset window, or the adapter can expose a compact immutable provenance record alongside IDs without altering the frozen 91-D feature schema. Never inspect the working ledger for eligibility.

## 6. Smallest dependency-ordered integration sequence

1. **Define runtime API and fail-fast preflight.** Add a server-owned runtime with `activate(...)`, `abort(...)`, active-state inspection, a candidate config (path/hash/id), explicit role UUIDs, cue pair and geometry. Validate hash/model/schema/action ordering/finite inference and both loaded skeleton identities before recording assignments. Activation must reject an already claimed UUID. Keep ordinary default disabled.
2. **Implement task context and observation parity.** Add a testable builder that maps the existing controlled low/high cue values into ordinary feature 14 exactly as Phase 10B did, and neutral cue otherwise. Preserve all other sampled features, normalizer, 91-D schema and stage bits. Verify A/B cue isolation and exact feature parity. Resolve whether this should be a task-level target-health source or explicit Phase 10 cue overlay; document semantic mapping in code and telemetry.
3. **Add actual destination navigation.** Implement the guarded executor overload and stage/action geometry. In the Phase 10 active assignment branch only, command the actual entity toward the selected destination and record command acceptance plus the same destination with the tracker.
4. **Deliver measured terminal results.** Extend `Phase10ExecutionTracker` with one-shot arrival/failure result delivery. Runtime checks stage/UUID/execution ID and fails closed on timeout, bad destination, unloaded/dead entity or rejected navigation.
5. **Submit sends after arrival.** On stages 0/4, build the intended payload from the actual sender UUID and reached origin. Call `SkeletonContributionService.submit`; retain accepted returned ID and reject duplicate or failed submits. Other stages never emit a send contribution.
6. **Wait on the existing publication lifecycle.** In the post-TensionServerTick END_SERVER_TICK runtime callback, inspect published state only. Wait until the exact ledger ID is published; record its actual epoch and sender provenance. Do not call integration/publication methods.
7. **Gate receivers and transition.** Construct receiver observation from the published adapter, verify the exact ID/epoch/source as above before inference, then execute the policy and await measured arrival. Advance the authoritative coordinator only after stage evidence arrives. Add terminal episode telemetry and cleanup on entity/world/server loss.
8. **Test in increasing scope.** Pure state/config tests; executor/tracker tests with controlled entity/navigation fixtures; actual `SkeletonContributionService` + `SubstrateEventSink` tests; production `ProductionEpochScheduler` publication/observation tests driven through its public lifecycle; full 6-stage integration and controls; candidate numerical parity; Phase 9/10 regressions. The full integration must not use `Phase10Environment` or call `integrateAllSubstrateStates` to manufacture publication.

## 7. Gradle wildcard-IP diagnosis

The local Gradle 8.6 distribution is present under `/home/lenovo/.gradle/wrapper/dists`; it was copied to `/tmp/phase10c-gradle` for a no-network wrapper attempt. This avoided the earlier read-only cache and blocked download issues.

`GRADLE_USER_HOME=/tmp/phase10c-gradle ./gradlew --offline help --stacktrace` fails before project configuration. Stack trace is:

```text
Could not determine a usable wildcard IP for this machine.
at org.gradle.internal.remote.internal.inet.InetAddressFactory.getWildcardBindingAddress
at org.gradle.cache.internal.locklistener.FileLockCommunicator.<init>
Caused by: java.net.SocketException: Operation not permitted (Socket creation failed)
at java.net.NetworkInterface.getAll
```

The same result occurs with `JAVA_TOOL_OPTIONS='-Djava.net.preferIPv4Stack=true -Djava.net.preferIPv4Addresses=true'`. Gradle’s local cache file-lock contention handler tries to enumerate interfaces/create a socket; the managed execution environment rejects that operation. This is an environment sandbox restriction, not a project Gradle dependency-resolution or source compile error. The test task never reached project configuration and no tests ran. A functioning follow-up requires running Gradle in an environment that permits the necessary local network-interface/socket operation; changing dependencies or forcing a publication workaround is not indicated.

## 8. Exact files and proposed method changes

| File | Planned change | Depends on |
|---|---|---|
| `src/main/java/com/utdmod/marl/phase10/Phase10ReciprocalCoordinator.java` | Replace caller-supplied complete-evidence transition with explicit stage command/arrival/send/publication/receiver events; idempotence and terminal failure state. | Existing stage contract and runtime API. |
| `src/main/java/com/utdmod/marl/phase10/Phase10ReciprocalRuntime.java` (new) | Own activation, roles, geometry/cues, stage assignments, arrival results, submission IDs, publication polling, receiver gates, cleanup. | Coordinator, model preflight, executor/tracker, contribution/epoch APIs. |
| `src/main/java/com/utdmod/marl/VanillaSkeletonActionExecutor.java` | Add guarded destination-based navigation overload; leave combat overload unchanged. | Runtime task geometry. |
| `src/main/java/com/utdmod/marl/phase10/Phase10ExecutionTracker.java` | Emit one-shot measured result callback/queue on arrival/timeout/unavailable. | Runtime consumes result. |
| `src/main/java/com/utdmod/marl/MarlSkeletonService.java` | Add activation/preflight facade and active-UUID dispatch path; task cue builder and receiver provenance gate; active experiment only uses destination executor; preserve non-experiment branches. | Runtime, task observation builder, tracker result, contribution service. |
| `src/main/java/com/utdmod/UTDMod.java` | Register runtime’s END_SERVER_TICK callback after production scheduler and execution tracker callbacks. | Runtime API; callback ordering. |
| `src/main/java/com/utdmod/marl/phase10/Phase10ObservationAdapter.java` or a sibling task adapter | Provide task-cue observation construction without schema/order/normalizer changes; optionally expose published ID provenance entries. | Feature 14 semantic decision and tests. |
| `src/main/java/com/utdmod/marl/phase10/Phase10ObservationConfig.java`, `Phase10PolicyModel.java` | Complete candidate ID/schema/action ordering/finite inference preflight and explicit fail-closed activation result/logs. | Candidate test vectors and runtime activation. |
| `src/test/java/com/utdmod/marl/phase10/*` | Add role ownership, cue isolation/parity, destination/tracker callback, sink/ledger provenance, production publication barrier, full episode, controls, inference parity and ordinary behavior regression tests. | All production wiring above. |

## Conclusion

The smallest valid integration keeps the coordinator in a server-owned runtime, dispatches actual navigation only for explicitly assigned agents, uses the existing tracker as the measured completion source, uses `SkeletonContributionService`/`SubstrateEventSink` for sends, waits for the actual `ProductionEpochScheduler` commit, and gates receiver inference on a published observation containing the exact ID and expected contributor. The key implementation dependency is to establish a controlled feature-14 cue source with the same numeric and semantic role as the Phase 10B target-health input before enabling model inference.
