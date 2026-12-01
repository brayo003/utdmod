# ANTIGRAVITY BOUNDED EXECUTION CONTRACT
**Project:** UTD Mod — Unified Tension Dynamics  
**Repo:** `/home/lenovo/Git/new_world`  
**Branch:** `main`, HEAD `71cdc88`  
**Build:** `./gradlew test` — 226 tests, 0 failures at contract start  
**Governing audit:** `demo/hia/UTD_ARCHITECTURE_AND_MATH_AUDIT.md`  
**Governing execution spec:** `demo/hia/KIRO_EXECUTION_PROMPT.md`  
**Independent verifier:** Kiro (reads this document, runs the verification commands, confirms PASS/FAIL without seeing your implementation first)

---

## 0. Inviolable rules

1. Before any edit, run and record: `git branch --show-current`, `git rev-parse HEAD`, `git status --short`, `git diff --stat`.
2. Preserve every existing user change, untracked file, and `.gitignore`d file. Do not run `git reset`, `git clean`, `git checkout --force`, or any command that discards working-tree state.
3. Do not commit, push, merge, create a PR, delete a branch, or rewrite history without separate explicit owner approval.
4. Do not change Minecraft/Fabric/Java versions, Gradle configuration, or dependency versions.
5. Work on **one defect at a time**. Complete a defect's tests, implementation, and verification run before starting the next defect.
6. After every defect, run `./gradlew test` and record the exact output line showing total tests, failures, and errors.
7. Do not change expected test values to make a failing test pass. State the invariant, derive the expected value independently, then implement to meet it.
8. Do not alter the Python reference scripts (`utd_reproducibility.py`, `utd_spatial_reproducibility.py`) or their expected JSON outputs to paper over a Java mismatch.
9. If a defect fix requires a design choice not covered by the audit ADRs, stop and describe the choice. Do not proceed silently.
10. If `./gradlew test` exits non-zero at any point, stop and report before touching the next defect.

---

## 1. Defects to fix — ordered, bounded, one at a time

The seven defects below map directly to the audit's defect register. Fix them in the order given. Each section states: what is broken, exactly what to change, and what tests must exist and pass.

---

### DEFECT 1 — D-001 — Incoming-only transport is linearly unstable (P0)

**What is broken**

`SubstrateTransport.computeIncoming` accumulates positive neighbor contributions with no source-side loss. On a 3×3 initialized grid the largest linearized activation eigenvalue is `+0.0162` per integration step — positive. One 0.042 stone impulse grows to center A≈0.495, mean M≈1.116 after 1000 no-input integration steps with no further external events.

Evidence: `utd_spatial_reproducibility.py` run from `demo/hia/` package, key output: `"largest_real_eigenvalue_per_integration_step": 0.01624955553170856`, `"zero_state_linearly_unstable": true`.

**What to implement**

Replace incoming-only accumulation with pairwise redistributive activation flux (ADR-011 model A):

- For each directed edge source→destination, compute a symmetric conductance `k_ij = k_ji ≥ 0`.
- Flux on that edge: `F_ij = k_ij * (A_source - A_dest)`. Positive when source is higher.
- Destination receives `+F_ij`. Source loses `-F_ij`. Both read tick-start state (synchronous update).
- Net flux into any isolated system (no external input) is zero: `sum over all pairs of F_ij = 0`.
- Memory, depth, and baseline may influence `k_ij` as a multiplier, but may not act as a hidden source term.
- Keep all other coefficients (`v2TransportGain`, depth modulation, stencil radius, distance decay) and the `0.75 * transportDrive` coefficient in `FieldDerivative` unchanged during this phase.
- Keep memory, depth, baseline, and resistance equations unchanged.

The change is confined to `SubstrateTransport.java` and any helper that computes the source-side loss term. Do not change `FieldDerivative.java` coefficients, `ParameterSet.java`, or any other class unless a compilation dependency forces it.

**Tests to write — class `TransportStabilityTest`**

Write these tests in `src/test/java/com/utdmod/tension/TransportStabilityTest.java`. All must pass.

