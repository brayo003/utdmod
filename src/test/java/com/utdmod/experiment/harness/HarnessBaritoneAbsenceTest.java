package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeSource;
import static com.utdmod.experiment.harness.HarnessTestFixtures.drive;
import static com.utdmod.experiment.harness.HarnessTestFixtures.metadata;
import static com.utdmod.experiment.harness.HarnessTestFixtures.shortMining;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Phase 4 graceful degradation: when no operator (Baritone / connected agent) is available the
 * harness must still run and record the intervention as requested-but-not-executed, never crash and
 * never fabricate completed actions.
 */
class HarnessBaritoneAbsenceTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(new ChunkPos(1, 0));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  @Test
  void noOpRunnerReportsUnavailableAndNotExecuted() {
    NoOpHarnessInterventionRunner runner = NoOpHarnessInterventionRunner.INSTANCE;
    assertFalse(runner.isAvailable());
    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, runner.poll(0).status);
    assertFalse(runner.poll(0).executed);
  }

  @Test
  void operatorFactoryReturnsNullWithoutWorld() {
    assertNull(HarnessOperatorFactory.controllerFor(null));
  }

  @Test
  void nullRunnerFallsBackToGracefulNoOp() {
    HarnessMetadata md = metadata("utd-nobaritone-1", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(), null);

    drive(harness, 0, 80);

    assertEquals(HarnessLifecycleState.COMPLETED, harness.state(),
        "the harness must degrade gracefully, not fail, when no operator is present");
    HarnessInterventionOutcome outcome = harness.record().outcome;
    assertNotNull(outcome);
    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, outcome.status);
    assertFalse(outcome.executed);
    assertEquals(0, outcome.blocksMined, "no execution means no completed actions");
  }

  @Test
  void requestedActionsAreRecordedSeparatelyFromCompletedActions() {
    HarnessMetadata md = metadata("utd-nobaritone-2", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(),
        NoOpHarnessInterventionRunner.INSTANCE);

    drive(harness, 0, 80);

    @SuppressWarnings("unchecked")
    Map<String, Object> intervention = (Map<String, Object>) harness.record().protocol.get("intervention");
    assertNotNull(intervention, "the requested intervention must still be recorded");
    @SuppressWarnings("unchecked")
    Map<String, Object> params = (Map<String, Object>) intervention.get("parameters");
    assertEquals("minecraft:stone", params.get("block_id"));
    assertEquals(5, params.get("target_block_count"));

    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, harness.record().outcome.status);
    assertTrue(harness.record().outcome.executed == false);
  }

  @Test
  void analysisReportsNotExecutedIntervention() {
    HarnessMetadata md = metadata("utd-nobaritone-3", HarnessProtocolType.MINING, TARGET,
        OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 5, "minecraft:stone"), new FakeSource(),
        NoOpHarnessInterventionRunner.INSTANCE);

    drive(harness, 0, 80);

    @SuppressWarnings("unchecked")
    Map<String, Object> completion =
        (Map<String, Object>) HarnessAnalysis.analyze(harness.record(), List.of())
            .get("intervention_completion");
    assertEquals("NOT_EXECUTED", completion.get("status"));
    assertEquals(Boolean.FALSE, completion.get("executed"));
  }
}
