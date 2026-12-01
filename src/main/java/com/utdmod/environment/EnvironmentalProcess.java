package com.utdmod.environment;

/**
 * AWE-2 bounded environmental process model.
 *
 * <p>This is the single production implementation of the environmental evolution map
 * {@code E(t + dt) = Φ(E(t), C, dt)} for the state introduced by AWE-1:
 * {@code E = (P, G, Hs, V, N, L, C)}. It is pure with respect to everything except the mutable
 * {@link EnvironmentalState} it is given: no randomness, no global state, no chunk-order dependence.
 *
 * <h2>Representation assumptions (documented, not silent)</h2>
 * <ul>
 *   <li>{@code P, G, Hs, V} are <strong>fractional cover indices</strong>, not kilogram biomass. The
 *       AWE-1 invariant {@code P + G + Hs + V <= 1} is preserved. AWE-2 treats one unit of cover as
 *       one normalized biomass unit inside a chunk (unit density assumption). That keeps the
 *       existing representation and adds no new biomass dimensions.</li>
 *   <li>{@code N} is a <strong>nutrient availability index</strong> in {@code [0,1]}, not a conserved
 *       mass. Growth consumes it; decomposition recycles a fraction; leaching removes a fraction.</li>
 *   <li>{@code L} is a normalized organic-matter (litter) index in {@code [0,1]}. Mortality transfers
 *       cover to litter at 1:1 in these normalized units. Litter above the pool cap is rapidly
 *       mineralized (50% to {@code N}, 50% lost) so the pool can never overflow silently.</li>
 *   <li>{@code C} is <strong>derived</strong> from the vegetation structure at the end of every
 *       step: {@code C = 0.50·V + 0.30·Hs + 0.20·G}. It is stored for persistence and inspection but
 *       is not independently integrated, so AWE-2 adds no hidden eighth state variable.</li>
 * </ul>
 *
 * <h2>Process equations</h2>
 * Per unit substep {@code dt} (seconds):
 * <pre>
 * envSuit   = 0.35·tempSuit + 0.30·moisture + 0.20·substrate + 0.15·water
 * capacity  = clamp01(0.25 + 0.90·envSuit)
 * nSat      = N / (N + 0.15)
 * stress    = 1 - envSuit
 *
 * mortality_i = x_i · (1 - exp(-m_i · mFactor · dt))
 * mFactor     = clamp(0.20 + 0.80·stress, 0.20, 1.00) · (1 + 0.75·(1 - nSat))
 * litterInput = Σ mortality_i                        (1:1 normalized transfer)
 *
 * decomposed  = L · (1 - exp(-k_d · (0.25 + 0.75·decompSuit) · dt))
 * decompSuit  = 0.5·moisture + 0.5·tempSuit
 * recycled    = 0.55 · decomposed                    (45% is a documented loss)
 * leached     = N · (1 - exp(-k_leach · dt))
 *
 * demand_i = r_i · x_i · envSuit · nSat · classSuit_i · (1 - total/capacity) · dt
 * </pre>
 * Demand is then (a) scaled down so the sum cannot exceed the capacity headroom, and (b) scaled down
 * again so its nutrient cost cannot exceed {@code N}. Growth is applied only after mortality,
 * decomposition and leaching, so the same nutrient unit is never consumed twice.
 *
 * <h2>Numerical integration</h2>
 * The scheduling interval is variable (a chunk is stepped when the existing region lifecycle selects
 * it). One call is divided into equal substeps of at most {@link #MAX_SUBSTEP_SECONDS}; the total
 * interval is capped at {@link #MAX_ELAPSED_SECONDS}. Mortality, decomposition and leaching use
 * closed-form exponential fractions, so they can never remove more than exists. Growth is a bounded
 * explicit transfer with capacity and nutrient projection. This is a bounded explicit map, not an
 * unconstrained Euler step, and it is stable for the tested interval range.
 */
public final class EnvironmentalProcess {
    private EnvironmentalProcess() {}

    /** Largest simulated interval applied by one call. Longer absences are AWE-6, not AWE-2. */
    public static final double MAX_ELAPSED_SECONDS = EnvironmentalScheduler.MAX_ELAPSED_SECONDS;
    /** Largest substep. At most 60 substeps exist, so the work per call is bounded. */
    public static final double MAX_SUBSTEP_SECONDS = 0.5;

    // Growth coefficients, per second.
    static final double GROWTH_PIONEER = 0.012;
    static final double GROWTH_GRASS = 0.020;
    static final double GROWTH_SHRUB = 0.010;
    static final double GROWTH_TREE = 0.005;

