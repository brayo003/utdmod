# Runtime Artifact Identity — Phase 2.1

READ-ONLY artifact inspection. All values below are **direct observations** (`[SRC]`/command output), not inferences. Commands were run in `/home/lenovo/Git/new_world`.

---

## 1. Actual instance identity

| Item | Value | Evidence |
|---|---|---|
| Instance path | `/home/lenovo/.minecraft/instances/utd` | `ls -la` (instance root) |
| Minecraft version | **1.20.4** | `/home/lenovo/.minecraft/versions/1.20.4/1.20.4.json`; loader version json `inheritsFrom: 1.20.4` |
| **Fabric Loader version (actual instance)** | **0.18.1** | `/home/lenovo/.minecraft/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.json` (`"id": "fabric-loader-0.18.1-1.20.4"`); `/home/lenovo/.minecraft/instances/utd/.fabric/remappedJars/minecraft-1.20.4-0.18.1/` |
| Fabric Loader jar (size) | 24,445,539 bytes | `ls -la` / `stat` |
| Fabric Loader jar SHA-256 | `9221ab461a491bf9661cd8e773a5e662aaa43d600fa7970b8c12bbfb0431b838` | `sha256sum` |
| Fabric Loader jar integrity | **OK** (no errors) | `unzip -t` → "No errors detected in compressed data" |
| Fabric API version | **0.97.3+1.20.4** | `fabric.mod.json` of `fabric-api-0.97.3+1.20.4.jar` |
| Java | 17 (project + mod constraint `java >=17`) | `gradle.properties` (`org.gradle.java.home=java-17`); JAR manifests |

> **Do NOT infer the Loader version from `gradle.properties`.** The Gradle declaration is `loader_version=0.15.10` (build-time dependency), which is **not** the instance runtime version. The instance runtime is **0.18.1**.

### Loader-version evidence conflict resolution

| Evidence | Value | Weight |
|---|---|---|
| `versions/fabric-loader-0.18.1-1.20.4/` present | 0.18.1 | Direct |
| `.fabric/remappedJars/minecraft-1.20.4-0.18.1/` present | 0.18.1 | Direct (Loom remap dir names the loader) |
| `gradle.properties` `loader_version` | 0.15.10 | **Build-only; not runtime** |
| `utdmod-1.4.0-road-ecology.jar` depends `fabricloader >=0.15.10` | minimum, not actual | Constraint only |

Conclusion: runtime Loader = **0.18.1**.

---

## 2. Installed mods (loadable directory)

`/home/lenovo/.minecraft/instances/utd/mods/` (from `ls -la`):

| File | Size (bytes) | Loadable? |
|---|---|---|
| `baritone-api-fabric-1.10.7.jar` | 4,808,368 | yes |
| `baritone-standalone-fabric-1.10.4.jar` | 1,492,577 | yes |
| `fabric-api-0.97.3+1.20.4.jar` | 2,187,523 | yes |
| `utdmod-1.3.jar.bak-20261112-174713` | 2,535,971 | no (`.bak…`) |
| `utdmod-1.3.jar.bak-20261115-170506` | 2,556,741 | no (`.bak…`) |
| `utdmod-1.3.jar.bak-20261117-064321` | 2,599,147 | no (`.bak…`) |
| `utdmod-1.3.jar.bak-phase9-pre` | 2,563,255 | no (`.bak-phase9-pre`) |
| `utdmod-1.4.0-road-ecology.jar` | 2,660,798 | yes |

- **MAT installed?** No.
- **MobAwareness installed?** No.
- **Duplicate/conflicting live UTD versions?** No — only one `.jar` (the rest are `.bak*` and are not loaded by Fabric).
- **Duplicate/conflicting enhancement versions?** None of either mod present.

---

## 3. Installed UTD JAR identity

| Field | Value | Evidence |
|---|---|---|
| Path | `/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.4.0-road-ecology.jar` | `ls` |
| Size | 2,660,798 bytes | `ls` |
| **SHA-256** | `110283ff44c3bd111482e3a2a8493571146811a3718f1f79d2a25337fd5e75be` | `sha256sum` |
| `fabric.mod.json` id | `utdmod` | `unzip -p … fabric.mod.json` |
| version | `1.4.0-road-ecology` | same |
| name | `UTD Mod` | same |
| main entrypoint | `com.utdmod.UTDMod` | same |
| client entrypoint | `com.utdmod.client.UTDModClient` | same |
| depends | `minecraft 1.20.4`, `fabricloader >=0.15.10`, `fabric-api *` | same |

> Note: Project `gradle.properties` declares `mod_version=1.3.1-phase9.1`; the installed artifact reports `1.4.0-road-ecology`. The installed JAR (not the Gradle file) is authoritative for what the instance loads.

---

## 4. Downloaded enhancement artifacts

`/home/lenovo/Git/new_world/assets/`:

| Artifact | Size (bytes) | SHA-256 | Declared `fabricloader` | Declared `minecraft` |
|---|---|---|---|---|
| `mob-ai-tweaks-1.6.4-1.20.4.jar` | 363,773 | `683668a5e7d99125f6f796c94d669fc7f96ab816e1887911284376a4bc6503d3` | `>=0.15.11` | `~1.20.4` |
| `mobawareness-1.20.4-fabric-1.0.0.jar` | 396,560 | `3f0d596d63f37f25a2c956bf580e2e6996256c8c8ffda62f3bda044ca99ed4bd` | `>=0.19.3` | `1.20.4` |

