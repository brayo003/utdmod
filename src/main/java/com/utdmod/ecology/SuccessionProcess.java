package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalState;

/**
 * AWE-2.5 primary and secondary ecological succession.
 *
 * <p>This is the single production implementation of the succession map
 * {@code E <- Φ(E, C, S, D, Δt)} layered on top of the completed AWE-2 process. It does
 * <strong>not</strong> replace or duplicate AWE-2 growth, mortality, litter, decomposition or
 * nutrient turnover; those remain owned by
 * {@link com.utdmod.environment.EnvironmentalProcess}. This class adds the four things AWE-2
 * deliberately omitted:
 *
 * <ol>
 *   <li><strong>Establishment</strong> — a class with zero cover can colonise when conditions
 *       permit. AWE-2 growth is proportional to existing cover, so it can never start from zero.</li>
 *   <li><strong>Competition / replacement</strong> — cover can transfer between classes according
 *       to context-dependent competitive advantage instead of every class growing independently.</li>
 *   <li><strong>Disturbance</strong> — an explicit pulse removes cover (1:1 into litter) and
 *       reduces soil maturity without erasing the rest of ecological memory.</li>
 *   <li><strong>Soil development</strong> — one bounded scalar, {@link SuccessionState#soilMaturity()},
 *       integrates organic accumulation and is the durable difference between a disturbed but
 *       developed site (secondary succession) and a genuinely undeveloped one (primary
 *       succession).</li>
 * </ol>
 *
 * <h2>Why soil maturity is the only new persistent variable</h2>
 * {@code P, G, Hs, V, N, L, C} cannot carry a <em>durable</em> legacy signal: {@code L} is an
 * instantaneous pool that decomposition consumes, and {@code C} is derived from current cover and
 * collapses when cover is removed. Disturbance history exists in {@link SuccessionState}, but a
 * site that has been disturbed and then fully re-colonised would otherwise look identical to a
 * never-developed site once litter is gone. A single slow soil-maturity integrator resolves that
 * without adding per-class or per-event history. It is bounded, persisted in the existing
 * succession compound, and changes only in response to actual organic matter or disturbance.
 *
 * <h2>No fixed stages, no timers, no randomness</h2>
 * Later classes do not appear because time passed. They appear when the soil ramp — which is fed by
 * real litter and vegetation — crosses their threshold under a suitable context. In a hostile
 * environment pioneer establishment stays near zero, soil never forms, and succession is arrested.
 * There is no {@code P -> G -> Hs -> V} ordering: competition chooses the locally most competitive
 * class that is already present, so a stressful site can keep pioneer/grass dominance indefinitely
 * while a fertile, moist site can move toward tree dominance.
 *
 * <h2>Accounting</h2>
 * <ul>
 *   <li>Establishment adds cover and charges the same per-class nutrient costs as AWE-2, projected
 *       onto the remaining nutrient budget so it can never overdraw {@code N}.</li>
 *   <li>Competition and replacement are pure cover transfers: total cover is conserved, no nutrient
 *       is created or consumed.</li>
 *   <li>Disturbance removes cover and deposits exactly that amount into litter (overflow follows the
 *       same 50% mineralisation / 50% loss rule as AWE-2).</li>
 *   <li>Soil maturity is an index in {@code [0,1]}, not a mass.</li>
 * </ul>
 *
 * <h2>Integration</h2>
 * Call {@link #step(EnvironmentalState, EnvironmentContext, SuccessionState, double, double)} once
 * per environmental step, after {@code EnvironmentalProcess.step}. The production call site is
 * {@code RegionEcologyManager.stepLocalEcology}. The class is world-free, stateless and
 * order-independent, so it is exercised directly by the headless reference harness.
 */
public final class SuccessionProcess {
    private SuccessionProcess() {}

    /** Largest interval applied by one call; matches the AWE-2 horizon. */
    public static final double MAX_ELAPSED_SECONDS = 30.0;
    /** Largest internal substep. */
    public static final double MAX_SUBSTEP_SECONDS = 0.5;
    /** Maximum number of substeps per call, so one call has a fixed work bound. */
    public static final int MAX_SUBSTEPS = 60;

