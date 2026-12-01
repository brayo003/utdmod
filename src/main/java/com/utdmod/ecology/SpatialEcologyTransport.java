package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentalState;

/**
 * AWE-4 spatial transport and ecological connectivity: the world-free, deterministic operators that
 * let two adjacent ecological units exchange material and let established neighbours supply
 * establishment pressure.
 *
 * <h2>What is transported and what is not</h2>
 * The AWE-1 state is {@code E = (P, G, Hs, V, N, L, C)} plus the AWE-2.5 succession state
 * {@code (stage, degradation, recovery, disturbance, vegetation, regeneration, stability, soil)}.
 * Not every one of those is a mobile quantity:
 *
 * <ul>
 *   <li><b>Litter {@code L} is transported.</b> It is the only variable in the model that is
 *       explicitly a <em>pool of material</em> ({@code [0,1]} normalized organic matter) which is
 *       produced on one unit and consumed by decomposition on a unit. Moving a fraction of the
 *       difference between neighbours is therefore conservative material exchange.</li>
 *   <li><b>P, G, Hs and V are not diffused.</b> They are a fractional <em>cover partition</em>
 *       constrained to sum to at most 1. Diffusing occupancy would create cover on a unit without
 *       the establishment and nutrient accounting that AWE-2.5 requires, and would double count
 *       colonisation. Spatial vegetation spread is instead represented as propagule pressure on
 *       the existing establishment gate (see {@link #propagulePressure}).</li>
 *   <li><b>N is not diffused.</b> It is an availability index, not a conserved mass, and the model
 *       has no hydrology or soil-solution mechanism that would justify a diffusive flux.</li>
 *   <li><b>Soil maturity is not transported.</b> It is a durable local integrator of organic
 *       accumulation and disturbance; moving it would erase the site-specific legacy that
 *       distinguishes primary from secondary succession.</li>
 *   <li><b>C is not transported.</b> It is derived from current cover, so it follows cover rather
 *       than being an independent state variable.</li>
 * </ul>
 *
 * <h2>Conservative pairwise litter exchange</h2>
 * For an unordered adjacent pair {@code (i, j)} the exchange is
 *
 * <pre>
 *   J_ij = f (L_j - L_i),          f = ½ (1 - exp(-2 k dt)),      J_ji = -J_ij
 *   L_i' = L_i + J_ij,             L_j' = L_j - J_ij
 * </pre>
 *
 * with {@code k = }{@value #LITTER_EXCHANGE_RATE_PER_SECOND} s⁻¹ and
 * {@code dt = min(elapsed_i, elapsed_j)} capped at
 * {@link com.utdmod.environment.EnvironmentalScheduler#MAX_ELAPSED_SECONDS}. The factor ½ is not a
 * tuning choice: the pair difference {@code D = L_j - L_i} changes by {@code -2J}, so requiring
 * {@code D' = D exp(-2k dt)} gives {@code f = ½(1 - exp(-2k dt))}. This makes the operator exactly
 * partition-invariant (one 30 s step equals thirty 1 s steps) and reduces to zero for equal
 * neighbours. Because the transfer is computed from a pre-step snapshot and applied once per
 * unordered pair, the result does not depend on chunk iteration order.
 *
 * <h2>Propagule-mediated establishment</h2>
 * An established woody neighbour is a seed source. The source strength of one unit is its woody
 * cover, {@code min(1, Hs + V)}. Over the four cardinal neighbours the pressure is the bounded mean
 * source times a one-chunk dispersal decay and a weight:
 *
 * <pre>
 *   p_i = w · exp(-1) · mean_{j ∈ N(i)} min(1, Hs_j + V_j)
 * </pre>
 *
 * with {@code w = }{@value #PROPAGULE_WEIGHT}. Pressure is composed with the existing local
 * propagule gate as complementary probabilities,
 * {@code p_eff = 1 - (1 - p_local)(1 - p_neighbour)}, so it can never exceed 1 and adding zero
 * pressure is bit-identical to the AWE-2.5 baseline. The existing soil, moisture, fertility and
 * nutrient gates still decide which class can actually establish; the neighbour term only supplies
 * propagules, not habitat.
 *
 * <h2>Boundaries</h2>
 * These operators are pure and have no notion of a world. The neighbourhood/boundary policy is
 * owned by {@link RegionEcologyManager}: only owned cardinal neighbours contribute, an absent
 * neighbour supplies no propagule and no litter exchange, and an unloaded neighbour is never
 * force-loaded or treated as a zero-litter source.
 */
public final class SpatialEcologyTransport {
    private SpatialEcologyTransport() {}

    /**
     * Litter mixing rate, per simulated second. Small on purpose: litter redistribution is a slow
     * physical process, not a per-tick averaging operator. The pair coefficient is
     * {@code ½(1 - exp(-2kΔt))}, so at {@code dt = 1 s} it is about 0.5% of the neighbour
     * difference per second.
     */
    public static final double LITTER_EXCHANGE_RATE_PER_SECOND = 0.005;

    /**
     * Weight of neighbour propagule pressure in the establishment gate. A fully wooded neighbour
     * one chunk away therefore contributes at most {@code 0.25 · exp(-1) ≈ 0.092} of additional
     * propagule pressure.
     */
    public static final double PROPAGULE_WEIGHT = 0.25;

    /** Dispersal decay for one cardinal chunk step: {@code exp(-1)}. */
    public static final double CARDINAL_DECAY_PER_CHUNK = Math.exp(-1.0);

