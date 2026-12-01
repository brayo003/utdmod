package com.utdmod.tension;

import com.utdmod.coupling.EndogenousSource;
import org.junit.jupiter.api.Test;

import java.util.Random;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Proves the AWE-3 additive source preserves the original operator when zero, and that the
 * recorded source attribution is an exact partition of the computed derivative.
 */
class FieldAttributionTest {

    private static final FieldStepContext CTX = FieldStepContext.fullyQualified();

    @Test
    void zeroSourceIsBitIdenticalToOriginalOperator() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        FieldDerivative baseline = FieldDerivative.computeUnified(
            0.37, 0.82, 0.61, 0.29, 0.44, stencil, 0.031, 0.017, p, CTX);
        FieldDerivative explicitZero = FieldDerivative.computeUnified(
            0.37, 0.82, 0.61, 0.29, 0.44, stencil, 0.031, 0.017, p, CTX,
            EndogenousSource.NONE);
        assertEquals(baseline.dActivation, explicitZero.dActivation, 0.0);
        assertEquals(baseline.dMemory, explicitZero.dMemory, 0.0);
        assertEquals(baseline.dDepth, explicitZero.dDepth, 0.0);
        assertEquals(baseline.dBaseline, explicitZero.dBaseline, 0.0);
        assertEquals(baseline.dStructuralResistance, explicitZero.dStructuralResistance, 0.0);
        assertEquals(0.0, explicitZero.endogenousMemory, 0.0);
        assertEquals(0.0, explicitZero.endogenousDepth, 0.0);
    }

    @Test
    void endogenousSourceOnlyAffectsMemoryAndDepth() {
        SpatialStencil stencil = stencil();
        ParameterSet p = new ParameterSet();
        EndogenousSource source = new EndogenousSource(0.8, 0.7);
        FieldDerivative baseline = FieldDerivative.computeUnified(
            0.37, 0.42, 0.31, 0.29, 0.44, stencil, 0.031, 0.017, p, CTX);
        FieldDerivative coupled = FieldDerivative.computeUnified(
            0.37, 0.42, 0.31, 0.29, 0.44, stencil, 0.031, 0.017, p, CTX, source);

        assertEquals(baseline.dActivation, coupled.dActivation, 0.0);
        assertEquals(baseline.dBaseline, coupled.dBaseline, 0.0);
        assertEquals(baseline.dStructuralResistance, coupled.dStructuralResistance, 0.0);
        assertEquals(0.0, coupled.endogenousActivation, 0.0);
        assertEquals(0.0, coupled.endogenousBaseline, 0.0);
        assertEquals(0.0, coupled.endogenousStructuralResistance, 0.0);
        assertTrue(coupled.endogenousMemory > 0.0);
        assertTrue(coupled.endogenousDepth > 0.0);
        assertEquals(baseline.dMemory + coupled.endogenousMemory, coupled.dMemory, 1e-18);
        assertEquals(baseline.dDepth + coupled.endogenousDepth, coupled.dDepth, 1e-18);
    }

    @Test
    void attributionSumsToDerivativeAcrossRandomStates() {
        ParameterSet p = new ParameterSet();
        Random random = new Random(20261118L);
        FieldAttribution attribution = new FieldAttribution();
        for (int i = 0; i < 5000; i++) {
            SpatialStencil stencil = stencil();
            double a = random.nextDouble() * 2.0;
            double m = random.nextDouble() * 2.0;
            double d = random.nextDouble() * 2.0;
            double b = random.nextDouble() * 2.0;
            double s = random.nextDouble();
            double external = random.nextDouble() * 0.2;
            double transport = random.nextDouble() * 0.1;
            EndogenousSource source = new EndogenousSource(random.nextDouble(), random.nextDouble());
            FieldDerivative derivative = FieldDerivative.computeUnified(
                a, m, d, b, s, stencil, external, transport, p, CTX, source, attribution);

            assertClose(derivative.dActivation, attribution.sum(FieldAttribution.ACTIVATION));
            assertClose(derivative.dMemory, attribution.sum(FieldAttribution.MEMORY));
            assertClose(derivative.dDepth, attribution.sum(FieldAttribution.DEPTH));
            assertClose(derivative.dBaseline, attribution.sum(FieldAttribution.BASELINE));
            assertClose(derivative.dStructuralResistance,
                attribution.sum(FieldAttribution.STRUCTURAL_RESISTANCE));

            assertEquals(derivative.endogenousMemory,
                attribution.endogenous(FieldAttribution.MEMORY), 0.0);
            assertEquals(derivative.endogenousDepth,
                attribution.endogenous(FieldAttribution.DEPTH), 0.0);
        }
    }

    @Test
    void externalAndEndogenousContributionsAreSeparable() {
        ParameterSet p = new ParameterSet();
        SpatialStencil stencil = stencil();
        FieldAttribution attribution = new FieldAttribution();
        EndogenousSource source = new EndogenousSource(0.9, 0.9);
        FieldDerivative withBoth = FieldDerivative.computeUnified(
            0.4, 0.5, 0.3, 0.2, 0.5, stencil, 0.05, 0.02, p, CTX, source, attribution);
        double externalA = attribution.get(FieldAttribution.ACTIVATION, FieldAttribution.EXTERNAL);
        double endogenousM = attribution.get(FieldAttribution.MEMORY, FieldAttribution.ENDOGENOUS);
        double exogenousS = attribution.get(
            FieldAttribution.STRUCTURAL_RESISTANCE, FieldAttribution.EXTERNAL);

        FieldAttribution noExternal = new FieldAttribution();
        FieldDerivative noExternalDerivative = FieldDerivative.computeUnified(
            0.4, 0.5, 0.3, 0.2, 0.5, stencil, 0.0, 0.02, p, CTX, source, noExternal);
        assertEquals(noExternalDerivative.dActivation + externalA,
            withBoth.dActivation, 1e-15);
        assertEquals(0.0,
            noExternal.get(FieldAttribution.ACTIVATION, FieldAttribution.EXTERNAL), 0.0);

        FieldAttribution noSource = new FieldAttribution();
        FieldDerivative noSourceDerivative = FieldDerivative.computeUnified(
            0.4, 0.5, 0.3, 0.2, 0.5, stencil, 0.05, 0.02, p, CTX,
            EndogenousSource.NONE, noSource);
        assertEquals(noSourceDerivative.dMemory + endogenousM, withBoth.dMemory, 1e-15);
        assertEquals(noSource.endogenous(FieldAttribution.MEMORY), 0.0, 0.0);
        assertTrue(exogenousS <= 0.0, "external impulses can only damage S in this fixture");
    }

    private static void assertClose(double expected, double actual) {
        assertEquals(expected, actual, 1e-12);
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
