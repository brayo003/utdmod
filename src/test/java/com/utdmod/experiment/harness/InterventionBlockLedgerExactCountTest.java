package com.utdmod.experiment.harness;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/**
 * A6 tests 2 & 3: requested-count completion semantics.
 *
 * <p>A2-remediation: completion of a count-based intervention requires
 * {@code validTargetChunkRemovals >= requestedCount}.  A request for 64 blocks
 * must not complete after 1 removal, and exactly 64 valid removals must complete
 * a request for 64.
 */
class InterventionBlockLedgerExactCountTest {

  private UUID player;

  @BeforeEach
  void setUp() {
    InterventionBlockLedger.resetForTesting();
    player = UUID.randomUUID();
  }

  /** A2/A6-2: a request for 64 cannot complete after 1 removal. */
  @Test
  void oneRemovalOutOf64IsNotComplete() {
    InterventionBlockLedger.begin("ix-exact-1", player, "minecraft:stone", 0, 0);

    InterventionBlockLedger.record(player, "minecraft:stone", 1, 60, 1);

    InterventionBlockLedger.Result snapshot = InterventionBlockLedger.snapshot("ix-exact-1");
    assertNotNull(snapshot);
    assertEquals(1, snapshot.removed, "one removal recorded");
    assertTrue(snapshot.removed < 64, "1 < 64 — not yet complete");
    assertFalse(snapshot.removed >= 64, "must not satisfy the 64-count completion criterion");
  }

  /** A2/A6-3: exactly 64 valid removals satisfies a request for 64. */
  @Test
  void exactly64RemovalsCompletesRequestFor64() {
    InterventionBlockLedger.begin("ix-exact-64", player, "minecraft:stone", 0, 0);

    for (int i = 0; i < 64; i++) {
      // All in chunk (0,0): x ∈ [0,15], z ∈ [0,15]
      int x = i % 16;
      int z = (i / 16) % 16;
      InterventionBlockLedger.record(player, "minecraft:stone", x, 60, z);
    }

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("ix-exact-64");
    assertNotNull(result);
    assertEquals(64, result.removed, "exactly 64 valid in-chunk removals must be recorded");
    assertEquals(0, result.outOfChunkRemovals, "all removals must be in-chunk");
    assertTrue(result.removed >= 64, "64 removals must satisfy the 64-count completion criterion");
  }

  /** A2/A6-3: 63 removals do not satisfy a request for 64. */
  @Test
  void sixtyThreeRemovalsDoNotCompleteRequestFor64() {
    InterventionBlockLedger.begin("ix-exact-63", player, "minecraft:stone", 0, 0);

    for (int i = 0; i < 63; i++) {
      int x = i % 16;
      int z = (i / 16) % 16;
      InterventionBlockLedger.record(player, "minecraft:stone", x, 60, z);
    }

    InterventionBlockLedger.Result result = InterventionBlockLedger.snapshot("ix-exact-63");
    assertNotNull(result);
    assertEquals(63, result.removed);
    assertFalse(result.removed >= 64, "63 < 64 — not yet complete");
  }

  /** A2/A6: out-of-chunk removals do not help satisfy the count. */
  @Test
  void outOfChunkRemovalsDoNotSatisfyCount() {
    InterventionBlockLedger.begin("ix-exact-oob", player, "minecraft:stone", 0, 0);

    // 60 in-chunk + 10 out-of-chunk = 60 valid, not 70
    for (int i = 0; i < 60; i++) {
      int x = i % 16;
      int z = (i / 16) % 16;
      InterventionBlockLedger.record(player, "minecraft:stone", x, 60, z);
    }
    for (int i = 0; i < 10; i++) {
      InterventionBlockLedger.record(player, "minecraft:stone", 20 + i, 60, 20);
    }

    InterventionBlockLedger.Result result = InterventionBlockLedger.end("ix-exact-oob");
    assertNotNull(result);
    assertEquals(60, result.removed, "only in-chunk removals count");
    assertEquals(10, result.outOfChunkRemovals, "out-of-chunk tracked separately");
    assertFalse(result.removed >= 64, "60 in-chunk < 64 — not complete even with 10 out-of-chunk");
  }
}
