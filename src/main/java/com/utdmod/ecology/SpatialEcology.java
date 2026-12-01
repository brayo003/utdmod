package com.utdmod.ecology;

import java.util.Collection;

/**
 * Pure spatial-ecology layer: the world-free, deterministic calculations that let one region hold
 * several ecological conditions (spec PART IV C2 "ecological mosaics"), form gradual boundaries
 * between them (C3 "transition zones"), and receive bounded influence from neighbouring regions
 * (C4 "neighbouring-region influence").
 *
 * <h2>Why this is a separate layer</h2>
 * The succession model answers "how does one unit progress?". This layer answers "how do adjacent
 * units interact, and how is a region summarised from its units?" Keeping it pure means the
 * spatial rules can be exhaustively tested without a live server, and the live manager only has to
 * supply the local states.
 *
 * <h2>Transitions emerge, they are not painted</h2>
 * A transition zone is not produced by randomly replacing blocks. It falls out of one rule: the
 * effective local severity is the local severity blended with the bounded mean of the neighbours'
 * severities. A large clearing therefore has a severely degraded centre (all four neighbours
 * disturbed, so the blend does not move), a milder / recovering perimeter (neighbours mixed), and
 * undisturbed vegetation further out (neighbours healthy). A lone disturbed chunk surrounded by
 * untouched ground relaxes toward recovery.
 *
 * <h2>Bounded influence (no cascades, no feedback loops)</h2>
 * Every influence term is capped at {@link #NEIGHBOUR_INFLUENCE_MAX}, so a single unit can never
 * export more than a fraction of its condition, and a chain of neighbours attenuates rather than
 * amplifies. Influence is a function of the neighbours' <em>current</em> ecological state, never of
 * substrate tension, so it is not a restatement of substrate transport.
 *
 * <h2>Calibration status</h2>
 * The weights are <em>provisional</em> gameplay targets pending the explicitly deferred gameplay
 * campaign; they are documented here so they are auditable rather than hidden in the hot path.
 */
public final class SpatialEcology {
    private SpatialEcology() {}

    /**
     * Upper bound on the share of a local decision that bounded neighbour influence may contribute.
     * Keeps a neighbour from dominating a unit and prevents runaway propagation.
     */
    public static final double NEIGHBOUR_INFLUENCE_MAX = 0.5;

    /** Default weight of neighbouring conditions in the transition blend and influence terms. */
    public static final double DEFAULT_NEIGHBOUR_WEIGHT = 0.35;

    /**
     * A blend smaller than this is treated as "unchanged", so a unit with uniform neighbours keeps
     * its own stage exactly and no artificial gradient is introduced.
     */
    public static final double TRANSITION_DELTA = 1.0e-6;

    /** Maximum neighbours sampled per unit, bounding the per-unit cost. */
    public static final int MAX_NEIGHBOURS = 4;

    /**
     * How degraded a unit currently is, in {@code [0, MAX_PROGRESS]}. Mature (ANCIENT) units are
     * not "degraded" and report 0; a unit mid-recovery reports the un-relieved part of its
     * degradation progress, so relief genuinely lowers its severity.
     */
    public static double severity(SuccessionState state) {
        if (state == null || state.isMature()) {
            return 0.0;
        }
        return SuccessionModel.clamp(
            state.degradationProgress() - state.recoveryProgress(),
            0.0,
            SuccessionModel.MAX_PROGRESS);
    }

    /**
     * Region-wide ecological summary derived by aggregation from the local units (spec C1: "use
     * appropriate aggregation to derive region-wide summaries"). This is how a region reports a
     * condition without every unit duplicating the regional counters.
     *
     * @param units            number of local units summarised
     * @param meanSeverity     mean local severity in {@code [0, MAX_PROGRESS]}
     * @param meanVegetation   mean local vegetation condition in {@code [0, 1]}
     * @param meanRegeneration mean local regeneration potential in {@code [0, 1]}
     * @param dominant         the most frequent local stage (ordinal tie-break; deterministic)
     */
    public record Summary(int units, double meanSeverity, double meanVegetation,
                          double meanRegeneration, SuccessionModel.Stage dominant) {}

    /** An empty region summarises to a healthy, undisturbed condition. */
    public static final Summary EMPTY_SUMMARY = new Summary(
        0, 0.0, 1.0, 1.0, SuccessionModel.Stage.HEALTHY);

