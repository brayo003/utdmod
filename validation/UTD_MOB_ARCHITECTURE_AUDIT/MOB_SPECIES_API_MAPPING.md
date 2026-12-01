# Mob Species ↔ UTD API Mapping

**Audit:** Section E — species-by-species mapping.
**Type:** read-only, source-grounded.

> **Evidence basis (read this first).** The mapping is derived from the **type filters that actually exist in source**:
> - `MobBehaviorActuator` matches `net.minecraft.entity.mob.MobEntity` and branches on `net.minecraft.entity.passive.AnimalEntity` (passive) vs `net.minecraft.entity.mob.HostileEntity` (hostile); it skips `net.minecraft.entity.passive.VillagerEntity` and any `getNavigation()==null` mob. (`VERIFIED IN SOURCE` — imports at `MobBehaviorActuator.java:10-13`.)
> - `VillageActuator` matches `VillagerEntity` only. (`VERIFIED IN SOURCE`.)
> - `TensionSpawnEcology` acts on `PassiveEntity` (cull) and on `MONSTER` `ENDERMAN`/`WITCH` (speed), plus spawns `WITCH`/`ENDERMAN`/`ZOMBIE` packs. (`VERIFIED IN SOURCE`.)
>
> Whether an individual vanilla species extends `AnimalEntity`/`HostileEntity`/`VillagerEntity` is **vanilla class-hierarchy knowledge** (documented, not re-derived from this repo) and is tagged `VANILLA`. Where that membership decides whether UTD can reach a species, it is stated explicitly. No coupling is claimed to be measured.

---

## 1. Which UTD outputs are "most valuable" per behavioural need

Before the per-species table, the semantic channels map to behavioural needs as follows (all from `SubstrateInterpretationEngine.computeSemantics` + `inferIntent`, `VERIFIED IN SOURCE`):

| Behavioural need | Most relevant UTD outputs |
|---|---|
| **Flight / avoidance** | `ecologicalStress`, `conflictTendency`, `IntentType.ENGAGE_COMBAT`, (stability: `environmentalStability`) |
| **Aggression / hunting** | `combativeIntensity` (modal, default off), `territorialPressure`, `conflictTendency`, `IntentType.ENGAGE_COMBAT` |
| **Migration / dispersal** | `migrationPressure`, `corridorStrength`, `transportBiasX/Z`, `IntentType.WANDER/EXPLORE` |
| **Corridor following** | `corridorStrength`, `roadFormationTendency`, `SpatialBehaviorHelper.resolveCorridorDirection` |
| **Breeding / settlement** | `prosperityPotential`, `environmentalStability`, `settlementTendency`, `recoveryState`, `collapseTendency`, `IntentType.CREATE_SETTLEMENT/COLLAPSE/RECOVER` |
| **Habitat quality** | `prosperityPotential`, `recoveryState`, `deepHistory`, `resistance` |
| **Territory size** | `territorialPressure` (drives `GENERIC_FOLLOW_RANGE`) |

---

## 2. Passive species

Legend for "UTD reach": **P** = reached by `MobBehaviorActuator` passive ladder (if `AnimalEntity`), **V** = reached by `VillageActuator` only, **SP** = reached by `TensionSpawnEcology` cull (if `PassiveEntity`).

