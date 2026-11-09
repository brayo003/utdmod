package com.utdmod.tension;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Cross-language shared-fixture parity test.
 *
 * <h2>Purpose</h2>
 * Verifies that the Java production implementation ({@link FieldDerivative#computeUnified})
 * produces derivatives that agree with recorded reference values for A/M/B, and with the
 * field-contract S and Depth-ledger semantics.
 *
 * <h2>History</h2>
 * A/M/B fixtures were originally locked to the Python verifier
 * ({@code analysis/utd_independent_verification.py}) on 2026-10-24.
 * S expected values were refreshed 2026-10-28 for the field-contract rewrite;
 * D expected values were refreshed 2026-10-28 for the explicit Depth ledger
 * (filtered A / abs-flow exposures default to 0 on direct equation calls;
 * production {@link SubstrateState} carries the filters).
 * Direct {@code computeUnified(...)} calls use {@link FieldStepContext#fullyQualified()} so
 * Memory formation remains equation-visible; production applies sustained-exposure gates.
 */
public class CrossLanguageParityTest {

    /** Tolerance: 1e-12 (well within IEEE-754 double agreement for identical arithmetic). */
    private static final double TOL = 1e-12;

    private static ParameterSet params()      { return new ParameterSet(); }
    private static SpatialStencil zeroStencil() { return new SpatialStencil(); }

    // -----------------------------------------------------------------------
    // Fixture 1: All-zero state — A/M/D/B idle; S recenters from 0 toward neutral
    // -----------------------------------------------------------------------
    @Test
    void fixture1_allZero_trivialAttractor() {
        FieldDerivative d = FieldDerivative.computeUnified(
                0.0, 0.0, 0.0, 0.0, 0.0,
                zeroStencil(), 0.0, 0.0, params());

        assertEquals(0.0, d.dActivation,          TOL, "F1 dA");
        assertEquals(0.0, d.dMemory,               TOL, "F1 dM");
        assertEquals(0.0, d.dDepth,                TOL, "F1 dD");
        assertEquals(0.0, d.dBaseline,             TOL, "F1 dB");
        // S=0 → recenter toward 0.5: +(0.5)*sRecenterRate
        assertEquals( 5.787037037037037e-06, d.dStructuralResistance, TOL, "F1 dS");
    }

    // -----------------------------------------------------------------------
    // Fixture 2: A=0.025, virgin field — just above threshold 0.02
    // -----------------------------------------------------------------------
    @Test
    void fixture2_aboveThreshold_memoryFormationBegins() {
        FieldDerivative d = FieldDerivative.computeUnified(
                0.025, 0.0, 0.0, 0.0, 0.0,
                zeroStencil(), 0.0, 0.0, params());

        assertEquals(-4.00000000000000019169e-04, d.dActivation,          TOL, "F2 dA");
        assertEquals( 2.98507462686567275577e-05, d.dMemory,               TOL, "F2 dM");
        assertEquals( 3.658536585365854e-05,      d.dDepth,                TOL, "F2 dD");
        assertEquals( 1.2195121951219515e-04,     d.dBaseline,             TOL, "F2 dB");
        assertEquals( 5.787037037037037e-06,      d.dStructuralResistance, TOL, "F2 dS");
    }

    // -----------------------------------------------------------------------
    // Fixture 3: A=0.3, M=0.5, D=0.2, B=0.3, S=0 — coupling terms, no external
    // -----------------------------------------------------------------------
    @Test
    void fixture3_nonzeroMDB_allCouplingTerms() {
        FieldDerivative d = FieldDerivative.computeUnified(
                0.3, 0.5, 0.2, 0.3, 0.0,
                zeroStencil(), 0.0, 0.0, params());

        assertEquals(-1.15999999999999992006e-02, d.dActivation,          TOL, "F3 dA");
        assertEquals( 9.80431034482758586440e-04, d.dMemory,               TOL, "F3 dM");
        assertEquals( 3.0772161172161174e-04,     d.dDepth,                TOL, "F3 dD");
        assertEquals( 1.403846153846154e-03,      d.dBaseline,             TOL, "F3 dB");
        // No stability gate on direct computeUnified → no elevated build; recenter only.
        assertEquals( 5.787037037037037e-06,      d.dStructuralResistance, TOL, "F3 dS");
    }

    // -----------------------------------------------------------------------
    // Fixture 4: S=0.3, external=0.08 > sImpulseThreshold=0.060 → impulse damage
    // -----------------------------------------------------------------------
    @Test
    void fixture4_structuralResistance_sDamagePath() {
        FieldDerivative d = FieldDerivative.computeUnified(
                0.1, 0.2, 0.1, 0.05, 0.3,
                zeroStencil(), 0.08, 0.0, params());

        assertEquals( 9.06771035025580318667e-03, d.dActivation,          TOL, "F4 dA");
        assertEquals( 3.59948686868686836340e-04, d.dMemory,               TOL, "F4 dM");
        assertEquals( 1.2601864801864803e-04,     d.dDepth,                TOL, "F4 dD");
        assertEquals( 1.8750000000000008e-03,     d.dBaseline,             TOL, "F4 dB");
        assertEquals(-4.797685185185187e-03,      d.dStructuralResistance, TOL, "F4 dS");
    }

    // -----------------------------------------------------------------------
    // Fixture 5: Nonzero spatial stencil + transport
    // -----------------------------------------------------------------------
    @Test
    void fixture5_spatialStencilAndTransport() {
        SpatialStencil st = new SpatialStencil();
        st.activationLaplacian  = -0.2;
        st.memoryLaplacian      =  0.05;
        st.depthLaplacian       =  0.01;
        st.activationGradient   =  0.3;
        st.memoryGradient       =  0.1;
        st.depthGradient        =  0.05;
        st.activationCurvature  =  0.2;
        st.memoryCurvature      = -0.05;

        FieldDerivative d = FieldDerivative.computeUnified(
                0.4, 0.2, 0.1, 0.02, 0.0,
                st, 0.0, 0.15, params());

        assertEquals( 8.72060606060605925105e-02, d.dActivation,          TOL, "F5 dA");
        assertEquals( 4.00260427128427010574e-03, d.dMemory,               TOL, "F5 dM");
        assertEquals(-2.231278043504513e-03,      d.dDepth,                TOL, "F5 dD");
        assertEquals( 3.2240259740259746e-03,     d.dBaseline,             TOL, "F5 dB");
        assertEquals( 5.787037037037037e-06,      d.dStructuralResistance, TOL, "F5 dS");
    }

    // -----------------------------------------------------------------------
    // Fixture 6: Deep saturation — M=1.8, D=1.9 (near maxima 2.0), S=neutral
    // -----------------------------------------------------------------------
    @Test
    void fixture6_deepSaturation_nearMaxima() {
        FieldDerivative d = FieldDerivative.computeUnified(
                0.5, 1.8, 1.9, 0.4, 0.5,
                zeroStencil(), 0.0, 0.0, params());

        assertEquals(-3.20874384236453230601e-02, d.dActivation,          TOL, "F6 dA");
        assertEquals( 2.09989002795899360864e-04, d.dMemory,               TOL, "F6 dM");
        assertEquals(-7.842471042471044e-05,      d.dDepth,                TOL, "F6 dD");
        assertEquals( 6.383415435139573e-03,      d.dBaseline,             TOL, "F6 dB");
        // S already at neutral → recenter 0; no stability gate → no build
        assertEquals( 0.0,                        d.dStructuralResistance, TOL, "F6 dS");
    }

    @Test
    void parameterDefaults_matchPythonVerifier() {
        ParameterSet p = params();
        assertEquals(0.02,     p.memoryFormationThreshold,  1e-15, "memoryFormationThreshold");
        assertEquals(0.02,     p.memoryFormationGain,        1e-15, "memoryFormationGain");
        assertEquals(2.0,      p.memoryMaximum,              1e-15, "memoryMaximum");
        assertEquals(0.8,      p.memoryDepthRetentionGain,   1e-15, "memoryDepthRetentionGain");
        assertEquals(0.0002,   p.memoryDecayRate,             1e-15, "memoryDecayRate");
        assertEquals(0.002,    p.memoryDiffusionGain,         1e-15, "memoryDiffusionGain");
        assertEquals(2.0,      p.depthMaximum,                1e-15, "depthMaximum");
        assertEquals(1.0,      p.depthCapacityFromMemory,     1e-15, "depthCapacityFromMemory");
        assertEquals(0.005,    p.v3FieldDepthGain,            1e-15, "v3FieldDepthGain");
        assertEquals(0.04,     p.depthGrowthGain,             1e-15, "depthGrowthGain");
        assertEquals(0.03,     p.depthErosionGain,            1e-15, "depthErosionGain");
        assertEquals(0.00002,  p.v3FieldDepthDecay,           1e-15, "v3FieldDepthDecay");
        assertEquals(0.0001,   p.depthSelfDamping,            1e-15, "depthSelfDamping");
        assertEquals(0.0002,   p.v3FieldDepthDiffusionGain,   1e-15, "v3FieldDepthDiffusionGain");
        assertEquals(0.20,     p.v3DepthTransportGain,        1e-15, "v3DepthTransportGain");
        assertEquals(0.02,     p.v2BaselineResting,           1e-15, "v2BaselineResting");
        assertEquals(0.0005,   p.v2BaselineRelaxation,        1e-15, "v2BaselineRelaxation");
        assertEquals(4.0,      p.v2ClampMax,                  1e-15, "v2ClampMax");
        assertEquals(0.60,     p.sResistanceRho,              1e-15, "sResistanceRho");
        assertEquals(0.5,      p.sNeutral,                    1e-15, "sNeutral");
        assertEquals(0.060,    p.sImpulseThreshold,           1e-15, "sImpulseThreshold");
        assertEquals(12.0,     p.sImpulseGain,                1e-15, "sImpulseGain");
        assertEquals(10.0,     p.memoryQualificationSeconds,  1e-15, "memoryQualificationSeconds");
        assertEquals(5.0,      p.memoryFormationRampSeconds,  1e-15, "memoryFormationRampSeconds");
        assertEquals(30.0,     p.activationExposureTauSeconds, 1e-15, "activationExposureTauSeconds");
        assertEquals(20.0,     p.flowExposureTauSeconds,      1e-15, "flowExposureTauSeconds");
        assertEquals(0.00020,  p.depthLedgerActivationGain,   1e-15, "depthLedgerActivationGain");
        assertEquals(0.00010,  p.depthLedgerFlowGain,         1e-15, "depthLedgerFlowGain");
        assertEquals(0.02,     p.baselineLocalDriveGain,      1e-15, "baselineLocalDriveGain");
        assertEquals(0.002,    p.baselineRegionalPullRate,    1e-15, "baselineRegionalPullRate");
        assertEquals(1,        p.baselineRegionRadius,               "baselineRegionRadius");
        assertEquals(0.00008,  p.depthLedgerAspectGain,       1e-15, "depthLedgerAspectGain");
        assertEquals(0.05,     p.aspectSusceptibilityGain,    1e-15, "aspectSusceptibilityGain");
        assertEquals(0.15,     p.baselineAspectHistoryWeight, 1e-15, "baselineAspectHistoryWeight");
    }
}
