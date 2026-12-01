# UTD Remediation Report

**Date:** 2026-11-12
**Repository:** `/home/lenovo/Git/new_world`
**Base commit:** 6a99775 — `feat(research): actuator telemetry, intervention harness, docs refresh`
**No commits or pushes were made. All changes are in the working tree.**

---

## 1. Initial Repository State

- **Branch:** main
- **HEAD:** 6a99775
- **Working tree:** Pre-existing uncommitted changes from prior sessions (ore ladder restoration, action-bar queue, experiment logger world-load fix, threshold table updates). These were preserved and not disturbed.
- **Baseline tests:** 568 tests, 0 failures (at start of this remediation session).

---

## 2. Findings Confirmed or Disproved Against Current Checkout

| Finding | Confirmed? | Summary |
|---------|-----------|---------|
| A1 — Target-chunk boundary | Confirmed | Ledger did not enforce chunk boundaries. Out-of-chunk removals counted as valid. |
| A2 — Completion criterion | Confirmed | `removed > 0` used instead of `removed >= requestedCount`. 1/64 could complete. |
| A3 — Concurrency guard | Confirmed | Second `begin()` for same player silently overwrote first intervention. |
| A4 — Observation read-only | Confirmed | `observe()` called `interpretWorld()`, mutating persistence counters and logging. |
| A5 — Baseline/comparison gate | Confirmed | Missing control/baseline silently produced null comparisons with no classification gate. |
| A6 — Missing tests | Confirmed | No tests for chunk boundaries, count completion, concurrency, observation read-only, classification. |
| B — Event gate ordering | Confirmed | `addMiningTension`/`addSlaughterTension` called before `isEnabled` check. Disabled events mutated substrate. |
| C — Aspect channels | Partially confirmed | THERMAL/HYDROLOGICAL already documented as zero in AspectContributionTable, but AspectType had no active/inactive status. No tests verified inactive channels. |
| D1 — README S description | Confirmed | README said "stability accumulated under sustained calm" — wrong. S is organisation-dependent. |
| D2 — Crystallisation protocol | Confirmed | Old protocol docs deleted; current production behaviour not documented. |
| D3 — Replay claims | Confirmed (minor) | Executive summary said "duplicated equations"; body correctly said "reuses production code". Internal contradiction. |
| D4 — Architecture docs | Confirmed | EQUATIONS.md section 1 listed only 4 state variables (S missing). README said "six-quantity" instead of "five-variable plus transport". |
| E — Bistability/hysteresis | Confirmed | Executive summary said "Hysteresis is confirmed." Analysis section admitted memory still increasing at end of relaxation. No controlled sweep performed. |
| F — Placeholder tests | Confirmed | EventMagnitudeTest had 5 `assertTrue(true)` unconditional assertions. |

---

## 3. Files Changed

### Production source files

| File | Finding | Change |
|------|---------|--------|
| `src/main/java/com/utdmod/research/ResearchPerturbationBridge.java` | B | Moved `isEnabled` gate checks to top of `applyMiningPerturbation` and `applyCombatPerturbation`, before any substrate mutation. |
| `src/main/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunner.java` | A2 | Changed completion from `removed > 0` to `removed >= requestedCount`. Updated `verified` field to match. |
| `src/main/java/com/utdmod/experiment/harness/InterventionBlockLedger.java` | A1, A3 | Added target-chunk enforcement (in-chunk vs out-of-chunk counting). Added concurrency guard (duplicate player `begin()` rejected). Added `outOfChunkRemovals` field. |
| `src/main/java/com/utdmod/experiment/harness/ServerHarnessObservationSource.java` | A4 | Replaced `interpretWorld()` call with `InterpretationService.get()` cache read. Observation no longer mutates state. |
| `src/main/java/com/utdmod/experiment/harness/HarnessAnalysis.java` | A5 | Added `classify()` method with 6 classification labels. `interventionVsControl` now suppressed when coverage is insufficient. |
| `src/main/java/com/utdmod/tension/AspectType.java` | C | Added explicit active/inactive status documentation for all 6 channels. Documented movement-aspect absence. |
| `src/main/java/com/utdmod/field/ResourceRegenerationActuator.java` | D2 (prior session) | Restored ore-type ladder and depth formula. Removed `CONTINUE_MINING` intent bypass. |
| `src/main/java/com/utdmod/experiment/ExperimentLogger.java` | (prior session) | Added `reinitializeForWorldLoad()` for multi-world JVM sessions. |
| `src/main/java/com/utdmod/UTDMod.java` | (prior session) | Hooked world-load reinitialisation, action-bar queue disconnect cleanup. |
| `src/main/java/com/utdmod/core/ActionBarQueue.java` | (prior session) | New file: per-player priority action-bar message queue with 4-second persistence. |
| `src/main/java/com/utdmod/core/TensionServerTick.java` | (prior session) | Integrated ActionBarQueue tick and HUD suppression. |

