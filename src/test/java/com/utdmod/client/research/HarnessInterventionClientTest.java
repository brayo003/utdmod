package com.utdmod.client.research;

import com.utdmod.experiment.harness.HarnessInterventionState;
import com.utdmod.experiment.harness.HarnessProtocolType;
import com.utdmod.research.agent.ResearchObjectiveType;
import net.minecraft.util.math.BlockPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression tests for the client-side intervention startup path.
 *
 * <p>Reproduces the live failure mode in which the Baritone executor threw on startup and the
 * exception escaped onto Minecraft's task executor, leaving the server with no terminal report.
 * These tests use deterministic fakes for Baritone and an in-memory report sink, so no live
 * Minecraft instance is required.
 */
class HarnessInterventionClientTest {

  private static final String INTERVENTION = "utd-1-mining#7";
  private static final String EXPERIMENT = "utd-1-mining";

  private record Sent(
      String interventionId,
      String experimentId,
      HarnessInterventionState state,
      boolean baritoneAvailable,
      String detail) {}

  private final List<Sent> reports = new ArrayList<>();
  private final HarnessInterventionClient client = HarnessInterventionClient.get();

  @BeforeEach
  void setUp() {
    client.resetForTesting();
    reports.clear();
    client.setReportSinkForTesting(
        (id, exp, state, available, detail, pos) ->
            reports.add(new Sent(id, exp, state, available, detail)));
  }

  @AfterEach
  void tearDown() {
    client.resetForTesting();
  }

  private static BaritoneClientIntegration.Availability available() {
    return new BaritoneClientIntegration.Availability(
        true, BaritoneClientIntegration.Reason.AVAILABLE, "test");
  }

  private void startMining() {
    client.startIntervention(INTERVENTION, EXPERIMENT, HarnessProtocolType.MINING,
        "minecraft:stone", 64, 0, 0, 8, 8, 100L, BlockPos.ORIGIN);
  }

  // ---- §6 (1): mineBlocks throws during startup -> correlated FAILED, no uncaught exception ----

  @Test
  void startupExceptionProducesCorrelatedTerminalFailureWithoutEscaping() {
    client.setAvailabilityForTesting(available());
    client.setExecutorForTesting(new ThrowingExecutor());

    startMining(); // must not throw

    assertEquals(2, reports.size(), "an acknowledgement then a terminal failure must be reported");
    assertEquals(HarnessInterventionState.ACKNOWLEDGED, reports.get(0).state());
    Sent failed = reports.get(1);
    assertEquals(HarnessInterventionState.FAILED, failed.state());
    assertEquals(INTERVENTION, failed.interventionId(), "the failure must be correlated");
    assertEquals(EXPERIMENT, failed.experimentId());
    assertTrue(failed.detail().contains("NullPointerException"),
        "the failure detail must name the exception class");
    assertTrue(failed.detail().startsWith("executor_startup_failed"),
        "the failure detail must carry a category");
    assertFalse(failed.detail().contains("\tat "),
        "no stack trace may be serialized into routine telemetry");
    assertNull(client.activeInterventionId(), "a failed start must not remain active");
  }

  // ---- §6 (2): startup failure does not emit RUNNING ----

  @Test
  void startupFailureDoesNotEmitRunning() {
    client.setAvailabilityForTesting(available());
    client.setExecutorForTesting(new ThrowingExecutor());

    startMining();
    client.tick(null); // advancing the (cleared) state must be a no-op, not a RUNNING report

    assertTrue(reports.stream().noneMatch(r -> r.state() == HarnessInterventionState.RUNNING),
        "no RUNNING may be emitted for an intervention that failed to start");
    assertNull(client.activeInterventionId());
  }

  // ---- startup that succeeds stays active and does not fabricate RUNNING ----

  @Test
  void successfulStartupAcknowledgesAndStaysActive() {
    client.setAvailabilityForTesting(available());
    StubExecutor executor = new StubExecutor();
    client.setExecutorForTesting(executor);

    startMining();

    // Two reports: ACKNOWLEDGED first, then RUNNING after mineBlocks succeeds
    assertEquals(2, reports.size(), "ACKNOWLEDGED then RUNNING must both be reported");
    assertEquals(HarnessInterventionState.ACKNOWLEDGED, reports.get(0).state(),
        "first report must be ACKNOWLEDGED");
    assertEquals(HarnessInterventionState.RUNNING, reports.get(1).state(),
        "second report must be RUNNING");
    assertEquals(INTERVENTION, reports.get(0).interventionId(),
        "the ACKNOWLEDGED report must carry the intervention id");
    assertEquals(1, executor.mineRequests);
    assertEquals(INTERVENTION, client.activeInterventionId(),
        "a successful start remains active for the tick loop to report RUNNING");
  }

  @Test
  void unavailableOperatorIsNeverAcceptedOrRun() {
    client.setAvailabilityForTesting(new BaritoneClientIntegration.Availability(
        false, BaritoneClientIntegration.Reason.MOD_ABSENT, "baritone mod not loaded"));
    StubExecutor executor = new StubExecutor();
    client.setExecutorForTesting(executor);

    startMining();

    assertTrue(reports.stream().noneMatch(
            r -> r.state() == HarnessInterventionState.ACKNOWLEDGED
                || r.state() == HarnessInterventionState.RUNNING),
        "an unavailable operator must never be acknowledged or reported as running");
    assertEquals(0, executor.mineRequests, "no task may be requested from an unavailable operator");
    assertNull(client.activeInterventionId());
  }

  @Test
  void startupFailureDetailIsBoundedAndCategoryTagged() {
    String detail = HarnessInterventionClient.startupFailureDetail(
        new IllegalStateException("x".repeat(1000)));
    assertTrue(detail.startsWith("executor_startup_failed: IllegalStateException"));
    assertTrue(detail.length() < 250, "the detail must be bounded");
  }

  // ---- fakes ---------------------------------------------------------------------

  /** Stand-in for the Baritone executor whose {@code mineBlocks} blocks-count is observable. */
  private static final class StubExecutor implements ClientResearchExecutor {
    int mineRequests;

    @Override public boolean isAvailable() { return true; }

    @Override public void applyObjective(
        ResearchObjectiveType type, BlockPos target, int centerX, int centerZ, String[] blockNames) {}

    @Override public void mineBlocks(String blockId, int count) { mineRequests++; }

    @Override public void tick() {}

    @Override public boolean isAtTarget(double tolerance) { return false; }

    @Override public boolean isIdle() { return true; }

    @Override public boolean isMining() { return false; }

    @Override public boolean isExploring() { return false; }

    @Override public boolean isBuilding() { return false; }

    @Override public boolean isBuildComplete() { return false; }

    @Override public String currentTask() { return "stub"; }
  }

  /** Reproduces the Baritone {@code BlockOptionalMeta} NPE observed during a resource reload. */
  private static final class ThrowingExecutor implements ClientResearchExecutor {
    @Override public boolean isAvailable() { return true; }

    @Override public void applyObjective(
        ResearchObjectiveType type, BlockPos target, int centerX, int centerZ, String[] blockNames) {}

    @Override public void mineBlocks(String blockId, int count) {
      throw new NullPointerException("Cannot invoke BlockOptionalMeta.<init> because state is null");
    }

    @Override public void tick() {}

    @Override public boolean isAtTarget(double tolerance) { return false; }

    @Override public boolean isIdle() { return true; }

    @Override public boolean isMining() { return false; }

    @Override public boolean isExploring() { return false; }

    @Override public boolean isBuilding() { return false; }

    @Override public boolean isBuildComplete() { return false; }

    @Override public String currentTask() { return "throwing"; }
  }
}
