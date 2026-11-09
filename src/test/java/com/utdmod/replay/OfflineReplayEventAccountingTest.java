package com.utdmod.replay;

import org.junit.jupiter.api.Test;

import java.io.ByteArrayInputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Forensic H4: malformed / out-of-range fixture ticks must not stall replay or silently
 * omit events without accounting.
 */
public class OfflineReplayEventAccountingTest {

    @Test
    void negativeTickIsRejectedAndDoesNotBlockLaterEvents() {
        List<SemanticReplayEvent> events = List.of(
            SemanticReplayEvent.impulse(-3, 0.05),
            SemanticReplayEvent.impulse(2, 0.04)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 10, 5, false);
        assertEquals(2, r.inputEventCount);
        assertEquals(1, r.processedEventCount);
        assertEquals(1, r.rejectedEventCount);
        assertEquals(0, r.excludedBeyondHorizonCount);
        assertTrue(r.allEventsAccountedFor());
        assertEquals(1, r.appliedEvents.size());
        assertEquals(2L, r.appliedEvents.get(0).tick);
        assertTrue(r.finalState.getActivation() > 0.0, "valid event must still drive the field");
        assertTrue(r.rejectionReasons.stream().anyMatch(s -> s.startsWith("negative_tick")));
    }

    @Test
    void duplicateTicksAllProcessedDeterministically() {
        List<SemanticReplayEvent> events = List.of(
            new SemanticReplayEvent(5, 0, 0, "B", "b", 0.01, null),
            new SemanticReplayEvent(5, 0, 0, "A", "a", 0.02, null),
            new SemanticReplayEvent(5, 0, 0, "A", "a2", 0.03, null)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 10, 5, false);
        assertEquals(3, r.processedEventCount);
        assertEquals(0, r.rejectedEventCount);
        assertEquals("A", r.appliedEvents.get(0).eventType);
        assertEquals("a", r.appliedEvents.get(0).sourceId);
        assertEquals("A", r.appliedEvents.get(1).eventType);
        assertEquals("a2", r.appliedEvents.get(1).sourceId);
        assertEquals("B", r.appliedEvents.get(2).eventType);
    }

    @Test
    void outOfOrderInputIsSorted() {
        List<SemanticReplayEvent> events = List.of(
            SemanticReplayEvent.impulse(8, 0.01),
            SemanticReplayEvent.impulse(1, 0.02)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 10, 5, false);
        assertEquals(1L, r.appliedEvents.get(0).tick);
        assertEquals(8L, r.appliedEvents.get(1).tick);
        assertTrue(r.allEventsAccountedFor());
    }

    @Test
    void beyondHorizonIsExcludedNotSilentlyDropped() {
        List<SemanticReplayEvent> events = List.of(
            SemanticReplayEvent.impulse(1, 0.02),
            SemanticReplayEvent.impulse(50, 0.02)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 10, 5, false);
        assertEquals(1, r.processedEventCount);
        assertEquals(1, r.excludedBeyondHorizonCount);
        assertEquals(0, r.rejectedEventCount);
        assertTrue(r.allEventsAccountedFor());
    }

    @Test
    void nonFiniteMagnitudeIsRejected() {
        List<SemanticReplayEvent> events = List.of(
            new SemanticReplayEvent(1, 0, 0, "IMPULSE", "bad", Double.NaN, null),
            SemanticReplayEvent.impulse(2, 0.03)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 10, 5, false);
        assertEquals(1, r.rejectedEventCount);
        assertEquals(1, r.processedEventCount);
        assertTrue(r.allEventsAccountedFor());
        assertTrue(r.finalState.getActivation() > 0.0);
    }

    @Test
    void outOfGridSpatialEventIsRejectedWithAccounting() {
        List<SemanticReplayEvent> events = List.of(
            new SemanticReplayEvent(1, 0, 0, "IMPULSE", "in", 0.05, null),
            new SemanticReplayEvent(1, 99, 99, "IMPULSE", "out", 0.05, null)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(
            events, 10, OfflineFieldReplay.Config.spatialMoore(false, 5, 1));
        assertEquals(2, r.inputEventCount);
        assertEquals(1, r.processedEventCount);
        assertEquals(1, r.rejectedEventCount);
        assertTrue(r.allEventsAccountedFor());
        assertTrue(r.rejectionReasons.stream().anyMatch(s -> s.startsWith("out_of_grid")));
    }

    @Test
    void malformedJsonFailsWithoutDroppingSiblingValidLinesUnnoticed() throws Exception {
        String jsonl = ""
            + "{\"event\":\"semantic_perturbation\",\"tick\":1,\"disturbance_magnitude\":0.02,\"event_type\":\"A\",\"source_id\":\"ok\"}\n"
            + "{\"event\":\"semantic_perturbation\",\"disturbance_magnitude\":0.02}\n";
        ByteArrayInputStream in = new ByteArrayInputStream(jsonl.getBytes(StandardCharsets.UTF_8));
        Exception ex = assertThrows(Exception.class, () -> SemanticReplayFixtureLoader.loadPerturbations(in));
        assertTrue(ex.getMessage().contains("Malformed") || ex.getCause() != null);
    }

    @Test
    void negativeTickInFixtureStillLoadsButReplayRejects() throws Exception {
        String jsonl = "{\"event\":\"semantic_perturbation\",\"tick\":-1,\"chunk_x\":0,\"chunk_z\":0,"
            + "\"event_type\":\"X\",\"source_id\":\"n\",\"disturbance_magnitude\":0.1}\n"
            + "{\"event\":\"semantic_perturbation\",\"tick\":3,\"chunk_x\":0,\"chunk_z\":0,"
            + "\"event_type\":\"Y\",\"source_id\":\"ok\",\"disturbance_magnitude\":0.05}\n";
        List<SemanticReplayEvent> loaded = SemanticReplayFixtureLoader.loadPerturbations(
            new ByteArrayInputStream(jsonl.getBytes(StandardCharsets.UTF_8)));
        assertEquals(2, loaded.size());
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(loaded, 10, 5, false);
        assertEquals(1, r.rejectedEventCount);
        assertEquals(1, r.processedEventCount);
        assertEquals("Y", r.appliedEvents.get(0).eventType);
    }

    @Test
    void validFixtureAccountingIsComplete() {
        List<SemanticReplayEvent> events = new ArrayList<>(ScenarioCatalog.combatHotspot());
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 220, 55, true);
        assertTrue(r.allEventsAccountedFor());
        assertEquals(events.size(), r.processedEventCount);
        assertEquals(0, r.rejectedEventCount);
        assertEquals(0, r.excludedBeyondHorizonCount);
    }

    @Test
    void longFixtureBeyondHorizonStillFullyAccounted() {
        List<SemanticReplayEvent> events = new ArrayList<>(ScenarioCatalog.stoneMining());
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 400, 100, true);
        assertTrue(r.allEventsAccountedFor());
        assertTrue(r.excludedBeyondHorizonCount > 0);
        assertEquals(events.size(), r.processedEventCount + r.excludedBeyondHorizonCount);
    }
}
