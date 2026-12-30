# Phase 2 Contract Audit

This audit records the contracts actually implemented by the Java code in the working tree.
Phase 1 contracts remain authoritative and were not silently altered. Phase 2 adds a separate
namespace (`com.utdmod.marl.phase2`), schemas, and wrapper entry points while reusing the
Phase 1 action validation and execution path unchanged.

## 1. Observation contracts

### 1.1 Preserved Phase 1 substrate observation (`utd-minecraft-skeleton-obs-v1`)
- Dimension 32, produced by `MinecraftObservationAdapter.sample(...)` from the **published**
  `ChunkTensionData` view only (never mutable working state).
- Layout: 5 chunks in fixed order `SELF, N, S, W, E` x 6 features
  `[activation, memory, field_depth, baseline, structural_resistance, resource_norm]`
  (indices 0..29), then local in-chunk position `(entity - chunkStart) / 16.0` at 30, 31.
- Missing published chunks contribute zeros and are flagged in a 5-bit presence mask.
- `resource_norm` is an explicit unsupported sentinel `0.0`; the Java observer does not
  fabricate a resource channel.
- Startup fallback before first epoch is handled by the Phase 1 adapter and documented in
  `docs/marl_phase1/MARL_OBSERVATION_CONTRACT.md`.
- Non-finite values are rejected with typed exceptions.

### 1.2 New Phase 2 combat schema (`utd-minecraft-skeleton-phase2-combat-obs-v1`, 18-D)
Implemented by `Phase2ObservationContract` and `Phase2CombatFeatures.sample(...)` for Java,
and mirrored in `simulation_lab/marl_phase2/scripts/combat_env.py` for headless training.

| Index | Feature | Java formula / normalization |
|---:|---|---|
| 0 | `has_target` | `target != null && target.isAlive()` |
| 1 | `target_valid` | `has_target && horizontal_dist <= 32.0` |
| 2 | `distance_norm` | `min(horizontal_dist, 32.0) / 32.0` |
| 3 | `rel_dx_norm` | `clamp((target.x - mob.x) / 32.0, -1, 1)` |
| 4 | `rel_dz_norm` | `clamp((target.z - mob.z) / 32.0, -1, 1)` |
| 5 | `has_los` | `target_valid && dist <= 24.0 && mob.canSee(target)` |
| 6 | `has_bow` | `mob.isHolding(Items.BOW)` |
| 7 | `vanilla_using_item` | `mob.isUsingItem()` |
| 8 | `navigation_available` | `mob.getNavigation() != null` |
| 9 | `vanilla_owns_navigation` | nav available and `!mob.getNavigation().isIdle()` |
| 10 | `decision_ready` | `tick >= nextDecisionTick` |
| 11 | `fire_ready` | `tick >= nextFireTick` |
| 12 | `fire_cooldown_frac` | `clamp((nextFireTick - tick) / 20.0, 0, 1)` |
| 13 | `self_health_frac` | `clamp(mob.getHealth() / 20.0, 0, 1)` |
| 14 | `target_health_frac` | `clamp(target.getHealth() / target.getMaxHealth(), 0, 1)` if target present, else 0; Java uses the target's real max health; the headless curriculum fixes `TARGET_MAX_HEALTH = 18.0` and documents this difference |
| 15 | `aim_alignment` | `clamp(dot(horizontal forward, unit horiz target dir), -1, 1)`; 0 without valid target; forward from `getRotationVec`, horizontal-normalized, fallback `(1,0)` |
| 16 | `forward_x` | horizontal-normalized forward x |
| 17 | `forward_z` | horizontal-normalized forward z |

All Java features are checked finite. `Phase2CombatFeatures` reads live mob/target state only
at the service decision point and never injects/clears targets.

### 1.3 New Phase 2 full schema (`utd-minecraft-skeleton-phase2-full-obs-v1`, 55-D)
Implemented by `Phase2ObservationAdapter.sample(...)`, which layers the 18 combat features over
the preserved Phase 1 published-substrate adapter:

| Slice | Indices | Content |
|---|---|---|
| Combat | 0..17 | 18-D combat schema above |
| Substrate | 18..49 | Phase 1 32-D substrate (`features30` at 18..47, local position at 48, 49) |
| Presence | 50..54 | 1.0 iff published chunk `SELF, N, S, W, E` exists, else 0.0 |

Metadata retained on `Phase2Observation`: schema id, published epoch/tick, sampled server tick,
chunk coordinates, entity coordinates, presence mask, resource-supported flag. Exact schema id
and exact dimension 55 are gated by `Phase2PolicyCompatibilityReport`,
`Phase2Inference`, and `MarlSkeletonController.decidePhase2`.

### 1.4 Timing and cadence
- Feature extraction uses the current server tick from `TensionTraceClock`; the service obtains
  per-entity `nextDecisionTick` / `nextFireTick` from controller state before building the
  observation, so features 10..12 reflect the same cooldown clocks later enforced by validation.
- Decision cadence is driven by the existing per-chunk actuator call path; the controller
  enforces the default 5-tick decision cooldown after an applied action and a 20-tick fire
  cooldown after an applied FIRE.
- Substrate features are read from the published snapshot (`publishedEpochId`, `publishedTick`),
  not from an independently evolved Python substrate.

