# Evidence Index — Phase 2.1

Every claim in the Phase 2.1 deliverables is traceable to an entry below. All paths are absolute. Direct observations are separated from interpretations/recommendations.

---

## 1. Runtime artifacts (identity)

| ID | Artifact | Absolute path | Evidence value |
|---|---|---|---|
| A1 | Original instance | `/home/lenovo/.minecraft/instances/utd` | instance root (`ls -la`) |
| A2 | Instance mods dir | `/home/lenovo/.minecraft/instances/utd/mods` | loadable mod set |
| A3 | Fabric Loader version json | `/home/lenovo/.minecraft/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.json` | `id=fabric-loader-0.18.1-1.20.4`, `inheritsFrom=1.20.4` |
| A4 | Loom remap dir | `/home/lenovo/.minecraft/instances/utd/.fabric/remappedJars/minecraft-1.20.4-0.18.1/` | Loader 0.18.1 |
| A5 | Loader jar | `/home/lenovo/.minecraft/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.jar` | SHA-256 `9221ab461a491bf9661cd8e773a5e662aaa43d600fa7970b8c12bbfb0431b838`, 24,445,539 bytes, `unzip -t` OK |
| A6 | Instance loader log | `/home/lenovo/.minecraft/instances/utd/fabricloader.log` | stale zip error (04:18) predates jar (04:41) |
| A7 | Installed UTD JAR | `/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar` | SHA-256 `110283ff44c3bd111482e3a2a8493571146811a3718f1f79d2a25337fd5e75be`, 2,660,798 bytes |
| A8 | Installed Fabric API JAR | `/home/lenovo/.minecraft/instances/utd/mods/fabric-api-0.97.3+1.20.4.jar` | version `0.97.3+1.20.4` |
| A9 | Baritone (unrelated) | `/home/lenovo/.minecraft/instances/utd/mods/baritone-api-fabric-1.10.7.jar` | co-loaded mod |
| A10 | Baritone (unrelated) | `/home/lenovo/.minecraft/instances/utd/mods/baritone-standalone-fabric-1.10.4.jar` | co-loaded mod |
| A11 | Downloaded MAT JAR | `/home/lenovo/Git/new_world/assets/mob-ai-tweaks-1.6.4-1.20.4.jar` | SHA-256 `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3`, 363,773 bytes |
| A12 | Downloaded MobAwareness JAR | `/home/lenovo/Git/new_world/assets/mobawareness-1.20.4-fabric-1.0.0.jar` | SHA-256 `3f0d596d63f37f25a2c956bf580e2e6996256c8c8ffda62f3bda044ca99ed4bd`, 396,560 bytes |
| A13 | Extracted MAT tree (read-only) | `/home/lenovo/Git/new_world/assets/mob-ai-tweaks-1.6.4-1.20.4/` | class/resource inspection |

## 2. JAR metadata entries

| ID | Source | Entry | Finding |
|---|---|---|---|
| M1 | A11 `fabric.mod.json` | `depends.fabricloader` | `>=0.15.11` |
| M2 | A11 `fabric.mod.json` | `depends.minecraft` | `~1.20.4` |
| M3 | A11 `fabric.mod.json` | `entrypoints.main` | `com.notunanancyowen.MobAITweaks` |
| M4 | A12 `fabric.mod.json` | `depends.fabricloader` | `>=0.19.3` |
| M5 | A7 `fabric.mod.json` | `depends.fabricloader` / `minecraft` / `fabric-api` | `>=0.15.10` / `1.20.4` / `*` |
| M6 | A7 `utd-mod-config.properties` | (bundled resource) | **no** `mob_conditioning_enabled` entry; sets `modal_enabled=true`, telemetry `true` |
| M7 | A11 `mob-ai-tweaks.mixins.json` | mixin list | 73 common mixins + 14 client mixins (see catalogue) |

## 3. MAT configuration evidence (key → class)

