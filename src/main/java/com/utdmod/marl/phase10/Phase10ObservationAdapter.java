package com.utdmod.marl.phase10;

import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.marl.phase9.Phase9Observation;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.tension.ChunkTensionData;
import java.util.UUID;

public final class Phase10ObservationAdapter {
    private Phase10ObservationAdapter() {}

    public static Phase10Observation sample(ChunkTensionData data, int chunkX, int chunkZ,
                                            double entityX, double entityZ, long sampledTick,
                                            double[] ordinaryFeatures18, UUID receiverId,
                                            Phase9Channels channels, int stageId) {
        if (stageId < 0 || stageId >= Phase10ObservationContract.STAGE_DIMENSION) {
            throw new IllegalArgumentException("invalid stage id " + stageId);
        }
        Phase9Observation base = Phase9ObservationAdapter.sample(data, chunkX, chunkZ,
            entityX, entityZ, sampledTick, ordinaryFeatures18, receiverId, channels);
        double[] features = new double[Phase10ObservationContract.FULL_DIMENSION];
        System.arraycopy(base.features(), 0, features, 0, Phase10ObservationContract.BASE_DIMENSION);
        features[Phase10ObservationContract.stageIndex(stageId)] = 1.0;
        return new Phase10Observation(features, base.publishedEpochId(), base.publishedTick(),
            sampledTick, receiverId, stageId, channels, base.observedContributionIds());
    }
}
