package com.utdmod.core;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.TensionThresholds;
import net.minecraft.registry.tag.BiomeTags;
import net.minecraft.server.MinecraftServer;
import java.util.Map;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.Heightmap;
import net.minecraft.world.World;
import java.util.TreeMap;

/**
 * Global tension summary — a read-only aggregate of substrate metrics.
 * There is no ODE here. Global tension is not an independently evolving state.
 * It is recomputed each tick from the substrate field.
 *
 * T_global = weighted mean of T(x) over all active chunks.
 */
public final class TensionManager {

    // Snapshot updated each tick by recompute()
    private static double globalMeanTension = 0.0;
    private static double globalMaxTension = 0.0;
    private static double globalVariance = 0.0;
    private static double globalActiveFraction = 0.0;
    private static double globalMeanDepth = 0.0;
    private static double globalMaxDepth = 0.0;
    private static double globalMeanMemory = 0.0;
    private static double globalMeanActivation = 0.0;
    private static boolean stormActive = false;

    private static final double STORM_THRESHOLD = 0.55;
    private static final double STORM_HYSTERESIS = 0.40;

    private static final double[] CORRUPTION_THRESHOLDS = {0.20, 0.40, 0.60, 0.80};
    private static final String[] CORRUPTION_LEVELS = {"Subtle", "Moderate", "Severe", "Catastrophic"};
    private static int currentCorruptionLevel = 0;

    /** Cached contribution for one loaded substrate state; updated by ChunkTensionData events. */
    public record MetricContribution(double tension, double depth, double memory,
                                     double activation, boolean active) {}

    private static double sumTension;
    private static double sumTensionSquared;
    private static double sumDepth;
    private static double sumMemory;
    private static double sumActivation;
    private static long activeCount;
    private static long metricCount;
    private static final TreeMap<Double, Integer> tensionFrequency = new TreeMap<>();
    private static final TreeMap<Double, Integer> depthFrequency = new TreeMap<>();

    public static MetricContribution metricContribution(SubstrateState state) {
        double tension = SubstrateObservationModel.computeLocalTension(state);
        return new MetricContribution(tension, state.getFieldDepth(), state.getMemory(),
            state.getActivation(), tension > SubstrateState.ACTIVE_TENSION_THRESHOLD);
    }

    public static void addMetricContribution(MetricContribution contribution) {
        if (contribution == null) return;
        sumTension += contribution.tension();
        sumTensionSquared += contribution.tension() * contribution.tension();
        sumDepth += contribution.depth();
        sumMemory += contribution.memory();
        sumActivation += contribution.activation();
        if (contribution.active()) activeCount++;
        metricCount++;
        increment(tensionFrequency, contribution.tension());
        increment(depthFrequency, contribution.depth());
    }

    public static void removeMetricContribution(MetricContribution contribution) {
        if (contribution == null) return;
        // resetMetrics() runs on SERVER_STOPPING, which Fabric fires before vanilla unloads
        // chunks and raises CHUNK_UNLOAD. Once the aggregate has been zeroed there is nothing
        // left to remove; decrementing the cleared frequency maps would throw and fail the
        // chunk save. Removal is therefore a no-op after a reset.
        if (metricCount <= 0) return;
        sumTension -= contribution.tension();
        sumTensionSquared -= contribution.tension() * contribution.tension();
        sumDepth -= contribution.depth();
        sumMemory -= contribution.memory();
        sumActivation -= contribution.activation();
        if (contribution.active()) activeCount--;
        metricCount--;
        decrement(tensionFrequency, contribution.tension());
        decrement(depthFrequency, contribution.depth());
        if (metricCount < 0 || activeCount < 0) {
            throw new IllegalStateException("Global substrate metric contribution underflow");
        }
        if (metricCount == 0) {
            sumTension = sumTensionSquared = sumDepth = sumMemory = sumActivation = 0.0;
            activeCount = 0;
            tensionFrequency.clear();
            depthFrequency.clear();
        }
    }

