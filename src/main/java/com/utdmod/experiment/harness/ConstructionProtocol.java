package com.utdmod.experiment.harness;

import net.minecraft.util.math.ChunkPos;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Place blocks according to a predefined layout.
 *
 * <p><strong>LIMITATION:</strong> UTD has no reliable automated block-placement executor for a
 * precise layout today — {@code ResearchAgentController} exposes exploration/mining/build-step
 * primitives whose placement semantics are not deterministic enough for a controlled construction
 * experiment. This protocol therefore implements the full abstraction (spec, durations, execution
 * routing) but declares itself {@link #executorAvailable() unavailable}, so a construction run is
 * recorded as {@code NOT_EXECUTED} rather than silently reporting fabricated placements.
 */
public final class ConstructionProtocol implements HarnessProtocol {
  private final ChunkPos targetChunk;
  private final int targetBlockCount;
  private final String blockId;
  private final int baselineTicks;
  private final int interventionTicks;
  private final int observationTicks;
  private final int recoveryTicks;

  public ConstructionProtocol(ChunkPos targetChunk, int targetBlockCount, String blockId) {
    this(targetChunk, targetBlockCount, blockId,
        DEFAULT_BASELINE_TICKS, DEFAULT_INTERVENTION_TICKS,
        DEFAULT_OBSERVATION_TICKS, DEFAULT_RECOVERY_TICKS);
  }

  public ConstructionProtocol(
      ChunkPos targetChunk, int targetBlockCount, String blockId,
      int baselineTicks, int interventionTicks, int observationTicks, int recoveryTicks) {
    this.targetChunk = targetChunk;
    this.targetBlockCount = Math.max(0, targetBlockCount);
    this.blockId = blockId == null ? "minecraft:cobblestone" : blockId;
    this.baselineTicks = baselineTicks;
    this.interventionTicks = interventionTicks;
    this.observationTicks = observationTicks;
    this.recoveryTicks = recoveryTicks;
  }

  @Override public HarnessProtocolType type() { return HarnessProtocolType.CONSTRUCTION; }
  @Override public int baselineTicks() { return baselineTicks; }
  @Override public int interventionTicks() { return interventionTicks; }
  @Override public int observationTicks() { return observationTicks; }
  @Override public int recoveryTicks() { return recoveryTicks; }

  /** Construction cannot yet be executed by an automated operator; see class docs. */
  public boolean executorAvailable() { return false; }

  @Override
  public String protocolId() {
    return "construction:" + blockId + ":" + targetBlockCount;
  }

  @Override
  public HarnessInterventionSpec spec() {
    Map<String, Object> params = new LinkedHashMap<>();
    params.put("block_id", blockId);
    params.put("target_block_count", targetBlockCount);
    params.put("executor_available", executorAvailable());
    return new HarnessInterventionSpec(
        HarnessProtocolType.CONSTRUCTION,
        targetChunk,
        null,
        "Place " + targetBlockCount + " " + blockId + " in chunk ("
            + targetChunk.x + "," + targetChunk.z + ") [no reliable executor]",
        params);
  }
}