```
T1_isolatedCell_noTransport
  Setup: one SubstrateState with A=0.5. Call computeIncoming with a lookup that returns null
  for all neighbors.
  Assert: return value == 0.0 exactly.

T2_twoEqualCells_zeroFlux
  Setup: two SubstrateStates with identical A. Each calls computeIncoming with the other as neighbor.
  Assert: both return values == 0.0 (equal states, no net flux).

T3_twoUnequalCells_fluxDirection
  Setup: source A=0.8, destination A=0.1.
  Assert: computeIncoming for destination > 0 (destination receives).
  Assert: computeIncoming for source < 0 OR compute source loss separately and confirm it equals
  the destination gain to within 1e-9 (flux is symmetric and conserved on this edge).

T4_graphSumInvariant_3x3
  Setup: 3×3 grid of SubstrateStates initialized with distinct nonzero A values (e.g., 0.1 to 0.9).
  Compute the full transport map for all nine cells (each reading tick-start state).
  Assert: sum of all nine computeIncoming return values == 0.0 within 1e-9.
  This is the graph-sum invariant: redistributive transport conserves total activation.

T5_zeroSeed_noInput_1000steps
  Setup: single isolated SubstrateState with A=M=D=B=S=0. SpatialStencil zero.
  Run 1000 integration steps with external=0, transport=0.
  Assert: A==0, M==0, D==0, B==0, S==0 after all 1000 steps (exact zero is a fixed point).

T6_seededGrid_noInput_bounded
  Setup: 3×3 grid, all states zero except center receives one 0.042 external impulse on step 0.
  Run 1000 integration steps with zero external input after the seed.
  Assert after 1000 steps:
    - center A < 0.05 (seed decays, not amplifies)
    - mean A across 9 cells < 0.005
    - mean M across 9 cells < 0.001
    - all values finite and >= 0
  This test WILL FAIL before the fix and MUST PASS after. Record both results.

T7_largeGrid_noInput_bounded
  Setup: 5×5 grid, center seeded with 0.042, all others zero. 1000 no-input steps.
  Assert: max A across 25 cells < 0.05. All finite.

T8_irregularDegree_conservation
  Setup: 5 cells in an L-shape (degrees 1, 2, 2, 2, 3). Distinct nonzero A.
  Assert: graph-sum invariant holds (sum of transport terms == 0.0 within 1e-9).
```

**Verification command Kiro runs**

```bash
cd /home/lenovo/Git/new_world
./gradlew test --tests "com.utdmod.tension.TransportStabilityTest" 2>&1 | tail -20
```

Expected: BUILD SUCCESSFUL, 0 failures, 8 tests executed.

Then Kiro runs the spatial Python script and checks that `zero_state_linearly_unstable` is now `false`:

```bash
cd /tmp/utd_audit_v2/utd_audit_package
python3 utd_spatial_reproducibility.py 2>&1 | grep -A3 '"linearization"'
```

Expected: `"largest_real_eigenvalue_per_integration_step"` is negative or zero, `"zero_state_linearly_unstable": false`.

**Stop gate:** If T6 passes before any change, the fix is not needed (re-inspect source). If T6 still fails after the implementation, the fix is wrong. Do not proceed to Defect 2 until both T6 passes and the Python script confirms stability.

---

### DEFECT 2 — D-004 — Movement-disabled fallback bypasses suppression (P1)

**What is broken**

In `TensionServerTick.trackPlayerMovement` (around line 315): when `ResearchPerturbationBridge.applyLocalPerturbation` returns `false` (which it does when `ResearchConfig.isEnabled(MOVEMENT)` is false), the code falls through to:

```java
chunkData(world).addInstantaneousImpulse(chunkPos, amount);
```

This directly injects substrate input, bypassing the suppression gate entirely. Disabling MOVEMENT via `ResearchConfig.setEnabled(PerturbationType.MOVEMENT, false)` has no effect on what reaches the substrate.

**What to implement**

Remove the `if (!applied)` fallback block entirely. The bridge's `false` return means the event was suppressed; no substrate mutation should follow. Do not replace it with anything.

The change is one method in `TensionServerTick.java`: delete the `if (!applied) { ... }` block that calls `addInstantaneousImpulse` and `TensionLogger.log`.

**Tests to write — class `MovementSuppressionTest`**

Write in `src/test/java/com/utdmod/tension/MovementSuppressionTest.java`.

