# Phase 7 — Production Path Architecture

**Scope:** UTD Task D (Arm A) production pathway and the separate MARL vanilla-skeleton
controller (Arm B), as verified in source and exercised in Phase 7.

## 1. Task D (Arm A)

### Registration and runtime

- `UTDMod.onInitialize()` loads `utd-mod-config.properties`, registers Task D entity types and
  commands, and registers `TaskDLiveRuntime.registerLifecycle()`.
- Lifecycle hooks: `END_WORLD_TICK` → `TaskDServerCoordinator.tick`; entity unload →
  `TaskDServerCoordinator.entityUnloaded`; world unload → `stop(world, "world_unload")`;
  `SERVER_STARTED` → telemetry startup scan `markUnfinishedTrialsInterrupted`; `SERVER_STOPPING`
  → `stopAll("server_stopping")` plus synchronous telemetry flush.
- Configuration gates are checked at episode start: `marl_taskd_enabled`,
  `marl_taskd_task_activation_enabled`, `marl_taskd_telemetry_enabled`, producer role
  `PRODUCER`, receiver role `DECIDER`, valid condition and frozen seed 4101–4110.

### Entity and objective path

1. `/utdtaskd spawn` constructs one producer (A0), relay (A1) and receiver (A2) from the registered
   entity types, places them at the contract sites, rejects duplicate pending/visible groups, and
   writes spawn/lifecycle diagnostics.
2. `/utdtaskd ready` confirms all three live UUIDs resolve to the same typed world entities.
3. `/utdtaskd assign <trial> <condition> <seed>` loads the frozen RELAY and DECIDER checkpoints,
   persists role/trial/condition/assigned position in entity NBT and records `trial_assigned`.
4. `/utdtaskd start <trial>` verifies identity, assigned positions, loaded contract chunks and
   air target blocks, arms two real stone objective blocks at the receiver site, records
   `trial_initialized`, and registers the server-thread episode.
5. A0 submits five bounded source contributions through the production contribution service;
   the coordinator integrates candidate chunks into authoritative `ChunkTensionData` and records
   `substrate_published`.
6. A1 samples a 10-D observation from the published substrate (`TaskDObservationAdapter`), runs
   frozen RELAY inference, and (unless NOOP or delayed) submits relay contributions that are
   integrated and published.
7. A2 independently samples its 10-D observation, runs frozen DECIDER inference, and dispatches
   the selected action to `TaskDMinecraftObjective.execute`, which checks range/chunk/block state,
   calls `ServerWorld.breakBlock`, reads the resulting block state, and records
   `action_executed`.
8. The coordinator computes `joint_success` and `collective_reward` from action correctness and
   actual objective execution, records durable `outcome`, cleans both objective blocks to air and
   records `trial_cleanup`.

### Contract geometry and conditions

- Sites: HUB `(0,0)`, SITE_0 `(-1,0)`, SITE_1 `(1,0)`, RELAY_SITE_0 `(10,0)`,
  RELAY_DECIDER `(11,0)`, RELAY_SITE_1 `(12,0)` in chunk coordinates; candidate chunks
  `(-1,0)`, `(0,0)`, `(1,0)`, `(10,0)`, `(11,0)`, `(12,0)`.
- Conditions: `B_SHARED`, `D_SOURCE_WRONG`, `D_RELAY_WRONG`, `D_BOTH_WRONG`, `C_ABLATION`,
  `C_RELAY_CLEARED`, `C_RELAY_DELAYED`, `C_RELAY_IRRELEVANT`.
- Primary causal contrast: `B_SHARED − D_RELAY_WRONG` (correct relay geometry vs wrong relay
  target with everything else matched).
- `C_ABLATION` emits contribution records with `applied=false`.
- `C_RELAY_CLEARED` supplies an explicitly labelled `controlled_override` A2 observation slice.
- `C_RELAY_DELAYED` holds relay publication until after A2 observation; A2 therefore observes
  before relay signal integration.
- `C_RELAY_IRRELEVANT` emits symmetric 2+2 relay contributions across both relay sites.

