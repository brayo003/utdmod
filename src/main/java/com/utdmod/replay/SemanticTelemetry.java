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
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.TimeUnit;

/**
 * Opt-in semantic telemetry buffer (Stage D + forensic durability).
 *
 * <p>Disabled by default ({@link UTDConfig#semanticTelemetryEnabled}). When enabled,
 * callers may append versioned semantic records for export/tests without chat, accounts,
 * or raw input. Does not open network sockets.
 *
 * <p>In-memory store is a bounded {@link ArrayDeque} (FIFO overflow drops oldest).
 * Overflow count is observable via {@link #droppedCount()}.
 *
 * <h2>Non-blocking durable persistence (S3-B instrumentation compliance correction)</h2>
 * Optional durable JSONL ({@link UTDConfig#semanticTelemetryPersist}) is written under
 * {@code utd_logs/semantic_telemetry/} by a <em>dedicated daemon writer thread</em>. The caller
 * thread (the Minecraft server tick thread) never performs disk I/O, never flushes, and never
 * blocks waiting for capacity:
 * <ul>
 *   <li>{@link #record(Map)} serialises the record and performs a single non-blocking
 *       {@link ArrayBlockingQueue#offer} on a bounded queue ({@link #PERSIST_QUEUE_CAPACITY}).</li>
 *   <li>Queue overflow drops the record and increments {@link #persistDropped()} — it is counted,
 *       never silently lost, and never blocks the producer.</li>
 *   <li>A monotonic {@code persist_seq} is stamped into every persisted record so ordering and
 *       missing records are detectable; accepted records are written in submission order by the
 *       single writer thread.</li>
 *   <li>{@link #flushAndClosePersist()} stops accepting new events, drains within
 *       {@link #PERSIST_DRAIN_TIMEOUT_MILLIS}, and reports any records that could not be persisted
 *       via {@link #persistUnpersisted()}. A durable final accounting record is written where the
 *       output file is writable.</li>
 *   <li>Writer failure is visible through {@link #persistIoFailures()} and the accounting record;
 *       it is never silent and never propagates into simulation.</li>
 * </ul>
 * The writer thread only ever acquires the class monitor for O(1) counter increments; it never
 * holds the submission lock while performing I/O, so the tick thread cannot be blocked on a disk
 * write.
 */
public final class SemanticTelemetry {
    /** Bounded in-memory snapshot buffer; when full, oldest records are dropped (FIFO overflow). */
    public static final int MAX_RECORDS = 50_000;

    /**
     * Bounded persistence queue capacity (records). Fixed and documented: when the writer thread
     * cannot keep up, further submissions are dropped and counted rather than blocking the tick
     * thread or accumulating without bound.
     */
    public static final int PERSIST_QUEUE_CAPACITY = 16_384;

    /** Documented upper bound on how long {@link #flushAndClosePersist()} waits for the drain. */
    public static final long PERSIST_DRAIN_TIMEOUT_MILLIS = 5_000L;

    private static final String PERSIST_ROOT = "utd_logs/semantic_telemetry";
    /** Test seam: when non-null, overrides {@link #PERSIST_ROOT}. Never set by production code. */
    private static Path persistRootOverride = null;

    /**
     * Test-only instrumentation boundary: override the durable persist root so that a test in
     * another package (e.g. the actuator instrumentation suite in {@code com.utdmod.field}) can
     * drive writer-initialization failure deterministically instead of writing under the cwd.
     * Production code never calls this; tests must reset it to {@code null} in their cleanup.
     */
    public static synchronized void setPersistRootOverride(Path root) {
        persistRootOverride = root;
    }

    private static final ArrayDeque<Map<String, Object>> BUFFER = new ArrayDeque<>();
    private static long droppedCount = 0L;

    // --- Non-blocking persistence subsystem -------------------------------------------------------
    /** A queued record: the submission sequence plus its serialised JSON line. */
    private record PersistEntry(long seq, String json) {}