Extraction: read-only `unzip` of A11 to `/tmp/matcheck`; inspected with `javap -p -c` and string search.

| ID | Key(s) | Class containing the key | Gate call |
|---|---|---|---|
| C1 | `villagers_eat_food`, `villagers_have_special_roles` | `com.notunanancyowen.mixin.VillagerEntityMixin` | `getModConfigValue` (verified in disassembly) |
| C2 | `sneak_to_approach_animals` | `com.notunanancyowen.mixin.FleeEntityGoalMixin` | `getModConfigValue` (verified) |
| C3 | `line_of_sight_rework` | `com.notunanancyowen.mixin.ActiveTargetGoalMixin` | `getModConfigValue` (verified) |
| C4 | `hostile_mobs_can_sit`, `hostile_mobs_sitting_can_be_startled`, `zombie_dads_from_bedrock` | `AbstractZombieEntityMixin`, `AbstractSkeletonEntityMixin` | `getModConfigValue` (key present in class) |
| C5 | `skeleton_babies`, `skeleton_sniper_AI`, `skeleton_strafe_speed_buff` | `AbstractSkeletonEntityMixin` (+`$4`) | `getModConfigValue` |
| C6 | `skeleton_horsemen`, `skeleton_special_attacks(_cooldown)`, `skeletons_can_convert_to_wither` | `SkeletonEntityMixin` | `getModConfigValue` |
| C7 | `melee_mobs_jump_to_reach` | `MeleeAttackGoalMixin` | `getModConfigValue` |
| C8 | `ranged_mobs_reposition` | `RangedAttackGoalMixin`, `BlazeShootGoalMixin` | `getModConfigValue` |
| C9 | `chickens_flee_from_mobs`, `chickens_shed_feathers(_chance)` | `ChickenEntityMixin` | `getModConfigValue` |
| C10 | all remaining keys | `com.notunanancyowen.MobAITweaks` (default template) + named mixin | see §3 mapping command output |
| C11 | **ungated** | `com.notunanancyowen.mixin.MoveControlMixin` | `getModConfigValue` count = **0** |
| C12 | **ungated** | `com.notunanancyowen.mixin.BodyControlMixin` | `getModConfigValue` count = **0** |
| C13 | `crazyMobs` (gamerule) | `com.notunanancyowen.MobAITweaks` | string `crazyMobs` + `class_1928$class_4313` |
| C14 | config file path | `mob-ai-tweaks/general_config.txt` in `MobAITweaks` | `FabricLoader.getConfigDir()` |

## 4. UTD source evidence (invariants)

Root: `/home/lenovo/Git/new_world/src/main/java/com/utdmod/`

| ID | File | Lines | Invariant | Finding |
|---|---|---|---|---|
| U1 | `UTDMod.java` | 124-139 | config | `loadConfig()` reads classpath `utd-mod-config.properties` |
| U2 | `UTDMod.java` | 63 | A | `TensionMobHooks.register()` commented out |
| U3 | `UTDMod.java` | 98 | E | `MobConditioningService.registerLifecycle()` wired |
| U4 | `mixin/SpawnHelperMixin.java` | 13-44 | A | only spawn hook; no AI |
| U5 | (resource) `utdmod.mixins.json` | 5-7 | A | mixins = `["SpawnHelperMixin"]` |
| U6 | `mob/MobConditioningConfig.java` | 19,22,30 | F | `KEY_ENABLED`, `enabled=false`, default `"false"` |
| U7 | `mob/MobConditioningService.java` | 91-93 | F | zero work when disabled |
| U8 | `mob/MobConditioningService.java` | 120-121 | B | skips `Group.VILLAGER` |
| U9 | `mob/MobConditioningService.java` | 192-198,265-274 | C | navigation policy applied |
| U10 | `mob/MobConditioningService.java` | 311-332 | E | idempotent modifier add/remove (`1e-6`) |
| U11 | `mob/MobConditioningService.java` | 64-72 | E | unload + server-stop cleanup |
| U12 | `mob/MobConditioningService.java` | 170-190 | D | passive flee ladder |
| U13 | `mob/MobConditioningEngine.java` | 95-97 | C | `shouldWriteNavigation` = edge ∥ idle |
| U14 | `mob/SpeciesConditioning.java` | 25-74 | B | 6-species allowlist; VILLAGER not re-applied |
| U15 | `mob/MobConditioningMetrics.java` | 14-99 | Instrumentation | counters + `snapshot()` |
| U16 | `field/MobBehaviorActuator.java` | 30-43 | F | thin adapter; `mob_behavior` |
| U17 | `field/VillageActuator.java` | 25-117 | B | villager owner; `getId()="village"` |
| U18 | `field/FieldActuatorRegistry.java` | 33-58,61-70 | B | `actuateAll` iterates all actuators (no conditioning gate) |
| U19 | (resource) `utd-mod-config.properties` | 99 | F | source bundles `mob_conditioning_enabled=false` |
| U20 | (project) `gradle.properties` | 13,15,20 | identity | `loader_version=0.15.10`, `fabric_version=0.92.1+1.20.4`, `mod_version=1.3.1-phase9.1` |

