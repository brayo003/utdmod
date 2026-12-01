package com.utdmod.environment;

/**
 * Deterministic, context-sensitive initializer for {@link EnvironmentalState}.
 *
 * <p>The initial condition is a pure function of
 * {@code (worldSeed, chunkX, chunkZ, EnvironmentContext)}:
 * <ul>
 *   <li>the same inputs always produce the same state;</li>
 *   <li>different chunk coordinates produce a different state;</li>
 *   <li>different contexts produce different ecological conditions even at the same coordinates;</li>
 *   <li>neighbouring chunks are correlated because the stochastic component is coherent value
 *       noise, not a per-chunk RNG.</li>
 * </ul>
 *
 * <p>The model is deliberately simple and is <em>not</em> the AWE-2 process model. It only places
 * plausible, bounded initial abundances:
 * <ul>
 *   <li>fertility integrates substrate quality, moisture, temperature suitability, water proximity
 *       and a regional mosaic term;</li>
 *   <li>pioneers are favoured by stress (low fertility) and local texture;</li>
 *   <li>grass dominates early establishment;</li>
 *   <li>shrubs and trees require increasing fertility and are penalized by high elevation;</li>
 *   <li>nutrients, litter and habitat complexity are derived from those classes.</li>
 * </ul>
 *
 * <p>No coefficient here is claimed to be empirically measured. They are documented modelling
 * assumptions (see {@code analysis/AWE_SUCCESSION_PARAMETER_AUDIT.md} when AWE-2.5 lands). AWE-1
 * only requires that the initialization be deterministic, differentiated and bounded.
 */
public final class EnvironmentalInitializer {
    private EnvironmentalInitializer() {}

    /** Lattice scale (chunks) of the regional mosaic term. */
    public static final double PATCH_SCALE = 12.0;
    /** Lattice scale (chunks) of the local texture term. */
    public static final double TEXTURE_SCALE = 3.0;

    private static final long SALT_PATCH = 0xA11CE5EEDL;
    private static final long SALT_TEXTURE = 0xBEEFCAFEL;

    public static EnvironmentalState initialize(long worldSeed, int chunkX, int chunkZ,
                                                EnvironmentContext context) {
        EnvironmentContext ctx = context == null ? EnvironmentContext.temperate() : context;

        double patch = DeterministicNoise.fbm(worldSeed ^ SALT_PATCH, chunkX, chunkZ,
            PATCH_SCALE, 3);
        double texture = DeterministicNoise.fbm(worldSeed ^ SALT_TEXTURE, chunkX, chunkZ,
            TEXTURE_SCALE, 2);

        double temperatureSuitability = clamp01(
            1.0 - Math.abs(ctx.temperature() - 0.55) / 0.55);
        double moistureSuitability = clamp01(ctx.moisture());
        double elevationSuitability = clamp01(
            1.0 - Math.max(0.0, ctx.elevation() - 0.75) / 0.25);
        double substrate = clamp01(ctx.substrateQuality());
        double water = clamp01(ctx.waterProximity());

        double fertility = clamp01(
            0.45 * substrate
                + 0.25 * moistureSuitability
                + 0.15 * temperatureSuitability
                + 0.10 * water
                + 0.05 * patch);

        double establishment = clamp01(
            0.50 * fertility
                + 0.20 * moistureSuitability
                + 0.15 * temperatureSuitability
                + 0.15 * patch);

        double stress = clamp01(1.0 - fertility);

        double pioneer = clamp01(
            establishment
                * (0.20 + 0.50 * stress)
                * (0.75 + 0.25 * texture));

        double grass = clamp01(
            establishment
                * (0.30 + 0.55 * fertility)
                * (0.70 + 0.30 * texture));

        double shrub = clamp01(
            grass
                * (0.20 + 0.60 * fertility)
                * (0.60 + 0.40 * patch)
                * elevationSuitability);

        double tree = clamp01(
            Math.pow(fertility, 1.35)
                * (0.25 + 0.55 * moistureSuitability)
                * (0.55 + 0.45 * patch)
                * elevationSuitability
                * (1.0 - 0.35 * water)
                * (0.85 + 0.15 * texture));

        double nutrients = clamp01(
            0.10 + 0.55 * fertility + 0.20 * water + 0.15 * patch);

        double litter = clamp01(
            0.55 * tree + 0.30 * shrub + 0.15 * grass + 0.05 * nutrients);

        double habitatComplexity = clamp01(
            0.50 * tree + 0.30 * shrub + 0.20 * grass);

        EnvironmentalState state = new EnvironmentalState();
        // setValues enforces the fractional-cover partition (P + G + Hs + V <= 1).
        state.setValues(pioneer, grass, shrub, tree, nutrients, litter, habitatComplexity);
        return state;
    }

    public static EnvironmentalState initialize(long worldSeed, int chunkX, int chunkZ) {
        return initialize(worldSeed, chunkX, chunkZ, EnvironmentContext.temperate());
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }
}
