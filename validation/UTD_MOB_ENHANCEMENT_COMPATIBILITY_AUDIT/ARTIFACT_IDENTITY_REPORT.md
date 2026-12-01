# ARTIFACT_IDENTITY_REPORT.md

**Phase 2.0 — Third-Party Mob Enhancement Compatibility Audit**
Scope: establish the identity of the two locally downloaded Fabric mods **from the local artifacts only**.
No mod was installed, copied into a Minecraft instance, launched, or added as a dependency.

Tag legend: `[VERIFIED]` = established directly from the JAR / UTD source; `[DOCUMENTED]` = from authoritative mod documentation; `[INFERRED]` = reasoned possibility; `[UNTESTED]` = requires a live Minecraft session.

---

## 1. Inspected files

| # | Path | Exists | Readable |
|---|------|--------|----------|
| 1 | `~/Git/new_world/assets/mobawareness-1.20.4-fabric-1.0.0.jar` | yes | yes |
| 2 | `~/Git/new_world/assets/mob-ai-tweaks-1.6.4-1.20.4.jar` | yes | yes |

Both were read in place. Pre-existing extracted directories
(`assets/mobawareness-1.20.4-fabric-1.0.0/`, `assets/mob-ai-tweaks-1.6.4-1.20.4/`) were inspected read-only and were **not** modified. Both JARs were additionally decompiled read-only to `/tmp` with CFR 0.2.1 for behavioural inspection.

---

## 2. Hashes and sizes

| Property | MobAwareness | Mob AI Tweaks |
|----------|--------------|---------------|
| File | `mobawareness-1.20.4-fabric-1.0.0.jar` | `mob-ai-tweaks-1.6.4-1.20.4.jar` |
| SHA-256 | `3f0d596d63f37f25a2c956bf580e2e6996256c8c8ffda62f3bda044ca99ed4bd` `[VERIFIED]` | `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` `[VERIFIED]` |
| Size (bytes) | 396,560 `[VERIFIED]` | 363,773 `[VERIFIED]` |
| ZIP entry count | 41 `[VERIFIED]` | 188 `[VERIFIED]` |

These two SHA-256 values are the immutable identity anchors for this audit. Any future re-verification must reproduce these digests (`sha256sum -c EVIDENCE_MANIFEST.sha256`).

---

## 3. Mod metadata (`fabric.mod.json`)

### 3.1 MobAwareness

| Field | Value | Tag |
|-------|-------|-----|
| `id` | `mobawareness` | `[VERIFIED]` |
| `version` | `1.0.0` | `[VERIFIED]` |
| `name` | `Mob Awareness` | `[VERIFIED]` |
| `description` | "A Minecraft mod that makes mobs more intelligent and reactive to players, light, and sound." | `[VERIFIED]` |
| `authors` | `Dominik Kiss` | `[VERIFIED]` |
| `license` | `ARR` (All Rights Reserved) | `[VERIFIED]` |
| `environment` | `*` (client + server) | `[VERIFIED]` |
| entrypoint `main` | `dev.domkss.mobawareness.fabric.MobAwarenessModFabric` | `[VERIFIED]` |
| entrypoint `client` | `dev.domkss.mobawareness.fabric.client.MobAwarenessModFabricClient` | `[VERIFIED]` |
| entrypoint `modmenu` | `dev.domkss.mobawareness.fabric.config.gui.ModMenuIntegration` | `[VERIFIED]` |
| `mixins` | `["mobawareness.mixins.json"]` | `[VERIFIED]` |
| `depends.fabricloader` | `>=0.19.3` | `[VERIFIED]` |
| `depends.minecraft` | `1.20.4` | `[VERIFIED]` |
| `depends.java` | `>=17` | `[VERIFIED]` |
| `suggests` | `quantumtools`, `keepequipped`, `shieldedzombies` | `[VERIFIED]` |
| `jars` (JiJ) | `META-INF/jars/jconfiglib-1.1.7.jar` | `[VERIFIED]` |

### 3.2 Mob AI Tweaks

