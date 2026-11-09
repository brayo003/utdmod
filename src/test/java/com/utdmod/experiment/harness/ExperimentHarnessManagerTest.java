package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeRunner;
import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeSource;
import static com.utdmod.experiment.harness.HarnessTestFixtures.metadata;
import static com.utdmod.experiment.harness.HarnessTestFixtures.shortMining;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Manager-level behaviour: unique/repeated experiment identification, registry transitions and
 * artifact emission. Uses an in-memory sink so no filesystem artifacts are written.
 */
class ExperimentHarnessManagerTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(new ChunkPos(1, 0));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  private final List<Map<String, Object>> analyses = new ArrayList<>();

  @BeforeEach
  void setUp() {
    ExperimentHarnessManager.resetForTesting();
    analyses.clear();
    ExperimentHarnessManager.setArtifactSink((record, analysis) -> analyses.add(analysis));
  }

  @AfterEach
  void tearDown() {
    ExperimentHarnessManager.setArtifactSink(null);
    ExperimentHarnessManager.resetForTesting();
  }

  private String startRun(String id) {
    HarnessMetadata md = metadata(id, HarnessProtocolType.MINING, TARGET, OBSERVATION, CONTROL);
    return ExperimentHarnessManager.start(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());
  }

  private void runToCompletion(String id) {
    startRun(id);
    for (long t = 0; t <= 80 && !ExperimentHarnessManager.active().isEmpty(); t++) {
      ExperimentHarnessManager.tick(t);
    }
  }

  @Test
  void generatesUniqueIdentifiers() {
    String a = ExperimentHarnessManager.nextId("mining");
    String b = ExperimentHarnessManager.nextId("mining");
    assertNotEquals(a, b);
    assertTrue(a.startsWith("utd-"));
    assertTrue(a.endsWith("-mining"));
  }

  @Test
  void movesCompletedExperimentOutOfActiveRegistry() {
    String id = startRun("utd-mgr-1");
    assertNotNull(ExperimentHarnessManager.get(id));
    assertEquals(1, ExperimentHarnessManager.active().size());

    for (long t = 0; t <= 80 && !ExperimentHarnessManager.active().isEmpty(); t++) {
      ExperimentHarnessManager.tick(t);
    }

    assertNull(ExperimentHarnessManager.get(id));
    assertTrue(ExperimentHarnessManager.active().isEmpty());
    assertEquals(1, ExperimentHarnessManager.completed().size());
    assertNotNull(ExperimentHarnessManager.completedById(id));
    assertEquals(1, analyses.size(), "each completed run emits one analysis record");
  }

  @Test
  void cancelRemovesRunningExperiment() {
    String id = startRun("utd-mgr-cancel");
    ExperimentHarnessManager.tick(0);
    assertTrue(ExperimentHarnessManager.cancel(id));
    ExperimentHarnessManager.tick(1);

    HarnessRecord record = ExperimentHarnessManager.completedById(id);
    assertNotNull(record);
    assertEquals(HarnessLifecycleState.CANCELLED, record.finalState);
    assertFalse(ExperimentHarnessManager.cancel("does-not-exist"));
  }

  @Test
  void repeatedRunsShareProtocolIdentityForReproducibility() {
    runToCompletion("utd-rep-1");
    runToCompletion("utd-rep-2");

    assertEquals(2, ExperimentHarnessManager.completed().size());

    Map<String, Object> second = analyses.get(1);
    @SuppressWarnings("unchecked")
    Map<String, Object> repro = (Map<String, Object>) second.get("reproducibility");
    @SuppressWarnings("unchecked")
    Map<String, Object> group = (Map<String, Object>) repro.get("mining:minecraft:stone:5");
    assertNotNull(group, "repetitions of the same protocol must be grouped");
    assertEquals(2, group.get("run_count"));

    @SuppressWarnings("unchecked")
    List<String> identifiers = (List<String>) group.get("identifiers");
    assertTrue(identifiers.contains("utd-rep-1"));
    assertTrue(identifiers.contains("utd-rep-2"));
  }
}
