package com.utdmod.environment;

/**
 * Immutable, normalized environmental context for one chunk at initialization time.
 *
 * <p>All values are in {@code [0, 1]}. The record intentionally contains no Minecraft types: the
 * production adapter ({@link MinecraftEnvironmentContextSource}) is responsible for translating
 * biome, heightmap and surface material into these normalized quantities. That keeps the
 * initializer pure and testable without a running server.
 *
 * <p>Fields:
 * <ul>
 *   <li>{@code temperature} — normalized biome temperature, 0 = coldest, 1 = hottest.</li>
 *   <li>{@code moisture} — normalized biome downfall / humidity.</li>
 *   <li>{@code elevation} — normalized surface height within the world build range.</li>
 *   <li>{@code substrateQuality} — how hospitable the surface material is for establishment
 *       (grass &gt; dirt &gt; coarse dirt &gt; sand/gravel &gt; stone).</li>
 *   <li>{@code waterProximity} — how close the surface is to the local water level.</li>
 * </ul>
 */
public record EnvironmentContext(
    double temperature,
    double moisture,
    double elevation,
    double substrateQuality,
    double waterProximity
) {

    public EnvironmentContext {
        temperature = clamp01(temperature);
        moisture = clamp01(moisture);
        elevation = clamp01(elevation);
        substrateQuality = clamp01(substrateQuality);
        waterProximity = clamp01(waterProximity);
    }

    /** Neutral temperate context used when no context can be sampled yet. */
    public static EnvironmentContext temperate() {
        return new EnvironmentContext(0.55, 0.55, 0.50, 0.80, 0.40);
    }

    /** Barren, dry, high, rocky context: the hard case for primary succession. */
    public static EnvironmentContext barren() {
        return new EnvironmentContext(0.35, 0.15, 0.85, 0.15, 0.05);
    }

    /** Fertile, wet, lowland context: the favourable case. */
    public static EnvironmentContext fertile() {
        return new EnvironmentContext(0.65, 0.85, 0.30, 0.95, 0.70);
    }

    public static EnvironmentContext of(double temperature, double moisture, double elevation,
                                        double substrateQuality, double waterProximity) {
        return new EnvironmentContext(temperature, moisture, elevation, substrateQuality, waterProximity);
    }

    public boolean isFinite() {
        return Double.isFinite(temperature) && Double.isFinite(moisture)
            && Double.isFinite(elevation) && Double.isFinite(substrateQuality)
            && Double.isFinite(waterProximity);
    }

    static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }
}
