package com.utdmod.experiment.harness;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * A6 test 1 & 4: target-chunk boundary enforcement in the intervention ledger.
 *
 * <p>When {@link InterventionBlockLedger#begin} is called with a target chunk, only removals
 * inside that chunk count toward {@code removed}.  Removals of the correct block type
 * that fall outside the target chunk are tallied separately as {@code outOfChunkRemovals}
 * and cannot satisfy the requested count.
 */
class InterventionBlockLedgerChunkBoundaryTest {

  private UUID player;

  @BeforeEach
  void setUp() {
    InterventionBlockLedger.resetForTesting();
    player = UUID.randomUUID();
  }

  /** A1/A6-1: removals outside the target chunk do not count toward removed. */
  @Test
  void outOfChunkRemovalsAreNotCountedAsValid() {
    // Target chunk = (0, 0). Block at x=1, z=1 is in chunk (0, 0) since 1 >> 4 = 0.
    // Block at x=20, z=20 is in chunk (1, 1) since 20 >> 4 = 1.
    InterventionBlockLedger.begin("ix-boundary-1", player, "minecraft:stone", 0, 0);

    // 3 valid in-chunk removals
    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(player, "minecraft:stone", 2, 60, 2);
    InterventionBlockLedger.record(player, "minecraft:stone", 3, 60, 3);

    // 2 out-of-chunk removals (chunk 1,1)
    InterventionBlockLedger.record(player, "minecraft:stone", 20, 60, 20);
    InterventionBlockLedger.record(player, "minecraft:stone", 21, 60, 21);

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("ix-boundary-1");
    assertNotNull(result);
    assertEquals(3, result.removed, "only in-chunk removals must count toward removed");
    assertEquals(2, result.outOfChunkRemovals, "out-of-chunk removals must be tracked separately");
    assertEquals(3, result.coordinates.size(), "only in-chunk coordinates must be recorded");
  }

  /** A1/A6-4: out-of-chunk removals are preserved for attribution but cannot satisfy the count. */
  @Test
  void outOfChunkRemovalsArePreservedForAttribution() {
    InterventionBlockLedger.begin("ix-boundary-2", player, "minecraft:stone", 0, 0);

    // Only out-of-chunk removals
    InterventionBlockLedger.record(player, "minecraft:stone", 48, 60, 48);
    InterventionBlockLedger.record(player, "minecraft:stone", 49, 60, 49);

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("ix-boundary-2");
    assertNotNull(result);
    assertEquals(0, result.removed, "no in-chunk removals — removed must be 0");
    assertEquals(2, result.outOfChunkRemovals, "out-of-chunk removals must still be tracked");
    assertTrue(result.coordinates.isEmpty(), "no in-chunk coordinates expected");
  }

  /** A1/A6: backward-compatible begin (no chunk) counts all matching removals. */
  @Test
  void backwardCompatibleBeginCountsAllRemovals() {
    InterventionBlockLedger.begin("ix-boundary-3", player, "minecraft:stone");

    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(player, "minecraft:stone", 50, 60, 50);

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("ix-boundary-3");
    assertNotNull(result);
    assertEquals(2, result.removed, "without chunk enforcement all matching removals count");
    assertEquals(0, result.outOfChunkRemovals, "no out-of-chunk tracking when boundary is disabled");
  }

  /** A1/A6: non-matching block types are ignored even inside the target chunk. */
  @Test
  void nonMatchingBlockTypeInChunkDoesNotCount() {
    InterventionBlockLedger.begin("ix-boundary-4", player, "minecraft:stone", 0, 0);

    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);
    InterventionBlockLedger.record(player, "minecraft:dirt", 2, 60, 2);
    InterventionBlockLedger.record(player, "minecraft:iron_ore", 3, 60, 3);

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("ix-boundary-4");
    assertNotNull(result);
    assertEquals(1, result.removed, "only matching block type must count");
    assertEquals(0, result.outOfChunkRemovals);
  }
}
