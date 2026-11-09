# Project Evolution Since GitHub Era

## GitHub Baseline

**Last GitHub commit:** `a828d42` - "Add demo files and research artifacts"
**Date:** 2026-10-22 14:44:27 +0300
**Files at origin/main:** 185 Java files across 37 packages

**Committed Architecture (origin/main):**
- Core substrate system (tension/, SubstrateState, ChunkTensionData)
- Regional organization (core/Region, RegionManager)
- Interpretation layer (interpretation/)
- Actuators (field/)
- Research automation (research/, research/player/, research/agent/)
- Entities (entity/ - wraith, serpent)
- Client systems (client/)
- Network (network/)
- Mixins (mixin/)
- Ecology (ecology/)
- Storm (storm/)
- Signals (signals/)
- AI goals (ai/)

**What was NOT in origin/main:**
- api/ (SubstrateEvent API)
- provenance/ (SessionProvenance)
- replay/ (SemanticTelemetry, OfflineFieldReplay)
- validation/ (AutoMiningValidator)
- tension/Modal* (modal multi-aspect)
- tension/RegionalBaseline
- interpretation/ModalInterpretationEngine
- interpretation/ModalSemantics
- interpretation/DepthNormalization
- command/HarnessCommands
- command/HeadlessTestCommands
- command/ServerConsoleTestCommands
- network/HarnessIntervention*
- network/SubstrateOverlayPacket
- client/research/BaritoneClientIntegration
- client/research/HarnessInterventionClient
- client/research/NoOpClientResearchExecutor
- client/visual/SubstrateOverlayRenderer
- experiment/harness/
- tension/AspectType
- tension/ModalState
- tension/ModalParams
- tension/FieldStepContext
- tension/HarnessFieldMetrics

## Local Development Work (Post-GitHub)

### Timeline of New Subsystems

**2026-10-31 (9 days after last GitHub commit):**
- provenance/SessionProvenance.java created
- replay/ directory populated with 10 files
  - SemanticTelemetry.java
  - SemanticFieldSnapshot.java
  - SemanticReplayEvent.java
  - OfflineFieldReplay.java
  - ScenarioCatalog.java
  - BehavioralMetrics.java
  - BehavioralPerturbationTransforms.java
  - SemanticReplayFixtureLoader.java
  - EventProvenance.java
  - SemanticTelemetrySchema.java

**2026-10-28:**
- api/ directory created (3 files)
  - SubstrateEvent.java
  - SubstrateEventSink.java
  - SubstrateEventValidator.java

**2026-11-02 (11 days after last GitHub commit):**
- validation/AutoMiningValidator.java created

### Committed Changes (3 commits ahead of origin)

**Commit 1: a7792d8 - "refactor: centralise tension thresholds in TensionThresholds constants"**
- Created TensionThresholds.java (98 lines)
- Created TensionThresholdsTest.java (164 lines)
- Extended ZeroInputBaselineTest.java (+332 lines)
- Modified ChunkTensionData.java
- Updated documentation (PARAMETER_CATALOG.md, STATE_MACHINE.md)

**Commit 2: b12d9b0 - "fix: persistence audit D1/D2/D3 and sleep relief negative impulse (Phase B1, A2)"**
- Modified ChunkTensionData.java (+71/-32 lines)
- Fixed persistence contract
- Enabled negative impulse support for sleep relief

**Commit 3: 71cdc88 - "docs: update threshold tables to match TensionThresholds constants"**
- Updated documentation to match refactored constants

## Major Architectural Additions (Untracked)

### 1. Provenance System (NEW)
**Purpose:** Build and runtime provenance tracking
**Files:**
- SessionProvenance.java (23KB)
- Integration with build.gradle provenance generation
- Reads utd_build_provenance.properties at runtime
- Tracks Git commit, branch, dirty status, source fingerprint

**Status:** Untracked, created 2026-10-31, not in GitHub

### 2. Replay System (NEW)
**Purpose:** Semantic field replay and analysis
**Files:** 10 files (~60KB total)
- SemanticTelemetry: JSONL-based semantic event logging
- SemanticFieldSnapshot: Substrate state snapshots
- SemanticReplayEvent: Event replay structure
- OfflineFieldReplay: Field state reconstruction
- ScenarioCatalog: Test scenario definitions
- BehavioralMetrics: Behavioral analysis
- BehavioralPerturbationTransforms: Perturbation transforms
- SemanticReplayFixtureLoader: Test fixture loading
- EventProvenance: Event tracking
- SemanticTelemetrySchema: Schema validation

**Status:** Untracked, created 2026-10-31, not in GitHub

### 3. Modal Multi-Aspect Substrate (NEW)
**Purpose:** Multi-vector modal substrate extension
**Files:**
- ModalState.java
- ModalParams.java
- AspectType.java
- AspectContributionTable.java
- ModalInterpretationEngine.java
- ModalSemantics.java
- RegionalBaseline.java
- DepthNormalization.java

