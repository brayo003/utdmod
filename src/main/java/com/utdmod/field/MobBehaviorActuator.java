package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.mob.MobConditioningService;
import net.minecraft.server.world.ServerWorld;

/**
 * Field-actuator entry point for General Mobs conditioning.
 *
 * <p>This class is intentionally a thin adapter. All conditioning logic lives in the dedicated
 * conditioning layer ({@link com.utdmod.mob.MobConditioningEngine} /
 * {@link MobConditioningService}); this adapter only preserves the actuator contract — the
 * {@code "mob_behavior"} registry key and the {@link ActuatorOutcome} semantics — so the existing
 * runtime registration and execution path ({@link FieldActuatorRegistry#initialize()} →
 * {@link FieldActuatorRegistry#actuateAll}) is unchanged and still reachable.
 *
 * <p><b>Repair note (Phase 1).</b> The previous implementation conditioned every mob
 * unconditionally, cleared and injected vanilla targets ({@code setTarget(null)} /
 * {@code setTarget(nearestPlayer)}), rewrote navigation on every pass with no hysteresis, and
 * never removed its stress modifiers. The General Mobs conditioning requirements forbid all of
 * those, so this integration path was repaired to delegate to the bounded, hysteresis-driven
 * conditioning service. Vanilla AI remains authoritative; the layer only applies bounded
 * attribute modifiers (with explicit removal on recovery) and an edge-triggered navigation
 * preference that never overrides an in-progress vanilla path.
 *
 * <p>When {@code mob_conditioning_enabled} is {@code false} (the conservative default) the
 * service performs no work, so vanilla mob behaviour is preserved exactly.
 */
public final class MobBehaviorActuator implements FieldActuator {

  @Override
  public ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
    if (world == null || interpretation == null || interpretation.semantics == null) {
      return ActuatorOutcome.THRESHOLD_NOT_MET;
    }
    return MobConditioningService.conditionChunk(world, interpretation);
  }

  @Override
  public String getId() {
    return "mob_behavior";
  }
}
