# Actuator and Entity Integration Audit (Existing Mob Integration)

**Audit:** Section C — audit every mob-related implementation.
**Type:** read-only, source-grounded.
**Evidence tags:** `VERIFIED IN SOURCE`, `REGISTERED`, `RUNTIME VALIDATED`, `UNTESTED`, `INACTIVE`, `PROPOSED`.

This document audits **every** implementation that reads per-chunk UTD data and changes mob/entity behaviour, plus the entity hooks and spawn paths. For each, the nine required points are recorded: registration, runtime reachability, interpretation data read, behaviour changed, vanilla-AI relationship, frequency/cost, persistence/lifecycle, tests/evidence, risks.

---

## 1. Inventory (what exists)

| # | Implementation | Registered? | Reachable at runtime? | Touches mobs? |
|---|---|---|---|---|
| A | `field/MobBehaviorActuator` | ✅ in `FieldActuatorRegistry.initialize()` | ✅ via `actuateAll` (every 5 t) | ✅ passive + hostile |
| B | `field/VillageActuator` | ✅ | ✅ | ✅ villagers |
| C | `event/TensionMobHooks` | ❌ registration commented out (`UTDMod.java:61`) | ❌ | would touch hostiles |
| D | `ai/TensionHostileEscalationGoal` | ❌ never attached | ❌ dead code | would |
| E | `ai/TensionEndermanBehaviorGoal` | ❌ never attached | ❌ dead code | would |
| F | `ai/WraithAvoidancePenaltyGoal` | ❌ never attached | ❌ dead code | would |
| G | `ecology/TensionSpawnEcology` (+ `mixin/SpawnHelperMixin`) | ✅ (`TensionSpawnEcology.register()`) | ✅ (`ENTITY_LOAD` + `END_WORLD_TICK`) | ✅ spawn + cull + attribute mods |
| H | `core/TensionManager.triggerWraithEvent` / `triggerSerpentEvent` | ✅ (called from tick) | ✅ probabilistic | ✅ custom entities |
| I | `entity/TensionWraithEntity` | ✅ entity registered | ✅ | self-contained AI |
| J | `entity/TensionSerpentEntity` | ✅ entity registered (⚠ see §7) | ✅ | self-contained AI |
| K | `field/ResourceRegenerationActuator` / `GrassWear` / `Settlement` / `ParticleVisual` / `Weather` | ✅ | ✅ (weather skipped) | indirect (habitat/terrain) |

All four actuator ids and registration order are in `FieldActuatorRegistry.initialize()`: `mob_behavior`, `village`, `weather`, `resource_regeneration`, `particle_visual`, `grass_wear`, `settlement_structure`.

---

## A. `MobBehaviorActuator` — the primary runtime-reachable mob-conditioning surface

**File:** `src/main/java/com/utdmod/field/MobBehaviorActuator.java` — `VERIFIED IN SOURCE`.