```
T1_movementEnabled_bridgePathExists
  Confirm ResearchConfig.isEnabled(PerturbationType.MOVEMENT) returns true by default.
  This is a contract test: the path is enabled out of the box.

T2_movementDisabled_noImpulseQueued
  Setup: Create a ChunkTensionData. Call ResearchConfig.setEnabled(PerturbationType.MOVEMENT, false).
  Simulate what trackPlayerMovement does when the bridge returns false:
    - bridge returns false because MOVEMENT is disabled
    - assert that ChunkTensionData has 0.0 pending impulse for the target chunk
    - assert consumeInstantaneousImpulse returns 0.0
  The test exercises the logic path, not the Minecraft server. Model the bridge suppression
  directly: if ResearchConfig.isEnabled(MOVEMENT) is false, no addInstantaneousImpulse call
  should occur.

T3_movementEnabled_impulseIsQueued
  Setup: ChunkTensionData. ResearchConfig.setEnabled(PerturbationType.MOVEMENT, true).
  Call addInstantaneousImpulse(pos, 0.0015) directly (simulating the enabled path).
  Assert consumeInstantaneousImpulse returns 0.0015.
  This confirms the enabled path still works after the fallback is removed.

T4_disableReEnable_noLeakage
  Disable MOVEMENT, then re-enable it. Confirm no impulse is queued from the disabled period.
  Re-enable and inject 0.0015. Confirm 0.0015 is consumed. No residual from the disabled period.
```

**Restore test teardown:** Each test must call `ResearchConfig.setEnabled(PerturbationType.MOVEMENT, true)` in `@AfterEach` to avoid polluting other tests.

**Verification command Kiro runs**

```bash
cd /home/lenovo/Git/new_world
./gradlew test --tests "com.utdmod.tension.MovementSuppressionTest" 2>&1 | tail -15
```

Expected: BUILD SUCCESSFUL, 0 failures, 4 tests.

Kiro also runs:

```bash
grep -n "if (!applied)" src/main/java/com/utdmod/core/TensionServerTick.java
```

Expected: no output (the fallback block is gone).

**Stop gate:** If the `grep` still finds `if (!applied)` the fix is incomplete.

---

### DEFECT 3 — D-005 — First player position compared against world origin (P1)

**What is broken**

`TensionServerTick.java` line 296:

```java
double[] last = lastPlayerPos.computeIfAbsent(player.getUuid(), ignored -> new double[3]);
```

`new double[3]` initializes to `[0.0, 0.0, 0.0]`. On the player's first server tick, `dx/dy/dz` is computed against the origin. A player spawning at e.g. `(150, 64, -300)` produces `sqrt(150² + 64² + 300²) >> 0.01`, triggering a false movement impulse into the chunk containing `(0,0,0)`, not the player's actual chunk.

**What to implement**

In `trackPlayerMovement`, when the UUID is absent from `lastPlayerPos`, initialize the cache entry with the player's current coordinates and return without injecting any movement impulse. The first observation establishes the baseline; the second tick measures the real delta.

Change:
```java
double[] last = lastPlayerPos.computeIfAbsent(player.getUuid(), ignored -> new double[3]);
```

To (logic, not necessarily exact syntax):
```java
boolean firstObservation = !lastPlayerPos.containsKey(player.getUuid());
double[] last = lastPlayerPos.computeIfAbsent(player.getUuid(), ignored -> new double[]{cx, cy, cz});
if (firstObservation) {
    return;  // establish baseline, do not fire a movement event
}
```

The change is confined to `TensionServerTick.java`, one method.

**Tests to write — class `PlayerMovementTrackingTest`**

Write in `src/test/java/com/utdmod/tension/PlayerMovementTrackingTest.java`.

These tests cannot use `ServerPlayerEntity` (requires Minecraft runtime). They test the tracking logic directly by testing the cache contract:

