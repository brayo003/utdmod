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
import net.minecraft.util.math.BlockPos;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** Synchronous, durable JSONL telemetry for Task D. Failed records remain inspectable in memory. */
public final class TaskDTelemetry {
    private static final Gson JSON = new GsonBuilder().serializeNulls().create();
    // JSON must be ready before the singleton scans an existing file at class initialization.
    private static final TaskDTelemetry INSTANCE = new TaskDTelemetry(
        Path.of("utd_logs", "taskd", "events.jsonl"));

    private final Path telemetryPath;
    private final List<Map<String, Object>> pending = new ArrayList<>();
    private final List<Map<String, Object>> failedRecords = new ArrayList<>();
    private long nextSequence;

    TaskDTelemetry(Path telemetryPath) {
        this.telemetryPath = telemetryPath;
        this.nextSequence = readLastSequence(telemetryPath);
    }

    public static TaskDTelemetry getInstance() { return INSTANCE; }

    public synchronized void recordContribution(TaskDContributionRecord record) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "contribution");
        if (record != null) event.putAll(record.toMap());
        record(event);
    }

    public synchronized void recordContribution(TaskDContributionRecord record, String trialId,
                                                String entityUuid, BlockPos worldPosition) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "contribution");
        if (record != null) event.putAll(record.toMap());
        event.put("trial_id", trialId);
        event.put("entity_uuid", entityUuid);
        event.put("world_position", worldPosition == null ? null : java.util.List.of(
            worldPosition.getX(), worldPosition.getY(), worldPosition.getZ()));
        event.put("server_tick", record == null ? null : record.atTick());
        record(event);
    }

    public synchronized void recordDecision(TaskDDecision decision) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "decision");
        if (decision != null) event.putAll(decision.toMap());
        record(event);
    }

    public synchronized void recordDecision(TaskDDecision decision, String trialId,
                                            BlockPos worldPosition) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "decision");
        if (decision != null) event.putAll(decision.toMap());
        event.put("trial_id", trialId);
        event.put("world_position", worldPosition == null ? null : java.util.List.of(
            worldPosition.getX(), worldPosition.getY(), worldPosition.getZ()));
        event.put("server_tick", decision == null ? null : decision.decisionTick());
        record(event);
    }

    public synchronized void recordOutcome(Map<String, Object> outcome) {
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", "outcome");
        if (outcome != null) event.putAll(outcome);
        record(event);
    }

    /** Persists an explicit Task D lifecycle or world-state event. */
    public synchronized void recordEvent(String eventType, Map<String, Object> fields) {
        if (eventType == null || eventType.isBlank()) {
            throw new IllegalArgumentException("Task D telemetry event type is required");
        }
        Map<String, Object> event = new LinkedHashMap<>();
        event.put("event", eventType);
        if (fields != null) event.putAll(fields);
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

    /** True when the JSONL ledger contains a trial initialization, regardless of its outcome. */
    public synchronized boolean hasTrialInitialization(String trialId) {
        if (trialId == null || trialId.isBlank() || !Files.isRegularFile(telemetryPath)) return false;
        try {
            for (String line : Files.readAllLines(telemetryPath, StandardCharsets.UTF_8)) {
                if (line.isBlank()) continue;
                Map<?, ?> event = JSON.fromJson(line, Map.class);
                if (event != null && "trial_initialized".equals(event.get("event"))
                        && trialId.equals(event.get("trial_id"))) return true;
            }
            return false;
        } catch (IOException | RuntimeException error) {
            throw new IllegalStateException("cannot inspect Task D trial ledger at "
                + telemetryPath.toAbsolutePath(), error);
        }
    }

    /** A trial is eligible for entity retirement only after a durable outcome exists. */
    public synchronized boolean hasTrialOutcome(String trialId) {
        if (trialId == null || trialId.isBlank() || !Files.isRegularFile(telemetryPath)) return false;
        try {
            for (String line : Files.readAllLines(telemetryPath, StandardCharsets.UTF_8)) {
                if (line.isBlank()) continue;
                Map<?, ?> event = JSON.fromJson(line, Map.class);
                if (event != null && "outcome".equals(event.get("event"))
                        && trialId.equals(event.get("trial_id"))) return true;
            }
            return false;
        } catch (IOException | RuntimeException error) {
            throw new IllegalStateException("cannot inspect Task D trial ledger at "
                + telemetryPath.toAbsolutePath(), error);
        }
    }

    /**
     * On process startup, mark every durably initialized but unterminated trial interrupted.
     * The recovery policy is abort-only: an in-memory scheduler is never reconstructed and
     * the old trial ID cannot be started a second time.
     */
    public synchronized List<String> markUnfinishedTrialsInterrupted(String reason) {
        if (!Files.isRegularFile(telemetryPath)) return List.of();
        Map<String, Map<String, Object>> open = new LinkedHashMap<>();
        try {
            for (String line : Files.readAllLines(telemetryPath, StandardCharsets.UTF_8)) {
                if (line.isBlank()) continue;
                Map<?, ?> event = JSON.fromJson(line, Map.class);
                if (event == null || !(event.get("trial_id") instanceof String trialId)
                        || trialId.isBlank()) continue;
                String type = String.valueOf(event.get("event"));
                if ("trial_initialized".equals(type)) {
                    Map<String, Object> copy = new LinkedHashMap<>();
                    for (Map.Entry<?, ?> entry : event.entrySet()) {
                        if (entry.getKey() instanceof String key) copy.put(key, entry.getValue());
                    }
                    open.put(trialId, copy);
                } else if ("outcome".equals(type) || "trial_interrupted".equals(type)) {
                    open.remove(trialId);
                }
            }
        } catch (IOException | RuntimeException error) {
            throw new IllegalStateException("cannot inspect Task D trial ledger at "
                + telemetryPath.toAbsolutePath(), error);
        }
        for (Map.Entry<String, Map<String, Object>> entry : open.entrySet()) {
            Map<String, Object> interrupted = new LinkedHashMap<>();
            interrupted.put("trial_id", entry.getKey());
            interrupted.put("experiment_id", entry.getValue().get("experiment_id"));
            interrupted.put("reason", reason == null ? "server_restart_abort_only" : reason);
            interrupted.put("recovery_policy", "abort_not_resume");
            interrupted.put("server_tick", null);
            recordEvent("trial_interrupted", interrupted);
        }
        return List.copyOf(open.keySet());
    }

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
        envelope.put("event_sequence", nextSequence + 1L);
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
                    StandardOpenOption.CREATE, StandardOpenOption.READ, StandardOpenOption.WRITE);
                 java.nio.channels.FileLock ignored = channel.lock()) {
                long persistedSequence = recoverTailAndReadLastSequence(channel);
                long sequence = Math.max(nextSequence, persistedSequence) + 1;
                event.put("event_sequence", sequence);
                line = (JSON.toJson(event) + "\n").getBytes(StandardCharsets.UTF_8);
                channel.position(channel.size());
                ByteBuffer buffer = ByteBuffer.wrap(line);
                while (buffer.hasRemaining()) channel.write(buffer);
                channel.force(true);
                nextSequence = sequence;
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

    private static long readLastSequence(Path path) {
        if (path == null || !Files.isRegularFile(path)) return 0L;
        try (FileChannel channel = FileChannel.open(path, StandardOpenOption.READ,
                StandardOpenOption.WRITE);
             java.nio.channels.FileLock ignored = channel.lock()) {
            return recoverTailAndReadLastSequence(channel);
        } catch (IOException error) {
            throw new IllegalStateException("cannot inspect Task D telemetry sequence at " + path, error);
        }
    }

    /** Truncates an incomplete trailing JSONL record and returns the last durable sequence. */
    private static long recoverTailAndReadLastSequence(FileChannel channel) throws IOException {
        long size = channel.size();
        if (size == 0) return 0L;
        ByteBuffer tailByte = ByteBuffer.allocate(1);
        channel.read(tailByte, size - 1);
        boolean terminated = tailByte.array()[0] == (byte) '\n';
        if (!terminated) {
            long start = Math.max(0L, size - 1_048_576L);
            int length = Math.toIntExact(size - start);
            ByteBuffer tail = ByteBuffer.allocate(length);
            channel.read(tail, start);
            int lastNewline = -1;
            byte[] bytes = tail.array();
            for (int i = bytes.length - 1; i >= 0; i--) {
                if (bytes[i] == (byte) '\n') { lastNewline = i; break; }
            }
            channel.truncate(lastNewline < 0 ? 0L : start + lastNewline + 1L);
            size = channel.size();
            if (size == 0) return 0L;
        }

        long windowStart = Math.max(0L, size - 1_048_576L);
        int windowLength = Math.toIntExact(size - windowStart);
        ByteBuffer window = ByteBuffer.allocate(windowLength);
        channel.read(window, windowStart);
        byte[] bytes = window.array();
        int end = bytes.length;
        if (end > 0 && bytes[end - 1] == (byte) '\n') end--;
        int start = end - 1;
        while (start >= 0 && bytes[start] != (byte) '\n') start--;
        String lastLine = new String(bytes, start + 1, end - start - 1, StandardCharsets.UTF_8);
        try {
            return JSON.fromJson(lastLine, Map.class).get("event_sequence") instanceof Number n
                ? n.longValue() : 0L;
        } catch (RuntimeException error) {
            throw new IOException("invalid final complete Task D JSONL record", error);
        }
    }
}
