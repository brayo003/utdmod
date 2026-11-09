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
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Phase 4: missing-data detection — absent telemetry is recorded, never coerced to zero. */
class ExperimentHarnessMissingDataTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(new ChunkPos(1, 0));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  @Test
  void failsWhenNoValidBaselineTelemetryIsAvailable() {
    FakeSource source = new FakeSource();
    source.allMissing = true;
    HarnessMetadata md = metadata("utd-missing-1", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), source, new FakeRunner());

    drive(harness, 0, 80);

    assertEquals(HarnessLifecycleState.FAILED, harness.state());
    assertEquals("no valid baseline telemetry", md.completionReason);
  }

  @Test
  void recordsMissingObservationsAsInvalidWithReason() {
    FakeSource source = new FakeSource();
    source.allMissing = true;
    HarnessMetadata md = metadata("utd-missing-2", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), source, new FakeRunner());

    drive(harness, 0, 80);

    assertFalse(harness.record().observations.isEmpty());
    for (HarnessObservation o : harness.record().observations) {
      assertFalse(o.valid, "missing telemetry must be flagged invalid");
      assertNotNull(o.invalidReason);
      Map<String, Object> map = o.toMap();
      assertEquals(Boolean.FALSE, map.get("valid"));
      assertTrue(map.containsKey("invalid_reason"));
      assertFalse(map.containsKey("activation"), "invalid observations must not fabricate values");
    }
  }

  @Test
  void surfacesMissingDataInWarningsAndAnalysis() {
    FakeSource source = new FakeSource();
    source.allMissing = true;
    HarnessMetadata md = metadata("utd-missing-3", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), source, new FakeRunner());

    drive(harness, 0, 80);

    assertFalse(harness.record().missingDataWarnings.isEmpty());
    assertTrue(harness.record().missingDataWarnings.stream()
        .anyMatch(w -> w.startsWith("BASELINE: no valid telemetry")));

    Map<String, Object> analysis = HarnessAnalysis.analyze(harness.record(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> missing = (Map<String, Object>) analysis.get("missing_observations");
    assertEquals(Boolean.TRUE, missing.get("has_missing_data"));
    @SuppressWarnings("unchecked")
    Map<String, Object> invalidByPhase = (Map<String, Object>) missing.get("invalid_by_phase");
    assertTrue(invalidByPhase.containsKey("BASELINE"));
  }
}