    private static final ArrayBlockingQueue<PersistEntry> persistQueue =
        new ArrayBlockingQueue<>(PERSIST_QUEUE_CAPACITY);
    private static Thread persistThread;
    /** True while the open session accepts submissions; cleared by {@link #flushAndClosePersist()}. */
    private static volatile boolean persistAccepting = false;
    private static boolean persistThreadFinished = false;
    private static BufferedWriter persistWriter;
    private static Path persistPath;
    /** Last path written this JVM session (survives {@link #flushAndClosePersist()}). */
    private static Path lastPersistPath;
    private static String persistSessionId;
    /** Cumulative I/O failures (open/write/flush/close). Never silently swallowed into a decision. */
    private static long persistIoFailures = 0L;
    private static long persistSeq = 0L;
    private static long persistAccepted = 0L;
    private static long persistWritten = 0L;
    private static long persistDropped = 0L;
    private static long persistUnpersisted = 0L;
    private static long firstDroppedSeq = -1L;
    private static long lastDroppedSeq = -1L;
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

    /** Records accepted into the persistence queue during the current session. */
    public static synchronized long persistAccepted() {
        return persistAccepted;
    }

    /** Records actually written to the durable file during the current session. */
    public static synchronized long persistWritten() {
        return persistWritten;
    }

    /** Records dropped because the persistence queue was full (overflow). */
    public static synchronized long persistDropped() {
        return persistDropped;
    }

    /**
     * Records accepted but not written when the last session ended (persistence failure or a drain
     * that exceeded {@link #PERSIST_DRAIN_TIMEOUT_MILLIS}). Zero for a clean shutdown.
     */
    public static synchronized long persistUnpersisted() {
        return persistUnpersisted;
    }

