package com.utdmod.marl;

import java.util.UUID;

/** Immutable per-entity decision record emitted by the skeleton controller. */
public final class SkeletonDecision {
    private final UUID entityId;
    private final String entityType;
    private final long tick;
    private final int chunkX;
    private final int chunkZ;
    private final long publishedEpochId;
    private final String observationSchemaId;
    private final String policyId;
    private final SkeletonAction requestedAction;
    private final SkeletonAction effectiveAction;
    private final DecisionStatus status;
    private final String reason;
    private final long inferenceNanos;

    public SkeletonDecision(UUID entityId, String entityType, long tick, int chunkX, int chunkZ,
                            long publishedEpochId, String observationSchemaId, String policyId,
                            SkeletonAction requestedAction, SkeletonAction effectiveAction,
                            DecisionStatus status, String reason, long inferenceNanos) {
        this.entityId = entityId;
        this.entityType = entityType;
        this.tick = tick;
        this.chunkX = chunkX;
        this.chunkZ = chunkZ;
        this.publishedEpochId = publishedEpochId;
        this.observationSchemaId = observationSchemaId;
        this.policyId = policyId;
        this.requestedAction = requestedAction;
        this.effectiveAction = effectiveAction;
        this.status = status;
        this.reason = reason;
        this.inferenceNanos = inferenceNanos;
    }

    public UUID entityId() { return entityId; }
    public String entityType() { return entityType; }
    public long tick() { return tick; }
    public int chunkX() { return chunkX; }
    public int chunkZ() { return chunkZ; }
    public long publishedEpochId() { return publishedEpochId; }
    public String observationSchemaId() { return observationSchemaId; }
    public String policyId() { return policyId; }
    public SkeletonAction requestedAction() { return requestedAction; }
    public SkeletonAction effectiveAction() { return effectiveAction; }
    public DecisionStatus status() { return status; }
    public String reason() { return reason; }
    public long inferenceNanos() { return inferenceNanos; }
}
