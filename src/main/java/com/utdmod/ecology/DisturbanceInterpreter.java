package com.utdmod.ecology;

/**
 * Pure disturbance-interpretation layer: the understandable translation from the six raw
 * {@link RegionHistory} counters into localized disturbance energy and a per-type breakdown.
 *
 * <h2>Why a layer rather than a bigger condition</h2>
 * The audit established that four of the six counters ({@code firesStarted},
 * {@code structuresBuilt}, {@code animalsKilled}, {@code cropsHarvested}) had no direct influence
 * on ecological outcomes. Rather than widening the {@code selectPolicy} predicate, this class
 * centralises the one fact every consumer needs: how much disturbance a given set of event
 * increments represents, and of what kind.
 *
 * <h2>Increment, not lifetime total</h2>
 * Disturbance is derived from the <em>increment</em> of each counter between two observations,
 * never the lifetime total. A region that has been left alone therefore delivers zero energy and
 * can recover. Negative deltas (a counter that was reset) are ignored.
 *
 * <h2>Types are not equivalent</h2>
 * Each event type carries its own weight, so a felled tree and a fire disturb the local
 * environment far more than a single mined block, placed block or harvested crop. The dominant
 * type of a step selects the composition bias applied to world mutations, so different
 * disturbances produce distinguishable consequences instead of summing into one anonymous number.
 *
 * <h2>Bounded</h2>
 * The weighted sum is normalized by {@link #REFERENCE} and capped at {@link #MAX_PER_STEP}, so a
 * single burst cannot jump the succession model straight to FRACTURED and combined disturbances
 * cannot accumulate runaway energy within one step.
 *
 * <h2>Calibration status</h2>
 * The weights and reference are <em>provisional</em> gameplay targets. The specification requires
 * controlled runtime measurement before final calibration, which belongs to the explicitly
 * deferred gameplay campaign.
 */
public final class DisturbanceInterpreter {
    private DisturbanceInterpreter() {}

    /**
     * The six interpretable disturbance types.
     *
     * <p>{@code counterIndex} is the position of the corresponding counter in the snapshot emitted
     * by {@link RegionEcologyManager#countSnapshot} ({@code treesCut, blocksMined, firesStarted,
     * structuresBuilt, animalsKilled, cropsHarvested}). {@code weight} is the disturbance units per
     * event, chosen so that event types are <em>not</em> treated as equivalent.
     */
    public enum EventType {
        FORESTRY(0, 1.0, "forestry"),
        MINING(1, 0.12, "mining"),
        FIRE(2, 2.0, "fire"),
        CONSTRUCTION(3, 0.08, "construction"),
        HUNTING(4, 0.25, "hunting"),
        FARMING(5, 0.08, "farming");

        private final int counterIndex;
        private final double weight;
        private final String label;

        EventType(int counterIndex, double weight, String label) {
            this.counterIndex = counterIndex;
            this.weight = weight;
            this.label = label;
        }

        public int counterIndex() {
            return counterIndex;
        }

        public double weight() {
            return weight;
        }

        public String label() {
            return label;
        }
    }

    /** Weighted disturbance units that constitute a "substantial" localized disturbance. */
    public static final double REFERENCE = 6.0;
    /** Upper bound on disturbance energy delivered in a single interpretation step. */
    public static final double MAX_PER_STEP = 2.0;

    /** Number of counters in a snapshot. */
    public static final int COUNTER_COUNT = EventType.values().length;

    /**
     * Per-type disturbance energy for one step, in normalized units (each already divided by
     * {@link #REFERENCE} but not capped). {@link #total()} is the uncapped sum; the model consumes
     * {@link #energy}.
     */
    public record Breakdown(double forestry, double mining, double fire,
                            double construction, double hunting, double farming) {

        public static final Breakdown NONE = new Breakdown(0, 0, 0, 0, 0, 0);

        public double total() {
            return forestry + mining + fire + construction + hunting + farming;
        }

        public double of(EventType type) {
            return switch (type) {
                case FORESTRY -> forestry;
                case MINING -> mining;
                case FIRE -> fire;
                case CONSTRUCTION -> construction;
                case HUNTING -> hunting;
                case FARMING -> farming;
            };
        }

        /**
         * The type contributing the most energy this step, or {@code null} when the step carried no
         * disturbance. Ties are broken by enum ordinal so the result is deterministic.
         */
        public EventType dominant() {
            EventType best = null;
            double bestValue = 0.0;
            for (EventType type : EventType.values()) {
                double value = of(type);
                if (value > bestValue) {
                    bestValue = value;
                    best = type;
                }
            }
            return best;
        }
    }

    /**
     * Interpret one step's counter deltas. Missing/overshort arrays are treated as zero, and only
     * positive deltas contribute.
     *
     * @param previous counters observed at the previous step, or {@code null} for the first
     *                 observation (which yields no disturbance, not the lifetime total)
     * @param current  counters observed now
     */
    public static Breakdown interpret(int[] previous, int[] current) {
        if (previous == null || current == null) {
            return Breakdown.NONE;
        }
        double[] values = new double[COUNTER_COUNT];
        for (EventType type : EventType.values()) {
            int i = type.counterIndex();
            int prev = i < previous.length ? previous[i] : 0;
            int curr = i < current.length ? current[i] : 0;
            int delta = curr - prev;
            if (delta > 0) {
                values[i] = delta * type.weight() / REFERENCE;
            }
        }
        return new Breakdown(
            values[EventType.FORESTRY.counterIndex()],
            values[EventType.MINING.counterIndex()],
            values[EventType.FIRE.counterIndex()],
            values[EventType.CONSTRUCTION.counterIndex()],
            values[EventType.HUNTING.counterIndex()],
            values[EventType.FARMING.counterIndex()]);
    }

    /**
     * Total normalized disturbance energy for a step, clamped to {@code [0, MAX_PER_STEP]}. This is
     * the value the succession model consumes.
     */
    public static double energy(int[] previous, int[] current) {
        return clamp(interpret(previous, current).total(), 0.0, MAX_PER_STEP);
    }

    static double clamp(double value, double lo, double hi) {
        if (Double.isNaN(value)) {
            return lo;
        }
        if (value < lo) return lo;
        return Math.min(value, hi);
    }
}