    /** Current depth of the persistence queue (diagnostic / bound check). */
    public static int persistQueueDepth() {
        return persistQueue.size();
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

    /**
     * Opens (initializes) the durable telemetry session when persistence is configured, so that a
     * record built immediately afterwards can carry the authoritative session id. Returns the current
     * session id, or {@code null} when no durable session is (or will be) open.
     *
     * <p>This only allocates the session identity and starts the daemon writer thread; it performs
     * no disk I/O on the caller thread. File creation and the header/provenance records are written
     * by the writer thread. Idempotent: an already-open session is never re-initialized and the same
     * session id is reused for the whole runtime session (reset only by {@link #flushAndClosePersist()}).
     * No-op and no allocation when persistence is disabled. An open failure is counted and swallowed
     * exactly as {@link #maybePersist} does, so this can never abort or alter actuator execution.
     */
    public static synchronized String openSessionIfPersisting() {
        if (!isEnabled() || !UTDConfig.semanticTelemetryPersist) {
            return persistSessionId;
        }
        ensurePersistWriter();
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
     * Stop accepting new persistence events, drain the bounded queue within
     * {@link #PERSIST_DRAIN_TIMEOUT_MILLIS}, close the writer and reset the session. Safe to call
     * when persist is disabled or when no session is open. Does not clear the in-memory buffer.
     *
     * <p>This method is deliberately <em>not</em> {@code synchronized} at method level: it must not
     * hold the submission lock while joining the writer thread, otherwise the writer (which briefly
     * acquires the same monitor for counter increments) could deadlock. Any records that could not
     * be persisted are reported through {@link #persistUnpersisted()}.
     */
    public static void flushAndClosePersist() {
        Thread t;
        synchronized (SemanticTelemetry.class) {
            t = persistThread;
            if (t == null) {
                persistSessionId = null;
                persistPath = null;
                // No session was open here, but the last-known not-persisted total is still the
                // authoritative answer for the closed session.
                persistUnpersisted = persistAccepted - persistWritten;
                return;
            }
            persistAccepting = false;
        }
        t.interrupt();
        try {
            t.join(PERSIST_DRAIN_TIMEOUT_MILLIS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        synchronized (SemanticTelemetry.class) {
            persistThread = null;
            persistWriter = null;
            provenanceFrozen = false;
            persistSessionId = null;
            persistPath = null;
            persistQueue.clear();
            // Always recompute at the session boundary. A drain that exceeded the bound, a writer
            // that exited early after an open failure, and records submitted after the writer
            // stopped all leave accepted-but-unwritten records; none may be dropped silently.
            persistUnpersisted = persistAccepted - persistWritten;
        }
    }

    // ---------------------------------------------------------------------------------------------
    // Submission path (tick thread) — bounded and non-blocking
    // ---------------------------------------------------------------------------------------------

    /**
     * Enqueue the frozen record for asynchronous persistence. Serialises on the caller thread
     * (CPU only) and performs a single non-blocking {@code offer}. Never blocks on disk, never
     * flushes, and never waits for queue capacity: a full queue drops the record and increments
     * {@link #persistDropped()}.
     */
    private static synchronized void maybePersist(Map<String, Object> frozen) {
        if (!UTDConfig.semanticTelemetryPersist) {
            return;
        }
        ensurePersistWriter();
        if (!persistAccepting || persistThread == null) {
            return;
        }
        long seq = ++persistSeq;
        PersistEntry entry = new PersistEntry(seq, withPersistSeq(toJsonLine(frozen), seq));
        if (persistQueue.offer(entry)) {
            persistAccepted++;
        } else {
            persistDropped++;
            if (firstDroppedSeq < 0L) {
                firstDroppedSeq = seq;
            }
            lastDroppedSeq = seq;
        }
    }

    /**
     * Allocate the session identity and start the daemon writer thread. Performs no disk I/O on the
     * caller thread: directory creation, file open and the header/provenance records all happen on
     * the writer thread.
     */
    private static void ensurePersistWriter() {
        if (persistThread != null) {
            return;
        }
        if (!UTDConfig.semanticTelemetryPersist) {
            return;
        }
        if (persistSessionId == null) {
            persistSessionId = DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH-mm-ss")
                .withZone(ZoneId.systemDefault())
                .format(Instant.now());
        }
        Path dir = (persistRootOverride != null ? persistRootOverride : Path.of(PERSIST_ROOT))
            .resolve(persistSessionId);
        persistPath = dir.resolve("semantic.jsonl");
        lastPersistPath = persistPath;
        persistAccepting = true;
        persistThreadFinished = false;
        provenanceFrozen = false;
        Thread t = new Thread(() -> persistLoop(dir, persistPath, persistSessionId),
            "semantic-telemetry-writer");
        t.setDaemon(true);
        persistThread = t;
        t.start();
    }

    /** Stamp the submission sequence into a serialised record so gaps are detectable. */
    private static String withPersistSeq(String json, long seq) {
        if (json.length() >= 2 && json.charAt(json.length() - 1) == '}') {
            return json.substring(0, json.length() - 1) + ",\"persist_seq\":" + seq + "}";
        }
        return json;
    }

    // ---------------------------------------------------------------------------------------------
    // Writer thread — the only place that performs disk I/O
    // ---------------------------------------------------------------------------------------------

    /** Writer loop. The only production code path that touches the durable file. */
    private static void persistLoop(Path dir, Path path, String sessionId) {
        BufferedWriter writer = null;
        boolean opened = false;
        try {
            Files.createDirectories(dir);
            writer = Files.newBufferedWriter(
                path,
                StandardCharsets.UTF_8,
                StandardOpenOption.CREATE,
                StandardOpenOption.APPEND,
                StandardOpenOption.WRITE
            );
            opened = true;
            synchronized (SemanticTelemetry.class) {
                persistWriter = writer;
            }
            writeRaw(writer, headerLine(sessionId));

            // Provenance record: captured once, immediately after the header and before any queued
            // data record, so it is the first data record of the session and immutable for its life.
            writeRaw(writer, provenanceLine(sessionId));
            synchronized (SemanticTelemetry.class) {
                provenanceFrozen = true;
            }
            writer.flush();
        } catch (IOException e) {
            synchronized (SemanticTelemetry.class) {
                persistIoFailures++;
            }
        }

        if (opened) {
            try {
                drainLoop(writer);
            } catch (InterruptedException ie) {
                Thread.currentThread().interrupt();
                try {
                    flushRemaining(writer);
                } catch (IOException e) {
                    countIoFailure();
                }
            } catch (IOException e) {
                countIoFailure();
            }
            try {
                emitProvenanceIntegrityWarning(writer);
                writeRaw(writer, accountingLine(sessionId));
                writer.flush();
            } catch (IOException e) {
                countIoFailure();
            }
        }

        closeQuietly(writer);
        synchronized (SemanticTelemetry.class) {
            persistUnpersisted = persistAccepted - persistWritten;
            persistThreadFinished = true;
        }
    }

    /** Drain the queue in submission order, flushing after each readily-available batch. */
    private static void drainLoop(BufferedWriter writer) throws IOException, InterruptedException {
        while (true) {
            PersistEntry first = persistQueue.poll(50L, TimeUnit.MILLISECONDS);
            if (first != null) {
                writeRaw(writer, first.json());
                bumpWritten();
                PersistEntry next;
                while ((next = persistQueue.poll()) != null) {
                    writeRaw(writer, next.json());
                    bumpWritten();
                }
                writer.flush();
            }
            if (!persistAccepting && persistQueue.isEmpty()) {
                return;
            }
        }
    }

    /** Best-effort drain without further waiting, used when the drain is interrupted at shutdown. */
    private static void flushRemaining(BufferedWriter writer) throws IOException {
        PersistEntry e;
        while ((e = persistQueue.poll()) != null) {
            writeRaw(writer, e.json());
            bumpWritten();
        }
        writer.flush();
    }

    private static void writeRaw(BufferedWriter writer, String line) throws IOException {
        writer.write(line);
        writer.newLine();
    }

    private static void bumpWritten() {
        synchronized (SemanticTelemetry.class) {
            persistWritten++;
        }
    }

    private static void countIoFailure() {
        synchronized (SemanticTelemetry.class) {
            persistIoFailures++;
        }
    }

    private static void closeQuietly(BufferedWriter writer) {
        if (writer == null) {
            return;
        }
        try {
            writer.close();
        } catch (IOException ignored) {
            countIoFailure();
        }
    }

    private static String headerLine(String sessionId) {
        Map<String, Object> header = new LinkedHashMap<>();
        header.put("event", SemanticTelemetrySchema.EVENT_RUN_META);
        header.put("schema_version", SemanticTelemetrySchema.VERSION);
        header.put("scenario_id", "live_session");
        header.put("note", "semantic_telemetry_persist_open");
        header.put("session_id", sessionId);
        header.put("contains_player_identity", false);
        header.put("contains_chat", false);
        header.put("contains_raw_input", false);
        return toJsonLine(header);
    }

    /**
     * Captures and serialises the immutable session provenance record. The record binds this
     * session to the source state, loaded artifact, compiled substrate classes, runtime
     * environment, and effective model configuration that produced it.
     */
    private static String provenanceLine(String sessionId) {
        com.utdmod.provenance.SessionProvenance.resetCache();
        Map<String, Object> provenance = new LinkedHashMap<>(com.utdmod.provenance.SessionProvenance.capture());
        provenance.put("session_id", sessionId);
        return toJsonLine(provenance);
    }

    /** Durable final accounting record: what was accepted, written, dropped and left unpersisted. */
    private static String accountingLine(String sessionId) {
        long accepted;
        long written;
        long dropped;
        long failures;
        long firstDropped;
        long lastDropped;
        synchronized (SemanticTelemetry.class) {
            accepted = persistAccepted;
            written = persistWritten;
            dropped = persistDropped;
            failures = persistIoFailures;
            firstDropped = firstDroppedSeq;
            lastDropped = lastDroppedSeq;
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("event", SemanticTelemetrySchema.EVENT_PERSIST_ACCOUNTING);
        m.put("schema_version", SemanticTelemetrySchema.VERSION);
        m.put("session_id", sessionId);
        m.put("accepted", accepted);
        m.put("written", written);
        m.put("dropped", dropped);
        m.put("unpersisted", accepted - written);
        m.put("io_failures", failures);
        m.put("queue_capacity", PERSIST_QUEUE_CAPACITY);
        m.put("first_dropped_seq", firstDropped < 0L ? null : firstDropped);
        m.put("last_dropped_seq", lastDropped < 0L ? null : lastDropped);
        m.put("writer_failed", failures > 0L);
        return toJsonLine(m);
    }

    /**
     * Writes an explicit integrity warning when the effective model configuration no longer
     * matches the configuration frozen into the session provenance record. The provenance
     * record itself is never rewritten — the session remains attributable, and the divergence
     * is recorded rather than hidden.
     */
    private static void emitProvenanceIntegrityWarning(BufferedWriter writer) throws IOException {
        if (!provenanceFrozen || writer == null) {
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
        writeRaw(writer, toJsonLine(warning));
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
