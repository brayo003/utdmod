# MARL Skeleton Controller

## Separation and opt-in
The controller is a separate layer from the deterministic UTD-conditioned zombie/vanilla conditioning path. It is registered as field actuator `marl_skeleton` through `FieldActuatorRegistry.initialize()` and is disabled by default.

Configuration keys in `src/main/resources/utd-mod-config.properties`:
- `marl_skeleton_controller_enabled=false`
- `marl_skeleton_decision_cooldown_ticks=5`
- `marl_skeleton_max_entities_per_chunk=8`

`MarlSkeletonConfig.load(Properties)` clamps/falls back invalid values. `UTDMod.loadConfig()` loads this config; `UTDMod.onInitialize()` registers lifecycle cleanup in `MarlSkeletonService.registerLifecycle()`.

## Architecture
- `MinecraftSkeletonPolicy` — stateless policy interface returning a requested action.
- `RecoveredSkeletonPolicy` — adapter for the frozen Stage 5E model; schema-incompatible and always returns `HOLD`.
- `MarlSkeletonController` — per-UUID state map (`lastTick`, `lastAction`, `lastStatus`, `lastReason`, `nextDecisionTick`, `nextFireTick`, counters). No state is shared between agents; the policy object is treated as stateless.
- `SkeletonActionContract` — pure validation/cooldown/arbitration rules (see `MARL_ACTION_CONTRACT.md`).
- `MarlSkeletonService` — runtime facade: checks enabled/loaded/interpretation, samples published substrate observation, enumerates exact `EntityType.SKELETON` entities in the chunk sorted by UUID for determinism, caps per-chunk entities, calls controller, and applies validated actions via `VanillaSkeletonActionExecutor`.
- `VanillaSkeletonActionExecutor` — conservative vanilla application: movement via navigation only when already validated, `AIM` via look control, `FIRE` via `AbstractSkeletonEntity.shootAt` when holding a bow; never changes target or removes goals; HOLD leaves vanilla untouched.
- `MarlSkeletonActuator` — thin field-actuator adapter.

## Compatibility gate
`PolicyCompatibilityReport.check(policy)` requires exact observation schema `utd-minecraft-skeleton-obs-v1` and action schema `utd-minecraft-skeleton-action-v1`. If incompatible, the controller does not call the policy and records `FALLBACK`/`HOLD` with reason `POLICY_INCOMPATIBLE: ...`. This is how the recovered Stage 5E policy behaves: it is never relabeled or forced into combat actions.

## Observation and action flow
1. If disabled → `ActuatorOutcome.NO_CHANGE` with no world/policy work.
2. Validate loaded chunk and interpretation; invalid → `THRESHOLD_NOT_MET`.
3. Read authoritative `ChunkTensionData` and sample each skeleton's 32-D Minecraft observation from the published snapshot (or boundary startup view before first publication).
4. Validate observation finite/schema; invalid observation records fallback `HOLD`.
5. Controller validates action against target/LOS/bow/navigation/vanilla ownership/cooldowns.
6. `APPLIED` actions start per-entity cooldowns and are applied; failures/fallbacks always yield `HOLD`.
7. `ENTITY_UNLOAD` removes only that entity's state; server stop clears controller state.

## Telemetry
`MarlTelemetry` (bounded server-thread ring buffer, default 512 events) records immutable `SkeletonDecision` entries and counters: decisions, applied, hold, fallback categories (policy incompatible, observation invalid, policy failure, action validation), inference failures, total/max inference nanos, dropped events. Telemetry is observational only and does not alter decisions; storage is bounded and drops oldest events while incrementing `droppedEvents`.

## Conditioning correction (skeleton)
Vanilla Minecraft 1.20.4 `AbstractSkeletonEntity` has no `GENERIC_ATTACK_SPEED` attribute and `BowAttackGoal` attack timing uses its attack interval/difficulty, not attack speed. Accordingly:
- `SpeciesConditioning.SKELETON.attributeTarget()` is now `MOVEMENT_SPEED`;
- `SpeciesConditioning.AttributeTarget` contains only `MOVEMENT_SPEED` and `NONE`;
- the skeleton attack-speed application branch was removed from `MobConditioningService`, leaving both approved hostile species on `GENERIC_MOVEMENT_SPEED`;
- `TensionHostileEscalationGoal` (currently inactive) uses `GENERIC_MOVEMENT_SPEED` guarded for null;
- zombie conditioning and species behavior were preserved unchanged.

This correction is covered by updated `SpeciesConditioningTest`.
