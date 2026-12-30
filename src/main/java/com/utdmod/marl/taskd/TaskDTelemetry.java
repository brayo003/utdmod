package com.utdmod.marl.taskd;

import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Singleton Task D telemetry log with optional JSONL persistence.
 * Inputs and outputs are always logged when controllers and tasks run.
 * JSONL records appended under simulation_lab/marl_phase6b/results/telemetry.jsonl.
 * Server stop clears retained state.
 */
public final class TaskDTelemetry {
    private static final TaskDTelemetry INSTANCE = new TaskDTelemetry();

    private TaskDTelemetry() {}

    public static TaskDTelemetry getInstance() { return INSTANCE; }

    private final List<Map<String, Object>> events = new ArrayList<>();

    private final String telemetryPath = "simulation_lab/marl_phase6b/results/telemetry.jsonl";

    public synchronized void recordContribution(TaskDContributionRecord record) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("event", "contribution");
        e.putAll(record.toMap());
        events.add(e);
        flush();
    }

    public synchronized void recordDecision(TaskDDecision decision) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("event", "decision");
        e.putAll(decision.toMap());
        events.add(e);
        flush();
    }

    public synchronized void recordOutcome(Map<String, Object> outcome) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("event", "outcome");
        if (outcome != null) e.putAll(outcome);
        events.add(e);
        flush();
    }

    public synchronized List<Map<String, Object>> events() {
        return Collections.unmodifiableList(new ArrayList<>(events));
    }

    public synchronized void clear() { events.clear(); }

    private void flush() {
        try {
            File dir = new File(telemetryPath).getParentFile();
            if (dir != null) dir.mkdirs();
            try (FileWriter writer = new FileWriter(new File(telemetryPath), true)) {
                for (Map<String, Object> e : events) {
                    writer.write(jsonify(e) + "\n");
                }
            }
            events.clear();
        } catch (IOException e) {
            // I/O failures never abort field simulation; silently drop
        }
    }

    private String jsonify(Map<String, Object> map) {
        StringBuilder sb = new StringBuilder();
        sb.append('{');
        boolean first = true;
        for (Map.Entry<String, Object> entry : map.entrySet()) {
            if (!first) sb.append(',');
            first = false;
            sb.append('"').append(entry.getKey()).append('"');
            sb.append(':');
            sb.append(jsonValue(entry.getValue()));
        }
        sb.append('}');
        return sb.toString();
    }

    private String jsonValue(Object val) {
        if (val == null) return "null";
        if (val instanceof String) return '"' + val.toString().replace("\\", "\\\\").replace("\"", "\\\"") + '"';
        if (val instanceof Number) return val.toString();
        if (val instanceof Boolean) return val.toString();
        return '"' + val.toString().replace("\\", "\\\\").replace("\"", "\\\"") + '"';
    }
}