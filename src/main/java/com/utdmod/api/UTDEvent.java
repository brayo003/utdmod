package com.utdmod.api;

/**
 * Immutable event payload delivered by {@link UTDEventProvider}.
 *
 * <p>All fields are present on every event; fields that are not relevant to a given
 * {@link UTDEventType} carry their documented zero/null/empty value. This avoids per-type
 * subclasses while keeping the record simple and garbage-free for listeners.
 *
 * <p>Field presence by event type:
 * <ul>
 *   <li>{@link UTDEventType#SUCCESSION_CHANGED} — worldId, worldTick, chunkX, chunkZ,
 *       previousStage, newStage</li>
 *   <li>{@link UTDEventType#SUBSTRATE_DISTURBED} — worldId, worldTick, chunkX, chunkZ,
 *       disturbanceMagnitude</li>
 *   <li>{@link UTDEventType#ACTUATOR_EXECUTED} — worldId, worldTick, chunkX, chunkZ,
 *       actuatorId, actuatorOutcome</li>
 *   <li>{@link UTDEventType#REGION_CREATED} / {@link UTDEventType#REGION_DESTROYED} /
 *       {@link UTDEventType#REGION_MERGED} / {@link UTDEventType#REGION_STATE_CHANGED} — worldId,
 *       worldTick, regionIdentity, previousRegionState, newRegionState, regionAge,
 *       regionChunkCount, mergedIntoIdentity</li>
 * </ul>
 *
 * @param type                the event type
 * @param worldId             registry id of the world in which the event occurred
 * @param worldTick           server tick at which the event was emitted
 * @param chunkX              chunk x coordinate of the affected chunk, or 0 when not applicable
 * @param chunkZ              chunk z coordinate of the affected chunk, or 0 when not applicable
 * @param previousStage       previous succession stage name, or {@code ""} when not applicable
 * @param newStage            new succession stage name, or {@code ""} when not applicable
 * @param disturbanceMagnitude bounded disturbance magnitude in {@code [0,2]}, or 0 when not applicable
 * @param actuatorId          actuator identifier string, or {@code ""} when not applicable
 * @param actuatorOutcome     actuator outcome description, or {@code ""} when not applicable
 * @param regionIdentity      stable region identity for a region lifecycle event, else 0
 * @param previousRegionState region state name before the transition, or {@code ""} when not
 *                            applicable; {@code "NONE"} for the previous state of a newly created
 *                            region, or the new state of a destroyed region
 * @param newRegionState      region state name after the transition, or {@code ""} when not
 *                            applicable
 * @param regionAge           region age in ticks, or 0 when not applicable
 * @param regionChunkCount    number of chunks in the region, or 0 when not applicable
 * @param mergedIntoIdentity  the identity a merged region became part of; 0 when not applicable
 */
public record UTDEvent(
    UTDEventType type,
    String worldId,
    long worldTick,
    int chunkX,
    int chunkZ,
    String previousStage,
    String newStage,
    double disturbanceMagnitude,
    String actuatorId,
    String actuatorOutcome,
    int regionIdentity,
    String previousRegionState,
    String newRegionState,
    int regionAge,
    int regionChunkCount,
    int mergedIntoIdentity
) {
    /** Convenience factory for a SUCCESSION_CHANGED event. */
    public static UTDEvent successionChanged(String worldId, long worldTick,
                                             int chunkX, int chunkZ,
                                             String previousStage, String newStage) {
        return new UTDEvent(UTDEventType.SUCCESSION_CHANGED, worldId, worldTick,
            chunkX, chunkZ, previousStage, newStage, 0.0, "", "",
            0, "", "", 0, 0, 0);
    }

    /** Convenience factory for a SUBSTRATE_DISTURBED event. */
    public static UTDEvent substratDisturbed(String worldId, long worldTick,
                                              int chunkX, int chunkZ,
                                              double disturbanceMagnitude) {
        return new UTDEvent(UTDEventType.SUBSTRATE_DISTURBED, worldId, worldTick,
            chunkX, chunkZ, "", "", disturbanceMagnitude, "", "",
            0, "", "", 0, 0, 0);
    }

    /** Convenience factory for an ACTUATOR_EXECUTED event. */
    public static UTDEvent actuatorExecuted(String worldId, long worldTick,
                                             int chunkX, int chunkZ,
                                             String actuatorId, String actuatorOutcome) {
        return new UTDEvent(UTDEventType.ACTUATOR_EXECUTED, worldId, worldTick,
            chunkX, chunkZ, "", "", 0.0, actuatorId, actuatorOutcome,
            0, "", "", 0, 0, 0);
    }

    /**
     * Convenience factory for a region lifecycle event
     * ({@link UTDEventType#REGION_CREATED}, {@link UTDEventType#REGION_DESTROYED},
     * {@link UTDEventType#REGION_MERGED}, {@link UTDEventType#REGION_STATE_CHANGED}).
     *
     * @param type the region lifecycle event type
     */
    public static UTDEvent regionEvent(UTDEventType type, String worldId, long worldTick,
                                       int regionIdentity, String previousRegionState,
                                       String newRegionState, int regionAge, int regionChunkCount,
                                       int mergedIntoIdentity) {
        return new UTDEvent(type, worldId, worldTick,
            0, 0, "", "", 0.0, "", "",
            regionIdentity, previousRegionState, newRegionState, regionAge, regionChunkCount,
            mergedIntoIdentity);
    }
}
