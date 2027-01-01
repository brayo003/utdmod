package com.utdmod.marl.phase10;

import com.utdmod.marl.phase9.Phase9Channels;
import java.util.List;
import java.util.UUID;

public final class Phase10Observation {
    private final double[] features;
    private final long publishedEpochId;
    private final long publishedTick;
    private final long sampledServerTick;
    private final UUID receiverId;
    private final int stageId;
    private final Phase9Channels channels;
    private final List<Long> observedContributionIds;

    public Phase10Observation(double[] features, long publishedEpochId, long publishedTick,
                              long sampledServerTick, UUID receiverId, int stageId,
                              Phase9Channels channels, List<Long> observedContributionIds) {
        if (features == null || features.length != Phase10ObservationContract.FULL_DIMENSION) {
            throw new IllegalArgumentException("Phase 10 observation must be 91-D");
        }
        if (stageId < 0 || stageId >= Phase10ObservationContract.STAGE_DIMENSION) {
            throw new IllegalArgumentException("invalid stage id " + stageId);
        }
        if (channels == null) throw new NullPointerException("channels");
        this.features = features.clone();
        this.publishedEpochId = publishedEpochId;
        this.publishedTick = publishedTick;
        this.sampledServerTick = sampledServerTick;
        this.receiverId = receiverId;
        this.stageId = stageId;
        this.channels = channels;
        this.observedContributionIds = observedContributionIds == null
            ? List.of() : List.copyOf(observedContributionIds);
    }

    public String schemaId() { return Phase10ObservationContract.SCHEMA_ID; }
    public double[] features() { return features.clone(); }
    public int dimension() { return features.length; }
    public long publishedEpochId() { return publishedEpochId; }
    public long publishedTick() { return publishedTick; }
    public long sampledServerTick() { return sampledServerTick; }
    public UUID receiverId() { return receiverId; }
    public int stageId() { return stageId; }
    public Phase9Channels channels() { return channels; }
    public List<Long> observedContributionIds() { return observedContributionIds; }
    public boolean publishedStateOnly() { return publishedEpochId > 0L; }
    public boolean finite() {
        for (double feature : features) if (!Double.isFinite(feature)) return false;
        return true;
    }
}
