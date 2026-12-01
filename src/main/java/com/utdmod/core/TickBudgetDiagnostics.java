package com.utdmod.core;

/**
 * A6 — bounded observability for the tick-budget layer.
 *
 * <p>Emits one aggregate line per {@link #LOG_INTERVAL_TICKS} ticks. The emit path is O(#subsystems)
 * (fixed at nine) and allocates only when a line is actually due, so observability introduces no
 * per-tick allocation and no workload proportional to retained state. Between emissions the only
 * cost is a single tick counter comparison.
 *
 * <p>Reported quantities (per the A6 required-observability list): work consumed per subsystem,
 * aggregate work consumed, remaining budget, deferred work, work rejected, budget-exhaustion count,
 * maximum observed per-tick workload and scheduler pass duration. Queue depth and oldest-pending age
 * are owned by the subsystem that holds the queue and are not synthesised here.
 */
public final class TickBudgetDiagnostics {

    /** Emission cadence: once every 30 s at 20 TPS. */
    public static final int LOG_INTERVAL_TICKS = 600;

    /** System-property gate; on by default. Disable with {@code -Dutd.diag.schedulerBudget=false}. */
    private static final boolean ENABLED = Boolean.parseBoolean(
        System.getProperty("utd.diag.schedulerBudget", "true"));

    private TickBudgetDiagnostics() {}

    /**
     * Emit a bounded scheduler-budget line when the cadence is due. Returns {@code true} when a line
     * was emitted (used by tests). Never allocates unless a line is due and logging is enabled.
     */
    public static boolean maybeLog(long tick) {
        if (!ENABLED || tick % LOG_INTERVAL_TICKS != 0) {
            return false;
        }
        TickBudget.Snapshot s = TickBudget.snapshot();
        StringBuilder sb = new StringBuilder(256);
        sb.append("[tick=").append(s.tick)
          .append("] SCHEDULER_BUDGET aggregate=").append(s.aggregateConsumed)
          .append('/').append(s.aggregateCap)
          .append(" remaining=").append(s.aggregateRemaining)
          .append(" maxObserved=").append(s.maxObservedAggregate)
          .append(" exhaustions=").append(s.budgetExhaustions)
          .append(" duration_ms=").append(String.format("%.3f", s.durationNanos / 1_000_000.0))
          .append(" subsystems=[");
        TickBudget.Subsystem[] subs = TickBudget.Subsystem.values();
        for (int i = 0; i < subs.length; i++) {
            if (i > 0) sb.append(',');
            sb.append(subs[i].name()).append('=')
              .append(s.consumedBySubsystem[i]);
            if (s.deferredBySubsystem[i] > 0) sb.append("+defer").append(s.deferredBySubsystem[i]);
            if (s.rejectedBySubsystem[i] > 0) sb.append("+reject").append(s.rejectedBySubsystem[i]);
        }
        sb.append(']');
        com.utdmod.UTDMod.LOGGER.info(sb.toString());
        return true;
    }
}
