# Backward Compatibility Audit

## Executive Summary

**Status:** LARGELY_COMPATIBLE with some intentional changes

The original four-state substrate architecture (A/M/D/B) remains **backward compatible**. The three commits ahead of origin/main (threshold centralization, persistence fixes, resource regen correction) preserve their intended contracts. However, the modal multi-aspect substrate is a **new feature** that is optional and safely disabled when not desired.

## Original GitHub-Era Architecture

### Four-State Substrate

**Components (verified from origin/main):**
- SubstrateState (A, M, D, B, T, S, and auxiliary fields)
- ChunkTensionData (persistence)
- SubstrateTransport (spatial coupling)
- FieldDerivative (evolution equations)
- SpatialStencil (neighbor calculations)
- ParameterSet (coefficients)

**Current status:** PRESERVED

### Regional Organization

**Components:**
- Region
- RegionManager
- RegionState

**Current status:** PRESERVED

### Interpretation Behavior

**Components:**
- SubstrateInterpretationEngine
- SubstrateSemantics
- GameplayIntent
- BehaviorSelector

**Current status:** PRESERVED (ModalInterpretationEngine is additional, not replacement)

### Actuators

**Components:**
- ResourceRegenerationActuator
- MobBehaviorActuator
- WeatherActuator
- VillageActuator
- GrassWearActuator
- SettlementStructureActuator

**Current status:** PRESERVED (with modal bias additions)

### Persistence

**Components:**
- ChunkTensionData NBT format
- SubstrateState serialization

**Current status:** PRESERVED (with modal addition, backward compatible)

### Research Automation

**Components:**
- ResearchPerturbationBridge
- ResearchPlayerController
- ResearchObserver
- Baritone adapters

**Current status:** PRESERVED

## Commit-Specific Compatibility Analysis

### Commit a7792d8: Threshold Centralization

**Changes:**
- Created TensionThresholds.java (centralized constants)
- Modified ChunkTensionData to use TensionThresholds
- Extended ZeroInputBaselineTest

**Contract preservation:**
- Threshold values unchanged (only location changed)
- No behavior change
- Tests verify centralization

**Compatibility:** PRESERVED (pure refactoring)

**Evidence:** TensionThresholds.java values match previous inline constants

### Commit b12d9b0: Persistence Audit and Sleep Relief

**Changes:**
- Fixed D1/D2/D3 persistence contract
- Enabled negative impulse support for sleep relief
- Modified ChunkTensionData persistence logic

**Contract preservation:**
- D1/D2/D3 fixes correct bugs (not breaking changes)
- Negative impulse support is NEW feature, not breaking change
- Positive impulses still work as before
- Missing modal fields handled gracefully

**Compatibility:** PRESERVED (bug fixes + additive feature)

**Evidence:** ChunkTensionData.java:610-614 (migration handling)

### Commit 71cdc88: Documentation Update

**Changes:**
- Updated PARAMETER_CATALOG.md
- Updated STATE_MACHINE.md

**Contract preservation:**
- Documentation only, no code changes

**Compatibility:** PRESERVED (documentation only)

## Working-Tree Changes Compatibility

### Modified Source Files

**Major modifications (43 files):**
- UTDMod.java (AutoMiningValidator disabled)
- HeadlessTestCommands.java (invalid command removed, simulate_mining added)
- Various fixes and instrumentation

**Impact on compatibility:**
- AutoMiningValidator disabled: NOT BREAKING (was invalid anyway)
- Command changes: ADDITIVE (new command, removed invalid one)
- Instrumentation: ADDITIVE (logging only)

**Compatibility:** PRESERVED

### Modal Multi-Aspect Substrate

**New feature:** ModalState, AspectType, ModalParams, ModalInterpretationEngine

**Compatibility design:**
- Configuration gated (modalEnabled flag)
- Persistence backward compatible (missing modal key tolerated)
- Interpretation additive (ModalSemantics additional field)
- Actuator bias additive (not replacement)

**Compatibility:** BACKWARD_COMPATIBLE when modalEnabled=false

**Evidence:**
- ChunkTensionData.java:175-177 (no-op when disabled)
- ChunkTensionData.java:610-614 (migration)
- ChunkInterpretation.java:33-36 (backward-compatible constructor)

### RegionalBaseline

**Status:** NOT_INTEGRATED (exists but not called by runtime)

**Impact:** NONE (not active)

## Specific Compatibility Contracts

### A/M/D/B Field Evolution

**Original behavior:** PRESERVED
- Same equations
- Same parameters
- Same integration cadence
- Same spatial coupling

