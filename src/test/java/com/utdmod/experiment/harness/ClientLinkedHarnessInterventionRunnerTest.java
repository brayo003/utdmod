package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * End-to-end tests of the server half of the harness intervention bridge: request dispatch,
 * correlation, lifecycle tracking, timeouts, cancellation, disconnect handling and authoritative
 * measurement. The client is simulated by posting reports into {@link HarnessInterventionRegistry},
 * exactly as the packet receiver does.
 */
class ClientLinkedHarnessInterventionRunnerTest {

  private static final String EXPERIMENT = "utd-test";

  /** Records dispatched requests instead of talking to a real player. */
  static final class FakeTransport implements ClientLinkedHarnessInterventionRunner.Transport {
    final UUID target = UUID.randomUUID();
    boolean connected = true;
    final List<String> started = new ArrayList<>();
    final List<String> cancelled = new ArrayList<>();
    String lastPayload = "";

    @Override
    public UUID targetId() {
      return target;
    }

    @Override
    public boolean isConnected() {
      return connected;
    }

    @Override
    public void sendStart(
        String experimentId,
        String interventionId,
        HarnessProtocolType type,
        HarnessInterventionSpec spec,
        int centerX,
        int centerZ) {
      started.add(interventionId);
      lastPayload = experimentId + "|" + interventionId + "|" + type + "|"
          + spec.parameters.get("block_id") + "|" + spec.parameters.get("target_block_count");
    }

    @Override
    public void sendCancel(String experimentId, String interventionId) {
      cancelled.add(interventionId);
    }
  }

  @BeforeEach
  void reset() {
    HarnessInterventionRegistry.resetForTesting();
    InterventionBlockLedger.resetForTesting();
  }

  private static HarnessInterventionSpec mining(int count) {
    return new MiningProtocol(new ChunkPos(0, 0), count, "minecraft:stone").spec();
  }

  private static void report(
      FakeTransport transport, String interventionId, HarnessInterventionState state) {
    HarnessInterventionRegistry.onReport(
        transport.target, 0L, interventionId, EXPERIMENT, state, true, "test");
  }

  // ---- Protocol correctness ------------------------------------------------------

