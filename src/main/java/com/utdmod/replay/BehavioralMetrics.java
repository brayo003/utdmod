package com.utdmod.replay;

import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Aggregate trajectory metrics for baseline vs perturbation comparisons. */
public final class BehavioralMetrics {
    private BehavioralMetrics() {}

    public static Map<String, Object> summarize(String id, OfflineFieldReplay.Result result,
                                                List<SemanticReplayEvent> events) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", id);
        m.put("mode", result.mode.name());
        m.put("integration_every_n_ticks", result.integrationEveryNTicks);
        m.put("integration_dt_seconds", result.integrationDtSeconds);
        m.put("event_count", events == null ? 0 : events.size());

        double peakA = 0, peakM = 0, peakD = 0, minS = 1, maxS = 0;
        double maxMemTimer = 0;
        for (SemanticFieldSnapshot s : result.trajectory) {
            peakA = Math.max(peakA, s.activation);
            peakM = Math.max(peakM, s.memory);
            peakD = Math.max(peakD, s.depth);
            minS = Math.min(minS, s.structuralResistance);
            maxS = Math.max(maxS, s.structuralResistance);
            maxMemTimer = Math.max(maxMemTimer, s.memoryTimerSeconds);
        }
        SubstrateState fin = result.finalState;
        m.put("a_peak", peakA);
        m.put("a_final", fin.getActivation());
        m.put("m_peak", peakM);
        m.put("m_final", fin.getMemory());
        m.put("memory_timer_peak_seconds", maxMemTimer);
        m.put("d_peak", peakD);
        m.put("d_final", fin.getFieldDepth());
        m.put("s_min", minS);
        m.put("s_max", maxS);
        m.put("s_final", fin.getStructuralResistance());
        m.put("b_local_final", fin.getBaseline());
        m.put("finite_ok", Double.isFinite(fin.getActivation()) && Double.isFinite(fin.getMemory())
            && Double.isFinite(fin.getFieldDepth()) && Double.isFinite(fin.getStructuralResistance()));

        ModalState modal = result.finalModal;
        Map<String, Double> aspects = new LinkedHashMap<>();
        for (AspectType a : AspectType.values()) {
            aspects.put(a.contractId, modal.getIntensity(a));
        }
        m.put("aspect_intensities_final", aspects);

        if (events != null && !events.isEmpty()) {
            long[] ticks = events.stream().mapToLong(e -> e.tick).sorted().toArray();
            m.put("tick_first", ticks[0]);
            m.put("tick_last", ticks[ticks.length - 1]);
            if (ticks.length >= 2) {
                double sumGap = 0;
                double minGap = Double.POSITIVE_INFINITY;
                double maxGap = 0;
                for (int i = 1; i < ticks.length; i++) {
                    double g = ticks[i] - ticks[i - 1];
                    sumGap += g;
                    minGap = Math.min(minGap, g);
                    maxGap = Math.max(maxGap, g);
                }
                m.put("inter_event_mean", sumGap / (ticks.length - 1));
                m.put("inter_event_min", minGap);
                m.put("inter_event_max", maxGap);
            }
            long synthetic = events.stream().filter(e -> e.provenance == EventProvenance.SYNTHETIC).count();
            long confirmed = events.stream().filter(e -> e.provenance == EventProvenance.MINERL_REWARD_CONFIRMED).count();
            m.put("provenance_synthetic_count", synthetic);
            m.put("provenance_minerl_reward_confirmed_count", confirmed);
        }
        return m;
    }

    public static Map<String, Object> compare(Map<String, Object> baseline, Map<String, Object> perturbed,
                                              String heldConstant, String changed) {
        Map<String, Object> c = new LinkedHashMap<>();
        c.put("baseline_id", baseline.get("id"));
        c.put("perturbation_id", perturbed.get("id"));
        c.put("held_constant", heldConstant);
        c.put("deliberately_changed", changed);
        for (String key : List.of("a_peak", "m_peak", "d_peak", "s_min", "s_max", "d_final", "m_final")) {
            double b = ((Number) baseline.get(key)).doubleValue();
            double p = ((Number) perturbed.get(key)).doubleValue();
            c.put(key + "_baseline", b);
            c.put(key + "_perturbed", p);
            c.put(key + "_abs_delta", p - b);
            c.put(key + "_rel_delta", b == 0.0 ? (p == 0.0 ? 0.0 : Double.POSITIVE_INFINITY) : (p - b) / Math.abs(b));
        }
        return c;
    }
}
