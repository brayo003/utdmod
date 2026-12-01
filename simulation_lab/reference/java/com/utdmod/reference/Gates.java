package com.utdmod.reference;

import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;

/**
 * Observation-only mirrors of the gate/coherence arithmetic that production computes inside
 * {@code SubstrateState.applyUnifiedFieldStep} and package-private {@code FieldDerivative}
 * helpers. These values are <b>never</b> fed back into the dynamics; the production classes
 * remain the sole equation authority.
 *
 * <p>{@code ReferenceSelfTest} reflectively compares the erosion/organization mirrors against
 * the production helpers to detect drift.
 */
public final class Gates {
    private Gates() {}

    public static double rampGate(double timerSeconds, double qualifySeconds, double rampSeconds) {
        if (timerSeconds < qualifySeconds) {
            return 0.0;
        }
        double ramp = Math.max(1e-6, rampSeconds);
        return Math.min(1.0, (timerSeconds - qualifySeconds) / ramp);
    }

    public static double memoryGate(SubstrateStateView state, ParameterSet parameters) {
        return rampGate(state.memoryTimerSeconds(),
            parameters.memoryQualificationSeconds, parameters.memoryFormationRampSeconds);
    }

    public static double stabilityGate(SubstrateStateView state, ParameterSet parameters) {
        return rampGate(state.stabilityTimerSeconds(),
            parameters.sStabilityQualificationSeconds, parameters.sStabilityRampSeconds);
    }

    /** Mirror of {@code FieldDerivative.computeFieldErosion}. */
    public static double erosion(SpatialStencil stencil) {
        double localDisorder = Math.min(1.0,
            Math.abs(stencil.activationLaplacian) + Math.abs(stencil.memoryLaplacian));
        double fragmentation = Math.min(1.0,
            Math.abs(stencil.activationGradient) + Math.abs(stencil.memoryGradient));
        double rapidFluctuation = Math.min(1.0,
            Math.abs(stencil.activationCurvature) + Math.abs(stencil.memoryCurvature));
        return clamp01(0.45 * localDisorder + 0.35 * fragmentation + 0.20 * rapidFluctuation);
    }

    public static double coherence(SpatialStencil stencil) {
        return 1.0 / (1.0 + erosion(stencil));
    }

    /** Mirror of {@code FieldDerivative.computeFieldOrganization}. */
    public static double organization(SpatialStencil stencil, double transport) {
        double spatialCoherence = 1.0 / (1.0 + Math.abs(stencil.activationLaplacian));
        double transportEfficiency = transport / (1.0 + transport);
        double flowAlignment = 1.0 / (1.0 + Math.abs(stencil.activationGradient - Math.max(0.0, transport)));
        double neighborhoodAgreement = 1.0 / (1.0 + Math.abs(stencil.activationGradient));
        double structuralSmoothness = 1.0 / (1.0 + Math.abs(stencil.depthGradient));
        return clamp01(0.30 * spatialCoherence
            + 0.25 * transportEfficiency
            + 0.20 * flowAlignment
            + 0.15 * neighborhoodAgreement
            + 0.10 * structuralSmoothness);
    }

    private static double clamp01(double value) {
        return Math.max(0.0, Math.min(1.0, value));
    }

    /**
     * Narrow read-only view of the production timer fields needed for gate observation.
     * Avoids constructing a second state object.
     */
    public interface SubstrateStateView {
        double memoryTimerSeconds();
        double stabilityTimerSeconds();
    }

    public static SubstrateStateView viewOf(com.utdmod.tension.SubstrateState state) {
        return new SubstrateStateView() {
            @Override
            public double memoryTimerSeconds() {
                return state.getMemoryTimerSeconds();
            }

            @Override
            public double stabilityTimerSeconds() {
                return state.getStabilityTimerSeconds();
            }
        };
    }
}
