package com.utdmod.core;

/**
 * A6 — global tick budget accounting and observability.
 *
 * <p>The recurring production subsystems each carry their own local work bound (region discovery
 * node/edge budgets, region-diagnostics scan budget, wraith candidate scan budget, retention
 * archive budget). Those local bounds do not by themselves establish a single per-tick workload
 * policy. This class provides that policy: every bounded subsystem reports the work units it
 * consumed for the tick, and the layer enforces a declared per-subsystem ceiling and a declared
 * aggregate ceiling.
 *
 * <p><b>Work-unit definition.</b> One work unit is one elementary item of subsystem work:
 * <ul>
 *   <li>substrate integration / interpretation: one chunk-state update;</li>
 *   <li>region discovery: one graph node or edge visit;</li>
 *   <li>region diagnostics: one substrate entry evaluated;</li>
 *   <li>wraith spawning: one cadence candidate scan step or one candidate evaluated;</li>
 *   <li>retention / archival: one retained state classified or archived.</li>
 * </ul>
 *
 * <p><b>Non-binding by default.</b> The declared aggregate ceiling is the sum of the per-subsystem
 * ceilings, so under the current production configuration the aggregate ceiling never truncates
 * work: accounting is observational and cannot alter numerical results. A tighter aggregate ceiling
 * is exactly the OD-01 threshold, which requires owner approval; see
 * {@code A6_OD01_THRESHOLD_PROPOSAL.md}. The two subsystems that are still unbounded
 * (substrate integration and interpretation) declare an unbounded ceiling pending Workstream B /
 * OD-02 and are recorded as such.
 *
 * <p>This is a server-thread structure and is intentionally not synchronised.
 */
public final class TickBudget {

    /** Subsystems governed by the tick budget. Declaration order defines the deterministic schedule. */
    public enum Subsystem {
        SUBSTRATE_INTEGRATION,
        GLOBAL_METRICS,
        REGION_DISCOVERY,
        REGION_DIAGNOSTICS,
        INTERPRETATION,
        ECOLOGICAL_ACTUATORS,
        WRAITH_SPAWNING,
        SERPENT_SPAWNING,
        RETENTION_ARCHIVAL,
        /** Epoch snapshot publication cost (positions copied per commit). */
        PUBLICATION
    }

    /** Ceiling value meaning "no per-tick bound declared for this subsystem yet". */
    public static final int UNBOUNDED = Integer.MAX_VALUE;

    private static final Subsystem[] SUBSYSTEMS = Subsystem.values();
    private static final int N = SUBSYSTEMS.length;

    private static final int[] CAPS = new int[N];
    private static final int[] CONSUMED = new int[N];
    private static final int[] DEFERRED = new int[N];
    private static final int[] REJECTED = new int[N];

    private static int aggregateCap;
    private static int aggregateConsumed;
    private static int budgetExhaustions;
    private static int maxObservedAggregate;
    private static long currentTick = Long.MIN_VALUE;
    private static long scheduledTicks;
    private static long durationNanos;

    static {
        // Declared per-subsystem ceilings. The finite ceilings mirror the existing local bounds
        // (RegionManager DEFAULT_DISCOVERY_NODE_BUDGET + DEFAULT_DISCOVERY_EDGE_BUDGET;
        // RegionDiagnosticsManager DEFAULT_SCAN_BUDGET; the Wraith scan budgets). The aggregate
        // ceiling being their sum means accounting is non-binding today.
        setCap(Subsystem.SUBSTRATE_INTEGRATION, UNBOUNDED);   // O(N_candidates) per epoch; cap = N via scheduler
        setCap(Subsystem.GLOBAL_METRICS, UNBOUNDED);          // O(1) maintained deltas
        setCap(Subsystem.REGION_DISCOVERY, 4096 + 16384);     // node + edge budget per refresh step
        setCap(Subsystem.REGION_DIAGNOSTICS, 512);            // RegionDiagnosticsManager scan budget
        setCap(Subsystem.INTERPRETATION, UNBOUNDED);          // O(N_candidates) per commit; cap = N
        setCap(Subsystem.ECOLOGICAL_ACTUATORS, UNBOUNDED);    // one dispatch per interpreted chunk
        setCap(Subsystem.WRAITH_SPAWNING,
            TensionServerTick.WRAITH_SCAN_BUDGET + TensionServerTick.WRAITH_CANDIDATE_SCAN_BUDGET);
        setCap(Subsystem.SERPENT_SPAWNING, 1);
        setCap(Subsystem.RETENTION_ARCHIVAL, UNBOUNDED);      // declared by Workstream A5 when wired
        setCap(Subsystem.PUBLICATION, UNBOUNDED);             // O(N_staged) per commit; unbounded until OD-01
        recomputeAggregateCap();
    }

