package com.utdmod.tension;

import net.minecraft.util.math.ChunkPos;

/**
 * Regional Baseline ({@code B_region}) estimator for the field contract.
 *
 * <p>Aggregates <em>persistent</em> local signals only: normalized Memory, Depth, and
 * fragility {@code (0.5 - S)+}. Transient Activation is intentionally excluded so a
 * single-chunk A spike cannot move the regional target.
 *
 * <p>Unloaded / missing neighbors are omitted from the mean (deterministic: they do not
 * invent zero state that would pull the region down). An empty neighborhood falls back
 * to the center chunk's own persistent contribution.
 */
public final class RegionalBaseline {
    private RegionalBaseline() {}

    /** Persistent local contribution used inside a regional mean. Range roughly [0, 1]. */
    public static double persistentContribution(SubstrateState state) {
        return persistentContribution(state, 0.0, 0.0);
    }

    /**
     * Persistent contribution with optional mean aspect history.
     * {@code aspectHistoryWeight} in [0, 1] blends aspect mean into the regional target;
     * transient Activation is still excluded.
     */
    public static double persistentContribution(SubstrateState state, double aspectHistoryMean,
                                                double aspectHistoryWeight) {
        if (state == null) {
            return 0.0;
        }
        double normM = state.getMemory() / (1.0 + state.getMemory());
        double normD = state.getFieldDepth() / (1.0 + state.getFieldDepth());
        double fragility = Math.max(0.0, 0.5 - state.getStructuralResistance()) * 2.0;
        double base = 0.40 * normM + 0.40 * normD + 0.20 * fragility;
        double w = Math.max(0.0, Math.min(1.0, aspectHistoryWeight));
        if (w <= 0.0) {
            return base;
        }
        double aspect = Math.max(0.0, Math.min(1.0, aspectHistoryMean));
        return (1.0 - w) * base + w * aspect;
    }

    /**
     * Mean persistent contribution over {@code states}. Null entries are skipped.
     * Returns {@code fallback} if no valid samples.
     */
    public static double meanPersistent(Iterable<SubstrateState> states, double fallback) {
        double sum = 0.0;
        int n = 0;
        if (states != null) {
            for (SubstrateState s : states) {
                if (s == null) {
                    continue;
                }
                sum += persistentContribution(s);
                n++;
            }
        }
        return n == 0 ? fallback : sum / n;
    }

    @FunctionalInterface
    public interface AspectHistoryLookup {
        /** Mean aspect intensity/exposure for a chunk; 0 if absent. */
        double meanAspect(ChunkPos pos);
    }

    /**
     * Moore-neighborhood regional target including the center cell.
     * Missing neighbors (unloaded) are skipped; never treated as zero-filled.
     *
     * @param radius Chebyshev radius (1 = 3×3 including center)
     */
    public static double mooreNeighborhoodTarget(ChunkPos pos, SubstrateState center,
                                                 SubstrateTransport.NeighborLookup lookup,
                                                 int radius) {
        return mooreNeighborhoodTarget(pos, center, lookup, null, 0.0, radius);
    }

    public static double mooreNeighborhoodTarget(ChunkPos pos, SubstrateState center,
                                                 SubstrateTransport.NeighborLookup lookup,
                                                 AspectHistoryLookup aspectLookup,
                                                 double aspectHistoryWeight,
                                                 int radius) {
        double centerAspect = aspectLookup == null || pos == null ? 0.0 : aspectLookup.meanAspect(pos);
        double fallback = persistentContribution(center, centerAspect, aspectHistoryWeight);
        if (pos == null || center == null || lookup == null || radius < 0) {
            return fallback;
        }
        double sum = 0.0;
        int n = 0;
        for (int dz = -radius; dz <= radius; dz++) {
            for (int dx = -radius; dx <= radius; dx++) {
                ChunkPos samplePos = new ChunkPos(pos.x + dx, pos.z + dz);
                SubstrateState sample;
                if (dx == 0 && dz == 0) {
                    sample = center;
                } else {
                    sample = lookup.get(samplePos);
                }
                if (sample == null) {
                    continue;
                }
                double aspect = aspectLookup == null ? 0.0 : aspectLookup.meanAspect(samplePos);
                sum += persistentContribution(sample, aspect, aspectHistoryWeight);
                n++;
            }
        }
        return n == 0 ? fallback : sum / n;
    }
}
