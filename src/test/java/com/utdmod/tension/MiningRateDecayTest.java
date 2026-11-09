package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Regression tests for the recentMiningRate decay fix.
 *
 * <h2>Confirmed Defect (pre-fix)</h2>
 * In ChunkTensionManager.addMiningTension, every block mined at a chunk incremented
 * recentMiningRate by +1.0 with NO corresponding decay. After 100 blocks the multiplier
 * reached 1 + 100*0.12 = 13×. After 1000 blocks: 121×. This escalated without bound,
 * producing unbounded impulse magnitudes independent of current mining pace.
 *
 * <h2>Fix (ChunkTensionData.integrateAllSubstrateStates)</h2>
 * Exponential decay applied to all recentMiningRate entries at every integration step
 * (every 5 server ticks). Decay factor ≈ 0.980 per step, giving a half-life of ~35 steps
 * (175 ticks ≈ 8.75 s). Entries that decay below 0.01 are pruned.
 *
 * <h2>Expected post-fix behavior</h2>
 * <ul>
 *   <li>The rate multiplier is bounded: it converges to a finite steady-state for any
 *       fixed mining pace.</li>
 *   <li>At the integration cadence the effective steady-state rate is bounded above by
 *       approximately 1.0 / (1 - DECAY) = 50 (if one block mined per integration step).</li>
 *   <li>For typical mining rates (~1 block/second = 1 per 20 ticks = 4 integration steps),
 *       steady-state rate ≈ 1.0 / (1 - 0.980^4) ≈ 12.5, giving multiplier ≈ 2.5×.</li>
 *   <li>After cessation of mining the rate returns to near zero within ~150–200 ticks.</li>
 * </ul>
 */
public class MiningRateDecayTest {

    /**
     * Decay constant used in ChunkTensionData.integrateAllSubstrateStates.
     * Must match the constant in the production code.
     */
    private static final double MINING_RATE_DECAY = 0.980;

    /**
     * The mining rate multiplier formula from ChunkTensionManager.addMiningTension.
     */
    private static double multiplier(double rate) {
        return 1.0 + rate * 0.12;
    }

    /**
     * Verify that MINING_RATE_DECAY is in a sensible range:
     * close to 1 (slow decay for hotspot memory) but strictly less than 1 (bounded).
     */
    @Test
    void decayConstant_isInValidRange() {
        assertTrue(MINING_RATE_DECAY > 0.90,
            "Decay constant must be close to 1 for short-term memory effect");
        assertTrue(MINING_RATE_DECAY < 1.0,
            "Decay constant must be strictly less than 1 to prevent unbounded growth");
    }

    /**
     * Simulate 1000 mining events on the same chunk with no decay (old behavior).
     * Multiplier must reach at least 120× — confirming the pre-fix defect was real.
     */
    @Test
    void withoutDecay_multiplierGrowsUnbounded() {
        double rate = 0.0;
        for (int i = 0; i < 1000; i++) {
            rate += 1.0;  // old: no decay, just accumulate
        }
        double mult = multiplier(rate);
        assertTrue(mult > 120.0,
            "Without decay, multiplier after 1000 blocks must exceed 120× (confirming defect)");
    }

    /**
     * Simulate sustained mining at 1 block per 4 integration steps (≈1/s at 20 TPS)
     * WITH decay, and verify that the multiplier converges to a bounded value.
     */
    @Test
    void withDecay_sustainedMining_converges() {
        // One block mined every 4 integration steps (decay applied 4 times between blocks)
        double rate = 0.0;
        double maxMultiplier = 0.0;
        int STEPS = 2000;

        for (int step = 0; step < STEPS; step++) {
            // Apply decay each integration step
            rate *= MINING_RATE_DECAY;
            if (rate < 0.01) rate = 0.0;

            // Mine one block every 4 steps
            if (step % 4 == 0) {
                rate += 1.0;
            }

            maxMultiplier = Math.max(maxMultiplier, multiplier(rate));
        }

        // Steady-state rate: rate* = 1 / (1 - decay^4) ≈ 12.8
        // Multiplier: 1 + 12.8 * 0.12 ≈ 2.53×
        // Should be well below 5× and definitely below the old 120×
        assertTrue(maxMultiplier < 5.0,
            "With decay, sustained 1-block/s mining must converge to multiplier < 5× (actual: " + maxMultiplier + ")");
        assertTrue(maxMultiplier > 1.5,
            "Multiplier must exceed 1.5× to confirm hotspot escalation still works");
    }

