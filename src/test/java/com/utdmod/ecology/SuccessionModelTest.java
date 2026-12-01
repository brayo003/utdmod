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
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 2.0, 0.0, 1); // moderate disturbance: EARLY_DISTURBANCE
        assertTrue(state.stage().isDegradation());
        assertTrue(state.degradationProgress() > 0.0);

        List<Stage> observed = new ArrayList<>();
        int step = 1;
        while (state.stage() != Stage.HEALTHY && step < 1000) {
            SuccessionModel.update(state, 0.0, 1.0, ++step);
            if (observed.isEmpty() || observed.get(observed.size() - 1) != state.stage()) {
                observed.add(state.stage());
            }
            assertTrue(state.stage().isRecovery() || state.stage() == Stage.HEALTHY,
                "sustained support on a degraded unit must yield a recovery stage");
        }
        assertEquals(Stage.HEALTHY, state.stage());
        assertEquals(Stage.EARLY_RECOVERY, observed.get(0));
        assertTrue(observed.size() >= 2, "recovery must be staged, not a single switch");
        assertEquals(0.0, state.recoveryProgress(), 1e-12);
        assertEquals(0.0, state.degradationProgress(), 1e-12);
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
        SuccessionModel.update(state, 1.0, 0.0, 1); // degrade
        SuccessionModel.update(state, 0.0, 1.0, 2); // begin recovery
        assertTrue(state.isRecovering());
        assertTrue(state.recoveryProgress() > 0.0);

        SuccessionModel.update(state, 1.0, 0.0, 3); // renew disturbance
        assertEquals(0.0, state.recoveryProgress(), 1e-12,
            "renewed disturbance must discard accumulated recovery progress");
        assertTrue(state.isDegrading());
    }

    @Test
    void recoveryResumesAfterInterruption() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 1.0, 0.0, 1);
        SuccessionModel.update(state, 0.0, 1.0, 2);
        double before = state.recoveryProgress();
        SuccessionModel.update(state, 1.0, 0.0, 3); // interrupt
        assertEquals(0.0, state.recoveryProgress(), 1e-12);

        SuccessionModel.update(state, 0.0, 1.0, 4); // resume
        assertTrue(state.isRecovering());
        assertTrue(state.recoveryProgress() > 0.0);
        assertTrue(state.recoveryProgress() < before,
            "recovery resumes from zero, not from the pre-interruption progress");
    }

    // ---------------------------------------------------------------------------------------------
    // FRACTURED recovery semantics
    // ---------------------------------------------------------------------------------------------

    @Test
    void fracturedRecoversThroughAllStagesToHealthyUnderSustainedSupport() {
        SuccessionState state = new SuccessionState();
        int step = 0;
        while (state.stage() != Stage.FRACTURED && step < 1000) {
            SuccessionModel.update(state, 2.0, 0.0, ++step);
        }
        assertEquals(Stage.FRACTURED, state.stage());
        assertEquals(0.0, state.regenerationPotential(), 1e-12,
            "sustained severe disturbance exhausts the regeneration capacity");

        List<Stage> observed = new ArrayList<>();
        while (state.stage() != Stage.HEALTHY && step < 5000) {
            SuccessionModel.update(state, 0.0, 1.0, ++step);
            if (observed.isEmpty() || observed.get(observed.size() - 1) != state.stage()) {
                observed.add(state.stage());
            }
        }
        assertEquals(Stage.HEALTHY, state.stage(),
            "FRACTURED must be recoverable under sustained support, not a permanent absorbing state");
        assertEquals(
            List.of(Stage.EARLY_RECOVERY, Stage.DEVELOPING_RECOVERY,
                Stage.ESTABLISHED_RECOVERY, Stage.MATURE_RECOVERY, Stage.HEALTHY),
            observed,
            "recovery must pass through every intermediate recovery stage in order");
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