1. **Registered:** Yes — first in `initialize()`.
2. **Reachable:** Yes — invoked every 5 ticks per loaded candidate chunk through `actuateAll`.
3. **Interpretation data read:** `interpretation.semantics` (`SubstrateSemantics`), `interpretation.primaryIntent.type` (`IntentType`), `interpretation.modalSemantics` (nullable). Fields consumed: `ecologicalStress, migrationPressure, explorationTendency, prosperityPotential, environmentalStability, corridorStrength, conflictTendency, territorialPressure`. Modal: `combativeIntensity`.
4. **Behaviour changed:**
   - **Passive (`AnimalEntity`)** — an ordered `if/return` ladder:
     - `ecologicalStress > 0.65 || intent == ENGAGE_COMBAT` → `moveTo(fleeFromCorridor(pos,…,16.0), 1.15)`
     - `migrationPressure > 0.55` → `moveTo(corridorTarget(…,24.0), 1.0)`
     - `EXPLORE || explorationTendency > 0.45` → `moveTo(corridorTarget(…,18.0), 0.9)`
     - `prosperityPotential > 0.55 && environmentalStability > 0.45` → `setBreedingAge(0)` if >0, and `lovePlayer(null)` if in love
     - `WANDER || corridorStrength > 0.02` → `moveTo(corridorTarget(…,10.0), 0.75)`
   - **Hostile (`HostileEntity`)** — always `applyStressModifiers`:
     - `speedAdd = ecologicalStress*0.08 + conflictTendency*0.05` → `GENERIC_MOVEMENT_SPEED` modifier `UTD_SPEED` (ADDITION) if absent and `>0.01`
     - `followAdd = territorialPressure*8.0` → `GENERIC_FOLLOW_RANGE` modifier `UTD_FOLLOW` if absent and `>0.5`
     - If `modalSemantics.combativeIntensity > 0.4`: `applyModalCombatBoost` adds `UTD_MODAL_SPEED` (`scale*0.12`) and `UTD_MODAL_FOLLOW` (`scale*12.0`) where `scale=(ci-0.4)/0.6`; then if nearest player ≤24 blocks and `getTarget()==null` → `setTarget(nearest)`
     - `ENGAGE_COMBAT || conflictTendency > 0.55` → `setTarget(null)` + `moveTo(corridorTarget(…,20.0), 1.2)`
     - `environmentalStability > 0.7 && conflictTendency < 0.25` → `moveTo(fleeFromCorridor(…,16.0), 0.85)`
   - **Skipped:** `VillagerEntity`, and any mob with `getNavigation() == null`.
5. **Vanilla-AI relationship:** **Competes with / overrides** vanilla navigation and targeting. `getNavigation().startMovingTo(...)` is called on the mob every eligible pass (every 5 t), which can fight the vanilla AI's own navigation goal. `setTarget(null)` (flee branch) directly clears a vanilla target; `setTarget(nearest)` injects a target regardless of the vanilla targeting goal. Attribute modifiers are additive on top of vanilla base values (they do not replace them).
6. **Frequency / cost:** 1 `ChunkPos`-scoped AABB entity query per loaded candidate chunk every 5 ticks, then O(mobs in chunk) per-mob attribute lookups + navigation writes. The AABB spans full world height (`getBottomY()..getTopY()`), so the query itself is cheap in X/Z but covers the whole column.
7. **Persistence / lifecycle:** No persisted state. Attribute modifiers are `addTemporaryModifier` (cleared on world reload/death). UUIDs are fixed, so re-application updates the same modifier. `lovelayer(lovePlayer(null))` and `setBreedingAge` are entity-local.
8. **Tests / evidence:** Behaviour is `REGISTERED`; the actuator fires on the 5-tick schedule. **No mob-behaviour-coupling runtime evidence was produced in this audit** (headless: no live mob observation). Any prior live evidence would live in the road/ecology campaigns, which targeted terrain/regeneration, not mob behaviour.
9. **Risks / limitations:**
   - Ticks a **navigation write** onto every eligible animal/hostile every 5 t — potential goal conflict and continuous path recomputation (performance risk; see deliverable 07).
   - Branch order means the **first matching branch wins**; e.g. high `ecologicalStress` short-circuits migration/exploration tourism.
   - Modal branch is `INACTIVE` by default (`UTDConfig.modalEnabled = false`) → `modalSemantics == null` → no modal boost / no target injection in practice.
   - `setTarget(null)` and `setTarget(nearest)` ignore the vanilla targeting/aggression goals; may produce unnatural instant retargeting.
   - No hysteresis: a chunk sitting on a threshold (e.g. `ecologicalStress ≈ 0.65`) can flip flees/normal each pass.

---

## B. `VillageActuator` — villager-specific

**File:** `src/main/java/com/utdmod/field/VillageActuator.java` — `VERIFIED IN SOURCE`.

