package com.utdmod.mob;

import java.util.Properties;

/** Independent, conservative configuration for bounded zombie activity contribution. */
public final class ZombieSubstrateContributionConfig {
    public static final String KEY_ENABLED = "zombie_substrate_contribution_enabled";
    public static final String KEY_PER_ZOMBIE = "zombie_substrate_impulse_per_zombie";
    public static final String KEY_MAX_ZOMBIES = "zombie_substrate_max_zombies_per_chunk";
    public static final String KEY_MAX_IMPULSE = "zombie_substrate_max_impulse_per_chunk";
    public static final String KEY_COOLDOWN = "zombie_substrate_cooldown_ticks";

    public static final double DEFAULT_PER_ZOMBIE = 0.001;
    public static final int DEFAULT_MAX_ZOMBIES = 8;
    public static final double DEFAULT_MAX_IMPULSE = 0.008;
    public static final int DEFAULT_COOLDOWN_TICKS = 5;
    public static final double HARD_MAX_PER_ZOMBIE = 0.05;
    public static final double HARD_MAX_CHUNK_IMPULSE = 0.5;
    public static final int HARD_MAX_ZOMBIES = 64;
    public static final int HARD_MAX_COOLDOWN_TICKS = 1200;

    public static volatile boolean enabled = false;
    public static volatile double perZombie = DEFAULT_PER_ZOMBIE;
    public static volatile int maxZombiesPerChunk = DEFAULT_MAX_ZOMBIES;
    public static volatile double maxImpulsePerChunk = DEFAULT_MAX_IMPULSE;
    public static volatile int cooldownTicks = DEFAULT_COOLDOWN_TICKS;

    private ZombieSubstrateContributionConfig() {}

    public static void load(Properties props) {
        if (props == null) return;
        enabled = Boolean.parseBoolean(props.getProperty(KEY_ENABLED, "false"));
        perZombie = parseBoundedDouble(props.getProperty(KEY_PER_ZOMBIE),
            DEFAULT_PER_ZOMBIE, 0.0, HARD_MAX_PER_ZOMBIE);
        maxZombiesPerChunk = parseBoundedInt(props.getProperty(KEY_MAX_ZOMBIES),
            DEFAULT_MAX_ZOMBIES, 1, HARD_MAX_ZOMBIES);
        maxImpulsePerChunk = parseBoundedDouble(props.getProperty(KEY_MAX_IMPULSE),
            DEFAULT_MAX_IMPULSE, 0.0, HARD_MAX_CHUNK_IMPULSE);
        cooldownTicks = parseBoundedInt(props.getProperty(KEY_COOLDOWN),
            DEFAULT_COOLDOWN_TICKS, 0, HARD_MAX_COOLDOWN_TICKS);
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
    public static void setPerZombie(double value) { perZombie = value; }
    public static void setMaxZombiesPerChunk(int value) { maxZombiesPerChunk = value; }
    public static void setMaxImpulsePerChunk(double value) { maxImpulsePerChunk = value; }
    public static void setCooldownTicks(int value) { cooldownTicks = Math.max(0, value); }

    public static void reset() {
        enabled = false;
        perZombie = DEFAULT_PER_ZOMBIE;
        maxZombiesPerChunk = DEFAULT_MAX_ZOMBIES;
        maxImpulsePerChunk = DEFAULT_MAX_IMPULSE;
        cooldownTicks = DEFAULT_COOLDOWN_TICKS;
    }
}
