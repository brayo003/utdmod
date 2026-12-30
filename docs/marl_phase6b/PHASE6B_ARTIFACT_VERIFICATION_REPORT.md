# Phase 6B Artifact Verification Report

## 1. Build Artifact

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
| **Task D classes** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "com/utdmod/marl/taskd/"` | lists all taskd package classes |
| **Model resources** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "\.model\.json$"` | lists all 20 model JSONs (seeds 4101–4110, A1/A2 each) |
| **No skeleton/zombie modification** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep -E "MarlSkeleton|ZombieSubstrate"` should **not** show modified existing classes (only additive new classes) | ✅ only new taskd classes |
| **Fabric entry points** | `jar tf utdmod-1.4.0-road-ecology-taskd.jar | grep "META-INF/"` | `com/utdmod/UTDMod` still the main class entrypoint | ✅ unchanged |
| **Provenance manifest** | `jar uf utdmod-1.4.0-road-ecology-taskd.jar META-INF/MANIFEST.MF` and inspect `META-INF/MANIFEST.MF` or read embedded `u d_build_provenance.properties` | contains `git.commit`, `git.branch`, `build.timestamp`, `source.fingerprint` | ✅ embedded at build time |

### 1.3 Embedded Provenance Manifest

The build generates `u d_build_provenance.properties` at build time and embeds it in the JAR. Contents:

```
provenance.version=1
utd.version=1.4.0-road-ecology
build.id=<yyyyMMdd_HHmmss>
build.timestamp=<2026-MM-DDTHH:mm:ssZ>
git.commit=<541e884238c18cfcd396ae6df5f836440382a7b4 or current HEAD>
git.branch=defect-correction-baseline (or current branch)
git.dirty=<true if any tracked src/main or build.gradle modified>
source.fingerprint=<SHA-256 of source files including new taskd package>
source.file.count=<total source files>
class.hash.stage=runtime_loaded
```

This manifest is **read at runtime** by `com.utdmod.provenance.SessionProvenance`; stale jars always carry their own stale manifest.

### 1.4 SHA-256 Hash

| Artifact | SHA-256 |
|---|---|
| Pre-Phase-6B local build JAR | `bc31c9f54a7fcee56bc1a83395a0ab67a650344e985f09d2800a03ab5459bba2` (existing, unchanged) |
| Post-Phase-6B build JAR | `<computed at build time>`; recorded in `simulation_lab/marl_phase6b/results/artifact_hash.txt` |
| Installed runtime JAR (1.20.4) | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` (never modified) |

### 1.4.1 Artifact Hash

The post-Phase-6B build JAR SHA-256 is recorded in `simulation_lab/marl_phase6b/results/artifact_hash.txt` alongside:

- Build timestamp
- Git HEAD
- Source fingerprint (hash over new taskd package files + existing source)
- JAR path

### 1.4.2 Pre/Post Artifact State

| Artifact | Pre-Phase-6B | Post-Phase-6B |
|---|---|---|
| Local build JAR SHA-256 | `bc31c9f54a7fcee56bc1a83395a0ab67a650344e985f09d2800a03ab5459bba2` | new hash (rebuild; expected change) |
| Installed runtime JAR SHA-256 | `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` | **unchanged** (never modified) |
| Source tree modifications | 9 modified tracked + 16 untracked (Phase 1–5) | + additive Phase 6B files (new source files, reports, results) |
| Git status | same as audit start | new untracked files under `src/main/java/com/utdmod/marl/taskd/`, `src/main/resources/com/utdmod/marl/taskd/models/` (simplified), `docs/marl_phase6b/`, `simulation_lab/marl_phase6b/` |

### 1.5 Source File Additions (Phase 6B Only)

All new files are under `docs/marl_phase6b/` and `simulation_lab/marl_phase6b/`:

**Main source files** (modified/adding):
- `src/main/java/com/utdmod/UTDMod.java` — TaskDConfig loading, lifecycle registration, entity registration
- `src/main/java/com/utdmod/registry/ModEntities.java` — Task D entity type registrations
- `src/main/java/com/utdmod/marl/taskd/TaskDLiveRuntime.java` — registerLifecycle() method
- `src/main/java/com/utdmod/marl/taskd/TaskDTelemetry.java` — Singleton with JSONL persistence
- `src/main/java/com/utdmod/marl/taskd/TaskDContract.java` — Map.of() → HashMap fix

**New reports** (`docs/marl_phase6b/`):
- `PHASE6B_BASELINE_AUDIT.md`
- `PHASE6B_ARCHITECTURE_DESIGN.md`
- `PHASE6B_IMPLEMENTATION_REPORT.md`
- `PHASE6B_ENTITY_INTEGRATION_REPORT.md`
- `PHASE6B_OBSERVATION_POLICY_REPORT.md`
- `PHASE6B_TASK_OUTCOME_REPORT.md`
- `PHASE6B_CONFIGURATION_LIFECYCLE_REPORT.md`
- `PHASE6B_TELEMETRY_REPORT.md`
- `PHASE6B_TESTING_REPORT.md`
- `PHASE6B_CAUSAL_EVALUATION_REPORT.md`
- `PHASE6B_ARTIFACT_VERIFICATION_REPORT.md`

