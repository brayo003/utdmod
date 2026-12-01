package com.utdmod.experiment;
import org.junit.jupiter.api.Test;
import java.nio.file.*;
import java.util.*;
import static org.junit.jupiter.api.Assertions.*;
class CausalMutationTelemetryTest {
    @Test void eventsArePersistedAsJsonl() throws Exception {
        CausalMutationTelemetry t = CausalMutationTelemetry.getInstance();
        t.close(true); String s = t.beginSession("UTD_TEST_001"); assertNotNull(s);
        t.emit("causal_mutation","ecology","X","Y",Map.of("tick",1L)); t.close(true);
        Path f=Paths.get("utd_logs/causal_mutations",s,"mutations.jsonl");
        assertTrue(Files.exists(f)); assertTrue(Files.readString(f).contains("causal_mutation"));
    }
    @Test void interruptedSessionDetected() throws Exception {
        CausalMutationTelemetry t = CausalMutationTelemetry.getInstance();
        t.close(true); String s = t.beginSession("UTD_TEST_002"); t.close(false);
        assertTrue(Files.readString(Paths.get("utd_logs/causal_mutations",s,"session.json")).contains("\"interrupted\":true"));
    }
}
