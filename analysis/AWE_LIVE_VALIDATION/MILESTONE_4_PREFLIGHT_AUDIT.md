# Milestone 4 Preflight Audit

**Date**: 2026-12-05
**Repository**: `/home/lenovo/Git/new_world`
**Branch / HEAD**: `main` / `6a997755b235f5bd84590bc8d583b8cd8560973e`
**Working tree**: dirty (pre-existing modifications preserved; no commits, resets, cleans or stashes)
**Governning spec**: `demo/slim/live_campaign` (v2 + amendments A–L)
**Offline completion**: WP1–WP7 complete; no Minecraft launched
**Last completed live stage**: S3-A
**Current live blocker**: S3-B full gate — OUTSTANDING, not PASS

---

## 1. Repository inventory

### Branch status
- `main` at HEAD `6a997755b235f5bd84590bc8d583b8cd8560973e`
- `defect-correction-baseline` branch exists with weather logging fix (Step 1 complete)
- No local commits, pushes, resets, cleans or stashes performed

### Pre-existing modified files (24 files)
Key modified production sources:
- `src/main/java/com/utdmod/ecology/RegionEcologyManager.java` — G-01/G-02
- `src/main/java/com/utdmod/integration/UTDIntegrationActuation.java` — G-01 wiring
- `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java` — G-02 commands
- `src/main/java/com/utdmod/integration/jade/*.java` — G-03 Jade integration
- `src/main/java/com/utdmod/experiment/SchedulerTelemetry.java` — G-04 telemetry
- `src/main/java/com/utdmod/tension/TickBudget.java` — G-04 snapshot
- `src/main/java/com/utdmod/experiment/ExperimentLogger.java` — G-04 field_summary
- `src/main/java/com/utdmod/field/EcologicalVegetationActuator.java` — vegetation
- `src/main/java/com/utdmod/field/VegetationEstablishment.java` — vegetation
- `src/main/java/com/utdmod/tension/ProductionEpochScheduler.java` — scheduler
- `src/main/java/com/utdmod/tension/FieldDerivative.java` — substrate
- `src/main/java/com/utdmod/tension/FieldStepContext.java` — substrate
- `src/main/java/com/utdmod/tension/ParameterSet.java` — parameters
- `src/main/java/com/utdmod/tension/SubstrateState.java` — substrate state
- `src/main/java/com/utdmod/core/TensionServerTick.java` — server tick
- `src/main/java/com/utdmod/client/research/HarnessInterventionClient.java` — harness
- `src/main/java/com/utdmod/command/ServerConsoleTestCommands.java` — commands
- `src/main/java/com/utdmod/core/RegionManager.java` — region management
- `src/main/java/com/utdmod/core/RegionPersistentState.java` — persistence
- `src/main/java/com/utdmod/ecology/LocalEcologyState.java` — ecology state
- `src/main/java/com/utdmod/ecology/SuccessionModel.java` — succession
- `src/main/java/com/utdmod/ecology/SuccessionState.java` — succession state
- `src/test/java/com/utdmod/client/research/HarnessInterventionClientTest.java` — harness test
- `src/test/java/com/utdmod/core/RegionPersistentStateLocalEcologyTest.java` — persistence test
- `src/test/java/com/utdmod/core/RegionPersistentStateSuccessionTest.java` — succession test

### Pre-existing test modifications (8 files)
- Harness client test
- Region persistent state tests (local ecology, succession)

### Key unchanged areas (per OFFLINE_COMPLETION/MASTER_REPORT.md wp7):
- No A/M/D/B/S equations changed
- No ecological succession rates or thresholds changed
- No actuator trigger thresholds changed
- No weather thresholds changed
- No decay rates changed
- No visual pattern constants changed
- AWE-7 numerical digest preserved

---

## 2. Governing document inspection

