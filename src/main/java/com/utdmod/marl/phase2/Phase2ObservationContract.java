package com.utdmod.marl.phase2;

import com.utdmod.marl.MinecraftObservationContract;
import com.utdmod.marl.SkeletonActionContract;

/** Versioned Phase 2 observation/action contract identifiers and layout. */
public final class Phase2ObservationContract {
    public static final String SCHEMA_COMBAT = "utd-minecraft-skeleton-phase2-combat-obs-v1";
    public static final String SCHEMA_FULL = "utd-minecraft-skeleton-phase2-full-obs-v1";
    public static final int COMBAT_DIMENSION = 18;
    public static final int FULL_DIMENSION = 55;
    public static final int SUBSTRATE_OFFSET = COMBAT_DIMENSION;
    public static final int SUBSTRATE_DIMENSION = MinecraftObservationContract.DIMENSION;
    public static final int PRESENCE_OFFSET = COMBAT_DIMENSION + SUBSTRATE_DIMENSION;
    public static final int PRESENCE_DIMENSION = 5;
    public static final String ACTION_SCHEMA_ID = SkeletonActionContract.SCHEMA_ID;

    public static final int FEATURE_HAS_TARGET = 0;
    public static final int FEATURE_TARGET_VALID = 1;
    public static final int FEATURE_DISTANCE_NORM = 2;
    public static final int FEATURE_REL_DX_NORM = 3;
    public static final int FEATURE_REL_DZ_NORM = 4;
    public static final int FEATURE_HAS_LOS = 5;
    public static final int FEATURE_HAS_BOW = 6;
    public static final int FEATURE_VANILLA_USING_ITEM = 7;
    public static final int FEATURE_NAVIGATION_AVAILABLE = 8;
    public static final int FEATURE_VANILLA_OWNS_NAVIGATION = 9;
    public static final int FEATURE_DECISION_READY = 10;
    public static final int FEATURE_FIRE_READY = 11;
    public static final int FEATURE_FIRE_COOLDOWN_FRAC = 12;
    public static final int FEATURE_SELF_HEALTH_FRAC = 13;
    public static final int FEATURE_TARGET_HEALTH_FRAC = 14;
    public static final int FEATURE_AIM_ALIGNMENT = 15;
    public static final int FEATURE_FORWARD_X = 16;
    public static final int FEATURE_FORWARD_Z = 17;

    private Phase2ObservationContract() {}

    public static boolean isSupportedSchema(String schemaId) {
        return SCHEMA_COMBAT.equals(schemaId) || SCHEMA_FULL.equals(schemaId);
    }

    public static int expectedDimension(String schemaId) {
        if (SCHEMA_COMBAT.equals(schemaId)) return COMBAT_DIMENSION;
        if (SCHEMA_FULL.equals(schemaId)) return FULL_DIMENSION;
        throw new IllegalArgumentException("unsupported Phase 2 observation schema: " + schemaId);
    }
}
