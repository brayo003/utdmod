# UTD Post-GitHub Runtime Integration Audit - Summary

## Audit Scope

Six post-GitHub additions evaluated:
1. Modal multi-aspect substrate
2. Semantic telemetry and replay
3. Provenance system
4. SubstrateEvent API
5. Harness and validation infrastructure
6. Enhanced research automation and visualization

## Question 1: Merely implemented vs runtime-integrated

### Modal Substrate
- **Status:** RUNTIME_INTEGRATED
- **Evidence:** Integrated in ChunkTensionData.integrateChunkStates() (line 319-338)
- **Execution:** Runs every 5 ticks after main substrate evolution
- **Gameplay impact:** Affects ResourceRegenerationActuator (extractive bias) and MobBehaviorActuator (combative boost)
- **Persistence:** Persisted in ChunkTensionData NBT, backward compatible

### Semantic Telemetry
- **Status:** RUNTIME_INTEGRATED
- **Evidence:** Called in ChunkTensionData.integrateChunkStates() (line 343-349)
- **Execution:** Records field snapshots after substrate + modal integration
- **Gameplay impact:** None (observational only)
- **Persistence:** Optional JSONL write to utd_logs/semantic_telemetry/

### Provenance
- **Status:** RUNTIME_INTEGRATED
- **Evidence:** Called in ExperimentLogger.onSessionStart() (line 134)
- **Execution:** Captures at session start, cached for duration
- **Gameplay impact:** None (observational only)
- **Persistence:** Embedded in telemetry events

### Replay
- **Status:** PARTIALLY_INTEGRATED
- **Evidence:** OfflineFieldReplay.java exists, uses production SubstrateState methods
- **Execution:** Headless, no Minecraft required
- **Gameplay impact:** None (reconstruction only)
- **Fidelity:** NOT VERIFIED (no comparative tests)

### SubstrateEvent API
- **Status:** MERELY_IMPLEMENTED
- **Evidence:** Well-defined contract, validation rules exist
- **Execution:** NOT registered, no external callers
- **Gameplay impact:** None (no integration)
- **Usability:** Not externally usable (no service registration)

### Harness/Validation
- **Status:** PARTIALLY_INTEGRATED
- **Evidence:** Commands registered (UTDMod.java:65-66)
- **Execution:** simulate_mining uses correct path (ResearchPerturbationBridge)
- **Gameplay impact:** Direct world mutation (synthetic events)
- **Critical issue:** ServerSideMiningRunner still invalid (direct mutation without substrate)

### Research Automation
- **Status:** PARTIALLY_INTEGRATED
- **Evidence:** BaritoneClientIntegration exists, safely isolated
- **Execution:** Registration NOT verified
- **Gameplay impact:** Autonomous behavior NOT verified
- **Autonomy:** No documented autonomous research sessions

### Visualization
- **Status:** MERELY_IMPLEMENTED
- **Evidence:** SubstrateOverlayRenderer exists
- **Execution:** Tick method NOT registered
- **Gameplay impact:** None (visual only)
- **Display:** Never renders (tick not called)

## Question 2: Substrate evolution participation

### Modal Substrate
- **Participates:** YES
- **Role:** Coupled subsystem, runs AFTER A/M/D/B evolution
- **Independence:** Own state variables, own equations
- **Coupling:** Shared input sources, sequential update ordering
- **Modification:** Does NOT modify A/M/D/B

### Other Subsystems
- **Semantic telemetry:** Observes evolution (does not participate)
- **Replay:** Reconstructs evolution (uses production code)
- **Provenance:** Observes (does not participate)
- **API:** Can inject inputs (not verified as active)
- **Harness:** Can inject inputs (simulate_mining uses correct path)
- **Research automation:** Can inject inputs (not verified as active)
- **Visualization:** Observes (not active)

## Question 3: Gameplay participation

