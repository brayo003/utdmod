package com.utdmod.client.research;

import com.utdmod.research.agent.ResearchObjectiveType;
import net.minecraft.util.math.BlockPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression tests for the optional Baritone integration.
 *
 * <p>Baritone is an optional runtime integration (compile-only API, no {@code fabric.mod.json}
 * dependency). These tests cover the Baritone-present and Baritone-absent selection behaviour
 * without requiring a real Baritone or Minecraft runtime, and reproduce the historical
 * {@code NoClassDefFoundError: baritone/api/pathing/goals/Goal} failure mode as a fall-through case.
 */
public class BaritoneClientIntegrationTest {

  /** Minimal stand-in for the Baritone-backed executor. */
  private static final class StubExecutor implements ClientResearchExecutor {
    int ticks;
    int objectives;
    int mineRequests;

    @Override
    public boolean isAvailable() {
      return true;
    }

    @Override
    public void applyObjective(
        ResearchObjectiveType type, BlockPos target, int centerX, int centerZ, String[] blockNames) {
      objectives++;
    }

    @Override
    public void mineBlocks(String blockId, int count) {
      mineRequests++;
    }

    @Override
    public void tick() {
      ticks++;
    }

    @Override
    public boolean isAtTarget(double tolerance) {
      return false;
    }

    @Override
    public boolean isIdle() {
      return false;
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
      return false;
    }

    @Override
    public String currentTask() {
      return "stub";
    }
  }

  // ---- Baritone-present behaviour ------------------------------------------------

  @Test
  void presentBaritoneSelectsBaritoneExecutor() {
    StubExecutor baritone = new StubExecutor();

    ClientResearchExecutor selected = BaritoneClientIntegration.selectExecutor(
        true,
        () -> baritone,
        () -> NoOpClientResearchExecutor.INSTANCE);

    assertSame(baritone, selected);
  }

  // ---- Baritone-absent behaviour -------------------------------------------------

  @Test
  void absentBaritoneSelectsNoOpExecutor() {
    ClientResearchExecutor selected = BaritoneClientIntegration.selectExecutor(
        false,
        () -> new StubExecutor(),
        () -> NoOpClientResearchExecutor.INSTANCE);

    assertSame(NoOpClientResearchExecutor.INSTANCE, selected);
  }

  @Test
  void presentButBrokenBaritoneFallsBackToNoOpInsteadOfThrowing() {
    // Reproduces the historical client crash: a missing Baritone API class.
    ClientResearchExecutor selected = BaritoneClientIntegration.selectExecutor(
        true,
        () -> {
          throw new NoClassDefFoundError("baritone/api/pathing/goals/Goal");
        },
        () -> NoOpClientResearchExecutor.INSTANCE);

    assertSame(NoOpClientResearchExecutor.INSTANCE, selected);
  }

  @Test
  void presentButNullBaritoneExecutorFallsBackToNoOp() {
    ClientResearchExecutor selected = BaritoneClientIntegration.selectExecutor(
        true,
        () -> null,
        () -> NoOpClientResearchExecutor.INSTANCE);

    assertSame(NoOpClientResearchExecutor.INSTANCE, selected);
  }

  @Test
  void createExecutorWithoutBaritoneRuntimeReturnsNoOp() {
    // Headless test runtime: Fabric Loader/Baritone are not available, so this must not throw.
    ClientResearchExecutor executor = BaritoneClientIntegration.createExecutor(null);

    assertInstanceOf(NoOpClientResearchExecutor.class, executor);
  }

  @Test
  void isBaritoneLoadedIsGracefulWithoutFabricRuntime() {
    assertFalse(BaritoneClientIntegration.isBaritoneLoaded());
  }

  @Test
  void probeReportsModAbsentWithoutBaritoneRuntime() {
    BaritoneClientIntegration.Availability availability = BaritoneClientIntegration.probe();

    assertFalse(availability.available);
    assertEquals(BaritoneClientIntegration.Reason.MOD_ABSENT, availability.reason);
    assertFalse(availability.detail.isBlank());
  }

  @Test
  void probeNeverClaimsAvailabilityFromJarPresenceAlone() {
    // Without Fabric Loader reporting the mod id, availability must be false regardless of any
    // class files that happen to be present.
    assertFalse(BaritoneClientIntegration.probe().available);
  }

  // ---- No-op executor contract ---------------------------------------------------

  @Test
  void noOpExecutorReportsItselfUnavailable() {
    assertFalse(NoOpClientResearchExecutor.INSTANCE.isAvailable(),
        "the no-op executor must never be mistaken for a working operator");
  }

  @Test
  void noOpExecutorIsIdleAndNeverThrows() {
    ClientResearchExecutor executor = NoOpClientResearchExecutor.INSTANCE;

    executor.tick();
    executor.applyObjective(ResearchObjectiveType.GO_TO, BlockPos.ORIGIN, 0, 0, new String[0]);

    assertTrue(executor.isIdle());
    assertTrue(executor.isAtTarget(2.5));
    assertTrue(executor.isBuildComplete());
    assertFalse(executor.isMining());
    assertFalse(executor.isExploring());
    assertFalse(executor.isBuilding());
    assertNotNull(executor.currentTask());
    assertEquals(NoOpClientResearchExecutor.TASK, executor.currentTask());
  }
}
