package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.AspectType;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.*;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Finalization Priority 2: Event identity and telemetry integrity.
 * Tests that same-tick same-chunk events can be distinguished via event_id.
 */
public class EventIdentityDisambiguationTest {

    private boolean originalEnabled;

    @BeforeEach
    void setUp() {
        originalEnabled = UTDConfig.semanticTelemetryEnabled;
        UTDConfig.semanticTelemetryEnabled = true;
        SemanticTelemetry.clear();
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalEnabled;
        SemanticTelemetry.clear();
    }

    @Test
    void distinctEventsInSameTickAndChunkHaveDifferentIds() {
        SemanticReplayEvent ev1 = new SemanticReplayEvent(
            100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.SYNTHETIC, "", false, null);
        SemanticReplayEvent ev2 = new SemanticReplayEvent(
            100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.SYNTHETIC, "", false, null);

        assertNotEquals(ev1.eventId, ev2.eventId,
            "events with same tick/chunk/type/source must have different IDs");
    }

    @Test
    void eventIdPropagatesThroughTelemetry() {
        String testId = UUID.randomUUID().toString();
        SemanticReplayEvent event = new SemanticReplayEvent(
            testId, 100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.LIVE_UTD, "test", false, null);

        SemanticTelemetry.recordPerturbation(event);
        List<Map<String, Object>> buffer = SemanticTelemetry.snapshot();

        assertEquals(1, buffer.size());
        Map<String, Object> record = buffer.get(0);
        assertEquals(testId, record.get("event_id"),
            "event_id must be preserved in telemetry record");
    }

    @Test
    void oneEventAffectingMultipleChunksHasSingleEventId() {
        // Forestry pattern: one event at origin, neighbors are field effects
        String eventId = UUID.randomUUID().toString();
        SemanticReplayEvent origin = new SemanticReplayEvent(
            eventId, 100, 5, 5, "FORESTRY", "mature_tree", 0.0085, null,
            EventProvenance.LIVE_UTD, "live_observed", false, null);

        SemanticTelemetry.recordPerturbation(origin);
        List<Map<String, Object>> buffer = SemanticTelemetry.snapshot();

        assertEquals(1, buffer.size());
        assertEquals(eventId, buffer.get(0).get("event_id"));
        // Field effects on neighbors are NOT separate semantic events
        // They are represented in subsequent snapshots
    }

    @Test
    void eventWithAspectsPreservesId() {
        String testId = UUID.randomUUID().toString();
        Map<AspectType, Double> aspects = new EnumMap<>(AspectType.class);
        aspects.put(AspectType.ARCANE, 0.08);

        SemanticReplayEvent event = new SemanticReplayEvent(
            testId, 100, 5, 5, "ENCHANT", "enchanting_table", 0.01, aspects,
            EventProvenance.LIVE_UTD, "live_observed", false, null);

        SemanticTelemetry.recordPerturbation(event);
        List<Map<String, Object>> buffer = SemanticTelemetry.snapshot();

        assertEquals(1, buffer.size());
        assertEquals(testId, buffer.get(0).get("event_id"));
        assertNotNull(buffer.get(0).get("aspect_inputs"));
    }

    @Test
    void syntheticEventGeneratesRandomId() {
        SemanticReplayEvent event = SemanticReplayEvent.impulse(100, 0.01);

        assertNotNull(event.eventId);
        assertFalse(event.eventId.isEmpty());
        // Verify it's a valid UUID format
        assertDoesNotThrow(() -> UUID.fromString(event.eventId));
    }

    @Test
    void eventIdUniquenessAcrossLargeBatch() {
        Set<String> ids = new HashSet<>();
        for (int i = 0; i < 1000; i++) {
            SemanticReplayEvent ev = new SemanticReplayEvent(
                i, 0, 0, "TEST", "test", 0.01, null,
                EventProvenance.SYNTHETIC, "", false, null);
            assertTrue(ids.add(ev.eventId),
                "event IDs must be unique across batch (collision at index " + i + ")");
        }
    }

    @Test
    void telemetryDisabledDoesNotAffectEventIdGeneration() {
        UTDConfig.semanticTelemetryEnabled = false;
        SemanticReplayEvent event = new SemanticReplayEvent(
            100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.SYNTHETIC, "", false, null);

        assertNotNull(event.eventId);
        assertFalse(event.eventId.isEmpty());
    }

    @Test
    void eventEqualityIncludesEventId() {
        String id = UUID.randomUUID().toString();
        SemanticReplayEvent ev1 = new SemanticReplayEvent(
            id, 100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.SYNTHETIC, "", false, null);
        SemanticReplayEvent ev2 = new SemanticReplayEvent(
            id, 100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.SYNTHETIC, "", false, null);
        SemanticReplayEvent ev3 = new SemanticReplayEvent(
            UUID.randomUUID().toString(), 100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.SYNTHETIC, "", false, null);

        assertEquals(ev1, ev2, "events with same ID must be equal");
        assertNotEquals(ev1, ev3, "events with different IDs must not be equal");
    }

    @Test
    void withProvenancePreservesEventId() {
        String id = UUID.randomUUID().toString();
        SemanticReplayEvent original = new SemanticReplayEvent(
            id, 100, 5, 5, "MINING", "minecraft:stone", 0.01, null,
            EventProvenance.SYNTHETIC, "", false, null);
        SemanticReplayEvent modified = original.withProvenance(
            EventProvenance.LIVE_UTD, "confidence_high");

        assertEquals(id, modified.eventId,
            "withProvenance must preserve the original event ID");
    }
}