| Species | Vanilla class | UTD reach today | Channels that can fire | Current concrete effect | Notes / risk |
|---|---|---|---|---|---|
| **Sheep** | `SheepEntity extends AnimalEntity` `VANILLA` | P, SP | ecologicalStress, migrationPressure, explorationTendency, prosperityPotential, environmentalStability, corridorStrength | flee / migrate / explore / breed-enable / corridor-wander | Flee (1.15) can override grazing permanently while stressed |
| **Cow** | `CowEntity extends AnimalEntity` `VANILLA` | P, SP | as above | as above | as above |
| **Pig** | `PigEntity extends AnimalEntity` `VANILLA` | P, SP | as above | as above | as above |
| **Chicken** | `ChickenEntity extends AnimalEntity` `VANILLA` | P, SP | as above | as above | Small mob; high-speed flee looks unnatural |
| **Rabbit** | `RabbitEntity extends AnimalEntity` `VANILLA` | P, SP | as above | as above | Rabbits already flee fast; additive speed risk |
| **Horse** | `HorseEntity extends AbstractHorseEntity extends AnimalEntity` `VANILLA` | P, SP | as above | Navigation writes on ridden horses could fight player control | **Risk:** ridden-horse navigation override |
| **Wolf** | `WolfEntity extends TameableEntity extends AnimalEntity` `VANILLA` | P, SP | as above | Flee/migrate applies to *tamed* wolves too (no tame check) | **Risk:** tamed companion is driven by substrate |
| **Fox** | `FoxEntity extends AnimalEntity` `VANILLA` | P, SP | as above | as above | — |
| **Cat** | `CatEntity extends TameableEntity extends AnimalEntity` `VANILLA` | P, SP | as above | Applies to owned cats | **Risk:** tamed companion |
| **Goat** | `GoatEntity extends AnimalEntity` `VANILLA` | P, SP | as above | Flee ladder can fight goat ram/goal | — |
| **Bee** | `BeeEntity extends AnimalEntity` `VANILLA` | P, SP | explorationTendency, migrationPressure, corridorStrength | Ground-navigation writes on a flying mob | **Risk:** `startMovingTo` on a bee can fight flight AI |
| **PolarBear** | `PolarBearEntity extends AnimalEntity` `VANILLA` | P, SP | ecologicalStress, conflictTendency(?) — polar bear is `AnimalEntity` but hostile when provoked | Passive ladder only (never `applyStressModifiers`) | Neutral-but-dangerous mob gets *passive* treatment only |
| **Dolphin** | `DolphinEntity extends WaterCreatureEntity extends AnimalEntity` `VANILLA` | P, SP | migrationPressure, corridorStrength | Ground/water navigation writes | **Risk:** open-water navigation |
| **Fish (cod/salmon/tropical/puffer)** | `FishEntity extends AnimalEntity` (schooling variants) `VANILLA` | P, SP | corridorStrength, migrationPressure | `navigation` on fish | **Risk:** schooling fish driven; may be null-nav depending on species (then skipped) |
| **Squid / GlowSquid / Axolotl / Turtle / Frog / Tadpole / Panda / Llama / TraderLlama / Camel / Sniffer / Allay / Parrot / Ocelot / Armadillo** | various `AnimalEntity`/`PassiveEntity` `VANILLA` | P (if AnimalEntity), SP | depends | same ladder | Same generic treatment; no species-specific logic anywhere in UTD |

**Key structural fact:** there is **no species-specific logic** in UTD. Every passive species receives the *same* ordered ladder. Species differences only arise from (a) whether the mob has a non-null `getNavigation()`, (b) whether it is `VillagerEntity` (skipped from the ladder), and (c) each mob's own reaction to `setBreedingAge`/navigation. (`VERIFIED IN SOURCE` — grep for species checks returns only `VillagerEntity`.)

---

## 3. Villagers

| Species | UTD reach | Channels | Effect | Notes |
|---|---|---|---|---|
| **Villager** | V (`VillageActuator`) | collapseTendency, recoveryState, settlementTendency, tradeTendency, migrationPressure, prosperityPotential, ecologicalStress, environmentalStability | breeding-age control + corridor navigation + nav stop | Deliberately excluded from `MobBehaviorActuator`. `restock()` intentionally not called (`VERIFIED IN SOURCE`). |
| **Wandering Trader** | P? — `WanderingTraderEntity extends PassiveEntity` (not AnimalEntity, not VillagerEntity) `VANILLA` | none via actuators | Not matched by `MobBehaviorActuator` (not AnimalEntity) nor `VillageActuator` (not VillagerEntity) | Reachable only by `TensionSpawnEcology` cull if `PassiveEntity` |

---

## 4. Hostile species

Legend: **H** = reached by `MobBehaviorActuator` hostile path (if `HostileEntity`), **SE** = `TensionSpawnEcology` (spawn/速度/cull).