Extracted MAT tree (read-only copy) also exists at `/home/lenovo/Git/new_world/assets/mob-ai-tweaks-1.6.4-1.20.4/`.

MAT `fabric.mod.json` highlights (`[SRC]`):
- id `mob-ai-tweaks`, version `1.6.4`, environment `*`
- entrypoint `com.notunanancyowen.MobAITweaks`
- mixins `mob-ai-tweaks.mixins.json`
- depends: `fabricloader >=0.15.11`, `minecraft ~1.20.4`, `java >=17`, `fabric-api *`

MobAwareness `fabric.mod.json` highlights (`[SRC]`):
- id `mobawareness`, version `1.0.0`, environment `*`
- entrypoints `…fabric.MobAwarenessModFabric` / `…fabric.client.MobAwarenessModFabricClient` / modmenu integration
- mixins `mobawareness.mixins.json`
- depends: `fabricloader >=0.19.3`, `minecraft 1.20.4`, `java >=17`
- bundles `jconfiglib-1.1.7.jar`

---

## 5. Compatibility matrix (constraint-level, static)

| Mod | Requires Loader | Instance Loader | Satisfied? | Verdict |
|---|---|---|---|---|
| Mob AI Tweaks 1.6.4 | `>=0.15.11` | 0.18.1 | **Yes** | **PASS (constraint)** |
| Mob Awareness 1.0.0 | `>=0.19.3` | 0.18.1 | **No** | **FAIL / BLOCKED (constraint)** |
| UTD 1.4.0-road-ecology | `>=0.15.10` | 0.18.1 | **Yes** | **PASS (constraint)** |

| Mod | Requires Minecraft | Instance MC | Satisfied? |
|---|---|---|---|
| Mob AI Tweaks 1.6.4 | `~1.20.4` | 1.20.4 | Yes |
| Mob Awareness 1.0.0 | `1.20.4` | 1.20.4 | Yes |
| UTD 1.4.0-road-ecology | `1.20.4` | 1.20.4 | Yes |

| Mod | Requires Fabric API | Instance Fabric API | Satisfied? |
|---|---|---|---|
| Mob AI Tweaks 1.6.4 | `*` | 0.97.3+1.20.4 | Yes |
| Mob Awareness 1.0.0 | (none declared) | 0.97.3+1.20.4 | n/a |
| UTD 1.4.0-road-ecology | `*` | 0.97.3+1.20.4 | Yes |

> **Runtime compatibility is NOT EXERCISED.** The above is a static constraint check only. No runtime test was performed (prohibited this phase).

---

## 6. `mob_conditioning_enabled` state

| Item | Finding | Evidence |
|---|---|---|
| Instance override file (`utd-mod-config.properties`) | **Absent** | `find /home/lenovo/.minecraft/instances/utd -iname '*.properties'` → only `config/fabric/indigo-renderer.properties` |
| Config mechanism | **Classpath resource inside the UTD JAR** (no external override is read) | `UTDMod.loadConfig()` uses `getResourceAsStream("utd-mod-config.properties")` |
| Installed-JAR bundled config | `utd-mod-config.properties` is present (2,484 bytes) but **does NOT contain `mob_conditioning_enabled`** | `unzip -p …/utdmod-1.4.0-road-ecology.jar utd-mod-config.properties \| grep mob_conditioning` → no match |
| Source-tree bundled config | `mob_conditioning_enabled=false` is present | `/home/lenovo/Git/new_world/src/main/resources/utd-mod-config.properties:99` |
| Effective runtime value | **`false`** (key absent → `getProperty(KEY_ENABLED, "false")` → `false`) | `MobConditioningConfig.java:30` |

**Additional installed-JAR config state (`[SRC]`):** the installed JAR's bundled config sets `modal_enabled=true`, `semantic_telemetry_enabled=true`, `semantic_telemetry_persist=true` (lines 85–90 of the bundled resource). By contrast, the **source-tree** resource sets `modal_enabled=false`. → The installed JAR predates the current source config and runs with the **modal substrate ACTIVE**.

**Verdict: NOT EXERCISED.** The instance cannot enable UTD General Mobs conditioning through any external file (none is read). Enabling it requires a **JAR-level resource change or a rebuilt UTD JAR** (the source resource now carries the key, but the installed JAR does not). A test configuration must be explicitly authorized and created in a future phase.

---

## 7. Historical environment note (Loader relatability)

`/home/lenovo/.minecraft/instances/utd/fabricloader.log` records at `2025-12-07 04:18:20`:

```
net.fabricmc.loader.impl.util.ExceptionUtil$WrappedException: java.io.IOException: error reading
/home/lenovo/.minecraft/versions/fabric-loader-0.18.1-1.20.4/fabric-loader-0.18.1-1.20.4.jar
Caused by: java.util.zip.ZipException: zip END header not found
```

Resolution: the current loader jar (mtime `2025-12-07 04:41:23`) is **23 minutes newer** than the log entry and **passes `unzip -t`**. The error is **stale**; the current artifact is intact. This is recorded for provenance, not as a live blocker.
