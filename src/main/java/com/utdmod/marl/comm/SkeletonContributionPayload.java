package com.utdmod.marl.comm;

import net.minecraft.util.math.ChunkPos;

import java.util.UUID;

/**
 * Immutable provenance payload carried by a versioned skeleton contribution event.
 * This is the only carrier that bridges skeleton observation/action into the
 * authoritative {@code SubstrateEventSink}; it is not a direct agent message channel.
 */
public record SkeletonContributionPayload(
    UUID contributorId,
    String contributorType,
    ContributionKind kind,
    ChunkPos originChunk,
    long createdTick,
    long expiresAtTick,
    double magnitude,
    UUID receiverId
) {
    public static final int SCHEMA_VERSION = 1;
}
