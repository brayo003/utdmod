# UTD Test Build Report
## Phase 2.2 Gate C

---

## Isolated source tree

| Item | Value |
|---|---|
| Location | `validation/UTD_MOB_ENHANCEMENT_PHASE_2_2/isolated_build/` |
| Original source | `src/` (project root) |
| Gradle root | `validation/UTD_MOB_ENHANCEMENT_PHASE_2_2/isolated_build/` |
| Isolation method | Full directory copy of original source tree; not a symlink or partial mirror |

## Source diff (isolated vs original)

Three changes only — all within authorized scope:

### 1. New file: MobConditioningDiagnostics.java
```
Only in isolated_build/src/main/java/com/utdmod/command:
  MobConditioningDiagnostics.java
```
Test-only diagnostic command. Does not exist in the original source tree.

### 2. UTDMod.java — single line addition
```diff
 70  |          // existing command registrations ...
 71  |
+72  |          // [PHASE 2.2 TEST-ONLY] Minimal General Mobs conditioning diagnostic read-out.
+73  |          com.utdmod.command.MobConditioningDiagnostics.register();
```
Registers the diagnostic command. No other changes to UTDMod.java.

### 3. utd-mod-config.properties — mob_conditioning_enabled + modal_enabled annotation
```diff
-mob_conditioning_enabled=false
+# [PHASE 2.2 TEST BUILD ONLY] Enabled for the L0/L1/L2 conditioning campaign. Not a release change.
+mob_conditioning_enabled=true
+
+# [PHASE 2.2 TEST BUILD] modal_enabled pinned to false (documented value).
+# Rationale: the General Mobs conditioning contract derives its modal channel from
+# interpretation; with modal OFF the modal channel is inert and the substrate/intent channels
+# remain the sole conditioning input. This matches the "modal inactive by default" architecture
+# contract and avoids confounding the conditioning campaign with a second experimental system.
```

No other files differ. All UTD coefficients, species mappings, hysteresis parameters, navigation policy, ecological interpretation, and substrate logic are unchanged.

---

## Build command

```bash
cd validation/UTD_MOB_ENHANCEMENT_PHASE_2_2/isolated_build
JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 ./gradlew clean test build --no-daemon
```

## Build output (tail)

```
> Task :clean
> Task :compileJava
Note: Some input files use or override a deprecated API.
> Task :generateBuildProvenance
[provenance] commit=6a997755b235f5bd84590bc8d583b8cd8560973e dirty=true source=0797b1aaa00d files=323
> Task :processResources
> Task :classes
> Task :jar
> Task :sourcesJar
> Task :compileTestJava
> Task :processTestResources
> Task :testClasses
> Task :test
> Task :validateAccessWidener NO-SOURCE
> Task :check
> Task :remapJar
> Task :remapSourcesJar
> Task :assemble
> Task :build

BUILD SUCCESSFUL in 1m 41s
11 actionable tasks: 11 executed
```

**Result: PASS**
Compilation: PASS
Tests: PASS (all tasks completed with no failure output)
Remapping: PASS

---

## Produced artifact

| Item | Value |
|---|---|
| Filename | `utdmod-1.4.0-road-ecology-mobtest.jar` |
| Path | `validation/UTD_MOB_ENHANCEMENT_PHASE_2_2/isolated_build/build/libs/utdmod-1.4.0-road-ecology-mobtest.jar` |
| SHA-256 | `8c3102a8a7fc05f0de66f9a9684981b4e9da7772fe0f7fcfc11db40843d6abfb` |
| File size | 2,691,390 bytes |
| Java version | 17 (JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64) |
| Fabric Loader | 0.15.10 (declared in build.gradle) |

## Configuration embedded in JAR (verified)

```
unzip -p utdmod-1.4.0-road-ecology-mobtest.jar utd-mod-config.properties | grep -E "mob_conditioning|modal_enabled"
mob_conditioning_enabled=true    ✅
modal_enabled=false              ✅
```

## Diagnostic command verified in JAR

```
unzip -l utdmod-1.4.0-road-ecology-mobtest.jar | grep -E "MobConditioningDiagnostics|MobConditioningMetrics|utd-mod-config"
  7297  com/utdmod/command/MobConditioningDiagnostics.class   ✅
  3078  com/utdmod/mob/MobConditioningMetrics$Snapshot.class  ✅
  2218  com/utdmod/mob/MobConditioningMetrics.class           ✅
  3745  utd-mod-config.properties                             ✅
```

## Distinguishability from release artifact

| | Release | Test build |
|---|---|---|
| Filename | `utdmod-1.4.0-road-ecology.jar` | `utdmod-1.4.0-road-ecology-mobtest.jar` |
| mob_conditioning_enabled | false | true |
| MobConditioningDiagnostics | absent | present |
| modal_enabled | false | false (same) |

The test artifact is unambiguously distinguishable from the release artifact by filename, SHA-256, and embedded configuration.

## Original source tree verification

The original `src/` tree was not modified. `git status` shows all pre-existing modifications are unrelated to this phase. The `utd-mod-config.properties` modification in the working tree reflects pre-existing uncommitted experiment work, not Phase 2.2 changes.
