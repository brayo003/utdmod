package com.utdmod.marl.phase2;

import com.utdmod.marl.MinecraftObservation;
import com.utdmod.marl.MinecraftObservationAdapter;
import com.utdmod.marl.MinecraftObservationContract;
import com.utdmod.tension.ChunkTensionData;

/**
 * Builds Phase 2 observations by layering combat features on top of the preserved
 * Phase 1 published-substrate adapter. Never reads mutable working state.
 */
public final class Phase2ObservationAdapter {
    private Phase2ObservationAdapter() {}

    public static Phase2Observation sample(ChunkTensionData data, int chunkX, int chunkZ,
                                           double entityX, double entityZ, long sampledServerTick,
                                           double[] combatFeatures18) {
        if (combatFeatures18 == null
            || combatFeatures18.length != Phase2ObservationContract.COMBAT_DIMENSION) {
            throw new IllegalArgumentException("combat observation must have 18 features");
        }
        for (double value : combatFeatures18) {
            if (!Double.isFinite(value)) {
                throw new IllegalArgumentException("non-finite combat feature");
            }
        }
        MinecraftObservation substrate = MinecraftObservationAdapter.sample(
            data, chunkX, chunkZ, entityX, entityZ, sampledServerTick);
        double[] full = new double[Phase2ObservationContract.FULL_DIMENSION];
        System.arraycopy(combatFeatures18, 0, full, 0,
            Phase2ObservationContract.COMBAT_DIMENSION);
        System.arraycopy(substrate.features(), 0, full,
            Phase2ObservationContract.SUBSTRATE_OFFSET,
            Phase2ObservationContract.SUBSTRATE_DIMENSION);
        for (int b = 0; b < Phase2ObservationContract.PRESENCE_DIMENSION; b++) {
            full[Phase2ObservationContract.PRESENCE_OFFSET + b] =
                substrate.chunkPresent(b) ? 1.0 : 0.0;
        }
        return new Phase2Observation(Phase2ObservationContract.SCHEMA_FULL, full,
            substrate.publishedEpochId(), substrate.publishedTick(), sampledServerTick,
            chunkX, chunkZ, entityX, entityZ, substrate.chunkPresenceMask(),
            substrate.resourceSupported());
    }

    public static Phase2Observation combatOnly(double[] combatFeatures18) {
        if (combatFeatures18 == null
            || combatFeatures18.length != Phase2ObservationContract.COMBAT_DIMENSION) {
            throw new IllegalArgumentException("combat observation must have 18 features");
        }
        return new Phase2Observation(Phase2ObservationContract.SCHEMA_COMBAT,
            combatFeatures18, 0L, 0L, 0L, 0, 0, 0.0, 0.0, 0, false);
    }
}
