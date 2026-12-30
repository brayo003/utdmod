package com.utdmod.marl.phase2;

import com.utdmod.marl.SkeletonActionContract;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.item.Items;
import net.minecraft.util.math.Vec3d;

/**
 * Extracts the exact 18-D Phase 2 combat feature vector from live Java entity state.
 * All formulas mirror the documented headless contract; target health is normalized by
 * the target's actual maximum health in Java (headless curriculum uses 18.0).
 */
public final class Phase2CombatFeatures {
    public static final double TARGET_VALID_DISTANCE = 32.0;
    public static final double LOS_MAX_DISTANCE = 24.0;
    public static final double SKELETON_MAX_HEALTH = 20.0;

    private Phase2CombatFeatures() {}

    public static double[] sample(MobEntity mob, LivingEntity target, long tick,
                                  long nextDecisionTick, long nextFireTick) {
        if (mob == null) throw new NullPointerException("mob");
        boolean hasTarget = target != null && target.isAlive();
        double sx = mob.getX();
        double sz = mob.getZ();
        double dx = hasTarget ? target.getX() - sx : 0.0;
        double dz = hasTarget ? target.getZ() - sz : 0.0;
        double dist = Math.hypot(dx, dz);
        boolean targetValid = hasTarget && dist <= TARGET_VALID_DISTANCE;
        boolean hasLos = targetValid && dist <= LOS_MAX_DISTANCE && mob.canSee(target);
        boolean hasBow = mob.isHolding(Items.BOW);
        boolean usingItem = mob.isUsingItem();
        boolean navAvailable = mob.getNavigation() != null;
        boolean vanillaOwnsNav = navAvailable && !mob.getNavigation().isIdle();
        double decisionReady = tick >= nextDecisionTick ? 1.0 : 0.0;
        double fireReady = tick >= nextFireTick ? 1.0 : 0.0;
        double fireCooldownFrac = clamp(
            (nextFireTick - tick) / (double) SkeletonActionContract.FIRE_COOLDOWN_TICKS, 0.0, 1.0);
        double selfHealthFrac = clamp(mob.getHealth() / SKELETON_MAX_HEALTH, 0.0, 1.0);
        double targetHealthFrac = 0.0;
        if (hasTarget) {
            double max = target.getMaxHealth();
            if (max > 1e-9) targetHealthFrac = clamp(target.getHealth() / max, 0.0, 1.0);
        }
        Vec3d look = mob.getRotationVec(1.0f);
        double fx = look.x;
        double fz = look.z;
        double fNorm = Math.hypot(fx, fz);
        if (fNorm < 1e-9) {
            fx = 1.0;
            fz = 0.0;
        } else {
            fx /= fNorm;
            fz /= fNorm;
        }
        double alignment = 0.0;
        if (targetValid && dist > 1e-9) {
            alignment = clamp(fx * (dx / dist) + fz * (dz / dist), -1.0, 1.0);
        }
        double[] f = new double[Phase2ObservationContract.COMBAT_DIMENSION];
        f[Phase2ObservationContract.FEATURE_HAS_TARGET] = hasTarget ? 1.0 : 0.0;
        f[Phase2ObservationContract.FEATURE_TARGET_VALID] = targetValid ? 1.0 : 0.0;
        f[Phase2ObservationContract.FEATURE_DISTANCE_NORM] = Math.min(dist, 32.0) / 32.0;
        f[Phase2ObservationContract.FEATURE_REL_DX_NORM] = clamp(dx / 32.0, -1.0, 1.0);
        f[Phase2ObservationContract.FEATURE_REL_DZ_NORM] = clamp(dz / 32.0, -1.0, 1.0);
        f[Phase2ObservationContract.FEATURE_HAS_LOS] = hasLos ? 1.0 : 0.0;
        f[Phase2ObservationContract.FEATURE_HAS_BOW] = hasBow ? 1.0 : 0.0;
        f[Phase2ObservationContract.FEATURE_VANILLA_USING_ITEM] = usingItem ? 1.0 : 0.0;
        f[Phase2ObservationContract.FEATURE_NAVIGATION_AVAILABLE] = navAvailable ? 1.0 : 0.0;
        f[Phase2ObservationContract.FEATURE_VANILLA_OWNS_NAVIGATION] = vanillaOwnsNav ? 1.0 : 0.0;
        f[Phase2ObservationContract.FEATURE_DECISION_READY] = decisionReady;
        f[Phase2ObservationContract.FEATURE_FIRE_READY] = fireReady;
        f[Phase2ObservationContract.FEATURE_FIRE_COOLDOWN_FRAC] = fireCooldownFrac;
        f[Phase2ObservationContract.FEATURE_SELF_HEALTH_FRAC] = selfHealthFrac;
        f[Phase2ObservationContract.FEATURE_TARGET_HEALTH_FRAC] = targetHealthFrac;
        f[Phase2ObservationContract.FEATURE_AIM_ALIGNMENT] = alignment;
        f[Phase2ObservationContract.FEATURE_FORWARD_X] = fx;
        f[Phase2ObservationContract.FEATURE_FORWARD_Z] = fz;
        for (double v : f) {
            if (!Double.isFinite(v)) throw new IllegalStateException("non-finite combat feature");
        }
        return f;
    }

    private static double clamp(double v, double lo, double hi) {
        return v < lo ? lo : (v > hi ? hi : v);
    }
}
