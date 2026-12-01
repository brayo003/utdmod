package com.utdmod.tension;

import com.utdmod.coupling.EndogenousCoupling;
import com.utdmod.coupling.EndogenousSource;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Contract for the optional AWE-3 direct ecological reinforcement of Structural Resistance.
 * The feature is disabled by default; these tests enable it explicitly on a local ParameterSet.
 */
class FieldDerivativeStructuralEcoTest {

    private static final double GAIN = 0.001;

    @Test
    void disabledFeatureIsBitIdenticalAndLeavesMemoryDepthCouplingOperational() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = false;
        EndogenousSource onlyResistance = new EndogenousSource(0.0, 0.0, 1.0);

        FieldDerivative baseline = FieldDerivative.computeUnified(
            0.37, 0.82, 0.61, 0.29, 0.44, stencil, 0.031, 0.017, p, FieldStepContext.fullyQualified());
        FieldDerivative disabled = FieldDerivative.computeUnified(
            0.37, 0.82, 0.61, 0.29, 0.44, stencil, 0.031, 0.017, p,
            FieldStepContext.fullyQualified(), onlyResistance);

        assertEquals(baseline.dActivation, disabled.dActivation, 0.0);
        assertEquals(baseline.dMemory, disabled.dMemory, 0.0);
        assertEquals(baseline.dDepth, disabled.dDepth, 0.0);
        assertEquals(baseline.dBaseline, disabled.dBaseline, 0.0);
        assertEquals(baseline.dStructuralResistance, disabled.dStructuralResistance, 0.0);
        assertEquals(0.0, disabled.endogenousStructuralResistance, 0.0);