```
T1_firstObservation_noDelta
  Model the cache contract directly in Java:
    - Create a HashMap<UUID, double[]>.
    - Simulate first observation: if UUID absent, put current coords [150, 64, -300], return.
    - Assert that no movement impulse was produced (the method returned early).
    - Assert the cache now contains [150, 64, -300] for the UUID.

T2_secondObservation_realDelta
  Continue from T1:
    - Simulate second observation at [151, 64, -300] (moved 1 block).
    - Compute dx=1, dy=0, dz=0. dx²+dy²+dz²=1 > 0.01.
    - Assert a movement impulse of 0.0015 would be queued for the real chunk.

T3_noMovement_noImpulse
  Continue from T2:
    - Simulate next observation at same coords [151, 64, -300].
    - dx=dy=dz=0. 0 <= 0.01.
    - Assert no movement impulse is queued.

T4_originSpawn_noFalseEvent
  Simulate first observation at exactly [0, 64, 0] — player who spawned near origin.
    - Cache is absent. Initialize to [0, 64, 0], return without impulse.
    - Second tick at [0.5, 64, 0] — small real movement.
    - Confirm impulse is queued for the correct chunk containing (0, 64, 0).
    - Confirm the impulse magnitude equals the walk amount (0.0015), not a false large delta.

T5_playerLogout_cacheCleared
  Model that when a player disconnects, their UUID is removed from lastPlayerPos.
  After removal, the next tick for that UUID triggers the first-observation path (no false event).
  Assert the cache does not contain the UUID after a simulated logout.
```

**Verification command Kiro runs**

```bash
cd /home/lenovo/Git/new_world
./gradlew test --tests "com.utdmod.tension.PlayerMovementTrackingTest" 2>&1 | tail -15
```

Expected: BUILD SUCCESSFUL, 0 failures, 5 tests.

Kiro also reads the fix in source:

```bash
grep -n "firstObservation\|computeIfAbsent\|new double\[3\]\|new double\[\]" \
  src/main/java/com/utdmod/core/TensionServerTick.java | head -10
```

Expected: `new double[3]` is gone; `new double[]{cx, cy, cz}` (or equivalent) is present.

**Stop gate:** T4 is the critical test. If a first observation at any non-origin coordinates ever produces an impulse, the fix is incomplete.

---

### DEFECT 4 — D-002 (partial) — ExperimentLogger creates substrate state (P1)

**What is broken**

`ExperimentLogger.logPerturbationEvent` line ~507:

```java
SubstrateState substrate = tensionData.getOrCreateSubstrateState(perturbation.chunk);
```

`getOrCreate` initializes substrate state if the chunk has no entry. Telemetry must never create gameplay state. A missing chunk state means the substrate has never been perturbed there; the logger quietly initializes it, which affects pruning TTL, the global metric denominator, and spatial transport initialization.

**What to implement**

Replace `getOrCreateSubstrateState` with `getSubstrateState` (or equivalent read-only accessor). If the state is null (chunk not yet in the substrate), skip logging the snapshot for this event — log only the event record itself, not a substrate snapshot. Do not create state.

The change is confined to `ExperimentLogger.java`, one method.

**Tests to write — class `LoggerStateIsolationTest`**

Write in `src/test/java/com/utdmod/experiment/LoggerStateIsolationTest.java`.

```
T1_loggerDoesNotCreateSubstrateState
  Setup: Create a ChunkTensionData with no entries. Call the logging code path
  (or the equivalent logic) for a chunk that has never been seen.
  Assert: after the call, ChunkTensionData.getSubstrateState(pos) returns null.
  Assert: ChunkTensionData.getSubstrateStates().size() == 0.
  This test proves observing an event for a virgin chunk does not initialize it.

T2_loggerDoesNotMutateExistingState
  Setup: Create a ChunkTensionData. Manually create a SubstrateState with known A=0.042.
  Call the logging code path for that chunk.
  Assert: A is still 0.042 after logging. No state variable changed.

T3_loggerDoesNotChangeStatekeySet
  Setup: ChunkTensionData with exactly 3 initialized chunks.
  Call the logging code path for a 4th chunk that has no state.
  Assert: getSubstrateStates().size() is still 3.

T4_telemetryOnOff_identicalState
  Setup: two identical ChunkTensionData instances, state A=0.05.
  Process an identical sequence: add impulse, integrate one step.
  On one instance, also call the logging path between add and integrate.
  Assert: both instances produce identical A, M, D, B, S after integration.
  This proves telemetry has zero effect on simulation state.
```

**Verification command Kiro runs**

```bash
cd /home/lenovo/Git/new_world
./gradlew test --tests "com.utdmod.experiment.LoggerStateIsolationTest" 2>&1 | tail -15
```

Expected: BUILD SUCCESSFUL, 0 failures, 4 tests.

