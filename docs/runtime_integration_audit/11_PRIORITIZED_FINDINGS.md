# Prioritized Findings and Next Steps

## Executive Summary

The audit found that the post-GitHub additions represent genuine engineering progress with three subsystems fully operational (modal substrate, semantic telemetry, provenance). However, the subsystems are loosely connected rather than forming a coherent platform. The harness infrastructure has been partially corrected but still contains invalid components. The SubstrateEvent API is well-designed but not externally usable. The original architecture remains fully backward compatible.

## Prioritized Findings

### Priority 1: Critical for Validation Integrity

**Finding 1: ServerSideMiningRunner still invalid**
- **Issue:** ServerSideMiningRunner uses direct world.setBlockState() without substrate perturbation
- **Impact:** ServerConsoleTestCommands still uses this invalid runner
- **Evidence:** ServerSideMiningRunner.java:133 (direct mutation, no ResearchPerturbationBridge call)
- **Status:** SOURCE_VERIFIED (invalid)
- **Risk:** If ServerConsoleTestCommands is used, it produces invalid validation results

**Finding 2: No independent verification in simulate_mining**
- **Issue:** simulate_mining does not verify world state after execution
- **Impact:** Relies on actuator logs only, no ground-truth check
- **Evidence:** HeadlessTestCommands.java:165-186 (no post-execution verification)
- **Status:** SOURCE_VERIFIED (missing verification)
- **Risk:** False positives if actuator logs incorrect

**Finding 3: Class fingerprint cross-check missing in provenance**
- **Issue:** Runtime class fingerprints computed but not compared to build-time baseline
- **Impact:** Cannot detect modified JAR or patched classes
- **Evidence:** SessionProvenance.java:317-337 (fingerprints computed, no comparison)
- **Status:** SOURCE_VERIFIED (missing cross-check)
- **Risk:** Modified artifacts could go undetected

### Priority 2: Integration Completeness

**Finding 4: SubstrateEvent API not externally usable**
- **Issue:** API not registered as service, not advertised, no external documentation
- **Impact:** Cannot be used by external mods despite being well-designed
- **Evidence:** No registration in UTDMod.java, no external callers
- **Status:** SOURCE_VERIFIED (not registered)
- **Risk:** Wasted engineering effort if intended for external use

**Finding 5: SubstrateOverlayRenderer tick not registered**
- **Issue:** Renderer exists but tick method not called from client tick handler
- **Impact:** Visualization never displays
- **Evidence:** SubstrateOverlayRenderer.java:20 (tick method exists, no registration)
- **Status:** SOURCE_VERIFIED (not registered)
- **Risk:** Visualization infrastructure unused

**Finding 6: ResearchClientController registration not verified**
- **Issue:** Cannot confirm if research controller is registered in client initialization
- **Impact:** Research automation may not be active
- **Evidence:** ResearchClientController.java exists, registration not verified
- **Status:** UNKNOWN (not verified)
- **Risk:** Research automation infrastructure may be inactive

### Priority 3: Coherence

**Finding 7: Subsystems loosely connected**
- **Issue:** Six additions form loose connections, not coherent platform
- **Impact:** Difficult to use as integrated system
- **Evidence:** Cross-subsystem integration matrix shows poor integration
- **Status:** SOURCE_VERIFIED (poor integration)
- **Specific gaps:**
  - Harness not integrated with modal state
  - API events not recorded in telemetry
  - Research actions not tracked in telemetry or provenance
  - Visualization not integrated with any subsystem

**Finding 8: RegionalBaseline not integrated**
- **Issue:** RegionalBaseline exists but not called by runtime
- **Impact:** Unused code
- **Evidence:** No references in ChunkTensionData or modal integration
- **Status:** SOURCE_VERIFIED (not integrated)
- **Risk:** Dead code, potential confusion

### Priority 4: Verification

**Finding 9: Replay fidelity not verified**
- **Issue:** No comparative tests between runtime and replay
- **Impact:** Cannot guarantee replay matches runtime
- **Evidence:** No fixtures identified, no comparative tests
- **Status:** NOT_VERIFIED
- **Risk:** Replay may diverge from runtime undetected

**Finding 10: Autonomous research behavior not verified**
- **Issue:** No documented autonomous research sessions
- **Impact:** Cannot confirm research automation actually works
- **Evidence:** No test runs, no documentation
- **Status:** NOT_VERIFIED
- **Risk:** Research automation may not produce autonomous behavior

## Next Steps

### Immediate (Before Further Gameplay Development)

1. **Remove or fix ServerSideMiningRunner**
   - Option A: Delete the class (recommended)
   - Option B: Add ResearchPerturbationBridge.call before world.setBlockState
   - Remove ServerConsoleTestCommands if it uses invalid runner
   - Verify no other code uses ServerSideMiningRunner

2. **Add independent verification to simulate_mining**
   - Check world state after simulate_mining execution
   - Verify ore blocks actually placed at expected coordinates
   - Compare with actuator logs for consistency
   - Report discrepancies explicitly

