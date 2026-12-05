package com.utdmod.ecology;

import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.utdmod.ecology.SuccessionModel.Stage;

/**
 * Deterministic progression tests for the pure succession engine.
 *
 * <p>Covers the specification's succession-progression requirements: every valid stage transition,
 * invalid transitions, progression thresholds, incremental degradation, incremental recovery,
 * recovery interruption and resumption, FRACTURED recovery semantics and ANCIENT semantics.
 *
 * <p>The engine is world-free and has no randomness, so these tests are exhaustive over the
 * transition rules rather than sampled.
 */
class SuccessionModelTest {

    // ---------------------------------------------------------------------------------------------
    // Progression thresholds
    // ---------------------------------------------------------------------------------------------

    @Test
    void degradationStageThresholdsAreExact() {
        assertEquals(Stage.HEALTHY, SuccessionModel.degradationStageFor(0.0));
        assertEquals(Stage.HEALTHY, SuccessionModel.degradationStageFor(0.99));
        assertEquals(Stage.EARLY_DISTURBANCE, SuccessionModel.degradationStageFor(1.0));
        assertEquals(Stage.EARLY_DISTURBANCE, SuccessionModel.degradationStageFor(1.99));
        assertEquals(Stage.DEGRADED, SuccessionModel.degradationStageFor(2.0));
        assertEquals(Stage.DEGRADED, SuccessionModel.degradationStageFor(2.99));
        assertEquals(Stage.SEVERELY_DEGRADED, SuccessionModel.degradationStageFor(3.0));
        assertEquals(Stage.SEVERELY_DEGRADED, SuccessionModel.degradationStageFor(3.99));
        assertEquals(Stage.FRACTURED, SuccessionModel.degradationStageFor(4.0));
        assertEquals(Stage.FRACTURED, SuccessionModel.degradationStageFor(100.0));
    }

    @Test
    void recoveryStageThresholdsAreExact() {
        assertEquals(Stage.EARLY_RECOVERY, SuccessionModel.recoveryStageFor(0.0));
        assertEquals(Stage.EARLY_RECOVERY, SuccessionModel.recoveryStageFor(0.99));
        assertEquals(Stage.DEVELOPING_RECOVERY, SuccessionModel.recoveryStageFor(1.0));
        assertEquals(Stage.ESTABLISHED_RECOVERY, SuccessionModel.recoveryStageFor(2.0));
        assertEquals(Stage.MATURE_RECOVERY, SuccessionModel.recoveryStageFor(3.0));
        assertEquals(Stage.MATURE_RECOVERY, SuccessionModel.recoveryStageFor(4.0));
    }

