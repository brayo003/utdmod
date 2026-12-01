# MOB_AI_TWEAKS_IMPLEMENTATION_AUDIT.md

**Artifact:** `mob-ai-tweaks-1.6.4-1.20.4.jar`
**SHA-256:** `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3`
Method of inspection: `fabric.mod.json`, `mob-ai-tweaks.mixins.json`, refmap (`mob-ai-tweaks-refmap.json`), `javap -v`, `MobAITweaks` initializer, and read-only CFR 0.2.1 decompilation.

Tag legend: `[VERIFIED]` (from JAR/UTD source) · `[DOCUMENTED]` · `[INFERRED]` · `[UNTESTED]` (needs a live session).

---

## 1. Mixin surface

`mob-ai-tweaks.mixins.json`: `required=true`, `compatibilityLevel=JAVA_17`, package `com.notunanancyowen.mixin`, **14 client** mixins and **~76 common** mixins. `[VERIFIED]`
Common mixins (full list) `[VERIFIED]`: `AbstractSkeletonEntityMixin, AbstractZombieEntityMixin, ActiveTargetGoalMixin, AllayEntityMixin, BlazeEntityMixin, BlazeShootGoalMixin, BoatEntityAccessor, BodyControlMixin, ChickenEntityMixin, CompassItemMixin, CreeperEntityMixin, CrossbowItemMixin, DragonFireballEntityMixin, DrownedAttackGoalMixin, DrownedEntityMixin, DrownedTridentAttackGoalMixin, ElderGuardianEntityMixin, EnderDragon* (ChargePlayer/Fight/Flaming/HoldPattern/LandingApproach/SitAttack/StrafePlayer/TakeOff), EndermanEntityMixin, EvokerEntityMixin, FireChargeItemMixin, FishingBobberEntityMixin, FleeEntityGoalMixin, FlintAndSteelItemMixin, GhastEntityMixin, GhastShootGoalMixin, GuardianBeamAttackGoalMixin, HostileEntityMixin, HuskEntityMixin, IllagerEntityMixin, IronGolemEntityMixin, MagmaCubeEntityMixin, MeleeAttackGoalMixin, MoveControlMixin, PersistentProjectileEntityMixin, PhantomEntityMixin, PiglinBrainMixin, PiglinEntityMixin, PillagerEntityMixin, RangedAttackGoalMixin, RangedBowAttackGoalMixin, RangedCrossbowAttackGoalMixin, RangedCrossbowAttackTaskMixin, RavagerEntityMixin, ShulkerBulletEntityMixin, SkeletonEntityMixin, SkeletonHorseEntityMixin, SkeletonTrapMixin, SmallFireballEntityMixin, SnifferEntityMixin, SnowGolemEntityMixin, SpiderEntityMixin, StrayEntityMixin, TridentEntityMixin, TridentItemMixin, VexEntityMixin, VillagerEntityMixin, WardenEntityMixin, WardenSonicBoomTask, WitherEntityMixin, WitherSkeletonEntityMixin, WitherSkullEntityMixin, ZombieHorseEntityMixin, ZombieVillagerEntityMixin, ZombifiedPiglinEntityMixin`.
Client mixins `[VERIFIED]`: `AllayEntityModelMixin, DrownedEntityModelMixin, DrownedEntityRendererMixin, FireworkRocketEntityRendererMixin, FishingBobberEntityRendererMixin, GhastEntityRendererMixin, IllagerEntityModelMixin, LivingEntityRendererMixin, PiglinEntityModelMixin, ShulkerBulletEntityRendererMixin, SkeletonEntityModelMixin, WitherEntityModelMixin, WitherEntityRendererMixin, ZombieVillagerEntityModelMixin`.

No access widener declared; no bundled (JiJ) libraries declared. `[VERIFIED]`

### 1.1 Refmap-verified injection targets (mappings: named → intermediary) `[VERIFIED]`

