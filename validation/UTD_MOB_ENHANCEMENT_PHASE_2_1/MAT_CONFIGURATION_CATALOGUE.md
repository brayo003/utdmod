# MAT Configuration Catalogue — Phase 2.1

Audit of the exact downloaded artifact:
`/home/lenovo/Git/new_world/assets/mob-ai-tweaks-1.6.4-1.20.4.jar`
SHA-256 `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` (363,773 bytes).

All keys below are **directly extracted** from the artifact; none are invented. Evidence is the exact class/resource in which the literal key string appears (via `javap -p -c` / class-string search over a read-only extraction).

---

## 1. Configuration mechanism (direct evidence)

| Item | Finding | Evidence |
|---|---|---|
| Config file | `config/mob-ai-tweaks/general_config.txt` | String constant `mob-ai-tweaks/general_config.txt` in `com.notunanancyowen.MobAITweaks` (`javap -p -c`) |
| Value read | `getModConfigValue(String key) → boolean`; **returns `true` unless the key is present AND set to `false`** | `MobAITweaks.getModConfigValue` |
| Integer keys | stored separately (`configIntegers`), e.g. `*_chance`, `*_cooldown`, `*_count` | `MobAITweaks` |
| Blacklist files | `mob-ai-tweaks/blacklists/allay_weapons.txt`, `mob-ai-tweaks/blacklists/modded_bows_and_crossbows.txt`, `mob-ai-tweaks/blacklists/hostiles_that_can_sit.txt` | string constants in `MobAITweaks` |
| Sniffer data | `mob-ai-tweaks/sniffer/item_to_biome.txt` | `MobAITweaks` |
| Game rule | `crazyMobs` (boolean; registered by `MobAITweaks`) | string constant `crazyMobs` + `class_1928$class_4313` (BOOLEAN) in `MobAITweaks` |
| Default booleans | **all booleans default `true`** (the embedded template writes `=true` for every boolean flag) | embedded default template in `MobAITweaks` |
| Global group switch | **None observed.** There is no single "enable all AI changes" master toggle in the template. The only *global* lever is the `crazyMobs` game rule (see §3), which is separate from the per-feature keys. | absence of a master key in the 79-line template |

**Gating rule used throughout the tables below:**
- *Gated* = the feature's governing mixin calls `getModConfigValue("<key>")` → can be disabled by setting the key `false`.
- *Ungated* = the governing mixin contains **no** `getModConfigValue` call → **cannot** be disabled via configuration.

---

## 2. UTD-relevant configuration keys (detailed)

### 2.1 Villager goal additions (direct UTD ownership conflict)

| Field | Value |
|---|---|
| **Exact key** | `villagers_eat_food` |
| **Default** | `true` |
| **Behaviour** | Adds `VillagerEatItemToHealGoal` to the villager goal selector; villagers eat food items to heal |
| **Affected entities** | `VillagerEntity` (`class_1646`) and subclasses |
| **UTD overlap** | **Villager ownership (invariant B).** `VillageActuator` is the sole owner of UTD villager conditioning; this injects a *new vanilla-side goal* on the same entity class UTD conditions |
| **Risk** | **High** |
| **Isolation recommendation** | **Disable** (`villagers_eat_food=false`) for all coexistence profiles |
| **Evidence** | `com.notunanancyowen.mixin.VillagerEntityMixin` — `ldc "villagers_eat_food"` → `getModConfigValue` → `new com.notunanancyowen.goals.VillagerEatItemToHealGoal` |

| Field | Value |
|---|---|
| **Exact key** | `villagers_have_special_roles` |
| **Default** | `true` |
| **Behaviour** | Adds `VillagerSpecificRoleGoal` (`VillagerSpecificRoleGoal(class_3988, int)`); role-specific villager behaviour |
| **Affected entities** | `VillagerEntity` and subclasses |
| **UTD overlap** | **Villager ownership (invariant B)** |
| **Risk** | **High** |
| **Isolation recommendation** | **Disable** (`villagers_have_special_roles=false`) |
| **Evidence** | `com.notunanancyowen.mixin.VillagerEntityMixin` — `ldc "villagers_have_special_roles"` → `getModConfigValue` → `new …VillagerSpecificRoleGoal` |

