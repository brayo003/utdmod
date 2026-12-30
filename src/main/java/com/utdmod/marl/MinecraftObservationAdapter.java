package com.utdmod.marl;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.util.Map;

/**
 * Reads the authoritative published Java substrate snapshot into the versioned
 * Minecraft skeleton observation contract. Never reads mutable working state.
 */
public final class MinecraftObservationAdapter {
    private MinecraftObservationAdapter() {}

    public static MinecraftObservation sample(ChunkTensionData data, int chunkX, int chunkZ,
                                               double entityX, double entityZ,
                                               long sampledServerTick) {
        if (data == null) {
            throw new ObservationContractException(ObservationContractException.Reason.NULL_DATA,
                "ChunkTensionData is null");
        }
        Map<ChunkPos, SubstrateState> published = data.getPublishedSubstrateView();
        return sampleFromView(published, data.getPublishedEpochId(), data.getPublishedTick(),
            sampledServerTick, chunkX, chunkZ, entityX, entityZ);
    }

    /** Deterministic fixture seam; production callers use {@link #sample}. */
    public static MinecraftObservation sampleFromView(Map<ChunkPos, SubstrateState> published,
                                                      long publishedEpochId, long publishedTick,
                                                      long sampledServerTick, int chunkX, int chunkZ,
                                                      double entityX, double entityZ) {
        if (published == null) {
            throw new ObservationContractException(ObservationContractException.Reason.NULL_VIEW,
                "published substrate view is null");
        }
        if (!Double.isFinite(entityX) || !Double.isFinite(entityZ)) {
            throw new ObservationContractException(
                ObservationContractException.Reason.NON_FINITE_ENTITY_POSITION,
                "entity coordinates must be finite");
        }
        double[] features = new double[MinecraftObservationContract.DIMENSION];
        int mask = 0;
        int idx = 0;
        for (int block = 0; block < MinecraftObservationContract.BLOCKS; block++) {
            int[] offset = MinecraftObservationContract.BLOCK_CHUNK_OFFSETS[block];
            int cx = chunkX + offset[0];
            int cz = chunkZ + offset[1];
            SubstrateState state = published.get(new ChunkPos(cx, cz));
            if (state != null) {
                mask |= 1 << block;
            }
            if (state == null) {
                idx += MinecraftObservationContract.FEATURES_PER_BLOCK;
                continue;
            }
            double a = finite(state.getActivation(), block, "activation");
            double m = finite(state.getMemory(), block, "memory");
            double d = finite(state.getFieldDepth(), block, "field_depth");
            double b = finite(state.getBaseline(), block, "baseline");
            double s = finite(state.getStructuralResistance(), block, "structural_resistance");
            features[idx++] = a;
            features[idx++] = m;
            features[idx++] = d;
            features[idx++] = b;
            features[idx++] = s;
            features[idx++] = 0.0; // explicit UNSUPPORTED sentinel
        }
        features[MinecraftObservationContract.POSITION_X_INDEX] =
            (entityX - (chunkX * 16.0)) / 16.0;
        features[MinecraftObservationContract.POSITION_Y_INDEX] =
            (entityZ - (chunkZ * 16.0)) / 16.0;
        return new MinecraftObservation(MinecraftObservationContract.SCHEMA_ID, features,
            publishedEpochId, publishedTick, sampledServerTick, chunkX, chunkZ,
            entityX, entityZ, mask, false);
    }

    private static double finite(double value, int block, String name) {
        if (!Double.isFinite(value)) {
            throw new ObservationContractException(
                ObservationContractException.Reason.NON_FINITE_SUBSTRATE,
                "non-finite " + name + " for block index " + block + ": " + value);
        }
        return value;
    }
}
