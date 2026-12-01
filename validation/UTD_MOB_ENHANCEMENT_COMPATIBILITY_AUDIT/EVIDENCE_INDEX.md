# EVIDENCE_INDEX.md

Phase 2.0 — Third-Party Mob Enhancement Compatibility Audit.
This index lists the artifacts inspected, the evidence anchors, and the classification of each substantive finding, then concludes with the **Final Report** (direct answers to the five required questions).

Tag legend: `[VERIFIED]` (JAR/UTD source) · `[DOCUMENTED]` (authoritative docs/project memory) · `[INFERRED]` · `[UNTESTED]`.

---

## 1. Artifacts inspected (identity)

| Artifact | Path | SHA-256 | Size |
|----------|------|---------|------|
| MobAwareness JAR | `assets/mobawareness-1.20.4-fabric-1.0.0.jar` | `3f0d596d63f37f25a2c956bf580e2e6996256c8c8ffda62f3bda044ca99ed4bd` | 396,560 |
| Mob AI Tweaks JAR | `assets/mob-ai-tweaks-1.6.4-1.20.4.jar` | `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` | 363,773 |

Pre-existing extracted directories `assets/mobawareness-1.20.4-fabric-1.0.0/` and `assets/mob-ai-tweaks-1.6.4-1.20.4/` were inspected read-only and **not modified**. Decompilation output was written only to `/tmp` (read-only w.r.t. the repo). No mod was installed, copied into the instance, launched, or added as a dependency. `[VERIFIED]`

## 2. Evidence anchors — MobAwareness

| Finding | Class | Anchor |
|---------|-------|--------|
| id/version/license/entrypoints/deps | `[VERIFIED]` | `fabric.mod.json` (license `ARR`; depends `fabricloader >=0.19.3`, `minecraft 1.20.4`, `java >=17`; JiJ `jconfiglib-1.1.7.jar`) |
| Mixin set | `[VERIFIED]` | `mobawareness.mixins.json` (`LivingEntityMixin`, `MonsterGoalMixin`, `PlayerMixin`, `ServerPlayerGameModeMixin`) |
| Exact mixin targets/methods | `[VERIFIED]` | `mobawareness-1.20.4-common-common-refmap.json` |
| Goal injection into every `Monster` | `[VERIFIED]` | decompiled `dev/domkss/mobawareness/mixin/MonsterGoalMixin.java` (`@Inject` TAIL on `class_1308.<init>` → `goalSelector.add`) |
| Light-attraction goal parameters | `[VERIFIED]` | decompiled `goals/AttractedToArtificialLightGoal.java`; `config/ModConfig.java` |
| Sound-attraction goal/recorder | `[VERIFIED]` | decompiled `goals/AttractedToPlayerSoundGoal.java`, `sound/PlayerSoundHooks.java`, `sound/PlayerSoundTracker.java` |
| Base-raid goal parameters | `[VERIFIED]` | decompiled `goals/BaseRaidGoal.java`; `config/ModConfig.java` |
| Per-feature + per-mob config | `[VERIFIED]` | decompiled `config/ModConfig.java` (`*DisabledMobs` default `["minecraft:creeper"]`) |
| ARR redistribution/derivative restrictions | `[VERIFIED]` | `LICENSE` file in JAR |

## 3. Evidence anchors — Mob AI Tweaks

| Finding | Class | Anchor |
|---------|-------|--------|
| id/version/license/deps | `[VERIFIED]` | `fabric.mod.json` (license `MIT`; depends `fabricloader >=0.15.11`, `minecraft ~1.20.4`, `java >=17`, `fabric-api *`) |
| Mixin set (90 entries) | `[VERIFIED]` | `mob-ai-tweaks.mixins.json` |
| Exact mixin targets/methods | `[VERIFIED]` | `mob-ai-tweaks-refmap.json` |
| Villager goal injection | `[VERIFIED]` | `javap -v` + decompiled `VillagerEntityMixin` (overrides `method_5959`/`method_23733`; adds `VillagerEatItemToHealGoal` p2, `VillagerSpecificRoleGoal` p1) |
| LOS/follow-range rework | `[VERIFIED]` | decompiled `ActiveTargetGoalMixin` (`line_of_sight_rework`) |
| Movement/pathfinding rewrite | `[VERIFIED]` | decompiled `MoveControlMixin`; refmap (`class_1335` `method_6240`, `method_25946`) |
| Body-control change | `[VERIFIED]` | decompiled `BodyControlMixin` (`isMoving` → `original || entity.isUsingItem()`) |
| Zombie/skeleton goal edits | `[VERIFIED]` | refmap `AbstractZombieEntityMixin` (`class_1642 method_5959`), `AbstractSkeletonEntityMixin` (`class_1547 method_5959/method_7105`) |
| Flee suppression on sneak | `[VERIFIED]` | refmap `FleeEntityGoalMixin` (`class_1338 method_6264`); config key `sneak_to_approach_animals` |
| Config toggle set (default-on) | `[VERIFIED]` | decompiled `MobAITweaks` initializer (`config/mob-ai-tweaks/general_config.txt`, `getModConfigValue`) |

## 4. Evidence anchors — UTD (authority = current source)

