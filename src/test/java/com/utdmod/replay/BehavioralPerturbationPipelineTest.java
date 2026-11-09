package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Runs versioned baseline + perturbation fixtures and writes machine-readable results
 * under {@code analysis/behavioral_perturbation/}.
 */
public class BehavioralPerturbationPipelineTest {

    private boolean originalTelemetry;

    @BeforeEach
    void setUp() {
        originalTelemetry = UTDConfig.semanticTelemetryEnabled;
        UTDConfig.semanticTelemetryEnabled = false;
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalTelemetry;
    }

    @Test
    void runBaselinesAndPerturbationsAndWriteResults() throws Exception {
        Path outDir = Path.of("analysis/behavioral_perturbation");
        Files.createDirectories(outDir);

        String[] fixtures = {
            "replay/baselines_v2/01_idle.jsonl",
            "replay/baselines_v2/02_one_forestry_proxy.jsonl",
            "replay/baselines_v2/03_treechop_reward_timing_short.jsonl",
            "replay/baselines_v2/04_sparse_mining.jsonl",
            "replay/baselines_v2/05_sustained_mining.jsonl",
            "replay/baselines_v2/06_burst_then_recovery.jsonl",
            "replay/baselines_v2/07_stable_s_drive.jsonl",
            "replay/baselines_v2/08_equal_aggregate_industrial.jsonl",
            "replay/baselines_v2/08b_equal_aggregate_arcane.jsonl",
            "replay/baselines_v2/p01_treechop_wider_intervals.jsonl",
            "replay/baselines_v2/p02_treechop_narrower_intervals.jsonl",
            "replay/baselines_v2/p03_treechop_bursty.jsonl",
            "replay/baselines_v2/p04_treechop_even.jsonl",
            "replay/baselines_v2/p05_treechop_thin_density.jsonl"
        };

        List<Map<String, Object>> summaries = new ArrayList<>();
        for (String fixture : fixtures) {
            List<SemanticReplayEvent> events =
                SemanticReplayFixtureLoader.loadPerturbationsFromClasspath(fixture);
            long end = events.stream().mapToLong(e -> e.tick).max().orElse(0L) + 80L;
            OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, end, 20, true);
            OfflineFieldReplay.Result r2 = OfflineFieldReplay.run(events, end, 20, true);
            assertEquals(r.finalState.getActivation(), r2.finalState.getActivation(), 0.0,
                "Identical fixture must replay identically: " + fixture);
            Map<String, Object> summary = BehavioralMetrics.summarize(fixture, r, events);
            summaries.add(summary);
        }

        Map<String, Object> base = find(summaries, "03_treechop_reward_timing_short");
        List<Map<String, Object>> comparisons = new ArrayList<>();
        for (String key : List.of("p01_treechop_wider", "p02_treechop_narrower",
            "p03_treechop_bursty", "p04_treechop_even", "p05_treechop_thin")) {
            Map<String, Object> p = find(summaries, key);
            String changed = key.contains("thin") ? "event_density" : "inter_event_timing";
            String held = key.contains("thin") ? "magnitude_and_aspect_mapping"
                : "event_count_magnitude_and_aspect_mapping";
            comparisons.add(BehavioralMetrics.compare(base, p, held, changed));
        }

        Map<String, Object> ind = find(summaries, "08_equal_aggregate_industrial");
        Map<String, Object> arc = find(summaries, "08b_equal_aggregate_arcane");
        comparisons.add(BehavioralMetrics.compare(ind, arc,
            "event_count_magnitude_schedule", "aspect_composition"));

        writeJsonl(outDir.resolve("baseline_summaries.jsonl"), summaries);
        writeJsonl(outDir.resolve("comparisons.jsonl"), comparisons);
        writeCsv(outDir.resolve("baseline_summaries.csv"), summaries);

        assertTrue(Files.size(outDir.resolve("baseline_summaries.jsonl")) > 0);
        assertTrue(((Number) find(summaries, "05_sustained_mining").get("a_peak")).doubleValue()
            > ((Number) find(summaries, "04_sparse_mining").get("a_peak")).doubleValue());
    }

    private static Map<String, Object> find(List<Map<String, Object>> rows, String needle) {
        return rows.stream()
            .filter(m -> String.valueOf(m.get("id")).contains(needle))
            .findFirst()
            .orElseThrow(() -> new AssertionError("Missing summary for " + needle));
    }

    private static void writeJsonl(Path path, List<Map<String, Object>> rows) throws IOException {
        StringBuilder sb = new StringBuilder();
        for (Map<String, Object> row : rows) {
            sb.append(toJson(row)).append('\n');
        }
        Files.writeString(path, sb.toString(), StandardCharsets.UTF_8);
    }

    private static void writeCsv(Path path, List<Map<String, Object>> rows) throws IOException {
        String[] cols = {"id", "event_count", "a_peak", "m_peak", "d_peak", "s_min", "s_max",
            "d_final", "m_final", "finite_ok"};
        StringBuilder sb = new StringBuilder(String.join(",", cols)).append('\n');
        for (Map<String, Object> row : rows) {
            List<String> vals = new ArrayList<>();
            for (String c : cols) {
                vals.add(String.valueOf(row.getOrDefault(c, "")));
            }
            sb.append(String.join(",", vals)).append('\n');
        }
        Files.writeString(path, sb.toString(), StandardCharsets.UTF_8);
    }

    @SuppressWarnings("unchecked")
    private static String toJson(Object o) {
        if (o == null) return "null";
        if (o instanceof Number || o instanceof Boolean) return String.valueOf(o);
        if (o instanceof String) return "\"" + ((String) o).replace("\"", "\\\"") + "\"";
        if (o instanceof Map) {
            Map<String, Object> map = (Map<String, Object>) o;
            StringBuilder sb = new StringBuilder("{");
            boolean first = true;
            for (var e : map.entrySet()) {
                if (!first) sb.append(',');
                first = false;
                sb.append(toJson(String.valueOf(e.getKey()))).append(':').append(toJson(e.getValue()));
            }
            return sb.append('}').toString();
        }
        if (o instanceof Iterable) {
            StringBuilder sb = new StringBuilder("[");
            boolean first = true;
            for (Object v : (Iterable<?>) o) {
                if (!first) sb.append(',');
                first = false;
                sb.append(toJson(v));
            }
            return sb.append(']').toString();
        }
        return toJson(String.valueOf(o));
    }
}