## 2. Action contract audit (`utd-minecraft-skeleton-action-v1`)

The action schema and IDs are exact Phase 1 semantics and are authoritative in
`SkeletonActionContract` / `SkeletonAction`:

| ID | Action | Target required | LOS required | Bow required | Movement | Notes |
|---:|---|---:|---:|---:|---:|---|
| 0 | `HOLD` | no | no | no | no | Always allowed; leaves vanilla untouched |
| 1 | `APPROACH` | yes | no | no | yes | Blocked by nav unavailable or vanilla nav ownership |
| 2 | `RETREAT` | yes | no | no | yes | Blocked by nav unavailable or vanilla nav ownership |
| 3 | `REPOSITION` | yes | no | no | yes | Perpendicular strafe; blocked by nav unavailable/ownership |
| 4 | `AIM` | yes | yes | yes | no | Blocked by vanilla item use |
| 5 | `FIRE` | yes | yes | yes | no | Requires `tick >= fireReadyTick`; blocked by vanilla item use; sets 20-tick fire cooldown when applied |
| 6 | `EVADE` | yes | no | no | yes | Blocked by nav unavailable or vanilla nav ownership |

Validation order in `SkeletonActionContract.validate` (mirrored exactly in headless
`combat_env.validate_action`):
1. null context / null action -> fallback `NULL_ACTION`
2. `HOLD` -> allowed `HOLD_REQUESTED`
3. decision cooldown (`currentTick < decisionReadyTick`) -> `DECISION_COOLDOWN`
4. action requires target and none -> `TARGET_MISSING`
5. action requires LOS and none -> `LINE_OF_SIGHT_MISSING`
6. action requires bow and none -> `BOW_MISSING`
7. `FIRE` before `fireReadyTick` -> `FIRE_COOLDOWN`
8. movement action with no navigation -> `NAVIGATION_UNAVAILABLE`; with vanilla ownership ->
   `VANILLA_GOAL_OWNERSHIP`
9. `AIM`/`FIRE` while vanilla is using an item -> `VANILLA_ITEM_USE`
10. otherwise allowed `ACTION_ALLOWED`.

Every rejection falls back to `HOLD` with `DecisionStatus.FALLBACK`; an allowed request is
`APPLIED` (or `HOLD` status for HOLD). Requested action, effective action, status, reason,
telemetry, schema, model id/version are recorded.

Vanilla arbitration and execution (`VanillaSkeletonActionExecutor`):
- No target injection or clearing; no vanilla goal removal.
- Movement actions are already suppressed when vanilla owns navigation; the executor then calls
  `navigation.startMovingTo(...)` with conservative destinations (APPROACH target, RETREAT 8
  blocks away, REPOSITION 6-block perpendicular, EVADE 4 away + 4 perpendicular).
- AIM uses `lookAt(target, 30, 30)`.
- FIRE requires target, bow, `AbstractSkeletonEntity`, and `RangedAttackMob`, then calls
  `shootAt(target, 1.0f)`; returns false otherwise.
- HOLD returns true as an advisory no-op.
- Null mob/navigation/target returns false; failure is recorded as executionFailed and never
  bypasses validation.
- Requested vs executed distinction is preserved end-to-end: policy request -> controller
  validation/cooldown/fallback -> executor boolean result -> telemetry execution counters.

## 3. Compatibility gates
- Phase 1 `RecoveredSkeletonPolicy` still fails
  `PolicyCompatibilityReport.check(...)` (`POLICY_INCOMPATIBLE`), producing HOLD only. The
  historical Stage 5E policy was not relabeled or modified.
- Phase 2 `Phase2PolicyCompatibilityReport.check(...)` requires a non-null policy whose
  observation schema is exactly `utd-minecraft-skeleton-phase2-full-obs-v1` and whose action
  schema is exactly `utd-minecraft-skeleton-action-v1`. Model loading separately enforces
  schema/version/type/dtype/shape/finiteness and exact parameter arrays.
- Phase 2 controller requires the full 55-D schema even when inference could accept the 18-D
  combat schema for condition A; deployment of the frozen condition-B model uses full 55-D.

## 4. Configuration / default behavior audit
- `marl_skeleton_policy_mode` defaults to `recovered`; setting `phase2` is opt-in and does not
  by itself enable the controller (`marl_skeleton_controller_enabled` remains default false).
- Existing Phase 1 constructors and `decide(...)` behavior are unchanged; Phase 2 uses separate
  `forPhase2(...)` / `decidePhase2(...)` so overload resolution for Phase 1 callers is unchanged.
- `utd-mod-config.properties` documents both switches and defaults.

## 5. Audit findings / documented mismatches
- Headless combat is a 2-D deterministic approximation, not Minecraft; see
  `HEADLESS_ENVIRONMENT.md` for every approximation (fixed target max health 18, fixed arena,
  obstacle, movement speeds, probabilistic arrows, target AI, vanilla flags sampled i.i.d.).
- Java normalizes target health by the target's true max health while the headless curriculum
  uses 18.0; for a vanilla player target with 20 max health this is a real distribution shift
  and is called out as a limitation, not hidden.
- Phase 2 resets no Phase 1 evidence, tests, resource, or historical policy files; hashes and
  full test count verification are recorded in `PHASE2_IMPLEMENTATION_REPORT.md`.
