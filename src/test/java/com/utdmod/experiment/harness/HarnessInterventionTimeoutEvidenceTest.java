package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static com.utdmod.experiment.harness.HarnessTestFixtures.FakeSource;
import static com.utdmod.experiment.harness.HarnessTestFixtures.metadata;
import static com.utdmod.experiment.harness.HarnessTestFixtures.shortMining;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression tests for timeout semantics and server-observed ledger evidence.
 *
 * <p>Reproduces the live failure in which the client never delivered a terminal report, the harness
 * timed out, and the timeout handler fabricated {@code blocks_mined = 0} while discarding the
 * {@link InterventionBlockLedger}. These tests assert that the observed removal count is preserved
 * through terminalization and report writing, that a genuinely unavailable count is reported as
 * unavailable rather than as a measured zero, and that a timeout is {@code FAILED} even when mining
 * was observed.
 */
class HarnessInterventionTimeoutEvidenceTest {

  private static final String EXPERIMENT = "utd-timeout-test";
  private static final ChunkPos TARGET = new ChunkPos(0, 0);
  private static final List<ChunkPos> OBSERVATION = List.of(new ChunkPos(1, 0));
  private static final List<ChunkPos> CONTROL = List.of(new ChunkPos(8, 8));

  /** Records dispatched requests instead of talking to a real player. */
  private static final class RecordingTransport
      implements ClientLinkedHarnessInterventionRunner.Transport {
    final UUID target = UUID.randomUUID();
    boolean connected = true;
    final List<String> started = new ArrayList<>();
    final List<String> cancelled = new ArrayList<>();

    @Override public UUID targetId() { return target; }

    @Override public boolean isConnected() { return connected; }

    @Override public void sendStart(
        String experimentId, String interventionId, HarnessProtocolType type,
        HarnessInterventionSpec spec, int centerX, int centerZ) {
      started.add(interventionId);
    }

    @Override public void sendCancel(String experimentId, String interventionId) {
      cancelled.add(interventionId);
    }
  }

  @BeforeEach
  void reset() {
    HarnessInterventionRegistry.resetForTesting();
    InterventionBlockLedger.resetForTesting();
  }

  private static HarnessInterventionSpec mining(int count) {
    return new MiningProtocol(TARGET, count, "minecraft:stone").spec();
  }

  private static void report(
      RecordingTransport transport, String id, HarnessInterventionState state, String detail) {
    HarnessInterventionRegistry.onReport(
        transport.target, 0L, id, EXPERIMENT, state, true, detail);
  }

  // ---- §6 (3): server receives and terminalizes the correlated client failure ----

  @Test
  void serverTerminalizesCorrelatedClientStartupFailure() {
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);

    report(transport, id, HarnessInterventionState.ACKNOWLEDGED, "acknowledged by client");
    report(transport, id, HarnessInterventionState.FAILED,
        "executor_startup_failed: NullPointerException: state is null");

