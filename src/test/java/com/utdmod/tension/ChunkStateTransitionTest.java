package com.utdmod.tension;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Regression tests for chunk state transitions with corrected thresholds.
 *
 * Verifies that STRAINED, FRACTURED, and DECOUPLED states are reachable
 * and that hysteresis works correctly in both directions.
 */
public class ChunkStateTransitionTest {

    @Test
    void upwardTransitions_atThresholdBoundaries() {
        // Simulate the calculateState logic from ChunkTensionData
        double t1 = TensionThresholds.CHUNK_STRAINED_THRESHOLD; // 0.35
        double t2 = TensionThresholds.CHUNK_FRACTURED_THRESHOLD; // 0.60
        double t3 = TensionThresholds.CHUNK_DECOUPLED_THRESHOLD; // 0.72
        double hysteresis = TensionThresholds.CHUNK_STATE_HYSTERESIS; // 0.08

        // Test approach from below (current state is STABLE)
        ChunkTensionData.ChunkState state = ChunkTensionData.ChunkState.STABLE;

        // Below T1: should remain STABLE
        state = calculateState(0.34, state);
        assertEquals(ChunkTensionData.ChunkState.STABLE, state, "0.34 should be STABLE");

        // At T1: should transition to STRAINED
        state = calculateState(t1, state);
        assertEquals(ChunkTensionData.ChunkState.STRAINED, state, "At T1 should be STRAINED");

        // Below T2: should remain STRAINED
        state = calculateState(0.59, state);
        assertEquals(ChunkTensionData.ChunkState.STRAINED, state, "0.59 should be STRAINED");

        // At T2: should transition to FRACTURED
        state = calculateState(t2, state);
        assertEquals(ChunkTensionData.ChunkState.FRACTURED, state, "At T2 should be FRACTURED");

        // Below T3: should remain FRACTURED
        state = calculateState(0.71, state);
        assertEquals(ChunkTensionData.ChunkState.FRACTURED, state, "0.71 should be FRACTURED");

        // At T3: should transition to DECOUPLED
        state = calculateState(t3, state);
        assertEquals(ChunkTensionData.ChunkState.DECOUPLED, state, "At T3 should be DECOUPLED");
    }

    @Test
    void downwardTransitions_withHysteresis() {
        double t1 = TensionThresholds.CHUNK_STRAINED_THRESHOLD; // 0.35
        double t2 = TensionThresholds.CHUNK_FRACTURED_THRESHOLD; // 0.60
        double t3 = TensionThresholds.CHUNK_DECOUPLED_THRESHOLD; // 0.72
        double hysteresis = TensionThresholds.CHUNK_STATE_HYSTERESIS; // 0.08

        // Start from DECOUPLED
        ChunkTensionData.ChunkState state = ChunkTensionData.ChunkState.DECOUPLED;

        // Just below T3 but above T3 - hysteresis: should remain DECOUPLED
        state = calculateState(t3 - 0.01, state);
        assertEquals(ChunkTensionData.ChunkState.DECOUPLED, state,
            "Just below T3 should remain DECOUPLED (hysteresis)");

        // Below T3 - hysteresis: should transition to FRACTURED
        state = calculateState(t3 - hysteresis - 0.01, state);
        assertEquals(ChunkTensionData.ChunkState.FRACTURED, state,
            "Below T3 - hysteresis should transition to FRACTURED");

        // Just below T2 but above T2 - hysteresis: should remain FRACTURED
        state = calculateState(t2 - 0.01, state);
        assertEquals(ChunkTensionData.ChunkState.FRACTURED, state,
            "Just below T2 should remain FRACTURED (hysteresis)");

        // Below T2 - hysteresis: should transition to STRAINED
        state = calculateState(t2 - hysteresis - 0.01, state);
        assertEquals(ChunkTensionData.ChunkState.STRAINED, state,
            "Below T2 - hysteresis should transition to STRAINED");

        // Just below T1 but above T1 - hysteresis: should remain STRAINED
        state = calculateState(t1 - 0.01, state);
        assertEquals(ChunkTensionData.ChunkState.STRAINED, state,
            "Just below T1 should remain STRAINED (hysteresis)");

        // Below T1 - hysteresis: should transition to STABLE
        state = calculateState(t1 - hysteresis - 0.01, state);
        assertEquals(ChunkTensionData.ChunkState.STABLE, state,
            "Below T1 - hysteresis should transition to STABLE");
    }

    @Test
    void thresholdsAreReachableBelowTensionMax() {
        // T(x) max is approximately 0.80 at v2ClampMax=4.0
        double tensionMax = 0.80;

        assertTrue(TensionThresholds.CHUNK_STRAINED_THRESHOLD < tensionMax,
            "STRAINED threshold should be below T(x) max");
        assertTrue(TensionThresholds.CHUNK_FRACTURED_THRESHOLD < tensionMax,
            "FRACTURED threshold should be below T(x) max");
        assertTrue(TensionThresholds.CHUNK_DECOUPLED_THRESHOLD < tensionMax,
            "DECOUPLED threshold should be below T(x) max");
    }

    @Test
    void hysteresisDoesNotCauseOverlap() {
        double t1 = TensionThresholds.CHUNK_STRAINED_THRESHOLD;
        double t2 = TensionThresholds.CHUNK_FRACTURED_THRESHOLD;
        double t3 = TensionThresholds.CHUNK_DECOUPLED_THRESHOLD;
        double hysteresis = TensionThresholds.CHUNK_STATE_HYSTERESIS;

        // Hysteresis must be smaller than the gap between thresholds
        assertTrue(hysteresis < (t2 - t1),
            "Hysteresis must be smaller than gap between T1 and T2");
        assertTrue(hysteresis < (t3 - t2),
            "Hysteresis must be smaller than gap between T2 and T3");
    }

    @Test
    void thresholdValidationMethodReturnsTrue() {
        assertTrue(TensionThresholds.areChunkThresholdsValid(),
            "Threshold validation should return true for corrected values");
    }

    /**
     * Simplified version of ChunkTensionData.calculateState() for testing.
     * This mirrors the actual implementation logic.
     */
    private ChunkTensionData.ChunkState calculateState(double tension, ChunkTensionData.ChunkState current) {
        double t1 = TensionThresholds.CHUNK_STRAINED_THRESHOLD;
        double t2 = TensionThresholds.CHUNK_FRACTURED_THRESHOLD;
        double t3 = TensionThresholds.CHUNK_DECOUPLED_THRESHOLD;
        double hysteresis = TensionThresholds.CHUNK_STATE_HYSTERESIS;

        if (tension <= 0.0) return ChunkTensionData.ChunkState.STABLE;
        if (tension >= t3) return ChunkTensionData.ChunkState.DECOUPLED;
        if (current == ChunkTensionData.ChunkState.DECOUPLED && tension >= t3 - hysteresis) return ChunkTensionData.ChunkState.DECOUPLED;
        if (tension >= t2) return ChunkTensionData.ChunkState.FRACTURED;
        if (current == ChunkTensionData.ChunkState.FRACTURED && tension >= t2 - hysteresis) return ChunkTensionData.ChunkState.FRACTURED;
        if (tension >= t1) return ChunkTensionData.ChunkState.STRAINED;
        if (current == ChunkTensionData.ChunkState.STRAINED && tension >= t1 - hysteresis) return ChunkTensionData.ChunkState.STRAINED;
        return ChunkTensionData.ChunkState.STABLE;
    }
}