  @Test
  void startDispatchesCorrelatedRequestWithBlockAndQuantity() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);

    runner.start(mining(64), 100);

    assertEquals(1, transport.started.size(), "one request must be dispatched");
    String interventionId = transport.started.get(0);
    assertTrue(interventionId.startsWith(EXPERIMENT + "#"),
        "intervention id must correlate to the experiment");
    assertEquals(EXPERIMENT + "|" + interventionId + "|MINING|minecraft:stone|64",
        transport.lastPayload, "block id and requested quantity must propagate");
    assertEquals(HarnessInterventionState.PENDING,
        HarnessInterventionRegistry.get(interventionId).state);
  }

  @Test
  void acknowledgementAndRunningAreTrackedWithoutTerminating() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);

    report(transport, id, HarnessInterventionState.ACKNOWLEDGED);
    assertNull(runner.poll(1), "acknowledged is not terminal");
    report(transport, id, HarnessInterventionState.RUNNING);
    assertNull(runner.poll(2), "running is not terminal");
  }

  // ---- Execution outcomes --------------------------------------------------------

  @Test
  void unavailableClientIsNotExecutedAndNeverSuccess() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);

    HarnessInterventionRegistry.onReport(
        transport.target, 0L, id, EXPERIMENT, HarnessInterventionState.UNAVAILABLE, false,
        "API_INCOMPATIBLE");

    HarnessInterventionOutcome outcome = runner.poll(1);
    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, outcome.status);
    assertFalse(outcome.executed);
    assertEquals(0, outcome.blocksMined);
    assertTrue(outcome.failureReason.contains("API_INCOMPATIBLE"));
  }

  @Test
  void rejectedRequestIsRecordedAsFailed() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);

    HarnessInterventionRegistry.onReport(
        transport.target, 0L, id, EXPERIMENT, HarnessInterventionState.REJECTED, true, "client busy");

    HarnessInterventionOutcome outcome = runner.poll(1);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertFalse(outcome.executed);
    assertTrue(outcome.failureReason.contains("rejected"));
  }

  @Test
  void completedMiningRecordsServerObservedRemovalsNotRequestedQuantity() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING);

    // Only two qualifying removals actually changed the world (requested was 64).
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 2, 60, 1);
    // A non-matching block must not be counted.
    InterventionBlockLedger.record(transport.target, "minecraft:dirt", 3, 60, 1);
    report(transport, id, HarnessInterventionState.COMPLETED);

    HarnessInterventionOutcome outcome = runner.poll(200);
    // A2-remediation: 2 removals < 64 requested → FAILED, not COMPLETED.
    // Partial completion must not be classified as success.
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status,
        "2 observed removals out of 64 requested must not be classified as COMPLETED");
    assertTrue(outcome.executed);
    assertTrue(outcome.countsAvailable, "server-observed counts are available even on partial completion");
    assertEquals(2, outcome.blocksMined, "partial count must be preserved for evidence");
    assertEquals(2, outcome.affectedCoordinates.size());
    Map<String, Object> verification = outcome.verification;
    assertEquals(2, verification.get("blocks_removed"));
    assertEquals(64, verification.get("requested_block_count"));
    // verified=false: observed count did not meet requested count
    assertEquals(Boolean.FALSE, verification.get("verified"));
    assertEquals(id, outcome.interventionId);
  }

  @Test
  void completedTaskWithNoObservedRemovalsIsNotReportedAsSuccess() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING);
    report(transport, id, HarnessInterventionState.COMPLETED);

    HarnessInterventionOutcome outcome = runner.poll(200);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status,
        "a stopping task with no world changes must not be a success");
    assertEquals(0, outcome.blocksMined);
    assertNotNull(outcome.failureReason);
    assertEquals(Boolean.FALSE, outcome.verification.get("verified"));
  }

  @Test
  void clientReportedFailureIsPropagated() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING);

    HarnessInterventionRegistry.onReport(
        transport.target, 0L, id, EXPERIMENT, HarnessInterventionState.FAILED, true, "path not found");

    HarnessInterventionOutcome outcome = runner.poll(200);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertTrue(outcome.executed);
    assertTrue(outcome.failureReason.contains("path not found"));
  }

  // ---- Communication edge cases --------------------------------------------------

  @Test
  void missingAcknowledgementTimesOutAsNotExecuted() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT, 10, 100, 1000);
    runner.start(mining(64), 0);

    assertNull(runner.poll(5), "still within the acknowledgement window");
    HarnessInterventionOutcome outcome = runner.poll(11);
    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, outcome.status);
    assertFalse(outcome.executed);
    assertTrue(outcome.failureReason.contains("acknowledgement"));
  }

  @Test
  void acknowledgedButNeverStartedTimesOutAsFailed() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT, 10, 20, 1000);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.ACKNOWLEDGED);

    assertNull(runner.poll(15), "task may still be starting");
    HarnessInterventionOutcome outcome = runner.poll(25);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertTrue(outcome.failureReason.contains("never started"));
  }

  @Test
  void hardTimeoutTerminatesRunningIntervention() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT, 10, 100, 30);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING);

    assertNull(runner.poll(20), "within the hard timeout");
    HarnessInterventionOutcome outcome = runner.poll(31);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertTrue(outcome.failureReason.contains("hard timeout"));
  }

  @Test
  void cancellationPropagatesToClientAndOutcome() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);

    runner.cancel(5);

    assertEquals(List.of(id), transport.cancelled,
        "cancellation must be forwarded to the client for the same intervention id");
    assertEquals(HarnessInterventionOutcome.Status.CANCELLED, runner.poll(6).status);
  }

  @Test
  void disconnectDuringExecutionIsFailed() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING);

    HarnessInterventionRegistry.onPlayerDisconnect(transport.target);

    HarnessInterventionOutcome outcome = runner.poll(50);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertTrue(outcome.failureReason.contains("disconnected"));
  }

  @Test
  void disconnectBeforeExecutionIsNotExecuted() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);

    HarnessInterventionRegistry.onPlayerDisconnect(transport.target);

    HarnessInterventionOutcome outcome = runner.poll(50);
    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, outcome.status);
    assertFalse(outcome.executed);
  }

  @Test
  void staleReportAfterCompletionCannotCorruptOutcome() {
    FakeTransport transport = new FakeTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING);
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 1, 60, 1);
    report(transport, id, HarnessInterventionState.COMPLETED);

    // A late duplicate must be rejected by the registry.
    boolean accepted = HarnessInterventionRegistry.onReport(
        transport.target, 0L, id, EXPERIMENT, HarnessInterventionState.RUNNING, true, "late");
    assertFalse(accepted);

    HarnessInterventionOutcome outcome = runner.poll(200);
    // A2-remediation: 1 removal < 64 requested → FAILED.
    // The stale report must not corrupt the outcome (that invariant is unchanged).
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status,
        "1 observed removal out of 64 requested must be classified as FAILED, not COMPLETED");
    assertEquals(1, outcome.blocksMined,
        "the single observed removal must still be preserved in the outcome");
  }

  @Test
  void noOpWithoutConnectedClientCannotBeRecordedAsSuccess() {
    FakeTransport transport = new FakeTransport();
    transport.connected = false;
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);

    runner.start(mining(64), 0);

    assertTrue(transport.started.isEmpty(), "no request may be dispatched to a disconnected client");
    HarnessInterventionOutcome outcome = runner.poll(1);
    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, outcome.status);
    assertFalse(outcome.executed);
    assertEquals(0, outcome.blocksMined);
  }
}