## 5. Reproducible commands (summarized)

| ID | Command | Purpose |
|---|---|---|
| R1 | `ls -la /home/lenovo/.minecraft/instances/utd/mods/` | mod install status |
| R2 | `ls -la /home/lenovo/.minecraft/versions/` and `…/fabric-loader-0.18.1-1.20.4/` | actual Loader |
| R3 | `ls -la /home/lenovo/.minecraft/instances/utd/.fabric/remappedJars/` | Loader confirmation |
| R4 | `sha256sum <jar>` for A7, A11, A12 | artifact hashes |
| R5 | `unzip -t <loader jar>` | integrity (OK) |
| R6 | `tail -40 …/fabricloader.log`; `stat -c '%y %n' …` | stale-error timeline |
| R7 | `unzip -p <jar> fabric.mod.json` for A7, A11, A12 | declared dependencies |
| R8 | `unzip -p A7 utd-mod-config.properties \| grep -i mob_conditioning` | key absence |
| R9 | read-only `unzip` of A11 to `/tmp/matcheck`; `javap -p -c` on mixins | gating evidence |
| R10 | per-key `grep -rl --include='*.class'` over `/tmp/matcheck` | key→class map (§3) |

## 6. Prior-phase evidence (historical context, not regenerated)

| ID | Path | Role |
|---|---|---|
| H1 | `/home/lenovo/Git/new_world/validation/UTD_MOB_ARCHITECTURE_AUDIT/` | Phase-0 architecture audit |
| H2 | `/home/lenovo/Git/new_world/validation/UTD_MOB_IMPLEMENTATION_PHASE_1/` | Phase 1 implementation evidence |
| H3 | `/home/lenovo/Git/new_world/validation/UTD_MOB_ENHANCEMENT_COMPATIBILITY_AUDIT/` | Phase 2.0 evidence (MAT vs MobAwareness) |

## 7. Phase 2.1 deliverables (self-index)

| ID | File |
|---|---|
| D1 | `PHASE_2_1_PREFLIGHT_REPORT.md` |
| D2 | `RUNTIME_ARTIFACT_IDENTITY.md` |
| D3 | `MAT_CONFIGURATION_CATALOGUE.md` |
| D4 | `UTD_INVARIANT_VERIFICATION.md` |
| D5 | `RESTRICTED_TEST_PROFILE_PROPOSAL.md` |
| D6 | `PHASE_2_1_RUNTIME_TEST_PLAN.md` |
| D7 | `INSTRUMENTATION_GAP_REPORT.md` |
| D8 | `EVIDENCE_INDEX.md` |
| D9 | `EVIDENCE_MANIFEST.sha256` |

Base directory: `/home/lenovo/Git/new_world/validation/UTD_MOB_ENHANCEMENT_PHASE_2_1/`
