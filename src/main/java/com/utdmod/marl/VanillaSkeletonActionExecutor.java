package com.utdmod.marl;

import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.ai.RangedAttackMob;
import net.minecraft.entity.mob.AbstractSkeletonEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.item.Items;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

/**
 * Conservative application layer for validated skeleton actions. It does not inject or clear
 * targets, does not remove vanilla goals, and never overrides active vanilla navigation
 * (the contract suppresses movement actions in that case before this class is called).
 */
public final class VanillaSkeletonActionExecutor {
    private VanillaSkeletonActionExecutor() {}

    public static boolean apply(MobEntity mob, SkeletonAction action, LivingEntity target) {
        if (mob == null || action == null) return false;
        if (action == SkeletonAction.HOLD) return true; // advisory: leave vanilla state untouched
        if (mob.getNavigation() == null) return false;
        switch (action) {
            case APPROACH -> {
                if (target == null) return false;
                return mob.getNavigation().startMovingTo(target, 1.0);
            }
            case RETREAT -> {
                if (target == null) return false;
                Vec3d away = horizontalAway(mob, target, 8.0);
                return mob.getNavigation().startMovingTo(away.x, mob.getY(), away.z, 1.0);
            }
            case REPOSITION -> {
                if (target == null) return false;
                Vec3d away = horizontalAway(mob, target, 0.0);
                Vec3d perp = new Vec3d(-away.z, 0.0, away.x);
                if (perp.lengthSquared() < 1e-9) perp = new Vec3d(1.0, 0.0, 0.0);
                double side = (mob.getUuid().getLeastSignificantBits() & 1L) == 0L ? 1.0 : -1.0;
                Vec3d dest = mob.getPos().add(perp.normalize().multiply(6.0 * side));
                return mob.getNavigation().startMovingTo(dest.x, mob.getY(), dest.z, 1.0);
            }
            case EVADE -> {
                if (target == null) return false;
                Vec3d away = horizontalAway(mob, target, 8.0);
                Vec3d perp = new Vec3d(-away.z, 0.0, away.x);
                if (perp.lengthSquared() < 1e-9) perp = new Vec3d(1.0, 0.0, 0.0);
                Vec3d dest = mob.getPos().add(away.subtract(mob.getPos()).normalize().multiply(4.0))
                    .add(perp.normalize().multiply(4.0));
                return mob.getNavigation().startMovingTo(dest.x, mob.getY(), dest.z, 1.0);
            }
            case AIM -> {
                if (target == null) return false;
                mob.getLookControl().lookAt(target, 30.0f, 30.0f);
                return true;
            }
            case FIRE -> {
                if (target == null || !mob.isHolding(Items.BOW)) return false;
                if (!(mob instanceof AbstractSkeletonEntity skeleton)) return false;
                if (!(skeleton instanceof RangedAttackMob)) return false;
                skeleton.shootAt(target, 1.0f);
                return true;
            }
            default -> {
                return false;
            }
        }
    }

    /** Explicit experiment-only navigation command to a measured world destination. */
    public static boolean applyToDestination(MobEntity mob, double x, double y, double z,
                                             double speed) {
        if (mob == null || !mob.isAlive() || mob.getNavigation() == null
            || !Double.isFinite(x) || !Double.isFinite(y) || !Double.isFinite(z)
            || !Double.isFinite(speed) || speed <= 0.0) return false;
        int chunkX = Math.floorDiv((int) Math.floor(x), 16);
        int chunkZ = Math.floorDiv((int) Math.floor(z), 16);
        if (mob.getWorld().isClient
            || !mob.getWorld().isChunkLoaded(chunkX, chunkZ)) return false;
        // Experiment destinations are exact measured world points. Vanilla startMovingTo
        // pathfinds with a one-block arrival radius and can stop short of the commanded
        // point; use the same real EntityNavigation pathfinder/executor with distance 0
        // so the settled physical position tracks the commanded destination closely.
        var path = mob.getNavigation().findPathTo(BlockPos.ofFloored(x, y, z), 0);
        return mob.getNavigation().startMovingAlong(path, speed);
    }

    private static Vec3d horizontalAway(MobEntity mob, LivingEntity target, double distance) {
        Vec3d delta = mob.getPos().subtract(target.getPos());
        Vec3d horizontal = new Vec3d(delta.x, 0.0, delta.z);
        if (horizontal.lengthSquared() < 1e-9) return mob.getPos().add(distance, 0.0, 0.0);
        return mob.getPos().add(horizontal.normalize().multiply(distance));
    }
}
