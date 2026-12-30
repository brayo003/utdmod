package com.utdmod.marl;

/** Minecraft skeleton action contract v1. */
public enum SkeletonAction {
    HOLD(0),
    APPROACH(1),
    RETREAT(2),
    REPOSITION(3),
    AIM(4),
    FIRE(5),
    EVADE(6);

    public static final String SCHEMA_ID = "utd-minecraft-skeleton-action-v1";
    private final int id;

    SkeletonAction(int id) { this.id = id; }
    public int id() { return id; }

    public static SkeletonAction fromId(int id) {
        for (SkeletonAction a : values()) if (a.id == id) return a;
        throw new IllegalArgumentException("unknown skeleton action id: " + id);
    }

    public boolean isMovement() {
        return this == APPROACH || this == RETREAT || this == REPOSITION || this == EVADE;
    }

    public boolean requiresTarget() {
        return this == APPROACH || this == AIM || this == FIRE;
    }

    public boolean requiresLineOfSight() {
        return this == AIM || this == FIRE;
    }

    public boolean requiresBow() {
        return this == AIM || this == FIRE;
    }
}