### 2.2 Passive-animal interaction (flee / sneak-approach)

| Field | Value |
|---|---|
| **Exact key** | `sneak_to_approach_animals` |
| **Default** | `true` |
| **Behaviour** | Modifies the vanilla flee goal so animals react differently to a *sneaking* player (sneaking no longer startles them / changes approach behaviour) |
| **Affected entities** | Any mob with a vanilla `FleeEntityGoal` **including UTD-conditioned passive species COW, SHEEP, PIG** (`class_1338`) |
| **UTD overlap** | **Passive ecological behaviour (invariant D).** UTD engages passive `BAND_AVOID` (flee) via `SpatialBehaviorHelper.fleeFromCorridor`; MAT alters the *vanilla* flee gate that coexists with it |
| **Risk** | **High** |
| **Isolation recommendation** | **Disable** (`sneak_to_approach_animals=false`) |
| **Evidence** | `com.notunanancyowen.mixin.FleeEntityGoalMixin` — `ldc "sneak_to_approach_animals"` → `getModConfigValue` |

### 2.3 Line-of-sight / targeting rework

| Field | Value |
|---|---|
| **Exact key** | `line_of_sight_rework` |
| **Default** | `true` |
| **Behaviour** | Reworks the line-of-sight check used by targeting goals (affects when hostile mobs can acquire a target) |
| **Affected entities** | Any mob using `ActiveTargetGoal` (`class_1400`) |
| **UTD overlap** | **Vanilla AI authority (invariant A).** UTD deliberately does not touch targeting; MAT changes target *acquisition* globally. Affects ZOMBIE/SKELETON conditioning observation (a change in targeting could be misattributed to UTD) |
| **Risk** | **Medium** |
| **Isolation recommendation** | Disable if LOS confounding is observed; otherwise test in the dedicated L2 LOS profile only |
| **Evidence** | `com.notunanancyowen.mixin.ActiveTargetGoalMixin` — `ldc "line_of_sight_rework"` → `getModConfigValue` |

### 2.4 Movement-control modifications (UNGATED)

| Field | Value |
|---|---|
| **Exact key** | **NONE — feature is ungated** |
| **Default** | n/a (always active; cannot be disabled by configuration) |
| **Behaviour** | Rewrites core `MoveControl` movement maths: `ignoreBlockedPathWhenStrafing`, `strafeMovementFix`, `keepMovingForward`, `stopSidewaysMovement`, `jumpMotionFix`, `walkableCheckFix`; and `BodyControl.usingItemCountsAsMoving` |
| **Affected entities** | Every `MobEntity` that uses `MoveControl` (`class_1335`) / `BodyControl` (`class_1330`) — i.e. essentially all UTD-conditioned species |
| **UTD overlap** | **Navigation write discipline (invariant C)** and the *pathing substrate* beneath UTD navigation writes. MAT changes how the mob physically executes movement/navigation |
| **Risk** | **High** |
| **Isolation recommendation** | **Cannot be isolated through configuration.** Record as a *residual interaction risk*; the L2 movement-control profile must attribute only "MAT-present vs MAT-absent" differences, since the feature cannot be toggled in isolation |
| **Evidence** | `com.notunanancyowen.mixin.MoveControlMixin` (members above; `getModConfigValue` count = **0**); `com.notunanancyowen.mixin.BodyControlMixin` (`usingItemCountsAsMoving`; `getModConfigValue` count = **0**) |

> **Explicit statement required by the prompt:** the movement-control modification has **no configuration toggle**; therefore this feature **cannot be isolated through configuration alone**.