Kiro reads the fix:

```bash
grep -n "getOrCreate\|getSubstrateState" \
  src/main/java/com/utdmod/experiment/ExperimentLogger.java | head -10
```

Expected: `getOrCreateSubstrateState` is gone from `logPerturbationEvent`; only `getSubstrateState` (read-only) remains.

**Stop gate:** T1 is the contract test. If getSubstrateStates().size() increases after calling the logger on a virgin chunk, the fix is incomplete.

---

### DEFECT 5 — D-006 — Event record logs magnitude 0.0 and has no stable event ID (P1)

**What is broken**

`ResearchPerturbationBridge.addMiningTension` (around line 87) constructs `SubstratePerturbation` with hardcoded `0.0` as magnitude before the actual impulse is calculated. The real effective magnitude is logged in a separate `logPerturbationApplied` call. There is no shared event ID joining the two records. Historical logs show 1007/1007 events with magnitude 0.0.

`SubstratePerturbation` also has no `eventId` field — no stable ID exists to join the event record to its downstream effects.

**What to implement**

Two changes:

**5a. Add a stable event ID to SubstratePerturbation.**

Add a `public final String eventId` field. Generate it as a compact ID (e.g., `UUID.randomUUID().toString()` or a shorter base-64 version — the exact format is your choice, but it must be unique per event and stable once created). The field is final and set in the constructor.

**5b. Pass the correct magnitude at construction time for mining events.**

In `addMiningTension`, move the `SubstratePerturbation` construction to after `ChunkTensionManager.addMiningTension` is called, so the actual `impulse.effectiveMagnitude()` can be passed as the magnitude. If the record must be constructed before the impulse (e.g., for logging-before-apply order), pass the requested base magnitude from the block mapping and record the effective magnitude in `logPerturbationApplied`.

Apply the same fix to `addCombatTension`: the event record there also passes 0.0 for magnitude.

The changes are confined to `SubstratePerturbation.java` (add field) and `ResearchPerturbationBridge.java` (use correct magnitude, thread eventId to `logPerturbationApplied`).

**Tests to write — class `EventProvenanceTest`**

Write in `src/test/java/com/utdmod/research/EventProvenanceTest.java`.

```
T1_substrateperturbation_hasNonNullEventId
  Create a SubstratePerturbation with any valid arguments.
  Assert: perturbation.eventId != null and perturbation.eventId is not empty.

T2_twoEvents_differentEventIds
  Create two SubstratePerturbation instances.
  Assert: perturbation1.eventId not equal to perturbation2.eventId.

T3_eventId_isImmutable
  Create a SubstratePerturbation. Record its eventId.
  Assert: the field is final (compile-time guarantee) and the recorded value has not changed.

T4_miningEvent_magnitudeIsNonZero
  Call ChunkTensionManager's block impulse mapping for "minecraft:stone".
  Assert the returned base magnitude is 0.042 (±1e-9).
  This verifies the mapping is wired; the bridge must pass this value, not 0.0.

T5_appliedMagnitude_matchesEffective
  Simulate the mining bridge path:
    - Get base magnitude from ChunkTensionManager for stone (0.042).
    - Apply rate multiplier of 1.0 (no burst). Effective = 0.042.
    - Assert the value that would be logged as the applied magnitude == 0.042.
  This test documents the contract: applied must equal effective, not zero.

T6_requestedVsApplied_traceable
  Create an event record with requestedMagnitude=0.042 and effectiveMagnitude=0.042.
  Both values are present in the record (not collapsed to a single field).
  Assert both fields are accessible and correct.
  NOTE: If SubstratePerturbation only has one magnitude field after the fix, add
  a second field or use the single field to hold effective magnitude and document
  that requested == effective for non-rate-multiplied events.
```

**Verification command Kiro runs**

```bash
cd /home/lenovo/Git/new_world
./gradlew test --tests "com.utdmod.research.EventProvenanceTest" 2>&1 | tail -15
```

Expected: BUILD SUCCESSFUL, 0 failures, 6 tests.

Kiro reads the field:

```bash
grep -n "eventId\|magnitude" \
  src/main/java/com/utdmod/research/SubstratePerturbation.java | head -10
```

Expected: `eventId` field present and final; magnitude field not hardcoded to 0.0 at construction.

