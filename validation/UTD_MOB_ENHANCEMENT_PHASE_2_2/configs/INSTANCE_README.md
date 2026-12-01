# UTD GENERAL MOBS — Phase 2.2 TEST INSTANCE

gameDir: `/home/lenovo/.minecraft/instances/utd-general-mobs-test`
Minecraft 1.20.4 · Fabric Loader 0.18.1 (shared version id `fabric-loader-0.18.1-1.20.4`)
Java: see LAUNCHER_PROFILE_ENTRY.json

## Active mods/ (this is the L0 baseline)
- `fabric-api-0.97.3+1.20.4.jar`
- `utdmod-1.4.0-road-ecology-mobtest.jar`  (test-only UTD build; mob_conditioning_enabled=true)

No enhancement mod is installed in `mods/`. This is deliberate: **L0 must have
no enhancement mod installed**. Baritone and MobAwareness are intentionally absent.

## staged_enhancement/ (NOT loaded by Fabric)
Fabric Loader only loads files ending in `.jar` from `mods/`. The genuine candidate
artifacts are kept here so they can be activated per profile without re-downloading:

- `mob-ai-tweaks-1.6.4-1.20.4.jar`  → **selected candidate (MAT)**
- `nox-2.7.1+1.20.4.jar`            → rejected primary candidate, retained on record

## Activating a profile

    cd /home/lenovo/.minecraft/instances/utd-general-mobs-test

    # L0  (baseline, no enhancement) — already the default state:
    rm -f mods/mob-ai-tweaks-*.jar

    # L1 / L2x (MAT present):
    cp staged_enhancement/mob-ai-tweaks-1.6.4-1.20.4.jar mods/
    cp profile_configs/<PROFILE>/general_config.txt config/mob-ai-tweaks/general_config.txt

Never place both `mob-ai-tweaks-*.jar` and `nox-*.jar` in `mods/` at the same time.
Nox additionally requires `midnightlib >= 1.4.1`, which is NOT provisioned.

## Profile map
| Profile | mods/ | config/mob-ai-tweaks/general_config.txt |
|---|---|---|
| L0  | fabric-api + utd test jar only        | (none — not read) |
| L1  | + MAT                                  | profile_configs/L1  |
| L2a | + MAT                                  | profile_configs/L2a (hostile mob AI) |
| L2b | + MAT                                  | profile_configs/L2b (targeting / follow-range) |
| L2c | + MAT                                  | profile_configs/L2c (movement-control; see note) |
| L2d | + MAT                                  | profile_configs/L2d (passive animals) |
| L2e | + MAT                                  | profile_configs/L2e (villager; separate authorisation) |

## Residual, non-isolatable risk (MAT)
`com.notunanancyowen.mixin.MoveControlMixin` and `BodyControlMixin` are applied
**unconditionally** — no config key disables them. They are therefore active in
L1, L2a, L2b, L2c, L2d and L2e alike and cannot be toggled. Any movement-control
difference between L0 and L1 is attributable to this residual, not to a gated feature.

## `crazyMobs`
`crazyMobs` is not a config-file key. MAT registers it as a Minecraft **game rule**
(`GameRuleFactory.createBooleanRule(false)`), default `false`. Do not enable it.

## Status
PROVISIONED — not launched. Runtime validation requires separate authorisation.
