# NOX_ARTIFACT_IDENTITY.md

Phase: **UTD GENERAL MOBS — PHASE 2.2** (Gate A, §3.1)
Status: **COMPLETE**
Evidence class: `[SRC]` (container inspection) + `[ARTIFACT]` (hash/registry identity)

---

## 1. Local artifact

| Field | Value |
|---|---|
| Path | `/home/lenovo/Git/new_world/assets/nox-2.7.1+1.20.4.jar` |
| Filename | `nox-2.7.1+1.20.4.jar` |
| File size | **750,303 bytes** |
| SHA-256 | `3087d43dfa89cf5f14e76f850d4eaaa4ac4c584eeb9b86663ea1a3e43bbe4eb9` |
| SHA-1 | `f998f2722fe50b3ef3cbf4ba22e1d5dae0c07c99` |
| Container test | `unzip -t` clean |
| mtime | 2026-11-18 02:07:16 +0300 |

Evidence: [evidence/artifact_hashes.txt](evidence/artifact_hashes.txt)

## 2. Registry provenance (source of truth)

Official Modrinth version API: `https://api.modrinth.com/v2/project/nox-renoxed/version/2.7.1+1.20.4`

| Field | Registry value | Local match |
|---|---|---|
| version_id | `VHOQS9DY` | — |
| project_id | `zJMkwiX4` | — |
| version_number | `2.7.1+1.20.4` | YES |
| filename | `nox-2.7.1+1.20.4.jar` | YES |
| primary file size | **750,303** | YES (exact) |
| primary file SHA-1 | `f998f2722fe50b3ef3cbf4ba22e1d5dae0c07c99` | **YES (byte-identical)** |
| game_versions | `["1.20.4"]` | YES |
| loaders | `["fabric","quilt"]` | Fabric present |
| version_type | `release` | — |
| date_published | 2024-03-26 | — |
| environment | `server_only` (registry classification) | see §4 |
| required dependency project | `codAaoxh` = **MidnightLib** | see §5 |
| download URL | `https://cdn.modrinth.com/data/zJMkwiX4/versions/VHOQS9DY/nox-2.7.1%2B1.20.4.jar` | — |

