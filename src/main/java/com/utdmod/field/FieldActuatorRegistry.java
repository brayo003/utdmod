package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.core.TensionTraceClock;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.util.HashMap;
import java.util.Map;

/**
 * Registry for all field actuators. Actuators consume interpreted substrate state only.
 */
public final class FieldActuatorRegistry {
  private static final Map<String, FieldActuator> ACTUATORS = new HashMap<>();

  private FieldActuatorRegistry() {}

  public static void register(FieldActuator actuator) {
    ACTUATORS.put(actuator.getId(), actuator);
  }

  public static void actuateAll(ServerWorld world, ChunkInterpretation interpretation) {
    if (world == null || interpretation == null || interpretation.chunkPos == null
        || interpretation.semantics == null || interpretation.substrate == null) {
      return;
    }
    if (!com.utdmod.interpretation.SpatialBehaviorHelper.isChunkLoaded(world, interpretation.chunkPos)) {
      return;
    }
    for (FieldActuator actuator : ACTUATORS.values()) {
      if ("weather".equals(actuator.getId())) {
        continue;
      }
      long startNs = System.nanoTime();
      ActuatorOutcome outcome = ActuatorOutcome.UNKNOWN;
      try {
        outcome = actuator.actuate(world, interpretation);
        if (outcome == null) outcome = ActuatorOutcome.UNKNOWN;
      } catch (Throwable t) {
        outcome = ActuatorOutcome.FAILED;
        com.utdmod.UTDMod.LOGGER.error("[UTD] Actuator {} failed at chunk {},{}: {}",
            actuator.getId(), interpretation.chunkPos.x, interpretation.chunkPos.z, t.toString());
      } finally {
        ExperimentLogger.logActuatorInvocation(
            TensionTraceClock.getServerTick(),
            world,
            interpretation.chunkPos,
            actuator.getId(),
            interpretation.substrate,
            outcome.name(),
            interpretation.primaryIntent != null ? interpretation.primaryIntent.type.name() : "ambient",
            System.nanoTime() - startNs,
            outcome);
        if (outcome != ActuatorOutcome.THRESHOLD_NOT_MET && outcome != ActuatorOutcome.UNKNOWN) {
          com.utdmod.api.UTDEventProvider.emit(
              com.utdmod.api.UTDEvent.actuatorExecuted(
                  world.getRegistryKey().getValue().toString(),
                  com.utdmod.core.TensionTraceClock.getServerTick(),
                  interpretation.chunkPos.x, interpretation.chunkPos.z,
                  actuator.getId(), outcome.name()));
        }
      }
    }
  }

  public static void initialize() {
    ACTUATORS.clear();
    register(new MobBehaviorActuator());
    register(new VillageActuator());
    register(new WeatherActuator());
    register(new ResourceRegenerationActuator());
    register(new ParticleVisualActuator());
    register(new GrassWearActuator());
    register(new SettlementStructureActuator());
    register(new EcologicalVegetationActuator());
    // Phase 1 MARL/skeleton and zombie-contribution actuators. Both are independently
    // disabled by default; registration only makes them reachable on the existing path.
    register(new com.utdmod.marl.MarlSkeletonActuator());
    register(new com.utdmod.mob.ZombieSubstrateActuator());
  }

  /** Immutable view of the registered actuator ids, for reachability evidence. */
  public static java.util.Set<String> registeredIds() {
    return java.util.Collections.unmodifiableSet(new java.util.HashSet<>(ACTUATORS.keySet()));
  }

  /** Registered actuator count, for reachability evidence. */
  public static int registeredCount() {
    return ACTUATORS.size();
  }
}
