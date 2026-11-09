package com.utdmod.replay;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * Deterministic transformations of reward-timed event schedules.
 *
 * <p>Timing interventions that preserve event count are distinct from density interventions
 * that change event count. Transformed schedules are always labeled {@link EventProvenance#SYNTHETIC}
 * while retaining {@code empiricalSourceRef}.
 */
public final class BehavioralPerturbationTransforms {
    private BehavioralPerturbationTransforms() {}

    public static List<SemanticReplayEvent> identity(List<SemanticReplayEvent> source, String transformId) {
        return retag(source, transformId, true);
    }

    /** Stretch inter-event gaps by {@code factor} (&gt;1 ⇒ wider intervals); count preserved. */
    public static List<SemanticReplayEvent> scaleIntervals(List<SemanticReplayEvent> source,
                                                          double factor, String transformId) {
        List<SemanticReplayEvent> sorted = sortedCopy(source);
        if (sorted.isEmpty()) {
            return List.of();
        }
        List<SemanticReplayEvent> out = new ArrayList<>();
        long t0 = sorted.get(0).tick;
        out.add(retagOne(sorted.get(0), t0, transformId, true));
        long cursor = t0;
        for (int i = 1; i < sorted.size(); i++) {
            long gap = Math.max(0L, sorted.get(i).tick - sorted.get(i - 1).tick);
            long newGap = Math.max(0L, Math.round(gap * factor));
            cursor += newGap;
            out.add(retagOne(sorted.get(i), cursor, transformId, true));
        }
        return out;
    }

    /**
     * Group events into bursts of {@code burstSize} with {@code burstGap} ticks between groups
     * and {@code intraBurstGap} within a group. Event count preserved.
     */
    public static List<SemanticReplayEvent> burstGroup(List<SemanticReplayEvent> source,
                                                      int burstSize, long intraBurstGap, long burstGap,
                                                      String transformId) {
        List<SemanticReplayEvent> sorted = sortedCopy(source);
        List<SemanticReplayEvent> out = new ArrayList<>();
        int size = Math.max(1, burstSize);
        long t = sorted.isEmpty() ? 0L : sorted.get(0).tick;
        for (int i = 0; i < sorted.size(); i++) {
            if (i > 0) {
                if (i % size == 0) {
                    t += Math.max(0L, burstGap);
                } else {
                    t += Math.max(0L, intraBurstGap);
                }
            }
            out.add(retagOne(sorted.get(i), t, transformId, true));
        }
        return out;
    }

    /** Evenly redistribute events over {@code [start, end]} inclusive. Count preserved. */
    public static List<SemanticReplayEvent> evenDistribute(List<SemanticReplayEvent> source,
                                                          long start, long end, String transformId) {
        List<SemanticReplayEvent> sorted = sortedCopy(source);
        if (sorted.isEmpty()) {
            return List.of();
        }
        if (sorted.size() == 1) {
            return List.of(retagOne(sorted.get(0), start, transformId, true));
        }
        List<SemanticReplayEvent> out = new ArrayList<>();
        long span = Math.max(0L, end - start);
        for (int i = 0; i < sorted.size(); i++) {
            long t = start + Math.round((span * (double) i) / (sorted.size() - 1));
            out.add(retagOne(sorted.get(i), t, transformId, true));
        }
        return out;
    }

    /**
     * Density intervention: keep every Nth event (count changes). Marked synthetic density.
     */
    public static List<SemanticReplayEvent> thin(List<SemanticReplayEvent> source, int keepEvery,
                                                String transformId) {
        List<SemanticReplayEvent> sorted = sortedCopy(source);
        List<SemanticReplayEvent> out = new ArrayList<>();
        int step = Math.max(1, keepEvery);
        for (int i = 0; i < sorted.size(); i += step) {
            out.add(retagOne(sorted.get(i), sorted.get(i).tick, transformId, false));
        }
        return out;
    }

    /**
     * Density intervention: duplicate each event {@code copies} times at the same tick (+offset).
     */
    public static List<SemanticReplayEvent> densify(List<SemanticReplayEvent> source, int copies,
                                                   long offsetPerCopy, String transformId) {
        List<SemanticReplayEvent> sorted = sortedCopy(source);
        List<SemanticReplayEvent> out = new ArrayList<>();
        int n = Math.max(1, copies);
        for (SemanticReplayEvent e : sorted) {
            for (int c = 0; c < n; c++) {
                out.add(retagOne(e, e.tick + c * offsetPerCopy, transformId, false));
            }
        }
        return out;
    }

    private static List<SemanticReplayEvent> retag(List<SemanticReplayEvent> source, String transformId,
                                                  boolean countPreserving) {
        List<SemanticReplayEvent> out = new ArrayList<>();
        for (SemanticReplayEvent e : sortedCopy(source)) {
            out.add(retagOne(e, e.tick, transformId, countPreserving));
        }
        return out;
    }

    private static SemanticReplayEvent retagOne(SemanticReplayEvent e, long tick, String transformId,
                                               boolean countPreserving) {
        String ref = e.empiricalSourceRef != null ? e.empiricalSourceRef : e.sourceId;
        String note = countPreserving
            ? "timing_intervention:" + transformId
            : "density_intervention:" + transformId;
        return new SemanticReplayEvent(
            tick, e.chunkX, e.chunkZ, e.eventType,
            "synthetic:" + transformId,
            e.disturbanceMagnitude, e.aspectInputs,
            EventProvenance.SYNTHETIC,
            note,
            false,
            ref);
    }

    private static List<SemanticReplayEvent> sortedCopy(List<SemanticReplayEvent> source) {
        List<SemanticReplayEvent> sorted = new ArrayList<>(source == null ? List.of() : source);
        sorted.sort(Comparator.comparingLong(e -> e.tick));
        return sorted;
    }
}
