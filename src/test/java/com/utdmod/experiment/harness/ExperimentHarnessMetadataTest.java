package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeRunner;
import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeSource;
import static com.utdmod.experiment.harness.HarnessTestFixtures.drive;
import static com.utdmod.experiment.harness.HarnessTestFixtures.metadata;
import static com.utdmod.experiment.harness.HarnessTestFixtures.shortMining;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Phase 1: metadata model and machine-readable persistence. */
class ExperimentHarnessMetadataTest {

  @Test
  void capturesAllRequiredIdentityFields() {
    HarnessMetadata md = metadata("utd-7-mining", HarnessProtocolType.MINING,
        new ChunkPos(2, 3), List.of(new ChunkPos(3, 3)), List.of(new ChunkPos(9, 9)));

    Map<String, Object> m = md.toMap();
    assertEquals("utd-7-mining", m.get("experiment_id"));
    assertEquals("MINING", m.get("protocol_type"));
    assertEquals("42", m.get("world_seed"));
    assertEquals("minecraft:overworld", m.get("dimension"));
    assertEquals("1.20.4", m.get("minecraft_version"));
    assertEquals("0.15.10", m.get("fabric_loader_version"));
    assertEquals("0.92.1", m.get("fabric_api_version"));
    assertEquals("1.3", m.get("utd_version"));
    assertEquals("test-provenance", m.get("provenance_id"));
    assertEquals(Boolean.TRUE, m.containsKey("target_chunks"));
    assertEquals(Boolean.TRUE, m.containsKey("observation_chunks"));
    assertEquals(Boolean.TRUE, m.containsKey("control_chunks"));
    assertEquals(Boolean.TRUE, m.containsKey("intervention_parameters"));
    assertEquals(Boolean.TRUE, m.containsKey("telemetry_refs"));
    assertEquals(Boolean.TRUE, m.containsKey("start_tick"));

    @SuppressWarnings("unchecked")
    Map<String, Object> start = (Map<String, Object>) m.get("starting_coordinates");
    assertEquals(8, start.get("x"));
    assertEquals(64, start.get("y"));
    assertEquals(8, start.get("z"));
  }

  @Test
  void metadataToMapIsDefensivelyCopied() {
    HarnessMetadata md = metadata("utd-8-mining", HarnessProtocolType.MINING,
        new ChunkPos(0, 0), List.of(), List.of());
    Map<String, Object> first = md.toMap();
    first.put("experiment_id", "tampered");
    assertEquals("utd-8-mining", md.toMap().get("experiment_id"));
    assertNotSame(first, md.toMap());
  }

  @Test
  void recordsStartAndEndTicksAndCompletionReasonAfterRun() {
    HarnessMetadata md = metadata("utd-9-mining", HarnessProtocolType.MINING,
        new ChunkPos(0, 0), List.of(new ChunkPos(1, 0)), List.of(new ChunkPos(8, 8)));
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(new ChunkPos(0, 0), 5, "minecraft:stone"),
        new FakeSource(), new FakeRunner());

    drive(harness, 0, 80);

    assertEquals(0L, md.startTick);
    assertEquals(35L, md.endTick);
    assertEquals("recovery complete", md.completionReason);

    Map<String, Object> persisted = harness.record().toMap();
    @SuppressWarnings("unchecked")
    Map<String, Object> persistedMd = (Map<String, Object>) persisted.get("metadata");
    assertEquals(35L, persistedMd.get("end_tick"));
    assertEquals("recovery complete", persistedMd.get("completion_reason"));
    assertFalse(((Map<?, ?>) persistedMd.get("initial_substrate_state")).isEmpty());
  }

  @Test
  void recordCarriesInterventionOutcomeAndProtocol() {
    HarnessMetadata md = metadata("utd-10-mining", HarnessProtocolType.MINING,
        new ChunkPos(0, 0), List.of(new ChunkPos(1, 0)), List.of(new ChunkPos(8, 8)));
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(new ChunkPos(0, 0), 5, "minecraft:stone"),
        new FakeSource(), new FakeRunner());

    drive(harness, 0, 80);

    Map<String, Object> persisted = harness.record().toMap();
    assertEquals("COMPLETED", persisted.get("final_state"));
    assertTrue(persisted.get("outcome") instanceof Map);
    @SuppressWarnings("unchecked")
    Map<String, Object> outcome = (Map<String, Object>) persisted.get("outcome");
    assertEquals("COMPLETED", outcome.get("status"));
    assertEquals(Boolean.TRUE, outcome.get("executed"));
    assertTrue(persisted.get("protocol") instanceof Map);
    assertTrue(((Number) persisted.get("observation_count")).intValue() > 0);
  }
}