    private static void increment(TreeMap<Double, Integer> counts, double value) {
        counts.merge(value, 1, Integer::sum);
    }

    private static void decrement(TreeMap<Double, Integer> counts, double value) {
        Integer count = counts.get(value);
        if (count == null) throw new IllegalStateException("Missing global metric contribution");
        if (count == 1) counts.remove(value);
        else counts.put(value, count - 1);
    }

    /** Clear transient summaries when a server lifecycle ends. */
    public static void resetMetrics() {
        sumTension = sumTensionSquared = sumDepth = sumMemory = sumActivation = 0.0;
        activeCount = metricCount = 0;
        tensionFrequency.clear();
        depthFrequency.clear();
        globalMeanTension = globalMaxTension = globalVariance = globalActiveFraction = 0.0;
        globalMeanDepth = globalMaxDepth = globalMeanMemory = globalMeanActivation = 0.0;
        stormActive = false;
        currentCorruptionLevel = 0;
    }

    private TensionManager() {}

    /** Publish maintained exact aggregates and update hysteresis once at the end of the tick. */
    public static void recompute(MinecraftServer server) {
        if (metricCount > 0) {
            globalMeanTension = sumTension / metricCount;
            globalVariance = (sumTensionSquared / metricCount)
                - (globalMeanTension * globalMeanTension);
            globalMeanDepth = sumDepth / metricCount;
            globalMeanMemory = sumMemory / metricCount;
            globalMeanActivation = sumActivation / metricCount;
            globalActiveFraction = (double) activeCount / metricCount;
            globalMaxTension = Math.max(0.0, tensionFrequency.lastKey());
            globalMaxDepth = Math.max(0.0, depthFrequency.lastKey());
        } else {
            globalMeanTension = 0.0;
            globalVariance = 0.0;
            globalMeanDepth = 0.0;
            globalMeanMemory = 0.0;
            globalMeanActivation = 0.0;
            globalActiveFraction = 0.0;
            globalMaxTension = 0.0;
            globalMaxDepth = 0.0;
        }

        // Storm flag driven by mean tension with hysteresis
        if (globalMeanTension > STORM_THRESHOLD && !stormActive) stormActive = true;
        if (globalMeanTension < STORM_HYSTERESIS) stormActive = false;

        updateCorruptionState();
    }

    /** Mean derived tension T(x) over all loaded substrate chunks. */
    public static double getTension() { return globalMeanTension; }
    public static double getMaxTension() { return globalMaxTension; }
    public static double getVariance() { return globalVariance; }
    public static double getActiveFraction() { return globalActiveFraction; }
    public static double getMeanDepth() { return globalMeanDepth; }
    public static double getMaxDepth() { return globalMaxDepth; }
    public static double getMeanMemory() { return globalMeanMemory; }
    public static double getMeanActivation() { return globalMeanActivation; }
    public static boolean isStormActive() { return stormActive; }

    public static int getCorruptionLevel() { return currentCorruptionLevel; }

    public static String getCorruptionLevelName() {
        return currentCorruptionLevel > 0
            ? CORRUPTION_LEVELS[Math.min(currentCorruptionLevel - 1, CORRUPTION_LEVELS.length - 1)]
            : "None";
    }

    private static void updateCorruptionState() {
        int newLevel = 0;
        for (int i = CORRUPTION_THRESHOLDS.length - 1; i >= 0; i--) {
            if (globalMeanTension >= CORRUPTION_THRESHOLDS[i]) {
                newLevel = i + 1;
                break;
            }
        }
        currentCorruptionLevel = newLevel;
    }

    // ---- Legacy compatibility stubs (kept for binary compatibility) ----

    /** @deprecated Global tension is now a derived metric; this is a no-op. */
    @Deprecated
    public static void setTension(double tension) {}

    /** @deprecated Global tension is now a derived metric; this is a no-op. */
    @Deprecated
    public static void addEvent(double amount) {}

    /** @deprecated Use ChunkTensionManager directly. */
    @Deprecated
    public static void addMiningTension(String blockId) {}

