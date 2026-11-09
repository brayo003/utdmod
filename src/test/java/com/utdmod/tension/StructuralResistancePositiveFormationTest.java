package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Production-path proof that elevated Structural Resistance (S &gt; 0.5) can form under
 * stable qualifying drive via {@link SubstrateState#applyUnifiedFieldStep}.
 *
 * <p>Parameter overrides (documented):
 * <ul>
 *   <li>{@code sStabilityQualificationSeconds=5}, {@code sStabilityRampSeconds=5} — shortens
 *       wall-clock of the 120s/180s production qualification window for a unit test; does not
 *       change {@code sBuildGain} or the formation equation.</li>
 *   <li>{@code sRecenterRate=0} during the build phase — isolates formation from the slow 6h
 *       recenter so the sign of the build term is observable in a short run.</li>
 * </ul>
 * Production {@code sBuildGain=0.0015} is retained.
 */
public class StructuralResistancePositiveFormationTest {

    private static ParameterSet formationParams() {
        ParameterSet params = new ParameterSet();
        // Documented test-only timing compression; keep production sBuildGain.
        params.sStabilityQualificationSeconds = 5.0;
        params.sStabilityRampSeconds = 5.0;
        params.sRecenterRate = 0.0;
        return params;
    }

    /**
     * Hold A/M/D in the stable band without large impulses that would trip burst/impulse damage.
     * Timers and S evolve via the production Euler path.
     */
    private static void holdStableDrive(SubstrateState state, ParameterSet params, double a, double m, double d) {
        SpatialStencil stencil = new SpatialStencil();
        state.restoreFromPersistence(
            a, m, 0.0, d, state.getBaseline(),
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            state.getStructuralResistance(),
            state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
            state.getActivationExposure(), state.getFlowExposure());
        // Sub-threshold continuous drive keeps burst EWMA low (impulse &lt; sImpulseThreshold).
        state.applyUnifiedFieldStep(0.02, 0.0, stencil, params);
    }

    @Test
    void sStartsAtNeutral() {
        SubstrateState state = new SubstrateState();
        assertEquals(0.5, state.getStructuralResistance(), 1e-12);
    }

    @Test
    void sharpImpulseLowersSFromNeutral() {
        ParameterSet params = new ParameterSet();
        params.sRecenterRate = 0.0;
        params.sBuildGain = 0.0; // isolate damage path
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        assertEquals(0.5, state.getStructuralResistance(), 1e-12);
        state.applyUnifiedFieldStep(0.25, 0.0, stencil, params);
        assertTrue(state.getStructuralResistance() < 0.5 - 1e-4,
            "Sharp impulse must lower S below neutral: S=" + state.getStructuralResistance());
        assertTrue(Double.isFinite(state.getStructuralResistance()));
    }

    @Test
    void stableQualifyingDriveRaisesSAboveNeutral() {
        ParameterSet params = formationParams();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        // Seed M/D above sStable* minima; A in [sStableActivationMin, max]. S starts at 0.5.
        state.restoreFromPersistence(0.20, 0.15, 0.0, 0.12, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);

        double s0 = state.getStructuralResistance();
        assertEquals(0.5, s0, 1e-12);

        // 5s qualify + 5s ramp + extra build time (dt=0.25 → 4 steps/s).
        for (int i = 0; i < 200; i++) {
            holdStableDrive(state, params, 0.20, Math.max(0.15, state.getMemory()),
                Math.max(0.12, state.getFieldDepth()));
        }

        double sFinal = state.getStructuralResistance();
        assertTrue(sFinal > 0.5 + 1e-4,
            "Stable qualifying drive must raise S above neutral on production path: S=" + sFinal);
        assertTrue(sFinal <= 1.0);
        assertTrue(Double.isFinite(sFinal));
        assertTrue(Double.isFinite(state.getActivation()));
        assertTrue(Double.isFinite(state.getMemory()));
        assertTrue(Double.isFinite(state.getFieldDepth()));
        assertTrue(state.getStabilityTimerSeconds() >= params.sStabilityQualificationSeconds,
            "Stability timer should have qualified");
    }

    @Test
    void mAndDAloneCannotFalselySatisfyFormationGate() {
        ParameterSet params = formationParams();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        // High M/D but A=0 → not stable.
        state.restoreFromPersistence(0.0, 0.40, 0.0, 0.30, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);

        for (int i = 0; i < 400; i++) {
            state.restoreFromPersistence(0.0, 0.40, 0.0, 0.30, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, state.getStructuralResistance(),
                state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }

        assertTrue(state.getStructuralResistance() <= 0.5 + 1e-6,
            "M/D without A must not raise S above neutral: S=" + state.getStructuralResistance());
        assertEquals(0.0, state.getStabilityTimerSeconds(), 1e-12);
    }

    @Test
    void burstActivityInhibitsStableFormation() {
        ParameterSet params = formationParams();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(0.20, 0.15, 0.0, 0.12, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5);

        // Large impulses each step → burst EWMA above threshold → stability timer resets.
        for (int i = 0; i < 200; i++) {
            state.restoreFromPersistence(0.20, 0.15, 0.0, 0.12, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0, state.getStructuralResistance(),
                state.getMemoryTimerSeconds(), state.getStabilityTimerSeconds(), state.getBurstEwma(),
                state.getActivationExposure(), state.getFlowExposure());
            state.applyUnifiedFieldStep(0.15, 0.0, stencil, params);
        }

        assertTrue(state.getStructuralResistance() <= 0.5 + 1e-4,
            "Burst drive must not form elevated S: S=" + state.getStructuralResistance());
        assertTrue(state.getStabilityTimerSeconds() < params.sStabilityQualificationSeconds,
            "Burst should prevent qualification timer from completing");
    }

    @Test
    void afterInputStopsExistingRecenterOperates() {
        ParameterSet params = formationParams();
        // Restore production-scale recenter for this assertion.
        params.sRecenterRate = new ParameterSet().sRecenterRate;
        // Amplify only recenter observability: use a damaged S and zero build.
        params.sBuildGain = 0.0;
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState state = new SubstrateState();
        state.restoreFromPersistence(0.0, 0.0, 0.0, 0.0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.30);

        double s0 = state.getStructuralResistance();
        for (int i = 0; i < 500; i++) {
            state.applyUnifiedFieldStep(0.0, 0.0, stencil, params);
        }
        double s1 = state.getStructuralResistance();
        assertTrue(s1 > s0, "Passive recenter must move damaged S toward neutral: " + s0 + " → " + s1);
        assertTrue(s1 < 0.5, "Short run must not overshoot neutral with production recenter rate");
        assertTrue(s1 >= 0.0 && s1 <= 1.0);
    }
}