    // ---- Establishment: base rates per second at gate = 1 and full headroom. -------------------
    public static final double ESTABLISHMENT_RATE_PIONEER = 0.010;
    public static final double ESTABLISHMENT_RATE_GRASS = 0.006;
    public static final double ESTABLISHMENT_RATE_SHRUB = 0.003;
    public static final double ESTABLISHMENT_RATE_TREE = 0.0015;

    // ---- Establishment nutrient costs: identical to AWE-2, so the same unit is never cheaper. ---
    public static final double NUTRIENT_COST_PIONEER = 0.20;
    public static final double NUTRIENT_COST_GRASS = 0.25;
    public static final double NUTRIENT_COST_SHRUB = 0.35;
    public static final double NUTRIENT_COST_TREE = 0.45;
    /** Monod half-saturation for the establishment nutrient gate (same value as AWE-2). */
    public static final double NUTRIENT_HALF_SATURATION = 0.15;

    // ---- Soil development. ---------------------------------------------------------------------
    /** Maximum soil formation per second at full organic input and zero existing soil. */
    public static final double SOIL_FORMATION_RATE = 0.030;
    /** Slow erosion of exposed, stressed soil per second. */
    public static final double SOIL_EROSION_RATE = 0.003;
    /** Fractional soil loss coefficient per unit disturbance energy (applied exponentially). */
    public static final double SOIL_DISTURBANCE_RATE = 0.80;
    /** Soil ramp required before grass can establish. */
    public static final double GRASS_SOIL_THRESHOLD = 0.06;
    public static final double GRASS_SOIL_SPAN = 0.20;
    /** Soil ramp required before shrubs can establish. */
    public static final double SHRUB_SOIL_THRESHOLD = 0.18;
    public static final double SHRUB_SOIL_SPAN = 0.35;
    /** Soil ramp required before trees can establish. */
    public static final double TREE_SOIL_THRESHOLD = 0.40;
    public static final double TREE_SOIL_SPAN = 0.45;

    // ---- Competition / replacement. ------------------------------------------------------------
    /** Competitive advantage a class must have before it displaces another. */
    public static final double COMPETITION_MARGIN = 0.06;
    /** Replacement rate per second at full advantage and full occupancy. */
    public static final double COMPETITION_RATE = 0.080;
    /** Structural suppression of grass by a tall canopy (Hs + V). */
    public static final double CANOPY_GRASS_SUPPRESSION = 0.30;

    // ---- Disturbance. --------------------------------------------------------------------------
    /** Cover-removal coefficient per unit disturbance energy. */
    public static final double DISTURBANCE_COVER_RATE = 0.90;
    /** Per-class vulnerability to a generic disturbance pulse. */
    public static final double VULNERABILITY_PIONEER = 0.55;
    public static final double VULNERABILITY_GRASS = 0.70;
    public static final double VULNERABILITY_SHRUB = 0.85;
    public static final double VULNERABILITY_TREE = 0.95;

    private static final double MIN_PRESENCE = 1e-9;

