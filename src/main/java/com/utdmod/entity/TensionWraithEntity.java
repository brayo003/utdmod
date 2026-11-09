package com.utdmod.entity;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.TensionThresholds;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.ai.goal.*;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

public class TensionWraithEntity extends HostileEntity {

    private Vec3d lastAvoidancePoint = null;
    private int avoidanceCooldownTicks = 0;
    private static final int PENALTY_DURATION = 200;
    private boolean hasLoggedSpawnDistance = false;
    private static final double LOCK_ON_EXTERNAL_INPUT_THRESHOLD = 0.05;
    private static final double UNLOCK_DISTANCE = 48.0;

    public TensionWraithEntity(EntityType<? extends HostileEntity> entityType, World world) {
        super(entityType, world);
    }

    public static DefaultAttributeContainer.Builder createTensionWraithAttributes() {
        return HostileEntity.createHostileAttributes()
                .add(EntityAttributes.GENERIC_MAX_HEALTH, 30.0)
                .add(EntityAttributes.GENERIC_MOVEMENT_SPEED, 0.25)
                .add(EntityAttributes.GENERIC_ATTACK_DAMAGE, 7.0)
                .add(EntityAttributes.GENERIC_FOLLOW_RANGE, 32.0);
    }

    @Override
    protected void initGoals() {
        this.goalSelector.add(1, new SwimGoal(this));
        // Warden-style: start in patrol mode, not targeting by default
        this.goalSelector.add(2, new WanderAroundFarGoal(this, 1.0D, 0.0F));
        this.goalSelector.add(3, new LookAroundGoal(this));

        // Target selector exists but only activated by tick() logic based on external input
        this.targetSelector.add(1, new ActiveTargetGoal<>(this, PlayerEntity.class, true));
    }

    public void logAvoidance(PlayerEntity player) {
        if (this.isAttacking() && this.getTarget() == player) {
            this.lastAvoidancePoint = player.getPos();
            this.avoidanceCooldownTicks = PENALTY_DURATION;
        }
    }

    @Override
    public void tick() {
        super.tick();
        if (this.avoidanceCooldownTicks > 0) {
            this.avoidanceCooldownTicks--;
        }

        if (!getWorld().isClient && getWorld() instanceof ServerWorld sw) {
            ChunkPos chunkPos = new ChunkPos(getBlockPos());
            ChunkTensionData data = ChunkTensionData.getServerState(sw);
            SubstrateState state = data.getSubstrateState(chunkPos);
            
            if (state != null) {
                double externalInput = state.getExternalInput();
                boolean shouldLockOn = externalInput >= LOCK_ON_EXTERNAL_INPUT_THRESHOLD;
                
                // Warden-style lock-on: target player only when substantial external input detected
                if (shouldLockOn && getTarget() == null) {
                    PlayerEntity nearest = sw.getClosestPlayer(this, 64.0);
                    if (nearest != null && !nearest.isCreative() && !nearest.isSpectator()) {
                        setTarget(nearest);
                    }
                }
                
                // Unlock if target is dead or too far away
                if (getTarget() instanceof PlayerEntity player) {
                    if (player.isDead() || distanceTo(player) > UNLOCK_DISTANCE) {
                        setTarget(null);
                    }
                }
            }
        }
    }

    private static double deterministicDouble(BlockPos pos, long tick, int salt) {
        double value = Math.sin((pos.getX() * 31L + pos.getZ() * 17L + tick * 11L + salt * 97L) * 0.6180339887498948) * 43758.5453123;
        return value - Math.floor(value);
    }
}
