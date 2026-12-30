package com.utdmod.marl;

/** Pure validation/cooldown/arbitration rules for Minecraft skeleton actions v1. */
public final class SkeletonActionContract {
    public static final String SCHEMA_ID = SkeletonAction.SCHEMA_ID;
    public static final int FIRE_COOLDOWN_TICKS = 20;
    public static final int DEFAULT_DECISION_COOLDOWN_TICKS = 5;

    public enum Reason {
        ACTION_ALLOWED,
        HOLD_REQUESTED,
        NULL_ACTION,
        DECISION_COOLDOWN,
        TARGET_MISSING,
        LINE_OF_SIGHT_MISSING,
        BOW_MISSING,
        FIRE_COOLDOWN,
        NAVIGATION_UNAVAILABLE,
        VANILLA_GOAL_OWNERSHIP,
        VANILLA_ITEM_USE
    }

    public record Validation(boolean allowed, SkeletonAction effectiveAction, Reason reason) {}

    private SkeletonActionContract() {}

    public static Validation validate(SkeletonAction requested, SkeletonActionContext ctx) {
        if (ctx == null) {
            return fallback(Reason.NULL_ACTION);
        }
        if (requested == null) {
            return fallback(Reason.NULL_ACTION);
        }
        if (requested == SkeletonAction.HOLD) {
            return new Validation(true, SkeletonAction.HOLD, Reason.HOLD_REQUESTED);
        }
        if (ctx.currentTick() < ctx.decisionReadyTick()) {
            return fallback(Reason.DECISION_COOLDOWN);
        }
        if (requested.requiresTarget() && !ctx.hasTarget()) {
            return fallback(Reason.TARGET_MISSING);
        }
        if (requested.requiresLineOfSight() && !ctx.hasLineOfSight()) {
            return fallback(Reason.LINE_OF_SIGHT_MISSING);
        }
        if (requested.requiresBow() && !ctx.hasBow()) {
            return fallback(Reason.BOW_MISSING);
        }
        if (requested == SkeletonAction.FIRE && ctx.currentTick() < ctx.fireReadyTick()) {
            return fallback(Reason.FIRE_COOLDOWN);
        }
        if (requested.isMovement()) {
            if (!ctx.navigationAvailable()) {
                return fallback(Reason.NAVIGATION_UNAVAILABLE);
            }
            if (ctx.vanillaGoalOwnsNavigation()) {
                return fallback(Reason.VANILLA_GOAL_OWNERSHIP);
            }
        }
        if ((requested == SkeletonAction.AIM || requested == SkeletonAction.FIRE)
            && ctx.vanillaUsingItem()) {
            return fallback(Reason.VANILLA_ITEM_USE);
        }
        return new Validation(true, requested, Reason.ACTION_ALLOWED);
    }

    private static Validation fallback(Reason reason) {
        return new Validation(false, SkeletonAction.HOLD, reason);
    }
}
