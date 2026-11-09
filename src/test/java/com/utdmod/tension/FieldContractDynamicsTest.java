package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Gate 1/2 acceptance tests for field-contract Memory qualification and S semantics.
 * Exercises the production {@link SubstrateState#applyUnifiedFieldStep} path.
 */
public class FieldContractDynamicsTest {

    @Test
    void singleBriefActivationDoesNotFormMemory() {
        ParameterSet params = new ParameterSet();
        params.memoryQualificationSeconds = 10.0;
        params.memoryFormationRampSeconds = 5.0;
        SpatialStencil stencil = new SpatialStencil();

        SubstrateState state = new SubstrateState(0.5, 0.0, 0.0, 0.0);
        // Hold A high for less than qualification window (~2s < 10s).
        for (int i = 0; i < 8; i++) { // 8 * 0.25s = 2s
            // Re-seed activation each step so dissipation does not erase the test drive.
            state.restoreFromPersistence(0.5, state.getMemory(), 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, state.getStructuralResistance(),
                state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }

        assertTrue(state.getMemory() < 1e-4,
            "Brief above-threshold A must not form Memory before qualification: M=" + state.getMemory());
        assertTrue(state.getMemoryTimerSeconds() < params.memoryQualificationSeconds);
    }

    @Test
    void sustainedActivationFormsMemoryAfterQualification() {
        ParameterSet params = new ParameterSet();
        params.memoryQualificationSeconds = 2.0; // shorten for unit test
        params.memoryFormationRampSeconds = 1.0;
        SpatialStencil stencil = new SpatialStencil();

        SubstrateState state = new SubstrateState(0.5, 0.0, 0.0, 0.0);
        for (int i = 0; i < 40; i++) { // 10s of game time
            state.restoreFromPersistence(0.5, state.getMemory(), 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, state.getStructuralResistance(),
                state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }

        assertTrue(state.getMemory() > 0.01,
            "Sustained qualified Activation must form Memory: M=" + state.getMemory());
    }

    @Test
    void interruptedActivationResetsMemoryTimer() {
        ParameterSet params = new ParameterSet();
        params.memoryQualificationSeconds = 5.0;
        params.memoryFormationRampSeconds = 1.0;
        SpatialStencil stencil = new SpatialStencil();

        SubstrateState state = new SubstrateState(0.5, 0.0, 0.0, 0.0);
        for (int i = 0; i < 12; i++) { // 3s
            state.restoreFromPersistence(0.5, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5,
                state.getMemoryTimerSeconds(), 0.0, 0.0,
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }
        double timerBeforeGap = state.getMemoryTimerSeconds();
        assertTrue(timerBeforeGap > 2.0);

        // Gap: A below threshold.
        state.restoreFromPersistence(0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5,
            state.getMemoryTimerSeconds(), 0.0, 0.0,
            state.getActivationExposure(), state.getFlowExposure());
        state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);

        assertEquals(0.0, state.getMemoryTimerSeconds(), 1e-9,
            "Dropping below Memory threshold must reset the qualification timer");
    }

    @Test
    void memoryFormationGateZeroBlocksFormationInDerivative() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        FieldStepContext blocked = FieldStepContext.unqualified();
        FieldDerivative d = FieldDerivative.computeUnified(
            0.5, 0.0, 0.0, 0.0, 0.5, stencil, 0.0, 0.0, params, blocked);
        assertEquals(0.0, d.dMemory, 1e-12,
            "With memoryFormationGate=0, dM formation term must be zero (decay may still apply at M=0)");
    }

    @Test
    void singleEventDepthIncrementIsNegligible() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        double d0 = state.getFieldDepth();
        state.applyUnifiedFieldStep(0.042, 0.0, stencil, params);
        for (int i = 0; i < 40; i++) { // ~10s settle
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }
        assertTrue(state.getFieldDepth() - d0 < 0.01,
            "Single mining-scale impulse must not meaningfully scar Depth: ΔD="
                + (state.getFieldDepth() - d0));
    }

    @Test
    void allStatesRemainFiniteAndBounded() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        for (int i = 0; i < 5000; i++) {
            double impulse = (i % 17 == 0) ? 0.2 : ((i % 5 == 0) ? 0.02 : 0.0);
            state.applyUnifiedFieldStep(impulse, 0.01, stencil, params);
            assertTrue(Double.isFinite(state.getActivation()));
            assertTrue(Double.isFinite(state.getMemory()));
            assertTrue(Double.isFinite(state.getFieldDepth()));
            assertTrue(Double.isFinite(state.getBaseline()));
            assertTrue(Double.isFinite(state.getStructuralResistance()));
            assertTrue(state.getStructuralResistance() >= 0.0 && state.getStructuralResistance() <= 1.0);
            assertTrue(state.getActivation() >= 0.0 && state.getActivation() <= params.v2ClampMax);
            assertTrue(state.getMemory() >= 0.0 && state.getMemory() <= params.v2ClampMax);
            assertTrue(state.getFieldDepth() >= 0.0 && state.getFieldDepth() <= params.v2ClampMax);
        }
    }
}