1. **Registered:** Yes.
2. **Reachable:** Yes (every 5 t, per loaded candidate chunk).
3. **Interpretation read:** `collapseTendency, recoveryState, settlementTendency, tradeTendency, migrationPressure, prosperityPotential, ecologicalStress, environmentalStability`, and `IntentType` (`COLLAPSE, RECOVER, CREATE_SETTLEMENT, INITIATE_TRADE`).
4. **Behaviour changed** (ordered; `COLLAPSE`/`INITIATE_TRADE`/migration/stress return early):
   - `COLLAPSE || collapseTendency > 0.7` → `setBreedingAge(6000)` + `getNavigation().stop()`
   - `RECOVER || recoveryState > 0.6` → reduce breeding age by 200
   - `CREATE_SETTLEMENT || settlementTendency > 0.55` → `setBreedingAge(0)`
   - `INITIATE_TRADE || tradeTendency > 0.5` → navigate to `corridorTarget(…,32.0)` at 0.85
   - `migrationPressure > 0.6 && prosperityPotential < 0.35` → `setBreedingAge(6000)` + navigate `corridorTarget(…,28.0)` at 0.9
   - `ecologicalStress > 0.65` → `getNavigation().stop()`
   - `prosperityPotential > 0.45 && environmentalStability > 0.4` → `setBreedingAge(0)`
5. **Vanilla-AI relationship:** Competes with villager breeding/navigation. **Explicitly does not call `restock()`** (documented in class javadoc) — vanilla workstation restock is preserved.
6. **Frequency / cost:** Same cadence; one `VillagerEntity` AABB query per chunk + per-villager writes.
7. **Persistence:** No persisted state; breeding age is entity-local.
8. **Evidence:** `REGISTERED`. Class documents a "D2 correction" (no restock). No runtime mob-observation evidence in this audit.
9. **Risks:** Same continuous-navigation concern. `getNavigation().stop()` every pass while `ecologicalStress > 0.65` will freeze villagers; `setBreedingAge(6000)` repeatedly is idempotent. Branch ordering (`trade` returns before `migration`).

---

## C. `TensionMobHooks` — DISABLED

**File:** `src/main/java/com/utdmod/event/TensionMobHooks.java` — `VERIFIED IN SOURCE`.

1. **Registered:** **No** — `// TensionMobHooks.register();` at `UTDMod.java:61` (with comment "Hostile pressure now driven by MobBehaviorActuator").
2. **Reachable:** **No** (INACTIVE).
3. **Would read:** chunk `ChunkState` (STRAINED/FRACTURED/DECOUPLED) at `ENTITY_LOAD`.
4. **Would change:** applies speed/follow attribute modifiers to `HostileEntity` on load, using **the same UUIDs** as `MobBehaviorActuator` (`…0001`, `…0002`).
5. **Vanilla-AI relationship:** attribute-only (additive).
6. **Frequency:** one-shot per `ENTITY_LOAD` (not per tick).
7. **Persistence:** modifier is `addTemporaryModifier`.
8. **Evidence:** `INACTIVE`.
9. **Risks:** If re-enabled while `MobBehaviorActuator` is active, both write the same UUID — consistent but redundant, and would double as two trigger paths. Being load-time, it would apply stale state (chunk state at load) rather than current semantics.

---

## D–F. The three `com.utdmod.ai` Goals — DEAD CODE

**Files:** `ai/TensionHostileEscalationGoal.java`, `ai/TensionEndermanBehaviorGoal.java`, `ai/WraithAvoidancePenaltyGoal.java` — `VERIFIED IN SOURCE`; a repository-wide grep finds **no** `goalSelector.add(...)` / `initGoals` reference to any of them (only their own declarations).

1. **Registered:** No — never attached to any entity.
2. **Reachable:** No (`INACTIVE` / dead code).
3. **Would read:** global `TensionManager.getTension()` (not per-chunk interpretation).
4. **Would change:** hostile escalation speed/attack cadence; enderman behaviour; wraith avoidance penalty.
5. **Vanilla-AI relationship:** would be a `Goal` inserted into a `GoalSelector` (complements/competes depending on priority).
6. **Frequency:** per-entity goal tick (vanilla cadence) if attached.
7. **Persistence:** `WraithAvoidancePenaltyGoal` has a `PENALTY_DURATION = 200` transient.
8. **Evidence:** none — `INACTIVE`.
9. **Risks:** `TensionHostileEscalationGoal` and `TensionEndermanBehaviorGoal` reference **removed in 1.20.4** APIs (`timeSinceIgnited`, `setAttackCooldown`) in comments — attaching them as-is would require porting. They also key off **global** tension, which is not the per-chunk model the rest of UTD uses.