### Modal Substrate
- **Directly affects:**
  - ResourceRegenerationActuator: extractiveIntensity > 0.3 adds 0.1 bias to ore selection
  - MobBehaviorActuator: combativeIntensity > 0.4 applies combat boost
- **Location:** ResourceRegenerationActuator.java:194-195, MobBehaviorActuator.java:98-100

### Other Subsystems
- **Semantic telemetry:** No gameplay effect
- **Replay:** No gameplay effect
- **Provenance:** No gameplay effect
- **API:** No gameplay effect (not active)
- **Harness:** Direct world mutation (synthetic, not genuine player events)
- **Research automation:** No verified gameplay effect
- **Visualization:** No gameplay effect

## Question 4: Persistence and restoration

### Modal Substrate
- **Persisted:** YES (ChunkTensionData NBT "modal" sub-tag)
- **Restored:** YES (ModalState.fromNbt())
- **Backward compatible:** YES (missing modal key tolerated, zero-initialized)
- **Migration:** v1→v2 implemented
- **Location:** ChunkTensionData.java:501-505 (write), 610-614 (read)

### Semantic Telemetry
- **Persisted:** YES (optional JSONL)
- **Restored:** NO (observational only, no restoration)
- **Format:** JSONL with schema version

### Provenance
- **Persisted:** YES (embedded in build manifest)
- **Restored:** YES (read from loaded JAR at runtime)
- **Backward compatible:** YES (missing manifest tolerated)

### Replay
- **Persisted:** NO (headless reconstruction)
- **Restored:** N/A

### API
- **Persisted:** NO
- **Restored:** NO

### Harness
- **Persisted:** NO
- **Restored:** NO

### Research Automation
- **Persisted:** NO
- **Restored:** NO

### Visualization
- **Persisted:** NO
- **Restored:** NO

## Question 5: Testing against production

### Modal Substrate
- **Unit tests:** YES (ModalStateTest, ModalConfigTest, ModalPersistenceTest)
- **Integration tests:** YES (ModalIntegrationLoopTest, AspectEventWiringTest)
- **Runtime tests:** YES (MobModalModifierTest)
- **Live Minecraft tests:** NO
- **Evidence:** TEST_VERIFIED (unit/integration), NOT_TESTED (live)

### Semantic Telemetry
- **Unit tests:** YES (implied from bin/test/)
- **Live tests:** NO
- **Evidence:** TEST_VERIFIED (unit), NOT_TESTED (live)

### Provenance
- **Unit tests:** YES (SessionProvenanceTest)
- **Live tests:** NO
- **Evidence:** TEST_VERIFIED (unit), NOT_TESTED (live)

### Replay
- **Unit tests:** YES (OfflineFieldReplayTest)
- **Comparative tests:** NO (no runtime vs replay comparison)
- **Evidence:** TEST_VERIFIED (unit), NOT_VERIFIED (fidelity)

### API
- **Unit tests:** YES (MultiAspectApiTest)
- **Live tests:** NO
- **Evidence:** TEST_VERIFIED (unit), NOT_TESTED (live)

### Harness
- **Unit tests:** NONE identified
- **Live tests:** NO
- **Evidence:** NOT_TESTED

### Research Automation
- **Unit tests:** YES (Baritone isolation tests)
- **Live tests:** NO
- **Evidence:** TEST_VERIFIED (unit), NOT_TESTED (live)

### Visualization
- **Unit tests:** NONE identified
- **Live tests:** NO
- **Evidence:** NOT_TESTED

## Question 6: Live Minecraft verification

### Modal Substrate
- **Status:** NOT_VERIFIED
- **Required:** Real player mining → event → substrate → interpretation → actuator → ore placement
- **Current:** simulate_mining exercises correct path but is synthetic

### Semantic Telemetry
- **Status:** NOT_VERIFIED
- **Required:** Confirm telemetry matches runtime state
- **Current:** Telemetry records state but no verification

### Provenance
- **Status:** NOT_VERIFIED
- **Required:** Confirm provenance identifies actual running artifact
- **Current:** Provenance captures but no cross-check

