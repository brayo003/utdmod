package com.utdmod.core;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.lang.reflect.Field;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * A6 coverage: global scheduler budget model and observability.
 *
 * <p>Behavioural coverage of the accounting, arbitration, deferral/rejection and reset semantics
 * (all deterministic, no world adapter required). The structural checks assert the production
 * wiring points that a headless unit test cannot otherwise reach.
 */
class TickBudgetTest {

    @BeforeEach
    void setUp() {
        TickBudget.resetForTesting();
    }

    @AfterEach
    void tearDown() {
        TickBudget.resetForTesting();
    }

    @Test
    void productionCapsAreDeclaredForEverySubsystem() {
        for (TickBudget.Subsystem s : TickBudget.Subsystem.values()) {
            int cap = TickBudget.cap(s);
            assertTrue(cap > 0, s + " must declare a positive ceiling");
        }
    }

    @Test
    void aggregateCeilingIsTheSumOfFinitePerSubsystemCeilings() {
        long expected = 0;
        for (TickBudget.Subsystem s : TickBudget.Subsystem.values()) {
            int cap = TickBudget.cap(s);
            if (cap != TickBudget.UNBOUNDED) {
                expected += cap;
            }
        }
        assertEquals((int) Math.min(Integer.MAX_VALUE, expected), TickBudget.aggregateCap(),
            "aggregate ceiling must equal the sum of finite subsystem ceilings (non-binding)");
    }

    @Test
    void beginResetsPerTickAccountingButNotCumulativeStats() {
        TickBudget.begin(1);
        TickBudget.record(TickBudget.Subsystem.REGION_DISCOVERY, 10);
        assertTrue(TickBudget.consumed(TickBudget.Subsystem.REGION_DISCOVERY) == 10);
        assertTrue(TickBudget.maxObservedAggregate() >= 10);

        TickBudget.begin(2);
        assertEquals(0, TickBudget.consumed(TickBudget.Subsystem.REGION_DISCOVERY),
            "per-tick consumption must reset on a new tick");
        assertTrue(TickBudget.maxObservedAggregate() >= 10,
            "max observed aggregate is cumulative and must survive begin()");
        assertEquals(2L, TickBudget.scheduledTicks());
    }

    @Test
    void tryConsumeGrantsUpToTheSubsystemCeilingAndDefersTheShortfall() {
        TickBudget.setCapForTesting(TickBudget.Subsystem.REGION_DIAGNOSTICS, 100);
        TickBudget.begin(1);

        assertEquals(60, TickBudget.tryConsume(TickBudget.Subsystem.REGION_DIAGNOSTICS, 60));
        assertEquals(40, TickBudget.tryConsume(TickBudget.Subsystem.REGION_DIAGNOSTICS, 60),
            "second request must be clamped to the remaining ceiling of 40");
        assertEquals(100, TickBudget.consumed(TickBudget.Subsystem.REGION_DIAGNOSTICS));
        assertEquals(20, TickBudget.deferred(TickBudget.Subsystem.REGION_DIAGNOSTICS),
            "shortfall must be recorded as deferred work");
        assertEquals(1, TickBudget.budgetExhaustions());
    }

    @Test
    void exhaustedSubsystemReturnsZeroAndRecordsRejection() {
        TickBudget.setCapForTesting(TickBudget.Subsystem.SERPENT_SPAWNING, 1);
        TickBudget.begin(1);
        assertEquals(1, TickBudget.tryConsume(TickBudget.Subsystem.SERPENT_SPAWNING, 1));
        assertEquals(0, TickBudget.tryConsume(TickBudget.Subsystem.SERPENT_SPAWNING, 1),
            "no work may be granted once a ceiling is exhausted");
        assertEquals(1, TickBudget.rejected(TickBudget.Subsystem.SERPENT_SPAWNING));
        assertEquals(1, TickBudget.budgetExhaustions());
    }