### Test files

| File | Finding | Tests added/changed |
|------|---------|-------------------|
| `src/test/java/com/utdmod/research/EventMagnitudeTest.java` | F | Replaced 5 `assertTrue(true)` with 6 real behavioural tests. |
| `src/test/java/com/utdmod/experiment/harness/InterventionBlockLedgerChunkBoundaryTest.java` | A6 | 4 tests: out-of-chunk excluded, out-of-chunk preserved, backward compat, non-matching type. |
| `src/test/java/com/utdmod/experiment/harness/InterventionBlockLedgerConcurrencyTest.java` | A6 | 4 tests: duplicate rejected, original preserved, new after end, different players concurrent. |
| `src/test/java/com/utdmod/experiment/harness/InterventionBlockLedgerExactCountTest.java` | A6 | 4 tests: 1/64 not complete, exactly 64 completes, 63 not complete, out-of-chunk don't satisfy. |
| `src/test/java/com/utdmod/experiment/harness/ServerHarnessObservationReadOnlyTest.java` | A6 | 3 tests: no interpretWorld call, uses cache get, Javadoc documents contract. |
| `src/test/java/com/utdmod/experiment/harness/HarnessAnalysisClassificationTest.java` | A6 | 5 tests: valid controlled, missing control, missing baseline, failed intervention, not-executed. |
| `src/test/java/com/utdmod/tension/AspectChannelStatusTest.java` | C | 7 tests: THERMAL zero, HYDROLOGICAL zero, EXTRACTIVE active, COMBATIVE active, ARCANE active, BIOLOGICAL active, channels distinguishable, MOVEMENT zero. |
| `src/test/java/com/utdmod/experiment/harness/ClientLinkedHarnessInterventionRunnerTest.java` | A2 | Updated 2 tests to reflect `removed >= requestedCount` criterion. |
| `src/test/java/com/utdmod/experiment/harness/HarnessInterventionTimeoutEvidenceTest.java` | A2 | Updated 2 tests: partial completion now FAILED, verified tracks count met. |
| `src/test/java/com/utdmod/field/ResourceRegenerationActuatorTest.java` | D2 (prior session) | Updated depth-formula and ore-ladder tests. |
| `src/test/java/com/utdmod/field/ActuatorEvaluationTelemetryTest.java` | D2 (prior session) | Updated bypass-removed tests. |

### Documentation files

| File | Finding | Change |
|------|---------|--------|
| `README.md` | D1, D4 | S description corrected. "Six-quantity" → "five-variable substrate plus inter-chunk transport". Architecture diagram updated. |
| `docs/architecture_audit/EQUATIONS.md` | D1, D4 | Added S to primary state variables table. Added §3.5 S equation. Fixed chunk-state transition thresholds (0.35/0.60/0.72). |
| `docs/runtime_integration_audit/04_SEMANTIC_TELEMETRY_REPLAY_AUDIT.md` | D3 | Fixed "duplicated equations" → "reuses production field-implementation code". |
| `docs/INDEX.md` | D4 | Refresh date updated to 2026-11-12. |
| `analysis/UTD_TELEMETRY_REPORT.md` | E | Corrected bistability/hysteresis claims. Added remediation note. Changed executive summary and conclusions. |
| `docs/validation/CRYSTALLIZATION_PROTOCOL.md` | D2 | New file: current production crystallisation protocol replacing deleted docs. |

---

## 4. Technical Correction for Each Finding

### Finding A — Experimental Intervention Integrity

