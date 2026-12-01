package com.utdmod.field;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Observational instrumentation for the spatial road-wear subsystem.
 *
 * <p>Counters are JVM-cumulative and cheap to update. They are never read by any decision
 * path — they exist so a live experiment or diagnostic command can report what the wear
 * subsystem actually did (bounded scheduling, mutation attempts, invalid surfaces skipped,
 * worst-case update duration, persistence cost).
 */
public final class RoadWearMetrics {
    private RoadWearMetrics() {}

    private static final AtomicLong movementSamples = new AtomicLong();
    private static final AtomicLong cellsUpdated = new AtomicLong();
    private static final AtomicLong cellsEligibleForWear = new AtomicLong();
    private static final AtomicLong mutationsAttempted = new AtomicLong();
    private static final AtomicLong mutationsCompleted = new AtomicLong();
    private static final AtomicLong invalidSurfacesSkipped = new AtomicLong();
    private static final AtomicLong chunksWearProcessed = new AtomicLong();
    private static final AtomicLong lastUpdateNanos = new AtomicLong();
    private static final AtomicLong maxUpdateNanos = new AtomicLong();
    private static final AtomicLong persistenceCostNanos = new AtomicLong();

    /** One recorded movement segment (a moving player tick). */
    public static void recordMovementSample() {
        movementSamples.incrementAndGet();
    }

    /** Number of spatial cells updated during a wear pass. */
    public static void recordCellsUpdated(int count) {
        if (count > 0) cellsUpdated.addAndGet(count);
    }

    public static void recordCellsEligibleForWear(int count) {
        if (count > 0) cellsEligibleForWear.addAndGet(count);
    }

    public static void recordMutationAttempt() {
        mutationsAttempted.incrementAndGet();
    }

    public static void recordMutationCompleted() {
        mutationsCompleted.incrementAndGet();
    }

    public static void recordInvalidSurfaceSkipped() {
        invalidSurfacesSkipped.incrementAndGet();
    }

    public static void recordChunkWearProcessed() {
        chunksWearProcessed.incrementAndGet();
    }

    /** Timed a completed wear pass; keeps the running maximum for worst-case reporting. */
    public static void recordUpdateDuration(long nanos) {
        lastUpdateNanos.set(nanos);
        maxUpdateNanos.accumulateAndGet(nanos, Math::max);
    }

    public static void recordPersistenceCost(long nanos) {
        persistenceCostNanos.set(nanos);
    }

    public static Map<String, Object> snapshot() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("movement_samples", movementSamples.get());
        m.put("chunks_wear_processed", chunksWearProcessed.get());
        m.put("cells_updated", cellsUpdated.get());
        m.put("cells_eligible_for_wear", cellsEligibleForWear.get());
        m.put("mutations_attempted", mutationsAttempted.get());
        m.put("mutations_completed", mutationsCompleted.get());
        m.put("invalid_surfaces_skipped", invalidSurfacesSkipped.get());
        m.put("last_update_nanos", lastUpdateNanos.get());
        m.put("max_update_nanos", maxUpdateNanos.get());
        m.put("persistence_cost_nanos", persistenceCostNanos.get());
        return m;
    }

    /** Test-only reset so counter assertions are isolated per test. */
    public static void reset() {
        movementSamples.set(0);
        cellsUpdated.set(0);
        cellsEligibleForWear.set(0);
        mutationsAttempted.set(0);
        mutationsCompleted.set(0);
        invalidSurfacesSkipped.set(0);
        chunksWearProcessed.set(0);
        lastUpdateNanos.set(0);
        maxUpdateNanos.set(0);
        persistenceCostNanos.set(0);
    }
}
