package com.utdmod.experiment.harness;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Correlation, ordering and disconnect semantics of the server-side intervention registry. */
class HarnessInterventionRegistryTest {

  private static final String EXPERIMENT = "utd-reg";

  private UUID owner;
  private UUID other;

  @BeforeEach
  void setUp() {
    HarnessInterventionRegistry.resetForTesting();
    owner = UUID.randomUUID();
    other = UUID.randomUUID();
  }

  private boolean report(UUID reporter, String id, HarnessInterventionState state) {
    return HarnessInterventionRegistry.onReport(reporter, 0L, id, EXPERIMENT, state, true, "d");
  }

  @Test
  void reportForUnknownInterventionIsRejected() {
    assertFalse(report(owner, "nope#1", HarnessInterventionState.RUNNING));
  }

  @Test
  void reportFromWrongPlayerIsRejected() {
    HarnessInterventionRegistry.reserve("i#1", EXPERIMENT, owner, 0);

    assertFalse(report(other, "i#1", HarnessInterventionState.ACKNOWLEDGED));
    assertEquals(HarnessInterventionState.PENDING,
        HarnessInterventionRegistry.get("i#1").state);
  }

  @Test
  void forwardTransitionsAreAccepted() {
    HarnessInterventionRegistry.reserve("i#2", EXPERIMENT, owner, 0);

    assertTrue(report(owner, "i#2", HarnessInterventionState.ACKNOWLEDGED));
    assertTrue(report(owner, "i#2", HarnessInterventionState.RUNNING));
    assertEquals(HarnessInterventionState.RUNNING, HarnessInterventionRegistry.get("i#2").state);
    assertTrue(HarnessInterventionRegistry.get("i#2").startedTick == 0L);
  }

  @Test
  void duplicateAcknowledgementIsIdempotent() {
    HarnessInterventionRegistry.reserve("i#3", EXPERIMENT, owner, 0);

    assertTrue(report(owner, "i#3", HarnessInterventionState.ACKNOWLEDGED));
    assertTrue(report(owner, "i#3", HarnessInterventionState.ACKNOWLEDGED));
    assertEquals(HarnessInterventionState.ACKNOWLEDGED, HarnessInterventionRegistry.get("i#3").state);
  }

  @Test
  void outOfOrderEarlierStateIsIgnored() {
    HarnessInterventionRegistry.reserve("i#4", EXPERIMENT, owner, 0);
    report(owner, "i#4", HarnessInterventionState.ACKNOWLEDGED);
    report(owner, "i#4", HarnessInterventionState.RUNNING);

    assertFalse(report(owner, "i#4", HarnessInterventionState.ACKNOWLEDGED),
        "a stale acknowledgement must not overwrite running");
    assertEquals(HarnessInterventionState.RUNNING, HarnessInterventionRegistry.get("i#4").state);
  }

  @Test
  void terminalStateIsAbsorbing() {
    HarnessInterventionRegistry.reserve("i#5", EXPERIMENT, owner, 0);
    report(owner, "i#5", HarnessInterventionState.RUNNING);
    report(owner, "i#5", HarnessInterventionState.COMPLETED);

    assertFalse(report(owner, "i#5", HarnessInterventionState.RUNNING));
    assertEquals(HarnessInterventionState.COMPLETED, HarnessInterventionRegistry.get("i#5").state);
  }

  @Test
  void disconnectMarksNonTerminalSessionsDisconnected() {
    HarnessInterventionRegistry.reserve("i#6", EXPERIMENT, owner, 0);
    report(owner, "i#6", HarnessInterventionState.RUNNING);

    HarnessInterventionRegistry.onPlayerDisconnect(owner);

    assertEquals(HarnessInterventionState.DISCONNECTED, HarnessInterventionRegistry.get("i#6").state);
    assertTrue(HarnessInterventionRegistry.get("i#6").state.isTerminal());
  }

  @Test
  void disconnectDoesNotAlterFinishedSessions() {
    HarnessInterventionRegistry.reserve("i#7", EXPERIMENT, owner, 0);
    report(owner, "i#7", HarnessInterventionState.COMPLETED);

    HarnessInterventionRegistry.onPlayerDisconnect(owner);

    assertEquals(HarnessInterventionState.COMPLETED, HarnessInterventionRegistry.get("i#7").state);
  }

  @Test
  void sessionsAreFilteredByOwner() {
    HarnessInterventionRegistry.reserve("i#8", EXPERIMENT, owner, 0);
    HarnessInterventionRegistry.reserve("i#9", EXPERIMENT, other, 0);

    assertEquals(1, HarnessInterventionRegistry.sessionsFor(owner).size());
    assertNotNull(HarnessInterventionRegistry.sessionsFor(owner).get(0));
  }
}
