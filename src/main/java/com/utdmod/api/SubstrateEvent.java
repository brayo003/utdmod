package com.utdmod.api;

import com.utdmod.marl.comm.SkeletonContributionPayload;
import com.utdmod.tension.AspectType;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;

import java.util.Collections;
import java.util.EnumMap;
import java.util.Map;

/**
 * Third-party / adapter event for the multi-aspect substrate API (Stage C).
 * Adapters must not mutate A/M/D/S/B directly — submit validated events instead.
 */
public final class SubstrateEvent {
    public static final int SCHEMA_VERSION = 1;
    public static final double MAX_ASPECT_INPUT = 1.0;
    public static final double MAX_DISTURBANCE = 2.0;

    public final Identifier sourceId;
    public final int mappingVersion;
    public final Identifier eventType;
    public final Identifier dimension;
    public final ChunkPos chunk;
    public final long gameTime;
    public final Map<AspectType, Double> aspectInputs;
    public final double disturbanceMagnitude;
    /**
     * Optional versioned skeleton-contribution provenance payload. Null for ordinary
     * third-party/integration events. The sink processes it through the same validated
     * boundary as all other events.
     */
    public final SkeletonContributionPayload skeletonContribution;

    public SubstrateEvent(Identifier sourceId,
                          int mappingVersion,
                          Identifier eventType,
                          Identifier dimension,
                          ChunkPos chunk,
                          long gameTime,
                          Map<AspectType, Double> aspectInputs,
                          double disturbanceMagnitude) {
        this(sourceId, mappingVersion, eventType, dimension, chunk, gameTime, aspectInputs,
            disturbanceMagnitude, null);
    }

    public SubstrateEvent(Identifier sourceId,
                          int mappingVersion,
                          Identifier eventType,
                          Identifier dimension,
                          ChunkPos chunk,
                          long gameTime,
                          Map<AspectType, Double> aspectInputs,
                          double disturbanceMagnitude,
                          SkeletonContributionPayload skeletonContribution) {
        this.sourceId = sourceId;
        this.mappingVersion = mappingVersion;
        this.eventType = eventType;
        this.dimension = dimension;
        this.chunk = chunk;
        this.gameTime = gameTime;
        EnumMap<AspectType, Double> copy = new EnumMap<>(AspectType.class);
        if (aspectInputs != null) {
            copy.putAll(aspectInputs);
        }
        this.aspectInputs = Collections.unmodifiableMap(copy);
        this.disturbanceMagnitude = disturbanceMagnitude;
        this.skeletonContribution = skeletonContribution;
    }
}