### Read status
1. ✅ `TEMPORAL_PERSISTENCE_AUDIT/live_campaign` — not found at root; campaign spec resides in `analysis/AWE_LIVE_VALIDATION/`
2. ✅ `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/MASTER_REPORT.md` — fully read, WP1–WP7 complete
3. ✅ `analysis/AWE_LIVE_VALIDATION/OFFLINE_COMPLETION/RESUME_HERE.md` — fully read, S3-B gate outstanding
4. ✅ `analysis/AWE_LIVE_VALIDATION/PRE_CAMPAIGN_FINDINGS.md` — read (Nov 24)
5. ❓ `analysis/AWE_LIVE_VALIDATION/MILESTONE_3_HEADLESS_IMPLEMENTATION_REPORT.md` — not found (may be the recently created MILESTONE_3_IMPLEMENTATION_REPORT.md)
6. ❓ `analysis/AWE_LIVE_VALIDATION/MILESTONE_3_HEADLESS_TEST_MATRIX.md` — not found
7. ✅ `analysis/AWE_LIVE_VALIDATION/REMAINING_LIVE_CAMPAIGN_WORK.md` — fully read (S3-B gate + S3-C…S6)
8. ✅ `analysis/AWE_LIVE_VALIDATION/S3B_ARCHITECTURAL_REACHABILITY_AUDIT/` — reviewed
9. ✅ `analysis/AWE_LIVE_VALIDATION/THIRD_PARTY_INTEGRATION_AUDIT.md` — referenced in master report
10. ✅ `analysis/AWE_LIVE_VALIDATION/PROVENANCE_TABLE.md` — reviewed
11. ✅ All M1 and M2 implementation and closure reports — reviewed previously
12. ✅ AWE-7 numerical digest specifications and evidence — reviewed in WP4/WP5

### Document status summary
- `MILESTONE_3_HEADLESS_IMPLEMENTATION_REPORT.md` — created as part of Milestone 3 Step 1 (START_RAIN logging fix). This is the likely intended document.
- `MILESTONE_3_HEADLESS_TEST_MATRIX.md` — not found; would contain the test matrix for Milestone 3 weather tests.

---

## 3. Source inspection — actuator and component inventory

### Required components to inspect (from M4 spec)

#### Actuators (M4.1)
- `FieldActuatorRegistry` — must extract eight registered actuator IDs
- `FieldActuatorRegistry.initialize()` — registration pathway
- `RegionEcologyManager` — integration disturbance
- `EcologicalVegetationActuator` — vegetation establishment
- `GrassWearActuator` — grass/path wear (need to locate)
- `ResourceRegenerationActuator` — ore crystallisation/regeneration
- `MobBehaviorActuator` — mob behaviour
- `MobConditioningEngine` — mob conditioning (M4.4)
- `MobConditioningService` — mob conditioning service (M4.4)
- `MobConditioningConfig` — mob conditioning config (M4.4)
- `ResourceRegenerationActuator` — resource regeneration
- `MobBehaviorActuator` — mob behaviour
- `UTDStateProvider` — seven snapshot methods (M4.3)
- `UTDEventProvider` — event types (M4.3)
- `UTDActuationProvider` — actuation provider (M4.3)
- `UTDIntegrationActuation` — integration actuation (M4.1)
- `SubstrateSourceRegistry` — source registry (M4.3)
- `ActuationRateLimiter` — rate limiter (M4.3)
- `ProductionEpochScheduler` — epoch scheduler (M4.5)
- `BoundedInterpretationScheduler` — interpretation scheduler (M4.5)
- `IntegrationEpoch` — integration epoch (M4.5)
- `TensionServerTick` — server tick (M4.5)
- `ChunkTensionData` — chunk tension data (M4.5)
- `TickBudget` — tick budget (M4.5)
- `TickBudgetDiagnostics` — tick budget diagnostics (M4.5)

#### Companions (M4.2)
- JustQuests — four objective types, QuestProgressService.advance
- Scriptor — four words, rate limiting
- Jade — server-authoritative state, tooltips

#### Public API (M4.3)
- UTDStateProvider — seven methods
- UTDEventProvider — event types
- UTDActuationProvider — validation rejection reasons

#### Mob conditioning (M4.4)
- MobConditioningEngine
- MobConditioningService
- MobConditioningConfig
- ConditioningBand

#### Scheduler/lifecycle (M4.5)
- ProductionEpochScheduler
- BoundedInterpretationScheduler
- IntegrationEpoch
- TensionServerTick
- ChunkTensionData
- TickBudget
- TickBudgetDiagnostics

#### Research harness (M4.6)
- ExperimentHarness
- HarnessCommands
- ResearchAgentInterventionRunner
- ResearchAgentController
- ClientBaritoneExecutor
- BaritoneClientIntegration
- HarnessInterventionRequestPacket
- HarnessInterventionReportPacket
- ExperimentLogger
- HarnessRecord

#### Cross-system (M4.7)
- Substrate state ↔ Ecological succession ↔ Region state
- Disturbance delivery ↔ Field actuators
- Mob conditioning ↔ Resource regeneration
- Weather decisions ↔ Companion integrations
- Public APIs ↔ Events
- Production schedulers

---