**Conclusion:** the local JAR is the exact, unmodified official 2.7.1+1.20.4 release (SHA-1 identity match against the registry's primary file). No substitution of the 1.21 release or any other Nox version occurred. `[ARTIFACT]`

## 3. `fabric.mod.json` (embedded)

Source: [evidence/nox.fabric.mod.json](evidence/nox.fabric.mod.json)

| Key | Value |
|---|---|
| id | `nox` |
| version | `2.7.1+1.20.4` |
| name | `Nox: Renoxed` |
| description | "Mob and difficulty overhaul. Ported to 1.20." |
| authors | `SciRave, qxeii` |
| license | **MPL-2.0** |
| environment (declared) | `*` (both) |
| entrypoints.main | `net.scirave.nox.Nox` |
| entrypoints.client | `net.scirave.nox.NoxClient` |
| entrypoints.fabric-datagen | `net.scirave.nox.datagen.DataGenInit` |
| mixins | `nox.mixins.json` (`"required": true`) |
| accessWidener | `nox.accesswidener` |
| homepage | `https://modrinth.com/mod/nox-renoxed` |
| sources | `https://github.com/qxeii/nox-renoxed` |

### Dependency block (mandatory)

| Dependency | Requirement | Present in UTD instance? |
|---|---|---|
| `fabricloader` | `>=0.14.6` | YES (0.18.1 satisfies) |
| `fabric` (Fabric API) | `*` | YES (0.97.3+1.20.4) |
| `minecraft` | `1.20.X` | YES (1.20.4) |
| `java` | `>=17` | YES |
| **`midnightlib`** | **`>=1.4.1`** | **NO — not installed** |

### Bundled nested JARs (`jars[]`)

| Nested JAR | Purpose |
|---|---|
| `META-INF/jars/polymer-core-0.7.6+1.20.4.jar` | Polymer — server-side custom-block/registry sync stack |
| `META-INF/jars/common-protection-api-1.0.0.jar` | Claim/protection API bridge |

## 4. Side classification

`fabric.mod.json` declares `environment: "*"` (client+server) and ships a `client` entrypoint (`NoxClient`). The Modrinth registry classifies the version as `server_only`. These are consistent in practice: gameplay logic is server-authoritative, and the client entrypoint is used only for optional rendering hooks. Polymer is used to keep the Nox custom cobweb block server-side-visible without a client mod.

## 5. Mixin configuration

Source: [evidence/nox.mixins.json](evidence/nox.mixins.json)

| Property | Value |
|---|---|
| `required` | `true` (no graceful failure — a mixin apply failure is fatal) |
| `minVersion` | `0.8` |
| `package` | `net.scirave.nox.mixin` |
| `compatibilityLevel` | `JAVA_17` |
| `mixins` count | **73** |
| `client` group | none declared (all apply on both sides) |
| `injectors.defaultRequire` | `1` (every injection point is mandatory) |
| `refmap` | `nox-refmap.json` |

Full mixin list and per-class targets: see [NOX_IMPLEMENTATION_AUDIT.md](NOX_IMPLEMENTATION_AUDIT.md) and [evidence/nox_refmap_targets.txt](evidence/nox_refmap_targets.txt).

## 6. Access widener

Source: [evidence/nox.accesswidener](evidence/nox.accesswidener)

```
accessWidener	v1	intermediary
accessible	class	net/minecraft/class_1383$class_3744
accessible	class	net/minecraft/class_1571$class_1574
accessible	class	net/minecraft/class_1577$class_1578
accessible	class	net/minecraft/class_1545$class_1546
accessible	class	net/minecraft/class_1551$class_1558
accessible	class	net/minecraft/class_1621$class_1625
```

Six inner classes are widened to `accessible` (Ender-Dragon phase states and illager/raider brain tasks). This is a load-time contract: the widener is non-optional.

## 7. Configuration system

Nox uses **MidnightLib** (`eu.midnightdust.lib.config.MidnightConfig`). `NoxConfig.init(MOD_ID, NoxConfig.class)` turns the class's `public static` fields into persisted config keys. Because MidnightLib is a **required** dependency and is bundled only as a declared dependency (not as a nested jar), **Nox cannot load without MidnightLib being installed separately.**

Full extracted key list: [evidence/nox_config_keys.txt](evidence/nox_config_keys.txt).

## 8. Runtime/config resources shipped in the JAR

| Resource | Purpose |
|---|---|
| `assets/nox/icon.png` | icon |
| `assets/nox/lang/en_us.json`, `ko_kr.json` | translations |
| `data/nox/tags/blocks/always_mine.json` | blocks Nox mobs will always mine (terrain interaction) |
| `data/nox/tags/blocks/cant_mine.json` | blocks Nox mobs will never mine |
| `data/nox/tags/items/{fireproof,mob_armor,mob_tools}.json` | Nox difficulty-scaling item tags |
| `data/c/tags/items/fireproof.json` | common tag interop |
| `data/minecraft/tags/blocks/sword_efficient.json` | overrides a vanilla tag |
| `LICENSE_nox` | MPL-2.0 text (17,098 bytes) |

## 9. Gate A §3.1 checklist

| Requirement | Result |
|---|---|
| Exact filename | PASS — `nox-2.7.1+1.20.4.jar` |
| Minecraft version | PASS — 1.20.4 |
| Loader | PASS — Fabric (also quilt-compatible) |
| Fabric API requirement | PASS — `fabric *` (Fabric API 0.97.3 present) |
| Java requirement | PASS — `>=17` |
| Licence | PASS — MPL-2.0 |
| SHA-256 | PASS — `3087d43d…4eb9` |
| File size | PASS — 750,303 bytes |
| Dependencies | PASS (identified) — `midnightlib >=1.4.1` **MISSING at runtime** |
| Mixin configuration | PASS — 73 mixins, all `required` |
| Configuration resources | PASS — MidnightLib static-field config |
| Server-side / client-side / both | PASS — gameplay server-authoritative; client entrypoint for rendering only |

**Blocking finding for provisioning:** Nox adds a **new mandatory runtime dependency (MidnightLib ≥1.4.1)** that is not present in the UTD instance, plus two bundled behavioral libraries (Polymer, common-protection-api). This is an additional provisioning and compatibility surface that the MAT candidate does not introduce.
