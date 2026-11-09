package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;

import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeRunner;
import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeSource;
import static com.utdmod.experiment.harness.HarnessTestFixtures.drive;
import static com.utdmod.experiment.harness.HarnessTestFixtures.metadata;
import static com.utdmod.experiment.harness.HarnessTestFixtures.shortMining;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Phase 4: control-region isolation — control regions must not overlap intervention regions. */
class ExperimentHarnessControlsTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(
      new ChunkPos(1, 0), new ChunkPos(-1, 0), new ChunkPos(0, 1), new ChunkPos(0, -1));

  @Test
  void disjointControlIsIsolated() {
    HarnessControls.Validation v = HarnessControls.validate(
        List.of(TARGET), OBSERVATION, List.of(new ChunkPos(8, 8)));
    assertTrue(v.isolated());
    assertTrue(v.warnings().isEmpty());
  }

  @Test
  void controlOverlappingTargetIsFlagged() {
    HarnessControls.Validation v = HarnessControls.validate(
        List.of(TARGET), OBSERVATION, List.of(TARGET));
    assertFalse(v.isolated());
    assertTrue(v.warnings().stream().anyMatch(w -> w.contains("overlaps an intervention target")));
  }

  @Test
  void controlOverlappingObservationIsFlagged() {
    HarnessControls.Validation v = HarnessControls.validate(
        List.of(TARGET), OBSERVATION, List.of(new ChunkPos(1, 0)));
    assertFalse(v.isolated());
    assertTrue(v.warnings().stream().anyMatch(w -> w.contains("overlaps an observation chunk")));
  }

  @Test
  void observationOverlappingTargetIsFlagged() {
    HarnessControls.Validation v = HarnessControls.validate(
        List.of(TARGET), List.of(TARGET), List.of(new ChunkPos(8, 8)));
    assertFalse(v.isolated());
    assertTrue(v.warnings().stream()
        .anyMatch(w -> w.contains("observation chunk") && w.contains("intervention target")));
  }

  @Test
  void chunkKeysAreCanonical() {
    assertEquals("12,-4", HarnessControls.key(new ChunkPos(12, -4)));
    assertEquals(List.of("0,0", "1,2"), HarnessControls.keys(List.of(
        new ChunkPos(0, 0), new ChunkPos(1, 2))));
  }

  @Test
  void harnessFlagsContaminatedControlRegion() {
    HarnessMetadata md = metadata("utd-control-bad", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, List.of(TARGET));
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());

    drive(harness, 0, 80);

    assertTrue(harness.record().missingDataWarnings.stream()
            .anyMatch(w -> w.startsWith("control-isolation:")),
        "a contaminated control region must be reported, not silently accepted");
  }
}
