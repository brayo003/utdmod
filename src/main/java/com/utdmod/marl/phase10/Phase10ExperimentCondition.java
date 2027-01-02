package com.utdmod.marl.phase10;

import com.utdmod.marl.phase9.Phase9Channels;

/**
 * Causal-control conditions applied through the same production observation pathway.
 * FULL is the unmodified experimental condition. SUBSTRATE_DISABLED removes substrate and
 * ledger channels from observation exactly as the headless ORDINARY_ONLY ablation does.
 * SPATIAL_REVERSAL remaps the five spatial slices with the frozen map {0,2,1,4,3}
 * (N/S and W/E swapped) while preserving ordinary features, local position and stage bits.
 */
public final class Phase10ExperimentCondition {
    public static final String FULL = "FULL";
    public static final String SUBSTRATE_DISABLED = "SUBSTRATE_DISABLED";
    public static final String SPATIAL_REVERSAL = "SPATIAL_REVERSAL";
    public static final int[] SPATIAL_REVERSAL_MAP = {0, 2, 1, 4, 3};

    private Phase10ExperimentCondition() {}

    public static boolean isSupported(String condition) {
        return FULL.equals(condition) || SUBSTRATE_DISABLED.equals(condition)
            || SPATIAL_REVERSAL.equals(condition);
    }

    public static Phase9Channels channels(String condition, Phase9Channels configured) {
        if (configured == null) throw new NullPointerException("configured");
        if (SUBSTRATE_DISABLED.equals(condition)) {
            return new Phase9Channels(configured.ordinaryEnabled(), false, false);
        }
        return configured;
    }

    public static Phase10Observation apply(String condition, Phase10Observation observation) {
        if (observation == null) throw new NullPointerException("observation");
        if (SPATIAL_REVERSAL.equals(condition)) {
            return remapSpatial(observation, SPATIAL_REVERSAL_MAP);
        }
        return observation;
    }

    /** Applies one spatial block remapping to substrate, presence and UTD slices. */
    public static Phase10Observation remapSpatial(Phase10Observation o, int[] map) {
        double[] src = o.features(), dst = src.clone();
        for (int b = 0; b < 5; b++) for (int f = 0; f < 6; f++) {
            dst[18 + map[b] * 6 + f] = src[18 + b * 6 + f];
            dst[55 + map[b] * 6 + f] = src[55 + b * 6 + f];
        }
        for (int b = 0; b < 5; b++) dst[50 + map[b]] = src[50 + b];
        return new Phase10Observation(dst, o.publishedEpochId(), o.publishedTick(),
            o.sampledServerTick(), o.receiverId(), o.stageId(), o.channels(),
            o.observedContributionIds());
    }
}
