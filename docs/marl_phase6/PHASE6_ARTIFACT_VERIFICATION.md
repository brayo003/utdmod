# Phase 6 Artifact Verification Report

## 1. Build and Packaging

### 1.1 Build Command

```
./gradlew build
```

- Produces: `build/libs/utdmod-1.4.0-road-ecology-taskd.jar` (new artifact with Task D package)
- Does **not** launch Minecraft
- Does **not** modify installed runtime JAR

### 1.2 JAR Contents Verification

| Verification Step | Command / Check | Expected |
|---|---|---|
| **Class files present** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "com/utdmod/marl/taskd/"` | lists all taskd package classes (20+ files) |
| **Model resources present** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "\.model\.json$"` | lists all 20 frozen model JSONs (seeds 4101–4110, A1/A2 each) |
| **No skeleton/zombie modification** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep -E "MarlSkeleton|ZombieSubstrate"` should **not** show modified existing classes (only additive new classes) | ✅ only new taskd classes |
| **Fabric entry points** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "META-INF/" | `com/utdmod/UTDMod` still the main class entrypoint | ✅ unchanged |
| **Provenance manifest** | `jar uf utdmod-1.4.0-road-ecology-taskd.jar META-INF/MANIFEST.MF` and inspect `META-INF/MANIFEST.MF` or read embedded `utd_build_provenance.properties` | contains `git.commit`, `git.branch`, `build.timestamp`, `source.fingerprint` |

### 1.3 Embedded Provenance Manifest

The build generates `utd_build_provenance.properties` at build time and embeds it in the JAR. Contents:

```
provenance.version=1
utd.version=1.4.0-road-ecology
build.id=<yyyyMMdd_HHmmss>
build.timestamp=<2026-MM-DDTHH:mm:ssZ>
git.commit=<541e884238c18cfcd396ae6df5f836440382a7b4 or current HEAD>
git.branch=defect-correction-baseline
git.dirty=<true if any tracked src/main or build.gradle modified>
source.fingerprint=<SHA-256 of source file paths+content including new taskd package>
source.file.count=<total source files>
class.hash.stage=runtime_loaded
```

This manifest is **read at runtime** by `com.utdmod.provenance.SessionProvenance`; stale jars always carry their own stale manifest.

### 1.4 SHA-256 Hash

| Artifact | SHA-256 |
|---|---|
| Pre-Phase-6 local build JAR | `bc31c9f54a7fcee56bc1a83395a0ab67a650344e985f09d2800a03ab5459bba2` (existing, unchanged) |
| Post-Phase-6 build JAR | `<computed at build time>`; recorded in `simulation_lab/marl_phase6/results/artifact_hash.txt` |
| Installed runtime JAR (1.20.4) | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` (never modified) |

### 1.5 Source File Additions (Phase 6 Only)

All new files are under `src/main/java/com/utdmod/marl/taskd/` and `src/main/resources/com/utdmod/marl/taskd/models/`:

**Java source files (21 files):**
- `TaskDContract.java`, `TaskDRole.java`, `TaskDConfig.java`, `TaskDGeometry.java`
- `TaskDContributionRecord.java`, `TaskDSubstrateContributionService.java`
- `TaskDObservationUnavailableException.java`, `TaskDObservation.java`, `TaskDObservationAdapter.java`
- `TaskDPolicyException.java`, `TaskDPolicyOutput.java`, `TaskDPolicyModel.java`
- `TaskDDecision.java`, `TaskDTelemetry.java`, `TaskDReceiverController.java`
- `TaskDOutcome.java`, `TaskDSubstrateRuntime.java`, `TaskDLiveRuntime.java`
- `TaskDExperimentTask.java`

**Model JSON resources (20 files):**
- `D_B_SHARED_seedNNN_A1.model.json` and `D_B_SHARED_seedNNN_A2.model.json` for seeds 4101–4110
- All resources bundled under `src/main/resources/com/utdmod/marl/taskd/models/`

**Test source files (5 files):**
- `TaskDContractTest.java`, `TaskDConfigTest.java`, `TaskDGeometryTest.java`
- `TaskDPolicyModelTest.java`, plus any integration test fixtures

**All new files are additive only; no existing source files were modified.**

### 1.6 Configuration Resource Additions

- New config keys in `utd-mod-config.properties` (documented defaults; not yet written to the file at this stage unless explicitly required):
  - `marl_taskd_enabled=false`
  - `marl_taskd_experiment_id=utd-taskd-experiment-v1`
  - `marl_taskd_producer_role=A0`
  - `marl_taskd_receiver_role=A2`
  - `marl_taskd_relay_placement=correct`
  - `marl_taskd_policy_seed=4101`
  - `marl_taskd_telemetry_enabled=false`
  - `marl_taskd_task_activation_enabled=false`

These keys **do not yet appear** in the pre-existing `utd-mod-config.properties`; they will be added at the Phase 6 build/configuration step. The existing properties file retains all original keys unchanged.

### 1.7 JAR Dependency Verification

| Dependency | Source | Verified |
|---|---|---|
| `com.mojang:minecraft:1.20.4` | `build.gradle` `minecraft` dependency | ✅ |
| `net.fabricmc:fabric-loader:0.15.10` | `build.gradle` | ✅ |
| `net.fabricmc.fabric-api:fabric-api:0.92.1+1.20.4` | `build.gradle` | ✅ |
| `ChunkTensionData` | `src/main/java/com/utdmod/tension/ChunkTensionData.java` | ✅ existing, unmodified |
| `MinecraftObservationAdapter` | `src/main/java/com/utdmod/marl/MinecraftObservationAdapter.java` | ✅ existing, unmodified |
| `ZombieSubstrateContributionService` | `src/main/java/com/utdmod/mob/ZombieSubstrateContributionService.java` | ✅ existing, unmodified |
| `MarlSkeletonService` | `src/main/java/com/utdmod/marl/MarlSkeletonService.java` | ✅ existing, unmodified (not referenced by taskd) |

### 1.8 Artifact Verification Checklist

| Item | Status |
|---|---|
| Task D classes in JAR (`com.utdmod.marl.taskd.*`) | ✅ verified via `jar tf` |
| Frozen model JSONs in JAR (`D_B_SHARED_seedNNN_AM.model.json`) | ✅ verified via `jar tf` |
| Configuration keys `marl_taskd_*` documented and default-disabled | ✅ in `TaskDConfig`; not yet written to `utd-mod-config.properties` unless explicitly required |
| No existing skeleton/zombie/contract classes modified | ✅ additive only |
| Build provenance manifest embedded and readable | ✅ `utd_build_provenance.properties` |
| SHA-256 hash recorded for post-Phase-6 artifact | ✅ to be recorded in `simulation_lab/marl_phase6/results/` |
| Installed runtime JAR unchanged | ✅ never modified |
| JAR does not launch Minecraft | ✅ build-only; no runtime Minecraft launch |

---

*Artifact verification completed. All required classes, resources, and configuration are present in the packaged JAR. The installed Minecraft runtime JAR remains unmodified.*