---

## G. `TensionSpawnEcology` + `SpawnHelperMixin` — spawn + cull + load-time attributes

**Files:** `ecology/TensionSpawnEcology.java`, `mixin/SpawnHelperMixin.java` — `VERIFIED IN SOURCE`.

1. **Registered:** Yes — `TensionSpawnEcology.register()` in `UTDMod.onInitialize()`; registers `ServerEntityEvents.ENTITY_LOAD` and `ServerTickEvents.END_WORLD_TICK`.
2. **Reachable:** Yes.
3. **Interpretation read:** chunk `ChunkState` (via a `ThreadLocal<Deque<Context>>` pushed by the mixin into `SpawnHelper.spawnEntitiesInChunk`).
   - `STRAINED` → passive spawn modifier `0.65`, hostile modifier `1.40` (`1.55` at night)
   - `FRACTURED` → passive `0.30`, hostile `2.20` (`2.45` at night)
4. **Behaviour changed:** on `ENTITY_LOAD` — culls `PassiveEntity` via `mob.discard()` when passive modifier is low; applies `×1.15` speed to FRACTURED `MONSTER` `ENDERMAN`/`WITCH`; on `END_WORLD_TICK` every **220 ticks** spawns an extra pack (budget ≤6, p 0.18) of `WITCH`/`ENDERMAN`/`ZOMBIE`.
5. **Vanilla-AI relationship:** modifies spawn *acceptance* rather than AI; cull is a hard removal.
6. **Frequency / cost:** pack roll every 220 t per world; `ENTITY_LOAD` handler per entity load.
7. **Persistence:** none.
8. **Evidence:** `REGISTERED`; `SpawnHelperMixin` injects at HEAD/TAIL of `spawnEntitiesInChunk` (context only, no vanilla rate change).
9. **Risks:** entangling spawn-ecology with chunk `ChunkState` means **mob population** is a side effect of the field; the cull (`discard()`) is destructive and not reversible; the extra pack uses a fixed 220-tick period.

---

## H–J. Custom entities and their spawn triggers

**Files:** `core/TensionManager.java`, `core/TensionServerTick.java`, `entity/TensionWraithEntity.java`, `entity/TensionSerpentEntity.java`, `registry/ModEntities.java`, `registry/ModEntityAttributes.java` — `VERIFIED IN SOURCE`.

| Item | Finding |
|---|---|
| `tickWraithSpawns` | Every tick, per world. Counts wraiths. Cap = 5. `capMultiplier = 0.5^count`. For each non-STABLE loaded chunk with substrate state: `scaledProbability = 0.0002 * (t / CHUNK_STRAINED_THRESHOLD) * capMultiplier`; on success `triggerWraithEvent` (one per world per tick). |
| `triggerWraithEvent` | Finds the highest-tension loaded chunk above `WRAITH_AGGRESSION_THRESHOLD`; creates `TENSION_WRAITH` at surface, `refreshPositionAfterTeleport`, `spawnEntity`. Wraith attributes **are** registered. |
| `tickSerpentSpawns` | Every tick. Requires `globalTension ≥ SERPENT_SPAWN_THRESHOLD`; single-instance cap; `scaledProbability = 0.00005 * (t/threshold)`; spawns in overworld. |
| `triggerSerpentEvent` | Finds highest-tension **ocean** chunk above `SERPENT_SPAWN_THRESHOLD`; creates `TENSION_SERPENT`, `spawnEntity`. ⚠ **Serpent attributes are NOT registered** (`registerTensionSerpentAttributes()` is an empty stub; `FabricDefaultAttributeRegistry.register` is called only for the wraith). |
| `TensionWraithEntity` | Extends `HostileEntity`; reads `ChunkTensionData.getServerState(sw).getSubstrateState(chunkPos).getExternalInput()`; locks onto nearest player when `externalInput ≥ 0.05`; unlocks when dead or `>48` blocks. Goals: Swim, WanderAroundFar, LookAround, ActiveTargetGoal. **Reads raw field state directly** (not via interpretation). |
| `TensionSerpentEntity` | Extends `MobEntity`; `initGoals()` **empty**; custom `tick()` hunts a water-touching player within 48; attack cooldown 160–250 t; deals `0.70 × maxHealth` + Wither; discards if no target after 600 t. |

