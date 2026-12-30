package com.utdmod.marl;

/** Snapshot of vanilla/entity facts used to validate a requested skeleton action. */
public record SkeletonActionContext(
    boolean hasTarget,
    boolean hasLineOfSight,
    boolean hasBow,
    boolean navigationAvailable,
    boolean vanillaGoalOwnsNavigation,
    boolean vanillaUsingItem,
    long currentTick,
    long decisionReadyTick,
    long fireReadyTick) {

    public SkeletonActionContext withCooldowns(long nextDecisionReadyTick, long nextFireReadyTick) {
        return new SkeletonActionContext(hasTarget, hasLineOfSight, hasBow, navigationAvailable,
            vanillaGoalOwnsNavigation, vanillaUsingItem, currentTick,
            nextDecisionReadyTick, nextFireReadyTick);
    }
}