| Species | Vanilla class | UTD reach | Channels that can fire | Current concrete effect | Notes / risk |
|---|---|---|---|---|---|
| **Zombie** | `ZombieEntity extends HostileEntity` `VANILLA` | H, SE (spawned packs) | ecologicalStress, conflictTendency, territorialPressure, combativeIntensity(modal), environmentalStability | stress speed/follow modifiers; modal boost+target inject; `setTarget(null)` flee; corridor move | `setTarget(null)` can cancel an active vanilla target every 5 t |
| **Skeleton / Stray / Bogged** | `AbstractSkeletonEntity extends HostileEntity` `VANILLA` | H | as above | as above | — |
| **Spider / CaveSpider** | `SpiderEntity extends HostileEntity` `VANILLA` | H | as above | as above | Spider wall-climb vs navigation writes |
| **Creeper** | `CreeperEntity extends HostileEntity` `VANILLA` | H | as above | `setTarget(null)`/corridor move may abort creeper approach | **Risk:** pre-detonation behaviour disruption |
| **Enderman** | `EndermanEntity extends HostileEntity` `VANILLA` | H, SE (×1.15 speed in FRACTURED; pack spawn) | as above | as above | Also target of the dead `TensionEndermanBehaviorGoal` |
| **Witch** | `WitchEntity extends RaiderEntity extends PatrolEntity extends HostileEntity` `VANILLA` | H, SE (×1.15 speed; pack spawn) | as above | as above | — |
| **Pillager** | `PillagerEntity extends AbstractPillagerEntity extends RaiderEntity` `VANILLA` | H | as above | as above | Raid AI vs corridor writes (**Risk**) |
| **Vindicator / Evoker / Illusioner / Ravager** | raider family `VANILLA` | H | as above | as above | Raid AI conflict risk |
| **Drowned / Husk / ZombieVillager** | zombie family `VANILLA` | H | as above | as above | — |
| **Phantom / Silverfish / Endermite / Slime / MagmaCube / Blaze / Ghast / Guardian / Shulker / Hoglin / Piglin / Zoglin / WitherSkeleton / PiglinBrute / Breeze** | various `HostileEntity`/`Monster` `VANILLA` | H (those that are `HostileEntity`) | as above | as above | Flying mobs (Phantom/Ghast/Blaze) get ground-navigation writes (**Risk**) |
| **Iron Golem** | `IronGolemEntity extends ... PathAwareEntity` (not HostileEntity/AnimalEntity) `VANILLA` | none via actuators | — | — | Not reached by the mob actuator |
| **Snow Golem** | `SnowGolemEntity extends ... PathAwareEntity` `VANILLA` | none via actuators | — | — | Not reached |

---

## 5. Custom UTD entities (not vanilla species)

| Entity | Reads UTD? | Behaviour source | Species-specific logic? |
|---|---|---|---|
| `tension_wraith` (`TensionWraithEntity extends HostileEntity`) | **Yes** — raw `SubstrateState.getExternalInput()` of its chunk | hostiles: lock onto nearest player when `externalInput ≥ 0.05`, unlock dead / >48 blocks | Wraith-specific |
| `tension_serpent` (`TensionSerpentEntity extends MobEntity`) | Indirect — spawned on global tension; own `tick()` hunts water-touching players | custom tick; empty goals; 160–250 t cooldown; 70% max-health + Wither | Serpent-specific; ⚠ attributes not registered |

---

## 6. Mapping conclusions

1. **Species coverage today is binary, not per-species.** UTD applies one of three profiles: *passive ladder* (`AnimalEntity`), *hostile ladder* (`HostileEntity`), or *villager* (`VillagerEntity`). There is **no** species-specific conditioning. (`VERIFIED IN SOURCE`.)
2. **The most valuable per-species signals are not currently differentiated.** e.g. sheep/cow breeding use `prosperityPotential`; wolves/cats (tamed) receive the same flee/migrate treatment as wild animals; flying and aquatic mobs receive ground navigation writes.
3. **Highest-value species to differentiate first** (by signal richness × current mismatch):
   - **Villagers** — already differentiated (`VillageActuator`); best-developed mapping.
   - **Zombies/skeletons/spiders** — the hostile ladder's natural targets (ground melee); most aligned with the semantics.
   - **Endermen/witches** — already singled out by spawn ecology.
4. **Species with clear mis-fit (candidates for exclusion or special-casing):** bees, phantoms, ghasts, blazes, dolphins, schooling fish (membership/navigation assumptions), and **tamed** wolves/cats/horses (player-owned). All are `PROPOSED` exclusions; none are implemented.
5. **Not reached at all:** iron/snow golems, wandering traders, and any mob whose vanilla class is neither `AnimalEntity`, `HostileEntity` nor `VillagerEntity`.
