# 06 — `/assets` inventory and compatibility

## Scope

`assets/` contains 1,844 filesystem files, including eight top-level JARs and exploded copies of several JAR contents. The exploded trees are not separately installed mods. JAR claims below come from local `fabric.mod.json` and archive entries; presence under `/assets` does not prove installation or loading. `run/mods` and `test_server/mods` are separate local candidates, not evidence of the user's SKLauncher profile.

## Project runtime baseline

Current `build.gradle`/`gradle.properties`: Minecraft 1.20.4; Yarn `1.20.4+build.2`; Loader 0.15.10; Fabric API 0.92.1+1.20.4; Java 17. Loom 1.4.6. The checked-in Gradle wrapper properties target Gradle 8.6; this audit did not run a build. README/build files are pre-existing dirty changes. `run/mods` contains Baritone JAR; `test_server/mods` contains Baritone, Fabric API 0.97.2 and `utdmod-1.3.jar`. Neither proves the active launcher profile.

## Top-level JARs

| JAR / id | Local metadata and role | Requirements / risk | Recommendation |
|---|---|---|---|
| `fabric-api-0.97.3+1.20.4.jar` / `fabric-api` | Fabric core API umbrella; nests module JARs; Apache-2.0. | Its declared MC range covers 1.20.4, Loader >=0.15.1. Newer than build declaration 0.92.1. | KEEP as infrastructure; use one compatible version. |
| `architectury-11.1.17-fabric.jar` / `architectury` | Multiplatform infrastructure API; LGPL-3; has common/client/server entrypoints and mixins. | Minecraft `~1.20.3-` metadata range includes 1.20.4; loader >=0.14; Fabric API >=0.66. | KEEP AS DEPENDENCY for Scriptor. |
| `scriptor-1.2.1-1.20.4-fabric-sgd.jar` / `scriptor` | Magic gameplay/content, GPL metadata; packaged classes under `com/ssblur/scriptor`; mixins/access widener. | Declares Minecraft >=1.19.2, Fabric and Architectury >=6.2.43. Local pair appears version-targeted for 1.20.4. No UTD adapter/API use found. | PRIMARY magic candidate, subject to actual runtime/API check. |
| `the-spell-library-1.0.8.jar` / `the-spell-library` | Spell/ritual developer library with its own items, spell, ritual, mixin classes; CC0. | Declares MC `~1.20.1`, Loader >=0.16.14 and missing `registry-helper-lib`; does not match declared MC1.20.4/Loader0.15.10. Not metadata-declared as Scriptor dependency. | REJECT for this runtime; not a Scriptor dependency. |
| `mobawareness-1.20.4-fabric-1.0.0.jar` / `mobawareness` | Reaction to players/light/sound; classes in `dev/domkss/mobawareness`; ARR; nested jconfiglib. | Loader >=0.19.3 in local metadata, while project declares 0.15.10. No public UTD-facing API identified in visible package metadata. | UNVERIFIED/DEFER despite conceptual fit. |
| `mob-ai-tweaks-1.6.4-1.20.4.jar` / `mob-ai-tweaks` | Specific mob AI changes and Wither/Dragon rework; MIT; mixins/goals/dataholders. | Loader >=0.15.11, one patch above project declaration. Metadata has no integration API. | OPTIONAL/DEFER; not primary UTD sensor provider. |
| `nox-2.7.1+1.20.4.jar` / `nox` | Mob and difficulty overhaul; MPL-2.0; mixins/access widener; nested Polymer and protection API. | Requires `midnightlib >=1.4.1`, absent from top-level assets and not nested. Broad behavior overlap risk. | REJECT for current bundle unless dependency/runtime resolved and overhaul desired. |
| `JustQuests-fabric-1.20.4-0.5.3.jar` / `justquests` | Datapack-driven quest book; LGPL-3.0-only; nested fabric-permissions-api. | Loader >=0.16; current project declares 0.15.10. No UTD quest adapter found. | OPTIONAL, defer for runtime compatibility and event boundary. |

## Other content

