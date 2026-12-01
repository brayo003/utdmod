package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * S3-B instrumentation compliance correction — Req A: the telemetry persistence path must be
 * genuinely non-blocking for the Minecraft server tick thread.
 *
 * <p>These tests are executable demonstrations (not descriptions) of the §4 properties:
 * <ul>
 *   <li>submission performs no disk I/O on the calling thread;</li>
 *   <li>queue saturation does not block the producer and overflow is explicitly counted;</li>
 *   <li>accepted records are drained in submission order and are gap-detectable by
 *       {@code persist_seq};</li>
 *   <li>a writer open failure is reported, and every accepted-but-unwritten record is accounted
 *       for rather than silently lost;</li>
 *   <li>no disk write or blocking queue operation is reachable from the submission path
 *       (source-inspection test).</li>
 * </ul>
 *
 * <p>The tests drive the real production submission path ({@link SemanticTelemetry#record}). They
 * simulate a stalled writer only through the same private static seams the existing suite already
 * manipulates by reflection ({@code persistThread}, {@code persistAccepting}); no production
 * behaviour is changed and nothing is written outside a JUnit {@code @TempDir}.
 */
class S3BNonBlockingPersistTest {

    private boolean originalEnabled;
    private boolean originalPersist;
    private long ioFailuresBaseline;
    private Thread stalledWriter;

    @BeforeEach
    void setUp() {
        originalEnabled = UTDConfig.semanticTelemetryEnabled;
        originalPersist = UTDConfig.semanticTelemetryPersist;
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.setPersistRootOverride(null);
        SemanticTelemetry.clear();
        ioFailuresBaseline = SemanticTelemetry.persistIoFailures();
    }

    @AfterEach
    void tearDown() throws Exception {
        if (stalledWriter != null) {
            stalledWriter.interrupt();
            stalledWriter = null;
        }
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        SemanticTelemetry.setPersistRootOverride(null);
        setStatic("persistAccepting", Boolean.FALSE);
        setStatic("persistThread", null);
        restoreIoFailures(ioFailuresBaseline);
        UTDConfig.semanticTelemetryEnabled = originalEnabled;
        UTDConfig.semanticTelemetryPersist = originalPersist;
    }

    // -------------------------------------------------------------------------------------------
    // 1. Submission does not wait for, or perform, the disk write
    // -------------------------------------------------------------------------------------------

    @Test
    void submissionDoesNotPerformDiskIoOnTheCallerThread() throws Exception {
        installStalledWriter();
        long acceptedBefore = SemanticTelemetry.persistAccepted();
        long writtenBefore = SemanticTelemetry.persistWritten();

        final int n = 200;
        for (int i = 0; i < n; i++) {
            SemanticTelemetry.record(sampleRecord(i));
        }

        // The caller only serialised and enqueued. Because the writer is stalled, nothing can have
        // been written: the record is pending in the bounded queue, proving submission returned
        // without performing the durable write itself.
        assertEquals(writtenBefore, SemanticTelemetry.persistWritten(),
            "the submitting (tick) thread must not perform the durable write");
        assertEquals(acceptedBefore + n, SemanticTelemetry.persistAccepted());
        assertEquals(n, SemanticTelemetry.persistQueueDepth(),
            "accepted records must be pending in the bounded queue, not yet on disk");
    }

    // -------------------------------------------------------------------------------------------
    // 2. Queue saturation does not block the producer; overflow is explicitly counted
    // -------------------------------------------------------------------------------------------

    @Test
    void saturationDoesNotBlockProducerAndOverflowIsCounted() throws Exception {
        installStalledWriter();
        long droppedBefore = SemanticTelemetry.persistDropped();

        final int capacity = SemanticTelemetry.PERSIST_QUEUE_CAPACITY;
        final int overflow = 250;
        long startNanos = System.nanoTime();
        for (int i = 0; i < capacity + overflow; i++) {
            SemanticTelemetry.record(sampleRecord(i));
        }
        long elapsedMillis = (System.nanoTime() - startNanos) / 1_000_000L;

        assertEquals(overflow, SemanticTelemetry.persistDropped() - droppedBefore,
            "every submission beyond capacity must be counted as dropped (no silent loss)");
        assertTrue(SemanticTelemetry.persistQueueDepth() <= capacity,
            "the persistence queue must remain bounded at its documented capacity");
        assertTrue(elapsedMillis < 10_000L,
            "queue saturation must not block the producer (took " + elapsedMillis + " ms)");
    }

    // -------------------------------------------------------------------------------------------
    // 3. Accepted records are drained in submission order and are gap-detectable
    // -------------------------------------------------------------------------------------------

    @Test
    void acceptedEventOrderingIsPreservedAcrossCleanShutdown(@TempDir Path tmp) throws Exception {
        SemanticTelemetry.setPersistRootOverride(tmp);
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.openSessionIfPersisting();

        long acceptedBefore = SemanticTelemetry.persistAccepted();
        long writtenBefore = SemanticTelemetry.persistWritten();

        final int n = 500;
        for (int i = 0; i < n; i++) {
            SemanticTelemetry.record(sampleRecord(i));
        }
        SemanticTelemetry.flushAndClosePersist();

        assertEquals(n, SemanticTelemetry.persistAccepted() - acceptedBefore);
        assertEquals(n, SemanticTelemetry.persistWritten() - writtenBefore,
            "a clean shutdown must drain every accepted record within the documented bound");

        Path path = SemanticTelemetry.persistPath();
        assertNotNull(path, "the writer must record its persist path");
        assertTrue(Files.exists(path));

        List<String> lines = Files.readAllLines(path, StandardCharsets.UTF_8);
        List<Long> seqs = new ArrayList<>();
        List<Integer> markers = new ArrayList<>();
        for (String line : lines) {
            if (line.contains("\"persist_seq\"")) {
                seqs.add(extractLong(line, "persist_seq"));
                markers.add((int) extractLong(line, "marker"));
            }
        }
        assertEquals(n, seqs.size(), "every accepted record must be durable");
        long first = seqs.get(0);
        for (int i = 0; i < n; i++) {
            assertEquals(first + i, seqs.get(i),
                "persist_seq must be contiguous and monotonic, so any lost record is detectable");
            assertEquals(i, markers.get(i), "durable order must equal submission order");
        }

        // The durable final accounting record must be internally consistent. The counters are
        // JVM-cumulative (equal to the session totals in a single-session production run), so the
        // accounting record is checked for self-consistency rather than assuming a zero baseline.
        String accounting = lines.get(lines.size() - 1);
        assertTrue(accounting.contains(SemanticTelemetrySchema.EVENT_PERSIST_ACCOUNTING),
            "the session must end with a durable accounting record");
        long accAccepted = extractLong(accounting, "accepted");
        long accWritten = extractLong(accounting, "written");
        assertEquals(accAccepted - accWritten, extractLong(accounting, "unpersisted"),
            "the accounting record must state unpersisted = accepted - written");
        assertEquals(SemanticTelemetry.PERSIST_QUEUE_CAPACITY,
            extractLong(accounting, "queue_capacity"),
            "the accounting record must publish the fixed, documented queue capacity");
    }

    // -------------------------------------------------------------------------------------------
    // 4. Writer failure is reported and every accepted-but-unwritten record is accounted for
    // -------------------------------------------------------------------------------------------

    @Test
    void writerFailureIsVisibleAndRecordsAreAccountedNotLost(@TempDir Path tmp) throws Exception {
        // The persist root is a regular file, so creating the session directory must fail.
        Path asFile = tmp.resolve("not_a_directory");
        Files.writeString(asFile, "x");
        SemanticTelemetry.setPersistRootOverride(asFile);
        SemanticTelemetry.flushAndClosePersist();

        long failuresBefore = SemanticTelemetry.persistIoFailures();
        long acceptedBefore = SemanticTelemetry.persistAccepted();
        long writtenBefore = SemanticTelemetry.persistWritten();

        SemanticTelemetry.openSessionIfPersisting();
        for (int i = 0; i < 50; i++) {
            SemanticTelemetry.record(sampleRecord(i));
        }
        assertTrue(awaitIoFailureAbove(failuresBefore),
            "the writer open failure must be reported, never silently swallowed");
        SemanticTelemetry.flushAndClosePersist();

        assertEquals(50, SemanticTelemetry.persistAccepted() - acceptedBefore,
            "records are still accepted by the bounded queue (the producer never blocks)");
        assertEquals(0, SemanticTelemetry.persistWritten() - writtenBefore,
            "nothing can be written when the writer failed to open");
        assertEquals(SemanticTelemetry.persistAccepted() - SemanticTelemetry.persistWritten(),
            SemanticTelemetry.persistUnpersisted(),
            "every accepted-but-unwritten record must be explicitly accounted for");
    }

    // -------------------------------------------------------------------------------------------
    // 5. No disk write or blocking queue operation is reachable from the submission path
    // -------------------------------------------------------------------------------------------

    @Test
    void noDiskIoOrBlockingQueueOpIsReachableFromTheSubmissionPath() throws Exception {
        String source =
            Files.readString(Path.of("src/main/java/com/utdmod/replay/SemanticTelemetry.java"));

        String maybePersist = methodBody(source, "private static synchronized void maybePersist");
        assertFalse(maybePersist.contains("Files."),
            "the submission path must not touch the filesystem");
        assertFalse(maybePersist.contains(".flush("),
            "the submission path must not flush a writer");
        assertFalse(maybePersist.contains(".take("),
            "a blocking take() must never be used on the submission path");
        assertFalse(maybePersist.contains(".put("),
            "a blocking put() must never be used on the submission path");
        assertFalse(maybePersist.contains(".join("),
            "the submission path must not wait for a thread");
        assertTrue(maybePersist.contains("persistQueue.offer("),
            "submission must use the non-blocking, bounded offer()");

        String ensure = methodBody(source, "private static void ensurePersistWriter");
        assertFalse(ensure.contains("Files."),
            "the submission path must not create directories or open the durable file");
        assertFalse(ensure.contains(".flush("),
            "the submission path must not flush");
        assertTrue(ensure.contains("new Thread(") && ensure.contains("setDaemon(true)"),
            "the writer must be a daemon thread so shutdown cannot hang on it");
    }

    // -------------------------------------------------------------------------------------------
    // helpers
    // -------------------------------------------------------------------------------------------

    private static Map<String, Object> sampleRecord(int marker) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("event", SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);
        m.put("schema_version", SemanticTelemetrySchema.VERSION);
        m.put("marker", marker);
        return m;
    }

    /**
     * Installs a live but permanently stalled writer thread through the existing private static
     * seams, so submissions are guaranteed to be observable as pending queue entries.
     */
    private void installStalledWriter() throws Exception {
        stalledWriter = new Thread(() -> {
            for (;;) {
                try {
                    Thread.sleep(3_600_000L);
                } catch (InterruptedException e) {
                    return;
                }
            }
        }, "test-stalled-telemetry-writer");
        stalledWriter.setDaemon(true);
        stalledWriter.start();
        setStatic("persistAccepting", Boolean.TRUE);
        setStatic("persistThread", stalledWriter);
    }

    private static void setStatic(String name, Object value) throws Exception {
        Field field = SemanticTelemetry.class.getDeclaredField(name);
        field.setAccessible(true);
        field.set(null, value);
    }

    /** {@code persistIoFailures} is JVM-cumulative with no public reset; restore the baseline. */
    private static void restoreIoFailures(long value) throws Exception {
        Field field = SemanticTelemetry.class.getDeclaredField("persistIoFailures");
        field.setAccessible(true);
        field.setLong(null, value);
    }

    private static boolean awaitIoFailureAbove(long before) throws InterruptedException {
        long deadline = System.nanoTime()
            + java.util.concurrent.TimeUnit.MILLISECONDS.toNanos(
                SemanticTelemetry.PERSIST_DRAIN_TIMEOUT_MILLIS);
        while (System.nanoTime() < deadline) {
            if (SemanticTelemetry.persistIoFailures() > before) {
                return true;
            }
            Thread.sleep(10L);
        }
        return SemanticTelemetry.persistIoFailures() > before;
    }

    private static String methodBody(String source, String signature) {
        int start = source.indexOf(signature);
        assertTrue(start >= 0, "method signature not found: " + signature);
        int brace = source.indexOf('{', start);
        int depth = 0;
        for (int i = brace; i < source.length(); i++) {
            char c = source.charAt(i);
            if (c == '{') {
                depth++;
            } else if (c == '}') {
                depth--;
                if (depth == 0) {
                    return source.substring(brace, i + 1);
                }
            }
        }
        throw new IllegalStateException("unbalanced braces after " + signature);
    }

    private static long extractLong(String line, String key) {
        int k = line.indexOf("\"" + key + "\"");
        assertTrue(k >= 0, "key not present in line: " + key);
        int i = line.indexOf(':', k) + 1;
        while (i < line.length() && line.charAt(i) == ' ') {
            i++;
        }
        int start = i;
        if (i < line.length() && line.charAt(i) == '-') {
            i++;
        }
        while (i < line.length() && Character.isDigit(line.charAt(i))) {
            i++;
        }
        return Long.parseLong(line.substring(start, i));
    }
}
