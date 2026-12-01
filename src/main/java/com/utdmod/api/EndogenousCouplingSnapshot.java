package com.utdmod.api;

/**
 * Immutable, read-only view of the endogenous ecological-to-substrate coupling for one chunk.
 *
 * <p>This exposes the two forcing signals that the ecological layer continuously contributes to the
 * substrate integration: organic memory forcing (driven by litter and soil maturity) and structural
 * depth forcing (driven by soil maturity and woody structure). These are the values computed by
 * {@code EcologicalEndogenousCoupling.signal()} on each integration step.
 *
 * <p>A companion can use this to observe the strength of the coupling at any location — for
 * example to detect whether a mature forest is actively sustaining substrate memory, or whether a
 * disturbed chunk has lost its ecological forcing.
 *
 * <p>When the chunk has no local ecology state the snapshot is present with
 * {@link SnapshotAvailability#UNINITIALIZED} and both forcing values are 0.
 *
 * @param availability           see {@link SnapshotAvailability}
 * @param worldId                registry id of the owning world
 * @param chunkX                 chunk x coordinate
 * @param chunkZ                 chunk z coordinate
 * @param worldTick              world simulation time when the snapshot was taken
 * @param organicMemoryForcing   ecological driver for substrate Memory in {@code [0,1]};
 *                               computed as {@code 0.60·litter + 0.40·soilMaturity}
 * @param structuralDepthForcing ecological driver for substrate Depth in {@code [0,1]};
 *                               computed as {@code 0.65·soilMaturity + 0.35·min(1, tree + 0.5·shrub)}
 * @param isZero                 true when both forcing values are exactly 0 (uncoupled baseline)
 */
public record EndogenousCouplingSnapshot(
    SnapshotAvailability availability,
    String worldId,
    int chunkX,
    int chunkZ,
    long worldTick,
    double organicMemoryForcing,
    double structuralDepthForcing,
    boolean isZero
) {
    /** Present snapshot for a chunk with no local ecology state. */
    public static EndogenousCouplingSnapshot uninitialized(String worldId, int chunkX, int chunkZ, long worldTick) {
        return new EndogenousCouplingSnapshot(
            SnapshotAvailability.UNINITIALIZED, worldId, chunkX, chunkZ, worldTick,
            0.0, 0.0, true);
    }
}
