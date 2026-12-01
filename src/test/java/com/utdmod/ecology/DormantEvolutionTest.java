package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import com.utdmod.environment.EnvironmentalProcess;
import com.utdmod.environment.EnvironmentalScheduler;
import com.utdmod.environment.EnvironmentalState;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * AWE-6 bounded dormant catch-up at the production operator level.
 *
 * <p>These tests use the exact class the live manager calls; they do not implement a parallel
 * integrator. The world-dependent part (sampling a loaded chunk's context and refusing an unloaded
 * chunk) is reported NOT EXERCISED in the AWE-6 evidence because it requires a live server.
 */
class DormantEvolutionTest {

    private static LocalEcologyState seeded(long seed, int x, int z) {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), seed, x, z, EnvironmentContext.fertile());
        local.environment().setValues(0.18, 0.24, 0.12, 0.08, 0.52, 0.30, 0.32);
        local.succession().setSoilMaturity(0.22);
        local.succession().setRegenerationPotential(0.70);
        return local;
    }

    @Test
    void neverSteppedOrNonMonotonicClockHasNoPlan() {
        assertFalse(DormantEvolution.plan(0L, 100L).hasWork());
        assertFalse(DormantEvolution.plan(100L, 100L).hasWork());
        assertFalse(DormantEvolution.plan(200L, 100L).hasWork());
        assertEquals(0.0, DormantEvolution.plan(200L, 100L).processedSeconds(), 0.0);
    }

    @Test
    void activeHorizonIsASingleSliceAndExactAwe2CallShape() {
        DormantEvolution.Plan plan = DormantEvolution.plan(100L, 120L);
        assertTrue(plan.hasWork());
        assertEquals(1.0, plan.processedSeconds(), 0.0);
        assertEquals(1, plan.slices());
        assertEquals(120L, plan.nextTick());
        assertFalse(plan.deferred());

        DormantEvolution.Plan boundary = DormantEvolution.plan(
            100L, 100L + (long) (EnvironmentalScheduler.MAX_ELAPSED_SECONDS
                * EnvironmentalScheduler.TICKS_PER_SECOND));
        assertEquals(1, boundary.slices(), "the AWE-2 horizon keeps the existing single-call path");
        assertEquals(EnvironmentalScheduler.MAX_ELAPSED_SECONDS, boundary.processedSeconds(), 0.0);
    }

    @Test
    void longIntervalIsBoundedAndLeavesAnExplicitRemainder() {
        long last = 1_000L;
        long now = last + 20L * 60L * 60L; // one simulated hour
        DormantEvolution.Plan plan = DormantEvolution.plan(last, now);

        assertTrue(plan.deferred());
        assertEquals(DormantEvolution.MAX_CATCH_UP_SECONDS, plan.processedSeconds(), 0.0);
        assertEquals(DormantEvolution.MAX_SLICES, plan.slices());
        assertTrue(plan.sliceSeconds() <= DormantEvolution.MAX_SLICE_SECONDS);
        assertEquals(last + DormantEvolution.MAX_CATCH_UP_TICKS, plan.nextTick());
        assertEquals(now - plan.nextTick(), plan.remainingTicks());
        assertTrue(plan.remainingTicks() > 0L);
    }

    @Test
    void repeatedPlansConsumeTheWholeIntervalWithoutLossOrDoubleCounting() {
        long last = 50L;
        long now = last + 20L * 60L * 60L;
        long cursor = last;
        double total = 0.0;
        int invocations = 0;
        while (cursor < now) {
            DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
            assertTrue(plan.processedSeconds() > 0.0);
            assertEquals(plan.lastTick() + Math.round(plan.processedSeconds()
                / EnvironmentalScheduler.SECONDS_PER_TICK), plan.nextTick());
            total += plan.processedSeconds();
            cursor = plan.nextTick();
            invocations++;
            assertTrue(invocations < 100, "bounded catch-up must eventually finish");
        }
        assertEquals((now - last) * EnvironmentalScheduler.SECONDS_PER_TICK, total, 1e-9);
        assertEquals(now, cursor);
    }

    @Test
    void zeroDurationOrUninitializedStateIsNotAdvanced() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 7L, 0, 0, EnvironmentContext.fertile());
        double[] before = local.environment().toArray();
        DormantEvolution.Plan zero = DormantEvolution.plan(10L, 10L);
        assertEquals(0.0, DormantEvolution.step(local, EnvironmentContext.fertile(), zero,
            0.2, 0.0), 0.0);
        assertArrayEquals(before, local.environment().toArray(), 0.0);

        LocalEcologyState uninitialized = new LocalEcologyState();
        DormantEvolution.Plan plan = DormantEvolution.plan(10L, 200L);
        assertEquals(0.0, DormantEvolution.step(uninitialized, EnvironmentContext.fertile(),
            plan, 0.0, 0.0), 0.0);
        assertFalse(uninitialized.environment().isInitialized());
    }

    @Test
    void dormantSlicesMatchAnEquivalentActiveSliceSequence() {
        LocalEcologyState dormant = seeded(11L, 2, 4);
        LocalEcologyState active = seeded(11L, 2, 4);

        long last = 100L;
        long now = last + 20L * 60L * 60L; // 1 h
        long cursor = last;
        while (cursor < now) {
            DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
            DormantEvolution.step(dormant, EnvironmentContext.fertile(), plan, 0.0, 0.0);
            cursor = plan.nextTick();
        }

        // Reference active integration: the same production processes at the AWE-2 substep.
        int steps = (int) Math.round((now - last) * EnvironmentalScheduler.SECONDS_PER_TICK
            / EnvironmentalProcess.MAX_SUBSTEP_SECONDS);
        for (int i = 0; i < steps; i++) {
            EnvironmentalProcess.step(active.environment(), EnvironmentContext.fertile(),
                EnvironmentalProcess.MAX_SUBSTEP_SECONDS);
            SuccessionProcess.step(active.environment(), EnvironmentContext.fertile(),
                active.succession(), 0.0, EnvironmentalProcess.MAX_SUBSTEP_SECONDS, 0.0);
        }

        assertArrayEquals(active.environment().toArray(), dormant.environment().toArray(), 1e-12);
        assertEquals(active.succession().soilMaturity(), dormant.succession().soilMaturity(), 1e-12);
        assertEquals(active.succession().stage(), dormant.succession().stage());
    }

    @Test
    void disturbanceIsAppliedOnceNotOncePerSlice() {
        LocalEcologyState actual = seeded(13L, 3, 5);
        LocalEcologyState reference = seeded(13L, 3, 5);

        long last = 10L;
        long now = last + 20L * 600L; // 10 min
        DormantEvolution.Plan plan = DormantEvolution.plan(last, now);
        assertTrue(plan.slices() > 1);
        DormantEvolution.step(actual, EnvironmentContext.fertile(), plan, 0.35, 0.0);

        for (int i = 0; i < plan.slices(); i++) {
            EnvironmentalProcess.step(reference.environment(), EnvironmentContext.fertile(),
                plan.sliceSeconds());
            SuccessionProcess.step(reference.environment(), EnvironmentContext.fertile(),
                reference.succession(), 0.0, plan.sliceSeconds(), 0.0);
        }
        SuccessionProcess.applyDisturbance(reference.environment(), reference.succession(), 0.35);

        assertArrayEquals(reference.environment().toArray(), actual.environment().toArray(), 1e-12);
        assertEquals(reference.succession().soilMaturity(), actual.succession().soilMaturity(), 1e-12);
    }

    @Test
    void longCatchUpRemainsFiniteAndBounded() {
        LocalEcologyState local = seeded(17L, 4, 6);
        long last = 1L;
        long now = last + 20L * 60L * 60L * 24L; // 24 h
        long cursor = last;
        while (cursor < now) {
            DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
            DormantEvolution.step(local, EnvironmentContext.fertile(), plan, 0.0, 0.0);
            cursor = plan.nextTick();
        }
        EnvironmentalState env = local.environment();
        for (double value : env.toArray()) {
            assertTrue(Double.isFinite(value));
            assertTrue(value >= 0.0 && value <= 1.0, "state must stay bounded: " + value);
        }
        assertTrue(Double.isFinite(local.succession().soilMaturity()));
        assertTrue(local.succession().soilMaturity() >= 0.0
            && local.succession().soilMaturity() <= 1.0);
        assertTrue(env.totalCover() >= 0.0 && env.totalCover() <= 1.0);
    }

    @Test
    void deterministicReplayProducesIdenticalState() {
        LocalEcologyState first = seeded(23L, 8, 9);
        LocalEcologyState second = seeded(23L, 8, 9);
        long last = 30L;
        long now = last + 20L * 3600L;
        for (LocalEcologyState state : new LocalEcologyState[] {first, second}) {
            long cursor = last;
            while (cursor < now) {
                DormantEvolution.Plan plan = DormantEvolution.plan(cursor, now);
                DormantEvolution.step(state, EnvironmentContext.fertile(), plan, 0.0, 0.0);
                cursor = plan.nextTick();
            }
        }
        assertArrayEquals(first.environment().toArray(), second.environment().toArray(), 0.0);
        assertEquals(first.succession().toString(), second.succession().toString());
    }
}
