package com.utdmod.api;

/**
 * Types of events that the UTD event system can deliver.
 *
 * <p>Use {@link UTDEventProvider#getSupportedEventTypes()} to discover which types are
 * actually emitted by the installed UTD version; not all types listed here may be wired in
 * every build.
 */
public enum UTDEventType {

    /**
     * Emitted when a chunk's ecological succession stage changes.
     *
     * <p>Payload fields: {@link UTDEvent#chunkX()}, {@link UTDEvent#chunkZ()},
     * {@link UTDEvent#previousStage()}, {@link UTDEvent#newStage()}.
     *
     * <p>Wired from: {@code RegionEcologyManager.stepLocalEcology}.
     */
    SUCCESSION_CHANGED,

    /**
     * Emitted when a substrate impulse is applied to a chunk through
     * {@code SubstrateEventSink.apply()} or an internal disturbance call.
     *
     * <p>Payload fields: {@link UTDEvent#chunkX()}, {@link UTDEvent#chunkZ()},
     * {@link UTDEvent#disturbanceMagnitude()}.
     *
     * <p>Wired from: {@code SubstrateEventSink.apply} (D1, completed).
     */
    SUBSTRATE_DISTURBED,

    /**
     * Emitted after a field actuator executes against a chunk and produces an outcome.
     *
     * <p>Payload fields: {@link UTDEvent#chunkX()}, {@link UTDEvent#chunkZ()},
     * {@link UTDEvent#actuatorId()}, {@link UTDEvent#actuatorOutcome()}.
     *
     * <p>Wired from: {@code FieldActuatorRegistry.actuateAll} (D2, completed).
     */
    ACTUATOR_EXECUTED,

    /**
     * Emitted when a new region identity is created after a refresh commits.
     *
     * <p>Payload fields: {@link UTDEvent#regionIdentity()}, {@link UTDEvent#previousRegionState()}
     * ({@code "NONE"}), {@link UTDEvent#newRegionState()}, {@link UTDEvent#regionAge()},
     * {@link UTDEvent#regionChunkCount()}.
     *
     * <p>Wired from: {@code RegionManager.applyCommittedRegions}, after atomic publication.
     * Delivered alongside the legacy {@code UTDEnvironmentApi.RegionChangeListener} notification.
     */
    REGION_CREATED,

    /**
     * Emitted when a previously published region identity is not present in the committed refresh
     * and is not merged into another region.
     *
     * <p>Payload fields: identity, previous state, new state ({@code "NONE"}), age, chunk count.
     *
     * <p>Wired from: {@code RegionManager.applyCommittedRegions}, after atomic publication.
     */
    REGION_DESTROYED,

    /**
     * Emitted when a previously published region identity is not present in the committed refresh
     * because all of its chunks became part of a single other region.
     *
     * <p>Payload fields: identity, previous state, target state, age, chunk count, and
     * {@link UTDEvent#mergedIntoIdentity()}.
     *
     * <p>Wired from: {@code RegionManager.applyCommittedRegions}, after atomic publication.
     */
    REGION_MERGED,

    /**
     * Emitted when a region identity survives a refresh but its {@code Region.getState()} value
     * changed.
     *
     * <p>Payload fields: identity, previous state, new state, age, chunk count.
     *
     * <p>Wired from: {@code RegionManager.applyCommittedRegions}, after atomic publication.
     */
    REGION_STATE_CHANGED
}
