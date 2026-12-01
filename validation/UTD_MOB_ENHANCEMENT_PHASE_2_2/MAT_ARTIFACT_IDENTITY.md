# Mob AI Tweaks 1.6.4 — Artifact Identity

## Identity
- Filename: `mob-ai-tweaks-1.6.4-1.20.4.jar`
- Mod ID: `mob-ai-tweaks`
- Version: `1.6.4`
- Minecraft version: `~1.20.4`
- Fabric Loader minimum: `>=0.15.11`
- Java minimum: `>=17`
- Environment: `*` (both client and server)
- License: MIT
- Source: https://github.com/Unknowneth/Mob-AI-Tweaks
- Homepage: https://www.curseforge.com/minecraft/mc-mods/mob-ai-tweaks

## Hashes
- SHA-256: `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3`
- File size: 363,773 bytes

## Verification
Phase 2.1 recorded SHA-256 prefix: `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3`
Phase 2.2 recalculated: `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3`
Match: PASS

## Dependencies
- fabric-api: * (already installed)
- No additional libraries required (unlike Nox which requires midnightlib)

## Mixin configuration
- File: `mob-ai-tweaks.mixins.json`
- Package: `com.notunanancyowen.mixin`
- Server mixins: 76 (common array) + 14 client-only
- Compatibility level: JAVA_17

## Configuration system
- Text-file based: `mob-ai-tweaks/general_config.txt`
- Blacklist files: `mob-ai-tweaks/blacklists/`
- All keys extracted from MobAITweaks.class bytecode (javap)
- Key config keys relevant to UTD:
  - `villagers_eat_food` (default true)
  - `villagers_have_special_roles` (default true)
  - `sneak_to_approach_animals` (default true)
  - `line_of_sight_rework` (default true)
  - `crazyMobs` (default false per Phase 2.1 audit)
  - `chickens_flee_from_mobs` (default true)
  - `chickens_shed_feathers` (default true)
  - `melee_mobs_jump_to_reach` (default true)

## Ungated risk
- `MoveControlMixin` present in common mixin array with no corresponding configuration key.
  Movement control is modified unconditionally. Cannot be disabled.
