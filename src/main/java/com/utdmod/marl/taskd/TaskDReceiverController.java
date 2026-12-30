package com.utdmod.marl.taskd;

import net.minecraft.util.math.BlockPos;

/**
 * Independent Task D receiver controller (relay A1 or decider A2). Consumes only a verified
 * 10-D TaskDObservation and emits one of the three documented actions. No reference to the
 * producer, substrate internals, skeleton controller, zombie controller or shared memory.
 */
public final class TaskDReceiverController {
    private final TaskDRole receiverRole;
    private final TaskDPolicyModel model;
    private final TaskDTelemetry telemetry;
    private final String controllerId;
    private final String experimentId;

    public TaskDReceiverController(String experimentId, String controllerId,
                                   TaskDRole receiverRole, TaskDPolicyModel model,
                                   TaskDTelemetry telemetry) {
        if (receiverRole == null || !receiverRole.isReceiver()) {
            throw new IllegalArgumentException("Task D receiver controller requires RELAY or DECIDER");
        }
        if (model == null) throw new IllegalArgumentException("frozen receiver model is required");
        this.experimentId = experimentId == null || experimentId.isBlank()
            ? TaskDConfig.experimentId : experimentId;
        this.controllerId = controllerId == null || controllerId.isBlank()
            ? "taskd-" + receiverRole.name().toLowerCase(java.util.Locale.ROOT) + "-controller"
            : controllerId;
        this.receiverRole = receiverRole;
        this.model = model;
        this.telemetry = telemetry == null ? TaskDTelemetry.getInstance() : telemetry;
    }

    public TaskDRole receiverRole() { return receiverRole; }
    public TaskDPolicyModel model() { return model; }
    public String controllerId() { return controllerId; }
    public String experimentId() { return experimentId; }

    public TaskDDecision decide(String receiverId, TaskDObservation observation, long decisionTick) {
        return decide(receiverId, observation, decisionTick, null, null);
    }

    public TaskDDecision decide(String receiverId, TaskDObservation observation, long decisionTick,
                                String trialId, BlockPos worldPosition) {
        if (receiverId == null || receiverId.isBlank()) receiverId = receiverRole.agentId();
        if (observation == null) {
            throw new TaskDObservationUnavailableException(
                TaskDObservationUnavailableException.Reason.NULL_DATA, receiverId,
                "observation is null");
        }
        if (!TaskDContract.OBS_SCHEMA_ID.equals(observation.schemaId())) {
            throw new TaskDPolicyException("observation schema mismatch: " + observation.schemaId());
        }
        if (observation.receiverRole() != receiverRole) {
            throw new TaskDPolicyException("observation role mismatch: expected "
                + receiverRole + ", got " + observation.receiverRole());
        }
        if (observation.receiverId() == null || !observation.receiverId().equals(receiverId)) {
            throw new TaskDPolicyException("observation receiver identity mismatch");
        }
        TaskDPolicyOutput output = model.infer(observation.features());
        int requested = output.greedyAction();
        String[] names = receiverRole.actionNames();
        boolean valid = requested >= 0 && requested < names.length;
        int effective = valid ? requested : 0;
        TaskDDecision decision = new TaskDDecision(experimentId, controllerId, receiverRole,
            receiverId, output.modelId(), output.modelVersion(), observation, output.logits(),
            output.probabilities(), requested, effective, names[effective], valid, decisionTick);
        if (trialId == null || trialId.isBlank()) telemetry.recordDecision(decision);
        else telemetry.recordDecision(decision, trialId, worldPosition);
        return decision;
    }
}
