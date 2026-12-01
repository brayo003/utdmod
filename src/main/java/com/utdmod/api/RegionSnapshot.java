package com.utdmod.api;

/**
 * Immutable, read-only view of the region owning one chunk: the {@code Region} read surface plus
 * the region's persisted {@code RegionHistory} counters.
 *
 * <p>When the chunk is loaded and has stored substrate state but is below the region-formation
 * threshold, the snapshot is present with {@link SnapshotAvailability#NO_REGION}: the chunk fields
 * are valid and every region field is 0. It is never reported as a region with identity 0.
 *
 * @param availability    {@link SnapshotAvailability#AVAILABLE} or {@link SnapshotAvailability#NO_REGION}
 * @param worldId         registry id of the owning world
 * @param chunkX          chunk x coordinate
 * @param chunkZ          chunk z coordinate
 * @param worldTick       world simulation time when the snapshot was taken
 * @param identityId      stable cross-refresh region identity; 0 when there is no region
 * @param state           derived region state name
 * @param age             region age in ticks
 * @param maturity        region maturity
 * @param meanTension     mean derived tension over the region
 * @param maxTension      peak derived tension over the region
 * @param varianceTension variance of derived tension over the region
 * @param activeFraction  fraction of region chunks above the active-tension threshold
 * @param meanDepth       mean substrate field depth
 * @param meanMemory      mean substrate memory
 * @param meanActivation  mean substrate activation
 * @param fracturedChunks number of fractured chunks in the region
 * @param centroidX       region centroid x
 * @param centroidZ       region centroid z
 * @param chunkCount      number of chunks in the region
 * @param treesCut        persisted count of trees cut in the region
 * @param blocksMined     persisted count of blocks mined in the region
 * @param firesStarted    persisted count of fires started in the region
 * @param structuresBuilt persisted count of structures built in the region
 * @param animalsKilled   persisted count of animals killed in the region
 * @param cropsHarvested  persisted count of crops harvested in the region
 * @param historyAge      persisted region-history age in ticks
 */
public record RegionSnapshot(
    SnapshotAvailability availability,
    String worldId,
    int chunkX,
    int chunkZ,
    long worldTick,
    int identityId,
    String state,
    int age,
    double maturity,
    double meanTension,
    double maxTension,
    double varianceTension,
    double activeFraction,
    double meanDepth,
    double meanMemory,
    double meanActivation,
    int fracturedChunks,
    double centroidX,
    double centroidZ,
    int chunkCount,
    long treesCut,
    long blocksMined,
    long firesStarted,
    long structuresBuilt,
    long animalsKilled,
    long cropsHarvested,
    long historyAge
) {
    /** Present snapshot for a loaded chunk with no stored substrate state. */
    public static RegionSnapshot uninitialized(String worldId, int chunkX, int chunkZ, long worldTick) {
        RegionSnapshot snapshot = noRegion(worldId, chunkX, chunkZ, worldTick);
        return new RegionSnapshot(
            SnapshotAvailability.UNINITIALIZED, snapshot.worldId(), snapshot.chunkX(), snapshot.chunkZ(),
            snapshot.worldTick(), snapshot.identityId(), snapshot.state(), snapshot.age(),
            snapshot.maturity(), snapshot.meanTension(), snapshot.maxTension(), snapshot.varianceTension(),
            snapshot.activeFraction(), snapshot.meanDepth(), snapshot.meanMemory(), snapshot.meanActivation(),
            snapshot.fracturedChunks(), snapshot.centroidX(), snapshot.centroidZ(), snapshot.chunkCount(),
            snapshot.treesCut(), snapshot.blocksMined(), snapshot.firesStarted(), snapshot.structuresBuilt(),
            snapshot.animalsKilled(), snapshot.cropsHarvested(), snapshot.historyAge());
    }

    /** Present snapshot for a loaded chunk whose substrate is below the region-formation threshold. */
    public static RegionSnapshot noRegion(String worldId, int chunkX, int chunkZ, long worldTick) {
        return new RegionSnapshot(
            SnapshotAvailability.NO_REGION, worldId, chunkX, chunkZ, worldTick,
            0, "NONE", 0, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
            0, 0.0, 0.0, 0,
            0L, 0L, 0L, 0L, 0L, 0L, 0L);
    }
}
