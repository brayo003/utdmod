package com.utdmod.ecology;

import com.utdmod.coupling.EndogenousSource;
import com.utdmod.environment.EnvironmentalState;

/**
 * Maps the existing AWE environmental and succession state onto the bounded AWE-3 endogenous
 * forcing signal.
 *
 * <p>This class owns the <em>interpretation</em> of ecological state; the substrate-side
 * {@link com.utdmod.coupling.EndogenousCoupling} owns the <em>mechanics</em> of turning that
 * signal into a derivative increment. Splitting the two keeps the tension package independent
 * of the ecology package and makes the mapping auditable in one place.
 *
 * <h2>Mapping</h2>
 * <ul>
 *   <li><b>Organic memory forcing</b> = {@code 0.60·litter + 0.40·soilMaturity}. Litter is the
 *       current decomposable organic input; soil maturity is the accumulated organic stock. The
 *       0.60/0.40 split mirrors the existing {@link SuccessionProcess#legacy(EnvironmentalState)}
 *       weighting of current organic matter versus retained legacy, but uses the durable soil
 *       stock instead of standing cover because Memory records retained history, not present
 *       biomass.</li>
 *   <li><b>Structural depth forcing</b> = {@code 0.65·soilMaturity
 *       + 0.35·min(1, tree + 0.5·shrub)}. Soil is the persistent structural medium; standing
 *       woody structure is the persistent physical structure. Herbaceous cover is excluded from
 *       the direct structural term because it is transient and is already represented through
 *       the organic/soil pathway. The 0.5 shrub weight reflects that a shrub contributes less
 *       vertical structure than a tree.</li>
 *   <li><b>Structural resistance forcing</b> = {@code 0.35·soilMaturity
 *       + 0.30·min(1, tree + 0.5·shrub) + 0.20·habitatComplexity + 0.15·litter}. This is a
 *       deliberately different derivation from the Depth forcing. It is the ecological analogue
 *       of substrate structural resistance: soil is the load-bearing medium, woody cover is
 *       standing structure, habitat complexity adds the understory/grass structural layer that
 *       the Depth term intentionally omits, and surface litter is the protective organic layer.
 *       Because it combines four quantities with weights that are not a linear combination of
 *       the two M/D forcings, it carries information the M/D pathway does not. It is not a copy
 *       of {@code structuralDepthForcing()}.</li>
 * </ul>
 *
 * <p>All signals are clamped to {@code [0,1]} by {@link EndogenousSource}. An absent or
 * uninitialised environment yields exactly {@link EndogenousSource#NONE}.
 */
public final class EcologicalEndogenousCoupling {

    public static final double MEMORY_LITTER_WEIGHT = 0.60;
    public static final double MEMORY_SOIL_WEIGHT = 0.40;
    public static final double DEPTH_SOIL_WEIGHT = 0.65;
    public static final double DEPTH_WOODY_WEIGHT = 0.35;
    public static final double SHRUB_STRUCTURE_WEIGHT = 0.50;

    // Structural-resistance mapping. The four weights are non-negative and sum to exactly 1.0.
    public static final double RESISTANCE_SOIL_WEIGHT = 0.35;
    public static final double RESISTANCE_WOODY_WEIGHT = 0.30;
    public static final double RESISTANCE_COMPLEXITY_WEIGHT = 0.20;
    public static final double RESISTANCE_LITTER_WEIGHT = 0.15;

    private EcologicalEndogenousCoupling() {}

    /** Build the bounded forcing signal from the existing local ecological state. */
    public static EndogenousSource signal(EnvironmentalState environment, SuccessionState succession) {
        if (environment == null) {
            return EndogenousSource.NONE;
        }
        return signalFromInputs(environment.litter(),
            succession == null ? 0.0 : succession.soilMaturity(),
            environment.tree(), environment.shrub(), environment.habitatComplexity());
    }

    /**
     * Pure input-level form of the same mapping, shared by the live signal and read-only
     * observability surfaces (the {@code /utdserver coupling} command and the Jade tooltip) so the
     * formula is defined exactly once. Inputs are clamped to {@code [0,1]} by
     * {@link EndogenousSource}.
     */
    public static EndogenousSource signalFromInputs(double litter, double soilMaturity,
                                                    double tree, double shrub,
                                                    double habitatComplexity) {
        double soil = soilMaturity;
        double organic = MEMORY_LITTER_WEIGHT * litter + MEMORY_SOIL_WEIGHT * soil;
        double woodyStructure = Math.min(1.0, tree + SHRUB_STRUCTURE_WEIGHT * shrub);
        double structure = DEPTH_SOIL_WEIGHT * soil + DEPTH_WOODY_WEIGHT * woodyStructure;
        double resistance = RESISTANCE_SOIL_WEIGHT * soil
            + RESISTANCE_WOODY_WEIGHT * woodyStructure
            + RESISTANCE_COMPLEXITY_WEIGHT * habitatComplexity
            + RESISTANCE_LITTER_WEIGHT * litter;
        return new EndogenousSource(organic, structure, resistance);
    }

    /** Bounded standing woody structure, {@code min(1, tree + 0.5·shrub)}. */
    private static double woodyStructure(EnvironmentalState environment) {
        return Math.min(1.0,
            environment.tree() + SHRUB_STRUCTURE_WEIGHT * environment.shrub());
    }
}
