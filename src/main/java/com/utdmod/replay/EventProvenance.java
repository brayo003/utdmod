package com.utdmod.replay;

/**
 * First-class provenance categories for behavioral perturbation research.
 * Validated at fixture load and preserved through replay → result output.
 */
public enum EventProvenance {
    /** Directly measured gameplay or instrumented observation. */
    OBSERVED("observed"),
    /** MineRL (or similar) reward&gt;0 confirmed proxy — not a block-break truth. */
    MINERL_REWARD_CONFIRMED("minerl_reward_confirmed"),
    /** Derived from partial signals with explicit uncertainty. */
    INFERRED("inferred"),
    /** Constructed / transformed schedule (including density interventions). */
    SYNTHETIC("synthetic"),
    /** Emitted from a live UTD session. */
    LIVE_UTD("live_utd");

    public final String id;

    EventProvenance(String id) {
        this.id = id;
    }

    public static EventProvenance fromId(String raw) {
        if (raw == null || raw.isBlank()) {
            return SYNTHETIC;
        }
        String key = raw.trim().toLowerCase();
        for (EventProvenance p : values()) {
            if (p.id.equals(key) || p.name().equalsIgnoreCase(key)) {
                return p;
            }
        }
        throw new IllegalArgumentException("Unknown provenance: " + raw);
    }
}
