package com.utdmod.environment;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Determinism, bounds and spatial coherence of the AWE-1 value-noise sampler. */
class DeterministicNoiseTest {

    @Test
    void valueIsPure() {
        for (int i = -8; i <= 8; i++) {
            assertEquals(DeterministicNoise.value(42L, i, -i, 12.0),
                DeterministicNoise.value(42L, i, -i, 12.0), 0.0);
        }
    }

    @Test
    void valueIsBounded() {
        for (int x = -40; x <= 40; x += 7) {
            for (int z = -40; z <= 40; z += 7) {
                double v = DeterministicNoise.value(7L, x, z, 6.0);
                assertTrue(v >= 0.0 && v <= 1.0, "out of range: " + v);
            }
        }
    }

    @Test
    void fbmIsBoundedAndPure() {
        for (int x = -20; x <= 20; x += 5) {
            double a = DeterministicNoise.fbm(99L, x, x * 2, 12.0, 3);
            double b = DeterministicNoise.fbm(99L, x, x * 2, 12.0, 3);
            assertEquals(a, b, 0.0);
            assertTrue(a >= 0.0 && a <= 1.0, "out of range: " + a);
        }
    }

    @Test
    void seedChangesTheField() {
        boolean differs = false;
        for (int x = 0; x < 10 && !differs; x++) {
            differs = Math.abs(DeterministicNoise.value(1L, x, 0, 4.0)
                - DeterministicNoise.value(2L, x, 0, 4.0)) > 1e-12;
        }
        assertTrue(differs, "changing the seed must change the sampled field");
    }

    @Test
    void adjacentChunksAreMoreCorrelatedThanDistantOnes() {
        double near = Math.abs(DeterministicNoise.value(3L, 0, 0, 12.0)
            - DeterministicNoise.value(3L, 1, 0, 12.0));
        double far = Math.abs(DeterministicNoise.value(3L, 0, 0, 12.0)
            - DeterministicNoise.value(3L, 60, 60, 12.0));
        assertTrue(near < far, "noise must be spatially coherent: near=" + near + " far=" + far);
    }

    @Test
    void invalidScaleIsRejected() {
        assertThrows(IllegalArgumentException.class,
            () -> DeterministicNoise.value(1L, 0, 0, 0.0));
        assertThrows(IllegalArgumentException.class,
            () -> DeterministicNoise.value(1L, 0, 0, Double.NaN));
    }

    @Test
    void invalidOctaveCountIsRejected() {
        assertThrows(IllegalArgumentException.class,
            () -> DeterministicNoise.fbm(1L, 0, 0, 4.0, 0));
    }
}
