package com.utdmod.marl;

import java.util.Properties;

/** Independent, conservative configuration for the MARL skeleton controller. */
public final class MarlSkeletonConfig {
    public static final String KEY_ENABLED = "marl_skeleton_controller_enabled";
    public static final String KEY_DECISION_COOLDOWN = "marl_skeleton_decision_cooldown_ticks";
    public static final String KEY_MAX_ENTITIES = "marl_skeleton_max_entities_per_chunk";
    public static final String KEY_POLICY_MODE = "marl_skeleton_policy_mode";
    public static final String MODE_RECOVERED = "recovered";
    public static final String MODE_PHASE2 = "phase2";
    public static final String MODE_PHASE9 = "phase9";
    public static final String MODE_PHASE10 = "phase10";

    public static volatile boolean enabled = false;
    public static volatile String policyMode = MODE_RECOVERED;
    public static volatile int decisionCooldownTicks = SkeletonActionContract.DEFAULT_DECISION_COOLDOWN_TICKS;
    public static volatile int maxEntitiesPerChunk = 8;

    private MarlSkeletonConfig() {}

    public static void load(Properties props) {
        if (props == null) return;
        enabled = Boolean.parseBoolean(props.getProperty(KEY_ENABLED, "false"));
        decisionCooldownTicks = parseNonNegativeInt(
            props.getProperty(KEY_DECISION_COOLDOWN),
            SkeletonActionContract.DEFAULT_DECISION_COOLDOWN_TICKS, 0, 200);
        maxEntitiesPerChunk = parseNonNegativeInt(
            props.getProperty(KEY_MAX_ENTITIES), 8, 1, 256);
        policyMode = parseMode(props.getProperty(KEY_POLICY_MODE), MODE_RECOVERED);
    }

    public static String parseMode(String raw, String fallback) {
        if (raw == null) return fallback;
        String value = raw.trim().toLowerCase(java.util.Locale.ROOT);
        if (MODE_PHASE10.equals(value)) return MODE_PHASE10;
        if (MODE_PHASE9.equals(value)) return MODE_PHASE9;
        if (MODE_PHASE10.equals(value)) return MODE_PHASE10;
        if (MODE_PHASE2.equals(value)) return MODE_PHASE2;
        if (MODE_RECOVERED.equals(value)) return MODE_RECOVERED;
        return fallback;
    }

    public static boolean isPhase2Enabled() {
        return MODE_PHASE2.equals(policyMode);
    }

    public static boolean isPhase9Enabled() {
        return MODE_PHASE9.equals(policyMode);
    }

    public static boolean isPhase10Enabled() { return MODE_PHASE10.equals(policyMode); }

    private static int parseNonNegativeInt(String raw, int fallback, int min, int max) {
        if (raw == null) return fallback;
        try {
            int v = Integer.parseInt(raw.trim());
            if (v < min || v > max) return fallback;
            return v;
        } catch (NumberFormatException ignored) {
            return fallback;
        }
    }

    public static void setEnabled(boolean value) { enabled = value; }
    public static void setDecisionCooldownTicks(int value) {
        decisionCooldownTicks = Math.max(0, value);
    }
    public static void setMaxEntitiesPerChunk(int value) {
        maxEntitiesPerChunk = Math.max(1, value);
    }
    public static void setPolicyMode(String value) {
        policyMode = parseMode(value, MODE_RECOVERED);
    }

    public static void reset() {
        enabled = false;
        policyMode = MODE_RECOVERED;
        decisionCooldownTicks = SkeletonActionContract.DEFAULT_DECISION_COOLDOWN_TICKS;
        maxEntitiesPerChunk = 8;
    }
}
