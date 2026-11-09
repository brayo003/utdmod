package com.utdmod.client.research;

import com.utdmod.research.agent.ResearchObjectiveType;
import net.minecraft.util.math.BlockPos;

/**
 * Null-object executor used when Baritone is not installed.
 *
 * <p>Reports a permanently idle, target-satisfied state so the research agent keeps registering
 * with the server and emitting status updates while performing no world actions. This preserves all
 * non-Baritone research functionality and lets the client degrade gracefully instead of crashing.
 */
final class NoOpClientResearchExecutor implements ClientResearchExecutor {

  static final NoOpClientResearchExecutor INSTANCE = new NoOpClientResearchExecutor();

  static final String TASK = "unavailable";

  private NoOpClientResearchExecutor() {}

  @Override
  public boolean isAvailable() {
    return false;
  }

  @Override
  public void applyObjective(
      ResearchObjectiveType type, BlockPos target, int centerX, int centerZ, String[] blockNames) {
    // No Baritone backend is available to execute objectives.
  }

  @Override
  public void mineBlocks(String blockId, int count) {
    // No Baritone backend is available to execute the request.
  }

  @Override
  public void tick() {
    // Nothing to advance without a Baritone backend.
  }

  @Override
  public boolean isAtTarget(double tolerance) {
    return true;
  }

  @Override
  public boolean isIdle() {
    return true;
  }

  @Override
  public boolean isMining() {
    return false;
  }

  @Override
  public boolean isExploring() {
    return false;
  }

  @Override
  public boolean isBuilding() {
    return false;
  }

  @Override
  public boolean isBuildComplete() {
    return true;
  }

  @Override
  public String currentTask() {
    return TASK;
  }
}
