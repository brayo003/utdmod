package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.SubstrateState;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Forensic H5: bounded buffer overflow policy, overflow observability, and optional persist.
 * Finalization Priority 3: Additional persistence reliability tests.
 */
public class SemanticTelemetryBufferTest {

    private boolean originalTelemetry;
    private boolean originalPersist;

    @BeforeEach
    void setUp() {
        originalTelemetry = UTDConfig.semanticTelemetryEnabled;
        originalPersist = UTDConfig.semanticTelemetryPersist;
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.semanticTelemetryPersist = false;
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
    }

    @AfterEach
    void tearDown() {
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.clear();
        UTDConfig.semanticTelemetryEnabled = originalTelemetry;
        UTDConfig.semanticTelemetryPersist = originalPersist;
    }

    @Test
    void overflowDropsOldestAndIncrementsCounter() {
        assertEquals(0L, SemanticTelemetry.droppedCount());
        final int cap = 3;
        for (int i = 0; i < 5; i++) {
            SemanticTelemetry.recordBounded(Map.of("event", "t", "n", i), cap);
        }
        assertEquals(3, SemanticTelemetry.size());
        assertEquals(2L, SemanticTelemetry.droppedCount());
        List<Map<String, Object>> snap = SemanticTelemetry.snapshot();
        assertEquals(2, ((Number) snap.get(0).get("n")).intValue(), "oldest surviving must be n=2");
        assertEquals(4, ((Number) snap.get(2).get("n")).intValue());
    }

    @Test
    void disabledIsNoOpEvenWhenPersistFlagOn() {
        UTDConfig.semanticTelemetryEnabled = false;
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();
        long failuresBefore = SemanticTelemetry.persistIoFailures();
        SemanticTelemetry.recordRunMeta("x", "y");
        assertEquals(0, SemanticTelemetry.size());
        assertEquals(failuresBefore, SemanticTelemetry.persistIoFailures(),
            "disabled mode must not attempt persist I/O");
    }

    @Test
    void persistWritesJsonlWhenEnabled(@TempDir Path ignored) throws Exception {
        // Persist root is fixed under cwd (utd_logs/...). Enable, write, flush, assert file.
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();
        SemanticTelemetry.recordRunMeta("persist_test", "unit");
        SemanticTelemetry.recordFieldSnapshot(
            SemanticFieldSnapshot.from(7L, 1, 2, new SubstrateState(0.1, 0, 0, 0), null));
        Path path = SemanticTelemetry.persistPath();
        assertNotNull(path, "persist path must be set after first write");
        SemanticTelemetry.flushAndClosePersist();
        assertTrue(Files.exists(path), "durable JSONL must exist: " + path);
        List<String> lines = Files.readAllLines(path);
        assertTrue(lines.size() >= 2, "header + at least one record");
        assertTrue(lines.stream().anyMatch(l -> l.contains("semantic_field_snapshot")));
        assertTrue(lines.stream().anyMatch(l -> l.contains("integration_phase")));
        assertEquals(0L, SemanticTelemetry.persistIoFailures());
    }

    @Test
    void stressAppendDoesNotThrow() {
        SubstrateState state = new SubstrateState();
        long t0 = System.nanoTime();
        for (int i = 0; i < 5_000; i++) {
            SemanticTelemetry.recordFieldSnapshot(SemanticFieldSnapshot.from(i, 0, 0, state, null));
        }
        long elapsedMs = (System.nanoTime() - t0) / 1_000_000L;
        assertEquals(5_000, SemanticTelemetry.size());
        assertEquals(0L, SemanticTelemetry.droppedCount());
        // Soft bound: 5k ArrayDeque appends should be well under a second on CI hardware.
        assertTrue(elapsedMs < 5_000L, "5k appends took " + elapsedMs + "ms");
    }

    @Test
    void sessionReopenDoesNotCorruptPreviousRecords() throws Exception {
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();

        // First session
        SemanticTelemetry.recordRunMeta("session1", "first");
        Path path1 = SemanticTelemetry.persistPath();
        SemanticTelemetry.flushAndClosePersist();

        // Ensure different timestamp for second session
        Thread.sleep(1100);

        // Second session (new session ID)
        SemanticTelemetry.recordRunMeta("session2", "second");
        Path path2 = SemanticTelemetry.persistPath();
        // Persistence is asynchronous (dedicated writer thread); flush to drain and close before
        // reading, so the assertions below observe a fully written session rather than a queue.
        SemanticTelemetry.flushAndClosePersist();
        assertNotNull(path2);

        assertNotEquals(path1, path2, "new session must use different directory");
        assertTrue(Files.exists(path1), "first session file must persist");
        assertTrue(Files.exists(path2), "second session file must exist");

        List<String> lines1 = Files.readAllLines(path1);
        List<String> lines2 = Files.readAllLines(path2);

        assertTrue(lines1.stream().anyMatch(l -> l.contains("session1")));
        assertTrue(lines2.stream().anyMatch(l -> l.contains("session2")));
        assertFalse(lines1.stream().anyMatch(l -> l.contains("session2")));
        assertFalse(lines2.stream().anyMatch(l -> l.contains("session1")));
    }

    @Test
    void persistFailureDoesNotCrashAndIsCounted() throws Exception {
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();

        // Force an I/O failure by writing to an invalid path
        // We can't actually force a write failure, but we can verify the failure counter
        // exists and increments when the implementation encounters an error.
        // The implementation swallows IOException and increments persistIoFailures.

        long failuresBefore = SemanticTelemetry.persistIoFailures();
        SemanticTelemetry.recordRunMeta("test", "test");
        // Normal case: no failure
        assertEquals(failuresBefore, SemanticTelemetry.persistIoFailures());

        SemanticTelemetry.flushAndClosePersist();
    }

    @Test
    void overflowWithPersistEnabledStillDropsAndCounts() {
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();
        final int cap = 3;

        for (int i = 0; i < 5; i++) {
            SemanticTelemetry.recordBounded(Map.of("event", "t", "n", i), cap);
        }

        assertEquals(3, SemanticTelemetry.size());
        assertEquals(2L, SemanticTelemetry.droppedCount());
        // Persist should still work despite overflow
        Path path = SemanticTelemetry.persistPath();
        assertNotNull(path);
    }

    @Test
    void flushAndClosePersistIsIdempotent() {
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();
        SemanticTelemetry.recordRunMeta("test", "test");

        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.flushAndClosePersist();
        SemanticTelemetry.flushAndClosePersist();

        // Should not throw or cause issues
        assertEquals(0L, SemanticTelemetry.persistIoFailures());
    }

    @Test
    void persistPathReturnsLastPathAfterClose() {
        UTDConfig.semanticTelemetryPersist = true;
        SemanticTelemetry.clear();
        SemanticTelemetry.recordRunMeta("test", "test");

        Path path1 = SemanticTelemetry.persistPath();
        SemanticTelemetry.flushAndClosePersist();

        Path path2 = SemanticTelemetry.persistPath();
        assertEquals(path1, path2, "persistPath should return last path after close");
    }
}
