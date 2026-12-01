package com.utdmod.api;

import java.util.Map;

/**
 * Immutable, read-only modal view of one chunk: the aspect signature, dominant/secondary aspects,
 * dominance magnitude and total intensity from {@code ModalSemantics}.
 *
 * <p>Modal state is only computed when {@code UTDConfig.modalEnabled = true}. When modal is
 * disabled the provider returns a present snapshot with
 * {@link SnapshotAvailability#UNAVAILABLE}. This lets companions detect the capability at runtime
 * via {@link UTDStateProvider#getCapabilities()} and act accordingly rather than receiving
 * {@code Optional.empty()} (which signals an unloaded chunk).
 *
 * <p>When modal is enabled but the chunk has not yet been interpreted, or its substrate is below
 * the neutral threshold, the snapshot is present with {@link SnapshotAvailability#UNINITIALIZED}
 * and all numeric fields are 0.
 *
 * @param availability      see {@link SnapshotAvailability}
 * @param worldId           registry id of the owning world
 * @param chunkX            chunk x coordinate
 * @param chunkZ            chunk z coordinate
 * @param worldTick         world simulation time when the snapshot was taken
 * @param dominantAspect    name of the dominant aspect type, or {@code "NONE"} when absent
 * @param dominanceMagnitude magnitude of the dominant aspect in {@code [0,1]}
 * @param secondaryAspect   name of the secondary aspect type, or {@code "NONE"} when absent
 * @param totalIntensity    sum of all aspect intensities
 * @param aspectSignature   unmodifiable map of aspect type names to their intensity values
 */
public record ModalSnapshot(
    SnapshotAvailability availability,
    String worldId,
    int chunkX,
    int chunkZ,
    long worldTick,
    String dominantAspect,
    double dominanceMagnitude,
    String secondaryAspect,
    double totalIntensity,
    Map<String, Double> aspectSignature
) {
    /** Modal is disabled in this UTD build/configuration. */
    public static ModalSnapshot unavailable(String worldId, int chunkX, int chunkZ, long worldTick) {
        return new ModalSnapshot(
            SnapshotAvailability.UNAVAILABLE, worldId, chunkX, chunkZ, worldTick,
            "NONE", 0.0, "NONE", 0.0, Map.of());
    }

    /** Modal enabled but the chunk has no modal state yet. */
    public static ModalSnapshot uninitialized(String worldId, int chunkX, int chunkZ, long worldTick) {
        return new ModalSnapshot(
            SnapshotAvailability.UNINITIALIZED, worldId, chunkX, chunkZ, worldTick,
            "NONE", 0.0, "NONE", 0.0, Map.of());
    }
}