```bash
grep -n "0\.0)" src/main/java/com/utdmod/research/ResearchPerturbationBridge.java | head -5
```

Expected: no occurrences of literal `0.0)` as the last argument in a `SubstratePerturbation` constructor call.

**Stop gate:** T2 must pass (two distinct event IDs). T4 must return 0.042. If either fails the fix is incomplete.

---

### DEFECT 6 — D-016 — Parameter cache ignores preset changes after initialization (P1)

**What is broken**

`ParameterSet.runtime()` caches one instance on first call. `ResearchExperimentManager.applyCouplingPreset()` changes `UTDConfig.substrateGameplayTuningEnabled` but does not call `ParameterSet.resetRuntimeCache()`. If `runtime()` was called before `applyCouplingPreset`, the cached instance will not reflect the new tuning state.

Reproduction: call `ParameterSet.runtime()`, then call `applyCouplingPreset("TUNED")`, then call `ParameterSet.runtime()` again. The second call returns the old LAB instance with LAB parameters, even though tuning is now enabled.

**What to implement**

In `ResearchExperimentManager.applyCouplingPreset`, after changing `UTDConfig.substrateGameplayTuningEnabled`, add a call to `ParameterSet.resetRuntimeCache()`. One line.

The change is confined to `ResearchExperimentManager.java`.

**Tests to write — class `ParameterCacheOrderingTest`**

Write in `src/test/java/com/utdmod/tension/ParameterCacheOrderingTest.java`.

```
T1_presetBeforeRuntime_tuned
  Call applyCouplingPreset("TUNED") before any runtime() call.
  resetRuntimeCache() first to ensure clean state.
  Assert ParameterSet.runtime().v2ClampMax == 1.5 (UTDConfig default for tuned).

T2_presetAfterRuntime_tuned
  Call ParameterSet.runtime() first (warms cache in LAB mode).
  Then call applyCouplingPreset("TUNED").
  Call ParameterSet.runtime() again.
  Assert ParameterSet.runtime().v2ClampMax == 1.5.
  THIS IS THE BUG CASE. Before the fix, this returns 4.0. After the fix, 1.5.

T3_presetAfterRuntime_lab
  Call ParameterSet.runtime() in TUNED mode first.
  Then call applyCouplingPreset("LAB").
  Assert ParameterSet.runtime().v2ClampMax == 4.0.

T4_labThenTuned_thenLab_consistent
  applyCouplingPreset("LAB") → runtime().v2ClampMax == 4.0
  applyCouplingPreset("TUNED") → runtime().v2ClampMax == 1.5
  applyCouplingPreset("LAB") → runtime().v2ClampMax == 4.0
  All three assertions must pass in sequence without manual resetRuntimeCache between them.

T5_unknownPreset_defaultsToLab
  applyCouplingPreset("UNKNOWN_VALUE").
  Assert runtime().v2ClampMax == 4.0 (default is LAB behavior per source switch statement).
```

Each test must have `@BeforeEach` that calls `ParameterSet.resetRuntimeCache()` and sets `UTDConfig.substrateGameplayTuningEnabled = false` and `UTDConfig.substrateClampMax = 1.5`, and `@AfterEach` that restores them and resets the cache.

**Verification command Kiro runs**

```bash
cd /home/lenovo/Git/new_world
./gradlew test --tests "com.utdmod.tension.ParameterCacheOrderingTest" 2>&1 | tail -15
```

Expected: BUILD SUCCESSFUL, 0 failures, 5 tests.

T2 is the regression test. Kiro reads the fix:

```bash
grep -n "resetRuntimeCache" \
  src/main/java/com/utdmod/research/experiment/ResearchExperimentManager.java
```

Expected: at least one occurrence inside `applyCouplingPreset`.

**Stop gate:** T2 must have been failing before the fix. Record the before-fix result explicitly in your report.

---

### DEFECT 7 — D-008 / D-010 / D-012 — Modal system: disabled by default, modifier not removed, inputAccum not persisted (P1)

This defect has three parts. Fix them in order within this defect. Do not start Part B until Part A's test passes.

**Part A — modalEnabled must be configurable and log its effective value**

What is broken: `UTDConfig.modalEnabled = false` is the default. No `utd-mod-config.properties` key controls it. No startup log message reports its effective value. Users and tests cannot enable it without editing Java source.

