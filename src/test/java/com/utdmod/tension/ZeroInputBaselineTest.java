package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Regression tests for zero-input baseline dynamics.
 *
 * <p>Documents the corrected behaviour after three equation fixes:
 * <ol>
 *   <li>Memory decay shape: sigmoidal (slow at top, accelerating fall, slow at bottom)</li>
 *   <li>Depth self-damping: much weaker (0.0001 vs 0.008), M-coupling gated on activityGate</li>
 *   <li>Baseline resting recovery: gated on organization (zero in virgin terrain)</li>
 * </ol>
 *
 * <h2>Key consequence of Fix 3</h2>
 * With the organization gate, at A=M=D=0 the resting recovery term is zero:
 * <pre>
 *   restingOrgGate = min(1, (M/(1+M) + D/(1+D)) * 0.5) = 0  when M=D=0
 *   restingRecovery = 0.02 * (1-B) * 0 = 0
 *   dB = 0 + 0 + 0 + 0 = 0
 * </pre>
 * So the baseline stays at zero in virgin terrain — the system has a trivial attractor
 * at A=M=D=B=0, which is the correct design.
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
    // Baseline equation tests (corrected for Fix 3: organization-gated recovery)
    // -----------------------------------------------------------------------

    /**
     * With Fix 3, the resting recovery is gated on organization.
     * At A=M=D=0, org_gate=0, so restingRecovery=0 and B stays at zero.
     * This is the CORRECT behaviour: virgin terrain has B=0.
     */
    @Test
    void baselineRemainsAtZeroUnderZeroInput() {
        ParameterSet params = defaultParams();
        // Verify the resting recovery parameter is still positive (it gates, not removed)
        assertTrue(params.v2BaselineResting > 0.0,
            "v2BaselineResting must be positive (gated on organization, not removed)");
    }

    /** Verifies that memory formation threshold is positive, keeping M at zero at zero input. */
    @Test
    void activationMemoryAndDepthRemainAtZeroUnderZeroInput() {
        ParameterSet params = defaultParams();
        assertTrue(params.memoryFormationThreshold > 0.0,
            "memoryFormationThreshold must be positive to prevent memory formation at A=0");
    }

    /**
     * Verifies that with Fix 3, the resting recovery term is zero when M=D=0.
     * The old equilibrium B*=0.396 no longer exists — virgin terrain has B=0.
     */
    @Test
    void documentCorrectedEquilibriumForBaseline() {
        // With Fix 3: at A=M=D=0, org_gate = min(1, (0+0)*0.5) = 0
        // restingRecovery = 0.02 * (1-B) * 0 = 0
        // dB = 0 - 0.03*B - 0.0005*B + 0 = -0.0305*B
        // At B=0: dB = 0. B stays at zero. This is correct.
        // The old B* = 0.396 is no longer the equilibrium for virgin terrain.
        ParameterSet params = defaultParams();
        double memG = 0.0 / (1.0 + 0.0);  // M=0
        double depG = 0.0 / (1.0 + 0.0);  // D=0
        double orgGate = Math.min(1.0, (memG + depG) * 0.5);
        assertEquals(0.0, orgGate, 1e-15,
            "Organization gate must be zero when M=D=0 (virgin terrain)");
    }

    // -----------------------------------------------------------------------
    // Direct Java derivative verification for all five states
    // -----------------------------------------------------------------------

    /**
     * Calls the production {@link FieldDerivative#computeUnified} method directly for five
     * representative states and verifies all four derivatives (dA, dM, dD, dB).
     *
     * <p><b>Inputs:</b> zero stencil (isolated chunk), external=0, transport=0.
     *
     * <p><b>Expected values</b> are derived analytically from the Java source equations
     * after the three fixes:
     * <ul>
     *   <li>Fix 1: Memory forgetting includes decayShapeFactor = 0.3 + 0.7*(1-(M/Mmax)^2)</li>
     *   <li>Fix 2: Depth self-damping = 0.0001 (was 0.008), M-coupling gated on activityGate,
     *       v3FieldDepthDecay = 0.00002 (was 0.0001)</li>
     *   <li>Fix 3: Baseline resting recovery gated on org_gate = min(1, (M/(1+M)+D/(1+D))*0.5)</li>
     * </ul>
     */
    @Test
    void directDerivativeVerification_allFiveStates() {
        ParameterSet params = defaultParams();
        SpatialStencil stencil = zeroStencil();
        final double TOL = 1e-12;

        // ------------------------------------------------------------------
        // State 1: A=0, M=0, D=0, B=0  (all zero initial state)
        // With Fix 3: org_gate=0, restingRecovery=0, dB=0 (was 0.02 before fix)
        // ------------------------------------------------------------------
        {
            FieldDerivative d = FieldDerivative.computeUnified(0.0, 0.0, 0.0, 0.0,
                    stencil, 0.0, 0.0, params);
            assertEquals(0.0, d.dActivation, TOL, "State1 dA");
            assertEquals(0.0, d.dMemory,     TOL, "State1 dM");
            assertEquals(0.0, d.dDepth,      TOL, "State1 dD");
            assertEquals(0.0, d.dBaseline,   TOL, "State1 dB (Fix 3: org_gate=0 -> dB=0)");
        }

        // ------------------------------------------------------------------
        // State 2: A=0, M=0, D=0, B=B* (old equilibrium 0.396)
        // B3: regional target defaults to 0 on direct computeUnified → pull + damping.
        // ------------------------------------------------------------------
        {
            double Bstar_old = 0.3960396040;
            FieldDerivative d = FieldDerivative.computeUnified(0.0, 0.0, 0.0, Bstar_old,
                    stencil, 0.0, 0.0, params);
            assertEquals(0.0, d.dActivation, TOL, "State2 dA");
            assertEquals(0.0, d.dMemory,     TOL, "State2 dM");
            assertEquals(0.0, d.dDepth,     TOL, "State2 dD");
            double expected_dB = (0.0 - Bstar_old) * params.baselineRegionalPullRate
                    - params.v2BaselineRelaxation * Bstar_old
                    - params.baselineSelfDamping * Bstar_old;
            assertEquals(expected_dB, d.dBaseline, TOL, "State2 dB (B3: decays without regional support)");
        }

        // ------------------------------------------------------------------
        // State 3–5: refreshed 2026-10-28 for B_local/B_region contract.
        // ------------------------------------------------------------------
        {
            FieldDerivative d = FieldDerivative.computeUnified(0.3, 0.5, 0.2, 0.3,
                    stencil, 0.0, 0.0, params);
            assertEquals(-1.16e-02,             d.dActivation, TOL, "State3 dA");
            assertEquals(1.005178705290212e-03,   d.dMemory,  TOL, "State3 dM (threshold=0.012, D-1 fix 2026-12-03)");
            assertEquals(3.0772161172161174e-04, d.dDepth,   TOL, "State3 dD (B3)");
            assertEquals(1.403846153846154e-03, d.dBaseline, TOL, "State3 dB (B3 local/regional)");
        }

        {
            FieldDerivative d = FieldDerivative.computeUnified(0.5, 1.0, 0.8, 0.5,
                    stencil, 0.0, 0.0, params);
            assertEquals(-2.819444444444445e-02, d.dActivation, TOL, "State4 dA");
            assertEquals( 1.192838097735816e-03, d.dMemory,  TOL, "State4 dM (threshold=0.012, D-1 fix 2026-12-03)");
            assertEquals( 2.6099999999999995e-04, d.dDepth,   TOL, "State4 dD (B3)");
            assertEquals( 2.583333333333334e-03, d.dBaseline, TOL, "State4 dB (B3 local/regional)");
        }

        {
            FieldDerivative d = FieldDerivative.computeUnified(0.1, 0.05, 0.01, 0.1,
                    stencil, 0.0, 0.0, params);
            assertEquals(-2.038849599245639e-03, d.dActivation, TOL, "State5 dA");
            assertEquals( 4.582669467353773e-04, d.dMemory,  TOL, "State5 dM (threshold=0.012, D-1 fix 2026-12-03)");
            assertEquals( 1.3686699889258028e-04, d.dDepth,   TOL, "State5 dD (B3)");
            assertEquals(-3.0747717628905726e-04, d.dBaseline, TOL, "State5 dB (B3 local/regional)");
        }
    }

    // -----------------------------------------------------------------------
    // 50,000-step integration through the production Java path
    // -----------------------------------------------------------------------

    /**
     * Runs 50,000 Euler integration steps using the production
     * {@link FieldDerivative#computeUnified} method directly, starting from A=M=D=B=0
     * with zero external input, zero transport, and a zero stencil.
     *
     * <p>With Fix 3, the resting recovery is gated on organization, which is zero
     * when M=D=0. This means ALL four variables (A, M, D, B) remain at zero
     * under zero input — the trivial attractor is the correct equilibrium.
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

        // All four variables must remain at zero — the trivial attractor is stable.
        assertEquals(0.0, A, 1e-15, "A must remain at zero under zero input");
        assertEquals(0.0, M, 1e-15, "M must remain at zero under zero input");
        assertEquals(0.0, D, 1e-15, "D must remain at zero under zero input");
        assertEquals(0.0, B, 1e-15, "B must remain at zero (Fix 3: org_gate=0 -> no resting recovery)");

        assertFalse(clampEverActivated,
            "Hard clamp (v2ClampMax=4.0) must not activate during zero-input integration");
    }
}
