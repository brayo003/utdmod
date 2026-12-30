package com.utdmod.mob;

import com.utdmod.core.TensionTraceClock;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.tension.ChunkTensionData;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerChunkEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;

import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Bounded zombie-activity contribution into the authoritative Java substrate impulse path.
 * Disabled by default; coordinates are attributed to each zombie's own chunk, and impulses
 * are injected only through {@link ChunkTensionData#addInstantaneousImpulse(ChunkPos, double)}.
 */
public final class ZombieSubstrateContributionService {
    public record ContributionReport(int inputChunks, int contributedChunks, int skippedCooldown,
                                     int skippedZero, double totalImpulse,
                                     Map<ChunkPos, Double> impulsesByChunk) {}

    private static final ZombieSubstrateContributionMetrics METRICS =
        new ZombieSubstrateContributionMetrics();
    private static final Map<ChunkPos, Long> LAST_APPLIED_TICK = new HashMap<>();

    private ZombieSubstrateContributionService() {}

    public static ZombieSubstrateContributionMetrics metrics() { return METRICS; }

    public static void registerLifecycle() {
        ServerChunkEvents.CHUNK_UNLOAD.register((world, chunk) -> {
            if (chunk != null) onChunkUnloaded(chunk.getPos());
        });
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> clear());
    }

    public static void onChunkUnloaded(ChunkPos pos) {
        if (pos != null) LAST_APPLIED_TICK.remove(pos);
    }

    public static void clear() { LAST_APPLIED_TICK.clear(); }

    public static void resetForTests() {
        LAST_APPLIED_TICK.clear();
        METRICS.reset();
    }

    /** Authoritative injection seam used by the live adapter and headless causal tests. */
    public static ContributionReport applyCounts(ChunkTensionData data,
                                                 Map<ChunkPos, Integer> countsByChunk,
                                                 long tick) {
        METRICS.recordEvaluation();
        if (!ZombieSubstrateContributionConfig.enabled) {
            METRICS.recordDisabled();
            return new ContributionReport(0, 0, 0, 0, 0.0, Map.of());
        }
        if (data == null || countsByChunk == null || countsByChunk.isEmpty()) {
            return new ContributionReport(0, 0, 0, 0, 0.0, Map.of());
        }
        Map<ChunkPos, Integer> clean = new LinkedHashMap<>();
        int zeroSkipped = 0;
        for (Map.Entry<ChunkPos, Integer> e : countsByChunk.entrySet()) {
            if (e.getKey() == null) continue;
            Integer count = e.getValue();
            if (count == null || count <= 0) {
                zeroSkipped++;
                METRICS.recordZeroCount();
                continue;
            }
            clean.put(e.getKey(), count);
        }
        Map<ChunkPos, Double> planned = ZombieSubstrateContribution.impulsesByChunk(clean,
            ZombieSubstrateContributionConfig.perZombie,
            ZombieSubstrateContributionConfig.maxZombiesPerChunk,
            ZombieSubstrateContributionConfig.maxImpulsePerChunk);
        int contributed = 0;
        int cooldownSkipped = 0;
        double total = 0.0;
        Map<ChunkPos, Double> applied = new LinkedHashMap<>();
        int cooldown = ZombieSubstrateContributionConfig.cooldownTicks;
        for (Map.Entry<ChunkPos, Double> e : planned.entrySet()) {
            ChunkPos pos = e.getKey();
            double impulse = e.getValue();
            if (!(impulse > 0.0) || !Double.isFinite(impulse)) continue;
            Long last = LAST_APPLIED_TICK.get(pos);
            if (last != null && cooldown > 0 && tick - last < cooldown) {
                cooldownSkipped++;
                METRICS.recordCooldown();
                continue;
            }
            data.addInstantaneousImpulse(pos, impulse);
            LAST_APPLIED_TICK.put(pos, tick);
            applied.put(pos, impulse);
            total += impulse;
            contributed++;
            METRICS.recordContribution(impulse);
        }
        return new ContributionReport(clean.size(), contributed, cooldownSkipped, zeroSkipped,
            total, java.util.Collections.unmodifiableMap(applied));
    }

    /** Live adapter: exact vanilla EntityType.ZOMBIE only (variants excluded). */
    public static ActuatorOutcome actuateChunk(ServerWorld world, ChunkInterpretation interpretation) {
        if (!ZombieSubstrateContributionConfig.enabled) return ActuatorOutcome.NO_CHANGE;
        if (world == null || interpretation == null || interpretation.chunkPos == null
            || interpretation.semantics == null) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        ChunkPos chunkPos = interpretation.chunkPos;
        if (!SpatialBehaviorHelper.isChunkLoaded(world, chunkPos)) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        Box area = new Box(chunkPos.getStartX(), world.getBottomY(), chunkPos.getStartZ(),
            chunkPos.getStartX() + 16, world.getTopY(), chunkPos.getStartZ() + 16);
        Map<ChunkPos, Integer> counts = new HashMap<>();
        int zombies = 0;
        for (MobEntity mob : world.getEntitiesByClass(MobEntity.class, area,
                e -> e != null && e.isAlive() && e.getType() == EntityType.ZOMBIE)) {
            ChunkPos zombieChunk = new ChunkPos(mob.getBlockPos());
            counts.merge(zombieChunk, 1, Integer::sum);
            zombies++;
        }
        if (zombies == 0) return ActuatorOutcome.NO_TARGET;
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        ContributionReport report = applyCounts(data, counts, TensionTraceClock.getServerTick());
        return report.contributedChunks() > 0 ? ActuatorOutcome.SUCCESS : ActuatorOutcome.NO_CHANGE;
    }
}
