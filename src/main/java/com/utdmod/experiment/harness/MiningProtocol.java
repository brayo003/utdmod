package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.LinkedHashMap;
import java.util.Map;

/** Break a predefined number of blocks inside a designated chunk. */
public final class MiningProtocol implements HarnessProtocol {
  private final ChunkPos targetChunk;
  private final int targetBlockCount;
  private final String blockId;
  private final int baselineTicks;
  private final int interventionTicks;
  private final int observationTicks;
  private final int recoveryTicks;

  public MiningProtocol(ChunkPos targetChunk, int targetBlockCount, String blockId) {
    this(targetChunk, targetBlockCount, blockId,
        DEFAULT_BASELINE_TICKS, DEFAULT_INTERVENTION_TICKS,
        DEFAULT_OBSERVATION_TICKS, DEFAULT_RECOVERY_TICKS);
  }

  public MiningProtocol(
      ChunkPos targetChunk, int targetBlockCount, String blockId,
      int baselineTicks, int interventionTicks, int observationTicks, int recoveryTicks) {
    this.targetChunk = targetChunk;
    this.targetBlockCount = Math.max(0, targetBlockCount);
    this.blockId = blockId == null ? "minecraft:stone" : blockId;
    this.baselineTicks = baselineTicks;
    this.interventionTicks = interventionTicks;
    this.observationTicks = observationTicks;
    this.recoveryTicks = recoveryTicks;
  }

  @Override public HarnessProtocolType type() { return HarnessProtocolType.MINING; }
  @Override public int baselineTicks() { return baselineTicks; }
  @Override public int interventionTicks() { return interventionTicks; }
  @Override public int observationTicks() { return observationTicks; }
  @Override public int recoveryTicks() { return recoveryTicks; }

  @Override
  public String protocolId() {
    return "mining:" + blockId + ":" + targetBlockCount;
  }

  @Override
  public HarnessInterventionSpec spec() {
    Map<String, Object> params = new LinkedHashMap<>();
    params.put("block_id", blockId);
    params.put("target_block_count", targetBlockCount);
    return new HarnessInterventionSpec(
        HarnessProtocolType.MINING,
        targetChunk,
        null,
        "Mine " + targetBlockCount + " " + blockId + " in chunk ("
            + targetChunk.x + "," + targetChunk.z + ")",
        params);
  }
}
