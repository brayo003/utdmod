package com.utdmod.marl;

/** Versioned historical 32-D observation contract (faithful_marl_env.FaithfulMARLEnv). */
public final class HistoricalObservationContract {
    public static final String SCHEMA_ID = MarlModel.HISTORICAL_OBSERVATION_SCHEMA_ID;
    public static final int DIMENSION = 32;
    public static final int BLOCKS = 5;
    public static final int FEATURES_PER_BLOCK = 6;
    public static final String[] BLOCK_NAMES = {"SELF", "N", "S", "W", "E"};
    public static final int[][] BLOCK_OFFSETS_XY = {
        {0, 0}, {0, -1}, {0, 1}, {-1, 0}, {1, 0}
    };
    public static final String[] FEATURE_NAMES = {
        "activation", "memory", "field_depth", "baseline",
        "structural_resistance", "resource_norm"
    };
    public static final int POSITION_X_INDEX = 30;
    public static final int POSITION_Y_INDEX = 31;

    private HistoricalObservationContract() {}

    public static void validate(double[] obs) {
        if (obs == null) {
            throw new MarlInferenceException(MarlInferenceException.Reason.NULL_OBSERVATION,
                "observation is null");
        }
        if (obs.length != DIMENSION) {
            throw new MarlInferenceException(MarlInferenceException.Reason.DIMENSION_MISMATCH,
                "expected 32-D historical observation, got " + obs.length);
        }
        for (int i = 0; i < obs.length; i++) {
            if (!Double.isFinite(obs[i])) {
                throw new MarlInferenceException(MarlInferenceException.Reason.NON_FINITE_OBSERVATION,
                    "observation[" + i + "] is not finite");
            }
        }
    }
}