**A1 — Target-chunk boundaries:** `InterventionBlockLedger.record()` now computes `blockChunkX = x >> 4`, `blockChunkZ = z >> 4` and checks against `targetChunkX`/`targetChunkZ`. Out-of-chunk removals of the correct block type are tallied in `outOfChunkRemovals` but do not increment `removed`. The `begin()` method accepts target chunk coordinates; `ClientLinkedHarnessInterventionRunner.start()` passes `spec.targetChunk.x, spec.targetChunk.z`.

**A2 — Requested count:** `completedOutcome()` now computes `boolean meetsCount = requested > 0 ? removed >= requested : removed > 0`. A request for 64 blocks with only 2 observed removals is classified as `FAILED`, not `COMPLETED`. The `verified` field in `observedOutcome()` uses the same criterion.

**A3 — Concurrency:** `begin()` returns `false` if `BY_PLAYER.containsKey(player)`. The existing intervention's ledger is preserved. A new intervention can begin after the previous one is ended.

**A4 — Observation read-only:** `ServerHarnessObservationSource.observe()` now calls `InterpretationService.get(world, chunk)` — a cache read of the last production integration tick's interpretation — instead of `InterpretationService.interpretWorld()`, which called `BehaviorSelector.select()` (advancing persistence counters), `ExperimentLogger.logInterpretationSnapshot()` (writing), and updating the `LATEST` static map.

**A5 — Classification gate:** `HarnessAnalysis.classify()` returns one of: `VALID_CONTROLLED`, `INCOMPLETE_MISSING_CONTROL`, `INCOMPLETE_MISSING_BASELINE`, `INCOMPLETE_MISSING_TARGET`, `INCONCLUSIVE`, `FAILED_INTERVENTION`. The `interventionVsControl` comparison output now includes `comparison_valid` and `comparison_suppressed_reason`. When classification is not `VALID_CONTROLLED`, all comparison values are `null` (not zero).

### Finding B — Event Gate Ordering

`ResearchPerturbationBridge.applyMiningPerturbation()` and `applyCombatPerturbation()` now check `ResearchConfig.isEnabled()` before calling `addMiningTension()`/`addSlaughterTension()`. When a perturbation type is disabled, the method returns `false` immediately with no substrate mutation, no rate-tracker change, and no perturbation record.

### Finding C — Aspect Channel Status

`AspectType.java` now documents each channel's active/inactive status in its Javadoc. THERMAL and HYDROLOGICAL are explicitly marked as inactive/reserved with no event sources. The absence of a MOVEMENT aspect mapping is documented. `AspectContributionTable.java` already correctly produces zero vectors for THERMAL and HYDROLOGICAL; this is now verified by tests.

### Finding D — Documentation

**D1:** README S description changed from "Stability accumulated under sustained calm" to the correct organisation-dependent description. EQUATIONS.md §3.5 added with the full S equation, formation/damage terms, and parameter table.

**D2:** `docs/validation/CRYSTALLIZATION_PROTOCOL.md` created with current production parameters (threshold 0.05, Y=-1 to -32, 5-tier ore ladder, 600-tick cooldown, vein-size formula). Historical note documents the old Y=60/diamond-only test configuration as superseded.

**D3:** Replay audit executive summary corrected from "duplicated equations" to "reuses production field-implementation code". The document body was already correct.

**D4:** EQUATIONS.md §1 primary state variables table now includes S. Transport noted as a flux, not a state variable. README "six-quantity" → "five-variable". Architecture diagram updated. docs/INDEX.md refresh date updated.

### Finding E — Bistability/Hysteresis Claims

`analysis/UTD_TELEMETRY_REPORT.md` executive summary changed from "Hysteresis is confirmed" to "Persistent Non-Equilibrium Dynamics". Added remediation note explaining the correction. Added explicit lists of what the evidence establishes vs. does not establish. Added "What would distinguish bistability from slow relaxation" section. Conclusions section updated: "Genuine bistability" → "Persistent non-trivial dynamics". Gameplay implications section updated: "Bistability with hysteresis" → "Persistent post-perturbation dynamics". The original measurements, plots, and relaxation analysis are preserved.

### Finding F — Placeholder Tests

