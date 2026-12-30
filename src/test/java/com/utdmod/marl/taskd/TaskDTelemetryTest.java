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

    private static JsonObject parse(String line) {
        return JsonParser.parseString(line).getAsJsonObject();
    }
}
