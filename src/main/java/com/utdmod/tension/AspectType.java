package com.utdmod.tension;

/**
 * Provisional multi-aspect channels for the field contract (Stage C).
 *
 * <p>Taxonomy is namespaced history classification, not gameplay outcome.
 * Legacy 2-slot precursor maps as:
 * {@link #EXTRACTIVE} → industrial / extraction;
 * {@link #COMBATIVE} → entropic / destabilizing violence.
 */
public enum AspectType {
    /** Industrial / extractive activity (mining, quarry, machinery). Legacy NBT key: {@code extractive}. */
    EXTRACTIVE(0, 0.001, "industrial", "extractive"),
    /** Entropic / combative disturbance. Legacy NBT key: {@code combative}. */
    COMBATIVE(1, 0.002, "entropic", "combative"),
    THERMAL(2, 0.0015, "thermal", "thermal"),
    ARCANE(3, 0.001, "arcane", "arcane"),
    BIOLOGICAL(4, 0.001, "biological", "biological"),
    HYDROLOGICAL(5, 0.0012, "hydrological", "hydrological");

    public final int index;
    public final double defaultDecayRate;
    /** Stable contract id (industrial, entropic, …). */
    public final String contractId;
    /** NBT / persistence key (includes legacy extractive/combative). */
    public final String nbtKey;

    public static final int COUNT = 6;
    public static final byte NBT_VERSION = 2;

    AspectType(int index, double defaultDecayRate, String contractId, String nbtKey) {
        this.index = index;
        this.defaultDecayRate = defaultDecayRate;
        this.contractId = contractId;
        this.nbtKey = nbtKey;
    }

    /** Resolve by contract id or legacy NBT key; unknown → null. */
    public static AspectType fromId(String id) {
        if (id == null || id.isEmpty()) {
            return null;
        }
        String key = id.trim().toLowerCase();
        for (AspectType a : values()) {
            if (a.contractId.equals(key) || a.nbtKey.equals(key) || a.name().equalsIgnoreCase(key)) {
                return a;
            }
        }
        return null;
    }
}
