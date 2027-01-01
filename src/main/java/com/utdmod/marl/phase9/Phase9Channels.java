package com.utdmod.marl.phase9;

/** Immutable selection of observable Phase 9 channels for a single observation sample. */
public record Phase9Channels(boolean ordinaryEnabled, boolean substrateEnabled,
                             boolean ledgerEnabled) {
    public static final Phase9Channels FULL = new Phase9Channels(true, true, true);
    public static final Phase9Channels ORDINARY_ONLY = new Phase9Channels(true, false, false);
    public static final Phase9Channels LEDGER_ONLY = new Phase9Channels(true, false, true);
    public static final Phase9Channels SUBSTRATE_ONLY = new Phase9Channels(true, true, false);

    public String label() {
        if (ordinaryEnabled && substrateEnabled && ledgerEnabled) return "full";
        if (ordinaryEnabled && !substrateEnabled && !ledgerEnabled) return "ordinary_only";
        if (ordinaryEnabled && !substrateEnabled && ledgerEnabled) return "ledger_only";
        if (ordinaryEnabled && substrateEnabled && !ledgerEnabled) return "substrate_only";
        if (!ordinaryEnabled && substrateEnabled && ledgerEnabled) return "no_ordinary";
        return "custom(" + (ordinaryEnabled ? 1 : 0) + "," + (substrateEnabled ? 1 : 0)
            + "," + (ledgerEnabled ? 1 : 0) + ")";
    }
}
