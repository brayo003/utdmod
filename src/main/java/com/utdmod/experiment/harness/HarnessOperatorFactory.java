package com.utdmod.experiment.harness;

import com.utdmod.research.agent.RemoteResearchController;
import com.utdmod.research.agent.ResearchAgentController;
import com.utdmod.research.player.ResearchPlayerPersistence;
import com.utdmod.research.player.ResearchPlayerRegistry;
import com.utdmod.research.player.ResearchPlayerSnapshot;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

/**
 * Resolves the intervention operator for a world.
 *
 * <p>Returns a {@link ResearchAgentController} when a spawned research player exists, otherwise
 * {@code null} so the caller can fall back to {@link NoOpHarnessInterventionRunner}. The returned
 * controller is the Baritone-optional server-side facade — no Baritone type is referenced here.
 */
public final class HarnessOperatorFactory {

  private HarnessOperatorFactory() {}

  public static ResearchAgentController controllerFor(ServerWorld world) {
    try {
      if (world == null) {
        return null;
      }
      ServerPlayerEntity bot = ResearchPlayerRegistry.get(world);
      if (bot == null) {
        return null;
      }
      ResearchPlayerSnapshot snapshot =
          ResearchPlayerPersistence.get(world, bot.getUuid()).snapshot();
      if (snapshot == null || !snapshot.spawned) {
        return null;
      }
      return new RemoteResearchController(world, bot, snapshot);
    } catch (Throwable t) {
      return null;
    }
  }
}
