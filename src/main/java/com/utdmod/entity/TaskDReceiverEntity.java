package com.utdmod.entity;

import com.utdmod.marl.taskd.TaskDDecision;
import com.utdmod.marl.taskd.TaskDObservation;
import com.utdmod.marl.taskd.TaskDPolicyModel;
import com.utdmod.marl.taskd.TaskDReceiverController;
import com.utdmod.marl.taskd.TaskDRole;
import com.utdmod.marl.taskd.TaskDTelemetry;
import com.utdmod.world.taskd.TaskDMinecraftObjective;
import net.minecraft.entity.EntityType;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

/** Actual Minecraft A2 entity. Policy inference is independent of coordinator answer state. */
public final class TaskDReceiverEntity extends TaskDAgentEntity {
    private transient TaskDReceiverController controller;

    public TaskDReceiverEntity(EntityType<? extends TaskDReceiverEntity> type, World world) {
        super(type, world);
    }

    @Override public TaskDRole taskRole() { return TaskDRole.DECIDER; }

    public TaskDDecision infer(TaskDObservation observation, long serverTick) {
        return controller().decide(getUuidAsString(), observation, serverTick, trialId(), getBlockPos());
    }

    public TaskDMinecraftObjective.ActionResult executeChoice(
            TaskDDecision decision, BlockPos target0, BlockPos target1) {
        if (!(getWorld() instanceof ServerWorld serverWorld)) {
            return TaskDMinecraftObjective.ActionResult.unavailable("receiver is not in a server world");
        }
        if (decision == null || decision.receiverRole() != TaskDRole.DECIDER
                || !getUuidAsString().equals(decision.receiverId())) {
            return TaskDMinecraftObjective.ActionResult.unavailable("decision identity does not match receiver");
        }
        String operationId = trialId() + ":A2:objective";
        if (!claimOperation(operationId)) {
            return TaskDMinecraftObjective.ActionResult.unavailable("objective action already executed");
        }
        return TaskDMinecraftObjective.execute(serverWorld, this, decision.effectiveAction(),
            target0, target1);
    }

    private TaskDReceiverController controller() {
        if (controller == null) {
            TaskDPolicyModel model = TaskDPolicyModel.loadBundled(
                com.utdmod.marl.taskd.TaskDConfig.policySeed, TaskDRole.DECIDER);
            controller = new TaskDReceiverController(experimentId(),
                "taskd-decider-" + getUuidAsString(), TaskDRole.DECIDER, model, TaskDTelemetry.getInstance());
            setModelIdentity(model.policyId());
        }
        return controller;
    }
}