    /**
     * Per-step succession fluxes in cover units. Returned so accounting and experiments can read
     * the process directly instead of differencing snapshots.
     */
    public record Report(
        double establishment,
        double establishmentCost,
        double replacement,
        double disturbanceLoss,
        double litterInput,
        double soilBefore,
        double soilAfter,
        double effectiveSoil,
        double legacy,
        double elapsedSeconds,
        int substeps
    ) {
        public static final Report ZERO =
            new Report(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    }

    /**
     * Advance succession by {@code elapsedSeconds} with no neighbour propagule pressure. This is
     * the exact AWE-2.5 behaviour; it delegates to the AWE-4 overload with zero pressure, which
     * takes a bit-identical path.
     */
    public static Report step(EnvironmentalState environment, EnvironmentContext context,
                              SuccessionState succession, double disturbanceEnergy,
                              double elapsedSeconds) {
        return step(environment, context, succession, disturbanceEnergy, elapsedSeconds, 0.0);
    }

    /**
     * Advance succession by {@code elapsedSeconds}. The disturbance pulse is applied once at the
     * start (it is an event, not a rate); establishment, competition and soil formation are then
     * integrated in bounded substeps.
     *
     * <p>{@code neighbourPropagulePressure} is the AWE-4, bounded neighbour seed source in
     * {@code [0,1]} (see {@link SpatialEcologyTransport#propagulePressure}). It is composed with
     * the local propagule gate as complementary probabilities,
     * {@code 1 - (1 - local)(1 - neighbour)}, so it never exceeds 1. Pressure is applied
     * <em>before</em> the class-specific soil, moisture and fertility gates: neighbours supply
     * propagules, not habitat, so a wooded neighbour cannot make a barren site establish trees.
     * A zero value skips the composition entirely and is bit-identical to the AWE-2.5 path.
     *
     * <p>Returns {@link Report#ZERO} and leaves the state untouched when any argument is invalid,
     * the environmental state is uninitialized, or the interval is non-positive/non-finite.
     */
    public static Report step(EnvironmentalState environment, EnvironmentContext context,
                              SuccessionState succession, double disturbanceEnergy,
                              double elapsedSeconds, double neighbourPropagulePressure) {
        if (environment == null || context == null || succession == null
            || !environment.isInitialized()) {
            return Report.ZERO;
        }
        if (!Double.isFinite(elapsedSeconds) || elapsedSeconds <= 0.0) {
            return Report.ZERO;
        }

        double total = Math.min(MAX_ELAPSED_SECONDS, elapsedSeconds);
        int substeps = Math.min(MAX_SUBSTEPS,
            Math.max(1, (int) Math.ceil(total / MAX_SUBSTEP_SECONDS)));
        double dt = total / substeps;

        double soilBefore = succession.soilMaturity();
        double energy = sanitize(disturbanceEnergy, 0.0, Double.MAX_VALUE, 0.0);
        double propagulePressure = sanitize(neighbourPropagulePressure, 0.0, 1.0, 0.0);

        double disturbanceLoss = 0.0;
        double disturbanceLitter = 0.0;
        if (energy > 0.0) {
            disturbanceLoss = applyDisturbance(environment, succession, energy);
            disturbanceLitter = disturbanceLoss;
        }

        double establishment = 0.0;
        double establishmentCost = 0.0;
        double replacement = 0.0;
        double effectiveSoil = effectiveSoil(environment, succession);
        double legacy = legacy(environment);

        for (int i = 0; i < substeps; i++) {
            Step step = stepOnce(environment, context, succession, dt, propagulePressure);
            establishment += step.establishment();
            establishmentCost += step.establishmentCost();
            replacement += step.replacement();
            effectiveSoil = step.effectiveSoil();
            legacy = step.legacy();
        }

        environment.sanitize();
        return new Report(establishment, establishmentCost, replacement, disturbanceLoss,
            disturbanceLitter, soilBefore, succession.soilMaturity(), effectiveSoil, legacy,
            total, substeps);
    }

    /**
     * Apply one disturbance pulse: remove cover 1:1 into litter and reduce soil maturity. Exposed
     * publicly so experiments and future disturbance adapters can inject a calibrated event without
     * inventing a second model.
     *
     * @return total cover removed
     */
    public static double applyDisturbance(EnvironmentalState environment,
                                          SuccessionState succession, double energy) {
        if (environment == null || succession == null || !environment.isInitialized()) {
            return 0.0;
        }
        double e = sanitize(energy, 0.0, Double.MAX_VALUE, 0.0);
        if (e <= 0.0) {
            return 0.0;
        }
        double severity = 1.0 - Math.exp(-DISTURBANCE_COVER_RATE * e);
        double removedP = environment.pioneer() * severity * VULNERABILITY_PIONEER;
        double removedG = environment.grass() * severity * VULNERABILITY_GRASS;
        double removedH = environment.shrub() * severity * VULNERABILITY_SHRUB;
        double removedV = environment.tree() * severity * VULNERABILITY_TREE;
        double loss = removedP + removedG + removedH + removedV;

        double pioneer = environment.pioneer() - removedP;
        double grass = environment.grass() - removedG;
        double shrub = environment.shrub() - removedH;
        double tree = environment.tree() - removedV;
        double litter = environment.litter();
        double nutrients = environment.nutrients();

        // Same bounded litter rule as AWE-2: the pool cannot exceed 1; overflow is 50% rapidly
        // mineralised and 50% lost.
        double rawLitter = litter + loss;
        double overflow = Math.max(0.0, rawLitter - 1.0);
        litter = Math.min(1.0, rawLitter);
        nutrients = clamp01(nutrients + 0.50 * overflow);

        environment.setValues(pioneer, grass, shrub, tree, nutrients, litter,
            complexity(pioneer, grass, shrub, tree));

        double soilLoss = 1.0 - Math.exp(-SOIL_DISTURBANCE_RATE * e);
        succession.setSoilMaturity(succession.soilMaturity() * (1.0 - soilLoss));
        return loss;
    }

    /** Effective soil/legacy index used by establishment and competition, in {@code [0,1]}. */
    public static double effectiveSoil(EnvironmentalState environment, SuccessionState succession) {
        double stored = succession == null ? 0.0 : succession.soilMaturity();
        return clamp01(Math.max(stored, legacy(environment)));
    }

    /**
     * Instantaneous legacy signal from retained organic matter and standing cover. This lets a
     * legacy save (written before soil maturity existed) still be treated as developed while the
     * durable soil integrator catches up.
     */
    public static double legacy(EnvironmentalState environment) {
        if (environment == null) {
            return 0.0;
        }
        double cover = Math.min(1.0, environment.totalCover());
        return clamp01(0.60 * environment.litter() + 0.40 * cover);
    }

    private record Step(double establishment, double establishmentCost, double replacement,
                        double effectiveSoil, double legacy) {}

    private static Step stepOnce(EnvironmentalState environment, EnvironmentContext context,
                                 SuccessionState succession, double dt,
                                 double neighbourPropagulePressure) {
        double pioneer = environment.pioneer();
        double grass = environment.grass();
        double shrub = environment.shrub();
        double tree = environment.tree();
        double nutrients = environment.nutrients();
        double litter = environment.litter();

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

        // ---- Soil development: driven by actual organic matter and standing cover. -------------
        double cover = Math.min(1.0, pioneer + grass + shrub + tree);
        double organic = clamp01(0.60 * litter + 0.40 * cover);
        double soil = succession.soilMaturity();
        double formation = SOIL_FORMATION_RATE * organic * (1.0 - soil) * dt;
        double erosion = SOIL_EROSION_RATE * (1.0 - cover) * stress * soil * dt;
        soil = clamp01(soil + formation - erosion);
        succession.setSoilMaturity(soil);

        double legacy = legacy(environment);
        double effectiveSoil = clamp01(Math.max(soil, legacy));

        // ---- Establishment. --------------------------------------------------------------------
        double nSat = nutrients / (nutrients + NUTRIENT_HALF_SATURATION);
        // Primary colonisation pressure: the only pathway that does not need prior organic matter.
        double propagule = clamp01(envSuit * envSuit * (0.35 + 0.65 * nSat)
            * (0.40 + 0.60 * moisture));
        // AWE-4: an established neighbour is an additional propagule source. Complementary
        // composition keeps the gate bounded and is an exact no-op at zero pressure.
        if (neighbourPropagulePressure > 0.0) {
            double external = clamp01(neighbourPropagulePressure);
            propagule = clamp01(1.0 - (1.0 - propagule) * (1.0 - external));
        }

        double pioneerGate = propagule;
        double grassGate = propagule
            * ramp(effectiveSoil, GRASS_SOIL_THRESHOLD, GRASS_SOIL_SPAN)
            * (0.55 + 0.45 * moisture);
        double shrubGate = propagule
            * ramp(effectiveSoil, SHRUB_SOIL_THRESHOLD, SHRUB_SOIL_SPAN)
            * (0.30 + 0.70 * fertility);
        double treeGate = propagule
            * ramp(effectiveSoil, TREE_SOIL_THRESHOLD, TREE_SOIL_SPAN)
            * (0.20 + 0.80 * fertility * moisture);

        double headroom = Math.max(0.0, capacity - cover);
        double rawP = headroom * fraction(ESTABLISHMENT_RATE_PIONEER, pioneerGate, dt);
        double rawG = headroom * fraction(ESTABLISHMENT_RATE_GRASS, grassGate, dt);
        double rawH = headroom * fraction(ESTABLISHMENT_RATE_SHRUB, shrubGate, dt);
        double rawV = headroom * fraction(ESTABLISHMENT_RATE_TREE, treeGate, dt);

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
        double establishment = rawP + rawG + rawH + rawV;

        // ---- Competition / replacement: pure cover transfer between present classes. -----------
        double replacement = 0.0;
        if (cover > MIN_PRESENCE) {
            double[] classes = {pioneer, grass, shrub, tree};
            double[] competitive = competitiveAdvantage(envSuit, stress, fertility, moisture,
                effectiveSoil, classes);
            double occupancy = capacity > MIN_PRESENCE
                ? clamp01((pioneer + grass + shrub + tree) / capacity) : 0.0;
            double rate = COMPETITION_RATE * occupancy * dt;

            for (int loser = 0; loser < 4; loser++) {
                if (classes[loser] <= MIN_PRESENCE) {
                    continue;
                }
                int winner = -1;
                double best = Double.NEGATIVE_INFINITY;
                for (int candidate = 0; candidate < 4; candidate++) {
                    if (candidate == loser || classes[candidate] <= MIN_PRESENCE) {
                        continue;
                    }
                    if (competitive[candidate] > best) {
                        best = competitive[candidate];
                        winner = candidate;
                    }
                }
                if (winner < 0) {
                    continue;
                }
                double advantage = best - competitive[loser] - COMPETITION_MARGIN;
                if (advantage <= 0.0) {
                    continue;
                }
                double transfer = classes[loser] * (1.0 - Math.exp(-rate * advantage));
                transfer = Math.min(transfer, classes[loser]);
                classes[loser] -= transfer;
                classes[winner] += transfer;
                replacement += transfer;
            }
            pioneer = classes[0];
            grass = classes[1];
            shrub = classes[2];
            tree = classes[3];
        }

        double complexity = complexity(pioneer, grass, shrub, tree);
        environment.setValues(pioneer, grass, shrub, tree, nutrients,
            environment.litter(), complexity);

        return new Step(establishment, cost, replacement, effectiveSoil, legacy);
    }

    /**
     * Context-dependent competitive advantage. Tall classes gain an advantage once soil and moisture
     * support them; grass loses advantage under a canopy; pioneer is favoured by stress. The result
     * is not a universal ordering: in a dry/barren context the structural terms stay small and
     * grass/pioneer remain competitive.
     */
    private static double[] competitiveAdvantage(double envSuit, double stress, double fertility,
                                                 double moisture, double soil, double[] classes) {
        double canopy = Math.min(1.0, classes[2] + classes[3]);
        double pioneer = clamp01(0.35 + 0.65 * stress);
        double grass = clamp01((0.30 + 0.70 * envSuit)
            * (1.0 - CANOPY_GRASS_SUPPRESSION * canopy));
        double shrub = clamp01((0.15 + 0.85 * fertility * (0.5 + 0.5 * moisture))
            * (0.45 + 0.55 * soil));
        double tree = clamp01((0.05 + 0.95 * fertility * moisture)
            * (0.15 + 0.85 * soil) + 0.20 * soil);
        return new double[] {pioneer, grass, shrub, tree};
    }

    private static double complexity(double pioneer, double grass, double shrub, double tree) {
        return clamp01(0.50 * tree + 0.30 * shrub + 0.20 * grass);
    }

    /** Bounded exponential approach fraction for a first-order establishment process. */
    private static double fraction(double rate, double gate, double dt) {
        double value = 1.0 - Math.exp(-rate * gate * dt);
        return Double.isFinite(value) ? clamp01(value) : 0.0;
    }

    /** Linear ramp of {@code x} from 0 at {@code threshold} to 1 at {@code threshold + span}. */
    private static double ramp(double x, double threshold, double span) {
        if (span <= 0.0) {
            return x >= threshold ? 1.0 : 0.0;
        }
        return clamp01((x - threshold) / span);
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }

    private static double sanitize(double value, double lo, double hi, double fallback) {
        if (!Double.isFinite(value)) {
            return fallback;
        }
        if (value < lo) return lo;
        return Math.min(value, hi);
    }
}
