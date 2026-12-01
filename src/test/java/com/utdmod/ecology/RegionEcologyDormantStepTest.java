package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;

/**
 * AWE-6 production seam guard: the dormant path must never advance or create state without a
 * loaded world/context. The live loaded-chunk path is exercised by the AWE-6 evidence harness at
 * the operator level; the real {@code ServerWorld} path remains NOT EXERCISED headlessly.
 */
class RegionEcologyDormantStepTest {

    @Test
    void nullWorldOrUnitIsANoOp() {
        assertEquals(0.0, RegionEcologyManager.stepLocalEcology(null, new ChunkPos(0, 0),
            new LocalEcologyState(), 100L, 0.0, 0.0), 0.0);
        assertEquals(0.0, RegionEcologyManager.stepLocalEcology(null, null, null,
            100L, 0.0, 0.0), 0.0);
    }

    @Test
    void uninitializedEnvironmentIsNotGivenDormantHistory() {
        LocalEcologyState local = new LocalEcologyState();
        assertFalse(local.environment().isInitialized());
        RegionEcologyManager.stepLocalEcology(null, new ChunkPos(1, 1), local,
            100_000L, 0.0, 0.0);
        assertEquals(0L, local.environmentLastStepTick());
        assertFalse(local.environment().isInitialized());
    }

    @Test
    void missingWorldDefersWithoutConsumingTheElapsedInterval() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 5L, 2, 2, EnvironmentContext.fertile());
        local.setEnvironmentLastStepTick(100L);
        double[] before = local.environment().toArray();

        double processed = RegionEcologyManager.stepLocalEcology(null, new ChunkPos(2, 2),
            local, 100_000L, 0.0, 0.0);

        assertEquals(0.0, processed, 0.0);
        assertArrayEquals(before, local.environment().toArray(), 0.0);
        assertEquals(100L, local.environmentLastStepTick(),
            "a deferred step must leave the timestamp untouched so the interval is not lost");
    }
}