    private TickBudget() {}

    private static void setCap(Subsystem s, int cap) {
        CAPS[s.ordinal()] = cap;
    }

    private static void recomputeAggregateCap() {
        long sum = 0;
        for (int i = 0; i < N; i++) {
            if (CAPS[i] == UNBOUNDED) continue;
            sum += CAPS[i];
        }
        aggregateCap = (int) Math.min(Integer.MAX_VALUE, sum);
    }

    /** Test seam: override a subsystem ceiling (does not affect production defaults unless called). */
    static void setCapForTesting(Subsystem s, int cap) {
        CAPS[s.ordinal()] = cap;
        recomputeAggregateCap();
    }

    /** Start a new tick. Resets per-tick accounting; carries forward nothing except cumulative stats. */
    public static void begin(long tick) {
        currentTick = tick;
        for (int i = 0; i < N; i++) {
            CONSUMED[i] = 0;
            DEFERRED[i] = 0;
            REJECTED[i] = 0;
        }
        aggregateConsumed = 0;
        budgetExhaustions = 0;
        scheduledTicks++;
    }

    /**
     * Request {@code requested} work units for a subsystem. Returns the number granted (which may be
     * less than requested when a ceiling is reached). Any shortfall is recorded as deferred work; a
     * zero grant is also recorded as a budget exhaustion.
     */
    public static int tryConsume(Subsystem s, int requested) {
        if (requested <= 0) return 0;
        int i = s.ordinal();
        int perSubsystemRemaining = CAPS[i] == UNBOUNDED ? Integer.MAX_VALUE : CAPS[i] - CONSUMED[i];
        int aggregateRemaining = aggregateCap - aggregateConsumed;
        int remaining = Math.min(perSubsystemRemaining, aggregateRemaining);
        if (remaining <= 0) {
            DEFERRED[i] += requested;
            REJECTED[i] += requested;
            budgetExhaustions++;
            return 0;
        }
        int granted = Math.min(requested, remaining);
        CONSUMED[i] += granted;
        aggregateConsumed += granted;
        if (granted < requested) {
            DEFERRED[i] += requested - granted;
            budgetExhaustions++;
        }
        if (aggregateConsumed > maxObservedAggregate) {
            maxObservedAggregate = aggregateConsumed;
        }
        return granted;
    }

    /** Record work that a subsystem completed without budget arbitration (unbounded subsystems). */
    public static void record(Subsystem s, int units) {
        if (units <= 0) return;
        int i = s.ordinal();
        CONSUMED[i] += units;
        aggregateConsumed += units;
        if (aggregateConsumed > maxObservedAggregate) {
            maxObservedAggregate = aggregateConsumed;
        }
    }

    /** Record the wall-clock duration of one scheduler pass for observability. */
    public static void recordDuration(long nanos) {
        durationNanos = nanos;
    }

    public static int consumed(Subsystem s) {
        return CONSUMED[s.ordinal()];
    }

    public static int cap(Subsystem s) {
        return CAPS[s.ordinal()];
    }

    public static int deferred(Subsystem s) {
        return DEFERRED[s.ordinal()];
    }