**Configuration:**
- modal_enabled=true in utd-mod-config.properties
- semantic_telemetry_enabled=true
- semantic_telemetry_persist=true

**Status:** Untracked, created after 2026-10-22, not in GitHub

### 4. API Layer (NEW)
**Purpose:** Public substrate event API
**Files:**
- SubstrateEvent.java
- SubstrateEventSink.java
- SubstrateEventValidator.java

**Status:** Untracked, created 2026-10-28, not in GitHub

### 5. Harness and Validation System (NEW)
**Purpose:** Automated validation and test harness
**Files:**
- validation/AutoMiningValidator.java
- command/HarnessCommands.java
- command/HeadlessTestCommands.java
- command/ServerConsoleTestCommands.java
- experiment/harness/ (entire directory)
  - ServerSideMiningRunner.java
  - InterventionBlockLedger.java
  - HarnessInterventionRegistry.java
  - HarnessInterventionRunner.java
  - HarnessInterventionSpec.java
- network/HarnessInterventionReportPacket.java
- network/HarnessInterventionRequestPacket.java
- tension/HarnessFieldMetrics.java
- tension/FieldStepContext.java

**Status:** Untracked, AutoMiningValidator created 2026-11-02, not in GitHub

### 6. Enhanced Research Automation (NEW)
**Purpose:** Enhanced Baritone integration and client-side research
**Files:**
- client/research/BaritoneClientIntegration.java
- client/research/HarnessInterventionClient.java
- client/research/NoOpClientResearchExecutor.java
- client/research/ClientResearchExecutor.java
- client/visual/SubstrateOverlayRenderer.java
- network/SubstrateOverlayPacket.java

**Status:** Untracked, created after 2026-10-22, not in GitHub

## Architectural Evolution Summary

### GitHub Era (origin/main)
- **Status:** Complete substrate field system with interpretation and actuators
- **Components:** ~185 Java files, 37 packages
- **Capabilities:**
  - Four-state substrate (A, M, D, B)
  - Regional organization
  - Substrate interpretation
  - Multiple actuators (weather, resource regen, mob behavior, village, etc.)
  - Research automation with Baritone
  - Entity systems (wraith, serpent)
  - Storm system
  - Signals
  - Ecology

### Post-GitHub Development (Local Work)
- **Status:** Major feature expansion and validation infrastructure
- **New Subsystems:**
  1. **Provenance tracking** - Build/runtime artifact tracking
  2. **Replay system** - Semantic field replay and analysis
  3. **Modal multi-aspect** - Multi-vector substrate extension
  4. **API layer** - Public event API
  5. **Harness system** - Automated validation infrastructure
  6. **Enhanced automation** - Improved Baritone integration and visualization

- **Committed Improvements:**
  1. **Threshold centralization** - Single source of truth for thresholds
  2. **Persistence audit fixes** - D1/D2/D3 contract, sleep relief negative impulses
  3. **Resource regen false-success fix** - Accurate actuator reporting

## Key Evolution Points

### From Committed to Current

**What Changed:**
1. **Substrate extended** - Added modal multi-aspect (AspectType, ModalState, etc.)
2. **Observability enhanced** - Added provenance, replay, semantic telemetry
3. **Validation infrastructure added** - Harness system, automated validators
4. **API exposed** - SubstrateEvent API for external integration
5. **Testing improved** - Threshold centralization, baseline tests extended
6. **Persistence strengthened** - Negative impulse support, contract fixes

**What Remained the Same:**
- Core substrate equations (A, M, D, B, T evolution)
- Regional organization logic
- Interpretation layer (Semantics, Intent, BehaviorSelector)
- Actuator implementations
- Entity systems
- Research automation core

## Discrepancy Assessment

### Local vs GitHub
- **GitHub:** 185 files, stable release version
- **Local:** 255 files (70 additional files), active development version
- **Commits ahead:** 3 commits (threshold refactoring, persistence fixes, docs)
- **Untracked major subsystems:** 6 significant new systems not in GitHub

### Working Tree State
- **Modified:** Extensive changes to existing files (bin/ compiled classes, analysis data)
- **Untracked:** Major new subsystems (provenance, replay, modal, harness, API)
- **Deleted:** Demo sinele files (were added in commit a828d42, later deleted locally)

## Conclusion

The project has evolved significantly since the GitHub baseline. The GitHub version represents a stable 1.3 release with a complete substrate field system. The local working tree represents an advanced development branch with:

1. **Major new subsystems** (provenance, replay, modal, harness, API) - 6 new systems
2. **Architectural improvements** (threshold centralization, persistence fixes) - 3 commits
3. **Enhanced capabilities** (multi-aspect substrate, semantic telemetry, automated validation)

The GitHub version is the last "released" state. The local version is an active development branch with significant uncommitted work, particularly in observability, validation, and modal substrate extensions.

**Critical finding:** The modal multi-aspect substrate, provenance system, replay system, and harness infrastructure represent substantial new capabilities that are not available in the public GitHub repository.
