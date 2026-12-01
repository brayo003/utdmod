package com.utdmod.reference.actuator;

import com.utdmod.interpretation.IntentType;

/**
 * Independent decision model for the production field actuators that can be evaluated from
 * substrate/interpretation inputs alone.
 *
 * <p>Only the numerical decision layer is modelled. World mutation (block placement, crop growth,
 * particle emission, entity spawning) is outside the headless boundary and is catalogued in
 * {@link ActuatorCatalog}.
 */
public final class ActuatorDecisionModel {
    public static final double ORE_DEPOSIT_THRESHOLD = 0.05;
    public static final long ORE_DEPOSIT_COOLDOWN_TICKS = 600L;
    public static final long ORE_COOLDOWN_CLEANUP_TICKS = 1200L;
    public static final double SUCCESSION_THRESHOLD = 0.42;

    private ActuatorDecisionModel() {}

    /** {@code miningPotential = depth*0.35 + memory*0.40 + activation*0.25}. */
    public static double miningPotential(double depth, double memory, double activation) {
        return depth * 0.35 + memory * 0.40 + activation * 0.25;
    }

    /** Authoritative ore gate: strictly greater than 0.05. Intent does not bypass. */
    public static boolean isOreEligible(double miningPotential, IntentType intent) {
        return miningPotential > ORE_DEPOSIT_THRESHOLD;
    }

    /** Target Y: -1 at threshold, -32 at saturation, clamped. */
    public static int oreTargetY(double potential) {
        double t = Math.max(0.0, Math.min(1.0,
            (potential - ORE_DEPOSIT_THRESHOLD) / (0.42 - ORE_DEPOSIT_THRESHOLD)));
        return (int) Math.round(-1.0 - t * 31.0);
    }

    /** Vein size 1..4, one extra block per 0.05 above threshold. */
    public static int oreVeinSize(double potential) {
        int size = 1 + (int) Math.floor((potential - ORE_DEPOSIT_THRESHOLD) / 0.05);
        return Math.max(1, Math.min(4, size));
    }

    public static boolean canDepositOre(Long lastDepositTick, long tick) {
        return lastDepositTick == null || tick - lastDepositTick >= ORE_DEPOSIT_COOLDOWN_TICKS;
    }

    public static long cooldownRemaining(Long lastDepositTick, long tick) {
        if (lastDepositTick == null) {
            return 0L;
        }
        return Math.max(0L, ORE_DEPOSIT_COOLDOWN_TICKS - (tick - lastDepositTick));
    }

    public static boolean cooldownExpiredForCleanup(long lastDepositTick, long tick) {
        return tick - lastDepositTick > ORE_COOLDOWN_CLEANUP_TICKS;
    }

    /** Crop/surface recovery gate: RECOVER intent or succession potential above 0.42. */
    public static boolean cropGate(IntentType intent, double recoveryState, double capacity,
                                   double prosperityPotential) {
        double successionPotential = recoveryState * 0.45 + capacity * 0.35
            + prosperityPotential * 0.20;
        return intent == IntentType.RECOVER || successionPotential > SUCCESSION_THRESHOLD;
    }

    public static double successionPotential(double recoveryState, double capacity,
                                             double prosperityPotential) {
        return recoveryState * 0.45 + capacity * 0.35 + prosperityPotential * 0.20;
    }
}