### 2.5 Zombie / skeleton / hostile goal modifications (gated)

| Field | Value |
|---|---|
| **Exact keys** | `hostile_mobs_can_sit`, `hostile_mobs_sitting_can_be_startled`, `zombie_dads_from_bedrock` — evidence: `AbstractZombieEntityMixin`, `AbstractSkeletonEntityMixin` |
| **Exact keys** | `skeleton_babies`, `skeleton_sniper_AI`, `skeleton_strafe_speed_buff`, `ranged_mobs_use_guns` — evidence: `AbstractSkeletonEntityMixin` (+`$4`) |
| **Exact keys** | `skeleton_horsemen`, `skeleton_special_attacks`, `skeleton_special_attack_cooldown`, `skeletons_can_convert_to_wither` — evidence: `SkeletonEntityMixin` |
| **Exact keys** | `melee_mobs_jump_to_reach` — `MeleeAttackGoalMixin`; `ranged_mobs_reposition` — `RangedAttackGoalMixin`, `BlazeShootGoalMixin` |
| **Default** | all the boolean keys `true`; cooldowns are integers |
| **Affected entities** | `ZombieEntity`(`class_1642`)/`AbstractSkeletonEntity`(`class_1547`)/`SkeletonEntity`(`class_1613`) and relatives — **all UTD-conditioned hostile species** |
| **UTD overlap** | **Vanilla AI authority (invariant A)** + **hostile conditioning (BAND_STRESS / BAND_MODAL)** observation. MAT adds new goals/behaviours to the exact entities UTD applies bounded attribute modifiers to |
| **Risk** | **Medium–High** (skeleton/zombie are directly conditioned by UTD) |
| **Isolation recommendation** | Test each group separately in L2; disable all in the L1 restricted profile |
| **Evidence** | mixin classes as listed above (each performs `getModConfigValue`) |

### 2.6 Other hostile-mob / boss goal changes (gated) — lower direct UTD overlap

`creeper_explosions_rework`, `enderman`-related (via `enderman_*` target on `EnderDragonEntityMixin` schedule only), `drowned_rework`, `husks_can_burrow`, `illagers_and_zombie_villagers_fight`, `illagers_use_boats`, `phantoms_become_hostile_size`, `phantoms_from_spawner_always_attack`, `phantom_rework`, `pillagers_can_melee_attack`, `pillagers_eat_food`, `pillager_crossbow_range`, `ravagers_are_minibosses`, `ravager_special_attacks`, `ravager_special_attack_cooldown`, `stray_special_attacks`, `stray_special_attack_cooldown`, `vex_rework`, `wardens_get_stunned_by_bells`, `wither_*`, `wither_skeleton_*`, `zombie_villager_special_attacks`, `zombie_pigmen_*`, `elder_guardians_*`, `evokers_cast_fireball(_cooldown)`, `ghasts_cry_tears(_cooldown)`, `snow_golem_*`, `sniffer_*`, `allay_rework`, `blazes_strafe_when_shooting`, `blaze_extra_fireballs_count`, `ender_dragon_rework`, `ender_dragon_healing_rework`, `wither_rework`, `wither_death_animation`, `disable_golem_infighting`, `chickens_flee_from_mobs`, `chickens_shed_feathers(_chance)`, `throwable_fire_charges`, `undead_horses_burn_in_day`, `enchantments_from_mod`, `burn_and_freeze_visual_effects`, `bosses_enrage`, `bosses_announce_spawn_and_death`, `skeletons_use_modded_bows`, `pillagers_use_modded_crossbows`, `zombie_leader_rework`.

**UTD overlap:** mostly **none / indirect** — UTD conditions only COW/SHEEP/PIG/ZOMBIE/SKELETON/VILLAGER. The only UTD-conditioned species touched here are **ZOMBIE** and **SKELETON** families (§2.5). `chickens_flee_from_mobs` affects chickens (not UTD-conditioned) but is still a *passive-flee* subsystem change. **Isolation recommendation:** disable in L1 to minimise confounds; individual testing only if a hypothesis requires it.

