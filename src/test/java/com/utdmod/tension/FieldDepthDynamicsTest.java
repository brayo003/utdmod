package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Focused production-path tests for field-depth dynamics.
 * Tests call FieldDerivative.computeUnified() and production integration where appropriate.
 */
public class FieldDepthDynamicsTest {

    // -----------------------------------------------------------------------
    // Capacity saturation
    // -----------------------------------------------------------------------

    @Test
    void depthGrowthVanishesAtCapacity() {
        // With zero spatial stencil and D = dynamicDmax, verify that growth-gated
        // positive terms vanish and the remaining depth derivative is negative.
        
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil(); // All zeros
        
        // Set up state where D equals dynamicDmax
        double A = 0.5;
        double M = 0.5;
        double B = 0.0;
        double memoryGate = M / (1.0 + M);
        double dynamicDmax = params.depthMaximum + params.depthCapacityFromMemory * memoryGate;
        double D = dynamicDmax; // D at capacity
        
        FieldDerivative deriv = FieldDerivative.computeUnified(A, M, D, B, stencil, 0.0, 0.0, params);
        
        // growthFactor should be zero when D = dynamicDmax
        // This should cause depthGrowth to vanish (activityGate * growthFactor)
        // The remaining terms (couplingD, depthDecay, depthDiffusion) should produce a negative dD
        assertTrue(deriv.dDepth < 0.0,
            "Depth derivative should be negative when D equals dynamicDmax (capacity saturation)");
    }

    // -----------------------------------------------------------------------
    // Above-capacity decay
    // -----------------------------------------------------------------------

    @Test
    void depthDecaysWhenAboveMaximum() {
        // With A=0, M=0, B=0, zero stencil, and D > depthMaximum, verify dD < 0.
        // This tests the case where memory is zero, so dynamicDmax = depthMaximum.
        
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil(); // All zeros
        
        double A = 0.0;
        double M = 0.0;
        double B = 0.0;
        double D = params.depthMaximum + 0.5; // D above depthMaximum
        
        FieldDerivative deriv = FieldDerivative.computeUnified(A, M, D, B, stencil, 0.0, 0.0, params);
        
        // With A=0, M=0, B=0:
        // - activityGate = 0
        // - memoryGate = 0
        // - dynamicDmax = depthMaximum
        // - growthFactor = 1 - D / depthMaximum < 0 (since D > depthMaximum)
        // But growthFactor is clamped to max(0, ...)
        // - depthGrowth = 0 (activityGate = 0)
        // - couplingD = -0.008 * D (negative, from direct -0.008*D term)
        // - depthDecay = v3FieldDepthDecay * D (positive, subtracted in equation)
        // The -0.008*D term should dominate, making dD negative
        assertTrue(deriv.dDepth < 0.0,
            "Depth derivative should be negative when D > depthMaximum with A=M=B=0");
    }

    // -----------------------------------------------------------------------
    // Memory-dependent capacity effect
    // -----------------------------------------------------------------------

    @Test
    void memoryCapacityIncreasesDynamicDmax() {
        // Hold A, M, D, B, stencil, and every other parameter constant.
        // Compare otherwise identical parameter sets that differ only in depthCapacityFromMemory.
        // Choose D such that the changed capacity affects growthFactor; assert the expected difference in dD.
        
        double A = 0.5;
        double M = 0.5;
        double D = 1.5; // D such that growthFactor is sensitive to capacity changes
        double B = 0.0;
        SpatialStencil stencil = new SpatialStencil();
        double external = 0.0;
        double transport = 0.0;
        
        // Parameter set with lower memory capacity
        ParameterSet paramsLow = new ParameterSet();
        paramsLow.depthCapacityFromMemory = 0.5;
        
        // Parameter set with higher memory capacity
        ParameterSet paramsHigh = new ParameterSet();
        paramsHigh.depthCapacityFromMemory = 2.0;
        
        FieldDerivative derivLow = FieldDerivative.computeUnified(A, M, D, B, stencil, external, transport, paramsLow);
        FieldDerivative derivHigh = FieldDerivative.computeUnified(A, M, D, B, stencil, external, transport, paramsHigh);
        
        // Higher capacity should increase dynamicDmax, which should increase growthFactor
        // This should increase depthGrowth, making dD larger (less negative or more positive)
        assertTrue(derivHigh.dDepth > derivLow.dDepth,
            "Higher depthCapacityFromMemory should increase dD via larger growthFactor");
    }

    // -----------------------------------------------------------------------
    // Clamp/integration behavior
    // -----------------------------------------------------------------------

    @Test
    void depthRemainsWithinClampBoundsAfterIntegration() {
        // Exercise the production integration path and confirm that depth remains within [0, v2ClampMax].
        // This is already covered by FieldDerivativeParityTest.eulerIntegrationClampsToParameterMax,
        // but we verify it specifically for depth here.
        
        ParameterSet params = new ParameterSet();
        SubstrateState state = new SubstrateState(0.5, 0.5, 3.0, 0.2);
        SpatialStencil stencil = new SpatialStencil();
        
        state.applyUnifiedFieldStep(1.0, 0.5, stencil, params);
        
        assertTrue(state.getFieldDepth() >= 0.0,
            "Depth should not go below zero after integration");
        assertTrue(state.getFieldDepth() <= params.v2ClampMax,
            "Depth should not exceed clampMax after integration");
    }

