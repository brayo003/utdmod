package com.utdmod.experiment.harness;

import com.utdmod.research.agent.ResearchAgentController;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.List;
import java.util.function.Function;

/**
 * {@link HarnessInterventionRunner} backed by an experimental operator.
 *
 * <p>Crucially this class depends only on the server-side {@link ResearchAgentController}
 * abstraction — not on Baritone. The Baritone-backed implementation is selected reflectively by
 * {@code BaritoneClientIntegration} on the client; if Baritone is absent the controller reports idle
 * and this runner degrades to {@code NOT_EXECUTED} instead of crashing.
 *
 * <p><strong>Verification status:</strong> task lifecycle (started / stopped / cancelled) is
 * observed from the controller's own status reporting. Exact per-block counts are <em>not</em>
 * derivable from {@code ResearchAgentController}, so outcomes set
 * {@code countsAvailable = false}. Construction has no reliable executor and is reported as
 * {@code NOT_EXECUTED}. None of this has been validated in a real Minecraft session yet.
 */
public final class ResearchAgentInterventionRunner implements HarnessInterventionRunner {

  /** Ticks allowed for mining to visibly start before the intervention is judged failed. */
  private static final long MINING_START_GRACE_TICKS = 20L * 20L;
  /** Absolute cap on a single mining intervention. */
  private static final long MINING_HARD_TIMEOUT_TICKS = 20L * 300L;

  private final ResearchAgentController controller;
  private final Function<ChunkPos, BlockPos> waypointResolver;

  private HarnessInterventionSpec spec;
  private long startTick = -1L;
  private boolean miningObserved;
  private int waypointIndex;
  private boolean routeComplete;
  private boolean cancelled;

  public ResearchAgentInterventionRunner(
      ResearchAgentController controller, Function<ChunkPos, BlockPos> waypointResolver) {
    this.controller = controller;
    this.waypointResolver = waypointResolver;
  }

  @Override
  public boolean isAvailable() {
    return controller != null;
  }

  @Override
  public String describe() {
    if (controller == null) {
      return "no research agent controller";
    }
    return "research agent controller (task=" + controller.currentTask() + ")";
  }

  @Override
  public void start(HarnessInterventionSpec spec, long tick) {
    this.spec = spec;
    this.startTick = tick;
    this.miningObserved = false;
    this.waypointIndex = 0;
    this.routeComplete = false;
    this.cancelled = false;
    if (controller == null) {
      return;
    }
    switch (spec.type) {
      case MINING -> controller.mineByName(String.valueOf(spec.parameters.getOrDefault(
          "block_id", "minecraft:stone")));
      case MOVEMENT -> gotoWaypoint(0);
      case CONSTRUCTION -> {
        // No reliable executor; handled in poll().
      }
    }
  }

  @Override
  public HarnessInterventionOutcome poll(long tick) {
    if (cancelled) {
      return new HarnessInterventionOutcome(
          HarnessInterventionOutcome.Status.CANCELLED, true, false, 0, 0, 0,
          startTick, tick, "cancelled", List.of());
    }
    if (controller == null || spec == null) {
      return HarnessInterventionOutcome.notExecuted(tick, "no operator controller");
    }
    return switch (spec.type) {
      case MINING -> pollMining(tick);
      case MOVEMENT -> pollMovement(tick);
      case CONSTRUCTION -> HarnessInterventionOutcome.notExecuted(
          tick, "no reliable automated construction executor");
    };
  }

  private HarnessInterventionOutcome pollMining(long tick) {
    boolean mining = controller.isMining();
    if (mining) {
      miningObserved = true;
      return null;
    }
    if (miningObserved) {
      return new HarnessInterventionOutcome(
          HarnessInterventionOutcome.Status.COMPLETED, true, false, 0, 0, 0,
          startTick, tick, "mining task stopped (block counts not reported by operator)", List.of());
    }
    long elapsed = tick - startTick;
    if (elapsed > MINING_HARD_TIMEOUT_TICKS) {
      return new HarnessInterventionOutcome(
          HarnessInterventionOutcome.Status.FAILED, true, false, 0, 0, 0,
          startTick, tick, "mining never started within hard timeout", List.of());
    }
    if (elapsed > MINING_START_GRACE_TICKS && controller.isIdle()) {
      return new HarnessInterventionOutcome(
          HarnessInterventionOutcome.Status.NOT_EXECUTED, false, false, 0, 0, 0,
          startTick, tick, "operator idle: mining never began (Baritone absent or agent idle)",
          List.of());
    }
    return null;
  }

  private HarnessInterventionOutcome pollMovement(long tick) {
    if (routeComplete) {
      return new HarnessInterventionOutcome(
          HarnessInterventionOutcome.Status.COMPLETED, true, true, 0, 0,
          spec.route.size(), startTick, tick, null, List.of());
    }
    controller.tick();
    if (controller.isAtTarget(3.0)) {
      int next = waypointIndex + 1;
      if (next >= spec.route.size()) {
        routeComplete = true;
        return new HarnessInterventionOutcome(
            HarnessInterventionOutcome.Status.COMPLETED, true, true, 0, 0,
            spec.route.size(), startTick, tick, null, List.of());
      }
      waypointIndex = next;
      gotoWaypoint(waypointIndex);
    }
    return null;
  }

  private void gotoWaypoint(int index) {
    if (index >= spec.route.size()) {
      return;
    }
    ChunkPos chunk = spec.route.get(index);
    BlockPos pos = waypointResolver == null
        ? new BlockPos(chunk.getStartX() + 8, 64, chunk.getStartZ() + 8)
        : waypointResolver.apply(chunk);
    if (pos != null) {
      controller.goTo(pos);
    }
  }

  @Override
  public void cancel(long tick) {
    cancelled = true;
    if (controller != null) {
      controller.stop();
    }
  }
}
