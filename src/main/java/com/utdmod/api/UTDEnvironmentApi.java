package com.utdmod.api;

import com.utdmod.core.Region;
import com.utdmod.core.RegionManager;
import com.utdmod.ecology.RegionEcologyManager;
import com.utdmod.ecology.RegionHistory;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateObservationModel;
import com.utdmod.tension.SubstrateState;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.Consumer;

import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

/**
 * Read-only, server-thread API for companion mods.
 *
 * <p>This is the middleware-facing surface: it exposes <em>derived</em> environmental state
 * (local tension, substrate summary, region identity/state/age/history, foot-traffic exposure)
 * without leaking mutable internals. Writes go through {@link SubstrateEventSink}, not here.
 *
 * <p>Contract:
 * <ul>
 *   <li>{@link #snapshot} never force-loads a chunk. If the chunk is unloaded, the snapshot is
 *       {@link Availability#CHUNK_UNLOADED} and all numeric values are 0. Callers must check
 *       {@link EnvironmentSnapshot#availability()} before interpreting values.</li>
 *   <li>{@link Availability#UNINITIALIZED} means the chunk is loaded but has no stored substrate
 *       state (it was never perturbed). The numeric values are 0, but this is explicitly
 *       <em>not</em> the same as a genuine zero-valued substrate record.</li>
 *   <li>{@link Availability#NO_REGION} means the chunk is loaded, has stored substrate state, but
 *       the substrate is below the region-formation threshold. Region fields are 0; chunk fields
 *       are valid.</li>
 *   <li>Listeners run on the server thread. They must not mutate world or substrate state.</li>
 *   <li>Unknown/missing data is never represented as a misleading zero-only region record.</li>
 *   <li>All queries are server-thread only: {@link #snapshot} throws {@link IllegalStateException}
 *       when called off the owning server thread.</li>
 * </ul>
 *
 * <p>API version is explicit so a companion can refuse incompatible UTD versions instead of
 * guessing. Additive fields may appear in later versions; check {@link #API_VERSION}.
 */
public final class UTDEnvironmentApi {

    /** Bumped when an existing method's contract changes; additive fields do not bump. */
    public static final int API_VERSION = 1;

    private UTDEnvironmentApi() {}

    public enum Availability {
        /** Chunk loaded; substrate and (if any) region values are valid. */
        AVAILABLE,
        /**
         * Chunk loaded but has no stored substrate state (never perturbed). All numeric values
         * are 0; this is deliberately distinct from {@link #NO_REGION}, which requires a real
         * substrate record whose tension is merely below the region-formation threshold.
         */
        UNINITIALIZED,
        /** Chunk loaded; substrate valid but no active region (region fields are 0). */
        NO_REGION,
        /** Chunk not loaded; nothing was read. */
        CHUNK_UNLOADED,
        /** No world/server available. */
        UNAVAILABLE
    }

    /**
     * Immutable snapshot of one chunk's environmental state.
     *
     * @param localTension        derived local tension T(x)
     * @param traversalExposure   accumulated foot-traffic exposure (block-distance units)
     * @param regionIdentity      0 when there is no region
     */
    public record EnvironmentSnapshot(
        Availability availability,
        String world,
        int chunkX,
        int chunkZ,
        double localTension,
        double activation,
        double memory,
        double fieldDepth,
        double transport,
        double structuralResistance,
        double traversalExposure,
        int regionIdentity,
        String regionState,
        int regionAge,
        double regionMaturity,
        int regionChunks,
        long treesCut,
        long blocksMined,
        long firesStarted,
        long structuresBuilt,
        long animalsKilled,
        long cropsHarvested
    ) {
        public boolean hasRegion() {
            return regionIdentity > 0;
        }
    }

    public enum RegionChangeType { CREATED, STATE_CHANGED, DESTROYED, MERGED }

    public record RegionChange(
        RegionChangeType type,
        int identityId,
        String world,
        String previousState,
        String newState,
        int age,
        int chunkCount,
        int mergedIntoIdentity
    ) {}

    @FunctionalInterface
    public interface RegionChangeListener extends Consumer<RegionChange> {}

    private static final List<RegionChangeListener> LISTENERS = new CopyOnWriteArrayList<>();

