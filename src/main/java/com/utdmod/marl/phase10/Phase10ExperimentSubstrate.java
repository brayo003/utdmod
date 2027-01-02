package com.utdmod.marl.phase10;

import com.utdmod.tension.ChunkTensionData;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.List;

/**
 * Explicit, experiment-scoped substrate initialization shared by the headless simulator and
 * the production server runtime.
 *
 * <p>Contract:
 * <ul>
 *   <li>Only the 9x9 chunk candidate region centred on the configured origin chunk is touched.
 *       Nothing outside the Phase 10 experiment region is initialized or modified.</li>
 *   <li>Each loaded candidate chunk receives a substrate state through the authoritative
 *       {@link ChunkTensionData#getOrCreateSubstrateState(ChunkPos)} lifecycle. Unloaded chunks
 *       are skipped: no state is fabricated and they remain absent from the published view and
 *       from the five-position presence mask.</li>
 *   <li>The loaded candidates are integrated once through the authoritative
 *       {@link ChunkTensionData#integrateAllSubstrateStates(ServerWorld, Iterable)} path, which
 *       publishes one committed epoch snapshot before any observation is sampled.</li>
 *   <li>Contribution history starts empty at this epoch; the epoch publication also publishes
 *       an empty contribution ledger snapshot.</li>
 *   <li>The five observation positions are SELF (0,0), N (0,-1), S (0,+1), W (-1,0), E (+1,0)
 *       chunk offsets relative to the observing entity's chunk. Presence is derived solely from
 *       the published substrate view at those exact positions.</li>
 * </ul>
 */
public final class Phase10ExperimentSubstrate {
    /** Chunk radius of the frozen 9x9 experiment candidate region. */
    public static final int REGION_RADIUS_CHUNKS = 4;

    public record Initialization(List<ChunkPos> candidates, List<ChunkPos> materialized,
                                 List<ChunkPos> existing, List<ChunkPos> unloaded,
                                 long publishedEpochId, long publishedTick) {
        public Initialization {
            candidates = List.copyOf(candidates);
            materialized = List.copyOf(materialized);
            existing = List.copyOf(existing);
            unloaded = List.copyOf(unloaded);
        }
    }

    private Phase10ExperimentSubstrate() {}

    /** Deterministic candidate order matching the headless simulator: dx outer, dz inner. */
    public static List<ChunkPos> candidates(int originChunkX, int originChunkZ) {
        List<ChunkPos> out = new ArrayList<>();
        for (int dx = -REGION_RADIUS_CHUNKS; dx <= REGION_RADIUS_CHUNKS; dx++) {
            for (int dz = -REGION_RADIUS_CHUNKS; dz <= REGION_RADIUS_CHUNKS; dz++) {
                out.add(new ChunkPos(originChunkX + dx, originChunkZ + dz));
            }
        }
        return out;
    }

    /**
     * Materialize and publish the experiment substrate epoch before any Phase 10 observation.
     * Must be called on the authoritative server thread.
     */
    public static Initialization initialize(ChunkTensionData data, ServerWorld world,
                                            int originChunkX, int originChunkZ) {
        if (data == null) throw new NullPointerException("data");
        if (world == null) throw new NullPointerException("world");
        List<ChunkPos> all = candidates(originChunkX, originChunkZ);
        List<ChunkPos> materials = new ArrayList<>();
        List<ChunkPos> existing = new ArrayList<>();
        List<ChunkPos> unloaded = new ArrayList<>();
        List<ChunkPos> loadedCandidates = new ArrayList<>();
        for (ChunkPos pos : all) {
            if (!world.isChunkLoaded(pos.x, pos.z)) {
                unloaded.add(pos);
                continue;
            }
            boolean present = data.getSubstrateState(pos) != null;
            data.getOrCreateSubstrateState(pos);
            if (present) existing.add(pos); else materials.add(pos);
            loadedCandidates.add(pos);
        }
        // Keep epoch identity monotonic even if the production scheduler already published
        // epochs in this world before the experiment was activated.
        data.reserveNextIntegrationEpochId(data.getPublishedEpochId() + 1L);
        if (!loadedCandidates.isEmpty()) {
            java.util.function.Predicate<ChunkPos> filter =
                data.hasExperimentIntegrationRegion() ? data::isExperimentOwned : null;
            data.integrateAllSubstrateStates(world, loadedCandidates, filter);
        }
        continueScheduler(data);
        return new Initialization(all, materials, existing, unloaded,
            data.getPublishedEpochId(), data.getPublishedTick());
    }

    /**
     * Publish one experiment stage epoch over the already-materialized loaded candidate region.
     * Used at the same stage boundaries as the headless simulator: send-stage publication after
     * the contribution is accepted. Missing/unloaded states are never fabricated.
     */
    public static Initialization publishExperimentEpoch(ChunkTensionData data, ServerWorld world,
                                                        int originChunkX, int originChunkZ) {
        if (data == null) throw new NullPointerException("data");
        if (world == null) throw new NullPointerException("world");
        List<ChunkPos> all = candidates(originChunkX, originChunkZ);
        List<ChunkPos> loadedExisting = new ArrayList<>();
        List<ChunkPos> existing = new ArrayList<>();
        List<ChunkPos> unloaded = new ArrayList<>();
        for (ChunkPos pos : all) {
            if (!world.isChunkLoaded(pos.x, pos.z)) {
                unloaded.add(pos);
                continue;
            }
            if (data.getSubstrateState(pos) != null) {
                existing.add(pos);
                loadedExisting.add(pos);
            }
        }
        data.reserveNextIntegrationEpochId(data.getPublishedEpochId() + 1L);
        if (!loadedExisting.isEmpty()) {
            java.util.function.Predicate<ChunkPos> filter =
                data.hasExperimentIntegrationRegion() ? data::isExperimentOwned : null;
            data.integrateAllSubstrateStates(world, loadedExisting, filter);
        }
        continueScheduler(data);
        return new Initialization(all, List.of(), existing, unloaded,
            data.getPublishedEpochId(), data.getPublishedTick());
    }

    private static void continueScheduler(ChunkTensionData data) {
        if (data.getProductionScheduler() != null) {
            data.getProductionScheduler().continueAfterPublishedEpoch(data.getPublishedEpochId());
        }
    }
}