What to implement:
- Add `modal_enabled` to `src/main/resources/utd-mod-config.properties` with default `false`.
- In the config loading code (wherever `UTDConfig` fields are populated from the properties file), read `modal_enabled` and assign it to `UTDConfig.modalEnabled`.
- On server startup (in the mod initializer or `TensionServerTick` first-tick block), log: `[UTD] modalEnabled = <value>`.

Tests — add to existing class or new `ModalConfigTest`:

```
MA1_defaultModalEnabledIsFalse
  Read UTDConfig.modalEnabled without loading any properties.
  Assert == false.

MA2_modalEnabledFalse_interpretationSkipped
  With UTDConfig.modalEnabled = false: simulate an integration step on a ChunkTensionData.
  Assert: ModalState for that chunk has intensity 0.0 for both aspects
  (no modal input was processed).

MA3_modalEnabledTrue_integrationRuns
  With UTDConfig.modalEnabled = true: add a modal contribution and call integrateStep.
  Assert: intensity > 0.0.
  This confirms the toggle works.
```

**Part B — mob modifier must be removed when combative intensity drops (D-012)**

What is broken: `MobBehaviorActuator.applyModalCombatBoost` adds a modifier only if `getModifier(UTD_MODAL_SPEED) == null`. It never removes the modifier when combative intensity later drops below 0.4. The mob retains a permanent speed boost.

What to implement: When `combativeIntensity <= 0.4`, if the modifier `UTD_MODAL_SPEED` is present, remove it. When `combativeIntensity > 0.4`, if the modifier is absent, add it. If present, remove and re-add with the new magnitude.

The change is confined to `MobBehaviorActuator.applyModalCombatBoost`.

Tests — class `MobModalModifierTest`:

```
MB1_intensityAboveThreshold_modifierAdded
  Call applyModalCombatBoost with combativeIntensity = 0.8.
  Assert modifier UTD_MODAL_SPEED is present on a mock/stub MobEntity.
  Use the simplest possible test double that implements getAttributeInstance.

MB2_intensityBelowThreshold_modifierAbsent
  Call applyModalCombatBoost with combativeIntensity = 0.2.
  Assert modifier UTD_MODAL_SPEED is NOT present.

MB3_intensityDrops_modifierRemoved
  Apply boost at intensity 0.8. Assert modifier present.
  Call applyModalCombatBoost again with intensity 0.2.
  Assert modifier UTD_MODAL_SPEED is removed.

MB4_intensityChanges_magnitudeUpdated
  Apply boost at intensity 0.7 (scale = 0.5, speedBoost = 0.06).
  Apply boost again at intensity 1.0 (scale = 1.0, speedBoost = 0.12).
  Assert modifier magnitude == 0.12 (updated, not stacked).
```

Note: `MobEntity` requires Minecraft runtime. If a full mock is not feasible without the Fabric test environment, document this as BLOCKED and implement the logic so it is testable when the runtime is available. The logic change itself (remove before re-add, remove on sub-threshold) must still be implemented even if a full test requires integration setup.

**Part C — inputAccum must be serialized with a flush-or-persist policy (D-025/D-026)**

What is broken: `ModalState.inputAccum` is not written to NBT. A save between a modal event and the next integration step silently drops the queued modal contribution.

What to implement: Choose one policy and document it in a comment:
- **Option 1 (flush):** Before calling `writeNbt`, call `integrateStep` on all modal states to consume pending input, then serialize. The chunk's general pending impulse must be handled by the same barrier or a separate one.
- **Option 2 (persist):** Serialize `inputAccum` values to NBT under a new key `"modalInputAccum"` and restore them on load. Add version handling: if key is absent, default to zero.

The simplest choice is Option 2 (persist). Implement it.

Tests — add to existing `ModalPersistenceTest`:

```
MC1_inputAccumSurvivesRoundTrip
  Setup: ModalState with inputAccum for EXTRACTIVE = 0.08 (added but not yet integrated).
  Serialize to NbtCompound and deserialize back.
  Assert: the restored ModalState has inputAccum for EXTRACTIVE == 0.08 (not lost).

MC2_integratedStatePreserved
  Integrate first (inputAccum consumed, intensity > 0). Serialize. Deserialize.
  Assert: intensity restored correctly. inputAccum == 0.0 after integration.

MC3_missingAccumKey_defaultsToZero
  Deserialize an old NbtCompound that has no "modalInputAccum" key.
  Assert: no exception. inputAccum defaults to 0.0 for all aspects.
```

