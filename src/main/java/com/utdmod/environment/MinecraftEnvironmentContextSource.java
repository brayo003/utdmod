package com.utdmod.environment;

import com.utdmod.core.TerrainMutationSafety;
import net.minecraft.world.biome.Biome;
import net.minecraft.block.BlockState;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.Heightmap;

/**
 * Production adapter that samples a live {@link ServerWorld} into a normalized
 * {@link EnvironmentContext}.
 *
 * <p>This is the only AWE-1 class that reads Minecraft world state. It samples one column at the
 * chunk centre and never force-loads a chunk: if the chunk is not loaded, it returns {@code null}
 * and initialization is deferred.
 *
 * <p>The mapping is deliberately coarse. AWE-1 only needs a deterministic, context-sensitive and
 * bounded starting point; it does not claim that these normalized values are measured ecological
 * quantities.
 */
public final class MinecraftEnvironmentContextSource {
    private MinecraftEnvironmentContextSource() {}

    /** Sample the chunk-centre context, or {@code null} if the chunk is unavailable. */
    public static EnvironmentContext sample(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return null;
        }
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return null;
        }

        int x = pos.getStartX() + 8;
        int z = pos.getStartZ() + 8;
        int top = world.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, x, z);
        int bottom = world.getBottomY();
        int buildTop = world.getTopY();
        if (top <= bottom || buildTop <= bottom) {
            return null;
        }

        BlockPos surfacePos = new BlockPos(x, top - 1, z);
        BlockState surface = world.getBlockState(surfacePos);
        if (surface == null || surface.isAir()) {
            return null;
        }

        double elevation = normalize(top, bottom, buildTop);

        RegistryEntry<Biome> biomeEntry = world.getBiome(new BlockPos(x, top, z));
        Biome biome = biomeEntry == null ? null : biomeEntry.value();
        // Minecraft temperature is roughly [-0.5, 2.0]; this maps the common range to [0,1].
        double temperature = biome == null ? 0.55 : normalizeSigned(biome.getTemperature() + 0.5, 2.5);
        // 1.20.4 exposes no public downfall accessor, so moisture is a coarse proxy from the biome
        // precipitation flag plus temperature (cold biomes retain more moisture). This is a
        // documented modelling approximation, not a measured humidity value.
        double moisture = biome == null ? 0.55
            : clamp01((biome.hasPrecipitation() ? 0.70 : 0.20) + 0.20 * (1.0 - temperature));

        double substrate = substrateQuality(TerrainMutationSafety.classify(surface.getBlock()));
        double water = clamp01(1.0 - Math.abs(top - world.getSeaLevel()) / 64.0);

        return new EnvironmentContext(temperature, moisture, elevation, substrate, water);
    }

    /** Map a classified ground material to a normalized establishment quality. */
    public static double substrateQuality(TerrainMutationSafety.GroundMaterial material) {
        if (material == null) {
            return 0.40;
        }
        return switch (material) {
            case GRASS_BLOCK -> 1.00;
            case DIRT -> 0.85;
            case COARSE_DIRT -> 0.55;
            case SAND -> 0.35;
            case GRAVEL -> 0.30;
            case STONE -> 0.18;
            case ROAD_SURFACE -> 0.60;
            case OTHER -> 0.40;
        };
    }

    private static double normalize(double value, double min, double max) {
        double span = max - min;
        if (!(span > 0.0)) {
            return 0.5;
        }
        return clamp01((value - min) / span);
    }

    private static double normalizeSigned(double value, double span) {
        if (!(span > 0.0)) {
            return 0.5;
        }
        return clamp01(value / span);
    }

    private static double clamp01(double value) {
        if (!Double.isFinite(value)) {
            return 0.0;
        }
        return Math.max(0.0, Math.min(1.0, value));
    }
}
