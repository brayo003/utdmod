package com.utdmod.environment;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Pure cadence logic used by the production lifecycle (E14 at the schedulable level). */
class EnvironmentalSchedulerTest {

    @Test
    void neverSteppedStateIsNotDueUntilABaselineExists() {
        assertFalse(EnvironmentalScheduler.shouldStep(0L, 100L));
        assertEquals(0.0, EnvironmentalScheduler.elapsedSeconds(0L, 100L), 0.0);
    }

    @Test
    void oneSecondIsTheMinimumInterval() {
        assertFalse(EnvironmentalScheduler.shouldStep(100L, 119L));
        assertTrue(EnvironmentalScheduler.shouldStep(100L, 120L));
        assertEquals(1.0, EnvironmentalScheduler.elapsedSeconds(100L, 120L), 0.0);
    }

    @Test
    void sameTickNeverDoubleSteps() {
        assertFalse(EnvironmentalScheduler.shouldStep(200L, 200L));
        assertEquals(0.0, EnvironmentalScheduler.elapsedSeconds(200L, 200L), 0.0);
    }

    @Test
    void elapsedTimeIsClampedToTheAwe2Horizon() {
        assertFalse(EnvironmentalScheduler.shouldStep(0L, 0L));
        assertEquals(EnvironmentalScheduler.MAX_ELAPSED_SECONDS,
            EnvironmentalScheduler.elapsedSeconds(20L, 20L + 20L * 10_000L), 0.0);
    }

    @Test
    void nonMonotonicTimeIsRejected() {
        assertFalse(EnvironmentalScheduler.shouldStep(500L, 400L));
        assertEquals(0.0, EnvironmentalScheduler.elapsedSeconds(500L, 400L), 0.0);
    }

    @Test
    void tickAndSecondConversionsAreConsistent() {
        assertEquals(20L, EnvironmentalScheduler.TICKS_PER_SECOND);
        assertEquals(0.05, EnvironmentalScheduler.SECONDS_PER_TICK, 0.0);
    }
}
