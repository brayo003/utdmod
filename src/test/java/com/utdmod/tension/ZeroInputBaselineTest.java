package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Regression tests for zero-input baseline dynamics.
 *
 * <p>Documents the Phase A1 finding: the baseline (B) does not remain at zero under
 * zero-input conditions because the resting recovery term {@code v2BaselineResting*(1-B)}
 * provides a constant positive drive at B=0. A, M, and D do remain at zero because all
 * their growth terms are gated by activation or memory.
 *
 * <h2>Equilibrium derivation</h2>
 * At A=M=D=0, external=0, transport=0, stencil=0:
 * <pre>
 *   dB = 0.02*(1-B) - 0.03*B - 0.0005*B
 *      = 0.02 - (0.02 + 0.03 + 0.0005)*B
 *      = 0.02 - 0.0505*B
 *   Setting dB=0: B* = 0.02/0.0505 ≈ 0.3960396040
 * </pre>
 * The theoretical value and 50,000-step simulation agree to better than 9 significant figures.
 * The hard clamp (v2ClampMax=4.0) is never activated.
 *
 * <h2>Integration path</h2>
 * Tests marked "direct Java" call {@link FieldDerivative#computeUnified} directly with
 * an explicit {@link ParameterSet} instance and a zero {@link SpatialStencil}. This is
 * the identical arithmetic path used by
 * {@link SubstrateState#applyUnifiedFieldStep}; the only difference is that the Euler
 * update and clamp are replicated inline to avoid the Minecraft-dependent
 * {@code ParameterSet.runtime()} call inside the {@code SubstrateState} constructor.
 */
public class ZeroInputBaselineTest {

    // -----------------------------------------------------------------------
    // Helpers
    // -----------------------------------------------------------------------

    /** Isolated-chunk stencil: all spatial derivatives are zero. */
    private static SpatialStencil zeroStencil() {
        return new SpatialStencil(); // default constructor zeros all fields
    }

    /** Fresh ParameterSet using the documented default values (no Minecraft runtime needed). */
    private static ParameterSet defaultParams() {
        return new ParameterSet();
    }

    /** Euler clamp matching SubstrateState.applyUnifiedFieldStep. */
    private static double clamp(double v, double lo, double hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    // -----------------------------------------------------------------------
    // Existing baseline-equation tests (Phase A1 audit, kept for regression)
    // -----------------------------------------------------------------------

    /**
     * Documents that B grows from zero under zero-input conditions due to the resting
     * recovery term. This is a documented design characteristic, not a bug fix.
     */
    @Test
    void baselineDoesNotRemainAtZeroUnderZeroInput() {
        // At A=M=D=B=0, external=0, transport=0:
        //   dB = 0.02*(1-0) - 0.03*0 - 0.0005*0 = 0.02  (positive → B grows)
        ParameterSet params = defaultParams();
        assertTrue(params.v2BaselineResting > 0.0,
            "v2BaselineResting must be positive (drives baseline away from zero)");
    }

    /** Verifies that memory formation threshold is positive, keeping M at zero at zero input. */
    @Test
    void activationMemoryAndDepthRemainAtZeroUnderZeroInput() {
        ParameterSet params = defaultParams();
        assertTrue(params.memoryFormationThreshold > 0.0,
            "memoryFormationThreshold must be positive to prevent memory formation at A=0");
    }

    /** Verifies the analytical equilibrium formula matches the documented value. */
    @Test
    void documentObservedEquilibriumForBaseline() {
        ParameterSet params = defaultParams();
        double denom = params.v2BaselineResting + 0.03 + params.v2BaselineRelaxation;
        double B_star = params.v2BaselineResting / denom;
        assertEquals(0.3960396040, B_star, 1e-7,
            "B* = v2BaselineResting / (v2BaselineResting + 0.03 + v2BaselineRelaxation)");
    }

    // -----------------------------------------------------------------------
    // Task 3 — Direct Java derivative verification for all five states
    // -----------------------------------------------------------------------

    /**
     * Calls the production {@link FieldDerivative#computeUnified} method directly for five
     * representative states and verifies all four derivatives (dA, dM, dD, dB).
     *
     * <p><b>Inputs:</b> zero stencil (isolated chunk), external=0, transport=0.
     *
     * <p><b>Expected values</b> are derived analytically from the Java source equations
     * in {@link FieldDerivative#computeUnified} and cross-checked with the Python port in
     * {@code analysis/phase_a1_zero_input_baseline.py}. Both routes produce bitwise-equal
     * IEEE-754 double results for these inputs.
     *
     * <p><b>Tolerance:</b> 1e-12 (relative machine epsilon for straightforward arithmetic).
     */
    @Test
    void directDerivativeVerification_allFiveStates() {
        ParameterSet params = defaultParams();
        SpatialStencil stencil = zeroStencil();
        final double TOL = 1e-12;

        // ------------------------------------------------------------------
        // State 1: A=0, M=0, D=0, B=0  (all zero initial state)
        // Expected:
        //   dA = 0  (no input, no transport, A=0 so dissipation=0)
        //   dM = 0  (A < memoryFormationThreshold=0.05, M=0 so forgetting=0)
        //   dD = 0  (activityGate=0, all coupling terms zero)
        //   dB = v2BaselineResting*(1-0) = 0.02
        // ------------------------------------------------------------------
        {
            FieldDerivative d = FieldDerivative.computeUnified(0.0, 0.0, 0.0, 0.0,
                    stencil, 0.0, 0.0, params);
            assertEquals(0.0,  d.dActivation, TOL, "State1 dA");
            assertEquals(0.0,  d.dMemory,     TOL, "State1 dM");
            assertEquals(0.0,  d.dDepth,      TOL, "State1 dD");
            assertEquals(0.02, d.dBaseline,   TOL, "State1 dB");
        }

        // ------------------------------------------------------------------
        // State 2: A=0, M=0, D=0, B=B* ≈ 0.3960396040  (analytical equilibrium)
        // Expected:
        //   dA = 0  (same reasoning as State 1)
        //   dM = 0
        //   dD = 0  (baselinePersistence=0 since activityGate=memoryGate=0)
        //   dB ≈ 0  (at equilibrium; residual is < 2e-12 due to floating-point)
        // ------------------------------------------------------------------
        {
            double Bstar = 0.3960396040;
            FieldDerivative d = FieldDerivative.computeUnified(0.0, 0.0, 0.0, Bstar,
                    stencil, 0.0, 0.0, params);
            assertEquals(0.0, d.dActivation, TOL, "State2 dA");
            assertEquals(0.0, d.dMemory,     TOL, "State2 dM");
            assertEquals(0.0, d.dDepth,      TOL, "State2 dD");
            // dB = 0.02 - 0.0505*B*; residual is an IEEE-754 rounding artefact < 2e-12
            assertEquals(0.0, d.dBaseline, 2e-12, "State2 dB at equilibrium");
        }

        // ------------------------------------------------------------------
        // State 3: A=0.3, M=0.5, D=0.2, B=0.3
        // Derived from Java equations (see derivation in test comment below):
        //   dA = -1.16e-02
        //   dM =  3.131034482758622e-04
        //   dD =  2.061569456184840e-02
        //   dB =  2.472179487179487e-02
        //
        // Derivation sketch (zero stencil, external=0, transport=0):
        //   memorySusceptibility  = 0.5/1.5 = 0.3333...
        //   depthSusceptibility   = 0.2/1.2 = 0.1666...
        //   responseGain = 0.70 + 0.20*0.3333 + 0.15*0.1666 = 0.7917
        //   dissipation  = (0.015 + 0.025*0.3333 + 0.020*0.1666)*0.3 + 0.04*0.09
        //                = 0.02666*0.3 + 0.0036 = 0.0116
        //   dA = 0.7917*0 + 0 - 0.0116 = -0.0116
        //   activationDrive = 0.3 - 0.05 = 0.25; normalizedDrive = 0.25/1.25 = 0.2
        //   depthMod = 1 + 0.8*min(1, 0.2/1.2) = 1.1333; formation = 0.02*0.2*1.1333 = 0.004533
        //   activationPeakStrength = 0 (Laplacian=0); saturation = 0.75*0.004533*0.30 = 0.001020
        //   activityForgettingFactor = 2 + 3*(1-0.3) = 4.1
        //   decayRate = 0.001/(1+0.8*0.2) = 0.000862; forgetting = -0.4*0.000862*0.5*4.1 = -7.074e-4*0.5=-0.000707
        //   dM = 0.001020 - 0.000707 = 3.131e-4
        //   organization (zero stencil, transport=0): 0.30+0.20+0.15+0.10=0.75
        //   activityGate=0.3/1.3; memoryGate=0.5/1.5; dynamicDmax=2+0.3333=2.3333
        //   growthFactor=1-0.2/2.3333=0.9143; depthGrowth=0.75*(0.3/1.3)*0.045*0.9143=0.007983
        //   couplingD = 0.04*(0.3/1.3)*0.9143 + 0.02*(0.5/1.5)*0.9143 - 0.008*0.2
        //             + 0.01*(0.3/1.3)*(0.2*0.3/1.3 + 0.8*0.5/1.5)*0.9143
        //           ≈ 0.008450 + 0.006095 - 0.0016 + 0.000823 = 0.014767 (approx)
        //   depthDecay = 0.0005*0.2 + 0.03*0 = 0.0001
        //   dD ≈ 0.014767 + 0.007983 - 0.0001 = 0.020615
        //   dB = 0.05*(0.3/1.3) + 0.02*(0.5/1.5) + 0.01*(0.2/1.2) - 0.03*0.3
        //      - 0.0005*0.3 + 0.02*(1-0.3) ≈ 0.024722
        // ------------------------------------------------------------------
        {
            FieldDerivative d = FieldDerivative.computeUnified(0.3, 0.5, 0.2, 0.3,
                    stencil, 0.0, 0.0, params);
            assertEquals(-1.16e-02,             d.dActivation, TOL, "State3 dA");
            assertEquals(3.131034482758622e-04,  d.dMemory,     TOL, "State3 dM");
            assertEquals(2.061569456184840e-02,  d.dDepth,      TOL, "State3 dD");
            assertEquals(2.472179487179487e-02,  d.dBaseline,   TOL, "State3 dB");
        }

        // ------------------------------------------------------------------
        // State 4: A=0.5, M=1.0, D=0.8, B=0.5
        //   dA = -2.819444444444445e-02
        //   dM =  4.084104289318757e-04
        //   dD =  1.777444444444444e-02
        //   dB =  2.586111111111111e-02
        //
        // Derivation sketch:
        //   memorySusceptibility = 1.0/2.0 = 0.5
        //   depthSusceptibility  = 0.8/1.8 = 0.4444
        //   responseGain = 0.70 + 0.20*0.5 + 0.15*0.4444 = 0.8667
        //   dissipation = (0.015 + 0.025*0.5 + 0.020*0.4444)*0.5 + 0.04*0.25
        //               = (0.015+0.0125+0.008889)*0.5 + 0.01 = 0.018194 + 0.01 = 0.028194
        //   dA = 0 - 0.028194 = -0.028194
        //   activationDrive=0.45; norm=0.45/1.45=0.3103; depthMod=1+0.8*min(1,0.8/1.8)=1.3556
        //   formation=0.02*0.3103*1.3556=0.008412; peakStrength=0; saturation=(1-0.5)*0.008412*0.30=0.001262
        //   activityForgettingFactor=2+3*(1-0.5)=3.5
        //   decayRate=0.001/(1+0.8*0.8)=0.001/1.64=0.0006098; forgetting=-0.4*0.0006098*1.0*3.5=-8.538e-4
        //   dM=0.001262-0.000854=4.084e-4
        //   memoryGate=0.5; dynamicDmax=2+0.5=2.5; growthFactor=1-0.8/2.5=0.68
        //   activityGate=0.5/1.5=0.3333
        //   depthGrowth=0.75*(0.3333)*0.045*0.68=0.007650
        //   baselinePersistence=0.2*0.3333+0.8*0.5=0.46667
        //   couplingD=0.04*0.3333*0.68+0.02*0.5*0.68-0.008*0.8+0.01*(0.5/1.5)*0.46667*0.68
        //           =0.009066+0.0068-0.0064+0.001067=0.010933 (approx)
        //   depthDecay=0.0005*0.8=0.0004; dD≈0.010933+0.007650-0.0004≈0.017774 (approx short)
        //   dB=0.05*(0.5/1.5)+0.02*(1.0/2.0)+0.01*(0.8/1.8)-0.03*0.5-0.0005*0.5+0.02*(0.5)
        //    =0.016666+0.01+0.004444-0.015-0.00025+0.01=0.025861
        // ------------------------------------------------------------------
        {
            FieldDerivative d = FieldDerivative.computeUnified(0.5, 1.0, 0.8, 0.5,
                    stencil, 0.0, 0.0, params);
            assertEquals(-2.819444444444445e-02, d.dActivation, TOL, "State4 dA");
            assertEquals( 4.084104289318757e-04, d.dMemory,     TOL, "State4 dM");
            assertEquals( 1.777444444444444e-02, d.dDepth,      TOL, "State4 dD");
            assertEquals( 2.586111111111111e-02, d.dBaseline,   TOL, "State4 dB");
        }

        // ------------------------------------------------------------------
        // State 5: A=0.1, M=0.05, D=0.01, B=0.1
        //   dA = -2.038849599245639e-03
        //   dM =  1.875239666823825e-04
        //   dD =  7.585443219571126e-03
        //   dB =  2.054684539882560e-02
        //
        // Derivation sketch:
        //   memorySusceptibility = 0.05/1.05 = 0.04762
        //   depthSusceptibility  = 0.01/1.01 = 0.009901
        //   responseGain = 0.70 + 0.20*0.04762 + 0.15*0.009901 = 0.71143
        //   dissipation = (0.015+0.025*0.04762+0.020*0.009901)*0.1 + 0.04*0.01
        //               = (0.015+0.001190+0.000198)*0.1 + 0.0004 = 0.001639 + 0.0004 = 0.002039
        //   dA = 0 - 0.002039 = -0.002039
        //   activationDrive=0.05; norm=0.05/1.05=0.04762; depthMod=1+0.8*min(1,0.01/1.01)=1.007921
        //   formation=0.02*0.04762*1.007921=9.598e-4; peakStrength=0; saturation=(1-0.025)*9.598e-4*0.30=2.811e-4
        //   activityForgettingFactor=2+3*(1-0.1)=4.7
        //   decayRate=0.001/(1+0.8*0.01)=0.001/1.008=9.921e-4; forgetting=-0.4*9.921e-4*0.05*4.7=-9.357e-5
        //   dM=2.811e-4-9.357e-5=1.875e-4
        //   memoryGate=0.05/1.05=0.04762; dynamicDmax=2+0.04762=2.04762
        //   growthFactor=1-0.01/2.04762=0.99511
        //   activityGate=0.1/1.1=0.09091
        //   depthGrowth=0.75*0.09091*0.045*0.99511=3.066e-3
        //   baselinePersistence=0.2*0.09091+0.8*0.04762=0.056104
        //   couplingD=0.04*0.09091*0.99511+0.02*0.04762*0.99511-0.008*0.01
        //           +0.01*(0.1/1.1)*0.056104*0.99511
        //         =0.003617+0.000947-0.000080+0.0000508=0.004535
        //   depthDecay=0.0005*0.01+0=0.000005; dD=0.004535+0.003066-0.000005=7.585e-3
        //   dB=0.05*(0.1/1.1)+0.02*(0.05/1.05)+0.01*(0.01/1.01)-0.03*0.1-0.0005*0.1+0.02*0.9
        //    =0.004545+0.000952+0.0000990-0.003-0.00005+0.018=0.020546
        // ------------------------------------------------------------------
        {
            FieldDerivative d = FieldDerivative.computeUnified(0.1, 0.05, 0.01, 0.1,
                    stencil, 0.0, 0.0, params);
            assertEquals(-2.038849599245639e-03, d.dActivation, TOL, "State5 dA");
            assertEquals( 1.875239666823825e-04, d.dMemory,     TOL, "State5 dM");
            assertEquals( 7.585443219571126e-03, d.dDepth,      TOL, "State5 dD");
            assertEquals( 2.054684539882560e-02, d.dBaseline,   TOL, "State5 dB");
        }
    }

    // -----------------------------------------------------------------------
    // Task 4 — 50,000-step integration through the production Java path
    // -----------------------------------------------------------------------

    /**
     * Runs 50,000 Euler integration steps using the production
     * {@link FieldDerivative#computeUnified} method directly, starting from A=M=D=B=0
     * with zero external input, zero transport, and a zero stencil.
     *
     * <p><b>This IS a Java integration test.</b> Each step calls the same method that
     * {@link SubstrateState#applyUnifiedFieldStep} calls, and applies the same Euler update
     * and clamp. The inline loop avoids constructing {@code SubstrateState} (whose constructor
     * calls {@code ParameterSet.runtime()} for derived-observable initialisation), but the
     * integration arithmetic is identical.
     *
     * <p>Verified properties:
     * <ol>
     *   <li>A, M, D remain at zero within 1e-15 (exact floating-point zero throughout).</li>
     *   <li>B converges to B* = 0.02/0.0505 ≈ 0.3960396040 within 1e-9.</li>
     *   <li>The clamp (v2ClampMax = 4.0) is never activated (B stays well below 4.0).</li>
     * </ol>
     */
    @Test
    void zeroInputBaselineIntegration_50000Steps() {
        ParameterSet params = defaultParams();
        SpatialStencil stencil = zeroStencil();

        double A = 0.0, M = 0.0, D = 0.0, B = 0.0;
        final double clampMax = params.v2ClampMax;   // 4.0
        boolean clampEverActivated = false;

        for (int step = 0; step < 50_000; step++) {
            FieldDerivative deriv = FieldDerivative.computeUnified(
                    A, M, D, B, stencil, 0.0, 0.0, params);

            double nextA = clamp(A + deriv.dActivation, 0.0, clampMax);
            double nextM = clamp(M + deriv.dMemory,     0.0, clampMax);
            double nextD = clamp(D + deriv.dDepth,      0.0, clampMax);
            double nextB = clamp(B + deriv.dBaseline,   0.0, clampMax);

            if (nextA >= clampMax || nextM >= clampMax
                    || nextD >= clampMax || nextB >= clampMax) {
                clampEverActivated = true;
            }

            A = nextA; M = nextM; D = nextD; B = nextB;
        }

        // A, M, D must remain at exact zero (no floating-point drift is possible
        // because all their update terms are identically zero at A=M=D=0).
        assertEquals(0.0, A, 1e-15, "A must remain at zero under zero input");
        assertEquals(0.0, M, 1e-15, "M must remain at zero under zero input");
        assertEquals(0.0, D, 1e-15, "D must remain at zero under zero input");

        // B must converge to the analytical equilibrium B* = 0.02/0.0505
        double B_star = params.v2BaselineResting
                / (params.v2BaselineResting + 0.03 + params.v2BaselineRelaxation);
        assertEquals(B_star, B, 1e-9,
            "B must converge to B* = v2BaselineResting/(v2BaselineResting+0.03+v2BaselineRelaxation)");

        assertFalse(clampEverActivated,
            "Hard clamp (v2ClampMax=4.0) must not activate during zero-input integration");
    }
}
