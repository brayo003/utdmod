# Java Policy Integration

## Separate Phase 2 namespace and model identity
All Phase 2 Java classes live in `com.utdmod.marl.phase2` (separate from Phase 1
`com.utdmod.marl`):
- `Phase2ObservationContract`, `Phase2Observation`, `Phase2ObservationAdapter`
- `Phase2CombatFeatures`
- `Phase2PolicyModel`, `Phase2ModelException`
- `Phase2Inference`, `Phase2InferenceResult`, `Phase2InferenceException`
- `Phase2PolicyOutput`, `Phase2SkeletonPolicy`, `Phase2MlpSkeletonPolicy`
- `Phase2PolicyCompatibilityReport`

The bundled model resource lives at
`/com/utdmod/marl/phase2/phase2_B_seed2001.model.json`; model ID
`phase2_B_seed2001_mlp_tanh_softmax_v1`, version `phase2-v1`. It is distinct from the Phase 1
`MarlModel`/`receiver_seed2000_B.model.json` historical model. Phase 2 loading is fail-closed:
missing/malformed resources throw `Phase2ModelException`; service catches and creates a
HOLD-only Phase 2 controller.

## Exact schema gate and controller
`Phase2PolicyCompatibilityReport.check(policy)` requires non-null policy with:
- observation schema exactly `utd-minecraft-skeleton-phase2-full-obs-v1` (55-D)
- action schema exactly `utd-minecraft-skeleton-action-v1`.
Incompatible policies are never invoked; controller returns HOLD with
`POLICY_INCOMPATIBLE: ...` (`DecisionStatus.FALLBACK`).

`MarlSkeletonController` was extended with separate static factory `forPhase2(...)` and
`decidePhase2(...)`, sharing `finalizeDecision`, per-UUID state map, validation, cooldowns,
and telemetry with Phase 1. Phase 1 constructors and `decide(...)` are unchanged (no overload
ambiguity). `decidePhase2` enforces:
- compatibility gate;
- non-null observation, exact full 55-D schema id, finiteness;
- non-null action context;
- policy invocation wrapped in try/catch -> typed failure fallback HOLD;
- `SkeletonActionContract.validate` with per-entity `nextDecisionTick`/`nextFireTick`
  (same validation order and fallback-to-HOLD semantics as Phase 1);
- per-entity isolation (state keyed only by UUID; no shared policy/agent state);
- telemetry record with requested vs effective action, status, reason, schema, model
  version/id, published epoch/tick, coords, inference nanos; HOLD safety fallback.

## Opt-in configuration and default behavior
- `MarlSkeletonConfig` adds `marl_skeleton_policy_mode` (default `recovered`; allowed
  `recovered` or `phase2`), `isPhase2Enabled()`.
- Setting `phase2` only selects which policy the controller builds; `marl_skeleton_controller_enabled`
  remains default false, so Phase 2 is disabled by default and requires explicit opt-in.
- `MarlSkeletonService.buildController()` builds the Phase 2 controller only when mode is
  `phase2`; otherwise Phase 1 recovered controller path is unchanged. On any Phase 2 model
  failure it fails closed to HOLD-only.
- `utd-mod-config.properties` documents both switches with defaults.
- Existing actuator registration, lifecycle unload/stop cleanup, per-entity limit
  (`maxEntitiesPerChunk`), and vanilla arbitration are reused; no goals are removed.

## Live actuation path (headless-verified)
In `MarlSkeletonService.actuateChunk(...)`, for each sorted/limited skeleton when controller
`isPhase2()`:
1. Read target/vanilla flags; build `SkeletonActionContext`.
2. Read per-entity state for `nextDecisionTick`/`nextFireTick`.
3. Extract 18 combat features from live mob/target via `Phase2CombatFeatures.sample(...)`.
4. Build 55-D `Phase2Observation` via `Phase2ObservationAdapter.sample(...)` using published
   `ChunkTensionData` (Phase 1 adapter preserved).
5. On feature/observation contract error, call `decidePhase2(..., null, ctx)` to record
   fail-closed HOLD.
6. `controller.decidePhase2(...)` -> if `APPLIED`, call `VanillaSkeletonActionExecutor.apply`
   and record execution result (`telemetry.recordExecution(ok)`); if execution fails, it is
   counted as `executionFailed`, never treated as success. All non-APPLIED decisions have no
   actuation.
7. `MarlTelemetry` snapshot includes decisions/applied/fallback/blocked/requested vs
   effective/execution counters and bounded event records with policy id/version, schema,
   observation epoch/tick, coords, requested/effective, status/reason.

`VanillaSkeletonActionExecutor` preserves conservative behavior: never injects/clears
target, never removes vanilla goals, returns false on null/invalid preconditions, uses
`startMovingTo` / `lookAt` / `shootAt` only after validation; HOLD is advisory no-op.

## Verification
Java Phase 2 tests (`./gradlew test --tests 'com.utdmod.marl.phase2.*' --offline --console=plain`,
exit 0, 10 tests / 3 suites / 0 failures/errors/skips):
- `Phase2InferenceParityTest` (4 tests): artifact hash/separateness, 52-case parity, exact
  tie, invalid/model rejection.
- `Phase2ControllerTest` (5 tests): config defaults/opt-in, bundled compatibility/exact schema,
  validation/cooldowns/per-entity isolation, incompatible/throwing policy fail-closed,
  Phase 1 defaults intact.
- `Phase2CausalIntegrationTest` (1 comprehensive test): real Java substrate/controller chain
  (see `HEADLESS_INTEGRATION_REPORT.md`).

Full offline build `./gradlew build --offline --console=plain` exit 0: 215 suites, 1731
tests, 0 failures/errors/skips. No Minecraft client/server was launched.