    HarnessInterventionOutcome outcome = runner.poll(10);
    assertNotNull(outcome);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertEquals(id, outcome.interventionId, "the failure must be correlated to the reservation");
    assertTrue(outcome.failureReason.contains("NullPointerException"));
  }

  // ---- §6 (4) + (6): timeout preserves the observed count and stays FAILED ----

  @Test
  void timeoutPreservesObservedLedgerCountAndRemainsFailed() {
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT, 10, 100, 1000);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING, "baritone task running");

    // The world actually changed: three matching removals were observed server-side.
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 2, 60, 1);
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 3, 60, 1);
    InterventionBlockLedger.record(transport.target, "minecraft:dirt", 4, 60, 1);

    // The client never sent a terminal report; the harness aborts.
    HarnessInterventionOutcome outcome =
        runner.abort(500, "intervention exceeded 300 ticks without completion");

    assertNotNull(outcome);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status,
        "a timeout is a failure even when mining was observed");
    assertTrue(outcome.executed, "physical activity was observed");
    assertTrue(outcome.countsAvailable, "the server-observed count is available");
    assertEquals(3, outcome.blocksMined, "the observed removal count must be preserved, not zeroed");
    assertTrue(outcome.failureReason.contains("exceeded"));
    assertEquals(3, outcome.verification.get("blocks_removed"));
    assertEquals(64, outcome.verification.get("requested_block_count"));
    // A2-remediation: verified=false because 3 observed removals < 64 requested.
    // The timeout failure already makes status=FAILED; verified tracks whether the count was met.
    assertEquals(Boolean.FALSE, outcome.verification.get("verified"));
    assertEquals(id, outcome.interventionId);
    assertNotNull(outcome.verification.get("affected_chunks"));
  }

  @Test
  void failedRunnerOutcomeAlsoPreservesLedgerEvidence() {
    // The runner's own start-timeout path (client acknowledged but never started) must keep the
    // ledger too — the live failure could surface here before the harness-level timeout.
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT, 10, 20, 1000);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.ACKNOWLEDGED, "acknowledged by client");
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 5, 60, 5);

    HarnessInterventionOutcome outcome = runner.poll(25);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertTrue(outcome.countsAvailable);
    assertEquals(1, outcome.blocksMined, "observed evidence must survive a start timeout");
    assertEquals(1, outcome.verification.get("blocks_removed"));
  }

  // ---- §6 (5): a genuinely unavailable ledger is not reported as a measured zero ----

  @Test
  void timeoutWithGenuinelyUnavailableLedgerDoesNotFabricateZero() {
    RecordingTransport transport = new RecordingTransport();
    transport.connected = false; // no reservation and no ledger were ever created
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);

    runner.start(mining(64), 0);
    HarnessInterventionOutcome outcome =
        runner.abort(500, "intervention exceeded 300 ticks without completion");

    assertNotNull(outcome);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertFalse(outcome.countsAvailable, "an unavailable count must not be reported as measured");
    assertEquals(Boolean.FALSE, outcome.verification.get("observed"));
    assertEquals("no block ledger observation was active for this intervention",
        outcome.verification.get("count_unavailable_reason"));
  }

  // ---- §6 (7): partial completion is FAILED; full count is required ----

  @Test
  void normalCompletionRequiresAtLeastOneObservedRemoval() {
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING, "running");

    // Partial mining: two observed removals out of the requested 64.
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 2, 60, 1);
    report(transport, id, HarnessInterventionState.COMPLETED, "baritone task stopped");

    HarnessInterventionOutcome outcome = runner.poll(200);
    // A2-remediation: 2 removals < 64 requested → FAILED.
    // "At least one removal" is NOT sufficient; the full requested count is required.
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status,
        "partial completion (2/64) must be FAILED, not COMPLETED — full requested count required");
    assertEquals(2, outcome.blocksMined,
        "the partial count must be preserved for evidence, not discarded");
  }

  // ---- §6 (8): duplicate / late / mismatched reports cannot overwrite a terminal outcome ----

  @Test
  void lateReportAfterAbortCannotOverwriteTerminalOutcome() {
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);

    runner.abort(500, "intervention exceeded 300 ticks without completion");

    boolean accepted = HarnessInterventionRegistry.onReport(
        transport.target, 0L, id, EXPERIMENT, HarnessInterventionState.COMPLETED, true, "late");
    assertFalse(accepted, "a late report must not resurrect a terminalized intervention");
  }

  @Test
  void mismatchedReporterIsRejected() {
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);

    boolean accepted = HarnessInterventionRegistry.onReport(
        UUID.randomUUID(), 0L, id, EXPERIMENT, HarnessInterventionState.RUNNING, true, "impostor");
    assertFalse(accepted, "only the reservation's owner may report");
    assertNull(runner.poll(1), "an unauthorised report must not advance the intervention");
  }

  @Test
  void duplicateTerminalReportCannotOverwriteCompletedOutcome() {
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    runner.start(mining(64), 0);
    String id = transport.started.get(0);
    report(transport, id, HarnessInterventionState.RUNNING, "running");
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 1, 60, 1);
    report(transport, id, HarnessInterventionState.COMPLETED, "done");

    HarnessInterventionOutcome outcome = runner.poll(200);
    assertEquals(1, outcome.blocksMined);

    boolean accepted = HarnessInterventionRegistry.onReport(
        transport.target, 0L, id, EXPERIMENT, HarnessInterventionState.RUNNING, true, "duplicate");
    assertFalse(accepted, "a terminal outcome is absorbing");
  }

  // ---- §6 (9): the serialized record and report retain the ledger evidence + timeout reason ----

  @Test
  void serializedRecordAndReportRetainLedgerEvidenceAndTimeoutReason() {
    RecordingTransport transport = new RecordingTransport();
    ClientLinkedHarnessInterventionRunner runner =
        new ClientLinkedHarnessInterventionRunner(transport, EXPERIMENT);
    HarnessMetadata md = metadata(
        EXPERIMENT, HarnessProtocolType.MINING, TARGET, OBSERVATION, CONTROL);
    ExperimentHarness harness = new ExperimentHarness(
        md, shortMining(TARGET, 64, "minecraft:stone"), new FakeSource(), runner);

    harness.tick(0); // INITIALIZING -> BASELINE
    for (long t = 1; t <= 10; t++) {
      harness.tick(t);
    }
    assertEquals(HarnessLifecycleState.INTERVENTION, harness.state(),
        "baseline is 10 ticks in the short-mining fixture");
    String id = transport.started.get(0);

    report(transport, id, HarnessInterventionState.RUNNING, "running");
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(transport.target, "minecraft:stone", 2, 60, 1);

    // Drive past the 20-tick intervention budget without any terminal client report.
    for (long t = 11; t <= 40 && !harness.isTerminal(); t++) {
      harness.tick(t);
    }
    assertEquals(HarnessLifecycleState.FAILED, harness.state());

    HarnessInterventionOutcome outcome = harness.record().outcome;
    assertNotNull(outcome);
    assertEquals(HarnessInterventionOutcome.Status.FAILED, outcome.status);
    assertEquals(2, outcome.blocksMined, "the timeout must not fabricate a zero count");
    assertTrue(outcome.failureReason.contains("exceeded"), "the timeout reason is recorded");

    // record.json
    @SuppressWarnings("unchecked")
    Map<String, Object> serialized = (Map<String, Object>) harness.record().toMap().get("outcome");
    assertEquals(2, serialized.get("blocks_mined"));
    assertTrue(serialized.get("failure_reason").toString().contains("exceeded"));
    @SuppressWarnings("unchecked")
    Map<String, Object> verification = (Map<String, Object>) serialized.get("verification");
    assertEquals(2, verification.get("blocks_removed"));
    assertEquals(64, verification.get("requested_block_count"));

    // report.md (via the analysis map that the report writer renders)
    Map<String, Object> analysis = HarnessAnalysis.analyze(harness.record(), List.of());
    @SuppressWarnings("unchecked")
    Map<String, Object> completion = (Map<String, Object>) analysis.get("intervention_completion");
    assertEquals("FAILED", completion.get("status"));
    assertEquals(2, completion.get("blocks_mined"));
    assertTrue(completion.get("failure_reason").toString().contains("exceeded"));
    @SuppressWarnings("unchecked")
    Map<String, Object> reportedVerification = (Map<String, Object>) completion.get("verification");
    assertNotNull(reportedVerification);
    assertEquals(2, reportedVerification.get("blocks_removed"));
  }
}
