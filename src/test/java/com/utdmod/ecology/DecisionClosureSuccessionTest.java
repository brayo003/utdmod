package com.utdmod.ecology;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.utdmod.ecology.SuccessionModel.Stage;

/**
 * Decision-closure regressions:
 * <ul>
 *   <li>Decision A — {@code dt} is elapsed physical seconds at 20 TPS ({@code dtTicks / 20}).</li>
 *   <li>Decision B — recovery is gated solely by {@code q(H)}; there is no latency delay.</li>
 *   <li>Decision C — isolated, repeated-recoverable, and sustained/severely degrading disturbance
 *       regimes are distinguished under the corrected timestep.</li>
 * </ul>
 */
class DecisionClosureSuccessionTest {

    private static final double TREE_ENERGY = 1.0 / 6.0;

    @Test
    void timestepIsPhysicalSecondsAt20Tps() {
        SuccessionState state = new SuccessionState();
        state.setHistory(1.0);
        state.setHistoryUpdateTick(0L);

        // 4 ticks at 20 TPS = 0.2 s; H decays as exp(-0.2/90).
        SuccessionModel.update(state, 0.0, 0.0, 4L);
        double expected4 = Math.exp(-0.2 / SuccessionModel.TAU_H);
        assertEquals(expected4, state.history(), 1e-12,
            "4 ticks must map to dt = 0.2 s (physical elapsed time)");

        SuccessionState state16 = new SuccessionState();
        state16.setHistory(1.0);
        state16.setHistoryUpdateTick(0L);
        // 16 ticks at 20 TPS = 0.8 s, the design step observed at the local cadence.
        SuccessionModel.update(state16, 0.0, 0.0, 16L);
        assertEquals(Math.exp(-0.8 / SuccessionModel.TAU_H), state16.history(), 1e-12,
            "16 ticks must map to the design step dt = 0.8 s");

        // The retired 4x convention would have used dt = 0.8 s for 4 ticks; this must not match.
        assertFalse(Math.abs(state.history() - Math.exp(-0.8 / SuccessionModel.TAU_H)) < 1e-3,
            "4 ticks must not be treated as 0.8 s");
    }

    @Test
    void nonPositiveTickGapFallsBackToNominalDt() {
        SuccessionState zeroGap = new SuccessionState();
        zeroGap.setHistory(1.0);
        zeroGap.setHistoryUpdateTick(10L);
        SuccessionModel.update(zeroGap, 0.0, 0.0, 10L);
        assertEquals(Math.exp(-SuccessionModel.NOMINAL_DT / SuccessionModel.TAU_H),
            zeroGap.history(), 1e-12, "equal tick must use nominal fallback");

        SuccessionState backward = new SuccessionState();
        backward.setHistory(1.0);
        backward.setHistoryUpdateTick(10L);
        SuccessionModel.update(backward, 0.0, 0.0, 4L);
        assertEquals(Math.exp(-SuccessionModel.NOMINAL_DT / SuccessionModel.TAU_H),
            backward.history(), 1e-12, "backward tick must use nominal fallback");
    }

    @Test
    void isolatedDisturbanceDoesNotDegradeAndRecovers() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, TREE_ENERGY, 0.0, 1L);
        // A single tree stays below the EARLY_DISTURBANCE threshold (D = 1.0).
        assertTrue(state.stage() == Stage.HEALTHY,
            "an isolated single-tree disturbance must not enter a degradation stage");
        assertTrue(state.degradationProgress() < 1.0);

        // Quiet with full support: H falls below H_q and the unit returns to HEALTHY.
        long tick = 1L;
        while ((state.stage() != Stage.HEALTHY || state.degradationProgress() > 0.0)
                && tick < 4000L) {
            tick += 4L;
            SuccessionModel.update(state, 0.0, 1.0, tick);
        }
        assertEquals(Stage.HEALTHY, state.stage());
        assertEquals(0.0, state.degradationProgress(), 1e-9);
        assertTrue(state.history() < SuccessionModel.H_Q,
            "H must decay below H_q after the isolated impulse");
    }

    @Test
    void repeatedRecoverableDisturbanceReachesEarlyThenRecoversFully() {
        SuccessionState state = new SuccessionState();
        // A short burst of 9 trees reaches EARLY_DISTURBANCE (D >= 1.0) without saturating.
        for (long t = 1L; t <= 9L; t++) {
            SuccessionModel.update(state, TREE_ENERGY, 0.0, t);
        }
        assertTrue(state.stage() == Stage.EARLY_DISTURBANCE
                || state.stage() == Stage.DEGRADED,
            "a short repeated disturbance burst must register as degradation, got " + state.stage());

        long tick = 9L;
        while (state.stage() != Stage.HEALTHY && tick < 6000L) {
            tick += 4L;
            SuccessionModel.update(state, 0.0, 1.0, tick);
        }
        assertEquals(Stage.HEALTHY, state.stage(),
            "repeated but recoverable disturbance must fully recover under sustained support");
        assertEquals(0.0, state.degradationProgress(), 1e-9);
        assertEquals(0.0, state.recoveryProgress(), 1e-9);
    }

    @Test
    void sustainedForestryRateDegradesAndThenRecovers() {
        SuccessionState state = new SuccessionState();
        // 0.14 trees/s at 20 TPS: one tree energy every ~143 ticks (7.15 s).
        long tick = 1L;
        for (int tree = 0; tree < 60; tree++) {
            SuccessionModel.update(state, TREE_ENERGY, 0.0, tick);
            tick += 143L;
        }
        assertTrue(state.stage() == Stage.SEVERELY_DEGRADED
                || state.stage() == Stage.FRACTURED,
            "sustained 0.14 trees/s must drive the unit to severe/fractured degradation, got "
                + state.stage());

        long quietTick = tick;
        while (state.stage() != Stage.HEALTHY && quietTick < tick + 40000L) {
            quietTick += 4L;
            SuccessionModel.update(state, 0.0, 1.0, quietTick);
        }
        assertEquals(Stage.HEALTHY, state.stage(),
            "sustained degradation must be recoverable after disturbance ceases");
        assertEquals(0.0, state.degradationProgress(), 1e-9);
    }
}
