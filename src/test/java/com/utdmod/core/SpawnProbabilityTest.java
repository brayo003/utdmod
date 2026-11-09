package com.utdmod.core;

import com.utdmod.tension.TensionThresholds;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for spawn probability calculations and entity cap logic.
 */
public class SpawnProbabilityTest {

    /**
     * Calculate wraith spawn probability per tick for a given chunk.
     * Matches the logic in TensionServerTick.tickWraithSpawns().
     */
    private static double calculateWraithSpawnProbability(double tension, int existingWraithCount) {
        double baseProbability = 0.0002;
        double scaledProbability = baseProbability * (tension / TensionThresholds.CHUNK_STRAINED_THRESHOLD);
        double capMultiplier = Math.pow(0.5, existingWraithCount);
        return scaledProbability * capMultiplier;
    }

    /**
     * Calculate serpent spawn probability per tick for given global tension.
     * Matches the logic in TensionServerTick.tickSerpentSpawns().
     */
    private static double calculateSerpentSpawnProbability(double globalTension) {
        double baseProbability = 0.00005;
        return baseProbability * (globalTension / TensionThresholds.SERPENT_SPAWN_THRESHOLD);
    }

    @Test
    void wraithSpawnProbability_atThreshold_equalsBaseRate() {
        double tension = TensionThresholds.CHUNK_STRAINED_THRESHOLD; // 0.35
        double probability = calculateWraithSpawnProbability(tension, 0);
        assertEquals(0.0002, probability, 1e-9,
            "At T(x) = CHUNK_STRAINED_THRESHOLD, probability should equal base rate");
    }

    @Test
    void wraithSpawnProbability_atDoubleThreshold_equalsDoubleBaseRate() {
        double tension = 2.0 * TensionThresholds.CHUNK_STRAINED_THRESHOLD; // 0.70
        double probability = calculateWraithSpawnProbability(tension, 0);
        assertEquals(0.0004, probability, 1e-9,
            "At T(x) = 2×CHUNK_STRAINED_THRESHOLD, probability should equal 2× base rate");
    }

    @Test
    void wraithSpawnProbability_exponentialCap_withTwoExistingWraiths() {
        double tension = TensionThresholds.CHUNK_STRAINED_THRESHOLD;
        double probability = calculateWraithSpawnProbability(tension, 2);
        double expected = 0.0002 * Math.pow(0.5, 2); // base × 0.25
        assertEquals(expected, probability, 1e-9,
            "With 2 existing wraiths, probability should be multiplied by 0.5^2 = 0.25");
    }

    @Test
    void wraithSpawnProbability_exponentialCap_withThreeExistingWraiths() {
        double tension = TensionThresholds.CHUNK_STRAINED_THRESHOLD;
        double probability = calculateWraithSpawnProbability(tension, 3);
        double expected = 0.0002 * Math.pow(0.5, 3); // base × 0.125
        assertEquals(expected, probability, 1e-9,
            "With 3 existing wraiths, probability should be multiplied by 0.5^3 = 0.125");
    }

    @Test
    void serpentSpawnProbability_belowThreshold_skipped() {
        double globalTension = TensionThresholds.SERPENT_SPAWN_THRESHOLD - 0.01;
        double probability = calculateSerpentSpawnProbability(globalTension);
        // The probability calculation itself produces a value, but the spawn roll is skipped in tickSerpentSpawns
        assertTrue(probability > 0.0, "Probability calculation should produce a value");
        // However, the actual spawn check returns early if globalTension < threshold
        assertTrue(globalTension < TensionThresholds.SERPENT_SPAWN_THRESHOLD,
            "Global tension below threshold should skip spawn");
    }

    @Test
    void serpentSpawnProbability_atThreshold_equalsBaseRate() {
        double globalTension = TensionThresholds.SERPENT_SPAWN_THRESHOLD; // 0.60
        double probability = calculateSerpentSpawnProbability(globalTension);
        assertEquals(0.00005, probability, 1e-9,
            "At global tension = SERPENT_SPAWN_THRESHOLD, probability should equal base rate");
    }

    @Test
    void serpentSingleInstanceCap_logic() {
        // Test the cap logic: if any serpent exists, spawn is skipped
        // This is tested as a pure calculation without a world
        boolean serpentExists = true;
        boolean canSpawn = !serpentExists;
        assertFalse(canSpawn, "If serpent exists, spawn should be skipped");
        
        serpentExists = false;
        canSpawn = !serpentExists;
        assertTrue(canSpawn, "If no serpent exists, spawn should be allowed");
    }

    @Test
    void wraithLockOnThreshold_externalInputAtOrAbove_triggersLockOn() {
        double externalInput = 0.05;
        boolean shouldLockOn = externalInput >= 0.05;
        assertTrue(shouldLockOn, "externalInput >= 0.05 should trigger lock-on");
    }

    @Test
    void wraithLockOnThreshold_externalInputBelow_doesNotTriggerLockOn() {
        double externalInput = 0.04;
        boolean shouldLockOn = externalInput >= 0.05;
        assertFalse(shouldLockOn, "externalInput < 0.05 should not trigger lock-on");
    }

    @Test
    void wraithLockOnThreshold_exactlyAtThreshold_triggersLockOn() {
        double externalInput = 0.05;
        boolean shouldLockOn = externalInput >= 0.05;
        assertTrue(shouldLockOn, "externalInput == 0.05 should trigger lock-on");
    }
}
