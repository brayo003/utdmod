# Repository Identity and Provenance

## Current Repository State

**Location:** `/home/lenovo/Git/new_world`

**Git Information:**
- Branch: `main`
- Current commit: `71cdc88` - "docs: update threshold tables to match TensionThresholds constants"
- Remote: `git@github.com:brayo003/utdmod.git`
- Status: 3 commits ahead of origin/main
- Working tree: DIRTY (significant modifications)

## Build System

**Gradle Configuration:**
- Fabric Loom: `1.4.6`
- Java toolchain: `17`
- Group: `com.utdmod`
- Version: `1.3`

**Minecraft/Fabric Versions:**
- Minecraft: `1.20.4`
- Yarn mappings: `1.20.4+build.2:v2`
- Fabric Loader: `0.15.10` (minimum)
- Fabric API: `0.92.1+1.20.4`

**Dependencies:**
- Baritone API: compile-time only (runtime provided by baritone-fabric mod)
- JUnit 5: `5.10.0` for testing

## Working Tree Status

### Modified Files (Staged/Unstaged)

**Source files modified (significant list):**
- Multiple tension/core/field/interpretation packages
- Build configuration (build.gradle, fabric.mod.json)
- Configuration (utd-mod-config.properties)
- Test files

**Generated/binary files modified:**
- `bin/main/` - compiled classes (extensive modifications)
- `bin/test/` - test classes

**Analysis data modified:**
- `analysis/data/run1_ts.parquet` through `run4_ts.parquet`
- `analysis/stage1_extract.py`

**Deleted files:**
- Several demo sinele files
- Gemini-generated texture assets (8 PNG files deleted)

### Untracked Files

**Recent development reports:**
- BARITONE_INTEGRATION_DIAGNOSIS.md
- BARITONE_INTEGRATION_REPAIR_REPORT.md
- CRYSTALLIZATION_VALIDATION_PROTOCOL.md
- CRYSTALLIZATION_VALIDATION_REPAIR.md
- LATEST_LIVE_MINING_* (3 files)
- Multiple analysis reports

**New source packages (untracked in source, present in bin/):**
- `src/main/java/com/utdmod/api/`
- `src/main/java/com/utdmod/client/research/` (Baritone integration)
- `src/main/java/com/utdmod/experiment/harness/`
- `src/main/java/com/utdmod/command/HarnessCommands.java`
- `src/main/java/com/utdmod/command/HeadlessTestCommands.java`
- `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java`
- `src/main/java/com/utdmod/interpretation/ModalInterpretationEngine.java`
- `src/main/java/com/utdmod/interpretation/ModalSemantics.java`
- `src/main/java/com/utdmod/network/HarnessInterventionReportPacket.java`
- `src/main/java/com/utdmod/network/HarnessInterventionRequestPacket.java`
- `src/main/java/com/utdmod/network/SubstrateOverlayPacket.java`
- `src/main/java/com/utdmod/provenance/`
- `src/main/java/com/utdmod/replay/`
- `src/main/java/com/utdmod/research/AspectContributionTable.java`
- `src/main/java/com/utdmod/tension/AspectType.java`
- `src/main/java/com/utdmod/tension/ModalState.java`
- `src/main/java/com/utdmod/tension/RegionalBaseline.java`
- `src/main/java/com/utdmod/validation/`

**New test packages:**
- `src/test/java/com/utdmod/client/`
- `src/test/java/com/utdmod/provenance/`
- `src/test/java/com/utdmod/replay/`
- Extensive new tension tests

**Simulation lab additions:**
- `simulation_lab/utd_calibration.py`
- `simulation_lab/utd_scenarios.py`
- `simulation_lab/utd_substrate_sim.py`