| Mixin | Vanilla target | Members |
|-------|----------------|---------|
| `MeleeAttackGoalMixin` | `class_1366` `MeleeAttackGoal` | `resetCooldown`→`method_28346`, `shouldContinue`→`method_6266`, `start`→`method_6269`, `tick`→`method_6268` |
| `MoveControlMixin` | `class_1335` `MoveControl` | `tick`→`method_6240`, `isPosWalkable`→`method_25946`; plus shadow hooks on `class_1308` `setForwardSpeed`→`method_5930`, `setMovementSpeed`→`method_6125`, `setSidewaysSpeed`→`method_5938` |
| `BodyControlMixin` | `class_1330` `BodyControl` | `isMoving`→`method_20247` |
| `ActiveTargetGoalMixin` | `class_1400` `ActiveTargetGoal` (extends `class_1405`) | `canStart`→`method_6264` |
| `FleeEntityGoalMixin` | `class_1338` `FleeEntityGoal` | `canStart`→`method_6264` |
| `AbstractZombieEntityMixin` | `class_1642` `ZombieEntity` | `initGoals`→`method_5959`, `initialize`→`method_5943`, `tickMovement`→`method_6007` |
| `AbstractSkeletonEntityMixin` | `class_1547` `AbstractSkeletonEntity` | `initGoals`→`method_5959`, `initialize`→`method_5943`, `readCustomDataFromNbt`→`method_5749`, `shootAt`→`method_7105`, `tickMovement`→`method_6007` |
| `HostileEntityMixin` | `class_1588` `Monster` | `tickMovement`→`method_6007` |
| `ChickenEntityMixin` | `class_1428` `ChickenEntity` | `initGoals`→`method_5959` |
| `VillagerEntityMixin` | `class_1646` `VillagerEntity` (mixin extends `class_3988`) | overrides inherited `method_5959` (initGoals) and `method_23733` (death/reward) |

### 1.2 Injection style note — `VillagerEntityMixin`

`javap -v` shows `VillagerEntityMixin` is `@Mixin(class_1646)`, **extends `net.minecraft.class_3988` (the vanilla superclass)** and **overrides** `method_5959()` and `method_23733()` directly (each calling `super.…`). This is the Mixin "extend-superclass-and-override" pattern rather than an `@Inject`; there is **no `VillagerEntityMixin` entry in the refmap** because the overrides are written against intermediary names. Decompiled body: `[VERIFIED]`

```java
protected void method_5959() {                       // initGoals
    super.method_5959();
    if (MobAITweaks.getModConfigValue("villagers_eat_food"))
        this.field_6201.method_6277(2, new VillagerEatItemToHealGoal(this));
    if (MobAITweaks.getModConfigValue("villagers_have_special_roles"))
        this.field_6201.method_6277(1, new VillagerSpecificRoleGoal(this, 32));
}
protected void method_23733(class_1309 adversary) {  // death/loot hook
    super.method_23733(adversary);
    if (MobAITweaks.getModConfigValue("pillagers_eat_food") && adversary instanceof class_1604)
        /* copies killed pillager inventory into the villager */
}
```

`field_6201` = `goalSelector`, `method_6277` = `GoalSelector.add(priority, goal)`. **This injects two new goals into villagers' vanilla goal selector.** `[VERIFIED]`

---

## 2. Behaviour-by-behaviour modifications

### 2.1 Zombies
- `AbstractZombieEntityMixin` (`class_1642`): `initGoals` injection → `addNewAttacks` (config `…`) which adds a `HostileMobRandomlySitDownGoal` at **priority 10**, plus `disableAIWhenSitting`; `initialize` → config `zombie_dads_from_bedrock` (spawn-behaviour); `tickMovement` hook. `[VERIFIED]`
- Variant mixins: `HuskEntityMixin`, `ZombifiedPiglinEntityMixin`, `ZombieVillagerEntityMixin`, `DrownedEntityMixin`/`DrownedAttackGoalMixin`/`DrownedTridentAttackGoalMixin`, `ZombieHorseEntityMixin`. `[VERIFIED]`
- Config keys observed: `hostile_mobs_can_sit`, `zombie_dads_from_bedrock` (both default `true`). `[VERIFIED]`

### 2.2 Skeletons
- `AbstractSkeletonEntityMixin` (`class_1547`): `initGoals` → bow/gun goal changes; `shootAt` → aiming fix; `initialize`/`readCustomDataFromNbt` → variant/persistence; `tickMovement` hook. `[VERIFIED]`
- `SkeletonEntityMixin` (`class_1613`): skeleton horsemen, special attacks, conversion to wither skeleton; `StrayEntityMixin`, `WitherSkeletonEntityMixin`, `SkeletonHorseEntityMixin`, `SkeletonTrapMixin`. `[VERIFIED]`

### 2.3 Passive animals
- `ChickenEntityMixin` (`class_1428`): `initGoals` → config `chickens_flee_from_mobs` (adds `FleeEntityGoal`s) + feather shedding. `[VERIFIED]`
- `FleeEntityGoalMixin` (`class_1338`): `canStart` `@ModifyReturnValue` → config `sneak_to_approach_animals` (`dontFlee`) — a **sneaking player no longer triggers fleeing**. This affects all `FleeEntityGoal` users (cow/sheep/pig/chicken/rabbit, etc.). `[VERIFIED]`
- `AllayEntityMixin`, `SnifferEntityMixin` also present. `[VERIFIED]`