    @Test
    void depthCannotGoBelowZeroFromHighNegativeDerivative() {
        // Test that depth cannot go below zero even with a very negative derivative.
        
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        
        // Start with low depth
        SubstrateState state = new SubstrateState(0.0, 0.0, 0.1, 0.0);
        
        // Apply large negative external input (not realistic, but tests the clamp)
        state.applyUnifiedFieldStep(-10.0, 0.0, stencil, params);
        
        assertEquals(0.0, state.getFieldDepth(), 1e-9,
            "Depth should be clamped to zero even with very negative derivative");
    }

    // -----------------------------------------------------------------------
    // Field-contract Depth ledger (Stage B2)
    // -----------------------------------------------------------------------

    @Test
    void filteredActivationBuildsDepthWithoutMemory() {
        // Sparse/corridor activity: hold A above threshold but block Memory qualification.
        ParameterSet params = new ParameterSet();
        params.memoryQualificationSeconds = 1e9; // never qualify M
        params.activationExposureTauSeconds = 2.0;
        params.depthLedgerActivationGain = 0.002;
        params.depthLedgerOrganizationGain = 0.0; // isolate filtered-A term
        params.depthLedgerMemoryGain = 0.0;
        params.depthLedgerFlowGain = 0.0;
        params.depthLedgerBaselineGain = 0.0;
        SpatialStencil stencil = new SpatialStencil();

        SubstrateState state = new SubstrateState(0.4, 0.0, 0.0, 0.0);
        double d0 = state.getFieldDepth();
        for (int i = 0; i < 200; i++) { // 50s game time
            state.restoreFromPersistence(0.4, state.getMemory(), 0.0, state.getFieldDepth(), 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, state.getStructuralResistance(),
                state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }

        assertTrue(state.getMemory() < 1e-6, "Memory must remain zero when qualification is blocked");
        assertTrue(state.getActivationExposure() > 0.1, "Activation exposure must accumulate");
        assertTrue(state.getFieldDepth() - d0 > 0.01,
            "Filtered Activation alone must build Depth without Memory: ΔD="
                + (state.getFieldDepth() - d0));
    }

    @Test
    void absoluteFlowBuildsDepthWhenNetTransportIsZero() {
        ParameterSet params = new ParameterSet();
        params.flowExposureTauSeconds = 1.0;
        params.depthLedgerFlowGain = 0.005;
        params.depthLedgerActivationGain = 0.0;
        params.depthLedgerOrganizationGain = 0.0;
        params.depthLedgerMemoryGain = 0.0;
        params.depthLedgerBaselineGain = 0.0;
        SpatialStencil stencil = new SpatialStencil();

        SubstrateState state = new SubstrateState(0.0, 0.0, 0.0, 0.0);
        double d0 = state.getFieldDepth();
        // Incoming net transport = 0, but absolute throughput is nonzero (corridor traffic).
        for (int i = 0; i < 120; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, 0.05, stencil, params);
        }

        assertTrue(state.getFlowExposure() > 0.02, "Flow exposure must accumulate from abs throughput");
        assertTrue(state.getFieldDepth() - d0 > 0.005,
            "Absolute flow history must build Depth even when net transport is zero: ΔD="
                + (state.getFieldDepth() - d0));
    }

    @Test
    void capacityDoesNotEraseExistingDepthWhenMemoryDrops() {
        // D above the virgin capacity must not be force-clamped down when M collapses.
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        double storedD = params.depthMaximum + 0.4; // above Dmax(M=0)
        SubstrateState state = new SubstrateState(0.0, 0.0, 0.0, storedD);

        // One idle step: growthFactor=0, decay is slow — D must remain near stored value.
        state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);

        assertTrue(state.getFieldDepth() > params.depthMaximum,
            "Capacity must attenuate growth only; stored Depth above Dmax(M) must not be erased");
        assertTrue(state.getFieldDepth() > storedD - 0.05,
            "One idle step must not collapse above-capacity Depth: D=" + state.getFieldDepth());
    }

    @Test
    void ledgerActivationExposureRaisesDepthDerivative() {
        ParameterSet params = new ParameterSet();
        params.depthLedgerOrganizationGain = 0.0;
        params.depthLedgerMemoryGain = 0.0;
        params.depthLedgerFlowGain = 0.0;
        params.depthLedgerBaselineGain = 0.0;
        params.depthLedgerActivationGain = 0.001;
        SpatialStencil stencil = new SpatialStencil();

        FieldStepContext cold = FieldStepContext.fullyQualified().withExposures(0.0, 0.0);
        FieldStepContext warm = FieldStepContext.fullyQualified().withExposures(0.5, 0.0);

        FieldDerivative dCold = FieldDerivative.computeUnified(
            0.3, 0.0, 0.1, 0.0, 0.5, stencil, 0.0, 0.0, params, cold);
        FieldDerivative dWarm = FieldDerivative.computeUnified(
            0.3, 0.0, 0.1, 0.0, 0.5, stencil, 0.0, 0.0, params, warm);

        assertTrue(dWarm.dDepth > dCold.dDepth,
            "Higher activationExposure must increase dD via the Depth ledger");
    }
}