    // Baseline mortality coefficients, per second.
    static final double MORTALITY_PIONEER = 0.008;
    static final double MORTALITY_GRASS = 0.006;
    static final double MORTALITY_SHRUB = 0.004;
    static final double MORTALITY_TREE = 0.003;

    // Nutrient cost per unit of cover growth.
    static final double NUTRIENT_COST_PIONEER = 0.20;
    static final double NUTRIENT_COST_GRASS = 0.25;
    static final double NUTRIENT_COST_SHRUB = 0.35;
    static final double NUTRIENT_COST_TREE = 0.45;

    /** Nutrient half-saturation constant for the Monod growth factor. */
    public static final double NUTRIENT_HALF_SATURATION = 0.15;
    /** Litter decomposition coefficient, per second. */
    public static final double DECOMPOSITION_RATE = 0.006;
    /** Fraction of decomposed litter returned to available nutrients. */
    public static final double RECYCLE_EFFICIENCY = 0.55;
    /** Fraction of overflow litter mineralized immediately on hitting the pool cap. */
    public static final double OVERFLOW_MINERALIZATION = 0.50;
    /** Nutrient leaching coefficient, per second. */
    public static final double NUTRIENT_LEACH_RATE = 0.002;

    /**
     * Per-step process fluxes in normalized state units. Returned so accounting can be checked
     * without re-deriving it from before/after snapshots.
     */
    public record FluxReport(
        double growth,
        double mortality,
        double litterInput,
        double litterOverflow,
        double decomposed,
        double recycled,
        double leached,
        double consumed,
        double capacity,
        double elapsedSeconds,
        int substeps
    ) {
        public static final FluxReport ZERO =
            new FluxReport(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    }

    /**
     * Advance one initialized environmental state by {@code elapsedSeconds} of simulated time.
     *
     * <p>Returns {@link FluxReport#ZERO} and leaves the state untouched when it is null,
     * uninitialized, has no context, or the interval is non-positive/non-finite. Deferral is
     * deliberate: an unavailable context must not be replaced by a guess.
     */
    public static FluxReport step(EnvironmentalState state, EnvironmentContext context,
                                  double elapsedSeconds) {
        if (state == null || context == null || !state.isInitialized()) {
            return FluxReport.ZERO;
        }
        if (!Double.isFinite(elapsedSeconds) || elapsedSeconds <= 0.0) {
            return FluxReport.ZERO;
        }

        double total = Math.min(MAX_ELAPSED_SECONDS, elapsedSeconds);
        int substeps = Math.min(60, Math.max(1, (int) Math.ceil(total / MAX_SUBSTEP_SECONDS)));
        double dt = total / substeps;

        double growth = 0.0;
        double mortality = 0.0;
        double litterInput = 0.0;
        double litterOverflow = 0.0;
        double decomposed = 0.0;
        double recycled = 0.0;
        double leached = 0.0;
        double consumed = 0.0;
        double capacity = 0.0;

        for (int i = 0; i < substeps; i++) {
            Flux flux = stepOnce(state, context, dt);
            growth += flux.growth;
            mortality += flux.mortality;
            litterInput += flux.litterInput;
            litterOverflow += flux.litterOverflow;
            decomposed += flux.decomposed;
            recycled += flux.recycled;
            leached += flux.leached;
            consumed += flux.consumed;
            capacity = flux.capacity;
        }

        state.sanitize();
        return new FluxReport(growth, mortality, litterInput, litterOverflow, decomposed,
            recycled, leached, consumed, capacity, total, substeps);
    }

    private record Flux(double growth, double mortality, double litterInput, double litterOverflow,
                        double decomposed, double recycled, double leached, double consumed,
                        double capacity) {}

    private static Flux stepOnce(EnvironmentalState state, EnvironmentContext context, double dt) {
        double pioneer = state.pioneer();
        double grass = state.grass();
        double shrub = state.shrub();
        double tree = state.tree();
        double nutrients = state.nutrients();
        double litter = state.litter();

        double tempSuit = clamp01(1.0 - Math.abs(context.temperature() - 0.55) / 0.55);
        double moisture = clamp01(context.moisture());
        double substrate = clamp01(context.substrateQuality());
        double water = clamp01(context.waterProximity());

        double envSuit = clamp01(0.35 * tempSuit + 0.30 * moisture
            + 0.20 * substrate + 0.15 * water);
        double fertility = clamp01(0.45 * substrate + 0.25 * moisture
            + 0.15 * tempSuit + 0.10 * water + 0.05 * envSuit);
        double stress = clamp01(1.0 - envSuit);
        double capacity = clamp01(0.25 + 0.90 * envSuit);
        double nSat = nutrients / (nutrients + NUTRIENT_HALF_SATURATION);

        // ---- Mortality: bounded first-order transfer from cover to litter. --------------------
        double mortalityFactor = clamp(0.20 + 0.80 * stress, 0.20, 1.00)
            * (1.0 + 0.75 * (1.0 - nSat));
        double takeP = pioneer * (1.0 - Math.exp(-MORTALITY_PIONEER * mortalityFactor * dt));
        double takeG = grass * (1.0 - Math.exp(-MORTALITY_GRASS * mortalityFactor * dt));
        double takeH = shrub * (1.0 - Math.exp(-MORTALITY_SHRUB * mortalityFactor * dt));
        double takeV = tree * (1.0 - Math.exp(-MORTALITY_TREE * mortalityFactor * dt));
        pioneer -= takeP;
        grass -= takeG;
        shrub -= takeH;
        tree -= takeV;
        double mortality = takeP + takeG + takeH + takeV;
        double litterInput = mortality;

        // Litter input with explicit overflow accounting: 50% rapid mineralization, 50% loss.
        double rawLitter = litter + litterInput;
        double litterOverflow = Math.max(0.0, rawLitter - 1.0);
        litter = Math.min(1.0, rawLitter);
        nutrients += OVERFLOW_MINERALIZATION * litterOverflow;

        // ---- Decomposition: bounded, environment-dependent, explicit output split. ------------
        double decompSuit = clamp01(0.5 * moisture + 0.5 * tempSuit);
        double decompFraction = 1.0 - Math.exp(-DECOMPOSITION_RATE
            * (0.25 + 0.75 * decompSuit) * dt);
        double decomposed = litter * decompFraction;
        litter -= decomposed;
        double recycled = decomposed * RECYCLE_EFFICIENCY;
        nutrients += recycled;

        // ---- Leaching: bounded loss, prevents unlimited cycling. ------------------------------
        double leached = nutrients * (1.0 - Math.exp(-NUTRIENT_LEACH_RATE * dt));
        nutrients -= leached;
        nutrients = clamp01(nutrients);

        // ---- Growth: shared capacity headroom, then shared nutrient budget. -------------------
        double totalCover = pioneer + grass + shrub + tree;
        double capacityFactor = capacity > 1e-9
            ? Math.max(0.0, 1.0 - totalCover / capacity) : 0.0;
        double nFactor = nutrients / (nutrients + NUTRIENT_HALF_SATURATION);
        double pioneerSuit = clamp01(0.35 + 0.65 * stress);
        double grassSuit = clamp01(0.30 + 0.70 * envSuit);
        double shrubSuit = clamp01(0.15 + 0.85 * fertility * (0.5 + 0.5 * moisture));
        double treeSuit = clamp01(0.05 + 0.95 * fertility * moisture);

        double rawP = GROWTH_PIONEER * pioneer * envSuit * nFactor * pioneerSuit
            * capacityFactor * dt;
        double rawG = GROWTH_GRASS * grass * envSuit * nFactor * grassSuit
            * capacityFactor * dt;
        double rawH = GROWTH_SHRUB * shrub * envSuit * nFactor * shrubSuit
            * capacityFactor * dt;
        double rawV = GROWTH_TREE * tree * envSuit * nFactor * treeSuit
            * capacityFactor * dt;

        double headroom = Math.max(0.0, capacity - totalCover);
        double rawSum = rawP + rawG + rawH + rawV;
        if (rawSum > headroom && rawSum > 0.0) {
            double scale = headroom / rawSum;
            rawP *= scale;
            rawG *= scale;
            rawH *= scale;
            rawV *= scale;
        }

        double cost = rawP * NUTRIENT_COST_PIONEER + rawG * NUTRIENT_COST_GRASS
            + rawH * NUTRIENT_COST_SHRUB + rawV * NUTRIENT_COST_TREE;
        if (cost > nutrients && cost > 0.0) {
            double scale = nutrients / cost;
            rawP *= scale;
            rawG *= scale;
            rawH *= scale;
            rawV *= scale;
            cost = nutrients;
        }

        pioneer += rawP;
        grass += rawG;
        shrub += rawH;
        tree += rawV;
        nutrients = clamp01(nutrients - cost);
        double growth = rawP + rawG + rawH + rawV;

        double complexity = clamp01(0.50 * tree + 0.30 * shrub + 0.20 * grass);
        state.setValues(pioneer, grass, shrub, tree, nutrients, litter, complexity);

        return new Flux(growth, mortality, litterInput, litterOverflow, decomposed,
            recycled, leached, cost, capacity);
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }

    private static double clamp(double value, double min, double max) {
        if (!Double.isFinite(value)) {
            return min;
        }
        return Math.max(min, Math.min(max, value));
    }
}
