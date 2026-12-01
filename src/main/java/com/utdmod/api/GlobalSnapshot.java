package com.utdmod.api;

/**
 * Immutable, read-only world-wide snapshot: the global tension statistics, storm status and
 * corruption level derived by {@code TensionManager}.
 *
 * <p>Global state is not per-chunk, so {@link UTDStateProvider#getGlobal} never reports
 * {@link SnapshotAvailability#UNINITIALIZED}: either the world is available and the values are
 * valid, or no world was supplied and the result is {@code Optional.empty()}.
 *
 * @param availability   {@link SnapshotAvailability#AVAILABLE}
 * @param worldId        registry id of the owning world
 * @param worldTick      world simulation time when the snapshot was taken
 * @param meanTension    global mean derived tension
 * @param maxTension     global peak derived tension
 * @param variance       global variance of derived tension
 * @param activeFraction global fraction of active chunks
 * @param meanDepth      global mean substrate field depth
 * @param meanMemory     global mean substrate memory
 * @param stormActive    whether a tension storm is currently active
 * @param corruptionLevel current corruption level
 * @param activeRegionCount number of currently active regions
 */
public record GlobalSnapshot(
    SnapshotAvailability availability,
    String worldId,
    long worldTick,
    double meanTension,
    double maxTension,
    double variance,
    double activeFraction,
    double meanDepth,
    double meanMemory,
    boolean stormActive,
    int corruptionLevel,
    int activeRegionCount
) {
}
