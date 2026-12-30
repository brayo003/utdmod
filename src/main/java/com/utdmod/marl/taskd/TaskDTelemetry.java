package com.utdmod.marl.taskd;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * In-memory Task D telemetry log. Inputs and outputs are always logged when controllers and
 * tasks run; optional JSONL persistence is controlled by marl_taskd_telemetry_enabled at the
 * service boundary. Server stop clears retained state.
 */
public final class TaskDTelemetry {
    private final List<Map<String, Object>> events = new ArrayList<>();

    public synchronized void recordContribution(TaskDContributionRecord record) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("event", "contribution");
        e.putAll(record.toMap());
        events.add(e);
    }

    public synchronized void recordDecision(TaskDDecision decision) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("event", "decision");
        e.putAll(decision.toMap());
        events.add(e);
    }

    public synchronized void recordOutcome(Map<String, Object> outcome) {
        Map<String, Object> e = new LinkedHashMap<>();
        e.put("event", "outcome");
        if (outcome != null) e.putAll(outcome);
        events.add(e);
    }

    public synchronized List<Map<String, Object>> events() {
        return Collections.unmodifiableList(new ArrayList<>(events));
    }

    public synchronized void clear() { events.clear(); }
}