    /**
     * Aggregate a region's local units into a single summary. Null units are ignored. The dominant
     * stage is the most frequent one; ties are broken by enum ordinal so the result is stable and
     * independent of iteration order.
     */
    public static Summary summarize(Collection<LocalEcologyState> units) {
        if (units == null || units.isEmpty()) {
            return EMPTY_SUMMARY;
        }
        int count = 0;
        double severitySum = 0.0;
        double vegetationSum = 0.0;
        double regenerationSum = 0.0;
        int[] stageCounts = new int[SuccessionModel.Stage.values().length];
        for (LocalEcologyState unit : units) {
            if (unit == null) {
                continue;
            }
            SuccessionState state = unit.succession();
            severitySum += severity(state);
            vegetationSum += state.vegetationCondition();
            regenerationSum += state.regenerationPotential();
            stageCounts[state.stage().ordinal()]++;
            count++;
        }
        if (count == 0) {
            return EMPTY_SUMMARY;
        }
        int dominantOrdinal = 0;
        int dominantCount = -1;
        for (int i = 0; i < stageCounts.length; i++) {
            if (stageCounts[i] > dominantCount) {
                dominantCount = stageCounts[i];
                dominantOrdinal = i;
            }
        }
        return new Summary(
            count,
            severitySum / count,
            vegetationSum / count,
            regenerationSum / count,
            SuccessionModel.Stage.values()[dominantOrdinal]);
    }

    /**
     * The effective local stage after blending the unit's own severity with the bounded mean of its
     * neighbours' severities (the transition-zone rule).
     *
     * <ul>
     *   <li>A mature (ANCIENT) unit is never blended — maturity is a stable condition.</li>
     *   <li>No neighbour information → the unit keeps its own stage exactly.</li>
     *   <li>Neighbourhood healthier → the unit relaxes toward a recovery stage, forming a
     *       recovering perimeter around a disturbed area.</li>
     *   <li>Neighbourhood more degraded → the unit takes a milder degradation stage, forming a
     *       leading edge where disturbance meets undisturbed vegetation.</li>
     *   <li>Neighbours uniformly like the unit → the unit keeps its own stage (no artificial
     *       gradient inside a clearing).</li>
     * </ul>
     */
    public static SuccessionModel.Stage effectiveStage(SuccessionState own,
                                                       double[] neighbourSeverities,
                                                       double weight) {
        if (own == null) {
            return SuccessionModel.Stage.HEALTHY;
        }
        if (own.isMature()) {
            return own.stage();
        }
        Double neighbourhood = boundedMean(neighbourSeverities);
        if (neighbourhood == null) {
            return own.stage();
        }
        double w = SuccessionModel.clamp(weight, 0.0, 1.0);
        double ownSeverity = severity(own);
        double effective = ownSeverity * (1.0 - w) + neighbourhood * w;
        if (effective <= ownSeverity - TRANSITION_DELTA) {
            double relief = SuccessionModel.clamp(ownSeverity - effective, 0.0, SuccessionModel.MAX_PROGRESS);
            return SuccessionModel.recoveryStageFor(relief);
        }
        if (effective >= ownSeverity + TRANSITION_DELTA) {
            return SuccessionModel.degradationStageFor(effective, own.stage());
        }
        return own.stage();
    }

    /**
     * Bounded recovery support supplied by established neighbouring vegetation. Returns 0 when
     * there are no neighbours, and never exceeds {@link #NEIGHBOUR_INFLUENCE_MAX}.
     */
    public static double neighbourRecoverySupport(double[] neighbourVegetation, double weight) {
        Double mean = boundedMean(neighbourVegetation);
        if (mean == null) {
            return 0.0;
        }
        double w = SuccessionModel.clamp(weight, 0.0, 1.0);
        return SuccessionModel.clamp(w * mean, 0.0, NEIGHBOUR_INFLUENCE_MAX);
    }

    /**
     * Bounded disturbance pressure exported by neighbouring degraded units. Severity is normalised
     * to {@code [0, 1]} before weighting so the term is comparable to the disturbance-energy scale
     * the succession model consumes, and it never exceeds {@link #NEIGHBOUR_INFLUENCE_MAX}.
     */
    public static double neighbourDisturbance(double[] neighbourSeverities, double weight) {
        Double mean = boundedMean(neighbourSeverities);
        if (mean == null) {
            return 0.0;
        }
        double w = SuccessionModel.clamp(weight, 0.0, 1.0);
        double normalised = mean / SuccessionModel.MAX_PROGRESS;
        return SuccessionModel.clamp(w * normalised, 0.0, NEIGHBOUR_INFLUENCE_MAX);
    }

    /**
     * Mean of the first {@link #MAX_NEIGHBOURS} finite values, or {@code null} when none is usable.
     * The cap bounds the cost and the contribution of a single unit regardless of how many
     * neighbours exist.
     */
    static Double boundedMean(double[] values) {
        if (values == null || values.length == 0) {
            return null;
        }
        double sum = 0.0;
        int used = 0;
        int limit = Math.min(values.length, MAX_NEIGHBOURS);
        for (int i = 0; i < limit; i++) {
            double value = values[i];
            if (!Double.isFinite(value)) {
                continue;
            }
            sum += value;
            used++;
        }
        if (used == 0) {
            return null;
        }
        return sum / used;
    }
}