    public static int rejected(Subsystem s) {
        return REJECTED[s.ordinal()];
    }

    public static int aggregateConsumed() {
        return aggregateConsumed;
    }

    public static int aggregateCap() {
        return aggregateCap;
    }

    public static int aggregateRemaining() {
        return Math.max(0, aggregateCap - aggregateConsumed);
    }

    public static int budgetExhaustions() {
        return budgetExhaustions;
    }

    public static int maxObservedAggregate() {
        return maxObservedAggregate;
    }

    public static long scheduledTicks() {
        return scheduledTicks;
    }

    public static long lastDurationNanos() {
        return durationNanos;
    }

    public static long currentTick() {
        return currentTick;
    }

    /** Immutable observability snapshot for telemetry and tests. Bounded: O(#subsystems). */
    public static final class Snapshot {
        public final long tick;
        public final int aggregateConsumed;
        public final int aggregateCap;
        public final int aggregateRemaining;
        public final int budgetExhaustions;
        public final int maxObservedAggregate;
        public final long durationNanos;
        public final long scheduledTicks;
        public final int[] consumedBySubsystem;
        public final int[] capBySubsystem;
        public final int[] deferredBySubsystem;
        public final int[] rejectedBySubsystem;

        Snapshot(long tick, int aggregateConsumed, int aggregateCap, int aggregateRemaining,
                 int budgetExhaustions, int maxObservedAggregate, long durationNanos,
                 long scheduledTicks) {
            this.tick = tick;
            this.aggregateConsumed = aggregateConsumed;
            this.aggregateCap = aggregateCap;
            this.aggregateRemaining = aggregateRemaining;
            this.budgetExhaustions = budgetExhaustions;
            this.maxObservedAggregate = maxObservedAggregate;
            this.durationNanos = durationNanos;
            this.scheduledTicks = scheduledTicks;
            this.consumedBySubsystem = CONSUMED.clone();
            this.capBySubsystem = CAPS.clone();
            this.deferredBySubsystem = DEFERRED.clone();
            this.rejectedBySubsystem = REJECTED.clone();
        }
    }

    public static Snapshot snapshot() {
        return new Snapshot(currentTick, aggregateConsumed, aggregateCap, aggregateRemaining(),
            budgetExhaustions, maxObservedAggregate, durationNanos, scheduledTicks);
    }

    /** Test seam: restore all counters and caps to their initial state. */
    static void resetForTesting() {
        for (int i = 0; i < N; i++) {
            CONSUMED[i] = 0;
            DEFERRED[i] = 0;
            REJECTED[i] = 0;
        }
        aggregateConsumed = 0;
        budgetExhaustions = 0;
        maxObservedAggregate = 0;
        currentTick = Long.MIN_VALUE;
        scheduledTicks = 0;
        durationNanos = 0;
        CAPS[Subsystem.SUBSTRATE_INTEGRATION.ordinal()] = UNBOUNDED;
        CAPS[Subsystem.GLOBAL_METRICS.ordinal()] = UNBOUNDED;
        CAPS[Subsystem.REGION_DISCOVERY.ordinal()] = 4096 + 16384;
        CAPS[Subsystem.REGION_DIAGNOSTICS.ordinal()] = 512;
        CAPS[Subsystem.INTERPRETATION.ordinal()] = UNBOUNDED;
        CAPS[Subsystem.ECOLOGICAL_ACTUATORS.ordinal()] = UNBOUNDED;
        CAPS[Subsystem.WRAITH_SPAWNING.ordinal()] =
            TensionServerTick.WRAITH_SCAN_BUDGET + TensionServerTick.WRAITH_CANDIDATE_SCAN_BUDGET;
        CAPS[Subsystem.SERPENT_SPAWNING.ordinal()] = 1;
        CAPS[Subsystem.RETENTION_ARCHIVAL.ordinal()] = UNBOUNDED;
        CAPS[Subsystem.PUBLICATION.ordinal()] = UNBOUNDED;
        recomputeAggregateCap();
    }
}