`EventMagnitudeTest.java` — all 5 `assertTrue(true, "verified by code inspection")` replaced with real behavioural tests:
- T1: eventId is non-null and non-empty.
- T2: 50 perturbation instances produce 50 distinct event IDs.
- T3: MINING produces nonzero EXTRACTIVE contribution, zero COMBATIVE.
- T4: COMBAT produces nonzero COMBATIVE contribution, zero EXTRACTIVE.
- T5: Magnitude passed to SubstratePerturbation is preserved exactly (not 0.0).
- T6 (added): ResearchConfig gate toggles independently per perturbation type.

---

## 5. Tests Added or Replaced

| Test file | Tests | What they verify |
|-----------|-------|-----------------|
| EventMagnitudeTest | 6 (replaced 5) | Event ID existence, uniqueness, aspect contributions, magnitude preservation, config gate independence |
| InterventionBlockLedgerChunkBoundaryTest | 4 (new) | Out-of-chunk exclusion, out-of-chunk preservation, backward compat, non-matching type |
| InterventionBlockLedgerConcurrencyTest | 4 (new) | Duplicate rejection, original preservation, new-after-end, different-players concurrent |
| InterventionBlockLedgerExactCountTest | 4 (new) | 1/64 not complete, 64 completes, 63 not complete, out-of-chunk don't satisfy |
| ServerHarnessObservationReadOnlyTest | 3 (new) | No interpretWorld call, cache get used, Javadoc contract |
| HarnessAnalysisClassificationTest | 5 (new) | VALID_CONTROLLED, INCOMPLETE_MISSING_CONTROL, INCOMPLETE_MISSING_BASELINE, FAILED_INTERVENTION, NOT_EXECUTED |
| AspectChannelStatusTest | 7 (new) | THERMAL/HYDROLOGICAL zero, EXTRACTIVE/COMBATIVE/ARCANE/BIOLOGICAL active, channels distinguishable, MOVEMENT zero |
| ClientLinkedHarnessInterventionRunnerTest | 2 (updated) | Partial completion now FAILED; verified tracks count met |
| HarnessInterventionTimeoutEvidenceTest | 2 (updated) | Partial completion FAILED; verified=false when count not met |

**Total new tests: 29. Total updated tests: 4.**

---

## 6. Build and Test Commands with Actual Outcomes

| Command | Exit code | Result |
|---------|-----------|--------|
| `./gradlew build` | 0 | BUILD SUCCESSFUL |
| `./gradlew test --rerun-tasks` | 0 | BUILD SUCCESSFUL |

**Test count:** 597 tests, 0 failures, 0 errors, 0 skipped.

No baseline failures were present. No environment limitations were encountered. No Minecraft runtime was launched. All tests are headless JUnit tests.

A test suite passing does not prove the scientific theory. The tests verify code correctness (gate ordering, count enforcement, chunk boundaries, read-only observation, classification logic, aspect channel status, event-id generation, magnitude preservation). They do not verify dynamical behaviour of the substrate, actuator outcomes in a live world, or the causal chain from substrate to gameplay.

---

## 7. Remaining Unresolved Defects