    @Test
    void unboundedSubsystemIsNotTruncatedByItsOwnCeiling() {
        // SUBSTRATE_INTEGRATION declares no ceiling of its own; production uses record() (which is
        // never truncated). A modest tryConsume must still be granted in full.
        TickBudget.begin(1);
        assertEquals(1000, TickBudget.tryConsume(TickBudget.Subsystem.SUBSTRATE_INTEGRATION, 1000),
            "an UNBOUNDED subsystem must not be truncated by its own ceiling");
        TickBudget.record(TickBudget.Subsystem.SUBSTRATE_INTEGRATION, 1_000_000);
        assertEquals(1_000_000 + 1000, TickBudget.consumed(TickBudget.Subsystem.SUBSTRATE_INTEGRATION),
            "record() must never be truncated");
    }

    @Test
    void aggregateRemainingTracksConsumption() {
        TickBudget.begin(1);
        int cap = TickBudget.aggregateCap();
        assertEquals(cap, TickBudget.aggregateRemaining());
        TickBudget.record(TickBudget.Subsystem.REGION_DISCOVERY, 500);
        assertEquals(cap - 500, TickBudget.aggregateRemaining());
    }

    @Test
    void snapshotIsABoundedImmutableView() {
        TickBudget.begin(7);
        TickBudget.record(TickBudget.Subsystem.REGION_DIAGNOSTICS, 12);
        TickBudget.recordDuration(1_500_000L);

        TickBudget.Snapshot s = TickBudget.snapshot();
        assertEquals(7L, s.tick);
        assertEquals(12, s.consumedBySubsystem[TickBudget.Subsystem.REGION_DIAGNOSTICS.ordinal()]);
        assertEquals(1_500_000L, s.durationNanos);
        assertEquals(TickBudget.aggregateCap(), s.aggregateCap);
        // Mutating the live counters must not retroactively change a taken snapshot.
        TickBudget.record(TickBudget.Subsystem.REGION_DIAGNOSTICS, 3);
        assertEquals(12, s.consumedBySubsystem[TickBudget.Subsystem.REGION_DIAGNOSTICS.ordinal()]);
    }

    @Test
    void diagnosticsEmitOnlyOnTheBoundedCadence() {
        assertFalse(TickBudgetDiagnostics.maybeLog(1),
            "no emission off-cadence");
        assertFalse(TickBudgetDiagnostics.maybeLog(TickBudgetDiagnostics.LOG_INTERVAL_TICKS - 1),
            "no emission just before the cadence");
        // The cadence tick emits when logging is enabled (default).
        assertTrue(TickBudgetDiagnostics.maybeLog(TickBudgetDiagnostics.LOG_INTERVAL_TICKS),
            "emission must occur exactly on the cadence tick");
    }

    // --- structural wiring assertions ------------------------------------------

    private static final Path TICK_SOURCE =
        Path.of("src/main/java/com/utdmod/core/TensionServerTick.java");

    @Test
    void productionTickOpensABudgetWindowAndRecordsDuration() throws Exception {
        String src = Files.readString(TICK_SOURCE);
        assertTrue(src.contains("TickBudget.begin(tickCounter)"),
            "the production tick must open a per-tick budget window");
        assertTrue(src.contains("TickBudget.recordDuration("),
            "the production tick must record the scheduler pass duration");
    }

    @Test
    void productionTickReportsPerSubsystemWork() throws Exception {
        String src = Files.readString(TICK_SOURCE);
        assertTrue(src.contains("TickBudget.Subsystem.WRAITH_SPAWNING"),
            "wraith spawning must report its work to the budget layer");
        assertTrue(src.contains("TickBudget.Subsystem.SERPENT_SPAWNING"),
            "serpent spawning must report its work to the budget layer");
    }

    @Test
    void diagnosticsClassHasNoUnboundedAccumulators() throws Exception {
        // Breadth-check that the observability withholds no growing container: only fixed int[] and
        // scalars are permitted as state.
        Field[] fields = TickBudget.class.getDeclaredFields();
        for (Field f : fields) {
            Class<?> t = f.getType();
            boolean allowed = t.isPrimitive() || t == int[].class || t == TickBudget.Snapshot.class
                || t == long[].class || t == TickBudget.Subsystem[].class;
            assertTrue(allowed, "unexpected state field type: " + t + " (" + f.getName() + ")");
        }
        assertNotNull(TickBudget.snapshot());
    }
}
