package com.utdmod.marl.taskd;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class TaskDTelemetryTest {
    @TempDir Path tempDir;

    @Test
    void sequenceContinuesAfterTelemetryObjectRestart() throws IOException {
        Path file = tempDir.resolve("events.jsonl");
        new TaskDTelemetry(file).recordEvent("trial_initialized", null);
        new TaskDTelemetry(file).recordEvent("outcome", null);

        List<String> lines = Files.readAllLines(file);
        assertEquals(2, lines.size());
        assertEquals(1L, parse(lines.get(0)).get("event_sequence").getAsLong());
        assertEquals(2L, parse(lines.get(1)).get("event_sequence").getAsLong());
    }

    @Test
    void incompleteTrailingRecordIsRemovedBeforeNextAppend() throws IOException {
        Path file = tempDir.resolve("events.jsonl");
        Files.writeString(file, "{\"event_sequence\":7,\"event\":\"prior\"}\n"
            + "{\"event_sequence\":8");

        new TaskDTelemetry(file).recordEvent("outcome", null);

        List<String> lines = Files.readAllLines(file);
        assertEquals(2, lines.size());
        assertEquals(7L, parse(lines.get(0)).get("event_sequence").getAsLong());
        assertEquals(8L, parse(lines.get(1)).get("event_sequence").getAsLong());
    }

    @Test
    void failedWriteKeepsRecordPendingAndInspectable() throws IOException {
        Path directory = tempDir.resolve("is-a-directory");
        Files.createDirectory(directory);
        TaskDTelemetry telemetry = new TaskDTelemetry(directory);

        assertThrows(IllegalStateException.class, () -> telemetry.recordEvent("outcome", null));
        assertEquals(1, telemetry.events().size());
        assertEquals(1, telemetry.failedRecords().size());
        assertTrue(telemetry.failedRecords().get(0).containsKey("persistence_error"));
    }

    @Test
    void restartRecoveryMarksUnfinishedTrialAbortedAndPreventsReuse() {
        Path file = tempDir.resolve("recovery.jsonl");
        TaskDTelemetry firstProcess = new TaskDTelemetry(file);
        firstProcess.recordEvent("trial_initialized", java.util.Map.of(
            "trial_id", "trial-crash", "experiment_id", "experiment"));
        firstProcess.recordEvent("contribution", java.util.Map.of("trial_id", "trial-crash"));

        TaskDTelemetry restarted = new TaskDTelemetry(file);
        assertTrue(restarted.hasTrialInitialization("trial-crash"));
        assertEquals(List.of("trial-crash"), restarted.markUnfinishedTrialsInterrupted(
            "server_restart_detected_abort_not_resume"));
        assertTrue(restarted.markUnfinishedTrialsInterrupted("second_start").isEmpty());
        assertTrue(restarted.hasTrialInitialization("trial-crash"));
        List<String> lines;
        try {
            lines = Files.readAllLines(file);
        } catch (IOException error) {
            throw new AssertionError(error);
        }
        JsonObject last = parse(lines.get(lines.size() - 1));
        assertEquals("trial_interrupted", last.get("event").getAsString());
        assertEquals("abort_not_resume", last.get("recovery_policy").getAsString());
    }

    @Test
    void completedTrialIsNotRecoveredAsInterrupted() {
        Path file = tempDir.resolve("completed.jsonl");
        TaskDTelemetry telemetry = new TaskDTelemetry(file);
        telemetry.recordEvent("trial_initialized", java.util.Map.of("trial_id", "trial-done"));
        telemetry.recordOutcome(java.util.Map.of("trial_id", "trial-done", "joint_success", false));

        TaskDTelemetry restarted = new TaskDTelemetry(file);
        assertTrue(restarted.markUnfinishedTrialsInterrupted("server_restart").isEmpty());
    }

    @Test
    void onlyDurableOutcomeMakesTrialEligibleForRetirement() {
        Path file = tempDir.resolve("retirement.jsonl");
        TaskDTelemetry telemetry = new TaskDTelemetry(file);
        telemetry.recordEvent("trial_initialized", java.util.Map.of("trial_id", "trial-open"));
        telemetry.recordEvent("trial_initialized", java.util.Map.of("trial_id", "trial-done"));
        telemetry.recordOutcome(java.util.Map.of("trial_id", "trial-done", "joint_success", false));

        assertFalse(telemetry.hasTrialOutcome("trial-open"));
        assertTrue(telemetry.hasTrialOutcome("trial-done"));
    }

    private static JsonObject parse(String line) {
        return JsonParser.parseString(line).getAsJsonObject();
    }
}