        // M/D coupling still works even though S coupling is off.
        EndogenousSource full = new EndogenousSource(1.0, 1.0, 1.0);
        FieldDerivative mdcoupled = FieldDerivative.computeUnified(
            0.37, 0.42, 0.31, 0.29, 0.44, stencil, 0.031, 0.017, p,
            FieldStepContext.fullyQualified(), full);
        assertTrue(mdcoupled.endogenousMemory > 0.0);
        assertTrue(mdcoupled.endogenousDepth > 0.0);
        assertEquals(0.0, mdcoupled.endogenousStructuralResistance, 0.0);
    }

    @Test
    void zeroEcologicalStructureAddsExactlyZero() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;
        p.substrateEcologicalStructuralResistanceGain = GAIN;

        FieldDerivative baseline = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.4, stencil, 0.02, 0.01, p, FieldStepContext.fullyQualified());
        FieldDerivative withZero = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.4, stencil, 0.02, 0.01, p,
            FieldStepContext.fullyQualified(), EndogenousSource.NONE);
        assertEquals(baseline.dStructuralResistance, withZero.dStructuralResistance, 0.0);
        assertEquals(0.0, withZero.endogenousStructuralResistance, 0.0);
    }

    @Test
    void matureEcologyAddsPositiveBoundedContribution() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;
        p.substrateEcologicalStructuralResistanceGain = GAIN;
        EndogenousSource source = new EndogenousSource(0.0, 0.0, 0.8);

        FieldDerivative noSource = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.2, stencil, 0.0, 0.0, p, FieldStepContext.fullyQualified());
        FieldDerivative coupled = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.2, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), source);

        double expected = GAIN * 0.8 * (1.0 - 0.2);
        assertEquals(expected, coupled.endogenousStructuralResistance, 1e-15);
        assertEquals(noSource.dStructuralResistance + expected, coupled.dStructuralResistance, 1e-15);
        assertTrue(Double.isFinite(coupled.dStructuralResistance));
    }

    @Test
    void contributionSaturatesWithOneMinusS() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;
        p.substrateEcologicalStructuralResistanceGain = GAIN;
        EndogenousSource full = new EndogenousSource(0.0, 0.0, 1.0);

        double atZero = FieldDerivative.computeUnified(
            0.0, 0.0, 0.0, 0.0, 0.0, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), full).endogenousStructuralResistance;
        double atHalf = FieldDerivative.computeUnified(
            0.0, 0.0, 0.0, 0.0, 0.5, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), full).endogenousStructuralResistance;
        double at099 = FieldDerivative.computeUnified(
            0.0, 0.0, 0.0, 0.0, 0.99, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), full).endogenousStructuralResistance;
        double atOne = FieldDerivative.computeUnified(
            0.0, 0.0, 0.0, 0.0, 1.0, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), full).endogenousStructuralResistance;

        assertEquals(GAIN, atZero, 1e-15);
        assertEquals(GAIN * 0.5, atHalf, 1e-15);
        assertEquals(GAIN * 0.01, at099, 1e-15);
        assertEquals(0.0, atOne, 0.0);
    }

    @Test
    void strongImpulseStillDominatesEcologicalReinforcement() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;
        p.substrateEcologicalStructuralResistanceGain = GAIN;
        EndogenousSource mature = new EndogenousSource(0.0, 0.0, 1.0);
        FieldStepContext impulse = new FieldStepContext(0.0, 0.0, 0.0, 1.0, 1.0);

        FieldDerivative derivative = FieldDerivative.computeUnified(
            0.0, 0.0, 0.0, 0.0, 0.5, stencil, 1.0, 0.0, p, impulse, mature);
        assertTrue(derivative.endogenousStructuralResistance > 0.0);
        assertTrue(derivative.dStructuralResistance < 0.0,
            "impulse damage must remain effective despite ecological reinforcement");
    }

    @Test
    void neutralRecenteringStillWorksWithFeatureEnabled() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;
        p.substrateEcologicalStructuralResistanceGain = GAIN;

        FieldDerivative above = FieldDerivative.computeUnified(
            0.0, 0.0, 0.0, 0.0, 0.8, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), EndogenousSource.NONE);
        FieldDerivative below = FieldDerivative.computeUnified(
            0.0, 0.0, 0.0, 0.0, 0.2, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), EndogenousSource.NONE);

        assertTrue(above.dStructuralResistance < 0.0);
        assertTrue(below.dStructuralResistance > 0.0);
    }

    @Test
    void identicalSubstrateWithDifferentEcologyGetsDifferentContribution() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;
        p.substrateEcologicalStructuralResistanceGain = GAIN;

        FieldDerivative mature = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.3, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), new EndogenousSource(0.0, 0.0, 0.9));
        FieldDerivative depleted = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.3, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), new EndogenousSource(0.0, 0.0, 0.1));

        assertEquals(mature.dActivation, depleted.dActivation, 0.0);
        assertEquals(mature.dMemory, depleted.dMemory, 0.0);
        assertEquals(mature.dDepth, depleted.dDepth, 0.0);
        assertEquals(mature.dBaseline, depleted.dBaseline, 0.0);
        assertTrue(mature.dStructuralResistance > depleted.dStructuralResistance);
    }

    @Test
    void attributionRecordsEndogenousSContributionSeparately() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;
        p.substrateEcologicalStructuralResistanceGain = GAIN;
        FieldAttribution attribution = new FieldAttribution();
        EndogenousSource source = new EndogenousSource(0.0, 0.0, 0.7);

        FieldDerivative derivative = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.3, stencil, 0.02, 0.01, p,
            FieldStepContext.fullyQualified(), source, attribution);

        assertEquals(derivative.endogenousStructuralResistance,
            attribution.endogenous(FieldAttribution.STRUCTURAL_RESISTANCE), 0.0);
        assertEquals(derivative.dStructuralResistance,
            attribution.sum(FieldAttribution.STRUCTURAL_RESISTANCE), 1e-15);
    }

    @Test
    void invalidEcologicalAndGainValuesCannotContaminateS() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        p.substrateEcologicalStructuralResistanceEnabled = true;

        EndogenousSource sanitized = new EndogenousSource(
            Double.NaN, Double.POSITIVE_INFINITY, Double.NEGATIVE_INFINITY);
        assertEquals(0.0, sanitized.structuralResistanceForcing(), 0.0);

        p.substrateEcologicalStructuralResistanceGain = Double.NaN;
        FieldDerivative nanGain = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.3, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), new EndogenousSource(0.0, 0.0, 1.0));
        assertEquals(0.0, nanGain.endogenousStructuralResistance, 0.0);
        assertTrue(Double.isFinite(nanGain.dStructuralResistance));

        p.substrateEcologicalStructuralResistanceGain = -1.0;
        FieldDerivative negativeGain = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.3, stencil, 0.0, 0.0, p,
            FieldStepContext.fullyQualified(), new EndogenousSource(0.0, 0.0, 1.0));
        assertEquals(0.0, negativeGain.endogenousStructuralResistance, 0.0);
        assertTrue(Double.isFinite(negativeGain.dStructuralResistance));
    }

    @Test
    void changingStructuralGainDoesNotAlterMemoryOrDepthCoupling() {
        SpatialStencil stencil = stencil();
        ParameterSet low = new ParameterSet();
        low.substrateEcologicalStructuralResistanceEnabled = true;
        low.substrateEcologicalStructuralResistanceGain = 0.0001;
        ParameterSet high = low.copy();
        high.substrateEcologicalStructuralResistanceGain = 0.005;
        EndogenousSource source = new EndogenousSource(0.7, 0.6, 0.9);

        FieldDerivative a = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.3, stencil, 0.0, 0.0, low,
            FieldStepContext.fullyQualified(), source);
        FieldDerivative b = FieldDerivative.computeUnified(
            0.3, 0.4, 0.2, 0.1, 0.3, stencil, 0.0, 0.0, high,
            FieldStepContext.fullyQualified(), source);

        assertEquals(a.endogenousMemory, b.endogenousMemory, 0.0);
        assertEquals(a.endogenousDepth, b.endogenousDepth, 0.0);
        assertTrue(b.endogenousStructuralResistance > a.endogenousStructuralResistance);
    }

    private static SpatialStencil stencil() {
        SpatialStencil stencil = new SpatialStencil();
        stencil.activationGradient = 0.13;
        stencil.memoryGradient = 0.07;
        stencil.depthGradient = 0.02;
        stencil.activationLaplacian = -0.09;
        stencil.memoryLaplacian = 0.04;
        stencil.depthLaplacian = -0.01;
        stencil.activationCurvature = 0.09;
        stencil.memoryCurvature = -0.04;
        stencil.depthCurvature = 0.01;
        return stencil;
    }
}
