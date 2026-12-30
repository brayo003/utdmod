package com.utdmod.marl.taskd;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.utdmod.UTDMod;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Synchronous, durable JSONL telemetry for Task D. Failed records remain inspectable in memory. */
public final class TaskDTelemetry {
    private static final TaskDTelemetry INSTANCE = new TaskDTelemetry(
        Path.of("utd_logs", "taskd", "events.jsonl"));
    private static final Gson JSON = new GsonBuilder().serializeNulls().create();

    private final Path telemetryPath;
    private final List<Map<String, Object>> pending = new ArrayList<>();
    private final List<Map<String, Object>> failedRecords = new ArrayList<>();
    private long nextSequence;

    private TaskDTelemetry(Path telemetryPath) { this.telemetryPath = telemetryPath; }

    public static TaskDTelemetry getInstance() { return INSTANCE; }

    public synchronized void recordContribution(TaskDContributionRecord record) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "contribution");
        if (record != null) event.putAll(record.toMap());
        record(event);
    }

    public synchronized void recordDecision(TaskDDecision decision) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "decision");
        if (decision != null) event.putAll(decision.toMap());
        record(event);
    }

    public synchronized void recordOutcome(Map<String, Object> outcome) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "outcome");
        if (outcome != null) event.putAll(outcome);
        record(event);
    }

    public synchronized List<Map<String, Object>> events() {
        List<Map<String, Object>> result = new ArrayList<>(pending);
        return Collections.unmodifiableList(result);
    }

    /** Records that could not be persisted, including their assigned sequence and error text. */
    public synchronized List<Map<String, Object>> failedRecords() {
        return Collections.unmodifiableList(new ArrayList<>(failedRecords));
    }

    public Path telemetryPath() { return telemetryPath; }

    /** Flush any queued records. Throws on failure and never clears an unwritten record. */
    public synchronized void flush() {
        while (!pending.isEmpty()) persistOne(pending.get(0));
    }

    /** Compatibility method: clears only in-memory state after the caller has persisted it. */
    public synchronized void clear() {
        flush();
        pending.clear();
    }

    private void record(Map<String, Object> body) {
        Map<String, Object> envelope = new LinkedHashMap<>();
        envelope.put("event_sequence", ++nextSequence);
        envelope.put("timestamp_utc", Instant.now().toString());
        envelope.put("experiment_id", TaskDConfig.experimentId);
        envelope.putAll(body);
        pending.add(envelope);
        flush();
    }

    private void persistOne(Map<String, Object> event) {
        try {
            Path parent = telemetryPath.toAbsolutePath().getParent();
            if (parent != null) Files.createDirectories(parent);
            byte[] line = (JSON.toJson(event) + "\n").getBytes(StandardCharsets.UTF_8);
            try (FileChannel channel = FileChannel.open(telemetryPath,
                    StandardOpenOption.CREATE, StandardOpenOption.WRITE, StandardOpenOption.APPEND)) {
                ByteBuffer buffer = ByteBuffer.wrap(line);
                while (buffer.hasRemaining()) channel.write(buffer);
                channel.force(true);
            }
            pending.remove(0);
        } catch (IOException error) {
            Map<String, Object> failed = new LinkedHashMap<>(event);
            failed.put("persistence_error", error.toString());
            failedRecords.add(failed);
            UTDMod.LOGGER.error("Task D telemetry write failed for sequence {} at {}. " +
                "Record remains pending and is available from failedRecords().",
                event.get("event_sequence"), telemetryPath.toAbsolutePath(), error);
            throw new IllegalStateException("Task D telemetry write failed for sequence " +
                event.get("event_sequence") + " at " + telemetryPath.toAbsolutePath(), error);
        }
    }
}