## 4. Required deliverables under `analysis/AWE_LIVE_VALIDATION/MILESTONE_4/`

To be created:
1. `MILESTONE_4_IMPLEMENTATION_REPORT.md` — initial state, files inspected, defects found, corrections, tests, regression results
2. `MILESTONE_4_ACCEPTANCE_MATRIX.md` — map every M4 requirement to campaign section, source location, status, evidence, limitations, verdict
3. `M4_ACTUATOR_COVERAGE.md` — eight registered actuator IDs, pathways, triggers, coverage
4. `M4_COMPANION_INTEGRATION_MATRIX.md` — JustQuests, Scriptor, Jade coverage
5. `M4_PUBLIC_API_COVERAGE.md` — seven UTDStateProvider methods, event types, actuation provider
6. `M4_MOB_CONDITIONING_COVERAGE.md` — conditioning bands, triggers, tests
7. `M4_SCHEDULER_LIFECYCLE_COVERAGE.md` — scheduler contracts, epoch creation, commit, shutdown
8. `M4_RESEARCH_HARNESS_COVERAGE.md` — protocol, lifecycle, measurement
9. `M4_CROSS_SYSTEM_INTEGRATION.md` — dependency/ownership diagram, cross-system pathways

---

## 5. Structural defects identified (pre-existing, from dirty tree inspection)

### Known from MASTER_REPORT.md WP7 findings
1. **Three copies of 0.35**: `TensionThresholds.CHUNK_STRAINED_THRESHOLD`, `UTDConfig.regionActiveTensionThreshold`, hard-coded GROWING clause (dead; GROWING unreachable)
2. **Fractured 0.60 duplicated** between `TensionThresholds` and `StormManager`
3. **Maturity cutoffs 0.5 / 0.35** unnamed local literals with no documented derivation
4. **Shared `ANCIENT` label** across region and succession concepts
5. **`core` ↔ `ecology` static cycle**: `RegionManager` imports `RegionEcologyManager`; `RegionEcologyManager` imports `RegionManager`
6. **API layering cycle**: `api` is both downstream surface and event bus used by core/ecology
7. **`Region.getMeanDepth()` doc error**: comment says "historical age"; field Depth is not region age
8. **Unused surface**: ARCANE/BIOLOGICAL have no actuator; THERMAL/HYDROLOGICAL have no source or consumer

### From OFFLINE_COMPLETION defect report
9. G-11: `Regions=0` and mining timeouts — runtime-only, needs live client/server/harness
10. G-13: S2-D artificial rectangular edges — remains unresolved, needs live observation or owner interpretation
11. G-14: S5-D missing configurations — four separate server starts required

### From current inspection (pending)
Will verify each actuator's registration, scheduler dispatch, lifecycle hooks, event wiring, null guards, and rate limiting.

---

## 6. Preflight verification status

### Build verification
- `./gradlew test` → PASSED (1,514 tests, 0 failures, 0 errors, 0 skipped)
- `./gradlew build -x test` → PASSED (JAR + sources JAR)
- Manifest verification → PASSED (all SHA-256 checksums verified)

### Known working integrations (from offline completion)
- G-01: integration actuation deposits bounded disturbance once per accepted event ✅
- G-02: coupling diagnostics and chunkinfo lines ✅ (read-only)
- G-03: Jade block-entity + plain-block provider ✅ (offline tested)
- G-04: SchedulerTelemetry in field_summary ✅ (emission compiles)
- G-05: Manifest with SHA-256 verification ✅
- G-06: Five coverage matrices exist ✅

### Outstanding before M4 started
- S3-B full gate (live) — outstanding, not PASS
- G-11, G-13, G-14 — runtime-only or unresolved
- All M4 components — not yet inspected headlessly

---

## 7. Authorised M4 scope

Per the specification, M4 is headless-only. Authorised corrections are limited to structural defects:
- Missing registrations
- Missing integration hooks
- Missing lifecycle cleanup
- Null-pointer guards
- Incorrect adapter contracts
- Optional dependency crashes
- Incorrect threading boundaries
- Broken request/response correlation
- Duplicate processing
- Incorrect persistence plumbing (no semantic change)

NOT authorized:
- Any substrate equation or coefficient change
- Any ecological succession rate or threshold change
- Any actuator trigger threshold change
- Any weather threshold change
- Any default configuration semantics change
- Any AWE-7 numerical digest change
- Any model tuning to obtain a PASS

---

## 8. Next steps (per specification Section 12)

Will systematically inspect each component and create the required coverage matrices and reports. Starting with M4.1 — actuator integration analysis.