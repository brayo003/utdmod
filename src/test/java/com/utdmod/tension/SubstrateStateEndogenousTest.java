package com.utdmod.tension;

import com.utdmod.coupling.EndogenousSource;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Exact-preservation and boundedness checks at the SubstrateState integration seam. */
class SubstrateStateEndogenousTest {

    @Test
    void noneSourceIsBitIdenticalToUncoupledIntegrateCopy() {
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState base = seeded();

        SubstrateState uncoupled = base.integrateCopy(
            0.04, 0.01, 0.02, 0.3, 0.05, stencil, p);
        SubstrateState explicitNone = base.integrateCopy(
            0.04, 0.01, 0.02, 0.3, 0.05, stencil, p, EndogenousSource.NONE);

        assertEquals(uncoupled.getActivation(), explicitNone.getActivation(), 0.0);
        assertEquals(uncoupled.getMemory(), explicitNone.getMemory(), 0.0);
        assertEquals(uncoupled.getFieldDepth(), explicitNone.getFieldDepth(), 0.0);
        assertEquals(uncoupled.getBaseline(), explicitNone.getBaseline(), 0.0);
        assertEquals(uncoupled.getStructuralResistance(),
            explicitNone.getStructuralResistance(), 0.0);
        assertEquals(uncoupled.getMemoryTimerSeconds(), explicitNone.getMemoryTimerSeconds(), 0.0);
        assertEquals(uncoupled.getStabilityTimerSeconds(),
            explicitNone.getStabilityTimerSeconds(), 0.0);
        assertEquals(uncoupled.getBurstEwma(), explicitNone.getBurstEwma(), 0.0);
        assertEquals(uncoupled.getActivationExposure(), explicitNone.getActivationExposure(), 0.0);
        assertEquals(uncoupled.getFlowExposure(), explicitNone.getFlowExposure(), 0.0);
    }

    @Test
    void coupledStepStaysInsideExistingBounds() {
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState state = seeded();
        EndogenousSource full = new EndogenousSource(1.0, 1.0);
        for (int i = 0; i < 20_000; i++) {
            state = state.integrateCopy(0.0, 0.0, 0.0, 0.0, 0.0, stencil, p, full);
            assertTrue(Double.isFinite(state.getActivation()));
            assertTrue(Double.isFinite(state.getMemory()));
            assertTrue(Double.isFinite(state.getFieldDepth()));
            assertTrue(state.getActivation() >= 0.0 && state.getActivation() <= p.v2ClampMax);
            assertTrue(state.getMemory() >= 0.0 && state.getMemory() <= p.v2ClampMax);
            assertTrue(state.getFieldDepth() >= 0.0 && state.getFieldDepth() <= p.v2ClampMax);
            assertTrue(state.getStructuralResistance() >= 0.0
                && state.getStructuralResistance() <= 1.0);
        }
        assertTrue(state.getMemory() <= p.memoryMaximum + 1e-9,
            "Memory source must respect the existing logistic ceiling");
    }

    @Test
    void sourceIsDeterministicAndOrderIndependentPerStep() {
        SpatialStencil stencil = new SpatialStencil();
        ParameterSet p = new ParameterSet();
        SubstrateState state = seeded();
        EndogenousSource source = new EndogenousSource(0.7, 0.4);
        SubstrateState first = state.integrateCopy(0.0, 0.0, 0.0, 0.0, 0.0, stencil, p, source);
        SubstrateState second = state.integrateCopy(0.0, 0.0, 0.0, 0.0, 0.0, stencil, p, source);
        assertEquals(first.getMemory(), second.getMemory(), 0.0);
        assertEquals(first.getFieldDepth(), second.getFieldDepth(), 0.0);
        assertEquals(first.getActivation(), second.getActivation(), 0.0);
    }

    private static SubstrateState seeded() {
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(
            0.2, 0.3, 0.0, 0.25, 0.1, 0.0,
            1.0, 1.0, 1.0, 0.2, 1.0, 0.5,
            0.0, 0.0, 0.0, 0.0, 0.0);
        return state;
    }
}