**Evidence:** each key string appears in `com.notunanancyowen.MobAITweaks` (default template) and in the dedicated mixin named in the class list above (see `EVIDENCE_INDEX.md` §3 for the full key→class map).

---

## 3. Global lever

| Field | Value |
|---|---|
| **Exact identifier** | `crazyMobs` (Fabric game rule, boolean) |
| **Default** | `false` (game rule default) |
| **Behaviour** | Intended "mobs are OP" escalation used by many MAT combat/goal mixins; referenced by `MobAITweaks`, `GhastShootGoalMixin`, `BlazeShootGoalMixin`, `MeleeAttackGoalMixin`, `RangedAttackGoalMixin`, `RangedBowAttackGoalMixin`, `RangedCrossbowAttackTaskMixin`, `AbstractSkeletonEntityMixin`(+`$4`), `EnderDragonEntityMixin`, `ShulkerBulletEntityMixin`, `MagmaCubeEntityMixin`, `DrownedTridentAttackGoalMixin`, `PhantomEntityMixin$1`, and the goal classes `HuskBurrowGoal`, `ElderGuardianDashAttackGoal`, `SpiderSpitAttackGoal`, `SkeletonSpecificGoal`, `WitherStrafeShootGoal`, `RavagerChargeAttackGoal` |
| **Affected entities** | Many hostile mobs |
| **UTD overlap** | **Vanilla AI authority (invariant A)** — escalation changes combat/navigation intensity that UTD's attribute-modifier conditioning also influences |
| **Risk** | **Medium** |
| **Isolation recommendation** | Ensure `crazyMobs` remains **off** (`false`) in every UTD coexistence profile, so MAT combat escalation is quiescent |
| **Evidence** | string constant `crazyMobs` + `class_1928$class_4313` in `MobAITweaks`; per-class references listed above |

**There is no single "disable all AI modifications" master key.** Group-level isolation is achieved only by setting each individual key `false`.

---

## 4. Confirmed absence of a required toggle (explicit statement)

- The **movement-control overhaul** (`MoveControlMixin`, `BodyControlMixin`) has **no configuration key**; it is unconditionally applied. → *Cannot be isolated via configuration.*
- The **combat/projectile/collection mixins** (`*ItemMixin`, `PersistentProjectileEntityMixin`, `SmallFireballEntityMixin`, `ShulkerBulletEntityMixin`, `TridentEntityMixin`, `TridentItemMixin`, `CrossbowItemMixin`, `CompassItemMixin`, `FlintAndSteelItemMixin`, `FishingBobberEntityMixin`, `SkeletonTrapMixin`, `PiglinBrainMixin`, client model/renderer mixins) contain no `getModConfigValue` gate in the audited classes → *generally not individually disableable by configuration.*

---

## 5. Evidence classification summary

| Class | Direct code evidence | Inferred behavioural risk |
|---|---|---|
| §2.1 villager keys | key→`getModConfigValue`→goal (verified in `VillagerEntityMixin`) | High overlap with `VillageActuator` ownership |
| §2.2 `sneak_to_approach_animals` | key→`getModConfigValue` (verified in `FleeEntityGoalMixin`) | Overlap with UTD passive flee is inferred from "FleeEntityGoal applies to COW/SHEEP/PIG" |
| §2.3 `line_of_sight_rework` | key→`getModConfigValue` (verified in `ActiveTargetGoalMixin`) | Targeting-confounding risk is inferred |
| §2.4 movement control | ungated membership verified (`getModConfigValue` count = 0) | Behavioural impact on UTD navigation is inferred |
| §2.5 zombie/skeleton | keys→`getModConfigValue` verified in the named mixins | Overlap inferred from species identity |
| §3 `crazyMobs` | string + gamerule registration verified | Escalation risk inferred |