**Risks:**
- `TENSION_SERPENT` will be created and `spawnEntity`-ed despite no registered attributes — a spawn-time attribute lookup failure risk (`UNTESTED`; the serpent has never been confirmed spawning live in this audit).
- Both custom entities read **raw `SubstrateState`** (`externalInput` / tension) directly rather than the interpretation layer — a deviation from the actuator contract stated in `FieldActuatorRegistry`.
- Wraith lock-on keyed to `externalInput ≥ 0.05` is a hard threshold with no hysteresis.

---

## K. Terrain/habitat actuators (indirect mob relevance)

`ResourceRegenerationActuator`, `GrassWearActuator`, `SettlementStructureActuator`, `ParticleVisualActuator` do not touch mobs directly, but they **change the habitat** mobs live in (ore/crop/corridor/settlement/particle). They are audited in deliverables 05 and 07. `WeatherActuator` is registered but **skipped in `actuateAll`** and returns constant `NO_CHANGE`; world weather is applied by `RegionalWeatherCoordinator` instead.

---

## 6. Cross-cutting findings

1. **Two write paths to the same attribute UUIDs.** `MobBehaviorActuator` (per-tick) and `TensionMobHooks` (load-time, disabled) use the same UUIDs → enabling both targets the same modifiers.
2. **Interpretation-contract violation in custom entities.** Wraith/serpent read raw field state; the actuator contract says actuators consume only the interpretation bundle.
3. **No hysteresis in the mob layer.** Unlike `RegionalWeatherCoordinator` (explicit hysteresis bands) and `ChunkTensionData.calculateState` (STATE_HYSTERESIS), the mob branches use bare thresholds → oscillation risk.
4. **Continuous navigation writes.** Eligible mobs receive a navigation target every 5 t, risking vanilla-goal conflict and churn.
5. **Modal path inactive by default.** Combative-intensity aggression is dormant until `modalEnabled = true`.
6. **Dead AI goals.** Three `Goal` classes are unreferenced and two reference removed 1.20.4 APIs.

---

## 7. Classification summary (Section C)

| Implementation | Classification |
|---|---|
| `MobBehaviorActuator` | REGISTERED · runtime-reachable · VANILLA-AI COMPETING · no mob-coupling runtime evidence |
| `VillageActuator` | REGISTERED · runtime-reachable · VANILLA-AI COMPETING · no mob-coupling runtime evidence |
| `TensionMobHooks` | INACTIVE (registration disabled) |
| `TensionHostileEscalationGoal` | INACTIVE (dead code; references removed APIs) |
| `TensionEndermanBehaviorGoal` | INACTIVE (dead code; references removed APIs) |
| `WraithAvoidancePenaltyGoal` | INACTIVE (dead code) |
| `TensionSpawnEcology` + `SpawnHelperMixin` | REGISTERED · runtime-reachable |
| `tickWraithSpawns` / wraith | REGISTERED · runtime-reachable · RUNTIME-handled (attributes present) |
| `tickSerpentSpawns` / serpent | REGISTERED · runtime-reachable · ⚠ attributes NOT registered (UNTESTED) |
| Resource/Grass/Settlement/Particle/Weather actuators | REGISTERED · indirect mob relevance · weather effectively INACTIVE |
