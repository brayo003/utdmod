package com.utdmod.mob;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.field.FieldActuator;
import com.utdmod.interpretation.ChunkInterpretation;
import net.minecraft.server.world.ServerWorld;

/** Field-actuator entry point for bounded zombie substrate contribution. */
public final class ZombieSubstrateActuator implements FieldActuator {
    @Override
    public String getId() { return "zombie_substrate_contribution"; }

    @Override
    public ActuatorOutcome actuate(ServerWorld world, ChunkInterpretation interpretation) {
        if (world == null || interpretation == null || interpretation.semantics == null) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        return ZombieSubstrateContributionService.actuateChunk(world, interpretation);
    }
}
