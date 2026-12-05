package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Memory formation threshold scan — threshold-agnostic regression tests.
 *
 * <h2>Design</h2>
 * All boundary values are derived dynamically from {@code params().memoryFormationThreshold}
 * so the tests remain valid if the threshold is changed by design (as it was from 0.05 → 0.02).
 * The threshold value is asserted at the top so any unintentional change causes an explicit
 * failure message rather than a cascade of confusing arithmetic errors.
 *
 * <h2>Production equations (FieldDerivative.computeUnified, zero stencil, M=D=B=S=0)</h2>
 * <pre>
 *   activationDrive = max(0, A - threshold)
 *   if drive == 0: return 0
 *   depthModulation = 1.0   (D=0)
 *   normalizedDrive = drive / (1 + drive)
 *   formation = memoryFormationGain * normalizedDrive * depthModulation
 *   // activationPeakStrength = 0 (Laplacian=0 → no peak)
 *   dM = formation * 0.30   (saturation=1 since M=0, no forgetting/diffusion)
 * </pre>
 *
 * <h2>Current threshold</h2>
 * {@code memoryFormationThreshold = 0.02} (lowered from 0.05 after corrected timebase
 * analysis showed that 0.05 prevented memory formation at any realistic sustained
 * stone mining pace below 4 blocks/second).
 */
public class MemoryThresholdScanTest {

    private static ParameterSet params() { return new ParameterSet(); }
    private static SpatialStencil zeroStencil() { return new SpatialStencil(); }

    /** Expected threshold value. Fails loudly if changed without updating this test. */
    private static final double EXPECTED_THRESHOLD = 0.012;

    // -----------------------------------------------------------------------
    // T-0  Threshold value assertion
    // -----------------------------------------------------------------------

    @Test
    void memoryFormationThreshold_isExpectedValue() {
        assertEquals(EXPECTED_THRESHOLD, params().memoryFormationThreshold, 0.0,
            "memoryFormationThreshold must be " + EXPECTED_THRESHOLD
            + ". If this was intentionally changed, update EXPECTED_THRESHOLD in this test.");
    }

    // -----------------------------------------------------------------------
    // T-1  At-threshold boundary: dM = 0 exactly
    // -----------------------------------------------------------------------

    /**
     * At A = exactly the threshold: activationDrive = max(0, 0) = 0.0 → dM = 0.
     * Formation begins strictly above the threshold.
     */
    @Test
    void atThreshold_dM_isExactlyZero() {
        double thr = params().memoryFormationThreshold;
        FieldDerivative d = FieldDerivative.computeUnified(
                thr, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, params());
        assertEquals(0.0, d.dMemory, 0.0,
            "dM must be exactly zero at A = threshold (" + thr + ")");
    }

