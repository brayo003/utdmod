package com.utdmod.experiment;

import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.lang.reflect.Field;
import java.nio.file.Path;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Regression coverage for the historical actuator double-count.
 *
 * <p>{@code FieldActuatorRegistry} emits exactly one {@code logActuatorInvocation} per actuation.
 * Chunk-scoped {@code logActuatorDecision} rows are additional detail for that same invocation and
 * must not increment invocation/success counters. The live session historically recorded
 * 76 crystallisation placement records but 152 "successes" because both paths counted.
 *
 * <p>World-scoped decisions ({@code chunk == null}) are emitted instead of an invocation and keep
 * their own accounting.
 */
class ExperimentLoggerAccountingTest {

    @TempDir
    Path tempDir;

    @AfterEach
    void tearDown() {
        ExperimentLogger.resetForTests();
    }

    @Test
    void chunkDecisionDoesNotDoubleCountInvocationOrSuccess() throws Exception {
        ExperimentLogger.setLogRootForTests(tempDir);
        ExperimentLogger.reinitializeForWorldLoad(null);

        ChunkPos chunk = new ChunkPos(3, 23);
        SubstrateState substrate = new SubstrateState();

        ExperimentLogger.logActuatorInvocation(
            100L, null, chunk, "resource_regeneration", substrate,
            "PLACEMENT_SUCCEEDED", "test", 10L, ActuatorOutcome.SUCCESS);
        ExperimentLogger.logActuatorDecision(
            100L, null, chunk, "resource_regeneration", substrate,
            "PLACEMENT_SUCCEEDED", "test", "placed", "minecraft:stone", null,
            10L, ActuatorOutcome.SUCCESS);

        assertEquals(1L, counter("actuatorCounts", "resource_regeneration"),
            "one actuation must count as one invocation");
        assertEquals(1L, counter("actuatorSuccessCounts", "resource_regeneration"),
            "one successful actuation must count as one success");
        assertEquals(10L, counter("actuatorTimingNs", "resource_regeneration"),
            "timing must be attributed once, by the invocation record");
    }

    @Test
    void chunkDecisionAloneDoesNotInventAccounting() throws Exception {
        ExperimentLogger.setLogRootForTests(tempDir);
        ExperimentLogger.reinitializeForWorldLoad(null);

        SubstrateState substrate = new SubstrateState();
        ExperimentLogger.logActuatorDecision(
            5L, null, new ChunkPos(0, 0), "settlement", substrate,
            "NO_CHANGE", "quiet", "none", "minecraft:grass_block", null,
            3L, ActuatorOutcome.SUCCESS);

        assertEquals(0L, counter("actuatorCounts", "settlement"));
        assertEquals(0L, counter("actuatorSuccessCounts", "settlement"));
    }

    @Test
    void globalDecisionKeepsItsOwnAccounting() throws Exception {
        ExperimentLogger.setLogRootForTests(tempDir);
        ExperimentLogger.reinitializeForWorldLoad(null);

        ExperimentLogger.logGlobalDecision(
            7L, null, "weather", "RAIN", "storm ready", "weather_change",
            ActuatorOutcome.SUCCESS);

        assertEquals(1L, counter("actuatorCounts", "weather"));
        assertEquals(1L, counter("actuatorSuccessCounts", "weather"));
    }

    @SuppressWarnings("unchecked")
    private static long counter(String fieldName, String key) throws Exception {
        Field field = ExperimentLogger.class.getDeclaredField(fieldName);
        field.setAccessible(true);
        Map<String, Long> map = (Map<String, Long>) field.get(null);
        return map.getOrDefault(key, 0L);
    }
}
