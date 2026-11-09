package com.utdmod.entity;

import com.utdmod.core.TensionManager;
import com.utdmod.tension.TensionThresholds;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.damage.DamageTypes;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;
import net.minecraft.entity.SpawnReason;
import java.util.Random;

public class TensionSerpentEntity extends MobEntity {

    private static final float MAX_HEALTH_DAMAGE_PERCENT = 0.70f;
    private static final int ATTACK_COOLDOWN_MIN = 160;
    private static final int ATTACK_COOLDOWN_MAX = 250;
    private static final int DISCARD_NO_TARGET_TICKS = 600;
    private static final double ATTACK_DISTANCE = 2.5;
    private static final double HUNT_DISTANCE = 48.0;
    
    private int attackCooldownTicks = 0;
    private boolean hasDealtFirstHit = false;

    public TensionSerpentEntity(EntityType<? extends MobEntity> type, World world) {
        super(type, world);
    }

    @Override
    protected void initGoals() {
        // No pathfinding goals - serpent is an ambush predator with custom tick logic
    }

    @Override
    public boolean isInvisible() {
        return false; // Serpent should be visible
    }

    @Override
    public void tick() {
        super.tick();
        if (getWorld().isClient()) return;

        // Handle attack cooldown
        if (attackCooldownTicks > 0) {
            attackCooldownTicks--;
            
            // If player leaves water during cooldown, discard
            if (getTarget() instanceof PlayerEntity player) {
                if (!player.isSubmergedIn(FluidTags.WATER) && !player.isTouchingWater()) {
                    this.discard();
                    return;
                }
            }
            
            // Cooldown expired: deal finishing hit if conditions met
            if (attackCooldownTicks == 0 && hasDealtFirstHit) {
                if (getTarget() instanceof PlayerEntity player && !player.isDead() 
                        && (player.isSubmergedIn(FluidTags.WATER) || player.isTouchingWater())
                        && distanceTo(player) <= HUNT_DISTANCE) {
                    dealDamage(player);
                    this.discard(); // Discard after finishing hit
                }
                return;
            }
        }

        // Hunt for water-touching player within 48 blocks
        PlayerEntity target = getWorld().getClosestPlayer(this, HUNT_DISTANCE);
        if (target != null && target instanceof ServerPlayerEntity 
                && (target.isSubmergedIn(FluidTags.WATER) || target.isTouchingWater())) {
            
            // Set target if not already targeting
            if (getTarget() != target) {
                setTarget(target);
            }
            
            // Attack when within range
            if (distanceTo(target) < ATTACK_DISTANCE) {
                if (attackCooldownTicks == 0) {
                    dealDamage(target);
                    hasDealtFirstHit = true;
                    // Random cooldown between 8-12.5 seconds
                    attackCooldownTicks = ATTACK_COOLDOWN_MIN + getWorld().getRandom().nextInt(ATTACK_COOLDOWN_MAX - ATTACK_COOLDOWN_MIN);
                }
            }
        } else {
            // No valid target
            if (age > DISCARD_NO_TARGET_TICKS) {
                this.discard();
            }
        }
    }

    private void dealDamage(PlayerEntity player) {
        DamageSource tearDamage = getWorld().getDamageSources().create(DamageTypes.MAGIC, this, this);
        float lethalDamage = player.getMaxHealth() * MAX_HEALTH_DAMAGE_PERCENT;
        if (player.damage(tearDamage, lethalDamage)) {
            // Apply Wither effect
            player.addStatusEffect(new net.minecraft.entity.effect.StatusEffectInstance(
                net.minecraft.entity.effect.StatusEffects.WITHER, 120, 1));
        }
    }
}
