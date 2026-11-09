package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.List;

import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeRunner;
import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeSource;
import static com.utdmod.experiment.harness.HarnessTestFixtures.drive;
import static com.utdmod.experiment.harness.HarnessTestFixtures.driveUntil;
import static com.utdmod.experiment.harness.HarnessTestFixtures.metadata;
import static com.utdmod.experiment.harness.HarnessTestFixtures.shortMining;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Phase 4: failed-task handling and experiment cancellation. */
class ExperimentHarnessFailureTest {

  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(new ChunkPos(1, 0));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  private ExperimentHarness harness(HarnessObservationSource source, HarnessInterventionRunner runner,
      String id) {
    HarnessMetadata md = metadata(id, HarnessProtocolType.MINING, TARGET, OBSERVATION, CONTROL);
    return new ExperimentHarness(md, shortMining(TARGET, 5, "minecraft:stone"), source, runner);
  }

  @Test
  void failsWhenObservationSourceUnavailable() {
    FakeSource source = new FakeSource();
    source.ready = false;
    ExperimentHarness harness = harness(source, new FakeRunner(), "utd-fail-src");

    drive(harness, 0, 80);

    assertEquals(HarnessLifecycleState.FAILED, harness.state());
    assertTrue(harness.metadata().completionReason.contains("observation source unavailable"));
  }

  @Test
  void failsWhenInterventionReportsFailure() {
    FakeRunner runner = new FakeRunner();
    runner.terminalOutcome = new HarnessInterventionOutcome(
        HarnessInterventionOutcome.Status.FAILED, true, false, 0, 0, 0,
        0, 0, "operator reported failure", List.of());
    ExperimentHarness harness = harness(new FakeSource(), runner, "utd-fail-op");

    drive(harness, 0, 80);

    assertEquals(HarnessLifecycleState.FAILED, harness.state());
    assertNotNull(harness.record().outcome);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, harness.record().outcome.status);
    assertTrue(harness.metadata().completionReason.contains("intervention failed"));
  }

  @Test
  void failsWhenInterventionNeverStarts() {
    FakeRunner runner = new FakeRunner();
    runner.completeAfterTicks = -1; // never completes
    ExperimentHarness harness = harness(new FakeSource(), runner, "utd-fail-timeout");

    drive(harness, 0, 120);

    assertEquals(HarnessLifecycleState.FAILED, harness.state());
    assertTrue(runner.cancelled, "a timed-out intervention must be cancelled");
    assertNotNull(harness.record().outcome);
    assertTrue(harness.record().outcome.failureReason.contains("exceeded"));
  }

  @Test
  void cancelsFromBaselinePhase() {
    FakeRunner runner = new FakeRunner();
    ExperimentHarness harness = harness(new FakeSource(), runner, "utd-cancel-base");

    harness.tick(0); // INITIALIZING → BASELINE
    assertEquals(HarnessLifecycleState.BASELINE, harness.state());
    harness.requestCancel();
    harness.tick(1);

    assertEquals(HarnessLifecycleState.CANCELLED, harness.state());
    assertFalse(runner.cancelled, "no intervention was running, so the runner was not cancelled");
    assertEquals(1L, harness.metadata().endTick);
  }

  @Test
  void cancelsRunningInterventionAndAbortsRunner() {
    FakeRunner runner = new FakeRunner();
    runner.completeAfterTicks = -1;
    ExperimentHarness harness = harness(new FakeSource(), runner, "utd-cancel-intervention");

    driveUntil(harness, HarnessLifecycleState.INTERVENTION, 0, 60);
    assertEquals(HarnessLifecycleState.INTERVENTION, harness.state());

    harness.requestCancel();
    harness.tick(40);

    assertEquals(HarnessLifecycleState.CANCELLED, harness.state());
    assertTrue(runner.cancelled, "a running intervention must be cancelled");
  }
}