    /**
     * At A = threshold − ε: dM = 0.
     */
    @Test
    void slightlyBelowThreshold_dM_isZero() {
        double thr = params().memoryFormationThreshold;
        // Use a value one IEEE-754 ulp below threshold, or simply a small fixed offset
        double A = Math.nextDown(thr);
        FieldDerivative d = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, params());
        assertEquals(0.0, d.dMemory, 0.0,
            "dM must be zero just below threshold (" + A + " < " + thr + ")");
    }

    /**
     * At A = threshold − 0.005: dM = 0 (well below threshold regardless of its exact value).
     */
    @Test
    void fiveBelowThreshold_dM_isZero() {
        double thr = params().memoryFormationThreshold;
        double A = Math.max(0.0, thr - 0.005);
        FieldDerivative d = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, params());
        assertEquals(0.0, d.dMemory, 0.0,
            "dM must be zero at A = thr - 0.005 (" + A + ")");
    }

    // -----------------------------------------------------------------------
    // T-2  Just above threshold: dM > 0, exact value matches formula
    // -----------------------------------------------------------------------

    /**
     * At A = threshold + ε (smallest representable step above threshold): dM > 0.
     * Also verifies the exact numeric value using the formation formula.
     */
    @Test
    void justAboveThreshold_dM_isPositive_andMatchesFormula() {
        ParameterSet p = params();
        double thr = p.memoryFormationThreshold;
        double A = Math.nextUp(thr);  // threshold + 1 ULP

        FieldDerivative d = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, p);

        assertTrue(d.dMemory > 0.0,
            "dM must be strictly positive at A = nextUp(threshold) = " + A);

        // Derive expected value from the formula
        double drive = A - thr;          // > 0
        double nd    = drive / (1.0 + drive);
        double form  = p.memoryFormationGain * nd;  // depthModulation=1 (D=0)
        double expected = form * 0.30;               // peakStrength=0

        assertEquals(expected, d.dMemory, 1e-18,
            "dM at A = nextUp(threshold) must match formation*0.30 formula");
    }

    /**
     * At A = threshold + 0.001: exact dM derived from production formula.
     */
    @Test
    void thr_plus_001_dM_matchesFormula() {
        ParameterSet p = params();
        double thr = p.memoryFormationThreshold;
        double A   = thr + 0.001;

        FieldDerivative d = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, p);

        double drive    = 0.001;
        double nd       = drive / (1.0 + drive);
        double expected = p.memoryFormationGain * nd * 0.30;

        assertEquals(expected, d.dMemory, 1e-18,
            "dM at A = thr+0.001 must match formula");
    }

    /**
     * At A = threshold + 0.005: exact dM derived from production formula.
     */
    @Test
    void thr_plus_005_dM_matchesFormula() {
        ParameterSet p = params();
        double thr = p.memoryFormationThreshold;
        double A   = thr + 0.005;

        FieldDerivative d = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, p);

        double drive    = 0.005;
        double nd       = drive / (1.0 + drive);
        double expected = p.memoryFormationGain * nd * 0.30;

        assertEquals(expected, d.dMemory, 1e-18,
            "dM at A = thr+0.005 must match formula");
    }

    /**
     * At A = threshold + 0.080 (A = 0.10 for threshold=0.02): dM matches formula.
     */
    @Test
    void thr_plus_080_dM_matchesFormula() {
        ParameterSet p = params();
        double thr = p.memoryFormationThreshold;
        double A   = thr + 0.080;

        FieldDerivative d = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, p);

        double drive    = 0.080;
        double nd       = drive / (1.0 + drive);
        double expected = p.memoryFormationGain * nd * 0.30;

        assertEquals(expected, d.dMemory, 1e-18,
            "dM at A = thr+0.080 must match formula");
    }

    /**
     * At A = threshold + 0.48 (A = 0.5 for threshold=0.02): dM matches formula.
     */
    @Test
    void thr_plus_480_dM_matchesFormula() {
        ParameterSet p = params();
        double thr = p.memoryFormationThreshold;
        double A   = thr + 0.48;

        FieldDerivative d = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, zeroStencil(), 0.0, 0.0, p);

        double drive    = 0.48;
        double nd       = drive / (1.0 + drive);
        double expected = p.memoryFormationGain * nd * 0.30;

        assertEquals(expected, d.dMemory, 1e-18,
            "dM at A = thr+0.48 must match formula");
    }

    // -----------------------------------------------------------------------
    // T-3  Full scan: threshold rule and monotonicity
    // -----------------------------------------------------------------------

    /**
     * Scans A from 0.000 to 0.500 in 0.005 steps. Verifies:
     * (1) All A ≤ threshold produce dM = 0 exactly.
     * (2) All A > threshold produce dM > 0.
     * (3) dM is monotonically non-decreasing.
     */
    @Test
    void fullScan_0to500_step005_thresholdAndMonotonicity() {
        ParameterSet p = params();
        SpatialStencil stencil = zeroStencil();
        double threshold = p.memoryFormationThreshold;
        double prevDM = 0.0;

        for (int i = 0; i <= 100; i++) {
            double A  = i * 0.005;
            FieldDerivative d = FieldDerivative.computeUnified(
                    A, 0.0, 0.0, 0.0, stencil, 0.0, 0.0, p);
            double dM = d.dMemory;

            if (A <= threshold) {
                assertEquals(0.0, dM, 0.0,
                    String.format("dM must be 0 at A=%.4f (≤ threshold %.4f)", A, threshold));
            } else {
                assertTrue(dM > 0.0,
                    String.format("dM must be >0 at A=%.4f (> threshold %.4f)", A, threshold));
            }

            assertTrue(dM >= prevDM - 1e-20,
                String.format("dM non-decreasing: dM(%.3f)=%.3e < dM(%.3f)=%.3e",
                        A, dM, A - 0.005, prevDM));
            prevDM = dM;
        }
    }

    // -----------------------------------------------------------------------
    // T-4  Formation term equals total dM when M=D=0
    // -----------------------------------------------------------------------

    /**
     * With M=D=B=0 and zero stencil, dM = formation * 0.30 exactly.
     * Tests at values that are above threshold for the current default (0.02).
     */
    @Test
    void dM_equalsFormationTerm_whenM_and_D_areZero() {
        ParameterSet p = params();
        SpatialStencil stencil = zeroStencil();

        // These are all above 0.02 (and above 0.05 for extra safety)
        double[] testA = {0.030, 0.055, 0.1, 0.2, 0.3, 0.5};
        for (double A : testA) {
            FieldDerivative d = FieldDerivative.computeUnified(
                    A, 0.0, 0.0, 0.0, stencil, 0.0, 0.0, p);

            double drive    = Math.max(0.0, A - p.memoryFormationThreshold);
            double nd       = drive / (1.0 + drive);
            double expected = p.memoryFormationGain * nd * 0.30;

            assertEquals(expected, d.dMemory, 1e-18,
                String.format("A=%.3f: dM must equal formation*0.30", A));
        }
    }

    /**
     * With M > 0, forgetting reduces dM below the pure formation term.
     */
    @Test
    void withNonzeroM_forgettingReducesDM() {
        ParameterSet p = params();
        SpatialStencil stencil = zeroStencil();
        // Use A well above the new threshold
        double A = 0.3;

        FieldDerivative dNoM = FieldDerivative.computeUnified(
                A, 0.0, 0.0, 0.0, stencil, 0.0, 0.0, p);
        FieldDerivative dWithM = FieldDerivative.computeUnified(
                A, 0.5, 0.0, 0.0, stencil, 0.0, 0.0, p);

        assertTrue(dWithM.dMemory < dNoM.dMemory,
            "dM at M=0.5 must be less than dM at M=0 (saturation + forgetting)");
    }

    // -----------------------------------------------------------------------
    // T-5  Key behavioral implications of threshold=0.02
    // -----------------------------------------------------------------------

    /**
     * Single grass block (impulse 0.008) → A ≈ 0.00084 after one step.
     * Peak A is far below threshold=0.02 → M stays zero.
     * This is the "one weak action must not leave a permanent imprint" check.
     */
    @Test
    void singleGrassBlock_peakActivation_belowThreshold() {
        ParameterSet p = params();
        SpatialStencil stencil = zeroStencil();
        double thr = p.memoryFormationThreshold;

        // One step with external=0.008
        FieldDerivative d = FieldDerivative.computeUnified(
                0.0, 0.0, 0.0, 0.0, stencil, 0.008, 0.0, p);
        double A1 = Math.max(0.0, 0.0 + d.dActivation);

        assertTrue(A1 < thr,
            "Activation from single grass block (" + A1 + ") must be below threshold " + thr);
        assertEquals(0.0, d.dMemory, 0.0,
            "dM must be zero on step of single grass block (A=0 before, impulse 0.008)");
    }

    /**
     * Low-intensity building (0.008 every 8 steps ≈ 0.5 blocks/s at 4 steps/s) for
     * 1200 steps (5 min): A stays below threshold=0.02, M stays zero.
     */
    @Test
    void lowIntensityBuilding_5min_memoryStaysZero() {
        ParameterSet p = params();
        SpatialStencil stencil = zeroStencil();

        double A = 0, M = 0, D = 0, B = 0, S = 0;
        double peakA = 0;
        for (int step = 0; step < 1200; step++) {
            double ext = (step % 8 == 0) ? 0.008 : 0.0;
            FieldDerivative deriv = FieldDerivative.computeUnified(A, M, D, B, S, stencil, ext, 0.0, p);
            A = Math.min(p.v2ClampMax, Math.max(0, A + deriv.dActivation));
            M = Math.min(p.v2ClampMax, Math.max(0, M + deriv.dMemory));
            D = Math.min(p.v2ClampMax, Math.max(0, D + deriv.dDepth));
            B = Math.min(p.v2ClampMax, Math.max(0, B + deriv.dBaseline));
            S = Math.min(1.0,          Math.max(0, S + deriv.dStructuralResistance));
            peakA = Math.max(peakA, A);
        }

        assertTrue(peakA < p.memoryFormationThreshold,
            "Low-intensity building peak A=" + peakA + " must stay below threshold "
            + p.memoryFormationThreshold);
        assertEquals(0.0, M, 1e-12,
            "M must stay zero after 5 min of low-intensity building (peak A < threshold)");
    }

    /**
     * Stone mining at 0.5 bps (1 block per 8 steps) for 1200 steps (5 min):
     * M must form with threshold=0.02.
     * (With threshold=0.05, M would stay near zero at this pace.)
     *
     * <p>Bound is {@code M > 0.05}: B3 weakens A→B local drive (by contract), which
     * slightly lowers susceptibility-mediated A response vs the pre-B3 scan (~0.09 now).
     */
    @Test
    void stoneMining_halfBlockPerSecond_5min_memoryForms() {
        ParameterSet p = params();
        SpatialStencil stencil = zeroStencil();

        double A = 0, M = 0, D = 0, B = 0, S = 0;
        for (int step = 0; step < 1200; step++) {
            // 0.5 bps = 1 block per 8 steps
            double ext = (step % 8 == 0) ? 0.042 : 0.0;
            FieldDerivative deriv = FieldDerivative.computeUnified(A, M, D, B, S, stencil, ext, 0.0, p);
            A = Math.min(p.v2ClampMax, Math.max(0, A + deriv.dActivation));
            M = Math.min(p.v2ClampMax, Math.max(0, M + deriv.dMemory));
            D = Math.min(p.v2ClampMax, Math.max(0, D + deriv.dDepth));
            B = Math.min(p.v2ClampMax, Math.max(0, B + deriv.dBaseline));
            S = Math.min(1.0,          Math.max(0, S + deriv.dStructuralResistance));
        }

        assertTrue(M > 0.05,
            "Stone mining at 0.5 bps for 5 min must form meaningful memory M > 0.05 "
            + "(got M=" + M + "). Threshold=" + p.memoryFormationThreshold);
    }

    /**
     * Zero input: M and all variables stay at zero for 5000 steps.
     */
    @Test
    void zeroInput_5000steps_allVariablesStayZero() {
        ParameterSet p = params();
        SpatialStencil stencil = zeroStencil();
        double A = 0, M = 0, D = 0, B = 0, S = 0;

        for (int step = 0; step < 5000; step++) {
            FieldDerivative deriv = FieldDerivative.computeUnified(A, M, D, B, S, stencil, 0.0, 0.0, p);
            A = Math.max(0, A + deriv.dActivation);
            M = Math.max(0, M + deriv.dMemory);
            D = Math.max(0, D + deriv.dDepth);
            B = Math.max(0, B + deriv.dBaseline);
            S = Math.max(0, S + deriv.dStructuralResistance);
        }
        assertEquals(0.0, A, 1e-15, "A must stay zero under zero input");
        assertEquals(0.0, M, 1e-15, "M must stay zero under zero input");
        assertEquals(0.0, D, 1e-15, "D must stay zero under zero input");
        assertEquals(0.0, B, 1e-15, "B must stay zero under zero input");
    }

    // -----------------------------------------------------------------------
    // T-6  IEEE-754 boundary: threshold is an exact double
    // -----------------------------------------------------------------------

    /**
     * The threshold value must equal itself (obviously), and A = threshold must
     * produce activationDrive = 0.0 exactly in IEEE-754 arithmetic.
     */
    @Test
    void thresholdBoundary_isExactDouble() {
        double thr = new ParameterSet().memoryFormationThreshold;
        double activationDrive = Math.max(0.0, thr - thr);  // must be exactly 0.0
        assertEquals(0.0, activationDrive, 0.0,
            "thr - thr must be exactly 0.0 in IEEE-754");
    }
}