### 2.4 Villagers
- `VillagerEntityMixin` (see §1.2): injects `VillagerEatItemToHealGoal` (priority **2**) and `VillagerSpecificRoleGoal` (priority **1**), gated by `villagers_eat_food` and `villagers_have_special_roles`; plus a pillager-inventory loot hook. `[VERIFIED]`

### 2.5 Navigation and pathfinding
- `MoveControlMixin` (`class_1335`): `tick` and `isPosWalkable` hook, plus shadow access to `MobEntity.setForwardSpeed/setMovementSpeed/setSidewaysSpeed`; behaviour includes `ignoreBlockedPathWhenStrafing`, `strafeMovementFix` (reflects over enum constants), `keepMovingForward`, `stopSidewaysMovement`, `jumpMotionFix`, `walkableCheckFix` — a **deep movement/pathfinding rewrite** at the `MoveControl` layer. `[VERIFIED]`
- `BodyControlMixin` (`class_1330`): `isMoving` `@ModifyReturnValue` → `original || entity.isUsingItem()` (using an item counts as "moving"). `[VERIFIED]`
- Refmap member names for the above are listed in §1.1. `[VERIFIED]`

### 2.6 Target selection
- `ActiveTargetGoalMixin` (`class_1400`): `canStart` `@ModifyReturnValue` → `lineOfSight` rework (config `line_of_sight_rework`, default `true`). It recomputes the effective follow range: divides by `4` if the target is invisible (`method_5767`), `3` if glowing (`method_20448`), `2` if sneaking (`method_5715`); divides by `3` under slowness (`class_1294.field_5919`) or multiplies by `0.8` under speed (`field_5916`); then requires the distance to be within the (adjusted) range unless the target is already aggroed or has an attack cooldown. `[VERIFIED]`

### 2.7 Combat and line-of-sight
- `MeleeAttackGoalMixin` (`class_1366`): `tick` keep-attacking within 10 blocks; `jumpToReachTarget` (config `melee_mobs_jump_to_reach`); `resetCooldown` (`method_28346`); attack-cooldown resets influenced by attack-speed modifiers (fatigue/haste). `[VERIFIED]`
- Ranged: `RangedAttackGoalMixin`, `RangedBowAttackGoalMixin`, `RangedCrossbowAttackGoalMixin`, `RangedCrossbowAttackTaskMixin`, `BlazeShootGoalMixin`, `GhastShootGoalMixin`, `GuardianBeamAttackGoalMixin`, `DrownedAttackGoalMixin`; projectile mixins `PersistentProjectileEntityMixin`, `ShulkerBulletEntityMixin`, `WitherSkullEntityMixin`, `SmallFireballEntityMixin`, `DragonFireballEntityMixin`, `TridentEntityMixin`. `[VERIFIED]`
- `HostileEntityMixin` (`class_1588`): `tickMovement` → `getOut` (burn/freeze particles; config `hostile_mobs_can_escape_boats`). `[VERIFIED]`

### 2.8 Goal priorities and scheduling
- MAT both **adds** goals (villager, zombie sit, skeleton bow, chicken flee) **and rewrites** existing goal computation (`ActiveTargetGoal.canStart`, `MeleeAttackGoal.tick/shouldContinue`, `FleeEntityGoal.canStart`, `MoveControl.tick`, `BodyControl.isMoving`). Scheduling for the injected goals uses fixed vanilla priorities (villager 1/2; zombie sit 10). `[VERIFIED]`

### 2.9 Attribute modifications
Refmap/bytecode show attribute manipulation in: `DragonFireballEntityMixin`, `ElderGuardianEntityMixin`, `LivingEntityRendererMixin`, `SnowGolemEntityMixin`, `WitherEntityMixin`. None of these are UTD-conditioned species (cow/sheep/pig/zombie/skeleton). `[VERIFIED]`
MAT's melee/attack-speed interaction reads Haste/Slowness effects; UTD adds temporary `GENERIC_ATTACK_SPEED` modifiers to skeletons — the two interact additively (see matrix). `[INFERRED]`

---

## 3. Configuration surface

`MobAITweaks` (main initializer) manages `config/mob-ai-tweaks/general_config.txt` with ~70 boolean toggles (all default `true` unless numeric), read via `getModConfigValue(name)` which returns `true` unless the key is present-and-false in a `disabledFeatures` set. It also registers a game rule `crazyMobs`. `[VERIFIED]`
Representative toggles relevant to UTD overlap `[VERIFIED]`: `line_of_sight_rework`, `melee_mobs_jump_to_reach`, `sneak_to_approach_animals`, `chickens_flee_from_mobs`, `villagers_eat_food`, `villagers_have_special_roles`, `hostile_mobs_can_sit`, `ranged_mobs_reposition`, `bosses_enrage`, `zombie_dads_from_bedrock`, `hostile_mobs_can_escape_boats`.

