package com.utdmod.environment;

import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Determinism, context sensitivity, order independence and bounds of AWE-1 initialization. */
class EnvironmentalInitializerTest {

    private static final long SEED = 0x5EEDL;

    @Test
    void sameInputsProduceIdenticalState() {
        EnvironmentalState a = EnvironmentalInitializer.initialize(SEED, 4, -7,
            EnvironmentContext.temperate());
        EnvironmentalState b = EnvironmentalInitializer.initialize(SEED, 4, -7,
            EnvironmentContext.temperate());
        assertArrayEquals(a.toArray(), b.toArray(), 0.0);
        assertEquals(a.toString(), b.toString());
    }

    @Test
    void differentChunksDiffer() {
        EnvironmentalState a = EnvironmentalInitializer.initialize(SEED, 0, 0,
            EnvironmentContext.temperate());
        EnvironmentalState b = EnvironmentalInitializer.initialize(SEED, 120, -90,
            EnvironmentContext.temperate());
        assertFalse(java.util.Arrays.equals(a.toArray(), b.toArray()),
            "distinct coordinates must not produce an identical state");
    }

    @Test
    void differentContextsDifferAtTheSameCoordinates() {
        EnvironmentalState fertile = EnvironmentalInitializer.initialize(SEED, 3, 3,
            EnvironmentContext.fertile());
        EnvironmentalState barren = EnvironmentalInitializer.initialize(SEED, 3, 3,
            EnvironmentContext.barren());
        assertTrue(fertile.nutrients() > barren.nutrients());
        assertTrue(fertile.tree() >= barren.tree());
        assertTrue(fertile.grass() >= barren.grass());
    }

    @Test
    void everyInitializedStateIsBoundedAndValid() {
        EnvironmentContext[] contexts = {
            EnvironmentContext.temperate(), EnvironmentContext.fertile(),
            EnvironmentContext.barren(), EnvironmentContext.of(0, 0, 0, 0, 0),
            EnvironmentContext.of(1, 1, 1, 1, 1)
        };
        for (EnvironmentContext context : contexts) {
            for (int x = -10; x <= 10; x += 5) {
                for (int z = -10; z <= 10; z += 5) {
                    EnvironmentalState state = EnvironmentalInitializer.initialize(SEED, x, z, context);
                    assertTrue(state.isInitialized());
                    assertTrue(state.isValid(), "invalid state at " + x + "," + z + ": " + state);
                    assertTrue(state.totalCover() <= 1.0 + 1e-12);
                    for (double value : state.toArray()) {
                        assertTrue(Double.isFinite(value) && value >= 0.0 && value <= 1.0);
                    }
                }
            }
        }
    }

    @Test
    void nullContextFallsBackToTemperate() {
        EnvironmentalState explicit = EnvironmentalInitializer.initialize(SEED, 1, 1,
            EnvironmentContext.temperate());
        EnvironmentalState fallback = EnvironmentalInitializer.initialize(SEED, 1, 1);
        assertArrayEquals(explicit.toArray(), fallback.toArray(), 0.0);
    }

    @Test
    void resultIsIndependentOfChunkLoadOrder() {
        int[][] coords = {{0, 0}, {1, 0}, {0, 1}, {7, -3}, {-4, 9}};

        Map<String, double[]> forward = new LinkedHashMap<>();
        for (int[] c : coords) {
            forward.put(c[0] + "," + c[1], EnvironmentalInitializer
                .initialize(SEED, c[0], c[1], EnvironmentContext.temperate()).toArray());
        }
        Map<String, double[]> reverse = new LinkedHashMap<>();
        for (int i = coords.length - 1; i >= 0; i--) {
            int[] c = coords[i];
            reverse.put(c[0] + "," + c[1], EnvironmentalInitializer
                .initialize(SEED, c[0], c[1], EnvironmentContext.temperate()).toArray());
        }
        for (String key : forward.keySet()) {
            assertArrayEquals(forward.get(key), reverse.get(key), 0.0, key);
        }
    }

    @Test
    void neighbouringChunksAreMoreSimilarThanDistantChunks() {
        EnvironmentalState nearA = EnvironmentalInitializer.initialize(SEED, 0, 0,
            EnvironmentContext.temperate());
        EnvironmentalState nearB = EnvironmentalInitializer.initialize(SEED, 1, 0,
            EnvironmentContext.temperate());
        EnvironmentalState farB = EnvironmentalInitializer.initialize(SEED, 200, 200,
            EnvironmentContext.temperate());
        assertTrue(distance(nearA, nearB) < distance(nearA, farB),
            "initial conditions must vary coherently, not as white noise");
    }

    @Test
    void differentSeedsProduceDifferentWorlds() {
        EnvironmentalState a = EnvironmentalInitializer.initialize(1L, 5, 5,
            EnvironmentContext.temperate());
        EnvironmentalState b = EnvironmentalInitializer.initialize(2L, 5, 5,
            EnvironmentContext.temperate());
        assertFalse(java.util.Arrays.equals(a.toArray(), b.toArray()));
    }

    private static double distance(EnvironmentalState a, EnvironmentalState b) {
        double[] x = a.toArray();
        double[] y = b.toArray();
        double sum = 0.0;
        for (int i = 0; i < x.length; i++) {
            double d = x[i] - y[i];
            sum += d * d;
        }
        return Math.sqrt(sum);
    }
}
