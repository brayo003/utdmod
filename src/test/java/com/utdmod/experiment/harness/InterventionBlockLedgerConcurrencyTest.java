package com.utdmod.experiment.harness;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * A6 test 6: concurrent interventions for the same player must be rejected.
 *
 * <p>A3-remediation: a second {@link InterventionBlockLedger#begin} for a player who
 * already has an active intervention must return {@code false} and must not overwrite
 * the existing entry.
 */
class InterventionBlockLedgerConcurrencyTest {

  private UUID player;

  @BeforeEach
  void setUp() {
    InterventionBlockLedger.resetForTesting();
    player = UUID.randomUUID();
  }

  /** A3/A6-6: a second begin for the same player must be rejected. */
  @Test
  void duplicateBeginForSamePlayerIsRejected() {
    boolean first = InterventionBlockLedger.begin("ix-concurrent-1", player, "minecraft:stone");
    assertTrue(first, "first begin must succeed");

    boolean second = InterventionBlockLedger.begin("ix-concurrent-2", player, "minecraft:stone");
    assertFalse(second, "second begin for same player must be rejected");
  }

  /** A3/A6-6: the original intervention's ledger is preserved after a rejected duplicate. */
  @Test
  void originalLedgerIsPreservedAfterRejectedDuplicate() {
    InterventionBlockLedger.begin("ix-original", player, "minecraft:stone");
    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);

    // Attempt to start a second — must fail
    InterventionBlockLedger.begin("ix-duplicate", player, "minecraft:stone");

    // Record to what should still be the original intervention
    InterventionBlockLedger.record(player, "minecraft:stone", 2, 60, 1);

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("ix-original");
    assertNotNull(result, "original intervention must still be active and observable");
    assertEquals(2, result.removed, "both removals must count toward the original intervention");
  }

  /** A3/A6-6: after ending the first intervention, a new one can begin. */
  @Test
  void newInterventionCanBeginAfterPreviousEnds() {
    InterventionBlockLedger.begin("ix-first", player, "minecraft:stone");
    InterventionBlockLedger.end("ix-first");

    boolean second = InterventionBlockLedger.begin("ix-second", player, "minecraft:stone");
    assertTrue(second, "after ending the first, a new intervention must be accepted");
  }

  /** A3/A6-6: different players can have concurrent interventions. */
  @Test
  void differentPlayersCanHaveConcurrentInterventions() {
    UUID player2 = UUID.randomUUID();
    boolean a = InterventionBlockLedger.begin("ix-p1", player, "minecraft:stone");
    boolean b = InterventionBlockLedger.begin("ix-p2", player2, "minecraft:stone");
    assertTrue(a, "player 1 begin must succeed");
    assertTrue(b, "player 2 begin must succeed concurrently");
  }
}