- Eight top-level JARs above are the directly inventoried candidates.
- Exploded folders for Architectury, JustQuests, Mob AI Tweaks, MobAwareness, Nox, Scriptor and Spell Library contain metadata/mixins/classes/licenses and appear to be unpacked archive copies. They are not separate mod installs.
- Fabric API nests many module JARs; these are components of the aggregate API, not independent game mods.
- The Nox JAR nests Polymer-related libraries, but not the declared MidnightLib requirement.
- `/assets` alone does not reveal SKLauncher instance path, selected profile, enabled mods, or exact runtime Loader. Obtain this from the owner’s instance configuration before a live campaign.

## Local runtime candidates

`run/mods` contains `baritone.jar` and backup; `test_server/mods` contains Baritone, Fabric API 0.97.2 and `utdmod-1.3.jar` plus backup. These are not evidence that any `/assets` candidates were loaded. No Minecraft process was launched.

## External references checked

- MobAwareness project page describes perception/reaction to players, light and sound: https://modrinth.com/mod/mobawareness
- Mob AI Tweaks project page: https://modrinth.com/mod/mob-ai-tweaks/
- Nox Renoxed project page: https://modrinth.com/mod/nox-renoxed/versions
- Scriptor source and documentation: https://github.com/ssblur/scriptor and https://ssblur.com/mods/scriptor.html

These pages corroborate the broad role, not local binary compatibility or a UTD integration API. Local JAR metadata is the compatibility basis used above.

## Local bytecode surface check (JDK `javap`)

Selected public surfaces were inspected with `javap`; this is signature inspection, not source-level behavior verification:

- MobAwareness exposes public `PlayerSoundTracker.get()` and `getNearestSound(World, Vec3d, double, double, LivingEntity): Optional<SoundHit>`, plus `PlayerSoundHooks` event-recording methods. This is a concrete candidate read boundary for UTD sound/perception input, but the mod does not label it a stable external API, and its local metadata Loader minimum remains incompatible with project baseline.
- Scriptor contains `com.ssblur.scriptor.api.ScriptorRegistry.register(String|Identifier, Word)` and `Word` extension type, plus `GenericScriptorTrigger.trigger(ServerPlayerEntity)`. This supports content extension and advancement triggers; it does not by itself prove an event stream for every spell cast or magical effect.
- Mob AI Tweaks exposes config lookups and internal mixin/goal/dataholder classes; no general observation/event API was found in the inspected public surface.
- Nox exposes a large public configuration surface and pervasive entity/goal mixins; no general mod-integration event API was found in the inspected surface.
- Spell Library exposes spell registry and spell/ritual manager classes with casting methods. It is not merely a passive library: the local binary includes spell, mana, ritual and world-effect machinery. Its target-runtime metadata remains incompatible and `registry-helper-lib` is missing. Do not co-install with Scriptor without an explicit design decision and actual compatibility test.

## Local JAR fingerprints

| File | Size (bytes) | SHA-256 |
|---|---:|---|
| `JustQuests-fabric-1.20.4-0.5.3.jar` | 837921 | `a082dd3cb06e092740d5c964bd870a688c3d6bc20f404663da04e043032854f2` |
| `architectury-11.1.17-fabric.jar` | 587429 | `0762da4c5697abe1f87997dbdd6f2823420b7cc6c05aa4768c08318252e04903` |
| `fabric-api-0.97.3+1.20.4.jar` | 2187523 | `5c11c93b21e0fbcd83dd11c6059479143f3d422bceac4153c3e55806ba9371f1` |
| `mob-ai-tweaks-1.6.4-1.20.4.jar` | 363773 | `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` |
| `mobawareness-1.20.4-fabric-1.0.0.jar` | 396560 | `3f0d596d63f37f25a2c956bf580e2e6996256c8c8ffda62f3bda044ca99ed4bd` |
| `nox-2.7.1+1.20.4.jar` | 750303 | `3087d43dfa89cf5f14e76f850d4eaaa4ac4c584eeb9b86663ea1a3e43bbe4eb9` |
| `scriptor-1.2.1-1.20.4-fabric-sgd.jar` | 729562 | `730d23d070932d91525272befabd6b4b08b143e9bf363f679fc0edd429c668ad` |
| `the-spell-library-1.0.8.jar` | 348587 | `3364847a1d854416f0bc9bd230622938ff8f00f2dc5ba8721fd3a0e9820c5c52` |