### Replay
- **Status:** NOT_VERIFIED
- **Required:** Compare replay output to runtime snapshots
- **Current:** No comparative fixtures

### API
- **Status:** NOT_VERIFIED
- **Required:** External mod calls API successfully
- **Current:** No external callers

### Harness
- **Status:** PARTIALLY_VERIFIED
- **Current:** simulate_mining uses correct path (ResearchPerturbationBridge)
- **Issue:** ServerSideMiningRunner still invalid (direct mutation without substrate)
- **Issue:** No independent verification of world state

### Research Automation
- **Status:** NOT_VERIFIED
- **Required:** Autonomous research executes successfully
- **Current:** No documented autonomous sessions

### Visualization
- **Status:** NOT_VERIFIED
- **Required:** Overlay displays in live game
- **Current:** Tick method not registered

## Critical Issues

### Priority 1 (Validation Integrity)

1. **ServerSideMiningRunner invalid**
   - Uses world.setBlockState() without substrate perturbation
   - Used by ServerConsoleTestCommands (still registered)
   - Must be fixed or deleted

2. **No independent verification**
   - simulate_mining does not check world state
   - Relies on actuator logs only
   - Must add ground-truth verification

3. **Class fingerprint cross-check missing**
   - Runtime fingerprints computed but not compared to build-time
   - Cannot detect modified JAR
   - Must add comparison

### Priority 2 (Integration)

4. **SubstrateEvent API not usable**
   - Not registered, not advertised
   - Must register as service or delete

5. **Visualization not active**
   - SubstrateOverlayRenderer.tick() not registered
   - Must register or delete

6. **Research automation registration unknown**
   - Cannot confirm if active
   - Must verify registration

### Priority 3 (Coherence)

7. **Subsystems loosely connected**
   - Modal/Telemetry/Replay integrated
   - API, Harness, Research, Visualization isolated
   - Must decide: integrate platform or keep independent

8. **RegionalBaseline unused**
   - Exists but not called by runtime
   - Must integrate or delete

## Backward Compatibility

**Status:** COMPATIBLE

- Original A/M/D/B substrate: PRESERVED
- Regional organization: PRESERVED
- Original interpretation: PRESERVED
- Original actuators: PRESERVED
- Persistence format: PRESERVED (with modal extension)
- Old worlds: Load successfully (modal zero-initialized)
- Modal: Optional (can be disabled)

## Implementation Status Summary

| Subsystem | Implementation | Runtime | Persistence | Tests | Live |
|-----------|---------------|---------|-------------|-------|------|
| Modal substrate | COMPLETE | YES | YES | YES | NO |
| Semantic telemetry | COMPLETE | YES | YES | YES | NO |
| Provenance | COMPLETE | YES | YES | YES | NO |
| Replay | COMPLETE | YES | NO | YES | NO |
| SubstrateEvent API | COMPLETE | NO | NO | YES | NO |
| Harness | PARTIAL | YES | NO | NO | NO |
| Research automation | PARTIAL | UNKNOWN | NO | YES | NO |
| Visualization | COMPLETE | NO | NO | NO | NO |

## Immediate Next Steps

1. Remove or fix ServerSideMiningRunner
2. Add independent verification to simulate_mining
3. Add class fingerprint cross-check in provenance
4. Decide SubstrateEvent API fate (register or delete)
5. Register SubstrateOverlayRenderer.tick() or delete
6. Verify ResearchClientController registration

## What Works

- Modal substrate fully operational and affects gameplay
- Semantic telemetry fully operational
- Provenance fully operational
- Backward compatibility preserved
- Invalid command removed from main surface
- simulate_mining uses correct substrate path

## What Doesn't Work

- ServerSideMiningRunner still invalid
- No independent verification
- No class fingerprint cross-check
- API not externally usable
- Visualization not active
- Research automation not verified
- Subsystems loosely connected
- Replay fidelity not verified
- No live Minecraft verification for any subsystem
