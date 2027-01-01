package com.utdmod.marl.comm;

/**
 * Versioned skeleton contribution categories. Category identifiers are part of the
 * Phase 8 contribution ledger contract and must not be renumbered.
 *
 * <p>Each category maps deterministically to a bounded disturbance impulse weight used
 * when the contribution is processed through the authoritative substrate sink. The
 * mapping is intentionally explicit and inspectable rather than reusing an arbitrary
 * subset of the 32 substrate dimensions.
 */
public enum ContributionKind {
    THREAT_DETECTED(0, 0.20),
    TARGET_INFORMATION(1, 0.10),
    ENGAGEMENT_ACTIVE(2, 0.30),
    LOCAL_DANGER(3, 0.35),
    ENGAGEMENT_RELEASED(4, 0.05);

    private final int id;
    private final double disturbanceWeight;

    ContributionKind(int id, double disturbanceWeight) {
        this.id = id;
        this.disturbanceWeight = disturbanceWeight;
    }

    public int id() { return id; }

    /** Relative disturbance weight for this category (bounded 0..1). */
    public double disturbanceWeight() { return disturbanceWeight; }

    public static ContributionKind fromId(int id) {
        for (ContributionKind kind : values()) {
            if (kind.id == id) return kind;
        }
        throw new IllegalArgumentException("unknown skeleton contribution kind id: " + id);
    }

    public static ContributionKind parse(String raw) {
        if (raw == null) return null;
        String normalized = raw.trim().toUpperCase(java.util.Locale.ROOT);
        for (ContributionKind kind : values()) {
            if (kind.name().equals(normalized)) return kind;
        }
        return null;
    }
}