    /** @deprecated Use ChunkTensionManager directly. */
    @Deprecated
    public static void addMiningTension(String blockId, ServerPlayerEntity player) {
        if (player == null || player.getServer() == null) return;
        com.utdmod.tension.ChunkTensionManager.addMiningTension(
            player.getServerWorld(), new ChunkPos(player.getBlockPos()), blockId);
    }

    /** @deprecated Global tension is now a derived metric; this is a no-op. */
    @Deprecated
    public static void reduceTension(double amount) {}

    /** @deprecated Global tension is now a derived metric; this is a no-op. */
    @Deprecated
    public static void tickGlobalDynamics(double a, double b, long c, double d, double e) {}

    public static void triggerWraithEvent(World world) {
        if (!(world instanceof ServerWorld sw)) return;
        
        ChunkTensionData data = ChunkTensionData.getServerState(sw);
        ChunkPos highestTensionChunk = null;
        double maxTension = 0.0;
        
        for (Map.Entry<ChunkPos, SubstrateState> entry : data.getSubstrateStatesView().entrySet()) {
            ChunkPos pos = entry.getKey();
            if (!sw.isChunkLoaded(pos.x, pos.z)) continue;
            
            double t = SubstrateObservationModel.computeLocalTension(entry.getValue());
            if (t > com.utdmod.tension.TensionThresholds.WRAITH_AGGRESSION_THRESHOLD && t > maxTension) {
                maxTension = t;
                highestTensionChunk = pos;
            }
        }
        
        if (highestTensionChunk == null) return;
        
        int x = highestTensionChunk.getStartX() + 8;
        int z = highestTensionChunk.getStartZ() + 8;
        int y = sw.getTopY(Heightmap.Type.MOTION_BLOCKING_NO_LEAVES, x, z);
        BlockPos pos = new BlockPos(x, y, z);
        
        com.utdmod.entity.TensionWraithEntity wraith = com.utdmod.registry.ModEntities.TENSION_WRAITH.create(sw);
        if (wraith != null) {
            wraith.refreshPositionAfterTeleport(x + 0.5, y, z + 0.5);
            sw.spawnEntity(wraith);
        }
    }

    public static void triggerSerpentEvent(World world) {
        if (!(world instanceof ServerWorld sw)) return;
        
        ChunkTensionData data = ChunkTensionData.getServerState(sw);
        ChunkPos highestTensionChunk = null;
        double maxTension = 0.0;
        
        for (Map.Entry<ChunkPos, SubstrateState> entry : data.getSubstrateStatesView().entrySet()) {
            ChunkPos pos = entry.getKey();
            if (!sw.isChunkLoaded(pos.x, pos.z)) continue;
            
            // Serpent only spawns in ocean biomes
            BlockPos chunkCenter = new BlockPos(pos.getStartX() + 8, 64, pos.getStartZ() + 8);
            if (!sw.getBiome(chunkCenter).isIn(BiomeTags.IS_OCEAN)) continue;
            
            double t = SubstrateObservationModel.computeLocalTension(entry.getValue());
            if (t > TensionThresholds.SERPENT_SPAWN_THRESHOLD && t > maxTension) {
                maxTension = t;
                highestTensionChunk = pos;
            }
        }
        
        if (highestTensionChunk == null) return;
        
        int x = highestTensionChunk.getStartX() + 8;
        int z = highestTensionChunk.getStartZ() + 8;
        int y = sw.getTopY(Heightmap.Type.OCEAN_FLOOR, x, z);
        BlockPos pos = new BlockPos(x, y, z);
        
        com.utdmod.entity.TensionSerpentEntity serpent = com.utdmod.registry.ModEntities.TENSION_SERPENT.create(sw);
        if (serpent != null) {
            serpent.refreshPositionAfterTeleport(x + 0.5, y, z + 0.5);
            sw.spawnEntity(serpent);
        }
    }

    public static TensionManager getServerState(MinecraftServer server) {
        return new TensionManager();
    }

    public float calculateBaseTension(ServerPlayerEntity player) {
        return 0.005f;
    }
}
