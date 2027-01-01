package com.utdmod.marl.phase10;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.UUID;

/** Immutable Phase 10 observation sample with explicit published-state provenance. */
public final class Phase10Observation {
    private final String schemaId;
    private final double[] features;
    private final long publishedEpochId;
    private final long publishedTick;
    private final long sampledServerTick;
    private final int chunkX;
    private final int chunkZ;
    private final double entityX;
    private final double entityZ;
    private final int chunkPresenceMask;
    private final UUID receiverId;
    private final Phase9Channels channels;
    private final List<Long> observedContributionIds;

    public Phase10Observation(String schemaId, double[] features, long publishedEpochId,
                              long publishedTick, long sampledServerTick, int chunkX, int chunkZ,
                              double entityX, double entityZ, int chunkPresenceMask,
                              UUID receiverId, Phase9Channels channels,
                              List<Long> observedContributionIds) {
        if (schemaId == null) throw new NullPointerException("schemaId");
        if (!Phase10ObservationContract.isSupportedSchema(schemaId)) {
            throw new IllegalArgumentException("unsupported Phase 10 observation schema: " + schemaId);
        }
        if (features == null || features.length != Phase10ObservationContract.FULL_DIMENSION_V) {
            throw new IllegalArgumentException("Phase 10 observation must have "
                + Phase10ObservationContract.FULL_DIMENSION_V + " features");
        }
        if (channels == null) throw new NullPointerException("channels");
        this.schemaId = schemaId;
        this.features = features.clone();
        this.publishedEpochId = publishedEpochId;
        this.publishedTick = publishedTick;
        this.sampledServerTick = sampledServerTick;
        this.chunkX = chunkX;
        this.chunkZ = chunkZ;
        this.entityX = entityX;
        this.entityZ = entityZ;
        this.chunkPresenceMask = chunkPresenceMask;
        this.receiverId = receiverId;
        this.channels = channels;
        this.observedContributionIds = observedContributionIds == null ? List.of()
            : Collections.unmodifiableList(new ArrayList<>(observedContributionIds));
    }

    public String schemaId() { return schemaId; }
    public double[] features() { return features.clone(); }
    public int dimension() { return features.length; }
    public long publishedEpochId() { return publishedEpochId; }
    public long publishedTick() { return publishedTick; }
    public long sampledServerTick() { return sampledServerTick; }
    public int chunkX() { return chunkX; }
    public int chunkZ() { return chunkZ; }
    public double entityX() { return entityX; }
    public double entityZ() { return entityZ; }
    public int chunkPresenceMask() { return chunkPresenceMask; }
    public UUID receiverId() { return receiverId; }
    public Phase9Channels channels() { return channels; }
    public List<Long> observedContributionIds() { return observedContributionIds; }
    public boolean publishedStateOnly() { return publishedEpochId > 0L; }

    public boolean finite() {
        for (double value : features) {
            if (!Double.isFinite(value)) return false;
        }
        return Double.isFinite(entityX) && Double.isFinite(entityZ);
    }
}
