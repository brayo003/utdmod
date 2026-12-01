# Test Instance Identity
## Phase 2.2 Gate B

---

## Instance location
`/home/lenovo/.minecraft/instances/utd-general-mobs-test/`

## Launcher profile entry
```json
{
  "utd-general-mobs-test": {
    "name": "utd-general-mobs-test",
    "gameDir": "/home/lenovo/.minecraft/instances/utd-general-mobs-test",
    "lastVersionId": "fabric-loader-0.18.1-1.20.4",
    "javaDir": "/usr/lib/jvm/java-1.25.0-openjdk-amd64/bin/java",
    "resolution": { "width": 854, "height": 480, "fullscreen": false },
    "memoryMax": 4608,
    "type": "custom",
    "created": "2026-11-18T02:20:00+03:00"
  }
}
```

## Identity

| Item | Value |
|---|---|
| Minecraft version | 1.20.4 |
| Fabric Loader | 0.18.1 |
| Java | /usr/lib/jvm/java-1.25.0-openjdk-amd64 |
| Memory max | 4608 MB |

## Installed mod inventory

| JAR | SHA-256 | Size (bytes) |
|---|---|---|
| fabric-api-0.97.3+1.20.4.jar | `5c11c93b21e0fbcd83dd11c6059479143f3d422bceac4153c3e55806ba9371f1` | 2,187,523 |
| utdmod-1.4.0-road-ecology-mobtest.jar | `528206e4a972719b411e212a4e22078a848eadcb7378e9739b046f84ef0a4416` | 2,691,391 |

No other mods installed in the base L0 instance.

## Staged enhancement (L1 candidate)
MAT JAR staged at: `/home/lenovo/.minecraft/instances/utd-general-mobs-test/staged_enhancement/`
To be moved to `mods/` before L1 runs. NOT yet installed as of Phase 2.2 closure.

## Configuration

`config/mob-ai-tweaks/` directory present (pre-staged). Will be populated from L1 config before L1 run.

## Prohibited items verified absent

| Item | Status |
|---|---|
| MobAwareness | ABSENT ✅ |
| Baritone | ABSENT ✅ |
| Duplicate UTD versions | ABSENT ✅ |
| Nox | ABSENT ✅ |
| Any unrelated AI-changing mod | ABSENT ✅ |

## Original SKLauncher instance preservation

`/home/lenovo/.minecraft/instances/utd/mods/` contents unchanged:
- `baritone-api-fabric-1.10.7.jar`
- `baritone-standalone-fabric-1.10.4.jar`
- `fabric-api-0.97.3+1.20.4.jar`
- `utdmod-1.4.0-road-ecology.jar` (release artifact)

The original instance was not modified during Phase 2.2.
