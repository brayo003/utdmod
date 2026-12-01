package com.utdmod.api;

/**
 * Immutable, read-only raw substrate view of one chunk: the six field variables (A, M, D, T, S, B)
 * plus derived local tension and traversal exposure.
 *
 * <p>This exposes the raw substrate numbers that were previously only accessible through the older
 * {@link UTDEnvironmentApi.EnvironmentSnapshot}. The new snapshot lives on
 * {@link UTDStateProvider#getSubstrate} so companions using the modern provider interface do not
 * need to reach back to the legacy API.
 *
 * <p>When the chunk is loaded but has no stored substrate state, the snapshot is present with
 * {@link SnapshotAvailability#UNINITIALIZED} and all numeric fields are 0.
 *
 * @param availability        see {@link SnapshotAvailability}; never {@link SnapshotAvailability#NO_REGION}
 * @param worldId             registry id of the owning world, e.g. {@code "minecraft:overworld"}
 * @param chunkX              chunk x coordinate
 * @param chunkZ              chunk z coordinate
 * @param worldTick           world simulation time when the snapshot was taken
 * @param activation          substrate activation field A
 * @param memory              substrate memory field M
 * @param fieldDepth          substrate field depth D
 * @param transport           substrate transport field T (inter-chunk flux)
 * @param structuralResistance substrate structural resistance S; 0.5 is neutral
 * @param baseline            substrate baseline B (slowly adapting equilibrium)
 * @param localTension        derived local tension T(x) = f(A, M, D, ...)
 * @param traversalExposure   accumulated foot-traffic exposure in block-distance units
 */
public record SubstrateSnapshot(
    SnapshotAvailability availability,
    String worldId,
    int chunkX,
    int chunkZ,
    long worldTick,
    double activation,
    double memory,
    double fieldDepth,
    double transport,
    double structuralResistance,
    double baseline,
    double localTension,
    double traversalExposure
) {
    /** Present snapshot for a loaded chunk with no stored substrate state. */
    public static SubstrateSnapshot uninitialized(String worldId, int chunkX, int chunkZ, long worldTick) {
        return new SubstrateSnapshot(
            SnapshotAvailability.UNINITIALIZED, worldId, chunkX, chunkZ, worldTick,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    }
}
