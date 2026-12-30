package com.utdmod.marl;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** Headless validation, cooldown and vanilla-arbitration rules for skeleton actions v1. */
class SkeletonActionContractTest {

    private static SkeletonActionContext ctx(boolean target, boolean los, boolean bow,
                                             boolean nav, boolean vanillaNav,
                                             boolean usingItem, long tick,
                                             long decisionReady, long fireReady) {
        return new SkeletonActionContext(target, los, bow, nav, vanillaNav, usingItem,
            tick, decisionReady, fireReady);
    }

    private static SkeletonActionContext ready() {
        return ctx(true, true, true, true, false, false, 100, 0, 0);
    }

    @Test
    void actionIdsAndPreconditionFlagsMatchContract() {
        assertArrayEquals(new int[]{0, 1, 2, 3, 4, 5, 6},
            java.util.Arrays.stream(SkeletonAction.values()).mapToInt(SkeletonAction::id).toArray());
        for (SkeletonAction a : SkeletonAction.values()) {
            assertEquals(a, SkeletonAction.fromId(a.id()));
        }
        assertThrows(IllegalArgumentException.class, () -> SkeletonAction.fromId(7));
        assertTrue(SkeletonAction.APPROACH.isMovement());
        assertTrue(SkeletonAction.RETREAT.isMovement());
        assertTrue(SkeletonAction.REPOSITION.isMovement());
        assertTrue(SkeletonAction.EVADE.isMovement());
        assertFalse(SkeletonAction.FIRE.isMovement());
        assertTrue(SkeletonAction.FIRE.requiresTarget());
        assertTrue(SkeletonAction.FIRE.requiresLineOfSight());
        assertTrue(SkeletonAction.FIRE.requiresBow());
        assertFalse(SkeletonAction.RETREAT.requiresTarget());
        assertFalse(SkeletonAction.AIM.isMovement());
        assertEquals(20, SkeletonActionContract.FIRE_COOLDOWN_TICKS);
        assertEquals(5, SkeletonActionContract.DEFAULT_DECISION_COOLDOWN_TICKS);
    }

    @Test
    void readyContextAllowsEveryAction() {
        for (SkeletonAction a : SkeletonAction.values()) {
            SkeletonActionContract.Validation v = SkeletonActionContract.validate(a, ready());
            assertTrue(v.allowed(), a.name());
            assertEquals(a, v.effectiveAction());
        }
        SkeletonActionContract.Validation hold = SkeletonActionContract.validate(
            SkeletonAction.HOLD, ready());
        assertTrue(hold.allowed());
        assertEquals(SkeletonActionContract.Reason.HOLD_REQUESTED, hold.reason());
    }

    @Test
    void missingTargetLineOfSightBowAndNavigationFallBackToHold() {
        assertFallback(SkeletonAction.APPROACH, ctx(false, true, true, true, false, false, 100, 0, 0),
            SkeletonActionContract.Reason.TARGET_MISSING);
        assertFallback(SkeletonAction.AIM, ctx(true, false, true, true, false, false, 100, 0, 0),
            SkeletonActionContract.Reason.LINE_OF_SIGHT_MISSING);
        assertFallback(SkeletonAction.FIRE, ctx(true, true, false, true, false, false, 100, 0, 0),
            SkeletonActionContract.Reason.BOW_MISSING);
        // Retreat/reposition/evade do not require a target per contract.
        assertTrue(SkeletonActionContract.validate(SkeletonAction.RETREAT,
            ctx(false, false, false, true, false, false, 100, 0, 0)).allowed());
        assertFallback(SkeletonAction.RETREAT,
            ctx(true, true, true, false, false, false, 100, 0, 0),
            SkeletonActionContract.Reason.NAVIGATION_UNAVAILABLE);
    }

    @Test
    void cooldownsAndVanillaArbitrationSuppressRequests() {
        assertFallback(SkeletonAction.APPROACH,
            ctx(true, true, true, true, false, false, 99, 100, 0),
            SkeletonActionContract.Reason.DECISION_COOLDOWN);
        assertFallback(SkeletonAction.FIRE,
            ctx(true, true, true, true, false, false, 100, 0, 101),
            SkeletonActionContract.Reason.FIRE_COOLDOWN);
        assertFallback(SkeletonAction.APPROACH,
            ctx(true, true, true, true, true, false, 100, 0, 0),
            SkeletonActionContract.Reason.VANILLA_GOAL_OWNERSHIP);
        assertFallback(SkeletonAction.AIM,
            ctx(true, true, true, true, false, true, 100, 0, 0),
            SkeletonActionContract.Reason.VANILLA_ITEM_USE);
        assertFallback(SkeletonAction.FIRE,
            ctx(true, true, true, true, false, true, 100, 0, 0),
            SkeletonActionContract.Reason.VANILLA_ITEM_USE);
        // AIM is not a movement action and is allowed despite vanilla owning navigation.
        assertTrue(SkeletonActionContract.validate(SkeletonAction.AIM,
            ctx(true, true, true, true, true, false, 100, 0, 0)).allowed());
        // HOLD is always accepted, even during cooldown and vanilla ownership.
        SkeletonActionContract.Validation hold = SkeletonActionContract.validate(
            SkeletonAction.HOLD, ctx(false, false, false, false, true, true, 0, 100, 100));
        assertTrue(hold.allowed());
        assertEquals(SkeletonAction.HOLD, hold.effectiveAction());
    }

    @Test
    void nullsFailClosedToHold() {
        assertFallback(null, ready(), SkeletonActionContract.Reason.NULL_ACTION);
        SkeletonActionContract.Validation nullCtx = SkeletonActionContract.validate(
            SkeletonAction.APPROACH, null);
        assertFalse(nullCtx.allowed());
        assertEquals(SkeletonAction.HOLD, nullCtx.effectiveAction());
    }

    private static void assertFallback(SkeletonAction a, SkeletonActionContext c,
                                       SkeletonActionContract.Reason reason) {
        SkeletonActionContract.Validation v = SkeletonActionContract.validate(a, c);
        assertFalse(v.allowed(), a + " should be rejected: " + reason);
        assertEquals(SkeletonAction.HOLD, v.effectiveAction());
        assertEquals(reason, v.reason());
    }
}
