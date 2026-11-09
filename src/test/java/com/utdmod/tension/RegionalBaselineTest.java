package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Gate-2/B3: B_local vs B_region semantics.
 */
public class RegionalBaselineTest {

    @Test
    void activationSpikeDoesNotChangeRegionalTarget() {
        SubstrateState quiet = new SubstrateState(0.0, 0.4, 0.0, 0.5);
        SubstrateState spiked = new SubstrateState(2.0, 0.4, 0.0, 0.5);
        assertEquals(RegionalBaseline.persistentContribution(quiet),
            RegionalBaseline.persistentContribution(spiked), 1e-12,
            "Transient A must not enter B_region persistent contribution");
    }

    @Test
    void missingNeighborsAreSkippedNotZeroFilled() {
        SubstrateState center = new SubstrateState(0.0, 0.5, 0.0, 0.5);
        ChunkPos pos = new ChunkPos(0, 0);
        // Only center present — unloaded neighbors omitted.
        double target = RegionalBaseline.mooreNeighborhoodTarget(pos, center, p -> null, 1);
        assertEquals(RegionalBaseline.persistentContribution(center), target, 1e-12);
    }

    @Test
    void mooreMeanUsesLoadedNeighborsOnly() {
        SubstrateState center = new SubstrateState(0.0, 0.2, 0.0, 0.2);
        SubstrateState rich = new SubstrateState(0.0, 1.0, 0.0, 1.0);
        ChunkPos pos = new ChunkPos(5, 5);
        SubstrateTransport.NeighborLookup lookup = p -> {
            if (p.equals(new ChunkPos(6, 5))) return rich;
            return null;
        };
        double target = RegionalBaseline.mooreNeighborhoodTarget(pos, center, lookup, 1);
        double expected = 0.5 * (RegionalBaseline.persistentContribution(center)
            + RegionalBaseline.persistentContribution(rich));
        assertEquals(expected, target, 1e-12);
    }

    @Test
    void regionalPullMovesLocalBaselineTowardTarget() {
        ParameterSet params = new ParameterSet();
        params.baselineLocalDriveGain = 0.0; // isolate regional pull
        params.baselineSelfDamping = 0.0;
        params.v2BaselineRelaxation = 0.0;
        SpatialStencil stencil = new SpatialStencil();

        SubstrateState state = new SubstrateState(0.0, 0.0, 0.0, 0.0); // B=0
        for (int i = 0; i < 200; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.4, stencil, params);
        }
        assertTrue(state.getBaseline() > 0.05,
            "B_local must rise toward a positive B_region target: B=" + state.getBaseline());
        assertTrue(state.getBaseline() < 0.4,
            "Regional pull is asymptotic; must not overshoot the target in this window");
    }

    @Test
    void singleActivationSpikeBarelyMovesBaseline() {
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        double b0 = state.getBaseline();
        // One mining-scale impulse; regional target stays near 0 (no M/D).
        state.applyUnifiedFieldStep(0.042, 0.0, 0.0, 0.0, stencil, params);
        for (int i = 0; i < 40; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, stencil, params);
        }
        assertTrue(Math.abs(state.getBaseline() - b0) < 0.02,
            "Single A spike must have negligible lasting effect on B: ΔB="
                + (state.getBaseline() - b0));
    }

    @Test
    void weakBaselineFeedbackRemainsBounded() {
        // Elevated B feeds A susceptibility; ensure no runaway under idle+small drive.
        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState(0.2, 0.3, 0.0, 0.4);
        state.setBaseline(1.5);
        for (int i = 0; i < 2000; i++) {
            double impulse = (i % 50 == 0) ? 0.03 : 0.0;
            double region = RegionalBaseline.persistentContribution(state);
            state.applyUnifiedFieldStep(impulse, 0.0, 0.0, region, stencil, params);
            assertTrue(Double.isFinite(state.getActivation()));
            assertTrue(Double.isFinite(state.getBaseline()));
            assertTrue(state.getActivation() <= params.v2ClampMax);
            assertTrue(state.getBaseline() <= params.v2ClampMax);
        }
    }

    @Test
    void depthLedgerUsesRegionalNotOnlyLocalB() {
        ParameterSet params = new ParameterSet();
        params.depthLedgerActivationGain = 0.0;
        params.depthLedgerMemoryGain = 0.0;
        params.depthLedgerFlowGain = 0.0;
        params.depthLedgerOrganizationGain = 0.0;
        params.depthLedgerBaselineGain = 0.01;
        SpatialStencil stencil = new SpatialStencil();

        FieldStepContext cold = FieldStepContext.fullyQualified()
            .withRegionalBaseline(0.0);
        FieldStepContext warm = FieldStepContext.fullyQualified()
            .withRegionalBaseline(0.8);

        // Local B is high in both; only regional target differs.
        FieldDerivative dCold = FieldDerivative.computeUnified(
            0.3, 0.3, 0.2, 1.5, 0.5, stencil, 0.0, 0.0, params, cold);
        FieldDerivative dWarm = FieldDerivative.computeUnified(
            0.3, 0.3, 0.2, 1.5, 0.5, stencil, 0.0, 0.0, params, warm);

        assertTrue(dWarm.dDepth > dCold.dDepth,
            "Depth ledger B term must respond to B_region, not only local B storage");
    }
}