**Verification commands Kiro runs**

```bash
cd /home/lenovo/Git/new_world
./gradlew test --tests "com.utdmod.tension.ModalConfigTest" 2>&1 | tail -10
./gradlew test --tests "com.utdmod.tension.MobModalModifierTest" 2>&1 | tail -10
./gradlew test --tests "com.utdmod.tension.ModalPersistenceTest" 2>&1 | tail -10
```

Expected: all BUILD SUCCESSFUL, 0 failures across the three runs.

Kiro checks the config file:

```bash
grep "modal" src/main/resources/utd-mod-config.properties
```

Expected: `modal_enabled=false` present.

Kiro checks the modifier lifecycle:

```bash
grep -n "UTD_MODAL_SPEED\|removeModifier\|getModifier" \
  src/main/java/com/utdmod/field/MobBehaviorActuator.java | head -15
```

Expected: `removeModifier` or `removeAttributeModifier` is present (not just `addTemporaryModifier`).

**Stop gate:** Part A must pass before Part B. Part B must pass before Part C. If MB3 (intensity drops, modifier removed) fails, the fix is incomplete.

---

## 2. Final integration check — run everything

After all seven defects are complete, run the full suite:

```bash
cd /home/lenovo/Git/new_world
./gradlew test 2>&1 | tail -10
```

Record the total test count, failures, and errors. The count will be higher than 226 (you added new tests). Failures must be 0.

---

## 3. What Kiro checks independently

For each defect, Kiro runs only the verification commands listed in that defect's section. Kiro does not read your implementation first — Kiro reads the test output and source-level evidence commands to confirm the fix is real.

Kiro's checklist per defect:

| Defect | Command Kiro runs | Pass condition |
|---|---|---|
| D-001 Transport | `./gradlew test --tests "...TransportStabilityTest"` + Python eigenvalue script | 8 tests pass; eigenvalue negative |
| D-004 Movement bypass | `./gradlew test --tests "...MovementSuppressionTest"` + grep for fallback block | 4 tests pass; fallback gone |
| D-005 First login | `./gradlew test --tests "...PlayerMovementTrackingTest"` + grep for `new double[3]` | 5 tests pass; old init gone |
| D-002 Logger state | `./gradlew test --tests "...LoggerStateIsolationTest"` + grep for `getOrCreate` | 4 tests pass; getOrCreate gone from logger |
| D-006 Event ID/mag | `./gradlew test --tests "...EventProvenanceTest"` + grep for `0.0)` in bridge | 6 tests pass; no hardcoded 0.0 magnitude |
| D-016 Param cache | `./gradlew test --tests "...ParameterCacheOrderingTest"` + grep for resetRuntimeCache | 5 tests pass; reset in applyCouplingPreset |
| D-007/8 Modal | Three modal test runs + grep for modal_enabled + grep for removeModifier | All pass; config key present; remove lifecycle present |

---

## 4. Report format at each defect boundary

After completing each defect, provide exactly these fields before starting the next:

```
DEFECT: D-xxx
STATUS: COMPLETE / BLOCKED
Files changed: [exact list, one per line]
Test class added: [class name]
Test run output: [exact last 5 lines of ./gradlew test --tests "..." output]
Full suite after this defect: [total tests] tests, [n] failures, [n] errors
Kiro verification command: [paste the command from this document]
Known limitations: [any invariant not covered]
```

Do not use "works correctly" or "verified" without the test output. The output is the evidence.

---

## 5. Cross-mod substrate (future, not this contract)

Cross-mod interoperability is not part of this contract. It requires: two independent providers registered and tested together with distinct aspect signatures, separate source IDs, and a shared substrate. No work on this topic begins until all seven defects above are COMPLETE and the full suite is green.

The design work required before implementation:
- Define the provider registration API (`registerAspect(namespace, decayRate)`)
- Define how unknown aspect IDs fail safely
- Define what "same substrate, different provenance" means in the NBT schema
- Write the acceptance tests first, then implement

That design review happens between Kiro and the project owner, not inside this execution contract.
