package com.utdmod.marl.comm;

import java.util.Properties;

/** Independent configuration for skeleton contributions and deterministic coordination. */
public final class SkeletonContributionConfig {
    public static final String KEY_ENABLED = "marl_skeleton_contribution_enabled";
    public static final String KEY_TTL_TICKS = "marl_skeleton_contribution_ttl_ticks";
    public static final String KEY_DECAY_FACTOR = "marl_skeleton_contribution_decay_factor";
    public static final String KEY_IMPULSE_SCALE = "marl_skeleton_contribution_impulse_scale";
    public static final String KEY_COOLDOWN_TICKS = "marl_skeleton_contribution_cooldown_ticks";
    public static final String KEY_PROPAGATION_ENABLED = "marl_skeleton_contribution_propagation_enabled";
    public static final String KEY_PROPAGATION_HOPS = "marl_skeleton_contribution_propagation_hops";
    public static final String KEY_PROPAGATION_DECAY = "marl_skeleton_contribution_propagation_decay";
    public static final String KEY_COORDINATION_ENABLED = "marl_skeleton_coordination_enabled";
    public static final String KEY_COORDINATION_THRESHOLD = "marl_skeleton_coordination_salience_threshold";

    public static final int DEFAULT_TTL_TICKS = 100;
    public static final double DEFAULT_DECAY_FACTOR = 0.85;
    public static final double DEFAULT_IMPULSE_SCALE = 0.5;
    public static final int DEFAULT_COOLDOWN_TICKS = 10;
    public static final boolean DEFAULT_PROPAGATION_ENABLED = true;
    public static final int DEFAULT_PROPAGATION_HOPS = 1;
    public static final double DEFAULT_PROPAGATION_DECAY = 0.5;
    public static final boolean DEFAULT_COORDINATION_ENABLED = false;
    public static final double DEFAULT_COORDINATION_THRESHOLD = 0.2;

    public static final int HARD_MAX_TTL_TICKS = 2400;
    public static final int HARD_MAX_COOLDOWN_TICKS = 1200;
    public static final int HARD_MAX_PROPAGATION_HOPS = 4;
    public static final double HARD_MAX_IMPULSE_SCALE = 2.0;

    public static volatile boolean enabled = false;
    public static volatile int ttlTicks = DEFAULT_TTL_TICKS;
    public static volatile double decayFactor = DEFAULT_DECAY_FACTOR;
    public static volatile double impulseScale = DEFAULT_IMPULSE_SCALE;
    public static volatile int cooldownTicks = DEFAULT_COOLDOWN_TICKS;
    public static volatile boolean propagationEnabled = DEFAULT_PROPAGATION_ENABLED;
    public static volatile int propagationMaxHops = DEFAULT_PROPAGATION_HOPS;
    public static volatile double propagationDecay = DEFAULT_PROPAGATION_DECAY;
    public static volatile boolean coordinationEnabled = DEFAULT_COORDINATION_ENABLED;
    public static volatile double coordinationThreshold = DEFAULT_COORDINATION_THRESHOLD;

    private SkeletonContributionConfig() {}

    public static void load(Properties props) {
        if (props == null) return;
        enabled = Boolean.parseBoolean(props.getProperty(KEY_ENABLED, "false"));
        ttlTicks = parseBoundedInt(props.getProperty(KEY_TTL_TICKS), DEFAULT_TTL_TICKS,
            5, HARD_MAX_TTL_TICKS);
        decayFactor = parseBoundedDouble(props.getProperty(KEY_DECAY_FACTOR),
            DEFAULT_DECAY_FACTOR, 0.05, 1.0);
        impulseScale = parseBoundedDouble(props.getProperty(KEY_IMPULSE_SCALE),
            DEFAULT_IMPULSE_SCALE, 0.0, HARD_MAX_IMPULSE_SCALE);
        cooldownTicks = parseBoundedInt(props.getProperty(KEY_COOLDOWN_TICKS),
            DEFAULT_COOLDOWN_TICKS, 0, HARD_MAX_COOLDOWN_TICKS);
        propagationEnabled = Boolean.parseBoolean(
            props.getProperty(KEY_PROPAGATION_ENABLED, "true"));
        propagationMaxHops = parseBoundedInt(props.getProperty(KEY_PROPAGATION_HOPS),
            DEFAULT_PROPAGATION_HOPS, 0, HARD_MAX_PROPAGATION_HOPS);
        propagationDecay = parseBoundedDouble(props.getProperty(KEY_PROPAGATION_DECAY),
            DEFAULT_PROPAGATION_DECAY, 0.05, 1.0);
        coordinationEnabled = Boolean.parseBoolean(
            props.getProperty(KEY_COORDINATION_ENABLED, "false"));
        coordinationThreshold = parseBoundedDouble(props.getProperty(KEY_COORDINATION_THRESHOLD),
            DEFAULT_COORDINATION_THRESHOLD, 0.0, 100.0);
    }

    /** Deterministic bounded disturbance magnitude for a contribution kind. */
    public static double disturbanceMagnitude(ContributionKind kind, double magnitude) {
        if (kind == null || !Double.isFinite(magnitude) || magnitude <= 0.0) return 0.0;
        double clamped = Math.min(1.0, magnitude);
        double scaled = kind.disturbanceWeight() * clamped * impulseScale;
        return Math.max(0.0, Math.min(2.0, scaled));
    }

    private static double parseBoundedDouble(String raw, double fallback, double min, double max) {
        if (raw == null) return fallback;
        try {
            double v = Double.parseDouble(raw.trim());
            if (!Double.isFinite(v) || v < min || v > max) return fallback;
            return v;
        } catch (NumberFormatException ignored) {
            return fallback;
        }
    }

    private static int parseBoundedInt(String raw, int fallback, int min, int max) {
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
    public static void setCoordinationEnabled(boolean value) { coordinationEnabled = value; }
    public static void setPropagationEnabled(boolean value) { propagationEnabled = value; }
    public static void setPropagationMaxHops(int value) { propagationMaxHops = Math.max(0, value); }
    public static void setPropagationDecay(double value) { propagationDecay = value; }
    public static void setTtlTicks(int value) { ttlTicks = Math.max(1, value); }
    public static void setDecayFactor(double value) { decayFactor = value; }
    public static void setImpulseScale(double value) { impulseScale = Math.max(0.0, value); }
    public static void setCooldownTicks(int value) { cooldownTicks = Math.max(0, value); }
    public static void setCoordinationThreshold(double value) { coordinationThreshold = value; }

    public static void reset() {
        enabled = false;
        ttlTicks = DEFAULT_TTL_TICKS;
        decayFactor = DEFAULT_DECAY_FACTOR;
        impulseScale = DEFAULT_IMPULSE_SCALE;
        cooldownTicks = DEFAULT_COOLDOWN_TICKS;
        propagationEnabled = DEFAULT_PROPAGATION_ENABLED;
        propagationMaxHops = DEFAULT_PROPAGATION_HOPS;
        propagationDecay = DEFAULT_PROPAGATION_DECAY;
        coordinationEnabled = DEFAULT_COORDINATION_ENABLED;
        coordinationThreshold = DEFAULT_COORDINATION_THRESHOLD;
    }
}