    /** Hard upper bound on the neighbour propagule term. */
    public static final double MAX_PROPAGULE_PRESSURE = PROPAGULE_WEIGHT;

    /** Largest interval a single exchange may represent; mirrors the AWE-2 scheduler horizon. */
    public static final double MAX_ELAPSED_SECONDS =
        com.utdmod.environment.EnvironmentalScheduler.MAX_ELAPSED_SECONDS;

    /**
     * Exact pair mixing fraction for one interval. The pair difference decays at rate {@code 2k},
     * so the amount each endpoint moves is half of the exponential relaxation:
     * {@code ½(1 - exp(-2kΔt))}. Non-finite or non-positive inputs yield zero, so an invalid clock
     * can never move material.
     */
    public static double mixingFraction(double ratePerSecond, double elapsedSeconds) {
        if (!Double.isFinite(ratePerSecond) || ratePerSecond <= 0.0) {
            return 0.0;
        }
        if (!Double.isFinite(elapsedSeconds) || elapsedSeconds <= 0.0) {
            return 0.0;
        }
        double dt = Math.min(MAX_ELAPSED_SECONDS, elapsedSeconds);
        double fraction = 0.5 * (1.0 - Math.exp(-2.0 * ratePerSecond * dt));
        return clamp01(fraction);
    }

    /**
     * Litter flux into unit {@code i} from unit {@code j}: {@code J_ij = f (L_j - L_i)}.
     * Positive means {@code i} gains and {@code j} loses by the same amount. The function is
     * exactly antisymmetric: {@code fluxIntoI(a, b) = -fluxIntoI(b, a)}.
     */
    public static double litterFluxIntoI(double litterI, double litterJ, double elapsedSeconds) {
        double fraction = mixingFraction(LITTER_EXCHANGE_RATE_PER_SECOND, elapsedSeconds);
        if (fraction == 0.0) {
            return 0.0;
        }
        return fraction * (clamp01(litterJ) - clamp01(litterI));
    }

    /**
     * Propagule source strength of one established unit: its woody cover, {@code min(1, Hs + V)}.
     * An uninitialised or absent state supplies nothing rather than a fabricated value.
     */
    public static double propaguleSource(EnvironmentalState environment) {
        if (environment == null || !environment.isInitialized()) {
            return 0.0;
        }
        return clamp01(environment.shrub() + environment.tree());
    }

    /**
     * Bounded neighbour propagule pressure from the per-neighbour source strengths. At most
     * {@link SpatialEcology#MAX_NEIGHBOURS} values are used, non-finite values are ignored, and
     * the result is clamped to {@link #MAX_PROPAGULE_PRESSURE}. No neighbours yields exactly 0.
     */
    public static double propagulePressure(double[] neighbourSources) {
        Double mean = boundedMean(neighbourSources);
        if (mean == null) {
            return 0.0;
        }
        double pressure = PROPAGULE_WEIGHT * CARDINAL_DECAY_PER_CHUNK * mean;
        return clamp(pressure, 0.0, MAX_PROPAGULE_PRESSURE);
    }

    /**
     * Apply an already-computed litter flux between two live states, preserving the total and
     * respecting {@code [0,1]}. The normal case never clamps because the flux is a fraction of the
     * difference; the clamping branch only protects against a post-local-step state that moved
     * across a bound after the flux was computed from the snapshot. In that case the amount is
     * reduced symmetrically, so the pair still conserves mass.
     *
     * @return the amount actually added to {@code a} (negative when {@code a} lost)
     */
    public static double applyLitterExchange(EnvironmentalState a, EnvironmentalState b,
                                             double desiredDeltaIntoA) {
        if (a == null || b == null || !a.isInitialized() || !b.isInitialized()) {
            return 0.0;
        }
        if (!Double.isFinite(desiredDeltaIntoA) || desiredDeltaIntoA == 0.0) {
            return 0.0;
        }
        double litterA = a.litter();
        double litterB = b.litter();

        double nextA = clamp01(litterA + desiredDeltaIntoA);
        double applied = nextA - litterA;
        double nextB = clamp01(litterB - applied);
        double actual = litterB - nextB;
        if (actual != applied) {
            // b could not supply (or absorb) the full amount; give the difference back to a.
            nextA = clamp01(nextA - (applied - actual));
        }
        if (nextA == litterA && nextB == litterB) {
            return 0.0;
        }

        a.setValues(a.pioneer(), a.grass(), a.shrub(), a.tree(), a.nutrients(), nextA,
            a.habitatComplexity());
        b.setValues(b.pioneer(), b.grass(), b.shrub(), b.tree(), b.nutrients(), nextB,
            b.habitatComplexity());
        return nextA - litterA;
    }

    /** Bounded mean of the first {@link SpatialEcology#MAX_NEIGHBOURS} finite values, or null. */
    static Double boundedMean(double[] values) {
        if (values == null || values.length == 0) {
            return null;
        }
        double sum = 0.0;
        int used = 0;
        int limit = Math.min(values.length, SpatialEcology.MAX_NEIGHBOURS);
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

    private static double clamp(double value, double lo, double hi) {
        if (!Double.isFinite(value)) {
            return lo;
        }
        if (value < lo) return lo;
        return Math.min(value, hi);
    }

    private static double clamp01(double value) {
        return clamp(value, 0.0, 1.0);
    }
}