| Field | Value | Tag |
|-------|-------|-----|
| `id` | `mob-ai-tweaks` | `[VERIFIED]` |
| `version` | `1.6.4` | `[VERIFIED]` |
| `name` | `Mob AI Tweaks` | `[VERIFIED]` |
| `description` | "Tweaks certain mob AIs and reworks the Wither and Ender Dragon" | `[VERIFIED]` |
| `authors` | `n0t_UN_Owen / NotUnaNancyOwen` | `[VERIFIED]` |
| `license` | `MIT` | `[VERIFIED]` |
| `environment` | `*` (client + server) | `[VERIFIED]` |
| entrypoint `main` | `com.notunanancyowen.MobAITweaks` | `[VERIFIED]` |
| `mixins` | `["mob-ai-tweaks.mixins.json"]` | `[VERIFIED]` |
| `depends.fabricloader` | `>=0.15.11` | `[VERIFIED]` |
| `depends.minecraft` | `~1.20.4` | `[VERIFIED]` |
| `depends.java` | `>=17` | `[VERIFIED]` |
| `depends.fabric-api` | `*` (**required**) | `[VERIFIED]` |
| `suggests` | `another-mod` (placeholder) | `[VERIFIED]` |

---

## 4. Loader / Minecraft / Java requirement analysis vs the UTD environment

UTD build environment (`gradle.properties`): `minecraft_version=1.20.4`, `yarn_mappings=1.20.4+build.2`, `loader_version=0.15.10`, `fabric_version=0.92.1+1.20.4`, `mod_version=1.3.1-phase9.1`, Java 17 `[VERIFIED]`.

| Requirement | MobAwareness | Mob AI Tweaks | UTD environment | Verdict |
|-------------|--------------|---------------|-----------------|---------|
| Minecraft | `1.20.4` (exact) | `~1.20.4` | `1.20.4` | compatible `[VERIFIED]` |
| Java | `>=17` | `>=17` | Java 17 | compatible `[VERIFIED]` |
| Fabric Loader | `>=0.19.3` | `>=0.15.11` | declared `0.15.10` | **both require a loader newer than the declared UTD loader** `[VERIFIED]` (declaration) / `[UNTESTED]` (actual instance runtime loader) |
| Fabric API | not declared | `*` (required) | `0.92.1+1.20.4` present | satisfied for MAT `[VERIFIED]` |

**Critical identity finding.** *Neither* mod's declared Fabric Loader floor is satisfied by UTD's declared loader `0.15.10`:
- Mob AI Tweaks requires `>=0.15.11` — off by one patch version.
- MobAwareness requires `>=0.19.3` — a substantially higher floor.

Whether Fabric Loader actually refuses to load a mod is evaluated against the loader **installed in the runtime instance**, which is not readable statically from the repository `[UNTESTED]`. The declared dependency values themselves are facts `[VERIFIED]`. If the instance's installed loader is exactly `0.15.10`, Mob AI Tweaks would be rejected (`>=0.15.11`) and MobAwareness definitively rejected (`>=0.19.3`).

> A filename or a `1.20.4` Minecraft tag is **not** proof of compatibility. The loader floor is the first hard gate and it is not satisfied by the declared UTD loader for either mod.

---

## 5. Entrypoints, mixins, access wideners, bundled libraries

| Item | MobAwareness | Mob AI Tweaks |
|------|--------------|---------------|
| Mixin config | `mobawareness.mixins.json` (`required=true`, `compatibilityLevel=JAVA_17`, package `dev.domkss.mobawareness.mixin`) `[VERIFIED]` | `mob-ai-tweaks.mixins.json` (`required=true`, `compatibilityLevel=JAVA_17`, package `com.notunanancyowen.mixin`) `[VERIFIED]` |
| Mixin count | 4 (`LivingEntityMixin`, `MonsterGoalMixin`, `PlayerMixin`, `ServerPlayerGameModeMixin`) `[VERIFIED]` | 14 client + ~76 common `[VERIFIED]` |
| Refmap | `mobawareness-1.20.4-common-common-refmap.json` `[VERIFIED]` | `mob-ai-tweaks-refmap.json` `[VERIFIED]` |
| Access widener | none declared `[VERIFIED]` | none declared `[VERIFIED]` |
| Bundled (JiJ) libraries | `jconfiglib-1.1.7.jar` (config library) `[VERIFIED]` | none declared `[VERIFIED]` |
| Build template | Architectury-injected common module present (`architectury_inject_mobawareness_common_…/PlatformMethods.class`; refmap name `…-common-common-refmap.json`) `[VERIFIED]` | plain Fabric (no architectury artifacts) `[VERIFIED]` |

