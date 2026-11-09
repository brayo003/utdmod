package com.utdmod.experiment.harness;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * The block ledger is the authoritative, server-observed measurement. These tests pin down that it
 * counts only matching removals by the owning player and reports the coordinates/chunks actually
 * affected — never the operator's requested quantity.
 */
class InterventionBlockLedgerTest {

  private UUID player;

  @BeforeEach
  void setUp() {
    InterventionBlockLedger.resetForTesting();
    player = UUID.randomUUID();
  }

  @Test
  void countsOnlyMatchingBlockAndOwningPlayer() {
    InterventionBlockLedger.begin("i#1", player, "minecraft:stone");

    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(player, "minecraft:dirt", 2, 60, 1);
    InterventionBlockLedger.record(UUID.randomUUID(), "minecraft:stone", 3, 60, 1);

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("i#1");
    assertEquals(1, result.removed);
    assertEquals("minecraft:stone", result.blockId);
    assertEquals(1, result.coordinates.size());
    assertEquals("1,60,1", result.coordinates.get(0));
  }

  @Test
  void recordsAffectedChunks() {
    InterventionBlockLedger.begin("i#2", player, "minecraft:stone");

    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(player, "minecraft:stone", 40, 60, 40);

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("i#2");
    assertEquals(2, result.removed);
    assertEquals(2, result.affectedChunks.size());
    assertTrue(result.affectedChunks.contains("0,0"));
    assertTrue(result.affectedChunks.contains("2,2"));
  }

  @Test
  void recordingWithoutActiveInterventionIsIgnored() {
    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);
    assertNull(InterventionBlockLedger.end("i#3"));
  }

  @Test
  void endRemovesTheObservationSoItCannotBeCountedTwice() {
    InterventionBlockLedger.begin("i#4", player, "minecraft:stone");
    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);

    assertEquals(1, InterventionBlockLedger.end("i#4").removed);
    assertNull(InterventionBlockLedger.end("i#4"));
    InterventionBlockLedger.record(player, "minecraft:stone", 2, 60, 1);
    assertNull(InterventionBlockLedger.end("i#4"));
  }
}