| Finding | Class | Anchor |
|---------|-------|--------|
| Species set + exact `EntityType` matching | `[VERIFIED]` | [SpeciesConditioning.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/SpeciesConditioning.java) |
| Villager skip (ownership) | `[VERIFIED]` | [MobConditioningService.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java#L118-L122) |
| Attribute-modifier lifecycle (UUIDs, epsilon, removal) | `[VERIFIED]` | [MobConditioningService.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningService.java#L305-L332) |
| Navigation edge policy | `[VERIFIED]` | [MobConditioningEngine.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningEngine.java#L84-L97) |
| Hysteresis bands (`exit <= enter`, NaN) | `[VERIFIED]` | [ConditioningBand.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/ConditioningBand.java) |
| Opt-in switch (default false) | `[VERIFIED]` | [MobConditioningConfig.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/mob/MobConditioningConfig.java) |
| Thin actuator / vanilla-AI note | `[VERIFIED]` | [MobBehaviorActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/MobBehaviorActuator.java) |
| Villager owner (breeding age + nav) | `[VERIFIED]` | [VillageActuator.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/field/VillageActuator.java) |
| Five-tick cadence | `[VERIFIED]` | [TensionServerTick.java](file:///home/lenovo/Git/new_world/src/main/java/com/utdmod/core/TensionServerTick.java#L132-L134) → `actuateAll` L271 |
| UTD has no mob-AI mixin | `[VERIFIED]` | [utdmod.mixins.json](file:///home/lenovo/Git/new_world/src/main/resources/utdmod.mixins.json) |
| UTD dev environment (loader 0.15.10, fabric-api 0.92.1) | `[VERIFIED]` | [gradle.properties](file:///home/lenovo/Git/new_world/gradle.properties) |
| Inactive `com.utdmod.ai` goals | `[VERIFIED]` | grep: `TensionHostileEscalationGoal`/`TensionEndermanBehaviorGoal`/`WraithAvoidancePenaltyGoal` referenced only in their own files |

## 5. Classification counts

| Class | MobAwareness | Mob AI Tweaks | UTD |
|-------|--------------|---------------|-----|
| `[VERIFIED]` | identity, mixins, goals, config, licence | identity, mixins, config, targets | species, mechanisms, cadence |
| `[DOCUMENTED]` | — | — | project memory (instance path, protocol) |
| `[INFERRED]` | net runtime effect | movement-control interaction, attack-speed compounding | — |
| `[UNTESTED]` | all runtime behaviour, loader acceptance | all runtime behaviour, loader acceptance, villager-nav interaction | live MSPT |

---

# FINAL REPORT — direct answers

**1. Which mod is the better complement to UTD?**
**Mob AI Tweaks.** It is MIT-licensed, adds no competing reactive AI, adds no new persistent global state, does not touch UTD's owned attribute/UUID space, and its overlaps are mostly in layers UTD does not own — and its one direct conflict (villager navigation) is disableable species-scoped. Adoption is still conditional on individual live tests and on disabling `villagers_eat_food`/`villagers_have_special_roles`. `[VERIFIED]` mechanisms / `[INFERRED]` suitability.

**2. Which mod presents the greater risk of conflicting with UTD?**
**MobAwareness.** Exact mechanism: `MonsterGoalMixin` injects new goals into every `Monster` at the tail of the vanilla constructor (`GoalSelector.add`), and those goals repath continuously (every ~20 ticks), which defeats UTD's edge/idle-only navigation policy and can overwrite UTD corridor targets — i.e. a competing AI layer over a vanilla-AI-authoritative system. It also declares a loader floor (`>=0.19.3`) far above UTD's (`0.15.10`) and is ARR-licensed. `[VERIFIED]`

**3. Can either be used without changing UTD's architecture?**
Mob AI Tweaks — **potentially yes**, with the villager toggles disabled and the loader floor satisfied; UTD source/tests/config/Gradle would not need changing. `[INFERRED]` → runtime `[UNTESTED]`.
MobAwareness — **no**; keeping its features on introduces goal injection and continuous navigation writes that contradict the vanilla-AI-authoritative constraint; turning its features off is equivalent to not adopting it. `[VERIFIED]`

**4. Should they be tested individually before testing them together?**
**Yes.** Test order: L0 (UTD alone) → L1/L2 (UTD + Mob AI Tweaks) → L3/L4 (UTD + MobAwareness) → L5 (both) only if each predecessor passes. Two unknown goal/navigation writers together make any anomaly un-attributable. `[INFERRED]`

**5. What exact live tests must pass before adoption?**
Gate tests G-01..G-05 (loader/dependency/mixin/startup/load-order), UTD-invariant tests **I-01..I-08** (target authority, attribute-modifier lifecycle, navigation edge policy, hysteresis, five-tick cadence, villager ownership, observational-only telemetry, no stale state), behavioural observations B-01..B-07, performance P-01..P-04, and persistence S-01..S-03 — exactly as specified in [LIVE_COMPATIBILITY_TEST_PLAN.md](file:///home/lenovo/Git/new_world/validation/UTD_MOB_ENHANCEMENT_COMPATIBILITY_AUDIT/LIVE_COMPATIBILITY_TEST_PLAN.md). Decisive: I-03 (navigation writes) and I-06 (villager ownership). `[UNTESTED]`

---

## Recommendation recap

**Defer adoption pending individual live tests; the only candidate to advance is Mob AI Tweaks, with villager toggles disabled. Do not adopt MobAwareness.** No mod was installed, copied, launched, or added as a dependency; no UTD source, test, config, or Gradle file was modified; no code was copied from either mod.