3. **Add class fingerprint cross-check in provenance**
   - Store build-time class fingerprints in utd_build_provenance.properties
   - Compare runtime fingerprints against build-time baseline
   - Report mismatch as integrity warning
   - Prevent execution if mismatch detected (optional)

### Short-Term (Integration Completeness)

4. **Decide SubstrateEvent API fate**
   - Option A: Register as Fabric service, add external documentation
   - Option B: Delete if not intended for external use
   - If keeping: integrate with telemetry and provenance

5. **Register SubstrateOverlayRenderer.tick()**
   - Add tick call in UTDModClient client tick handler
   - Verify overlay displays correctly
   - Add modal state visualization (optional enhancement)

6. **Verify ResearchClientController registration**
   - Check UTDModClient initialization
   - Confirm controller is registered
   - Test with and without Baritone
   - Document registration behavior

### Medium-Term (Coherence)

7. **Integrate harness with modal state**
   - Add modal state tracking to harness interventions
   - Record modal semantics in harness outcomes
   - Enable modal-aware validation scenarios

8. **Integrate API events with telemetry**
   - Record SubstrateEvent calls in SemanticTelemetry
   - Link API events to SessionProvenance
   - Add API event schema to SemanticTelemetrySchema

9. **Integrate research actions with telemetry and provenance**
   - Record research objectives in telemetry
   - Link research actions to SessionProvenance
   - Track research agent state in telemetry

10. **Decide RegionalBaseline fate**
    - Option A: Integrate into modal evolution
    - Option B: Delete if not needed
    - If keeping: add tests and documentation

### Long-Term (Verification)

11. **Add replay fidelity verification**
    - Create fixtures from runtime snapshots
    - Run replay on fixtures
    - Compare numerical residuals
    - Establish tolerance thresholds

12. **Verify autonomous research behavior**
    - Document research sessions
    - Capture telemetry from autonomous runs
    - Verify objectives are completed
    - Analyze behavior patterns

## Preservation Directives

### Must NOT Change

- **Substrate equations and parameters** - Wait for audit conclusions before any tuning
- **Modal integration equations** - Well-verified, no changes needed
- **Persistence format** - Backward compatible, no changes needed
- **Threshold centralization** - Correct refactoring, preserve
- **Persistence audit fixes** - Correct bug fixes, preserve

### Should NOT Change

- **Modal interpretation logic** - Affects gameplay, preserve current behavior
- **Actuator implementations** - Working correctly, preserve
- **Telemetry recording** - Working correctly, preserve
- **Provenance build-time logic** - Working correctly, preserve

### May Change After Corrections

- **ServerSideMiningRunner** - Fix or delete
- **ServerConsoleTestCommands** - Fix or delete
- **SubstrateEvent API** - Register or delete
- **SubstrateOverlayRenderer** - Register tick
- **RegionalBaseline** - Integrate or delete

## Evidence Requirements

### Before Making Changes

- **Any substrate equation change:** Requires replay fidelity verification (Priority 11)
- **Any parameter change:** Requires cross-language parity test verification
- **Any persistence format change:** Requires migration test verification
- **Any actuator logic change:** Requires live Minecraft verification

### Acceptable Changes Without New Evidence

- **Bug fixes** (with test coverage)
- **Refactoring** (with test verification)
- **Deletion of unused code** (with verification of unused status)
- **Documentation updates**

## Positive Accomplishments

### Operational Subsystems

1. **Modal substrate** - Fully integrated, affects gameplay, well-tested
2. **Semantic telemetry** - Fully integrated, records field state
3. **Provenance** - Fully integrated, tracks build and runtime identity

### Well-Designed Components

1. **Baritone integration** - Safely isolated, optional, reflection-based
2. **SubstrateEvent API** - Well-defined contract, good validation
3. **Replay system** - Reuses production code, deterministic

### Corrective Actions Taken

1. **Invalid command removed** - `/utdheadless mine` removed from command surface
2. **Correct path implemented** - simulate_mining uses ResearchPerturbationBridge
3. **AutoMiningValidator disabled** - No automatic invalid validation at startup

### Backward Compatibility

1. **Original architecture preserved** - A/M/D/B unchanged
2. **Old worlds load successfully** - Migration handled gracefully
3. **Modal is optional** - Can be disabled if desired

## Conclusion

The post-GitHub additions represent **significant and genuine engineering progress**. The modal substrate, semantic telemetry, and provenance systems are fully operational and well-integrated. However, the subsystems are **loosely connected** rather than forming a coherent platform. The harness infrastructure has been **partially corrected** but still contains invalid components that must be addressed. The SubstrateEvent API is well-designed but not externally usable.

**Immediate priority:** Address Priority 1 findings (ServerSideMiningRunner, independent verification, class fingerprint cross-check) before further gameplay development.

**Strategic decision:** Decide whether the subsystems should be integrated into a coherent platform (Priority 3) or remain independent components.

**Preservation directive:** Do not modify substrate equations, parameters, or gameplay behavior until audit conclusions are incorporated and replay fidelity is verified.

---
*END OF SECTION 11*
