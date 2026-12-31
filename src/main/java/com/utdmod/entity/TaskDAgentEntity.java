package com.utdmod.entity;

import com.utdmod.marl.taskd.TaskDConfig;
import com.utdmod.marl.taskd.TaskDRole;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.text.Text;
import net.minecraft.world.World;
import net.minecraft.util.math.BlockPos;

import java.util.Collections;
import java.util.LinkedHashSet;
import java.util.Set;

/** Persistent, server-authoritative identity shared by the three independent Task D agents. */
public abstract class TaskDAgentEntity extends Entity {
    private String experimentId = TaskDConfig.DEFAULT_EXPERIMENT_ID;
    private String trialId = "";
    private String conditionId = "";
    private BlockPos assignedPosition;
    private String modelIdentity = "";
    private final Set<String> completedOperations = new LinkedHashSet<>();
    private boolean persistedRoleValid = true;

    protected TaskDAgentEntity(EntityType<? extends Entity> type, World world) {
        super(type, world);
        setCustomName(Text.literal("UTD Task D " + taskRole().name()));
        setCustomNameVisible(true);
    }

    public abstract TaskDRole taskRole();

    public String experimentId() { return experimentId; }
    public String trialId() { return trialId; }
    public String conditionId() { return conditionId; }
    public BlockPos assignedPosition() { return assignedPosition; }
    public String modelIdentity() { return modelIdentity; }
    public boolean persistedRoleValid() { return persistedRoleValid; }
    public Set<String> completedOperations() {
        return Collections.unmodifiableSet(new LinkedHashSet<>(completedOperations));
    }

    public void assign(String experimentId, String trialId, BlockPos assignedPosition) {
        assign(experimentId, trialId, "", assignedPosition);
    }

    public void assign(String experimentId, String trialId, String conditionId,
                       BlockPos assignedPosition) {
        if (!persistedRoleValid) throw new IllegalStateException("saved Task D role does not match entity type");
        if (experimentId == null || experimentId.isBlank()) {
            throw new IllegalArgumentException("experiment id must be non-blank");
        }
        if (trialId == null || trialId.isBlank()) {
            throw new IllegalArgumentException("trial id must be non-blank");
        }
        if (!conditionId.isBlank() && !com.utdmod.marl.taskd.TaskDContract.isValidCondition(conditionId)) {
            throw new IllegalArgumentException("condition is not in the corrected Task D contract: " + conditionId);
        }
        if (assignedPosition == null) throw new IllegalArgumentException("assigned position is required");
        this.experimentId = experimentId;
        this.trialId = trialId;
        this.conditionId = conditionId == null ? "" : conditionId;
        this.assignedPosition = assignedPosition.toImmutable();
    }

    public void setModelIdentity(String modelIdentity) {
        this.modelIdentity = modelIdentity == null ? "" : modelIdentity;
    }

    /** Claims a stable operation key before a side effect, preventing replay after entity reload. */
    protected boolean claimOperation(String operationId) {
        if (!persistedRoleValid || operationId == null || operationId.isBlank()) return false;
        return completedOperations.add(operationId);
    }

    @Override
    protected void initDataTracker() { }

    @Override
    protected void readCustomDataFromNbt(NbtCompound nbt) {
        experimentId = nbt.getString("TaskDExperimentId");
        trialId = nbt.getString("TaskDTrialId");
        conditionId = nbt.getString("TaskDConditionId");
        modelIdentity = nbt.getString("TaskDModelIdentity");
        persistedRoleValid = nbt.contains("TaskDRole")
            && taskRole().name().equals(nbt.getString("TaskDRole"));
        if (nbt.contains("TaskDAssignedX") && nbt.contains("TaskDAssignedY")
                && nbt.contains("TaskDAssignedZ")) {
            assignedPosition = new BlockPos(nbt.getInt("TaskDAssignedX"),
                nbt.getInt("TaskDAssignedY"), nbt.getInt("TaskDAssignedZ"));
        } else {
            assignedPosition = null;
        }
        completedOperations.clear();
        NbtList operations = nbt.getList("TaskDCompletedOperations", NbtCompound.STRING_TYPE);
        for (int i = 0; i < operations.size(); i++) completedOperations.add(operations.getString(i));
    }

    @Override
    protected void writeCustomDataToNbt(NbtCompound nbt) {
        nbt.putString("TaskDRole", taskRole().name());
        nbt.putString("TaskDExperimentId", experimentId);
        nbt.putString("TaskDTrialId", trialId);
        nbt.putString("TaskDConditionId", conditionId);
        nbt.putString("TaskDModelIdentity", modelIdentity);
        if (assignedPosition != null) {
            nbt.putInt("TaskDAssignedX", assignedPosition.getX());
            nbt.putInt("TaskDAssignedY", assignedPosition.getY());
            nbt.putInt("TaskDAssignedZ", assignedPosition.getZ());
        }
        NbtList operations = new NbtList();
        for (String operation : completedOperations) operations.add(net.minecraft.nbt.NbtString.of(operation));
        nbt.put("TaskDCompletedOperations", operations);
    }
}
