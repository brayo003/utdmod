package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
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

/**
 * Phase 1 lifecycle: INITIALIZING → BASELINE → INTERVENTION → OBSERVATION → RECOVERY → COMPLETED,
 * together with baseline capture, intervention start/completion and recovery capture.
 */
class ExperimentHarnessLifecycleTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(
      new ChunkPos(1, 0), new ChunkPos(-1, 0), new ChunkPos(0, 1), new ChunkPos(0, -1));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  @Test
  void runsFullLifecycleInOrder() {
    HarnessMetadata md = metadata("utd-1-mining", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    FakeSource source = new FakeSource();
    FakeRunner runner = new FakeRunner();
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), source, runner);

    drive(harness, 0, 80);

    assertEquals(HarnessLifecycleState.COMPLETED, harness.state());
    assertTrue(harness.isTerminal());

    List<String> reached = new ArrayList<>();
    for (Map<String, Object> t : harness.record().transitions) {
      reached.add((String) t.get("to"));
    }
    assertEquals(
        List.of("INITIALIZING", "BASELINE", "INTERVENTION", "OBSERVATION", "RECOVERY", "COMPLETED"),
        reached,
        "lifecycle phases must be reached in order");
  }

  @Test
  void capturesBaselineSubstrateStateBeforeIntervention() {
    HarnessMetadata md = metadata("utd-2-mining", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());

    drive(harness, 0, 80);

    assertFalse(md.initialSubstrateState.isEmpty(), "baseline substrate state must be captured");
    assertTrue(md.initialSubstrateState.containsKey(HarnessControls.key(TARGET)));
    Map<String, Double> targetBaseline = md.initialSubstrateState.get(HarnessControls.key(TARGET));
    assertEquals(0.10, targetBaseline.get("activation"), 1e-9,
        "baseline activation comes from the BASELINE phase, not the intervention");
  }

  @Test
  void startsAndCompletesIntervention() {
    HarnessMetadata md = metadata("utd-3-mining", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    FakeRunner runner = new FakeRunner();
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), runner);

    drive(harness, 0, 80);

    assertEquals(1, runner.startCalls, "intervention must be started exactly once");
    assertEquals(1, runner.specs.size());
    assertEquals(HarnessProtocolType.MINING, runner.specs.get(0).type);

    HarnessInterventionOutcome outcome = harness.record().outcome;
    assertNotNull(outcome);
    assertEquals(HarnessInterventionOutcome.Status.COMPLETED, outcome.status);
    assertTrue(outcome.executed);
    assertEquals(7, outcome.blocksMined, "completed actions come from the runner, not the request");
  }

  @Test
  void capturesAllFourObservationPhases() {
    HarnessMetadata md = metadata("utd-4-mining", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());

    drive(harness, 0, 80);

    List<String> phases = harness.phaseNames();
    assertTrue(phases.contains("BASELINE"));
    assertTrue(phases.contains("INTERVENTION"));
    assertTrue(phases.contains("OBSERVATION"), "post-intervention observation must be captured");
    assertTrue(phases.contains("RECOVERY"), "recovery observation must be captured");
  }

  @Test
  void observesOnIntegrationCadenceNotEveryServerTick() {
    HarnessMetadata md = metadata("utd-5-mining", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());

    drive(harness, 0, 80);

    assertFalse(harness.record().observations.isEmpty());
    for (HarnessObservation o : harness.record().observations) {
      assertEquals(0, o.tick % HarnessProtocol.INTEGRATION_CADENCE_TICKS,
          "observations must align to the substrate integration cadence");
      assertEquals(o.tick / HarnessProtocol.INTEGRATION_CADENCE_TICKS, o.integrationStep,
          "integration step must be derived from game ticks, not conflated with server ticks");
    }
  }

  @Test
  void completesWithCleanControlIsolation() {
    HarnessMetadata md = metadata("utd-6-mining", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), new FakeRunner());

    drive(harness, 0, 80);

    assertEquals(HarnessLifecycleState.COMPLETED, harness.state());
    assertTrue(harness.record().missingDataWarnings.isEmpty(),
        "a clean run must not report missing data: " + harness.record().missingDataWarnings);
    assertEquals(35L, md.endTick);
    assertEquals("recovery complete", md.completionReason);
  }
}
