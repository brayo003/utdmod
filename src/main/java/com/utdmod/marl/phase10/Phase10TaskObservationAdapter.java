package com.utdmod.marl.phase10;

import com.utdmod.marl.phase2.Phase2ObservationContract;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.tension.ChunkTensionData;
import java.util.UUID;

/** Builds the controlled task's frozen ordinary-feature semantics over production published state. */
public final class Phase10TaskObservationAdapter {
    private Phase10TaskObservationAdapter() {}

    public static Phase10Observation sample(ChunkTensionData data, int chunkX, int chunkZ,
            double entityX, double entityZ, long tick, int stageId,
            int originChunkX, int originChunkZ, double cue, UUID agentId,
            Phase9Channels channels) {
        return Phase10OrdinaryObservation.sample(data, chunkX, chunkZ, entityX, entityZ,
            tick, stageId, originChunkX, originChunkZ, cue, agentId, channels);
    }

    /** Exact 18-D ordinary task vector used by the frozen Phase 10B bridge. */
    public static double[] ordinaryFeatures(int stageId, int agentChunkX, int agentChunkZ,
            int originChunkX, int originChunkZ, double cue) {
        return Phase10OrdinaryObservation.features(stageId, agentChunkX, agentChunkZ,
            originChunkX, originChunkZ, cue);
    }
}