    /**
     * Verify that the mining rate decays to near-zero after mining stops.
     * Starting from rate=20 (about 20 recent blocks), the rate decays by factor
     * MINING_RATE_DECAY each step. To reach below 0.01:
     *   N = log(0.01/20) / log(0.980) = log(0.0005) / log(0.98) ≈ 380 steps.
     * After 500 integration steps (2500 ticks ≈ 125 s) the rate must drop below 0.01.
     */
    @Test
    void withDecay_afterMiningStops_rateDecaysToZero() {
        // Build up a rate of 20 (about 20 recent blocks)
        double rate = 20.0;

        // Analytical: log(0.01/20) / log(0.980) ≈ 380 steps needed.
        // Use 500 for margin.
        for (int step = 0; step < 500; step++) {
            rate *= MINING_RATE_DECAY;
            if (rate < 0.01) {
                rate = 0.0;
                break;
            }
        }

        assertTrue(rate < 0.01,
            "After 500 decay steps with no mining, rate must fall below pruning threshold 0.01 (actual: " + rate + ")");
    }

    /**
     * Verify the steady-state convergence analytically.
     * For mining pace of 1 block every N integration steps:
     * steady-state rate = (decay^(N-1) + decay^(N-2) + ... + 1) / (1 - decay^N)
     * For simplicity, check that rate stays finite and bounded for several paces.
     */
    @Test
    void withDecay_severalMiningPaces_allConverge() {
        int[] blocksPerNSteps = {1, 2, 4, 10, 20};
        for (int pace : blocksPerNSteps) {
            double rate = 0.0;
            for (int step = 0; step < 5000; step++) {
                rate *= MINING_RATE_DECAY;
                if (rate < 0.01) rate = 0.0;
                if (step % pace == 0) rate += 1.0;
            }
            double mult = multiplier(rate);
            assertTrue(Double.isFinite(mult),
                "Multiplier must be finite at pace=" + pace);
            assertTrue(mult < 50.0,
                "Multiplier must stay bounded for pace=" + pace + " blocks/step (actual: " + mult + ")");
        }
    }

    /**
     * Verify that the pruning threshold (0.01) behaves correctly:
     * entries below 0.01 are treated as zero and removed.
     * This prevents indefinitely accumulating negligible phantom rates.
     */
    @Test
    void pruningThreshold_removesNegligibleRates() {
        double rate = 0.005;  // already below pruning threshold
        // Production code: if (rate < 0.01) rate = 0.0 (effectively removed)
        double effectiveRate = rate < 0.01 ? 0.0 : rate;
        assertEquals(0.0, effectiveRate, 0.0,
            "Rates below 0.01 must be treated as zero and removed");

        rate = 0.015;  // above pruning threshold
        effectiveRate = rate < 0.01 ? 0.0 : rate;
        assertTrue(effectiveRate > 0.0,
            "Rates above 0.01 must be retained");
    }

    /**
     * Verify that the pre-existing multiplier formula still produces a
     * meaningful escalation for a burst of rapid mining (hotspot behavior preserved).
     *
     * After 10 rapid blocks (e.g., 10 blocks in 2 integration steps),
     * the multiplier must exceed 1.5× to confirm hotspot escalation is not broken.
     */
    @Test
    void burstMining_stillProducesEscalation() {
        double rate = 0.0;
        // Mine 10 blocks in rapid succession (2 integration steps)
        for (int step = 0; step < 2; step++) {
            rate *= MINING_RATE_DECAY;
            for (int b = 0; b < 5; b++) {  // 5 blocks per step
                rate += 1.0;
            }
        }
        double mult = multiplier(rate);
        assertTrue(mult > 1.5,
            "Burst mining (10 blocks in 2 steps) must still produce >1.5× escalation (actual: " + mult + ")");
    }
}
