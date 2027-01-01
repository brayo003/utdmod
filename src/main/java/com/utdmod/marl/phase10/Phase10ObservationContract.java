package com.utdmod.marl.phase10;

/**
 * Versioned Phase 10 observation contract. It is an additive extension of the frozen
 * Phase 9 85-D observation and never changes the Phase 9 schema or checkpoints.
 *
 * <p>Layout (91-D):
 * <ul>
 *   <li>0..17   ordinary/combat features (Phase 9 18-D, unchanged semantics)</li>
 *   <li>18..49  published substrate slice (Phase 9 32-D, unchanged semantics)</li>
 *   <li>50..54  chunk presence bits (Phase 9, unchanged semantics)</li>
 *   <li>55..84  Phase 9 published-UTD channels: 5 spatial blocks SELF,N,S,W,E x
 *       [published_activation, published_memory, other_contribution_total,
 *        other_threat_magnitude, other_target_magnitude, other_engagement_magnitude]</li>
 *   <li>85..90  public stage indicators (one-hot per stage, new)</li>
 * </ul>
 *
 * <p>All Phase 9 channel values are derived ONLY from the atomically published substrate
 * snapshot and the atomically published contribution ledger. Working state is never read.
 */
public final class Phase10ObservationContract {
    public static final String SCHEMA_ID = "utd-minecraft-skeleton-phase10-reciprocal-obs-v1";
    public static final String MODEL_SCHEMA = "utd-marl-phase10-model-v1";
    public static final int MODEL_SCHEMA_VERSION = 1;
    public static final String MODEL_TYPE = "mlp_tanh_linear_softmax";

    public static final int ORDINARY_OFFSET = 0;
    public static final int ORDINARY_DIMENSION = 18; // Phase 2 observation contract COMBAT_DIMENSION
    public static final int SUBSTRATE_OFFSET = ORDINARY_DIMENSION; // 18
    public static final int SUBSTRATE_DIMENSION = 32; // Phase 2 observation contract SUBSTRATE_DIMENSION
    public static final int PRESENCE_OFFSET = SUBSTRATE_OFFSET + SUBSTRATE_DIMENSION; // 50
    public static final int PRESENCE_DIMENSION = 5;
    public static final int BASE_DIMENSION = PRESENCE_OFFSET + PRESENCE_DIMENSION; // 55
    public static final int UTD_OFFSET = BASE_DIMENSION; // 55
    public static final int UTD_BLOCKS = 5;
    public static final int UTD_FEATURES_PER_BLOCK = 6;
    public static final int UTD_DIMENSION = UTD_BLOCKS * UTD_FEATURES_PER_BLOCK; // 30
    public static final int FULL_DIMENSION = BASE_DIMENSION + UTD_DIMENSION + 6; // 91

    public static final int STAGE_OFFSET = 85;
    public static final int STAGE_INDICATOR_COUNT = 6;
    public static final int FULL_DIMENSION_V = 91;

    public static final String[] BLOCK_NAMES = {"SELF", "N", "S", "W", "E"};
    public static final String[] UTD_FEATURE_NAMES = {
        "published_activation", "published_memory", "other_contribution_total",
        "other_threat_magnitude", "other_target_magnitude", "other_engagement_magnitude"
    };
    public static final String[] STAGE_NAMES = {
        "A_PRIVATE_SEND", "A_RETURN", "B_RECEIVE_A", "B_RETURN",
        "B_PRIVATE_SEND", "A_RECEIVE_B"
    };

    private Phase10ObservationContract() {}

    public static boolean isSupportedSchema(String schemaId) {
        return SCHEMA_ID.equals(schemaId);
    }

    public static int expectedDimension(String schemaId) {
        if (!SCHEMA_ID.equals(schemaId)) {
            throw new IllegalArgumentException("unsupported Phase 10 observation schema: " + schemaId);
        }
        return FULL_DIMENSION_V;
    }

    public static int stageFeatureIndex(int stageIndex) {
        if (stageIndex < 0 || stageIndex >= STAGE_INDICATOR_COUNT) {
            throw new IllegalArgumentException("stage index out of range: " + stageIndex);
        }
        return STAGE_OFFSET + stageIndex;
    }
}
