package com.utdmod.experiment.harness;

import com.utdmod.research.agent.ResearchAgentController;
import com.utdmod.research.player.ResearchPlayerInventoryManager;
import net.minecraft.block.Block;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Baritone-present path: the harness's operator seam {@link ResearchAgentInterventionRunner} is
 * driven through the server-side {@link ResearchAgentController} abstraction with a fake controller.
 * This exercises the real runner logic (mining/movement/construction routing) without Baritone.
 */
class ResearchAgentInterventionRunnerTest {

  /** Minimal in-memory controller; no Minecraft server required. */
  static final class FakeController implements ResearchAgentController {
    boolean mining;
    boolean idle = true;
    boolean atTarget;
    boolean stopped;
    boolean ticked;
    final List<String> minedBlocks = new ArrayList<>();
    final List<BlockPos> goTos = new ArrayList<>();

    @Override public void goTo(BlockPos target) { goTos.add(target); }
    @Override public void setTarget(BlockPos target) { }
    @Override public BlockPos getTarget() { return null; }
    @Override public boolean tick() { ticked = true; return true; }
    @Override public boolean isAtTarget(double tolerance) { return atTarget; }
    @Override public void face(BlockPos pos) { }
    @Override public void mine(Block... blocks) { }
    @Override public void mineByName(String... blockNames) {
      for (String b : blockNames) {
        minedBlocks.add(b);
      }
    }
    @Override public void startServerMining(BlockPos pos, ResearchPlayerInventoryManager inventory) { }
    @Override public boolean isMining() { return mining; }
    @Override public void stopMining() { mining = false; }
    @Override public void explore(int centerX, int centerZ) { }
    @Override public BlockPos nextExplorationWaypoint() { return null; }
    @Override public void resetExploration() { }
    @Override public boolean isExploring() { return false; }
    @Override public void setShelterOrigin(BlockPos origin) { }
    @Override public boolean tickBuildStep() { return false; }
    @Override public boolean isBuildComplete() { return false; }
    @Override public void stop() { stopped = true; mining = false; idle = true; }
    @Override public boolean isIdle() { return idle; }
    @Override public String currentTask() { return "fake"; }
  }

  @Test
  void unavailableWhenControllerNull() {
    ResearchAgentInterventionRunner runner = new ResearchAgentInterventionRunner(null, null);
    assertFalse(runner.isAvailable());
    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, runner.poll(0).status);
  }

  @Test
  void completesMiningWhenOperatorTaskStops() {
    FakeController controller = new FakeController();
    ResearchAgentInterventionRunner runner = new ResearchAgentInterventionRunner(controller, null);
    assertTrue(runner.isAvailable());

    HarnessInterventionSpec spec = new MiningProtocol(
        new ChunkPos(0, 0), 3, "minecraft:stone").spec();
    runner.start(spec, 0);
    assertEquals(List.of("minecraft:stone"), controller.minedBlocks,
        "start must dispatch the requested block to the operator");

    assertNull(runner.poll(1), "still starting up");
    controller.mining = true;
    assertNull(runner.poll(2), "mining in progress");
    controller.mining = false;
    HarnessInterventionOutcome outcome = runner.poll(3);

    assertEquals(HarnessInterventionOutcome.Status.COMPLETED, outcome.status);
    assertTrue(outcome.executed);
    assertFalse(outcome.countsAvailable,
        "the controller cannot report exact block counts; they must be flagged unavailable");
  }

  @Test
  void constructionIsNotExecuted() {
    FakeController controller = new FakeController();
    ResearchAgentInterventionRunner runner = new ResearchAgentInterventionRunner(controller, null);
    HarnessInterventionSpec spec = new ConstructionProtocol(
        new ChunkPos(0, 0), 3, "minecraft:cobblestone").spec();

    runner.start(spec, 0);
    HarnessInterventionOutcome outcome = runner.poll(1);

    assertEquals(HarnessInterventionOutcome.Status.NOT_EXECUTED, outcome.status);
    assertTrue(outcome.failureReason.contains("construction") || outcome.failureReason.contains("executor"));
  }

  @Test
  void completesMovementWhenRouteFullyTraversed() {
    FakeController controller = new FakeController();
    controller.atTarget = true;
    ResearchAgentInterventionRunner runner = new ResearchAgentInterventionRunner(controller, null);
    List<ChunkPos> route = List.of(new ChunkPos(0, 0), new ChunkPos(1, 0));
    HarnessInterventionSpec spec = new MovementProtocol(route).spec();

    runner.start(spec, 0);
    assertNull(runner.poll(1), "first waypoint reached, second still pending");
    HarnessInterventionOutcome outcome = runner.poll(2);

    assertEquals(HarnessInterventionOutcome.Status.COMPLETED, outcome.status);
    assertTrue(outcome.countsAvailable);
    assertEquals(route.size(), outcome.chunksTraversed);
  }

  @Test
  void cancelStopsController() {
    FakeController controller = new FakeController();
    ResearchAgentInterventionRunner runner = new ResearchAgentInterventionRunner(controller, null);
    runner.start(new MiningProtocol(new ChunkPos(0, 0), 3, "minecraft:stone").spec(), 0);

    runner.cancel(5);

    assertTrue(controller.stopped);
    assertEquals(HarnessInterventionOutcome.Status.CANCELLED, runner.poll(6).status);
  }
}
