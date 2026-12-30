package com.utdmod.entity;

import com.utdmod.marl.taskd.TaskDContributionRecord;
import com.utdmod.marl.taskd.TaskDLiveRuntime;
import com.utdmod.marl.taskd.TaskDRole;
import com.utdmod.marl.taskd.TaskDSubstrateContributionService;
import com.utdmod.marl.taskd.TaskDTelemetry;
import net.minecraft.entity.EntityType;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;

/** Actual Minecraft A0 entity. It contributes only through the authoritative Task D service. */
public final class TaskDProducerEntity extends TaskDAgentEntity {
    public TaskDProducerEntity(EntityType<? extends TaskDProducerEntity> type, World world) {
        super(type, world);
    }

    @Override public TaskDRole taskRole() { return TaskDRole.PRODUCER; }

    public TaskDSubstrateContributionService.ContributionReport contribute(
            String operationId, TaskDLiveRuntime runtime, ChunkPos target, int count,
            boolean contributionEnabled) {
        if (getWorld().isClient || runtime == null || !claimOperation(operationId)) return null;
        TaskDSubstrateContributionService.ContributionReport report =
            TaskDSubstrateContributionService.contribute(runtime.data(), getUuidAsString(),
                taskRole(), target, count, runtime.tick(), contributionEnabled);
        record(report);
        return report;
    }

    private void record(TaskDSubstrateContributionService.ContributionReport report) {
        for (TaskDContributionRecord record : report.records()) {
            TaskDTelemetry.getInstance().recordContribution(record, trialId(), getUuidAsString(), getBlockPos());
        }
    }
}
