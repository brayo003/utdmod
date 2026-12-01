# UTD_OVERLAP_AND_CONFLICT_MATRIX.md

Authority for the UTD side is the **current source** (not any earlier report), specifically:
- [MobConditioningService.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java)
- [MobConditioningEngine.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningEngine.java)
- [SpeciesConditioning.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/SpeciesConditioning.java)
- [MobConditioningConfig.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningConfig.java)
- [ConditioningBand.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/ConditioningBand.java)
- [MobBehaviorActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/MobBehaviorActuator.java)
- [VillageActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java)
- [TensionServerTick.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java) (5-tick cadence: `tickCounter % 5 == 0` at L133 → `FieldActuatorRegistry.actuateAll` at L271)
- [utdmod.mixins.json](file:///home/lenovo/Git/new_world/src/main/resources/utdmod.mixins.json) (UTD's only mixin is `SpawnHelperMixin` — no mob-AI mixins)

Classification: **C** = complementary · **O** = overlapping · **X** = conflicting · **?** = unknown (needs runtime).

Tag legend: `[VERIFIED]` (JAR/UTD source) · `[DOCUMENTED]` · `[INFERRED]` · `[UNTESTED]`.

---

## 1. UTD conditioning contract (the invariants a third-party mod can perturb)

| Invariant | Where | Tag |
|-----------|-------|-----|
| Five-tick cadence — conditioning runs only inside the `tickCounter % 5 == 0` substrate step | `TensionServerTick` L133/L271 | `[VERIFIED]` |
| Hysteresis — every band has `exit <= enter`; NaN retains state | `ConditioningBand` | `[VERIFIED]` |
| Attribute-modifier lifecycle — fixed UUIDs, `ADDITION`, `1e-6` epsilon, explicit removal when value ≤ 0 / on recovery; temporary only | `MobConditioningService.setModifier` | `[VERIFIED]` |
| Navigation edge policy — write only when newly engaged **or** vanilla navigation `isIdle()`; never chase an in-progress path | `shouldWriteNavigation(newlyEngaged, engaged, navigationIdle)` | `[VERIFIED]` |
| Vanilla-target authority — never `setTarget(null)` / `setTarget(player)`; never add/clear goals | `MobBehaviorActuator` javadoc + service | `[VERIFIED]` |
| Villager ownership — the General Mobs layer **skips** `Group.VILLAGER`; villagers are owned by `VillageActuator` | `MobConditioningService` L120-121 | `[VERIFIED]` |
| Opt-in switch — `mob_conditioning_enabled` default **false** | `MobConditioningConfig` | `[VERIFIED]` |

---

## 2. MobAwareness × UTD

| # | UTD element | MobAwareness element | Class | Rationale | Tag |
|---|-------------|----------------------|-------|-----------|-----|
| M1 | Vanilla-AI-authoritative; never adds goals | Injects 3 goals into every `Monster` ctor | **X** | `MonsterGoalMixin` `@Inject` TAIL on `class_1308.<init>` → `goalSelector.add(...)`. Adds a competing AI layer UTD does not arbitrate. | `[VERIFIED]` |
| M2 | Edge/idle-only navigation writes (`shouldWriteNavigation`) | Goals repath on their own timers (light goal every 20 t, search every 40 t) | **X** | Continuous repathing keeps vanilla navigation non-idle, so UTD's `isIdle()` eligibility rarely holds; MobAwareness may also overwrite a UTD corridor target. | `[VERIFIED]` |
| M3 | ZOMBIE conditioned (movement speed) | Light/sound/base goals apply to zombies | **O** | Same entity, different layers (goal vs attribute). Competing movement intent. | `[VERIFIED]` |
| M4 | SKELETON conditioned (attack speed) | Light/sound/base goals apply to skeletons | **O** | Same entity, different layers. | `[VERIFIED]` |
| M5 | 5-tick bounded pass | MobAwareness goals tick every vanilla tick | **O** | Different cadence; no shared counter, but both act on the same mobs between UTD passes. | `[VERIFIED]` |
| M6 | Bounded attribute modifiers (temporary, fixed UUIDs) | MobAwareness does not touch attributes; it moves mobs via goals | **C** (no attribute collision) | UTD's attribute lifecycle is not disturbed. | `[VERIFIED]` |
| M7 | COW/SHEEP/PIG conditioned (navigation) | MobAwareness targets `Monster` only | **C** | No interaction on passives. | `[VERIFIED]` |
| M8 | Villager owned by `VillageActuator` | MobAwareness does not affect villagers | **C** | No villager interaction. | `[VERIFIED]` |
| M9 | Persistence/telemetry purely observational | MobAwareness keeps a per-dimension sound ring buffer (in-memory singleton) | **C** (no NBT) | No persistence conflict; but a global singleton is new shared state. | `[VERIFIED]` |
| M10 | Loader `0.15.10` declared | Requires loader `>=0.19.3` | **X** (load-time) | Fabric would refuse to load if runtime loader < 0.19.3. | `[VERIFIED]` declaration / `[UNTESTED]` runtime |
| M11 | No mob-AI mixins | Mixes `class_1308/1309/1657/3225` | **O** | Mixin targets are disjoint from UTD's single `SpawnHelperMixin`, but both affect mob lifecycle. | `[VERIFIED]` |
| M12 | — | Combined outcome under UTD | **?** | Net behavioural effect cannot be established statically. | `[UNTESTED]` |

**MobAwareness headline conflicts:** M1 (goal injection) and M2 (continuous navigation write) are the exact mechanisms that can undermine UTD's vanilla-AI-authoritative design. M10 is a load-time blocker at the declared loader.

---

## 3. Mob AI Tweaks × UTD

| # | UTD element | Mob AI Tweaks element | Class | Rationale | Tag |
|---|-------------|----------------------|-------|-----------|-----|
| T1 | ZOMBIE movement-speed modifier | `AbstractZombieEntityMixin.initGoals` adds sit goal (p10) | **O** | Same entity; MAT adds a goal, UTD adds a modifier. Different layers. | `[VERIFIED]` |
| T2 | SKELETON attack-speed modifier | `AbstractSkeletonEntityMixin.initGoals/shootAt` | **O** | Same entity; MAT changes bow/shoot goals; UTD changes attack-speed attribute (additive). | `[VERIFIED]` |
| T3 | `GENERIC_FOLLOW_RANGE` modifier (+≤12) on hostiles | `ActiveTargetGoalMixin.canStart` recomputes follow range (×¼/⅓/½ by target state; ± speed effects) | **O** | Both alter effective targeting range on the same mobs via different mechanisms; MAT reads the value UTD raises. Compounded, not contradictory. | `[VERIFIED]` |
| T4 | SKELETON attack-speed modifier | `MeleeAttackGoalMixin` cooldown vs Haste/Slowness | **O** | Ranged-skeleton edge case; attack cadence reads attack speed. | `[INFERRED]` |
| T5 | Edge/idle-only navigation writes | `MoveControlMixin.tick/isPosWalkable` + speed setters (deep movement rewrite) | **O** | MAT changes how movement control consumes navigation; UTD supplies navigation targets. No direct write conflict, but movement-quality interaction. | `[INFERRED]` |
| T6 | Passive flee navigation (BAND_AVOID) for cow/sheep/pig | `FleeEntityGoalMixin.canStart` `sneak_to_approach_animals` | **O** | MAT suppresses flee while the player sneaks; UTD triggers flee from substrate stress → competing flee intent for passives. | `[VERIFIED]` |
| T7 | Villager owned by `VillageActuator` (sets breeding age + `navigation.stop()/startMovingTo`) | `VillagerEntityMixin` injects 2 goals (p1, p2) that move villagers | **X** | **Both write villager navigation** without coordination: `VillageActuator` stops/starts villager navigation; MAT's `VillagerSpecificRoleGoal`/`VillagerEatItemToHealGoal` also drive villager movement. This is the single clearest direct conflict. | `[VERIFIED]` |
| T8 | COW/SHEEP/PIG conditioned | `ChickenEntityMixin` (chicken, not conditioned) | **C** | Chicken is outside UTD's species set. | `[VERIFIED]` |
| T9 | Bounded attribute modifiers on cow/sheep/pig/zombie/skeleton | Attributes touched in DragonFireball/ElderGuardian/SnowGolem/Wither/LivingEntityRenderer mixins | **C** | None are UTD species; also UTD uses temporary `ADDITION` modifiers with fixed UUIDs, MAT uses base-value/other edits → no UUID collision. | `[VERIFIED]` |
| T10 | No mob-AI mixin | ~76 mob mixins | **O** | Disjoint targets from `SpawnHelperMixin`; broad behavioural surface overlaps UTD's species. | `[VERIFIED]` |
| T11 | 5-tick cadence | MAT runs on vanilla ticks and goal ticks | **O** | Different cadence; co-influence between UTD passes. | `[VERIFIED]` |
| T12 | Loader `0.15.10` declared | Requires loader `>=0.15.11`; requires `fabric-api` | **X** (load-time) / **C** (fabric-api present) | Loader floor is one patch above UTD's declared loader; fabric-api `0.92.1+1.20.4` satisfies MAT's `fabric-api: *`. | `[VERIFIED]` declaration / `[UNTESTED]` runtime |
| T13 | — | Combined outcome under UTD | **?** | Net behavioural effect cannot be established statically. | `[UNTESTED]` |

**Mob AI Tweaks headline concerns:** T7 (villager navigation double-write) is the clearest conflict; T3/T4 (range/attack-speed compounding) and T5 (movement-control interaction) are the main overlaps; T12 is a load-time gate.

---

## 4. Cross-cutting comparison

| Criterion | MobAwareness | Mob AI Tweaks |
|-----------|--------------|---------------|
| Adds goals to UTD species? | yes (all `Monster`) `[VERIFIED]` | yes (zombie sit; skeleton bow; villager roles) `[VERIFIED]` |
| Adds a **new** AI layer vs edits vanilla? | new goal layer `[VERIFIED]` | new goals **and** edits to vanilla goal/movement logic `[VERIFIED]` |
| Writes mob navigation continuously? | yes (repath 20 t) `[VERIFIED]` | yes (movement-control + villager/animal goals) `[VERIFIED]` |
| Touches UTD-owned attributes/UUIDs? | no `[VERIFIED]` | no (non-UTD species only) `[VERIFIED]` |
| Writes villager navigation (UTD-owned)? | no `[VERIFIED]` | yes `[VERIFIED]` |
| Global in-memory state added? | yes (sound tracker singleton) `[VERIFIED]` | no notable `[VERIFIED]` |
| Loader floor vs UTD `0.15.10` | `>=0.19.3` (far above) `[VERIFIED]` | `>=0.15.11` (just above) `[VERIFIED]` |
| Licence | ARR (no reuse) `[VERIFIED]` | MIT `[VERIFIED]` |
| Config granularity | per-feature + per-mob disable `[VERIFIED]` | ~70 file toggles, default-on `[VERIFIED]` |
| Disable UTD-species overlap only? | partially (per-mob lists) `[VERIFIED]` | yes (species-scoped toggles) `[VERIFIED]` |

---

## 5. Classification summary

| Relationship | MobAwareness | Mob AI Tweaks |
|--------------|--------------|---------------|
| **Complementary** (feature UTD lacks) | sound-driven investigation; artificial-light attraction; base raid; player-action-reactiveness | chicken flee; feather shedding; boss/enraged-with reworks; broad vanilla-AI quality |
| **Overlapping** (both influence same entity/behaviour) | zombie & skeleton movement (goal vs attribute); 5-tick vs per-tick cadence | zombie/skeleton goal co-influence; follow-range compounding; attack-speed co-influence; movement-control interaction; passive flee |
| **Conflicting** (competing navigation/target/attribute/goal/state writes) | goal injection (M1) + continuous navigation repathing (M2) vs UTD's edge/idle navigation policy | villager navigation double-write (T7) vs `VillageActuator` sole-ownership |
| **Unknown** (statically undecidable) | net combined behaviour; effect on UTD's 5-tick conditioning efficacy | net combined behaviour; whether movement-control rewrite masks UTD navigation targets |
