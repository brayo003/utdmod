# Nox: Renoxed 2.7.1+1.20.4 — Implementation Audit

## Evidence source
- Artifact: `assets/nox-2.7.1+1.20.4.jar`
- SHA-256: `3087d43dfa89cf5f14e76f850d4eaaa4ac4c584eeb9b86663ea1a3e43bbe4eb9`
- Analysis: read-only inspection of extracted classes and `nox.mixins.json`
- Config: `net.scirave.nox.config.NoxConfig` decompiled via `javap`
- Configuration library: **MidnightConfig** (requires `midnightlib >=1.4.1`)

---

## 1. Mixin list (67 mixins)

AbstractBlockMixin, AbstractPiglinEntityMixin, AbstractSkeletonEntityMixin,
ActiveTargetGoalMixin, BlazeEntityMixin, BlazeShootFireballGoalMixin,
BowAttackGoalMixin, CaveSpiderEntityMixin, ChargingPlayerPhaseMixin,
ChorusFlowerBlockMixin, CreeperEntityMixin, CreeperIgniteGoalMixin,
CrossbowAttackGoalMixin, DefaultBiomeFeaturesMixin, DragonFireballEntityMixin,
DrownedEntityMixin, EndCrystalEntityMixin, EnderDragonEntityMixin,
EnderDragonFightMixin, EndermanEntityMixin, EndermiteEntityMixin,
EntityMixin, EvokerEntityMixin, GhastEntityMixin, GhastShootFireballGoalMixin,
GolemEntityMixin, GuardianEntityMixin, GuardianFireBeamGoalMixin,
HoldingPatternPhaseMixin, HostileEntityMixin, HuskEntityMixin,
InfestedBlockMixin, IronGolemEntityMixin, ItemEntityMixin, LivingEntityMixin,
MagmaCubeEntityMixin, MeleeAttackGoalMixin, MobEntityMixin, MoveControlMixin,
PhantomEntityMixin, PiglinBrainMixin, PiglinEntityMixin, PillagerEntityMixin,
PotionEntityMixin, PounceAtTargetMixin, ProjectileAttackGoalMixin,
ProjectileEntityMixin, ServerPlayerEntityMixin, ShulkerBulletEntityMixin,
ShulkerEntityMixin, SilverfishEntityMixin, SittingFlamingPhaseMixin,
SittingScanningPhaseMixin, SlimeEntityMixin, SnowGolemEntityMixin,
SnowballEntityMixin, SpiderEntityMixin, StrafePlayerPhaseMixin, StrayEntityMixin,
SwimGoalMixin, TheNetherBiomeCreatorMixin, VindicatorEntityMixin,
WitchEntityMixin, WitherEntityMixin, WitherSkeletonEntityMixin, ZombieEntityMixin,
ZombifiedPiglinEntityMixin

New AI goal classes: Nox$CreeperBreachGoal, Nox$FleeSunlightGoal, Nox$MineBlockGoal

---

## 2. Configuration keys (from NoxConfig.class — MidnightConfig)

### Global
- noFriendlyFire (boolean)
- mobXray (boolean) — mobs see through walls
- monsterRangeMultiplier (double) — scales ALL hostile follow range
- monsterGearScales (boolean)
- monsterAngerOnShove (boolean)
- buffGolems (boolean)

### Block Breaking
- mobsBreakBlocks (boolean)
- blockBreakingHardnessCutoff (float)
- respectBlockBreakingProtectionMods (boolean)
- endermenBreakBlocks, piglinsBreakBlocks, pillagersBreakBlocks
- vindicatorsBreakBlocks, witherSkeletonsBreakBlocks
- zombiesBreakBlocks, zombifiedPiglinsBreakBlocks

### Spawning
- slimeNaturalSpawn, slimeNaturalSpawnMaxBlockLight, slimeNaturalSpawnMaxSkyLight
- guardianNaturalSpawnWeight, doMoreDrownedSpawns, doMoreWitchSpawns
- spawnCaveSpidersInCaves, increaseGhastSpawns, spawnGhastsInMoreBiomes
- blazeNaturalSpawn, witherSkeletonsSpawnNaturallyInNether, endermiteFlowerSpawn

### Creepers
- creepersPounceAtTarget, creepersPounceCooldown, creepersExplodeOnDeath
- creepersBreachWalls, creeperBreachDistance, creepersRunFromShields
- creepersAttackShields, creeperSpeedMultiplier (double)

### Status Effects
- caveSpiderSlownessBiteDuration/Level, endermanBlindnessStareDuration/HitDuration
- huskHungerLevel, phantomWeaknessBiteDuration, shulkerBulletBlindnessDuration
- silverfishMiningFatigueBiteDuration, magmaCubeContactFireDuration, straySlownessLevel

### Entity-specific (from bytecode defaults)
- silverfishMoveSpeedMultiplier (x2.0 default)
- skeletonSpeedMultiplier (x1.75 default)
- slimeBaseHealthMultiplier (x2.5), slimeFollowRangeMultiplier (x2.5)
- slimeMoveSpeedMultiplier (x1.3)
- vindicatorKnockbackResistanceBonus, vindicatorSpeedBonus
- phantomsPhaseThroughBlocks, phantomAttacksApplyWeakness
- evokersResistProjectiles, evokersImmuneToMagic

---

## 3. Feature-to-class/mixin map (UTD-critical areas)

| UTD-critical concern | Nox mixin(s) | Configurable off? |
|---|---|---|
| Follow range scaling (all monsters) | ActiveTargetGoalMixin + monsterRangeMultiplier | YES — set to 1.0 |
| Move control (movement speed/stepping) | MoveControlMixin | NO — unconditional |
| Hostile AI goals | 50+ entity mixins | Partial |
| Villager behaviour | NONE | N/A — not modified |
| Passive animal behaviour | NONE | N/A — not modified |
| Attribute modifiers | HostileEntityMixin + per-species | YES — per-species booleans |
| Block breaking | MobEntityMixin + Nox$MineBlockGoal | YES — mobsBreakBlocks=false |
| Detection/targeting | ActiveTargetGoalMixin, mobXray | YES — mobXray=false |

### CRITICAL: MoveControlMixin — unconditional
MoveControlMixin is listed in the mixins array with no corresponding configuration switch. This mixin modifies movement control unconditionally. Identical class of risk to MAT's MoveControlMixin.

---

## 4. Passive animals
No animal-entity mixins (Cow, Pig, Sheep). NOT MODIFIED.
Better than MAT (which has ChickenEntityMixin, SnifferEntityMixin).

## 5. Villager behaviour
No VillagerEntityMixin. NOT MODIFIED.
Better than MAT (which has VillagerEntityMixin with VillagerEatItemToHealGoal and VillagerSpecificRoleGoal).

## 6. Server-side reliability
environment=* — executes server-side. All 67 mixins are in the common mixins array. PASS.

## 7. Licence
MPL-2.0. Compatible with private test use. PASS.

## 8. Additional dependency — BLOCKER for simple provisioning
Requires midnightlib >=1.4.1 (not currently in the main instance). Must be provisioned alongside Nox.