    @Test
    void stageIndicesAndFamiliesAreConsistent() {
        assertEquals(0, Stage.HEALTHY.index());
        assertEquals(1, Stage.EARLY_DISTURBANCE.index());
        assertEquals(2, Stage.DEGRADED.index());
        assertEquals(3, Stage.SEVERELY_DEGRADED.index());
        assertEquals(4, Stage.FRACTURED.index());
        assertEquals(1, Stage.EARLY_RECOVERY.index());
        assertEquals(4, Stage.MATURE_RECOVERY.index());
        assertTrue(Stage.ANCIENT.isMature());
        assertFalse(Stage.ANCIENT.isDegradation());
        assertFalse(Stage.ANCIENT.isRecovery());
        for (Stage s : Stage.values()) {
            if (s != Stage.ANCIENT) {
                assertTrue(s.isDegradation() ^ s.isRecovery(), s + " must be in exactly one ladder");
            }
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Every valid stage transition / invalid transitions
    // ---------------------------------------------------------------------------------------------

    @Test
    void everyValidDegradationTransitionIsReachable() {
        assertEquals(Stage.EARLY_DISTURBANCE, SuccessionModel.degradationStageFor(1.0, Stage.HEALTHY));
        assertEquals(Stage.DEGRADED, SuccessionModel.degradationStageFor(2.0, Stage.EARLY_DISTURBANCE));
        assertEquals(Stage.SEVERELY_DEGRADED, SuccessionModel.degradationStageFor(3.0, Stage.DEGRADED));
        assertEquals(Stage.FRACTURED, SuccessionModel.degradationStageFor(4.0, Stage.SEVERELY_DEGRADED));
    }

    @Test
    void everyValidRecoveryTransitionIsReachable() {
        assertEquals(Stage.EARLY_RECOVERY, SuccessionModel.recoveryStageFor(0.0));
        assertEquals(Stage.DEVELOPING_RECOVERY,
            SuccessionModel.recoveryStageFor(1.0, Stage.EARLY_RECOVERY));
        assertEquals(Stage.ESTABLISHED_RECOVERY,
            SuccessionModel.recoveryStageFor(2.0, Stage.DEVELOPING_RECOVERY));
        assertEquals(Stage.MATURE_RECOVERY,
            SuccessionModel.recoveryStageFor(3.0, Stage.ESTABLISHED_RECOVERY));
    }

    @Test
    void aLargeIncrementMaySkipInterveningStages() {
        // "The implementation must not force every region through every stage."
        assertEquals(Stage.FRACTURED, SuccessionModel.degradationStageFor(4.0, Stage.HEALTHY));
        assertEquals(Stage.SEVERELY_DEGRADED,
            SuccessionModel.degradationStageFor(3.2, Stage.EARLY_DISTURBANCE));
    }

    @Test
    void familiesNeverCrossThroughHysteresis() {
        // A previous stage from the other family must never be carried over as a hysteresis hold.
        assertEquals(Stage.HEALTHY, SuccessionModel.degradationStageFor(0.4, Stage.EARLY_RECOVERY));
        assertEquals(Stage.EARLY_RECOVERY,
            SuccessionModel.recoveryStageFor(0.1, Stage.EARLY_DISTURBANCE));
        assertEquals(Stage.MATURE_RECOVERY,
            SuccessionModel.recoveryStageFor(3.5, Stage.FRACTURED));
    }

    @Test
    void downgradeHysteresisHoldsAtTheFloorAndReleasesBelowIt() {
        // Severity falls but stays within one hysteresis band of the current stage's floor: hold.
        assertEquals(Stage.EARLY_DISTURBANCE,
            SuccessionModel.degradationStageFor(0.75, Stage.EARLY_DISTURBANCE));
        assertEquals(Stage.DEGRADED,
            SuccessionModel.degradationStageFor(1.75, Stage.DEGRADED));
        // Falls more than one band below the floor: downgrade.
        assertEquals(Stage.HEALTHY,
            SuccessionModel.degradationStageFor(0.74, Stage.EARLY_DISTURBANCE));
        assertEquals(Stage.EARLY_DISTURBANCE,
            SuccessionModel.degradationStageFor(1.74, Stage.DEGRADED));
    }

    // ---------------------------------------------------------------------------------------------
    // Incremental degradation
    // ---------------------------------------------------------------------------------------------

    @Test
    void incrementalDegradationIsMonotonicAndReachesFractured() {
        SuccessionState state = new SuccessionState();
        List<Stage> observed = new ArrayList<>();
        int lastSeverity = -1;
        int step = 0;
        while (state.stage() != Stage.FRACTURED && step < 1000) {
            SuccessionModel.update(state, 1.0, 0.0, ++step);
            assertTrue(state.stage().isDegradation(),
                "zero recovery support must never yield a recovery stage");
            assertTrue(state.stage().index() >= lastSeverity,
                "severity must not decrease under sustained disturbance");
            if (observed.isEmpty() || observed.get(observed.size() - 1) != state.stage()) {
                observed.add(state.stage());
            }
            lastSeverity = state.stage().index();
        }
        assertEquals(Stage.FRACTURED, state.stage());
        assertEquals(SuccessionModel.MAX_PROGRESS, state.degradationProgress(), 1e-12);
        assertTrue(observed.contains(Stage.HEALTHY));
        assertTrue(observed.get(observed.size() - 1) == Stage.FRACTURED);
    }

    @Test
    void weakerDisturbanceProgressesMoreSlowlyThanStrongerDisturbance() {
        SuccessionState slow = new SuccessionState();
        SuccessionState fast = new SuccessionState();
        for (int i = 1; i <= 5; i++) {
            SuccessionModel.update(slow, 0.5, 0.0, i);
            SuccessionModel.update(fast, 2.0, 0.0, i);
        }
        assertTrue(fast.degradationProgress() > slow.degradationProgress(),
            "stronger disturbance must accumulate more degradation");
        assertTrue(fast.stage().index() >= slow.stage().index());
    }

    @Test
    void stabilityResistsDegradation() {
        SuccessionState fragile = new SuccessionState();
        fragile.setEcologicalStability(0.0);
        SuccessionState resistant = new SuccessionState();
        resistant.setEcologicalStability(1.0);
        SuccessionModel.update(fragile, 1.0, 0.0, 1);
        SuccessionModel.update(resistant, 1.0, 0.0, 1);
        assertTrue(fragile.degradationProgress() > resistant.degradationProgress(),
            "an established (stable) unit must resist degradation more than a fragile one");
    }

    // ---------------------------------------------------------------------------------------------
    // Incremental recovery
    // ---------------------------------------------------------------------------------------------

    @Test
    void incrementalRecoveryAdvancesAndCompletes() {
        // Verifies the H-gate contract (Section 4B): recovery support is necessary but not
        // sufficient. The H gate must permit recovery before it can advance.

        SuccessionState state = new SuccessionState();

        // --- Phase 1: disturbance raises H and builds degradation. ---
        // energy=2.0 at tick=1. H_prev=0, b=1-exp(-3)≈0.9502, dt=0.2 s (dtTicks=1),
        // a=exp(-0.2/90)≈0.9978, H_next≈0.9418 >> H_q=0.30.
        SuccessionModel.update(state, 2.0, 0.0, 1);
        assertTrue(state.stage().isDegradation(), "disturbance must produce a degradation stage");
        assertTrue(state.degradationProgress() > 0.0, "disturbance must accumulate degradation");
        double dAfterDisturbance = state.degradationProgress();

        // --- Phase 2: recovery support is present but H >= H_q — gate suppresses recovery. ---
        // Tick=2 (dtTicks=1 from tick=1): dt=0.2 s, H barely decays.
        // q = clamp(1 - H/0.30, 0, 1) = 0 since H >> 0.30.
        SuccessionModel.update(state, 0.0, 1.0, 2);
        assertTrue(state.stage().isDegradation(),
            "recovery must be suppressed while H >= H_q; stage stays in degradation family");
        assertEquals(0.0, state.recoveryProgress(), 1e-9,
            "recovery progress must remain zero while H gate is fully closed");
        assertEquals(dAfterDisturbance, state.degradationProgress(), 1e-9,
            "degradation must not change while recovery is suppressed and no disturbance occurs");

        // --- Phase 3: allow H to decay below H_q by advancing to a distant tick. ---
        // After tick=1, H≈0.9418. With a gap of 600 ticks, dtTicks=600,
        // dt = 0.8 * (600/4) = 120 s, a = exp(-120/90) = exp(-1.333) ≈ 0.2636.
        // H_next = 0.9418 * 0.2636 ≈ 0.2483 < H_q=0.30, so q > 0 and recovery is permitted.
        // Also need disturbance-free ticks >= recoveryLatencyTicks(dAfterDisturbance) for
        // the latency gate. lastDisturbanceTick=1; tick=601 → free ticks=600, which
        // exceeds the maximum latency RECOVERY_LATENCY_BASE_TICKS +
        // RECOVERY_LATENCY_TICKS_PER_PROGRESS * MAX_PROGRESS = 300 + 250*4 = 1300.
        // We use tick=1301 to ensure the latency gate is also satisfied.
        // Recalculate H at tick=1301: dtTicks=1301-1=1300, dt=0.8*(1300/4)=260 s,
        // a=exp(-260/90)=exp(-2.889)≈0.0556. H_next=0.9418*0.0556≈0.0524 < 0.30. ✓
        List<Stage> observed = new ArrayList<>();
        long step = 1301;
        while (state.stage() != Stage.HEALTHY && step < 20000) {
            SuccessionModel.update(state, 0.0, 1.0, step);
            if (observed.isEmpty() || observed.get(observed.size() - 1) != state.stage()) {
                observed.add(state.stage());
            }
            assertTrue(state.stage().isRecovery() || state.stage() == Stage.HEALTHY,
                "once H gate opens, sustained support on a degraded unit must yield a recovery stage");
            step += 4; // one full region step (0.8 s) per call
        }

        // --- Phase 4: recovery completion is D-authoritative. ---
        assertEquals(Stage.HEALTHY, state.stage(),
            "unit must fully recover to HEALTHY under sustained support");
        // Recovery progress is reset to zero at completion.
        assertEquals(0.0, state.recoveryProgress(), 1e-9,
            "recovery progress is reset to zero at completion");
        // Degradation is cleared at D-authoritative completion.
        assertEquals(0.0, state.degradationProgress(), 1e-9,
            "degradation is cleared only when D <= D_COMPLETE at completion");
        // Recovery passed through at least one intermediate recovery stage (staged, not instant).
        assertTrue(observed.size() >= 2,
            "recovery must be staged; it must pass through at least one recovery stage before HEALTHY");
        assertEquals(Stage.EARLY_RECOVERY, observed.get(0),
            "first recovery stage must be EARLY_RECOVERY");
    }

    @Test
    void noRecoveryWithoutDegradation() {
        SuccessionState state = new SuccessionState();
        // A pristine unit given full support must not enter the recovery ladder.
        SuccessionModel.update(state, 0.0, 1.0, 1);
        assertEquals(Stage.HEALTHY, state.stage());
        assertEquals(0.0, state.recoveryProgress(), 1e-12);
    }

    // ---------------------------------------------------------------------------------------------
    // Recovery interruption and resumption
    // ---------------------------------------------------------------------------------------------

    @Test
    void renewedDisturbanceInterruptsRecovery() {
        SuccessionState state = new SuccessionState();
        // Step 1: Degrade the unit and allow H to build up.
        // One event of energy 1.0 builds H significantly (~0.775 at dt=0.8s).
        // With H >= H_q = 0.30, the recovery gate q = clamp(1 - H/H_q, 0, 1) = 0,
        // fully suppressing recovery.
        SuccessionModel.update(state, 1.0, 0.0, 1);
        assertTrue(state.isDegrading(),
            "moderate disturbance should yield a degradation stage");
        // Recovery is suppressed while H >= H_q.

        // Step 2: Attempt recovery while H is elevated -- q = 0 suppresses it.
        SuccessionModel.update(state, 0.0, 0.0, 2);  // no support during quiet
        assertEquals(0.0, state.recoveryProgress(), 1e-12,
            "recovery suppressed while H >= H_q; progress stays at zero");
        assertTrue(state.isDegrading());

        // Step 3: Renew disturbance -- H changes according to inject-then-decay recurrence B.
        // H is re-injected with the new event energy and then decayed.
        // H remains elevated (above H_q), so recovery is still suppressed.
        SuccessionModel.update(state, 1.0, 0.0, 3);
        // Disturbance resets recoveryProgress to 0 (already 0) and re-degrades.
        assertEquals(0.0, state.recoveryProgress(), 1e-12,
            "renewed disturbance discards any recovery progress; H still elevated");
        assertTrue(state.isDegrading(),
            "unit remains in degradation family; H still >= H_q suppresses recovery");

        // Step 4: Verify that H responds to the new disturbance event per recurrence B.
        // H_prev ≈ value from tick 1→2→3 path; renewed event must inject and then decay.
        // After tick 3 disturbance, H is still >= H_q (verified above by isDegrading() with
        // recoveryProgress==0, confirming q==0 suppression path was taken).
        // Check H is in [H_q, 1]: q=0 means H >= H_q=0.30.
        assertTrue(state.history() >= SuccessionModel.H_Q,
            "after renewed disturbance, H must remain at or above the gate threshold H_q");

        // Step 5: Confirm the existing degradation is not erased.
        assertTrue(state.degradationProgress() > 0.0,
            "existing degradation must not be erased by a renewed disturbance event");

        // Step 6: Once H decays below H_q, recovery is permitted again (subsequent recovery
        // follows the approved gate and D-authoritative completion rule).
        // Use tick=1303 (gap=1300 from tick=3): dtTicks=1300, dt=260s, a=exp(-260/90)≈0.056.
        // H_prev ≈ something > H_q. H_next = H_prev * 0.056 << H_q. Recovery permitted.
        SuccessionModel.update(state, 0.0, 1.0, 1303);
        // H has decayed; q > 0; recovery is now possible.
        // The stage must have entered a recovery family if recoveryProgress advanced, OR be
        // degradation family if conditions (regen potential, etc.) prevent it this step.
        // We check: H is now below H_q.
        assertTrue(state.history() < SuccessionModel.H_Q,
            "after large time gap, H must decay below H_q, re-opening recovery gate");
    }

    @Test
    void recoveryResumesAfterInterruption() {
        // Verifies the H-gate contract (Section 4A):
        // - Renewed disturbance raises H per recurrence B.
        // - Recovery is suppressed while H >= H_q.
        // - H decays per the approved timestep equation.
        // - Recovery resumes when H falls below H_q and remaining conditions permit it.
        // - Recovery progress and degradation state remain consistent during suppression.

        SuccessionState state = new SuccessionState();

        // --- Phase 1: initial disturbance. ---
        // tick=1: energy=1.0. H_prev=0, H_next≈0.7752 >> H_q=0.30.
        SuccessionModel.update(state, 1.0, 0.0, 1);
        assertTrue(state.isDegrading(), "initial disturbance must degrade the unit");
        double dAfterInitial = state.degradationProgress();
        assertTrue(dAfterInitial > 0.0);

        // --- Phase 2: attempt recovery while H is elevated. ---
        // tick=2 (dtTicks=1 from 1): H barely decays, still >> H_q. q=0, recovery suppressed.
        SuccessionModel.update(state, 0.0, 1.0, 2);
        assertEquals(0.0, state.recoveryProgress(), 1e-12,
            "recovery suppressed while H >= H_q; progress must remain zero");
        assertTrue(state.isDegrading(),
            "stage must stay in degradation family while H gate is closed");

        // --- Phase 3: interrupt with renewed disturbance. ---
        // tick=3 (dtTicks=1 from 2): H is re-injected and decayed. H re-elevated >= H_q.
        SuccessionModel.update(state, 1.0, 0.0, 3);
        assertEquals(0.0, state.recoveryProgress(), 1e-12,
            "interrupt resets recovery progress to zero (it was already zero)");
        assertTrue(state.isDegrading(),
            "renewed disturbance keeps unit in degradation family");
        // Degradation must not be erased by the renewed disturbance.
        assertTrue(state.degradationProgress() >= dAfterInitial,
            "renewed disturbance must not erase existing degradation");

        // --- Phase 4: verify H is elevated (gate closed) immediately after interrupt. ---
        assertTrue(state.history() >= SuccessionModel.H_Q,
            "H must be at or above H_q immediately after renewed disturbance");

        // --- Phase 5: allow H to decay below H_q — recovery suppressed during this window. ---
        // tick=4 (dtTicks=1 from 3): H still >> H_q; support present but q=0.
        SuccessionModel.update(state, 0.0, 1.0, 4);
        assertEquals(0.0, state.recoveryProgress(), 1e-12,
            "recovery still suppressed one tick after interrupt; H has not yet decayed below H_q");

        // --- Phase 6: H decays below H_q — recovery resumes. ---
        // tick=1303 (gap=1300 from tick=3): dtTicks=1300, dt=0.8*(1300/4)=260 s,
        // a=exp(-260/90)=exp(-2.889)≈0.0556.
        // H_prev (after tick=4, dtTicks=1 from 3): H≈H_at_3 * exp(-0.2/90)≈same magnitude.
        // At tick=1303, dtTicks from tick=4: 1303-4=1299, dt=0.8*(1299/4)=259.8 s.
        // H_next = H_at_4 * exp(-259.8/90) ≈ H_at_4 * 0.056 << H_q. Recovery permitted.
        SuccessionModel.update(state, 0.0, 1.0, 1303);
        // H must now be below H_q.
        assertTrue(state.history() < SuccessionModel.H_Q,
            "after sufficient time, H must decay below H_q = " + SuccessionModel.H_Q);
        // With H < H_q, q > 0 and degradationProgress > 0 and support > 0:
        // recovery must have advanced.
        assertTrue(state.isRecovering(),
            "once H falls below H_q, recovery must resume; stage must enter the recovery family");
        assertTrue(state.recoveryProgress() > 0.0,
            "recovery progress must be positive after gate opens and support is applied");
    }

    // ---------------------------------------------------------------------------------------------
    // FRACTURED recovery semantics
    // ---------------------------------------------------------------------------------------------

    @Test
    void fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport() {
        // FRACTURED is not a permanent absorbing state: it must recover under sustained support.
        // Under the approved H-recurrence gate and D-authoritative completion rule:
        // 1. H must decay below H_q before the recovery ladder can advance.
        // 2. The recovery ladder may pass through degradation-family stages when R saturates and
        //    D > D_COMPLETE (D-authoritative completion, Decision 1).
        // 3. HEALTHY is reachable once D <= D_COMPLETE.
        //
        // Test approach: use a large tick gap after the disturbance phase so H has decayed below
        // H_q by the time recovery begins. Recovery then proceeds unhindered to HEALTHY.

        SuccessionState state = new SuccessionState();

        // --- Disturbance phase: reach FRACTURED using consecutive ticks. ---
        int step = 0;
        while (state.stage() != Stage.FRACTURED && step < 1000) {
            SuccessionModel.update(state, 2.0, 0.0, ++step);
        }
        assertEquals(Stage.FRACTURED, state.stage());
        assertEquals(0.0, state.regenerationPotential(), 1e-12,
            "sustained severe disturbance exhausts the regeneration capacity");

        // --- Recovery phase: start at tick=step+1300 to let H decay below H_q. ---
        // H after FRACTURED: H is elevated from sustained disturbance (~0.9418 or higher).
        // A gap of 1300 ticks: dtTicks=1300, dt=0.8*(1300/4)=260 s, a=exp(-260/90)≈0.056.
        // H_next ≈ 1.0 * 0.056 << H_q=0.30. Recovery gate opens.
        // Also, a gap of 1300 ticks satisfies the recovery latency gate:
        // max latency = RECOVERY_LATENCY_BASE_TICKS + RECOVERY_LATENCY_TICKS_PER_PROGRESS * 4
        //             = 300 + 250*4 = 1300 (exactly). We use step+1301 to exceed it.
        long recoveryStart = (long) step + 1301;
        long recoveryStep = recoveryStart;
        while (state.stage() != Stage.HEALTHY && recoveryStep < recoveryStart + 20000) {
            SuccessionModel.update(state, 0.0, 1.0, recoveryStep);
            recoveryStep += 4; // one full region step (0.8 s) per call
        }
        assertEquals(Stage.HEALTHY, state.stage(),
            "FRACTURED must be recoverable under sustained support, not a permanent absorbing state");
        assertEquals(0.0, state.recoveryProgress(), 1e-9);
        assertEquals(0.0, state.degradationProgress(), 1e-9);
    }

    // ---------------------------------------------------------------------------------------------
    // ANCIENT semantics
    // ---------------------------------------------------------------------------------------------

    @Test
    void ancientIsNeverEnteredByProgression() {
        SuccessionState state = new SuccessionState();
        for (int i = 1; i <= 2000; i++) {
            SuccessionModel.update(state, 2.0, 0.0, i);
            assertNotEquals(Stage.ANCIENT, state.stage(),
                "disturbance alone must never produce the mature ANCIENT condition");
        }
        assertEquals(Stage.FRACTURED, state.stage());
    }

    @Test
    void ancientIsStableUnderDisturbanceAndSupport() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.markMature(state);
        assertEquals(Stage.ANCIENT, state.stage());
        assertEquals(0.0, state.degradationProgress(), 1e-12);
        assertEquals(0.0, state.recoveryProgress(), 1e-12);

        double vegetation = state.vegetationCondition();
        double regeneration = state.regenerationPotential();
        double stability = state.ecologicalStability();
        for (int i = 1; i <= 500; i++) {
            SuccessionModel.update(state, 2.0, 1.0, i);
        }
        assertEquals(Stage.ANCIENT, state.stage(),
            "ANCIENT must not be degraded merely because of renewed activity");
        assertEquals(0.0, state.degradationProgress(), 1e-12);
        assertEquals(vegetation, state.vegetationCondition(), 1e-12);
        assertEquals(regeneration, state.regenerationPotential(), 1e-12);
        assertEquals(stability, state.ecologicalStability(), 1e-12);
    }

    @Test
    void markMatureClearsContradictoryProgress() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 2.0, 0.0, 1);
        assertTrue(state.degradationProgress() > 0.0);
        SuccessionModel.markMature(state);
        assertEquals(Stage.ANCIENT, state.stage());
        assertEquals(0.0, state.degradationProgress(), 1e-12);
        assertEquals(0.0, state.recoveryProgress(), 1e-12);
    }

    // ---------------------------------------------------------------------------------------------
    // Determinism and invalid input
    // ---------------------------------------------------------------------------------------------

    @Test
    void identicalInputsProduceIdenticalState() {
        SuccessionState a = new SuccessionState();
        SuccessionState b = new SuccessionState();
        for (int i = 1; i <= 50; i++) {
            SuccessionModel.update(a, 0.75, 0.0, i);
            SuccessionModel.update(b, 0.75, 0.0, i);
        }
        assertEquals(a.toString(), b.toString());
        assertEquals(a.stage(), b.stage());
    }

    @Test
    void holdWhenThereIsNeitherDisturbanceNorSupport() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 1.0, 0.0, 1); // establish some degradation
        String before = state.toString();
        SuccessionModel.update(state, 0.0, 0.0, 2); // neither
        assertEquals(before, state.toString(),
            "with no disturbance and no support, progression must neither advance nor decay");
        assertEquals(2L, state.lastSuccessionUpdate());
    }

    @Test
    void nonFiniteAndOutOfRangeInputsAreHandledSafely() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, Double.NaN, 0.0, 1);
        assertEquals(Stage.HEALTHY, state.stage(),
            "a non-finite disturbance must not degrade the unit");
        SuccessionModel.update(state, -5.0, 0.0, 2);
        assertEquals(Stage.HEALTHY, state.stage(),
            "a negative disturbance must be treated as zero");
        SuccessionModel.update(state, 0.0, Double.NaN, 3);
        assertEquals(Stage.HEALTHY, state.stage());
        // Support above 1 is clamped, not amplified.
        SuccessionModel.update(state, 1.0, 0.0, 4);
        double dpBefore = state.degradationProgress();
        SuccessionModel.update(state, 0.0, 5.0, 5);
        assertTrue(state.recoveryProgress() <= SuccessionModel.MAX_PROGRESS);
        assertTrue(state.degradationProgress() <= dpBefore);
    }

    @Test
    void updateOnNullIsANoOp() {
        SuccessionModel.update(null, 1.0, 1.0, 1); // must not throw
    }
}