**Analysis and artifacts:**
- `analysis/forensic_audit_30k_2026-10-24T23-47-31/`
- `analysis/behavioral_perturbation/`
- `analysis_out/`
- `implementation_results_2026-10-25/`
- `logs/`
- `multi_vector_prep_2026-10-25/`
- `test_server/`
- `utd_logs/`
- `validation_2026-10-25/`

## Configuration Status

**Runtime configuration (`utd-mod-config.properties`):**
- Modal system: `modal_enabled=true`
- Semantic telemetry: `semantic_telemetry_enabled=true`
- Semantic telemetry persistence: `semantic_telemetry_persist=true`
- Various gameplay balance parameters documented

## Build Provenance System

The project includes a sophisticated build provenance system:
- Generates `utd_build_provenance.properties` at build time
- Records Git commit, branch, dirty status
- Computes SHA-256 fingerprint of all source files
- Embedded as classpath resource
- Read at runtime by `com.utdmod.provenance.SessionProvenance`

## Artifact Status

**Latest build:**
- Path: `/home/lenovo/Git/new_world/build/libs/utdmod-1.3.jar`
- SHA-256: `5406b2a7b6221b7fb1c499a4afe8c5f9b563c54721230c6a923fbd877b5fec20`
- Deployed to SkLauncher: `/home/lenovo/.minecraft/instances/utd/mods/utdmod-1.3.jar`

**SkLauncher instance:**
- Path: `/home/lenovo/.minecraft/instances/utd/`
- Fabric Loader: `0.18.1` (different from build.gradle's 0.15.10)
- Fabric API: `0.97.3+1.20.4` (different from build.gradle's 0.92.1)
- Java: `25.0.1` (different from build.gradle's 17)

## Discrepancies Identified

1. **Fabric versions mismatch:**
   - Build.gradle specifies loader 0.15.10, API 0.92.1
   - SkLauncher runtime uses loader 0.18.1, API 0.97.3
   - This may cause compatibility issues

2. **Java version mismatch:**
   - Build.gradle targets Java 17
   - SkLauncher runtime uses Java 25.0.1
   - This is likely acceptable (forward compatibility)

3. **Source vs binary divergence:**
   - Extensive modifications in `bin/main/` (compiled classes)
   - Source files in `src/main/java/` are also modified
   - The `bin/` directory should typically be `.gitignore`'d and regenerated

4. **Untracked new packages:**
   - Significant new subsystems exist in source but are untracked
   - These include provenance, replay, modal, harness systems
   - These represent recent development work not yet committed

5. **Analysis data modifications:**
   - Parquet files modified suggest analysis pipeline reruns
   - Should be documented as to which run they correspond to

## Recent Commit History

```
71cdc88 - docs: update threshold tables to match TensionThresholds constants
b12d9b0 - fix: persistence audit D1/D2/D3 and sleep relief negative impulse (Phase B1, A2)
a7792d8 - refactor: centralise tension thresholds in TensionThresholds constants
a828d42 - Add demo files and research artifacts
8eec411 - Fix runtime clamp test contract, telemetry accuracy, and resource regen false success
afd71ea - Update INDEX.md
0f1486f - Update INDEX.md today
a461991 - Update LICENSE
7aec054 - Update LICENSE
74d1f24 - readme change
```

## Key Observations

1. **Active development in progress:** 3 commits ahead of origin, extensive untracked files
2. **Build-provenance system:** Sophisticated but may report "dirty=true" due to working tree state
3. **Version drift:** SkLauncher runtime versions differ from build.gradle
4. **Subsystem expansion:** Significant new packages (provenance, replay, modal, harness) suggest recent architectural work
5. **Documentation proliferation:** Multiple recent diagnosis and repair reports indicate ongoing corrective work

## Next Steps

The repository is in an active development state with significant uncommitted work. The forensic audit must account for this by:
- Distinguishing committed baseline from uncommitted development
- Examining both committed and untracked code
- Understanding the evolution through recent commits
- Characterizing the state of each subsystem (committed vs WIP)

---
*END OF SECTION 1*
