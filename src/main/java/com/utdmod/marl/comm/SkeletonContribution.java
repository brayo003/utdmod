package com.utdmod.marl.comm;

import net.minecraft.util.math.ChunkPos;

import java.util.UUID;

/**
 * Published skeleton contribution ledger entry. Provenance is preserved across
 * propagation hops: {@link #originId()} identifies the root contribution and
 * {@link #originChunk()} identifies where it was produced.
 */
public record SkeletonContribution(
    long ledgerId,
    long originId,
    UUID contributorId,
    String contributorType,
    ContributionKind kind,
    ChunkPos originChunk,
    ChunkPos chunk,
    long createdTick,
    long propagatedTick,
    double magnitude,
    SkeletonContributionStatus status,
    long epochId,
    long expiresAtTick,
    UUID receiverId,
    int hop
) {
    public static final String SCHEMA_ID = "utd-marl-skeleton-contribution-v1";

    public SkeletonContribution withStatus(SkeletonContributionStatus newStatus) {
        return new SkeletonContribution(ledgerId, originId, contributorId, contributorType, kind,
            originChunk, chunk, createdTick, propagatedTick, magnitude, newStatus, epochId,
            expiresAtTick, receiverId, hop);
    }

    public SkeletonContribution withPublished(long newEpochId) {
        return new SkeletonContribution(ledgerId, originId, contributorId, contributorType, kind,
            originChunk, chunk, createdTick, propagatedTick, magnitude,
            SkeletonContributionStatus.PUBLISHED, newEpochId, expiresAtTick, receiverId, hop);
    }

    public SkeletonContribution withMagnitude(double newMagnitude) {
        return new SkeletonContribution(ledgerId, originId, contributorId, contributorType, kind,
            originChunk, chunk, createdTick, propagatedTick, newMagnitude, status, epochId,
            expiresAtTick, receiverId, hop);
    }

    public SkeletonContribution withPropagatedTick(long tick) {
        return new SkeletonContribution(ledgerId, originId, contributorId, contributorType, kind,
            originChunk, chunk, createdTick, tick, magnitude, status, epochId, expiresAtTick,
            receiverId, hop);
    }

    public boolean isStale(long tick) {
        return expiresAtTick > 0 && tick >= expiresAtTick;
    }

    public boolean isPublished() {
        return status == SkeletonContributionStatus.PUBLISHED;
    }
}