---

## 6. Class and package inventory (relevant)

### 6.1 MobAwareness `dev.domkss.mobawareness`

| Package | Classes |
|---------|---------|
| (root) | `MobAwarenessMod` `[VERIFIED]` |
| `config` | `ModConfig` `[VERIFIED]` |
| `fabric` | `MobAwarenessModFabric` `[VERIFIED]` |
| `fabric.client` | `MobAwarenessModFabricClient` `[VERIFIED]` |
| `fabric.config.gui` | `ConfigGuiBuilder`, `ModMenuIntegration` `[VERIFIED]` |
| `goals` | `AttractedToArtificialLightGoal` (+ inner `LightSource`), `AttractedToPlayerSoundGoal`, `BaseRaidGoal` `[VERIFIED]` |
| `mixin` | `LivingEntityMixin`, `MonsterGoalMixin`, `PlayerMixin`, `ServerPlayerGameModeMixin` `[VERIFIED]` |
| `sound` | `PlayerSoundHooks` (+ `PlayerSoundTracker`, `PlayerSoundType`, `SoundHit` referenced from bytecode) `[VERIFIED]` |

### 6.2 Mob AI Tweaks `com.notunanancyowen`

`MobAITweaks` (main initializer), `com.notunanancyowen.mixin` (~90 mixins), `com.notunanancyowen.goals` (custom `Goal` implementations such as `VillagerEatItemToHealGoal`, `VillagerSpecificRoleGoal`, `HostileMobRandomlySitDownGoal`) `[VERIFIED]`.

---

## 7. Licence and redistribution restrictions

### 7.1 MobAwareness — `ARR` (All Rights Reserved) `[VERIFIED — LICENSE file in JAR]`

Verbatim-relevant clauses:
- Redistribution of the **unmodified compiled** form is permitted only if the licence text is unaltered, no files are added/removed/modified, and it is not re-hosted on unauthorised platforms.
- **"Modification, reverse engineering, decompilation, or creation of derivative works … is strictly prohibited without prior written permission."** `[VERIFIED]`
- **"Distribution of source code, whether modified or unmodified, is strictly prohibited without prior written permission."** `[VERIFIED]`

Consequence for UTD: no code reuse, no source-linked integration, no derivative adapter distributed with UTD. MobAwareness may only ever be shipped/consumed as an unmodified binary — and it is not being adopted here.

### 7.2 Mob AI Tweaks — `MIT` `[VERIFIED — fabric.mod.json]`

Permissive; reuse with attribution is allowed. **However**, the task constraint "do not copy code from either mod" still governs this audit — no code was copied from either JAR.

---

## 8. Summary identity verdict

| Aspect | MobAwareness | Mob AI Tweaks |
|--------|--------------|---------------|
| Target MC | 1.20.4 | 1.20.4 |
| Java | 17+ | 17+ |
| Loader floor vs UTD declared `0.15.10` | **UNMET** (`>=0.19.3`) | **UNMET** (`>=0.15.11`) |
| Fabric API needed | no | yes (present in UTD env) |
| Bundled libs | jconfiglib (JiJ) | none |
| Licence | ARR (no reuse) | MIT |
| Mechanism | 4 mixins, goal injection into `HostileEntity` ctor | ~90 mixins, deep AI/movement/targeting rework |

Neither file's name proves compatibility, and the loader-floor evidence already shows both declare a requirement above UTD's declared loader. Runtime acceptance is `[UNTESTED]`.
