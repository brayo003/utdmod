package com.utdmod.marl.phase10;

import com.utdmod.marl.SkeletonActionContract;
import com.utdmod.marl.phase9.Phase9ObservationContract;

public final class Phase10ObservationContract {
    public static final String SCHEMA_ID = "utd-minecraft-skeleton-phase10-reciprocal-obs-v1";
    public static final String MODEL_SCHEMA = "utd-marl-phase10-reciprocal-model-v1";
    public static final int MODEL_SCHEMA_VERSION = 1;
    public static final String MODEL_TYPE = "mlp_tanh_linear_softmax";
    public static final int BASE_DIMENSION = Phase9ObservationContract.FULL_DIMENSION;
    public static final int STAGE_OFFSET = BASE_DIMENSION;
    public static final int STAGE_DIMENSION = 6;
    public static final int FULL_DIMENSION = BASE_DIMENSION + STAGE_DIMENSION;
    public static final String ACTION_SCHEMA_ID = SkeletonActionContract.SCHEMA_ID;
    public static final String[] STAGE_NAMES = {
        "A_PRIVATE_SEND", "A_RETURN", "B_RECEIVE_A", "B_RETURN",
        "B_PRIVATE_SEND", "A_RECEIVE_B"
    };

    private Phase10ObservationContract() {}

    public static boolean isSupportedSchema(String schemaId) {
        return SCHEMA_ID.equals(schemaId);
    }

    public static int expectedDimension(String schemaId) {
        if (!isSupportedSchema(schemaId)) {
            throw new IllegalArgumentException("unsupported Phase 10 observation schema: " + schemaId);
        }
        return FULL_DIMENSION;
    }

    public static int stageIndex(int stageId) {
        if (stageId < 0 || stageId >= STAGE_DIMENSION) {
            throw new IllegalArgumentException("stage id out of range: " + stageId);
        }
        return STAGE_OFFSET + stageId;
    }
}