### Persistence and recovery architecture

- Telemetry is synchronous, sequence-numbered JSONL under `utd_logs/taskd/events.jsonl`, using a
  file lock, tail recovery/truncation for incomplete final lines and `FileChannel.force(true)`.
- `TaskDTelemetry` scans durable trial IDs on startup and records `trial_interrupted` with
  `recovery_policy=abort_not_resume` for any initialized trial left without outcome/interruption.
  The in-memory scheduler is never reconstructed.
- Trial IDs appearing in the durable ledger are refused on reuse. Completed trials can be
  retired only after a durable outcome exists.
- Task D entities persist custom NBT identity fields; no Task D datafixer registration exists
  (same-version restart tested; cross-version migration out of scope).

## 2. Skeleton controller (Arm B)

### Registration and gating

- `MarlSkeletonService.registerLifecycle()` clears per-entity state on server stop and removes
  UUID state on entity unload. `MarlSkeletonActuator` is registered through
  `FieldActuatorRegistry` and invoked by the server tension field tick path.
- `MarlSkeletonService.actuateChunk` returns `ActuatorOutcome.NO_CHANGE` immediately when
  `marl_skeleton_controller_enabled=false`; no policy inference or action occurs.

### Policy modes

- `marl_skeleton_policy_mode=recovered` (default): historical Stage 5E policy wrapper. It fails
  the explicit schema compatibility gate and emits HOLD/fallback only.
- `marl_skeleton_policy_mode=phase2`: loads bundled `phase2_B_seed2001.model.json` through
  `Phase2PolicyModel`, with schema `utd-minecraft-skeleton-phase2-full-obs-v1`,
  `utd-minecraft-skeleton-action-v1`, 55-D observations (18 combat features, substrate features,
  presence mask), hidden size 32, 7 actions. Missing/broken model fails closed to HOLD.
- `Phase2CombatFeatures.sample` reads live skeleton/target state (target presence/validity,
  distance, line of sight, bow, item use, navigation ownership, health, aim alignment, forward
  vector, cooldown readiness); `Phase2ObservationAdapter` layers the existing published
  substrate observation and presence mask.

### Action path and per-entity state

- `MarlSkeletonController` keeps independent cooldown/outcome state per entity UUID and applies
  `SkeletonActionContract` validation before dispatch.
- Allowed actions: `HOLD`, `APPROACH`, `RETREAT`, `REPOSITION`, `AIM`, `FIRE`, `EVADE`.
- `VanillaSkeletonActionExecutor` applies real Minecraft effects (navigation moves, look control,
  skeleton `shootAt` with bow, movement away/sideways) without injecting/clearing targets or
  removing vanilla goals. Movement is suppressed when vanilla owns navigation; AIM/FIRE are
  suppressed during vanilla item use; validation failures fall back to HOLD with an explicit
  reason.
- `MarlTelemetry` keeps bounded recent decisions and counters (decisions, applied, hold,
  fallback, incompatible, observation invalid, policy failure, validation, executed,
  execution failed).

## 3. Cross-system isolation

- Task D and skeleton controller have separate configuration keys, lifecycle services, state and
  telemetry. Task D does not enable the skeleton controller and skeleton enablement does not
  register Task D entities or start episodes.
- Both are separate from ordinary UTD substrate/actuator processing; ordinary chunk/region
  commands remain available in all configurations. Phase 7 configuration-isolation evidence is
  in `PHASE7_CONFIGURATION_ISOLATION_REPORT.md`.

## 4. Evidence classification

| Level | Status |
|-------|--------|
| Source architecture mapped | ✓ Both arms |
| Compiled | ✓ `./gradlew build` 1782 tests |
| Task D runtime path | ✓ Exercised on real Fabric servers |
| Skeleton controller path | ✓ Exercised on real Fabric server (separate arm) |
| Live client gameplay path | See `PHASE7_GAMEPLAY_PROTOCOL_REPORT.md` and `PHASE7_DECISION_REPORT.md` |
