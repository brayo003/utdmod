package com.utdmod.marl;

/** Versioned Minecraft skeleton-substrate observation contract. */
public final class MinecraftObservationContract {
    public static final String SCHEMA_ID = "utd-minecraft-skeleton-obs-v1";
    public static final int DIMENSION = 32;
    public static final int BLOCKS = 5;
    public static final int FEATURES_PER_BLOCK = 6;
    public static final String[] BLOCK_NAMES = {"SELF", "N", "S", "W", "E"};
    public static final int[][] BLOCK_CHUNK_OFFSETS = {
        {0, 0}, {0, -1}, {0, 1}, {-1, 0}, {1, 0}
    };
    public static final int RESOURCE_FEATURE_INDEX = 5;
    public static final int POSITION_X_INDEX = 30;
    public static final int POSITION_Y_INDEX = 31;
    public static final String UNSUPPORTED_RESOURCE_SEMANTICS =
        "No Java substrate resource field exists; wire value is 0.0 sentinel and must not be read as depleted resource.";
    public static final String POSITION_SEMANTICS =
        "(entityX - chunkStartX) / 16.0, (entityZ - chunkStartZ) / 16.0 (local in-chunk position).";
    public static final int PRESENCE_BIT_SELF = 1 << 0;
    public static final int PRESENCE_BIT_N = 1 << 1;
    public static final int PRESENCE_BIT_S = 1 << 2;
    public static final int PRESENCE_BIT_W = 1 << 3;
    public static final int PRESENCE_BIT_E = 1 << 4;

    private MinecraftObservationContract() {}

    public static String presenceBitName(int blockIndex) {
        return BLOCK_NAMES[blockIndex];
    }
}
