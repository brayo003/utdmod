package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

public class ProvenancePipelineTest {

    private boolean originalTelemetry;

    @BeforeEach
    void setUp() {
        originalTelemetry = UTDConfig.semanticTelemetryEnabled;
        UTDConfig.semanticTelemetryEnabled = true;
        SemanticTelemetry.clear();
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalTelemetry;
        SemanticTelemetry.clear();
    }

    @Test
    void loaderPreservesCertaintyAndProvenance() throws Exception {
        Path tmp = Files.createTempFile("utd-prov", ".jsonl");
        String line = "{\"schema_version\":1,\"event\":\"semantic_perturbation\",\"tick\":3,"
            + "\"chunk_x\":0,\"chunk_z\":0,\"event_type\":\"FORESTRY_LOG_ACQUIRED\","
            + "\"source_id\":\"minerl_treechop:demo\","
            + "\"disturbance_magnitude\":0.0085,\"aspect_inputs\":{\"industrial\":0.04},"
            + "\"provenance\":\"minerl_reward_confirmed\",\"certainty\":\"reward_confirmed\","
            + "\"calibrate_coefficients\":false}";
        Files.writeString(tmp, line + "\n", StandardCharsets.UTF_8);

        List<SemanticReplayEvent> events = SemanticReplayFixtureLoader.loadPerturbationsFromPath(tmp);
        assertEquals(1, events.size());
        assertEquals(EventProvenance.MINERL_REWARD_CONFIRMED, events.get(0).provenance);
        assertEquals("reward_confirmed", events.get(0).certainty);
        assertFalse(events.get(0).calibrateCoefficients);

        OfflineFieldReplay.run(events, 5, OfflineFieldReplay.Config.singleCell(true, 1));
        boolean found = SemanticTelemetry.snapshot().stream().anyMatch(m ->
            SemanticTelemetrySchema.EVENT_PERTURBATION.equals(m.get("event"))
                && "minerl_reward_confirmed".equals(m.get("provenance"))
                && "reward_confirmed".equals(m.get("certainty")));
        assertTrue(found, "Provenance must survive into telemetry output");
        Files.deleteIfExists(tmp);
    }

    @Test
    void malformedProvenanceRejected() {
        assertThrows(IllegalArgumentException.class, () -> EventProvenance.fromId("not_a_real_tag"));
    }

    @Test
    void timingTransformPreservesCountAndMarksSynthetic() {
        List<SemanticReplayEvent> src = List.of(
            SemanticReplayEvent.impulse(0, 0.0085).withProvenance(EventProvenance.MINERL_REWARD_CONFIRMED, "reward_confirmed"),
            SemanticReplayEvent.impulse(10, 0.0085).withProvenance(EventProvenance.MINERL_REWARD_CONFIRMED, "reward_confirmed"),
            SemanticReplayEvent.impulse(20, 0.0085).withProvenance(EventProvenance.MINERL_REWARD_CONFIRMED, "reward_confirmed")
        );
        List<SemanticReplayEvent> wide = BehavioralPerturbationTransforms.scaleIntervals(src, 2.0, "wider");
        assertEquals(3, wide.size());
        assertEquals(0L, wide.get(0).tick);
        assertEquals(20L, wide.get(1).tick);
        assertEquals(40L, wide.get(2).tick);
        assertEquals(EventProvenance.SYNTHETIC, wide.get(0).provenance);
        assertNotNull(wide.get(0).empiricalSourceRef);
        assertTrue(wide.get(0).certainty.startsWith("timing_intervention"));
    }

    @Test
    void densifyChangesCountAndIsDensityIntervention() {
        List<SemanticReplayEvent> src = List.of(SemanticReplayEvent.impulse(0, 0.01));
        List<SemanticReplayEvent> dense = BehavioralPerturbationTransforms.densify(src, 3, 1, "denser");
        assertEquals(3, dense.size());
        assertTrue(dense.get(0).certainty.startsWith("density_intervention"));
    }

    @Test
    void identicalFixturesReplayIdentically() {
        List<SemanticReplayEvent> events = BehavioralPerturbationTransforms.evenDistribute(
            List.of(
                SemanticReplayEvent.impulse(0, 0.042),
                SemanticReplayEvent.impulse(8, 0.042),
                SemanticReplayEvent.impulse(16, 0.042)
            ), 0, 100, "even");
        OfflineFieldReplay.Result a = OfflineFieldReplay.run(events, 120, 40, true);
        OfflineFieldReplay.Result b = OfflineFieldReplay.run(events, 120, 40, true);
        assertEquals(a.finalState.getActivation(), b.finalState.getActivation(), 0.0);
        assertEquals(a.finalState.getFieldDepth(), b.finalState.getFieldDepth(), 0.0);
    }
}
