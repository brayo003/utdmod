package com.utdmod.entity;

import com.utdmod.marl.taskd.TaskDContributionRecord;
import com.utdmod.marl.taskd.TaskDDecision;
import com.utdmod.marl.taskd.TaskDLiveRuntime;
import com.utdmod.marl.taskd.TaskDObservation;
import com.utdmod.marl.taskd.TaskDPolicyModel;
import com.utdmod.marl.taskd.TaskDReceiverController;
import com.utdmod.marl.taskd.TaskDRole;
import com.utdmod.marl.taskd.TaskDSubstrateContributionService;
import com.utdmod.marl.taskd.TaskDTelemetry;
import net.minecraft.entity.EntityType;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

/** Actual Minecraft A1 entity with its own frozen relay policy and substrate contribution path. */
public final class TaskDRelayEntity extends TaskDAgentEntity {
    private transient TaskDReceiverController controller;

    public TaskDRelayEntity(EntityType<? extends TaskDRelayEntity> type, World world) {
        super(type, world);
    }

    @Override public TaskDRole taskRole() { return TaskDRole.RELAY; }

    public TaskDDecision infer(TaskDObservation observation, long serverTick) {
        return controller().decide(getUuidAsString(), observation, serverTick, trialId(), getBlockPos());
    }

    public TaskDSubstrateContributionService.ContributionReport contribute(
            String operationId, TaskDLiveRuntime runtime, ChunkPos target, int count,
            boolean contributionEnabled) {
        if (getWorld().isClient || runtime == null || !claimOperation(operationId)) return null;
        TaskDSubstrateContributionService.ContributionReport report =
            TaskDSubstrateContributionService.contribute(runtime.data(), getUuidAsString(),
                taskRole(), target, count, runtime.tick(), contributionEnabled);
        for (TaskDContributionRecord record : report.records()) {
            TaskDTelemetry.getInstance().recordContribution(record, trialId(), getUuidAsString(), getBlockPos());
        }
        return report;
    }

    private TaskDReceiverController controller() {
        if (controller == null) {
            TaskDPolicyModel model = TaskDPolicyModel.loadBundled(
                com.utdmod.marl.taskd.TaskDConfig.policySeed, TaskDRole.RELAY);
            controller = new TaskDReceiverController(experimentId(),
                "taskd-relay-" + getUuidAsString(), TaskDRole.RELAY, model, TaskDTelemetry.getInstance());
            setModelIdentity(model.policyId());
        }
        return controller;
    }
}