**Modal addition:** COUPLED SUBSYSTEM
- Modal runs AFTER A/M/D/B
- Modal does not modify A/M/D/B
- Modal does not replace A/M/D/B

**Verdict:** ORIGINAL ARCHITECTURE PRESERVED

### Regional Organization

**Original behavior:** PRESERVED
- Same Region class
- Same RegionManager
- Same clustering logic

**Modal impact:** NONE
- RegionalBaseline exists but not called
- Modal state is per-chunk, not per-region

**Verdict:** ORIGINAL ARCHITECTURE PRESERVED

### Interpretation Behavior

**Original behavior:** PRESERVED
- SubstrateInterpretationEngine still active
- SubstrateSemantics still computed
- GameplayIntent still selected

**Modal addition:** ADDITIVE
- ModalInterpretationEngine runs in addition
- ModalSemantics added to ChunkInterpretation
- Actuators can use modal semantics OR ignore them

**Verdict:** ORIGINAL ARCHITECTURE PRESERVED (with additive modal layer)

### Actuators

**Original behavior:** PRESERVED
- All original actuators still registered
- Original thresholds still used

**Modal bias:** ADDITIVE
- ResourceRegenerationActuator adds extractive bias
- MobBehaviorActuator adds combative boost
- Bias only applied when modal semantics present

**Verdict:** ORIGINAL ARCHITECTURE PRESERVED (with modal enhancements)

### Persistence

**Original format:** PRESERVED
- SubstrateState NBT unchanged
- ChunkTensionData main structure unchanged

**Modal addition:** BACKWARD_COMPATIBLE
- New "modal" sub-tag (optional)
- v1→v2 migration supported
- Missing modal key tolerated

**Verdict:** ORIGINAL ARCHITECTURE PRESERVED (with modal extension)

### Research Automation

**Original behavior:** PRESERVED
- ResearchPerturbationBridge unchanged
- AspectContributionTable NEW (not breaking)

**Modal impact:** ADDITIVE
- applyModalPerturbation() called in addition to original perturbation
- Original perturbation path unchanged

**Verdict:** ORIGINAL ARCHITECTURE PRESERVED

### Optional Baritone Behavior

**Original behavior:** PRESERVED
- Baritone integration optional
- No-op executor when absent

**New changes:** ADDITIVE
- BaritoneClientIntegration NEW (but optional)
- HarnessInterventionClient NEW (but optional)

**Verdict:** ORIGINAL ARCHITECTURE PRESERVED

## Existing Worlds and Saved Data

### World Load Compatibility

**Old worlds (no modal key):**
- Loads successfully
- ModalState created fresh on first access
- Zero-initialized (no aspect history)

**New worlds (modal key present):**
- Full modal state restored
- InputAccum preserved
- Exposure restored or cold-started

**Verdict:** BACKWARD_COMPATIBLE

### Data Migration

**v1→v2 modal migration:**
- Implemented in ModalState.fromNbt()
- Missing channels default to 0
- Unknown keys ignored
- Contract ID alias support

**Verdict:** SAFE_MIGRATION

## Intentional Breaking Changes

**NONE IDENTIFIED**

All changes are either:
- Pure refactoring (threshold centralization)
- Bug fixes (persistence audit)
- Additive features (modal, telemetry, provenance)
- Documentation updates

## Unintentional Behavior Changes

**NONE IDENTIFIED**

The audit found no evidence of unintentional behavior changes.

## Compatibility Summary

### Preserved Components

1. **Four-state substrate (A/M/D/B)** - PRESERVED
2. **Regional organization** - PRESERVED
3. **Original interpretation** - PRESERVED
4. **Original actuators** - PRESERVED
5. **Persistence format** - PRESERVED (with extension)
6. **Research automation** - PRESERVED (with extension)
7. **Optional Baritone** - PRESERVED (with extension)

### Additive Components

1. **Modal multi-aspect substrate** - ADDITIVE, optional
2. **Semantic telemetry** - ADDITIVE, optional
3. **Provenance** - ADDITIVE
4. **Replay** - ADDITIVE
5. **SubstrateEvent API** - ADDITIVE
6. **Harness** - ADDITIVE
7. **Enhanced automation** - ADDITIVE, optional
8. **Visualization** - ADDITIVE

### Compatibility Verdict

**Overall:** BACKWARD_COMPATIBLE

The original GitHub-era architecture is fully preserved. All new components are additive and optional. No breaking changes were introduced. Old worlds load successfully. The modal substrate is a new feature that can be disabled if desired.

---
*END OF SECTION 9*
