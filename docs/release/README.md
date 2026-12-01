# UTD Mod — Release Documentation (v1.3.1-phase9.1)

This directory is the authoritative player and integrator documentation for the Phase 9.1
release-closure build. It describes the **actual implementation** in this repository; every
command, configuration key and API member below was checked against source.

| Document | Contents |
|---|---|
| [INSTALLATION.md](INSTALLATION.md) | Requirements, build, install, server/client setup |
| [CONFIGURATION.md](CONFIGURATION.md) | Bundled properties, system properties, HUD controls |
| [COMMANDS.md](COMMANDS.md) | Every registered command and its arguments |
| [API_AND_INTEGRATION.md](API_AND_INTEGRATION.md) | Public read/write API, region listeners, adapter example |
| [GAMEPLAY_AND_REGIONS.md](GAMEPLAY_AND_REGIONS.md) | Player-facing behaviour, region lifecycle, persistence |
| [KNOWN_LIMITATIONS.md](KNOWN_LIMITATIONS.md) | Unsupported states, untested paths, design limits |
| [PERFORMANCE.md](PERFORMANCE.md) | Instrumentation, measurement method, limitations |

Release-wide changes are listed in [../../CHANGELOG.md](../../CHANGELOG.md).

## Artifact identity

| Field | Value |
|---|---|
| Mod id | `utdmod` |
| Version | `1.3.1-phase9.1` |
| Minecraft | 1.20.4 |
| Fabric Loader | 0.15.10 or newer (tested with 0.18.1 at runtime) |
| Fabric API | 0.92.1+1.20.4 |
| Java | 17 |
| Baseline artifact | `build/libs/utdmod-1.3.jar` (Phase 9, preserved) |
| Phase 9.1 artifact | `build/libs/utdmod-1.3.1-phase9.1.jar` |

The exact SHA-256 of the tested Phase 9.1 jar is recorded in
`simulation_lab/reference/phase9_1_release_closure/ARTIFACT_MANIFEST.json`.

## Historical documentation

`START_HERE.md` at the repository root previously described a debug build with mining injection
and lowered thresholds. That text is preserved verbatim as
[`docs/archive/START_HERE_DEBUG_BUILD.md`](../archive/START_HERE_DEBUG_BUILD.md) and is **not**
valid for this build. The root `START_HERE.md` now describes the release workflow.
