package com.utdmod.marl;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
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
    private final double[] actionProbabilities;
    private final boolean coordinationApplied;
    private final String coordinationReason;
    private final SkeletonAction coordinationRecommendedAction;
    private final double coordinationSalience;
    private final List<Long> observedContributionIds;

    public SkeletonDecision(UUID entityId, String entityType, long tick, int chunkX, int chunkZ,
                            long publishedEpochId, String observationSchemaId, String policyId,
                            SkeletonAction requestedAction, SkeletonAction effectiveAction,
                            DecisionStatus status, String reason, long inferenceNanos) {
        this(entityId, entityType, tick, chunkX, chunkZ, publishedEpochId, observationSchemaId,
            policyId, requestedAction, effectiveAction, status, reason, inferenceNanos,
            null, false, null, null, 0.0, List.of());
    }

    public SkeletonDecision(UUID entityId, String entityType, long tick, int chunkX, int chunkZ,
                            long publishedEpochId, String observationSchemaId, String policyId,
                            SkeletonAction requestedAction, SkeletonAction effectiveAction,
                            DecisionStatus status, String reason, long inferenceNanos,
                            double[] actionProbabilities, boolean coordinationApplied,
                            String coordinationReason,
                            SkeletonAction coordinationRecommendedAction,
                            double coordinationSalience,
                            List<Long> observedContributionIds) {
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
        this.actionProbabilities = actionProbabilities == null
            ? new double[0] : actionProbabilities.clone();
        this.coordinationApplied = coordinationApplied;
        this.coordinationReason = coordinationReason;
        this.coordinationRecommendedAction = coordinationRecommendedAction;
        this.coordinationSalience = coordinationSalience;
        this.observedContributionIds = observedContributionIds == null
            ? List.of()
            : Collections.unmodifiableList(new ArrayList<>(observedContributionIds));
    }

    public UUID entityId() { return entityId; }
    public String entityType() { return entityType; }
    public long tick() { return tick; }
    public int chunkX() { return chunkX; }
    public int chunkZ() { return chunkZ; }
    public long publishedEpochId() { return publishedEpochId; }
    public String observationSchemaId() { return observationSchemaId; }
    public String policyId() { return policyId; }
    /** Policy-requested action before deterministic coordination override. */
    public SkeletonAction requestedAction() { return requestedAction; }
    public SkeletonAction effectiveAction() { return effectiveAction; }
    public DecisionStatus status() { return status; }
    public String reason() { return reason; }
    public long inferenceNanos() { return inferenceNanos; }
    public double[] actionProbabilities() { return actionProbabilities.clone(); }
    public boolean coordinationApplied() { return coordinationApplied; }
    public String coordinationReason() { return coordinationReason; }
    public SkeletonAction coordinationRecommendedAction() {
        return coordinationRecommendedAction;
    }
    public double coordinationSalience() { return coordinationSalience; }
    public List<Long> observedContributionIds() { return observedContributionIds; }
}
