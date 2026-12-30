package com.utdmod.marl;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.field.FieldActuator;
import com.utdmod.interpretation.ChunkInterpretation;
import net.minecraft.server.world.ServerWorld;

/** Field-actuator entry point for the separate MARL skeleton controller. */
public final class MarlSkeletonActuator implements FieldActuator {
    @Override
    public String getId() { return "marl_skeleton"; }

    @Override
    public ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
        if (world == null || interpretation == null || interpretation.semantics == null) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        return MarlSkeletonService.actuateChunk(world, interpretation);
    }
}
