package com.utdmod.marl.taskd;

import java.util.LinkedHashMap;
import java.util.Map;

/** Logged input/output of one independent Task D receiver decision. */
public final class TaskDDecision {
    private final String experimentId;
    private final String controllerId;
    private final TaskDRole receiverRole;
    private final String receiverId;
    private final String modelId;
    private final String modelVersion;
    private final TaskDObservation observation;
    private final double[] logits;
    private final double[] probabilities;
    private final int requestedAction;
    private final int effectiveAction;
    private final String actionName;
    private final boolean actionValid;
    private final long decisionTick;

    public TaskDDecision(String experimentId, String controllerId, TaskDRole receiverRole,
                         String receiverId, String modelId, String modelVersion,
                         TaskDObservation observation, double[] logits, double[] probabilities,
                         int requestedAction, int effectiveAction, String actionName,
                         boolean actionValid, long decisionTick) {
        this.experimentId = experimentId;
        this.controllerId = controllerId;
        this.receiverRole = receiverRole;
        this.receiverId = receiverId;
        this.modelId = modelId;
        this.modelVersion = modelVersion;
        this.observation = observation;
        this.logits = logits == null ? new double[0] : logits.clone();
        this.probabilities = probabilities == null ? new double[0] : probabilities.clone();
        this.requestedAction = requestedAction;
        this.effectiveAction = effectiveAction;
        this.actionName = actionName;
        this.actionValid = actionValid;
        this.decisionTick = decisionTick;
    }

    public String experimentId() { return experimentId; }
    public String controllerId() { return controllerId; }
    public TaskDRole receiverRole() { return receiverRole; }
    public String receiverId() { return receiverId; }
    public String modelId() { return modelId; }
    public String modelVersion() { return modelVersion; }
    public TaskDObservation observation() { return observation; }
    public double[] logits() { return logits.clone(); }
    public double[] probabilities() { return probabilities.clone(); }
    public int requestedAction() { return requestedAction; }
    public int effectiveAction() { return effectiveAction; }
    public String actionName() { return actionName; }
    public boolean actionValid() { return actionValid; }
    public long decisionTick() { return decisionTick; }

    public Map<String, Object> toMap() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("experiment_id", experimentId);
        m.put("controller_id", controllerId);
        m.put("receiver_role", receiverRole.name());
        m.put("receiver_id", receiverId);
        m.put("model_id", modelId);
        m.put("model_version", modelVersion);
        m.put("decision_tick", decisionTick);
        m.put("observation", observation.toMap());
        m.put("logits", logits.clone());
        m.put("probabilities", probabilities.clone());
        m.put("requested_action", requestedAction);
        m.put("effective_action", effectiveAction);
        m.put("action_name", actionName);
        m.put("action_valid", actionValid);
        return m;
    }
}
