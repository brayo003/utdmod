package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Structural resistance S — field-contract semantics (neutral 0.5).
 */
public class StructuralResistanceTest {

    @Test
    void sInitializesToNeutral() {
        SubstrateState state = new SubstrateState();
        assertEquals(0.5, state.getStructuralResistance(), 1e-9,
            "New SubstrateState should have S=neutral (0.5)");
    }

    @Test
    void sRemainsInRange() {
        SubstrateState state = new SubstrateState(0.3, 0.5, 0.0, 0.5);
        ParameterSet params = ParameterSet.runtime();
        SpatialStencil stencil = new SpatialStencil();

        for (int i = 0; i < 10000; i++) {
            state.applyUnifiedFieldStep(0.01, 0.0, stencil, params);
            double s = state.getStructuralResistance();
            assertTrue(s >= 0.0 && s <= 1.0,
                "S should remain in [0,1] after many steps (S=" + s + " at step " + i + ")");
        }
    }

    @Test
    void mAndDAloneDoNotRaiseSAboveNeutral() {
        // Contract: M/D without current A must not form elevated S.
        SubstrateState state = new SubstrateState(0.0, 0.5, 0.0, 0.5);
        state.restoreFromPersistence(0.0, 0.5, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.30);
        ParameterSet params = ParameterSet.runtime();
        SpatialStencil stencil = new SpatialStencil();

        for (int i = 0; i < 5000; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }

        double finalS = state.getStructuralResistance();
        assertTrue(finalS < 0.5,
            "Without A, S may recenter toward 0.5 but must not exceed neutral: final=" + finalS);
        assertTrue(finalS > 0.30,
            "Damaged S should passively recover toward neutral: final=" + finalS);
    }

    @Test
    void sDoesNotBuildWithoutDepthAndMemory() {
        SubstrateState state = new SubstrateState(0.0, 0.0, 0.0, 0.0);
        ParameterSet params = ParameterSet.runtime();
        SpatialStencil stencil = new SpatialStencil();

        for (int i = 0; i < 1000; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }

        assertEquals(0.5, state.getStructuralResistance(), 1e-4,
            "Idle zero-history chunk should remain at neutral S");
    }

    @Test
    void resistanceAttenuatesInput() {
        ParameterSet params = ParameterSet.runtime();
        SpatialStencil stencil = new SpatialStencil();
        double externalInput = 0.1;

        FieldDerivative derivS0 = FieldDerivative.computeUnified(
            0.0, 0.5, 0.5, 0.0, 0.0, stencil, externalInput, 0.0, params);
        FieldDerivative derivS09 = FieldDerivative.computeUnified(
            0.0, 0.5, 0.5, 0.0, 0.9, stencil, externalInput, 0.0, params);

        assertTrue(derivS0.dActivation > derivS09.dActivation,
            "S=0 should produce higher dA than S=0.9 (S=0: " + derivS0.dActivation
                + ", S=0.9: " + derivS09.dActivation + ")");
    }

    @Test
    void transportNotAttenuated() {
        ParameterSet params = ParameterSet.runtime();
        SpatialStencil stencil = new SpatialStencil();
        double transport = 0.1;

        FieldDerivative derivS0 = FieldDerivative.computeUnified(
            0.0, 0.5, 0.5, 0.0, 0.0, stencil, 0.0, transport, params);
        FieldDerivative derivS09 = FieldDerivative.computeUnified(
            0.0, 0.5, 0.5, 0.0, 0.9, stencil, 0.0, transport, params);

        assertEquals(derivS0.dActivation, derivS09.dActivation, 1e-9,
            "Transport should not be attenuated by S");
    }

    @Test
    void sharpImpulseDamagesSMoreThanTinyPulses() {
        ParameterSet params = new ParameterSet();
        // Speed recenter off so damage is observable in short runs.
        params.sRecenterRate = 0.0;
        params.sBuildGain = 0.0;
        SpatialStencil stencil = new SpatialStencil();

        SubstrateState sharp = new SubstrateState();
        sharp.restoreFromPersistence(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);
        sharp.applyUnifiedFieldStep(0.25, 0.0, stencil, params);

        SubstrateState distributed = new SubstrateState();
        distributed.restoreFromPersistence(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);
        for (int i = 0; i < 8; i++) {
            distributed.applyUnifiedFieldStep(0.25 / 8.0, 0.0, stencil, params);
        }

        assertTrue(sharp.getStructuralResistance() < distributed.getStructuralResistance(),
            "Sharp impulse must damage S more than equal-total tiny pulses (sharp="
                + sharp.getStructuralResistance() + ", distributed="
                + distributed.getStructuralResistance() + ")");
    }

    @Test
    void smallInputBelowImpulseThresholdDoesNotSlashS() {
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(0.0, 0.5, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);
        ParameterSet params = new ParameterSet();
        params.sRecenterRate = 0.0;
        params.sBuildGain = 0.0;
        SpatialStencil stencil = new SpatialStencil();
        double initialS = state.getStructuralResistance();

        for (int i = 0; i < 20; i++) {
            state.applyUnifiedFieldStep(0.01, 0.0, stencil, params);
        }

        assertTrue(state.getStructuralResistance() >= initialS - 1e-4,
            "Sub-threshold impulses should not slash S (initial=" + initialS
                + ", final=" + state.getStructuralResistance() + ")");
    }

    @Test
    void sSerializesAndRestores() {
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(0.5, 0.5, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.75);
        assertEquals(0.75, state.getStructuralResistance(), 1e-9);
    }

    @Test
    void oldSaveWithoutSLoadsNeutral() {
        SubstrateState restored = new SubstrateState();
        restored.restoreFromPersistence(
            0.5, 0.5, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
        );
        assertEquals(0.5, restored.getStructuralResistance(), 1e-9,
            "Old save without sResistance should load as neutral S=0.5");
    }

    @Test
    void noNaNAfterManySteps() {
        ParameterSet params = ParameterSet.runtime();
        SpatialStencil stencil = new SpatialStencil();

        double[][] initialStateValues = {
            {0.0, 0.0, 0.0, 0.0},
            {0.5, 0.5, 0.0, 0.5},
            {1.0, 1.0, 0.0, 1.0},
            {0.1, 0.8, 0.0, 0.3},
            {0.9, 0.2, 0.0, 0.7}
        };

        for (double[] values : initialStateValues) {
            SubstrateState state = new SubstrateState(values[0], values[1], 0.0, values[2]);
            state.restoreFromPersistence(values[0], values[1], 0.0, values[2], values[3],
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);

            for (int i = 0; i < 20000; i++) {
                state.applyUnifiedFieldStep(0.02, 0.01, stencil, params);
                double s = state.getStructuralResistance();
                assertTrue(Double.isFinite(s), "S should be finite after many steps");
                assertTrue(s >= 0.0 && s <= 1.0, "S should remain in [0,1]");
            }
        }
    }
}
