package com.utdmod.marl.phase10;

import com.utdmod.marl.phase2.Phase2ObservationContract;
import com.utdmod.tension.ChunkTensionData;
import java.util.UUID;

/**
 * Shared frozen 18-D ordinary task-feature builder used by both the headless simulator and
 * the production server observation adapter.
 *
 * <p>Feature 15 encodes the dominant horizontal direction from the observing agent chunk to
 * the stage target chunk. When the agent is exactly at the target chunk (zero distance) the
 * frozen headless semantics return {@code 1.0}; production previously returned {@code 0.0}
 * through {@code Math.signum(0)}. This class is the single implementation for both paths.
 */
public final class Phase10OrdinaryObservation {
    private Phase10OrdinaryObservation() {}

    public static Phase10Observation sample(ChunkTensionData data, int chunkX, int chunkZ,
            double entityX, double entityZ, long tick, int stageId,
            int originChunkX, int originChunkZ, double cue, UUID agentId,
            com.utdmod.marl.phase9.Phase9Channels channels) {
        double[] ordinary = features(stageId, chunkX, chunkZ,
            originChunkX, originChunkZ, cue);
        return Phase10ObservationAdapter.sample(data, chunkX, chunkZ, entityX, entityZ,
            tick, ordinary, agentId, channels, stageId);
    }

    /** Exact 18-D ordinary task vector used by the frozen Phase 10B bridge. */
    public static double[] features(int stageId, int agentChunkX, int agentChunkZ,
            int originChunkX, int originChunkZ, double cue) {
        if (stageId < 0 || stageId >= Phase10ObservationContract.STAGE_DIMENSION) {
            throw new IllegalArgumentException("invalid stage id");
        }
        if (cue != 0.2 && cue != 0.6 && cue != 0.9) {
            throw new IllegalArgumentException("cue must match frozen low/neutral/high values");
        }
        int targetX = originChunkX;
        int targetZ = originChunkZ;
        if (stageId == Phase10StageScheduler.A_PRIVATE_SEND
            || stageId == Phase10StageScheduler.B_RECEIVE_A) targetZ--;
        if (stageId == Phase10StageScheduler.B_PRIVATE_SEND
            || stageId == Phase10StageScheduler.A_RECEIVE_B) targetX++;
        double dx = (targetX - agentChunkX) * 16.0;
        double dz = (targetZ - agentChunkZ) * 16.0;
        double distance = Math.hypot(dx, dz);
        double[] f = new double[Phase2ObservationContract.COMBAT_DIMENSION];
        f[0] = 1.0; f[1] = 1.0; f[2] = Math.min(1.0, distance / 32.0);
        f[3] = clamp(dx / 32.0, -1.0, 1.0);
        f[4] = clamp(dz / 32.0, -1.0, 1.0);
        f[5] = 1.0; f[6] = 1.0; f[8] = 1.0;
        f[10] = 1.0; f[11] = 1.0; f[13] = 1.0; f[14] = cue;
        f[15] = dx == 0.0 && dz == 0.0 ? 1.0
            : (Math.abs(dx) > Math.abs(dz) ? Math.signum(dx) : Math.signum(dz));
        f[16] = 1.0;
        f[17] = 0.0;
        return f;
    }

    private static double clamp(double value, double min, double max) {
        return Math.max(min, Math.min(max, value));
    }
}
