package com.utdmod.marl.taskd;

import com.utdmod.tension.ChunkTensionData;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Task D role-targeted contribution into the authoritative production substrate
 * ({@link ChunkTensionData#addInstantaneousImpulse(ChunkPos, double)}). Separate from the
 * zombie and skeleton controllers and from their global configuration. No special
 * direct-memory channel, parallel substrate, or external signal bypass is introduced.
 */
public final class TaskDSubstrateContributionService {
    public static final class ContributionReport {
        private final List<TaskDContributionRecord> records;
        private final Map<ChunkPos, Double> appliedByChunk;
        private final double totalImpulse;
        private final boolean enabledRequested;

        ContributionReport(List<TaskDContributionRecord> records,
                           Map<ChunkPos, Double> appliedByChunk,
                           double totalImpulse, boolean enabledRequested) {
            this.records = Collections.unmodifiableList(new ArrayList<>(records));
            this.appliedByChunk = Collections.unmodifiableMap(new LinkedHashMap<>(appliedByChunk));
            this.totalImpulse = totalImpulse;
            this.enabledRequested = enabledRequested;
        }

        public List<TaskDContributionRecord> records() { return records; }
        public Map<ChunkPos, Double> appliedByChunk() { return appliedByChunk; }
        public double totalImpulse() { return totalImpulse; }
        public boolean enabledRequested() { return enabledRequested; }

        public Map<String, Object> toMap() {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("enabled_requested", enabledRequested);
            m.put("total_impulse", totalImpulse);
            m.put("applied_count", records.stream().filter(TaskDContributionRecord::applied).count());
            List<Map<String, Object>> recs = new ArrayList<>();
            for (TaskDContributionRecord r : records) recs.add(r.toMap());
            m.put("records", recs);
            Map<String, Double> byChunk = new LinkedHashMap<>();
            for (Map.Entry<ChunkPos, Double> e : appliedByChunk.entrySet()) {
                byChunk.put(e.getKey().x + "," + e.getKey().z, e.getValue());
            }
            m.put("impulses_by_chunk", byChunk);
            return m;
        }
    }

    private TaskDSubstrateContributionService() {}

    /** Bounded impulse formula for Task D counts, preserved exactly from the corrected reference. */
    public static double computeImpulse(int count) {
        if (count <= 0) return 0.0;
        int bounded = Math.min(count, TaskDContract.MAX_UNITS);
        double raw = bounded * TaskDContract.PER_UNIT_IMPULSE;
        return Math.max(0.0, Math.min(TaskDContract.MAX_IMPULSE_PER_CALL, raw));
    }

    public static ContributionReport contribute(ChunkTensionData data, String producerId,
                                                TaskDRole role, ChunkPos target, int count,
                                                long tick, boolean contributionEnabled) {
        Map<ChunkPos, Integer> counts = new LinkedHashMap<>();
        counts.put(target, count);
        return contributeCounts(data, producerId, role, counts, tick, contributionEnabled);
    }

    /**
     * Applies one logged contribution call. When Task D is globally disabled or the explicit
     * experimental enable flag is false (C_ABLATION), no substrate impulse is injected.
     */
    public static ContributionReport contributeCounts(ChunkTensionData data, String producerId,
                                                      TaskDRole role, Map<ChunkPos, Integer> counts,
                                                      long tick, boolean contributionEnabled) {
        String experimentId = TaskDConfig.experimentId;
        List<TaskDContributionRecord> records = new ArrayList<>();
        Map<ChunkPos, Double> applied = new LinkedHashMap<>();
        double total = 0.0;
        boolean effectiveEnabled = TaskDConfig.enabled && contributionEnabled;
        if (counts == null || counts.isEmpty()) {
            return new ContributionReport(records, applied, 0.0, effectiveEnabled);
        }
        String reason = !TaskDConfig.enabled ? "TASKD_DISABLED"
            : !contributionEnabled ? "CONTROL_ABLATION_DISABLED" : "APPLIED";
        for (Map.Entry<ChunkPos, Integer> entry : counts.entrySet()) {
            ChunkPos target = entry.getKey();
            TaskDGeometry.validateTargetForRole(role, target);
            int count = entry.getValue() == null ? 0 : entry.getValue();
            double impulse = computeImpulse(count);
            boolean canApply = effectiveEnabled && data != null && impulse > 0.0;
            if (canApply) {
                data.addInstantaneousImpulse(target, impulse);
                applied.put(target, impulse);
                total += impulse;
            }
            records.add(new TaskDContributionRecord(experimentId,
                producerId == null ? "unknown" : producerId, role, target, count, impulse,
                canApply, tick, canApply ? "APPLIED" : reason));
        }
        return new ContributionReport(records, applied, total, effectiveEnabled);
    }
}
