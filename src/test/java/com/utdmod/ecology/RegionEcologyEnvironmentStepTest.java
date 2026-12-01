package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;

/**
 * Guard behaviour of the AWE-2 production call seam. A live {@code ServerWorld} is not available in
 * unit tests, so the world-dependent parts are declared NOT EXERCISED in the AWE-2 report; these
 * tests cover the null/non-initialized paths that must never mutate or throw.
 */
class RegionEcologyEnvironmentStepTest {

    @Test
    void nullWorldOrUnitIsANoOp() {
        RegionEcologyManager.stepLocalEnvironment(null, new ChunkPos(0, 0),
            new LocalEcologyState(), 100L);
        RegionEcologyManager.stepLocalEnvironment(null, null, null, 100L);
    }

    @Test
    void uninitializedEnvironmentIsNotSteppedAndTheBaselineTickIsUnchanged() {
        LocalEcologyState local = new LocalEcologyState();
        assertFalse(local.environment().isInitialized());
        RegionEcologyManager.stepLocalEnvironment(null, new ChunkPos(1, 1), local, 500L);
        assertEquals(0L, local.environmentLastStepTick());
    }

    @Test
    void initializedEnvironmentIsNotAdvancedWithoutAWorld() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 3L, 1, 1, EnvironmentContext.fertile());
        local.setEnvironmentLastStepTick(100L);
        double[] before = local.environment().toArray();

        // Null world must return before sampling and must not consume the elapsed interval.
        RegionEcologyManager.stepLocalEnvironment(null, new ChunkPos(1, 1), local, 500L);

        assertArrayEquals(before, local.environment().toArray(), 0.0);
        assertEquals(100L, local.environmentLastStepTick());
    }
}
