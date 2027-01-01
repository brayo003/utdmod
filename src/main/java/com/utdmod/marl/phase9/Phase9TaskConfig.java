package com.utdmod.marl.phase9;

import java.util.Properties;

/** Execution validation interval and optional measurable task-zone config. */
public final class Phase9TaskConfig {
    public static final String KEY_INTERVAL = "marl_phase9_execution_interval_ticks";
    public static final String KEY_GRACE = "marl_phase9_execution_grace_ticks";
    public static final String KEY_TASK_ENABLED = "marl_phase9_task_enabled";
    public static final String KEY_TASK_ID = "marl_phase9_task_id";
    public static final String KEY_ZONE_X = "marl_phase9_task_zone_x";
    public static final String KEY_ZONE_Y = "marl_phase9_task_zone_y";
    public static final String KEY_ZONE_Z = "marl_phase9_task_zone_z";
    public static final String KEY_ZONE_RADIUS = "marl_phase9_task_zone_radius";

    public static volatile int executionIntervalTicks = 10;
    public static volatile int executionGraceTicks = 20;
    public static volatile boolean taskEnabled = false;
    public static volatile String taskId = "phase9_task";
    public static volatile double zoneX = 0.0;
    public static volatile double zoneY = 64.0;
    public static volatile double zoneZ = 0.0;
    public static volatile double zoneRadius = 8.0;

    private Phase9TaskConfig() {}

    public static void load(Properties props) {
        if (props == null) return;
        executionIntervalTicks = parseInt(props.getProperty(KEY_INTERVAL), 10, 1, 400);
        executionGraceTicks = parseInt(props.getProperty(KEY_GRACE), 20, 0, 400);
        taskEnabled = Boolean.parseBoolean(props.getProperty(KEY_TASK_ENABLED, "false"));
        String id = props.getProperty(KEY_TASK_ID, "phase9_task");
        taskId = id == null || id.isBlank() ? "phase9_task" : id.trim();
        zoneX = parseDouble(props.getProperty(KEY_ZONE_X), 0.0);
        zoneY = parseDouble(props.getProperty(KEY_ZONE_Y), 64.0);
        zoneZ = parseDouble(props.getProperty(KEY_ZONE_Z), 0.0);
        zoneRadius = parseDouble(props.getProperty(KEY_ZONE_RADIUS), 8.0);
        if (zoneRadius <= 0.0 || !Double.isFinite(zoneRadius)) zoneRadius = 8.0;
    }

    private static int parseInt(String raw, int fallback, int min, int max) {
        if (raw == null) return fallback;
        try {
            int v = Integer.parseInt(raw.trim());
            return v < min || v > max ? fallback : v;
        } catch (NumberFormatException ignored) {
            return fallback;
        }
    }

    private static double parseDouble(String raw, double fallback) {
        if (raw == null) return fallback;
        try {
            double v = Double.parseDouble(raw.trim());
            return Double.isFinite(v) ? v : fallback;
        } catch (NumberFormatException ignored) {
            return fallback;
        }
    }

    public static void reset() {
        executionIntervalTicks = 10;
        executionGraceTicks = 20;
        taskEnabled = false;
        taskId = "phase9_task";
        zoneX = 0.0;
        zoneY = 64.0;
        zoneZ = 0.0;
        zoneRadius = 8.0;
    }
}
