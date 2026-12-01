# 07 — Mod selection and comparison

This is a recommendation only; no mod was installed, removed or configured.

## Primary recommendations

### Magic: Scriptor (PRIMARY candidate)

The local JAR declares `scriptor`, contains its own gameplay classes and requires Architectury. It is a complete magic gameplay candidate rather than merely an API library. Its metadata identifies Fabric and Minecraft >=1.19.2; the filename is the 1.20.4 build. Architectury is present. No source connection from UTD to Scriptor was found. Retain it as the single magic system candidate, then verify the actual instance loader and inspect available event/API classes before designing an adapter.

The Spell Library is not identified by its own metadata as Scriptor’s dependency. Its local binary contains spell registry, spell casting/mana and ritual-manager machinery, so it is a separate gameplay-capable magic ecosystem, not just a passive dependency. It has incompatible declared Minecraft/Loader ranges for this project and a missing `registry-helper-lib`. Do not select it alongside Scriptor on the current evidence.

### AI: MobAwareness is the best conceptual fit, but DEFER / UNVERIFIED

MobAwareness observes player/light/sound context, which offers the clearest information channel for UTD to observe. Local bytecode exposes `PlayerSoundTracker.getNearestSound(...)`, so a technically visible read surface exists. It is not documented here as a stable supported API, and its local minimum Loader is 0.19.3 versus project 0.15.10 (ARR license). Thus it is a strategic candidate, not currently deployable proof.

Mob AI Tweaks has narrow mob changes and Wither/Dragon overhaul, not a demonstrated general observation API; local Loader minimum 0.15.11 also exceeds project declaration. Nox is a broad AI/difficulty overhaul, requires absent MidnightLib and is most likely to overlap with UTD’s mob conditioning while offering no observed adapter. None should be added as an integrated primary until the target instance can satisfy dependencies and an API/event boundary is verified. If forced to choose a single candidate for future evaluation, evaluate MobAwareness first; keep vanilla AI authoritative in UTD’s current conservative design.

## Candidate matrix

| System | Adds | Overlap with UTD | API evidence | Recommendation |
|---|---|---|---|---|
| MobAwareness | Player/light/sound-reactive mob awareness | General mob behavior conditioning | Bytecode exposes `PlayerSoundTracker.getNearestSound`; support stability is not documented | UNVERIFIED / DEFER; strongest future AI integration candidate |
| Mob AI Tweaks | Select mob AI changes and Wither/Dragon rework | Some behavior changes; not an ecological field system | Mixins/goals visible; public API not established | OPTIONAL / DEFER, if those mobs are desired |
| Nox | Broad mob/difficulty overhaul | High with UTD mob behavior actuator and world threats | Mixins, requires missing MidnightLib; no UTD API path | REJECT for present runtime bundle |
| Scriptor | Player-facing magic and spell content | UTD ritual/block mechanics overlap only partially | Local package and upstream docs; no UTD adapter | PRIMARY magic candidate pending runtime check |
| The Spell Library | Spell registry, spells/mana and rituals in local binary | Separate magic gameplay-capable ecosystem | Public spell/ritual classes; not Scriptor dependency; missing runtime deps | REJECT for current target runtime |
| JustQuests | Datapack quest book | UTD research/experiment commands are not quests | Mod entrypoint; quest API not verified | OPTIONAL, low priority |
| Architectury | Cross-platform mod API | None; infrastructure | Required by Scriptor metadata | KEEP AS DEPENDENCY |
| Fabric API | Fabric hooks/events/registries/networking | Infrastructure used directly by UTD | Build dependency and local JAR | KEEP, align one version with target loader |

## Compatibility conclusion

The asset bundle is not ready to be copied wholesale into the declared project runtime: at minimum JustQuests, Mob AI Tweaks, MobAwareness and Spell Library declare loader minimums above 0.15.10; Spell Library additionally targets `~1.20.1` and requires an absent library; Nox requires absent MidnightLib. Nox's nested Polymer dependencies do not satisfy MidnightLib. Update/selection decisions must be made against the actual SKLauncher profile and the mod versions intended for the live session.
