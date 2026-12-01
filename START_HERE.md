# START HERE — UTD Mod v1.3.1-phase9.1

> **This file replaces the old debug-build instructions.** The previous text described a debug
> build with 25× mining injection and lowered thresholds. It is preserved verbatim at
> [`docs/archive/START_HERE_DEBUG_BUILD.md`](docs/archive/START_HERE_DEBUG_BUILD.md) and must
> not be followed for this release.

## What this build is

A server-authoritative substrate-field mod for **Minecraft 1.20.4 / Fabric**. The world
accumulates activation, memory, field depth and structural resistance per chunk; regions,
path formation, resource succession and presentation respond to that field.

The released candidate is `build/libs/utdmod-1.3.1-phase9.1.jar`. The Phase 9 baseline
`build/libs/utdmod-1.3.jar` is preserved separately.

## Quick start

```bash
./gradlew build
```

Copy `build/libs/utdmod-1.3.1-phase9.1.jar` and
`fabric-api-0.92.1+1.20.4.jar` into the server `mods/` directory.
Requires Minecraft 1.20.4, Fabric Loader 0.15.10+ and Java 17.

Start the server, then as an operator:

```
/utdserver regions
/utdserver perf
```

On a fresh world `regions` reports `total=0`. Walk or mine for several minutes and run it again
to observe formed regions.

## Documentation

| Topic | Document |
|---|---|
| Install, versions, server/client | [`docs/release/INSTALLATION.md`](docs/release/INSTALLATION.md) |
| Properties, system properties, HUD keys | [`docs/release/CONFIGURATION.md`](docs/release/CONFIGURATION.md) |
| Every command and argument | [`docs/release/COMMANDS.md`](docs/release/COMMANDS.md) |
| Public API and companion integration | [`docs/release/API_AND_INTEGRATION.md`](docs/release/API_AND_INTEGRATION.md) |
| Gameplay, regions, persistence, exploration | [`docs/release/GAMEPLAY_AND_REGIONS.md`](docs/release/GAMEPLAY_AND_REGIONS.md) |
| Known limits and untested paths | [`docs/release/KNOWN_LIMITATIONS.md`](docs/release/KNOWN_LIMITATIONS.md) |
| Performance measurement | [`docs/release/PERFORMANCE.md`](docs/release/PERFORMANCE.md) |
| Release changes | [`CHANGELOG.md`](CHANGELOG.md) |

## Verification

```bash
./gradlew test
```

The Phase 9.1 test run and evidence are recorded under
`simulation_lab/reference/phase9_1_release_closure/`. The Phase 9 baseline evidence under
`simulation_lab/reference/phase9_release_hardening/` is historical and unchanged.

## Important limitations

- No real third-party mod integration was demonstrated (BLOCKED in this environment).
- No human hand-input playtest was performed.
- Nether/End live persistence and two-client multiplayer are reported honestly in the Phase 9.1
  evidence; do not assume them from the overworld result.
