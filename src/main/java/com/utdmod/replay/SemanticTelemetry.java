package com.utdmod.replay;

import com.utdmod.config.UTDConfig;

import java.io.BufferedWriter;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Instant;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayDeque;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Opt-in semantic telemetry buffer (Stage D + forensic durability).
 *
 * <p>Disabled by default ({@link UTDConfig#semanticTelemetryEnabled}). When enabled,
 * callers may append versioned semantic records for export/tests without chat, accounts,
 * or raw input. Does not open network sockets.
 *
 * <p>In-memory store is a bounded {@link ArrayDeque} (FIFO overflow drops oldest).
 * Overflow count is observable via {@link #droppedCount()}. Optional durable JSONL
 * ({@link UTDConfig#semanticTelemetryPersist}) writes under {@code utd_logs/semantic_telemetry/}.
 * Persist I/O failures are swallowed so telemetry never aborts field simulation.
 */
public final class SemanticTelemetry {
    /** Bounded buffer; when full, oldest records are dropped (FIFO overflow). */
    public static final int MAX_RECORDS = 50_000;
    private static final String PERSIST_ROOT = "utd_logs/semantic_telemetry";

    private static final ArrayDeque<Map<String, Object>> BUFFER = new ArrayDeque<>();
    private static long droppedCount = 0L;
    private static BufferedWriter persistWriter;
    private static Path persistPath;
    /** Last path written this JVM session (survives {@link #flushAndClosePersist()}). */
    private static Path lastPersistPath;
    private static String persistSessionId;
    private static long persistIoFailures = 0L;
    /** True once the immutable provenance record has been written for the open session. */
    private static boolean provenanceFrozen = false;

    private SemanticTelemetry() {}

    public static boolean isEnabled() {
        return UTDConfig.semanticTelemetryEnabled;
    }

    public static synchronized void clear() {
        BUFFER.clear();
        droppedCount = 0L;
    }

    public static synchronized int size() {
        return BUFFER.size();
    }

    /** Number of records dropped due to FIFO overflow since last {@link #clear()}. */
    public static synchronized long droppedCount() {
        return droppedCount;
    }

    public static synchronized long persistIoFailures() {
        return persistIoFailures;
    }

    public static synchronized Path persistPath() {
        return persistPath != null ? persistPath : lastPersistPath;
    }

    /**
     * The session identifier currently bound to the open durable writer, or {@code null}
     * when no durable session is open. Never allocates a session id: this is a read-only
     * accessor so that callers (e.g. actuator instrumentation) can stamp records with the
     * authoritative session identity without side effects. Session ids are reset by
     * {@link #flushAndClosePersist()} and therefore cannot leak across world sessions.
     */
    public static synchronized String currentSessionId() {
        return persistSessionId;
    }

    public static synchronized void record(Map<String, Object> record) {
        recordBounded(record, MAX_RECORDS);
    }

    /**
     * Package-visible for unit tests of FIFO overflow without allocating {@link #MAX_RECORDS} entries.
     */
    static synchronized void recordBounded(Map<String, Object> record, int capacity) {
        if (!isEnabled() || record == null) {
            return;
        }
        int cap = Math.max(1, capacity);
        Map<String, Object> frozen = Collections.unmodifiableMap(new LinkedHashMap<>(record));
        if (BUFFER.size() >= cap) {
            BUFFER.pollFirst();
            droppedCount++;
        }
        BUFFER.addLast(frozen);
        maybePersist(frozen);
    }

    public static synchronized void recordRunMeta(String scenarioId, String note) {
        if (!isEnabled()) {
            return;
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("event", SemanticTelemetrySchema.EVENT_RUN_META);
        m.put("schema_version", SemanticTelemetrySchema.VERSION);
        m.put("scenario_id", scenarioId);
        m.put("note", note);
        m.put("contains_player_identity", false);
        m.put("contains_chat", false);
        m.put("contains_raw_input", false);
        record(m);
    }

    public static synchronized void recordFieldSnapshot(SemanticFieldSnapshot snapshot) {
        if (!isEnabled() || snapshot == null) {
            return;
        }
        record(snapshot.toMap());
    }

    public static synchronized void recordPerturbation(SemanticReplayEvent event) {
        if (!isEnabled() || event == null) {
            return;
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("event", SemanticTelemetrySchema.EVENT_PERTURBATION);
        m.put("schema_version", SemanticTelemetrySchema.VERSION);
        m.put("event_id", event.eventId);
        m.put("tick", event.tick);
        m.put("chunk_x", event.chunkX);
        m.put("chunk_z", event.chunkZ);
        m.put("event_type", event.eventType);
        m.put("source_id", event.sourceId);
        m.put("disturbance_magnitude", event.disturbanceMagnitude);
        m.put("provenance", event.provenance.id);
        m.put("certainty", event.certainty);
        m.put("calibrate_coefficients", event.calibrateCoefficients);
        if (event.empiricalSourceRef != null) {
            m.put("empirical_source_ref", event.empiricalSourceRef);
        }
        if (!event.aspectInputs.isEmpty()) {
            Map<String, Double> aspects = new LinkedHashMap<>();
            event.aspectInputs.forEach((k, v) -> aspects.put(k.contractId, v));
            m.put("aspect_inputs", aspects);
        }
        record(m);
    }

    /**
     * Records one observational actuator-evaluation event (Stage 5.1). The record is built by
     * the actuator from the exact local values already used in its decision path; this sink only
     * stores and persists it. No-op when telemetry is disabled. Serialization/storage failures are
     * counted by {@link #persistIoFailures()} and never propagate, so telemetry cannot alter
     * actuator behaviour.
     */
    public static synchronized void recordActuatorEvaluation(Map<String, Object> record) {
        if (!isEnabled() || record == null) {
            return;
        }
        record(record);
    }

    /** Immutable copy of buffered records (oldest first). */
    public static synchronized List<Map<String, Object>> snapshot() {
        return List.copyOf(BUFFER);
    }

    /**
     * Flush and close any durable writer. Safe to call when persist is disabled.
     * Does not clear the in-memory buffer.
     */
    public static synchronized void flushAndClosePersist() {
        if (persistWriter == null) {
            return;
        }
        try {
            maybeEmitProvenanceIntegrityWarning();
            persistWriter.flush();
            persistWriter.close();
        } catch (IOException ignored) {
            persistIoFailures++;
        } finally {
            persistWriter = null;
            provenanceFrozen = false;
            // Allow the next enabled session to open a fresh directory.
            persistSessionId = null;
            persistPath = null;
        }
    }

    /**
     * Writes an explicit integrity warning when the effective model configuration no longer
     * matches the configuration frozen into the session provenance record. The provenance
     * record itself is never rewritten — the session remains attributable, and the divergence
     * is recorded rather than hidden.
     */
    private static void maybeEmitProvenanceIntegrityWarning() throws IOException {
        if (!provenanceFrozen || persistWriter == null) {
            return;
        }
        if (!com.utdmod.provenance.SessionProvenance.hasEffectiveConfigDrifted()) {
            return;
        }
        Map<String, Object> warning = new LinkedHashMap<>();
        warning.put("event", SemanticTelemetrySchema.EVENT_PROVENANCE_INTEGRITY_WARNING);
        warning.put("schema_version", SemanticTelemetrySchema.VERSION);
        warning.put("session_id", persistSessionId);
        warning.put("warning",
            "effective model configuration changed after the session provenance record was frozen");
        persistWriter.write(toJsonLine(warning));
        persistWriter.newLine();
    }

    private static void maybePersist(Map<String, Object> frozen) {
        if (!UTDConfig.semanticTelemetryPersist) {
            return;
        }
        try {
            ensurePersistWriter();
            if (persistWriter == null) {
                return;
            }
            persistWriter.write(toJsonLine(frozen));
            persistWriter.newLine();
            // Periodic flush every 32 writes is handled by caller cadence; flush each line
            // keeps short sessions recoverable without a dedicated async pipeline.
            persistWriter.flush();
        } catch (IOException e) {
            persistIoFailures++;
        }
    }

    private static void ensurePersistWriter() throws IOException {
        if (persistWriter != null) {
            return;
        }
        if (persistSessionId == null) {
            persistSessionId = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH-mm-ss")
                .withZone(ZoneId.systemDefault())
                .format(Instant.now());
        }
        Path dir = Path.of(PERSIST_ROOT, persistSessionId);
        Files.createDirectories(dir);
        persistPath = dir.resolve("semantic.jsonl");
        lastPersistPath = persistPath;
        persistWriter = Files.newBufferedWriter(
            persistPath,
            StandardCharsets.UTF_8,
            StandardOpenOption.CREATE,
            StandardOpenOption.APPEND,
            StandardOpenOption.WRITE
        );
        Map<String, Object> header = new LinkedHashMap<>();
        header.put("event", SemanticTelemetrySchema.EVENT_RUN_META);
        header.put("schema_version", SemanticTelemetrySchema.VERSION);
        header.put("scenario_id", "live_session");
        header.put("note", "semantic_telemetry_persist_open");
        header.put("session_id", persistSessionId);
        header.put("contains_player_identity", false);
        header.put("contains_chat", false);
        header.put("contains_raw_input", false);
        persistWriter.write(toJsonLine(header));
        persistWriter.newLine();

        // Provenance record: captured once, written immediately after the header and before
        // any snapshot or perturbation, so it is the first data record of the session and is
        // immutable for the session's lifetime.
        writeProvenanceRecord();

        persistWriter.flush();
    }

    /**
     * Captures and writes the immutable session provenance record. The record binds this
     * session to the source state, loaded artifact, compiled substrate classes, runtime
     * environment, and effective model configuration that produced it.
     */
    private static void writeProvenanceRecord() throws IOException {
        com.utdmod.provenance.SessionProvenance.resetCache();
        Map<String, Object> provenance = new LinkedHashMap<>(com.utdmod.provenance.SessionProvenance.capture());
        provenance.put("session_id", persistSessionId);
        provenanceFrozen = true;
        persistWriter.write(toJsonLine(provenance));
        persistWriter.newLine();
    }

    /** Minimal JSON object serializer for flat/nested map values used by telemetry. */
    static String toJsonLine(Map<String, Object> map) {
        StringBuilder sb = new StringBuilder();
        sb.append('{');
        boolean first = true;
        for (Map.Entry<String, Object> e : map.entrySet()) {
            if (!first) sb.append(',');
            first = false;
            sb.append('"').append(escape(e.getKey())).append('"').append(':');
            appendValue(sb, e.getValue());
        }
        sb.append('}');
        return sb.toString();
    }

    @SuppressWarnings("unchecked")
    private static void appendValue(StringBuilder sb, Object v) {
        if (v == null) {
            sb.append("null");
        } else if (v instanceof Boolean || v instanceof Number) {
            sb.append(v);
        } else if (v instanceof Map<?, ?> nested) {
            sb.append('{');
            boolean first = true;
            for (Map.Entry<?, ?> e : nested.entrySet()) {
                if (!first) sb.append(',');
                first = false;
                sb.append('"').append(escape(String.valueOf(e.getKey()))).append('"').append(':');
                appendValue(sb, e.getValue());
            }
            sb.append('}');
        } else if (v instanceof Iterable<?> iterable) {
            sb.append('[');
            boolean first = true;
            for (Object item : iterable) {
                if (!first) sb.append(',');
                first = false;
                appendValue(sb, item);
            }
            sb.append(']');
        } else {
            sb.append('"').append(escape(String.valueOf(v))).append('"');
        }
    }

    private static String escape(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"");
    }
}
