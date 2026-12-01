package com.utdmod.client;

public final class RegionHudConfig {
    private RegionHudConfig() {}

    /**
     * Compact region status line. Phase 9.1 (G-11): enabled by default so a formed region is
     * visible without a debug key; the line still appears even when this is false, as
     * "Region formed". Toggled with H together with the detailed view.
     */
    public static volatile boolean SHOW_REGION_HUD = true;

    /**
     * Research/metrics overlay (counters, substrate depth, modal intensities, full region
     * metadata). Phase 9.1 (G-18): hidden by default to keep normal play uncluttered.
     */
    public static volatile boolean SHOW_DETAILED_HUD = false;
}
