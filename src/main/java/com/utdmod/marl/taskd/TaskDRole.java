package com.utdmod.marl.taskd;

/** Explicit experimental roles. Producer A0, relay A1 and decider/receiver A2 are distinct. */
public enum TaskDRole {
    PRODUCER("A0"),
    RELAY("A1"),
    DECIDER("A2");

    private final String agentId;

    TaskDRole(String agentId) {
        this.agentId = agentId;
    }

    public String agentId() { return agentId; }

    public boolean isReceiver() { return this == RELAY || this == DECIDER; }

    public String[] actionNames() {
        if (this == RELAY) return TaskDContract.ACTIONS_RELAY.clone();
        if (this == DECIDER) return TaskDContract.ACTIONS_DECIDER.clone();
        throw new IllegalStateException("producer emits no controller actions");
    }

    public String modelRoleSuffix() {
        if (this == RELAY) return "A1";
        if (this == DECIDER) return "A2";
        throw new IllegalArgumentException("producer has no receiver model");
    }

    public static TaskDRole parse(String raw, TaskDRole fallback) {
        if (raw == null) return fallback;
        String v = raw.trim().toUpperCase(java.util.Locale.ROOT);
        if (v.equals("A0") || v.equals("PRODUCER")) return PRODUCER;
        if (v.equals("A1") || v.equals("RELAY") || v.equals("RECEIVER_RELAY")) return RELAY;
        if (v.equals("A2") || v.equals("DECIDER") || v.equals("RECEIVER_DECIDER")) return DECIDER;
        return fallback;
    }
}
