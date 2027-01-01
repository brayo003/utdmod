package com.utdmod.marl.phase9;

import com.utdmod.marl.SkeletonActionContract;
import com.utdmod.marl.phase2.Phase2ObservationContract;

/**
 * Versioned Phase 9 observation contract. It is an additive extension of the frozen
 * Phase 2 55-D full observation and never changes the Phase 2 schema or checkpoints.
 *
 * <p>Layout (85-D):
 * <ul>
 *   <li>0..17   ordinary/combat features (Phase 2 18-D, unchanged semantics)</li>
 *   <li>18..49  published substrate slice (Phase 1 32-D, unchanged semantics)</li>
 *   <li>50..54  chunk presence bits (Phase 2, unchanged semantics)</li>
 *   <li>55..84  Phase 9 published-UTD channels: 5 spatial blocks SELF,N,S,W,E x
 *       [published_activation, published_memory, other_contribution_total,
 *        other_threat_magnitude, other_target_magnitude, other_engagement_magnitude]</li>
 * </ul>
 *
 * <p>All Phase 9 channel values are derived ONLY from the atomically published substrate
 * snapshot and the atomically published contribution ledger. Working state is never read.
 */
public final class Phase9ObservationContract {
    public static final String SCHEMA_ID = "utd-minecraft-skeleton-phase9-full-obs-v1";
    public static final String MODEL_SCHEMA = "utd-marl-phase9-model-v1";
    public static final int MODEL_SCHEMA_VERSION = 1;
    public static final String MODEL_TYPE = "mlp_tanh_linear_softmax";

    public static final int ORDINARY_OFFSET = 0;
    public static final int ORDINARY_DIMENSION = Phase2ObservationContract.COMBAT_DIMENSION; // 18
    public static final int SUBSTRATE_OFFSET = ORDINARY_DIMENSION; // 18
    public static final int SUBSTRATE_DIMENSION = Phase2ObservationContract.SUBSTRATE_DIMENSION; // 32
    public static final int PRESENCE_OFFSET = SUBSTRATE_OFFSET + SUBSTRATE_DIMENSION; // 50
    public static final int PRESENCE_DIMENSION = Phase2ObservationContract.PRESENCE_DIMENSION; // 5
    public static final int BASE_DIMENSION = PRESENCE_OFFSET + PRESENCE_DIMENSION; // 55
    public static final int UTD_OFFSET = BASE_DIMENSION; // 55
    public static final int UTD_BLOCKS = 5;
    public static final int UTD_FEATURES_PER_BLOCK = 6;
    public static final int UTD_DIMENSION = UTD_BLOCKS * UTD_FEATURES_PER_BLOCK; // 30
    public static final int FULL_DIMENSION = BASE_DIMENSION + UTD_DIMENSION; // 85

    public static final String[] BLOCK_NAMES = {"SELF", "N", "S", "W", "E"};
    public static final int[][] BLOCK_CHUNK_OFFSETS = {
        {0, 0}, {0, -1}, {0, 1}, {-1, 0}, {1, 0}
    };
    public static final String[] UTD_FEATURE_NAMES = {
        "published_activation", "published_memory", "other_contribution_total",
        "other_threat_magnitude", "other_target_magnitude", "other_engagement_magnitude"
    };
    public static final String ACTION_SCHEMA_ID = SkeletonActionContract.SCHEMA_ID;

    private Phase9ObservationContract() {}

    public static boolean isSupportedSchema(String schemaId) {
        return SCHEMA_ID.equals(schemaId);
    }

    public static int expectedDimension(String schemaId) {
        if (!SCHEMA_ID.equals(schemaId)) {
            throw new IllegalArgumentException("unsupported Phase 9 observation schema: " + schemaId);
        }
        return FULL_DIMENSION;
    }

    public static int utdFeatureIndex(int blockIndex, int featureIndex) {
        if (blockIndex < 0 || blockIndex >= UTD_BLOCKS) {
            throw new IllegalArgumentException("block index out of range: " + blockIndex);
        }
        if (featureIndex < 0 || featureIndex >= UTD_FEATURES_PER_BLOCK) {
            throw new IllegalArgumentException("feature index out of range: " + featureIndex);
        }
        return UTD_OFFSET + blockIndex * UTD_FEATURES_PER_BLOCK + featureIndex;
    }
}
