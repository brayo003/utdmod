package com.utdmod.api.example;

import com.utdmod.api.UTDEnvironmentApi;

/**
 * Minimal companion-adapter example for third-party crop-growth integrations.
 *
 * <p><b>Status: example only.</b> It is not registered by UTD and changes no vanilla or
 * third-party behaviour. A companion mod can copy this rule into its own growth hook
 * (for example, a crop random-tick handler) and call
 * {@link UTDEnvironmentApi#snapshot(net.minecraft.server.world.ServerWorld, net.minecraft.util.math.ChunkPos)}.
 *
 * <p>Why this shape:
 * <ul>
 *   <li>Missing/unloaded data returns {@link #NEUTRAL}: a companion must behave exactly like
 *       vanilla when UTD is absent or the chunk is unloaded.</li>
 *   <li>The multiplier is bounded and readable: severe regional state slows growth, recovering
 *       or growing regions are slightly favourable, and long cultivation history nudges growth.</li>
 *   <li>It consumes only the public read API. It does not import core, ecology or tension
 *       implementation classes.</li>
 * </ul>
 *
 * <p>Phase 9 could not fetch and licence-review a third-party crop mod offline, so the external
 * integration is explicitly deferred; see {@code PHASE9_MOD_INTEGRATION_PROOF.md}.
 */
public final class CompanionCropGrowthAdapter {

    public static final double NEUTRAL = 1.0;

    private CompanionCropGrowthAdapter() {}

    /**
     * @return a bounded growth multiplier in [0.5, 1.15]; {@link #NEUTRAL} when UTD data is
     *         unavailable or the chunk has no active region.
     */
    public static double growthMultiplier(UTDEnvironmentApi.EnvironmentSnapshot snapshot) {
        if (snapshot == null
            || snapshot.availability() != UTDEnvironmentApi.Availability.AVAILABLE
            || !snapshot.hasRegion()) {
            return NEUTRAL;
        }

        double multiplier = switch (snapshot.regionState()) {
            case "FRACTURED" -> 0.55;
            case "STRAINED" -> 0.75;
            case "ANCIENT" -> 0.85;
            case "DORMANT" -> 0.95;
            case "GROWING" -> 1.05;
            default -> NEUTRAL;
        };

        // Long cultivation history in a recovering region slightly favours regrowth. The bonus is
        // deliberately small and capped so history cannot override a stressed regime.
        if (snapshot.cropsHarvested() >= 32 && multiplier >= NEUTRAL) {
            multiplier = Math.min(1.15, multiplier + 0.05);
        }
        return Math.max(0.5, Math.min(1.15, multiplier));
    }
}
