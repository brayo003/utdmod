package com.utdmod.marl.phase10;

import com.utdmod.marl.phase9.Phase9Channels;
import java.util.Properties;

/** Independent Phase 10 channel and model-path configuration. */
public final class Phase10ObservationConfig {
    public static final String KEY_ORDINARY_ENABLED = "marl_phase10_ordinary_channels_enabled";
    public static final String KEY_SUBSTRATE_ENABLED = "marl_phase10_substrate_channels_enabled";
    public static final String KEY_LEDGER_ENABLED = "marl_phase10_ledger_channels_enabled";
    public static final String KEY_MODEL_PATH = "marl_phase10_model_path";
    public static final String KEY_MODEL_SHA256 = "marl_phase10_model_sha256";
    public static volatile boolean ordinaryEnabled = true;
    public static volatile boolean substrateEnabled = true;
    public static volatile boolean ledgerEnabled = true;
    public static volatile String modelPath = "";
    public static volatile String modelSha256 = "";

    private Phase10ObservationConfig() {}

    public static void load(Properties p) {
        if (p == null) return;
        ordinaryEnabled = Boolean.parseBoolean(p.getProperty(KEY_ORDINARY_ENABLED, "true"));
        substrateEnabled = Boolean.parseBoolean(p.getProperty(KEY_SUBSTRATE_ENABLED, "true"));
        ledgerEnabled = Boolean.parseBoolean(p.getProperty(KEY_LEDGER_ENABLED, "true"));
        modelPath = p.getProperty(KEY_MODEL_PATH, "").trim();
        modelSha256 = p.getProperty(KEY_MODEL_SHA256, "").trim().toLowerCase(java.util.Locale.ROOT);
    }

    public static Phase9Channels channels() {
        return new Phase9Channels(ordinaryEnabled, substrateEnabled, ledgerEnabled);
    }

    public static void reset() {
        ordinaryEnabled = true;
        substrateEnabled = true;
        ledgerEnabled = true;
        modelPath = "";
        modelSha256 = "";
    }
}