Because every toggle defaults to **on**, "install and forget" enables the maximum behavioural change set. Individual toggles can disable individual overlapping behaviours, but the file is global (not per-entity-instance) and there is no per-species scoping beyond the toggles that are inherently species-specific (e.g. `villagers_*`, `chickens_*`). `[VERIFIED]`

---

## 4. Overlap with the actual UTD implementation

UTD conditioned species and mechanisms (authority = current source) `[VERIFIED]`:
- Species: `COW`, `SHEEP`, `PIG` (passive group → navigation only), `ZOMBIE` (movement-speed modifier), `SKELETON` (attack-speed modifier), `VILLAGER` (excluded from the General Mobs layer; owned by `VillageActuator`).
- Mechanism: bounded temporary attribute modifiers with fixed UUIDs + `1e-6` epsilon, edge-triggered/idle-only navigation writes, breeding-cooldown lift only; **never** adds goals, set targets, or clears targets.

Every MAT modification that touches a UTD-conditioned species or the same shared subsystems:

| MAT mixin | Overlapping UTD element | Nature |
|-----------|-------------------------|--------|
| `AbstractZombieEntityMixin.initGoals` (adds sit goal p10) | UTD `ZOMBIE` movement-speed conditioning | Both influence zombie behaviour; MAT adds a goal, UTD adds an attribute modifier. Different layers, same entity. `[VERIFIED]` |
| `AbstractSkeletonEntityMixin.initGoals` / `shootAt` | UTD `SKELETON` attack-speed conditioning | Same entity; MAT changes bow/shoot goals, UTD changes attack-speed attribute. Additive interaction. `[VERIFIED]` |
| `ActiveTargetGoalMixin.canStart` (`line_of_sight_rework`, uses follow range) | UTD `GENERIC_FOLLOW_RANGE` modifier (+ up to 12) on zombies/skeletons | Both affect effective target range on the same entities, through different mechanisms (MAT recomputes `getFollowRange()` inside the goal; UTD raises the attribute that `getFollowRange()` reads). `[VERIFIED]` |
| `MeleeAttackGoalMixin` (attack cooldown vs Haste/Slowness) | UTD skeleton `GENERIC_ATTACK_SPEED` modifier (+ up to 0.5) | Additive; MAT's attack cadence reads attack speed that UTD modifies. `[INFERRED]` |
| `MoveControlMixin.tick` / `isPosWalkable` / speed setters | UTD navigation writes (`navigation.startMovingTo`) for passives + hostiles | MAT rewrites how movement control consumes navigation; UTD issues navigation targets. Possible movement-quality interaction, not a direct write conflict. `[INFERRED]` |
| `BodyControlMixin.isMoving` | Affects whether a mob is deemed "moving" | Could interact with any system that inspects body movement; UTD does not read `BodyControl.isMoving`. `[INFERRED]` |
| `FleeEntityGoalMixin.canStart` (`sneak_to_approach_animals`) | UTD passive `BAND_AVOID`/flee navigation | Both govern fleeing for passives (cow/sheep/pig). MAT suppresses flee when the player sneaks; UTD triggers flee from substrate stress. Competing intent. `[VERIFIED]` |
| `VillagerEntityMixin` (2 injected goals) | UTD `VillageActuator` (sole villager owner; sets breeding age + `navigation.stop()/startMovingTo`) | Both write villager navigation: MAT's goals move villagers, VillageActuator also starts/stops navigation. `[VERIFIED]` |
| `ChickenEntityMixin` | none (chicken not conditioned by UTD) | Complementary. `[VERIFIED]` |
| attribute mixins (DragonFireball/ElderGuardian/SnowGolem/Wither/LivingEntityRenderer) | none of UTD's species | Complementary. `[VERIFIED]` |

---

## 5. Verdict (Mob AI Tweaks)

- Mechanism: **~76 server-side mixins** spanning goal injection, target/LOS rework, melee, flee, movement/pathfinding, body control, projectiles, and attributes for a very broad set of mobs; villager goal injection is explicit. `[VERIFIED]`
- Overlaps UTD on `ZOMBIE`, `SKELETON`, `VILLAGER`, passive flee behaviour, follow/target range semantics, attack-speed semantics, and movement control. `[VERIFIED]`
- Nearly all overlaps are in layers UTD does **not** own (goals, movement control) rather than in UTD's owned mechanism (attribute modifiers + edge navigation writes), so the collision is *co-influence* rather than *direct conflicting writes* — except villager navigation, which both parties write. `[VERIFIED]` shift `[INFERRED]`
- Licence MIT; config is broad and defaults-on. `[VERIFIED]`
- Loader floor `>=0.15.11` is one patch above UTD's declared `0.15.10`. `[VERIFIED]`
- Runtime behaviour under UTD: `[UNTESTED]`.