    /** @return an unregister handle */
    public static Runnable registerRegionChangeListener(RegionChangeListener listener) {
        if (listener == null) {
            return () -> {};
        }
        LISTENERS.add(listener);
        return () -> LISTENERS.remove(listener);
    }

    /**
     * Read one chunk. Never force-loads. Safe to call from the server thread.
     */
    public static EnvironmentSnapshot snapshot(ServerWorld world, ChunkPos pos) {
        if (world == null || pos == null) {
            return empty(Availability.UNAVAILABLE, "unknown", pos == null ? 0 : pos.x, pos == null ? 0 : pos.z);
        }
        MinecraftServer server = world.getServer();
        if (server != null && !server.isOnThread()) {
            throw new IllegalStateException(
                "UTDEnvironmentApi.snapshot must be called on the server thread");
        }
        String worldId = world.getRegistryKey().getValue().toString();
        if (!world.isChunkLoaded(pos.x, pos.z)) {
            return empty(Availability.CHUNK_UNLOADED, worldId, pos.x, pos.z);
        }

        ChunkTensionData data = ChunkTensionData.getServerState(world);
        SubstrateState substrate = data.getSubstrateStatesView().get(pos);
        if (substrate == null) {
            // Loaded chunk with no stored substrate record: report an explicit uninitialized
            // state rather than fabricating a synthetic zero substrate and reporting NO_REGION.
            return empty(Availability.UNINITIALIZED, worldId, pos.x, pos.z);
        }
        double localTension = SubstrateObservationModel.computeLocalTension(substrate);
        double exposure = data.getTraversalExposure(pos);

        Region region = RegionManager.getRegionForChunk(world, pos);
        if (region == null) {
            return new EnvironmentSnapshot(
                Availability.NO_REGION, worldId, pos.x, pos.z,
                localTension, substrate.getActivation(), substrate.getMemory(),
                substrate.getFieldDepth(), substrate.getTransport(),
                substrate.getStructuralResistance(), exposure,
                0, "NONE", 0, 0.0, 0,
                0, 0, 0, 0, 0, 0);
        }

        RegionHistory history = historyFor(region.getIdentityId());
        return new EnvironmentSnapshot(
            Availability.AVAILABLE, worldId, pos.x, pos.z,
            localTension, substrate.getActivation(), substrate.getMemory(),
            substrate.getFieldDepth(), substrate.getTransport(),
            substrate.getStructuralResistance(), exposure,
            region.getIdentityId(), region.getState().name(), region.getAge(),
            region.getMaturity(), region.getChunkCount(),
            history.getTreesCut(), history.getBlocksMined(), history.getFiresStarted(),
            history.getStructuresBuilt(), history.getAnimalsKilled(), history.getCropsHarvested());
    }

    /**
     * Targeted region-history lookup. Returns a defensive copy for one identity instead of
     * snapshotting the entire ecology map on every call.
     */
    private static RegionHistory historyFor(int identityId) {
        RegionHistory history = RegionEcologyManager.historyState(identityId);
        return history == null ? new RegionHistory() : history;
    }

    private static EnvironmentSnapshot empty(Availability availability, String world, int x, int z) {
        return new EnvironmentSnapshot(
            availability, world, x, z,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0, "NONE", 0, 0.0, 0,
            0, 0, 0, 0, 0, 0);
    }

    /**
     * Internal hook used by {@link RegionManager}. Public only because the caller lives in a
     * different package; companion mods should register listeners instead of firing events.
     */
    public static void notifyRegionChange(RegionChange change) {
        if (change == null || LISTENERS.isEmpty()) {
            return;
        }
        for (RegionChangeListener listener : LISTENERS) {
            try {
                listener.accept(change);
            } catch (RuntimeException ignored) {
                // A faulty companion listener must not break substrate integration.
            }
        }
    }

    /** Test seam: number of listeners currently registered. */
    public static int listenerCount() {
        return LISTENERS.size();
    }

    /**
     * Drop every registered listener. Called from {@code SERVER_STOPPING} so the static listener
     * list cannot leak stale registrations across server restarts in one JVM.
     */
    public static void clearListeners() {
        LISTENERS.clear();
    }
}
