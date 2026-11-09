package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.interpretation.SubstrateSemantics;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.math.Vec3d;

import java.util.List;

/**
 * Village evolution driven by interpreted prosperity, collapse, trade, and settlement intents.
 *
 * <p>D2 correction: This actuator influences villager behavior through breeding age and navigation
 * but does not call restock() directly. Vanilla Minecraft's restock mechanics (workstation-based,
 * daily limits, and cooldown) are preserved. The actuator reports SUCCESS only when it makes
 * observable changes to villager state (breeding age, navigation targets).
 */
public final class VillageActuator implements FieldActuator {

  @Override
  public com.utdmod.experiment.ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
    if (world == null || interpretation == null || interpretation.semantics == null) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }
    if (!SpatialBehaviorHelper.isChunkLoaded(world, interpretation.chunkPos)) {
      return com.utdmod.experiment.ActuatorOutcome.THRESHOLD_NOT_MET;
    }

    ChunkPos chunkPos = interpretation.chunkPos;
    SubstrateSemantics semantics = interpretation.semantics;
    IntentType intent = interpretation.primaryIntent != null ? interpretation.primaryIntent.type : null;

    Box chunkArea = new Box(
        chunkPos.getStartX(), world.getBottomY(), chunkPos.getStartZ(),
        chunkPos.getStartX() + 16, world.getTopY(), chunkPos.getStartZ() + 16);
    List<VillagerEntity> villagers = world.getEntitiesByClass(
        VillagerEntity.class, chunkArea, v -> v.isAlive() && v.getNavigation() != null);

    if (villagers.isEmpty()) return com.utdmod.experiment.ActuatorOutcome.NO_TARGET;
    boolean acted = false;
    for (VillagerEntity villager : villagers) {
      if (actuateVillager(world, villager, interpretation, semantics, intent)) {
        acted = true;
      }
    }
    return acted ? com.utdmod.experiment.ActuatorOutcome.SUCCESS
                 : com.utdmod.experiment.ActuatorOutcome.NO_CHANGE;
  }

  private boolean actuateVillager(ServerWorld world, VillagerEntity villager, ChunkInterpretation interpretation,
                               SubstrateSemantics semantics, IntentType intent) {
    boolean changed = false;
    if (intent == IntentType.COLLAPSE || semantics.collapseTendency > 0.7) {
      villager.setBreedingAge(6000);
      villager.getNavigation().stop();
      changed = true;
      ExperimentLogger.logActuatorDecision(world.getTime(), world, interpretation.chunkPos, getId(),
          interpretation.substrate, "VILLAGE_COLLAPSE", "collapse tendency",
          "breeding paused; hold position", "", null, 0L, ActuatorOutcome.SUCCESS);
      return changed;
    }
    if (intent == IntentType.RECOVER || semantics.recoveryState > 0.6) {
      if (villager.getBreedingAge() > 0) {
        villager.setBreedingAge(Math.max(0, villager.getBreedingAge() - 200));
        changed = true;
      }
    }
    if (intent == IntentType.CREATE_SETTLEMENT || semantics.settlementTendency > 0.55) {
      if (villager.getBreedingAge() > 0) {
        villager.setBreedingAge(0);
        changed = true;
        ExperimentLogger.logActuatorDecision(world.getTime(), world, interpretation.chunkPos, getId(),
            interpretation.substrate, "SETTLEMENT_GROWTH", "settlement tendency",
            "breeding enabled", "", null, 0L, ActuatorOutcome.SUCCESS);
      }
    }
    if (intent == IntentType.INITIATE_TRADE || semantics.tradeTendency > 0.5) {
      Vec3d tradeTarget = SpatialBehaviorHelper.corridorTarget(world, villager.getPos(), interpretation, 32.0);
      villager.getNavigation().startMovingTo(tradeTarget.x, tradeTarget.y, tradeTarget.z, 0.85);
      changed = true;
      ExperimentLogger.logActuatorDecision(world.getTime(), world, interpretation.chunkPos, getId(),
          interpretation.substrate, "TRADE_ROUTE", "trade tendency",
          "set trade target", "", null, 0L, ActuatorOutcome.SUCCESS);
      return changed;
    }
    if (semantics.migrationPressure > 0.6 && semantics.prosperityPotential < 0.35) {
      villager.setBreedingAge(6000);
      Vec3d migration = SpatialBehaviorHelper.corridorTarget(world, villager.getPos(), interpretation, 28.0);
      villager.getNavigation().startMovingTo(migration.x, migration.y, migration.z, 0.9);
      changed = true;
      return changed;
    }
    if (semantics.ecologicalStress > 0.65) {
      villager.getNavigation().stop();
      changed = true;
      return changed;
    }
    if (semantics.prosperityPotential > 0.45 && semantics.environmentalStability > 0.4) {
      if (villager.getBreedingAge() > 0) {
        villager.setBreedingAge(0);
        changed = true;
      }
    }
    return changed;
  }

  @Override
  public String getId() {
    return "village";
  }
}
