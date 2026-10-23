package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for {@link TensionThresholds} contract validation.
 * 
 * Verifies that threshold definitions are consistent with the observation model
 * T(x) = (wA*A' + wM*M' + wD*D') / wSum where A' = A/(1+A), M' = M/(1+M), D' = D/(1+D).
 * 
 * With runtime clamp v2ClampMax = 4.0, the maximum attainable T(x) is approximately 0.80.
 * All thresholds must be below this ceiling to be reachable in normal gameplay.
 */
public class TensionThresholdsTest {

    // -----------------------------------------------------------------------
    // Chunk threshold ordering
    // -----------------------------------------------------------------------

    @Test
    void chunkThresholdsAreStrictlyIncreasing() {
        // The documented contract requires STRAINED < FRACTURED < DECOUPLED
        assertTrue(TensionThresholds.CHUNK_STRAINED_THRESHOLD < TensionThresholds.CHUNK_FRACTURED_THRESHOLD,
            "CHUNK_STRAINED_THRESHOLD must be less than CHUNK_FRACTURED_THRESHOLD");
        assertTrue(TensionThresholds.CHUNK_FRACTURED_THRESHOLD < TensionThresholds.CHUNK_DECOUPLED_THRESHOLD,
            "CHUNK_FRACTURED_THRESHOLD must be less than CHUNK_DECOUPLED_THRESHOLD");
    }

    @Test
    void chunkThresholdsAreWithinReachableRange() {
        // With v2ClampMax = 4.0, maximum attainable T(x) is approximately 0.80
        // All thresholds must be below this ceiling to be reachable
        double attainableCeiling = 0.80;
        assertTrue(TensionThresholds.CHUNK_STRAINED_THRESHOLD < attainableCeiling,
            "CHUNK_STRAINED_THRESHOLD must be below attainable ceiling (~0.80)");
        assertTrue(TensionThresholds.CHUNK_FRACTURED_THRESHOLD < attainableCeiling,
            "CHUNK_FRACTURED_THRESHOLD must be below attainable ceiling (~0.80)");
        assertTrue(TensionThresholds.CHUNK_DECOUPLED_THRESHOLD < attainableCeiling,
            "CHUNK_DECOUPLED_THRESHOLD must be below attainable ceiling (~0.80)");
    }

    @Test
    void chunkThresholdsAreAboveZero() {
        // Thresholds must be positive to be reachable from the ground state (T(x) = 0)
        assertTrue(TensionThresholds.CHUNK_STRAINED_THRESHOLD > 0.0,
            "CHUNK_STRAINED_THRESHOLD must be positive");
        assertTrue(TensionThresholds.CHUNK_FRACTURED_THRESHOLD > 0.0,
            "CHUNK_FRACTURED_THRESHOLD must be positive");
        assertTrue(TensionThresholds.CHUNK_DECOUPLED_THRESHOLD > 0.0,
            "CHUNK_DECOUPLED_THRESHOLD must be positive");
    }

    // -----------------------------------------------------------------------
    // Hysteresis separation
    // -----------------------------------------------------------------------

    @Test
    void hysteresisIsPositive() {
        // Hysteresis must be positive to prevent rapid oscillation
        assertTrue(TensionThresholds.CHUNK_STATE_HYSTERESIS > 0.0,
            "CHUNK_STATE_HYSTERESIS must be positive");
    }

    @Test
    void hysteresisDoesNotOverlapAdjacentThresholds() {
        // Hysteresis must be smaller than the gap between adjacent thresholds
        // to prevent threshold overlap:
        // - Upward: T(x) >= threshold
        // - Downward: T(x) < threshold - hysteresis
        double strainedToFracturedGap = TensionThresholds.CHUNK_FRACTURED_THRESHOLD
            - TensionThresholds.CHUNK_STRAINED_THRESHOLD;
        double fracturedToDecoupledGap = TensionThresholds.CHUNK_DECOUPLED_THRESHOLD
            - TensionThresholds.CHUNK_FRACTURED_THRESHOLD;
        
        assertTrue(TensionThresholds.CHUNK_STATE_HYSTERESIS < strainedToFracturedGap,
            "Hysteresis must be smaller than gap between STRAINED and FRACTURED thresholds");
        assertTrue(TensionThresholds.CHUNK_STATE_HYSTERESIS < fracturedToDecoupledGap,
            "Hysteresis must be smaller than gap between FRACTURED and DECOUPLED thresholds");
    }

    // -----------------------------------------------------------------------
    // Validation method
    // -----------------------------------------------------------------------

    @Test
    void validationMethodReturnsTrueForCurrentThresholds() {
        // The areChunkThresholdsValid() method should return true for the current definitions
        assertTrue(TensionThresholds.areChunkThresholdsValid(),
            "areChunkThresholdsValid() must return true for current threshold definitions");
    }

    // -----------------------------------------------------------------------
    // Contamination thresholds
    // -----------------------------------------------------------------------

    @Test
    void contaminationThresholdsAreOrdered() {
        // Contamination thresholds must be strictly increasing
        assertTrue(TensionThresholds.CONTAMINATION_MEDIUM_THRESHOLD < TensionThresholds.CONTAMINATION_HEAVY_THRESHOLD,
            "CONTAMINATION_MEDIUM_THRESHOLD must be less than CONTAMINATION_HEAVY_THRESHOLD");
    }

    @Test
    void contaminationThresholdsAreWithinValidRange() {
        // Contamination thresholds must be above STRAINED to represent post-strain state
        // The heavy threshold (0.68) exceeds FRACTURED (0.60), which is intentional to
        // represent severe contamination that persists even beyond the fractured state.
        assertTrue(TensionThresholds.CONTAMINATION_MEDIUM_THRESHOLD > TensionThresholds.CHUNK_STRAINED_THRESHOLD,
            "CONTAMINATION_MEDIUM_THRESHOLD must be greater than CHUNK_STRAINED_THRESHOLD");
        assertTrue(TensionThresholds.CONTAMINATION_HEAVY_THRESHOLD > TensionThresholds.CHUNK_STRAINED_THRESHOLD,
            "CONTAMINATION_HEAVY_THRESHOLD must be greater than CHUNK_STRAINED_THRESHOLD");
    }

    // -----------------------------------------------------------------------
    // Decay guard thresholds
    // -----------------------------------------------------------------------

    @Test
    void contaminationDecayClearEqualsStrainedThreshold() {
        // CONTAMINATION_DECAY_CLEAR should align with CHUNK_STRAINED_THRESHOLD
        // so chunks can begin recovery when they return to a calm state
        assertEquals(TensionThresholds.CHUNK_STRAINED_THRESHOLD, TensionThresholds.CONTAMINATION_DECAY_CLEAR, 1e-9,
            "CONTAMINATION_DECAY_CLEAR should equal CHUNK_STRAINED_THRESHOLD");
    }

    @Test
    void contaminationDecayGuardIsAboveDecayClear() {
        // The decay guard should be above the decay clear to prevent
        // premature re-evaluation while tension is still fluctuating
        assertTrue(TensionThresholds.CONTAMINATION_DECAY_GUARD > TensionThresholds.CONTAMINATION_DECAY_CLEAR,
            "CONTAMINATION_DECAY_GUARD must be greater than CONTAMINATION_DECAY_CLEAR");
    }

    // -----------------------------------------------------------------------
    // Specialized thresholds
    // -----------------------------------------------------------------------

    @Test
    void wraithAggressionThresholdIsWithinReachableRange() {
        // Wraith aggression threshold must be reachable
        assertTrue(TensionThresholds.WRAITH_AGGRESSION_THRESHOLD > 0.0,
            "WRAITH_AGGRESSION_THRESHOLD must be positive");
        assertTrue(TensionThresholds.WRAITH_AGGRESSION_THRESHOLD < 0.80,
            "WRAITH_AGGRESSION_THRESHOLD must be below attainable ceiling (~0.80)");
    }

    @Test
    void stormReadinessThresholdIsWithinReachableRange() {
        // Storm readiness threshold must be reachable
        assertTrue(TensionThresholds.STORM_READINESS_THRESHOLD > 0.0,
            "STORM_READINESS_THRESHOLD must be positive");
        assertTrue(TensionThresholds.STORM_READINESS_THRESHOLD < 0.80,
            "STORM_READINESS_THRESHOLD must be below attainable ceiling (~0.80)");
    }

    @Test
    void pruneHighTensionGuardEqualsStrainedThreshold() {
        // PRUNE_HIGH_TENSION_GUARD is documented to equal CHUNK_STRAINED_THRESHOLD
        assertEquals(TensionThresholds.CHUNK_STRAINED_THRESHOLD, TensionThresholds.PRUNE_HIGH_TENSION_GUARD, 1e-9,
            "PRUNE_HIGH_TENSION_GUARD should equal CHUNK_STRAINED_THRESHOLD");
    }
}