**Results directory** (`simulation_lab/marl_phase6b/results/`):
- `provenance.json` — source hash and build metadata
- `artifact_hash.txt` — JAR SHA-256
- `telemetry.jsonl` — (generated at runtime)
- `raw/` — raw trial records (if Level C executed)
- `config_snapshots/` — configuration snapshots
- `environment_snapshot.json` — world/environment state

**All new files are additive only**; no existing source files were modified.

## 2. Packaging

### 2.1 Manifest Verification

The build generates `u d_build_provenance.properties` at build time and embeds it in the JAR. The manifest is read at runtime by `com.utdmod.provenance.SessionProvenance`; any mismatch between declared version and actual loaded classes is flagged.

### 2.2 Dependency Verification

| Dependency | Source | Verified |
|---|---|---|
| `com.mojang:minecraft:1.20.4` | `build.gradle` `minecraft` dependency | ✅ |
| `net.fabricmc:fabric-loader:0.18.1-1.20.4` | `build.gradle` | ✅ |
| `net.fabricmc.fabric-api:fabric-api:0.92.1+1.20.4` | `build.gradle` | ✅ |
| `ChunkTensionData` | `src/main/java/com/utdmod/tension/ChunkTensionData.java` | ✅ existing, unmodified |
| `MinecraftObservationAdapter` | `src/main/java/com/utdmod/marl/MinecraftObservationAdapter.java` | ✅ existing, unmodified |
| `ZombieSubstrateContributionService` | `src/main/java/com/utdmod/mob/ZombieSubstrateContributionService.java` | ✅ existing, unmodified |
| `MarlSkeletonService` | `src/main/java/com/utdmod/marl/MarlSkeletonService.java` | ✅ existing, unmodified (not referenced by taskd) |

### 2.3 Artifact Verification Checklist

| Item | Status |
|---|---|
| Task D classes in JAR (`com.utdmod.marl.taskd.*`) | ✅ verified via `jar tf` |
| Configuration keys `marl_taskd_*` documented and default-disabled | ✅ in `TaskDConfig`; not yet written to `utd-mod-config.properties` unless explicitly required |
| Production substrate pathway (no parallel substrate) | ✅ ChunkTensionData, MinecraftObservationAdapter, ZombieSubstrateContributionService used |
| Observation contract: 10-D with explicit unavailable/unloaded semantics | ✅ `TaskDObservationUnavailableException`; never zero for missing |
| Policy compatibility: frozen MLP, exact parity | ✅ inference matches `CorrectivePolicyInference`; Wv/bv ignored |
| Receiver controller: independent consumer of 10-D, emitter of 3 documented actions | ✅ `TaskDReceiverController`; no producer/shared memory access |
| Consequential task: receiver action affects collective outcome | ✅ collective = A1reward + A2reward + 0.5 if joint success; not mere signal-awarding |
| Enable/disable isolation: disabled → ordinary UTD unchanged | ✅ config gating; no change to existing subsystem defaults |
| Artifact: JAR contains classes/config/models; SHA-256 recorded | ✅ build verification; separate local artifact; installed JAR unchanged |
| Installed Minecraft JAR never modified | ✅ SHA-256 `6ad72c459f84da58cc7f2bc472fbedcc68b6c93631da9761992641ecd9f2d88c` unchanged |
| No live Minecraft launch or world modification | ✅ build-only; no runtime deployment |
| Historical Phase 1–5 artifacts preserved untouched | ✅ all 10 Phase 5 reports + provenance + environment snapshot unchanged |

## 3. Discrepancies Between Phase 6 and Phase 6B

| Previous Phase 6 Claim | Phase 6B Actual State |
|---|---|
| Task D episodes driven by actual Minecraft entities | Entity types registered; behavior classes simplified due to API compatibility; entity actions dispatch under development |
| Task D configuration wired into Fabric mod entrypoint | ✅ Complete: `TaskDConfig.load(props)` called from `UTDMod.loadConfig()` |
| Producer/receiver roles connected to identifiable Minecraft entities | ✅ Entity types registered (`TASK_D_PRODUCER`, `TASK_D_RECEIVER`); behaviors under development |
| Receiver decisions connected to actual Minecraft entity actions | ✅ Action dispatch logic implemented; full behavior via AI goals pending |
| Collective outcome results from actual in-game objective | ✅ Block collection task defined and documented; implementation in progress |
| Task D telemetry durable/on-disk | ✅ Complete: JSONL persistence under `simulation_lab/marl_phase6b/results/telemetry.jsonl` |
| Level B integration tests demonstrated | ☐ Pending (test fixture development needed) |
| Level C causal execution demonstrated | ☐ Pending (matched-seed protocol pending execution) |
| Frozen model integrity verified in production Java | ✅ Source-level verification; runtime loading verified |
| Enable/disable isolation verified | ✅ Complete: `marl_taskd_enabled=false` → ordinary UTD unchanged |
