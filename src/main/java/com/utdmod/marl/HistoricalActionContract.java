package com.utdmod.marl;

/** Versioned historical 6-action grid environment contract. */
public final class HistoricalActionContract {
    public static final String SCHEMA_ID = MarlModel.HISTORICAL_ACTION_SCHEMA_ID;
    public static final int ACTION_HARVEST = 0;
    public static final int ACTION_REST = 1;
    public static final int ACTION_MOVE_N = 2;
    public static final int ACTION_MOVE_S = 3;
    public static final int ACTION_MOVE_E = 4;
    public static final int ACTION_MOVE_W = 5;
    public static final String[] ACTION_NAMES = {
        "HARVEST", "REST", "MOVE_N", "MOVE_S", "MOVE_E", "MOVE_W"
    };
    public static final String[] DIRECTION_NAMES = {"N", "S", "E", "W"};
    public static final int[] DIRECTION_TO_ENV_ACTION = {
        ACTION_MOVE_N, ACTION_MOVE_S, ACTION_MOVE_E, ACTION_MOVE_W
    };

    private HistoricalActionContract() {}

    public static int directionIndexToEnvironmentAction(int directionIndex) {
        if (directionIndex < 0 || directionIndex >= DIRECTION_TO_ENV_ACTION.length) {
            throw new IllegalArgumentException("direction index out of range: " + directionIndex);
        }
        return DIRECTION_TO_ENV_ACTION[directionIndex];
    }

    public static int exploitIndexToEnvironmentAction(int exploitIndex) {
        if (exploitIndex < 0 || exploitIndex > 1) {
            throw new IllegalArgumentException("exploit index out of range: " + exploitIndex);
        }
        return exploitIndex == 0 ? ACTION_HARVEST : ACTION_REST;
    }
}
