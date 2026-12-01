# Provenance Table (G-12)

**Generated:** 2026-11-29 (UTC)
**Purpose:** Authoritative table of JAR SHA-256 values for UTD, all companions and Baritone.

All hashes were computed offline with `sha256sum` against the exact files referenced by
`build.gradle` / `gradle.properties`. No live session was required.

## UTD Mod

| Component | Version | SHA-256 | Source |
|---|---|---|---|
| Main JAR | `1.4.0-road-ecology` | `a9bb44742335a509f13e980ec7ff0ab666c867adae3de7b92ae8a3a7f626a57e` | `build/libs/utdmod-1.4.0-road-ecology.jar` |
| Sources JAR | `1.4.0-road-ecology` | `9c20c5c7b983bee20a07131ce6c8a9c784ee18af1a2e2fae8a5eeae911f31622` | `build/libs/utdmod-1.4.0-road-ecology-sources.jar` |

## JustQuests (optional integration)

| Component | Version | SHA-256 | Source |
|---|---|---|---|
| Main JAR | `fabric-1.20.4-0.5.3` | `a082dd3cb06e092740d5c964bd870a688c3d6bc20f404663da04e043032854f2` | `assets/JustQuests-fabric-1.20.4-0.5.3.jar` |
| Sources JAR | n/a | n/a | not shipped in `assets/` |

Build note: `build.gradle` compiles against a build-tree sanitized copy
(`build/companion/JustQuests-fabric-1.20.4-0.5.3-sanitized.jar`). The sanitized copy changes only
the Loom `fabric.mod.json` attribute; the original file above remains the provenance artefact.

## Scriptor (optional integration)

| Component | Version | SHA-256 | Source |
|---|---|---|---|
| Main JAR | `1.2.1-1.20.4-fabric-sgd` | `730d23d070932d91525272befabd6b4b08b143e9bf363f679fc0edd429c668ad` | `assets/scriptor-1.2.1-1.20.4-fabric-sgd.jar` |
| Sources JAR | n/a | n/a | not shipped in `assets/` |

## Jade (optional client integration)

| Component | Version | SHA-256 | Source |
|---|---|---|---|
| Main JAR | `fabric-13.3.1` | `1e1356fb4082610d211186fb795144e964e4cb499e31efe4a4d413b76be654da` | `assets/Jade-1.20.4-fabric-13.3.1.jar` |
| Sources JAR | n/a | n/a | not shipped in `assets/` |

## Architectury (Scriptor compile-time dependency)

| Component | Version | SHA-256 | Source |
|---|---|---|---|
| Main JAR | `11.1.17-fabric` | `0762da4c5697abe1f87997dbdd6f2823420b7cc6c05aa4768c08318252e04903` | `assets/architectury-11.1.17-fabric.jar` |

## Fabric API (compile/runtime dependency)

| Component | Version | SHA-256 | Source |
|---|---|---|---|
| Main JAR | `0.97.3+1.20.4` | `5c11c93b21e0fbcd83dd11c6059479143f3d422bceac4153c3e55806ba9371f1` | `assets/fabric-api-0.97.3+1.20.4.jar` |

## Baritone (harness-only, optional)

| Component | Version | SHA-256 | Source |
|---|---|---|---|
| API JAR | `1.10.4` | `13e4928c4ee4e2d9231df0efbb47ee8b983359ab53cb03886f374ac28d30ae65` | `/home/lenovo/Git/baritone-api-fabric-1.10.4.jar` |

## Notes

- **Optional integrations:** JustQuests and Scriptor are only loaded if present; `IntegrationManager`
  gates them behind `FabricLoader.isModLoaded` and reflective class loading.
- **Jade:** discovered by Jade through the `jade` entrypoint; never referenced by UTD's main
  entrypoint.
- **Baritone:** only required by the live harness for S3-D/S6-C; not loaded by UTD.
- **No hash was rewritten from a historical record.** All values above were computed from the files
  present in this workspace on the date shown.

## Status

| Component | Status |
|---|---|
| UTD JARs | **RECORDED** |
| JustQuests | **RECORDED** |
| Scriptor | **RECORDED** |
| Jade | **RECORDED** |
| Architectury | **RECORDED** |
| Fabric API | **RECORDED** |
| Baritone API | **RECORDED** |
