package com.utdmod.marl.taskd;

import java.util.Properties;

/**
 * Independent Task D experimental configuration. Every activation switch defaults OFF.
 * Uses the existing utd-mod-config.properties convention; no separate config system.
 */
public final class TaskDConfig {
    public static final String KEY_ENABLED = "marl_taskd_enabled";
    public static final String KEY_EXPERIMENT_ID = "marl_taskd_experiment_id";
    public static final String KEY_PRODUCER_ROLE = "marl_taskd_producer_role";
    public static final String KEY_RECEIVER_ROLE = "marl_taskd_receiver_role";
    public static final String KEY_RELAY_PLACEMENT = "marl_taskd_relay_placement";
    public static final String KEY_POLICY_SEED = "marl_taskd_policy_seed";
    public static final String KEY_TELEMETRY_ENABLED = "marl_taskd_telemetry_enabled";
    public static final String KEY_TASK_ACTIVATION = "marl_taskd_task_activation_enabled";

    public static final String DEFAULT_EXPERIMENT_ID = "utd-taskd-experiment-v1";
    public static final TaskDRole DEFAULT_PRODUCER_ROLE = TaskDRole.PRODUCER;
    public static final TaskDRole DEFAULT_RECEIVER_ROLE = TaskDRole.DECIDER;
    public static final String PLACEMENT_CORRECT = "correct";
    public static final String PLACEMENT_WRONG = "wrong";
    public static final int DEFAULT_POLICY_SEED = 4101;
    public static final int MIN_POLICY_SEED = 4101;
    public static final int MAX_POLICY_SEED = 4110;

    public static volatile boolean enabled = false;
    public static volatile String experimentId = DEFAULT_EXPERIMENT_ID;
    public static volatile TaskDRole producerRole = DEFAULT_PRODUCER_ROLE;
    public static volatile TaskDRole receiverRole = DEFAULT_RECEIVER_ROLE;
    public static volatile String relayPlacement = PLACEMENT_CORRECT;
    public static volatile int policySeed = DEFAULT_POLICY_SEED;
    public static volatile boolean telemetryEnabled = false;
    public static volatile boolean taskActivationEnabled = false;

    private TaskDConfig() {}

    public static void load(Properties props) {
        if (props == null) return;
        enabled = Boolean.parseBoolean(props.getProperty(KEY_ENABLED, "false").trim());
        String id = props.getProperty(KEY_EXPERIMENT_ID, DEFAULT_EXPERIMENT_ID).trim();
        experimentId = id.isEmpty() ? DEFAULT_EXPERIMENT_ID : id;
        producerRole = TaskDRole.parse(props.getProperty(KEY_PRODUCER_ROLE), DEFAULT_PRODUCER_ROLE);
        receiverRole = TaskDRole.parse(props.getProperty(KEY_RECEIVER_ROLE), DEFAULT_RECEIVER_ROLE);
        relayPlacement = parsePlacement(props.getProperty(KEY_RELAY_PLACEMENT), PLACEMENT_CORRECT);
        policySeed = parseSeed(props.getProperty(KEY_POLICY_SEED), DEFAULT_POLICY_SEED);
        telemetryEnabled = Boolean.parseBoolean(
            props.getProperty(KEY_TELEMETRY_ENABLED, "false").trim());
        taskActivationEnabled = Boolean.parseBoolean(
            props.getProperty(KEY_TASK_ACTIVATION, "false").trim());
    }

    public static String parsePlacement(String raw, String fallback) {
        if (raw == null) return fallback;
        String v = raw.trim().toLowerCase(java.util.Locale.ROOT);
        if (PLACEMENT_CORRECT.equals(v)) return PLACEMENT_CORRECT;
        if (PLACEMENT_WRONG.equals(v)) return PLACEMENT_WRONG;
        return fallback;
    }

    private static int parseSeed(String raw, int fallback) {
        if (raw == null) return fallback;
        try {
            int v = Integer.parseInt(raw.trim());
            if (v < MIN_POLICY_SEED || v > MAX_POLICY_SEED) return fallback;
            return v;
        } catch (NumberFormatException ignored) {
            return fallback;
        }
    }

    public static void setEnabled(boolean value) { enabled = value; }
    public static void setTaskActivationEnabled(boolean value) { taskActivationEnabled = value; }
    public static void setTelemetryEnabled(boolean value) { telemetryEnabled = value; }
    public static void setRelayPlacement(String value) {
        relayPlacement = parsePlacement(value, PLACEMENT_CORRECT);
    }
    public static void setPolicySeed(int value) {
        policySeed = value < MIN_POLICY_SEED || value > MAX_POLICY_SEED ? DEFAULT_POLICY_SEED : value;
    }
    public static void setProducerRole(TaskDRole role) {
        producerRole = role == null ? DEFAULT_PRODUCER_ROLE : role;
    }
    public static void setReceiverRole(TaskDRole role) {
        receiverRole = role == null ? DEFAULT_RECEIVER_ROLE : role;
    }
    public static void setExperimentId(String id) {
        experimentId = id == null || id.isBlank() ? DEFAULT_EXPERIMENT_ID : id.trim();
    }

    public static void reset() {
        enabled = false;
        experimentId = DEFAULT_EXPERIMENT_ID;
        producerRole = DEFAULT_PRODUCER_ROLE;
        receiverRole = DEFAULT_RECEIVER_ROLE;
        relayPlacement = PLACEMENT_CORRECT;
        policySeed = DEFAULT_POLICY_SEED;
        telemetryEnabled = false;
        taskActivationEnabled = false;
    }
}
