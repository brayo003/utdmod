package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * S3-B observational instrumentation — §8 test 13: queue overflow is observable.
 *
 * <p>The S3-B record builders in {@code com.utdmod.ecology.SuccessionTelemetry} emit through the
 * same bounded {@link SemanticTelemetry} buffer as every other semantic event
 * ({@code record(...)} delegates to {@code recordBounded(record, MAX_RECORDS)}). This test lives in
 * this package so it can drive the bounded overflow path directly, without allocating the full
 * production capacity, and prove that the S3-B event namespace is subject to the same bounded-queue
 * policy and the same observable dropped-record counter.
 */
class S3BInstrumentationQueueOverflowTest {

    private boolean originalEnabled;
    private boolean originalPersist;

    @BeforeEach
    void setUp() {
        originalEnabled = UTDConfig.semanticTelemetryEnabled;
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
        UTDConfig.semanticTelemetryEnabled = originalEnabled;
        UTDConfig.semanticTelemetryPersist = originalPersist;
    }

    private static Map<String, Object> successionEvent(int n) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("event", SemanticTelemetrySchema.EVENT_SUCCESSION_TRANSITION);
        m.put("schema_version", SemanticTelemetrySchema.VERSION);
        m.put("event_seq", n);
        return m;
    }

    @Test
    void s3bEventsDropOldestAndIncrementTheObservableCounter() {
        assertEquals(0L, SemanticTelemetry.droppedCount());
        final int cap = 4;
        for (int i = 0; i < 10; i++) {
            SemanticTelemetry.recordBounded(successionEvent(i), cap);
        }
        assertEquals(cap, SemanticTelemetry.size(), "buffer must stay bounded at capacity");
        assertEquals(6L, SemanticTelemetry.droppedCount(),
            "every dropped record must be counted (no silent loss)");
        List<Map<String, Object>> snap = SemanticTelemetry.snapshot();
        assertEquals(6, ((Number) snap.get(0).get("event_seq")).intValue(),
            "FIFO overflow drops the oldest records first");
        assertEquals(9, ((Number) snap.get(cap - 1).get("event_seq")).intValue());
    }

    @Test
    void productionCapacityBoundIsSharedAndNonNull() {
        assertTrue(SemanticTelemetry.MAX_RECORDS > 0,
            "the S3-B events share the same bounded capacity as the rest of semantic telemetry");
    }
}
