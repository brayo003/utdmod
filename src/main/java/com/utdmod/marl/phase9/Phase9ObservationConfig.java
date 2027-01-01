package com.utdmod.marl.phase9;

import java.util.Properties;

/**
 * Independent Phase 9 observation channel configuration. Channels can be ablated without
 * touching the Phase 2 configuration or the frozen 55-D Phase 2 schema.
 */
public final class Phase9ObservationConfig {
    public static final String KEY_ORDINARY_ENABLED = "marl_phase9_ordinary_channels_enabled";
    public static final String KEY_SUBSTRATE_ENABLED = "marl_phase9_substrate_channels_enabled";
    public static final String KEY_LEDGER_ENABLED = "marl_phase9_ledger_channels_enabled";
    public static final String KEY_MODEL_PATH = "marl_phase9_model_path";

    public static final boolean DEFAULT_ORDINARY_ENABLED = true;
    public static final boolean DEFAULT_SUBSTRATE_ENABLED = true;
    public static final boolean DEFAULT_LEDGER_ENABLED = true;

    public static volatile boolean ordinaryEnabled = DEFAULT_ORDINARY_ENABLED;
    public static volatile boolean substrateEnabled = DEFAULT_SUBSTRATE_ENABLED;
    public static volatile boolean ledgerEnabled = DEFAULT_LEDGER_ENABLED;
    public static volatile String modelPath = "";

    private Phase9ObservationConfig() {}

    public static void load(Properties props) {
        if (props == null) return;
        ordinaryEnabled = Boolean.parseBoolean(props.getProperty(
            KEY_ORDINARY_ENABLED, String.valueOf(DEFAULT_ORDINARY_ENABLED)));
        substrateEnabled = Boolean.parseBoolean(props.getProperty(
            KEY_SUBSTRATE_ENABLED, String.valueOf(DEFAULT_SUBSTRATE_ENABLED)));
        ledgerEnabled = Boolean.parseBoolean(props.getProperty(
            KEY_LEDGER_ENABLED, String.valueOf(DEFAULT_LEDGER_ENABLED)));
        String path = props.getProperty(KEY_MODEL_PATH, "");
        modelPath = path == null ? "" : path.trim();
    }

    public static Phase9Channels channels() {
        return new Phase9Channels(ordinaryEnabled, substrateEnabled, ledgerEnabled);
    }

    public static void reset() {
        ordinaryEnabled = DEFAULT_ORDINARY_ENABLED;
        substrateEnabled = DEFAULT_SUBSTRATE_ENABLED;
        ledgerEnabled = DEFAULT_LEDGER_ENABLED;
        modelPath = "";
    }
}