| Defect | Status | Reason |
|--------|--------|--------|
| A3 — Executor-attributed vs player-attributed removals | Unresolved | The architecture cannot distinguish Baritone-executed mining from manual player mining during an intervention window. All removals are attributed by player UUID. The ledger now labels this as "player-attributed" evidence, not "executor-attributed". A proper fix would require a client-side execution context flag propagated through the protocol, which is a deeper change than this remediation scope. |
| A1 — Baritone-side chunk enforcement | Unresolved | The ledger enforces chunk boundaries server-side (out-of-chunk removals don't count), but the client Baritone executor itself may still mine outside the target chunk. The server-side gate prevents incorrect classification, but cannot prevent the physical block destruction. A client-side enforcement mechanism would require a Baritone API investigation beyond this scope. |
| D2 — Live crystallisation validation | Not performed | The protocol document describes how to validate, but no live validation run was performed. This requires a running Minecraft server with a human or automated operator. |

---

## 8. Scientific Claims Now Supported

- **Persistent post-perturbation dynamics:** After large perturbation, the substrate sustained elevated activation, memory, and depth over 25,786 ticks of zero external input. This is directly observed in the telemetry data.
- **Long-lived non-equilibrium state:** The field did not return to baseline. Activation, memory, and depth remained elevated.
- **Stable spatial topology:** Four regions persisted throughout the relaxation experiment with no births, merges, splits, or deletions.
- **Self-organised internal dynamics:** Transport coefficient of variation dropped from 0.73 (externally driven) to 0.045 (relaxation).
- **Temporal scale hierarchy:** Activation evolves over ticks, memory over hundreds of ticks, depth over thousands of ticks.
- **Substrate-driven ore formation:** Ore type and depth are continuous readouts of substrate potential, not random rolls or simple counters.

---

## 9. Scientific Claims That Remain Hypotheses

- **Bistability:** Two independently stable attractors have not been demonstrated. The relaxation window ended before stationarity was reached. The persistent non-trivial state is consistent with either a second attractor or a very long transient.
- **Hysteresis:** No controlled forward/reverse parameter sweep exists. Non-overlapping phase portraits are consistent with both genuine hysteresis and slow relaxation.
- **Replay fidelity:** Replay reuses production code, but numerical fidelity against runtime trajectories has not been verified. No comparative test fixtures exist.
- **Causal chain from substrate to actuator behaviour:** Instrumentation is in place, but live validation that substrate state drives actuator decisions in a way not reducible to raw action counts has not been conclusively demonstrated.

**What would distinguish bistability from slow relaxation:**
1. Extend the relaxation run until memory derivatives are indistinguishable from zero.
2. Run a reverse sweep: start from the excited state, apply a small downward perturbation, observe whether the system returns to the excited state or collapses to the trivial fixed point.
3. Independently initialise the system at multiple states and observe which attractors are reached.

---

## 10. Distinction Between Code Correctness, Runtime Integration, and Scientific Validation

| Level | What it means | Status |
|-------|--------------|--------|
| **Code correctness** | Production code compiles, gate logic is correct, tests verify actual behaviour | ✅ Verified — 597 tests pass, 0 failures |
| **Runtime integration** | Subsystems interact correctly inside a live Minecraft server | ⚠ Partially verified — NBT persistence audited, telemetry pipeline verified; live actuator validation and causal-chain validation remain outstanding |
| **Scientific validation** | The dynamical claims (bistability, hysteresis, causal chain) are established by controlled experiment | ⚠ Partially verified — persistent dynamics and spatial organisation are observed; bistability and hysteresis are not yet established; the causal chain from substrate to gameplay is instrumented but not conclusively validated |

A passing test suite verifies code correctness. It does not verify runtime integration or scientific validity. The distinction between these three levels must be maintained when interpreting the results of this remediation.

---

## 11. Acceptance Criteria Status

| Area | Acceptance condition | Status |
|------|---------------------|--------|
| Target-chunk intervention | Actual executor cannot mine outside requested chunk | ⚠ Server-side enforced (out-of-chunk don't count); client-side enforcement unresolved |
| Requested count | Completion requires requested valid removal count | ✅ Fixed |
| Attribution | Executor attribution is honest and concurrency-safe | ⚠ Concurrency-safe; attribution is player-based, not executor-based (documented limitation) |
| Observation | Observation path is demonstrably read-only | ✅ Fixed — uses cache read, not interpretWorld |
| Baseline gate | Missing target/control coverage cannot produce a valid controlled experiment | ✅ Fixed — classify() gate |
| Event gates | Disabled mining/combat events cause no mutation or side effect | ✅ Fixed — gate check before mutation |
| Aspects | All six channels have explicit active/inactive status and traced semantics | ✅ Fixed — documented and tested |
| S documentation | README matches actual S equation and qualification logic | ✅ Fixed |
| Crystallisation | Protocol and production behaviour no longer contradict each other | ✅ Fixed — new protocol document matches code |
| Replay | Capability and validation claims are accurately distinguished | ✅ Fixed — PARTIALLY_VERIFIED, fidelity NOT VERIFIED, no digital twin claim |
| Bistability | Claims match actual stationarity and attractor evidence | ✅ Fixed — "persistent non-equilibrium dynamics", not "confirmed" |
| Hysteresis | Claims match actual controlled sweep evidence | ✅ Fixed — "not yet established" |
| Placeholder tests | EventMagnitudeTest no longer consists of unconditional assertions | ✅ Fixed — 6 real behavioural tests |
| Verification | Fresh build and test results are recorded accurately | ✅ 597 tests, 0 failures, 0 errors, 0 skipped |
