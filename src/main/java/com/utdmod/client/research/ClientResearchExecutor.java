package com.utdmod.client.research;

import com.utdmod.research.agent.ResearchObjectiveType;
import net.minecraft.util.math.BlockPos;

/**
 * Client-side research execution contract.
 *
 * <p>Implemented by the Baritone-backed {@link ClientBaritoneExecutor} when the Baritone mod is
 * present, and by {@link NoOpClientResearchExecutor} when it is absent. Binding the controller to
 * this interface (rather than to the Baritone-backed implementation) guarantees that no Baritone
 * API class is loaded or linked on a client that does not have Baritone installed.
 */
public interface ClientResearchExecutor {

  /**
   * @return whether a real execution backend is present. The no-op executor reports {@code false},
   *     so callers can distinguish "requested but unavailable" from "accepted and running" instead
   *     of inferring availability from the mere presence of an executor object.
   */
  boolean isAvailable();

  void applyObjective(
      ResearchObjectiveType type,
      BlockPos target,
      int centerX,
      int centerZ,
      String[] blockNames
  );

  /**
   * Requests that the operator mine up to {@code count} blocks of {@code blockId}. A non-positive
   * {@code count} means "mine until none remain". The requested quantity is <em>not</em> a
   * measurement — actual removals are observed server-side.
   */
  void mineBlocks(String blockId, int count);

  void tick();

  boolean isAtTarget(double tolerance);

  boolean isIdle();

  boolean isMining();

  boolean isExploring();

  boolean isBuilding();

  boolean isBuildComplete();

  String currentTask();
}
