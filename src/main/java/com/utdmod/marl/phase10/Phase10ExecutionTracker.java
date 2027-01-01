package com.utdmod.marl.phase10;

import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonDecision;
import com.utdmod.marl.comm.CoordinationEvaluation;
import com.utdmod.marl.phase9.Phase9ExecutionTracker;
import com.utdmod.marl.phase9.Phase9TaskConfig;
import com.utdmod.marl.comm.SkeletonContributionConfig;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.projectile.PersistentProjectileEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Phase 10 execution tracker extension.
 *
 * <p>Adds Phase 10 lifecycle states and richer ID/provenance linkage
 * while reusing Phase 9's physical measurement and telemetry patterns.
 *
 * <p>Lifecycle states added beyond Phase 9:
 *   STAGE_TARGET_REACHED  — agent arrived at correct destination pad
 *   TASK_STAGE_OUTCOME_RECORDED  — stage-level outcome recorded
 *   TASK_EPISODE_OUTCOME_RECORDED  — full episode outcome recorded
 *
 * <p>Unique ID linkage across all six reciprocal stages:
 *   episode_id, round_id, stage_id, decision_id, execution_id, contribution_id
 * Every execution links to exactly one decision.
 */
public final class Phase10ExecutionTracker {
    /** Phase 9 base states preserved unchanged. */
    public static final String DECISION_SELECTED = Phase9ExecutionTracker.DECISION_SELECTED;
    public static final String COMMAND_ACCEPTED = Phase9ExecutionTracker.COMMAND_ACCEPTED;
    public static final String PHYSICAL_RESPONSE_OBSERVED = Phase9ExecutionTracker.PHYSICAL_RESPONSE_OBSERVED;
    public static final String PHYSICAL_RESPONSE_BLOCKED = Phase9ExecutionTracker.PHYSICAL_RESPONSE_BLOCKED;
    public static final String NO_PHYSICAL_RESPONSE = Phase9ExecutionTracker.NO_PHYSICAL_RESPONSE;
    public static final String ACTION_TIMEOUT = Phase9ExecutionTracker.ACTION_TIMEOUT;
    public static final String TASK_OUTCOME_RECORDED = Phase9ExecutionTracker.TASK_OUTCOME_RECORDED;

    /** Phase 10 added states. */
    public static final String STAGE_TARGET_REACHED = "STAGE_TARGET_REACHED";
    public static final String TASK_STAGE_OUTCOME_RECORDED = "TASK_STAGE_OUTCOME_RECORDED";
    public static final String TASK_EPISODE_OUTCOME_RECORDED = "TASK_EPISODE_OUTCOME_RECORDED";

    /** Unique ID generators. */
    private static final AtomicLong DECISION_SEQ = new AtomicLong();
    private static final AtomicLong EXECUTION_SEQ = new AtomicLong();
    private static final AtomicLong STAGE_SEQ = new AtomicLong();

    /** Pending measurements for the six-stage reciprocal sequence. */
    private static final List<Pending10> PENDING = new ArrayList<>();

    private Phase10ExecutionTracker() {}

    private static final class Pending10 {
        String episodeId;
        String roundId;
        String stageId;
        String decisionId;
        String executionId;
        UUID entityId;
        UUID targetId;
        SkeletonAction action;
        long decisionTick;
        long dueTick;
        long publishedEpochId;
        long stageTick;
        ServerWorld world;
        double beforeX, beforeY, beforeZ, beforeYaw, beforePitch;
        double targetHealthBefore;
        boolean sawHorizontalCollision;
        boolean sawNavigationFailure;
        double maxHorizontalDisplacement;
        int sampleCount;
        int stageIndex; // 0..5 reciprocal stage index

        Map<String, Object> baseFields(String episodeId, String roundId) {
            return Phase9Telemetry.fields(
                "episode_id", episodeId,
                "round_id", roundId,
                "stage_id", stageId,
                "decision_id", decisionId,
                "execution_id", executionId,
                "entity_id", entityId == null ? null : entityId.toString(),
                "action", action == null ? null : action.name(),
                "action_id", action == null ? null : action.id(),
                "decision_tick", decisionTick,
                "scheduled_due_tick", dueTick,
                "stage_index", stageIndex,
                "stage_tick", stageTick,
                "published_epoch_at_decision", publishedEpochId
            );
        }
    }

    /** Create a new decision ID scoped to an episode/round/stage. */
    public static synchronized String newDecisionId(String episodeId, String roundId,
                                                     UUID entityId, long tick) {
        long seq = DECISION_SEQ.incrementAndGet();
        return "dec-" + seq + "-t" + tick + "-e"
            + (episodeId != null ? episodeId : "ep") + "-r"
            + (roundId != null ? roundId : "r") + "-"
            + (entityId == null ? "none" : entityId.toString().substring(0, 8));
    }

    /** Create a new execution ID scoped to an episode/round/stage. */
    public static synchronized String newExecutionId(String episodeId, String roundId,
                                                    UUID entityId, long tick) {
        long seq = EXECUTION_SEQ.incrementAndGet();
        return "exec-" + seq + "-t" + tick + "-e"
            + (episodeId != null ? episodeId : "ep") + "-r"
            + (roundId != null ? roundId : "r") + "-"
            + (entityId == null ? "none" : entityId.toString().substring(0, 8));
    }

    /** Create a new stage ID for the six-stage reciprocal sequence. */
    public static synchronized String newStageId(long tick) {
        long seq = STAGE_SEQ.incrementAndGet();
        return "stg-" + seq + "-t" + tick;
    }

    /** Emit the DECISION_SELECTED event with Phase 10 context. */
    public static void recordDecision(String episodeId, String roundId, String stageId,
                                      SkeletonDecision decision, long tick) {
        if (decision == null) return;
        String decisionId = newDecisionId(episodeId, roundId, decision.entityId(), tick);
        Phase9Telemetry.event(Phase9ExecutionTracker.DECISION_SELECTED,
            Phase9Telemetry.fields(
                "decision_id", decisionId,
                "tick", tick,
                "episode_id", episodeId,
                "round_id", roundId,
                "stage_id", stageId,
                "entity_id", decision.entityId() == null ? null : decision.entityId().toString(),
                "uuid", decision.entityId() == null ? null : decision.entityId().toString(),
                "entity_type", decision.entityType(),
                "chunk_x", decision.chunkX(),
                "chunk_z", decision.chunkZ(),
                "policy_id", decision.policyId(),
                "observation_schema", decision.observationSchemaId(),
                "published_epoch", decision.publishedEpochId(),
                "published_tick", decision.observationSchemaId() != null ? 0L : 0L,
                "physical_response_observed", false,
                "reason", decision.reason(),
                "policy_action_probabilities", decision.actionProbabilities(),
                "policy_action_scores", decision.actionProbabilities(),
                "inference_nanos", decision.inferenceNanos(),
                "coordination_active", SkeletonContributionConfig.coordinationEnabled,
                "coordination_applied", decision.coordinationApplied(),
                "coordination_reason", decision.coordinationReason(),
                "coordination_recommended_action", decision.coordinationRecommendedAction() == null
                    ? null : decision.coordinationRecommendedAction().name(),
                "coordination_salience", decision.coordinationSalience(),
                "observed_contribution_ids", decision.observedContributionIds()
            ));
    }

    /** Emit a no-command event for HOLD/fallback decisions. */
    public static void recordNoCommand(String episodeId, String roundId, String stageId,
                                       SkeletonDecision decision, long tick) {
        if (decision == null) return;
        String decisionId = newDecisionId(episodeId, roundId, decision.entityId(), tick);
        Phase9Telemetry.event(NO_PHYSICAL_RESPONSE, Phase9Telemetry.fields(
            "decision_id", decisionId,
            "execution_id", null,
            "tick", tick,
            "episode_id", episodeId,
            "round_id", roundId,
            "stage_id", stageId,
            "entity_id", decision.entityId() == null ? null : decision.entityId().toString(),
            "uuid", decision.entityId() == null ? null : decision.entityId().toString(),
            "action", decision.effectiveAction() == null ? null
                : decision.effectiveAction().name(),
            "physical_response_observed", false,
            "reason", "NO_EXECUTABLE_COMMAND",
            "decision_status", decision.status() == null ? null : decision.status().name(),
            "decision_reason", decision.reason()
        ));
    }

    /**
     * Record command dispatch/acceptance. If the executor reports false, command is BLOCKED.
     * Otherwise schedules fixed-interval physical measurement.
     */
    public static void recordCommand(ServerWorld world, MobEntity mob, LivingEntity target,
                                      SkeletonDecision decision, String decisionId,
                                      SkeletonAction action, boolean accepted,
                                      double beforeX, double beforeY, double beforeZ,
                                      double beforeYaw, double beforePitch,
                                      double targetHealthBefore, long tick, long publishedEpoch,
                                      String episodeId, String roundId, int stageIndex) {
        if (mob == null || decision == null) return;
        String executionId = newExecutionId(episodeId, roundId, mob.getUuid(), tick);
        Map<String, Object> acceptedFields = Phase9Telemetry.fields(
            "decision_id", decisionId,
            "execution_id", executionId,
            "tick", tick,
            "entity_id", mob.getUuid().toString(),
            "uuid", mob.getUuid().toString(),
            "action", action == null ? null : action.name(),
            "action_id", action == null ? null : action.id(),
            "command_accepted", accepted,
            "executor_result", accepted,
            "coordination_applied", decision.coordinationApplied(),
            "coordination_reason", decision.coordinationReason(),
            "published_epoch", publishedEpoch,
            "before_x", beforeX, "before_y", beforeY, "before_z", beforeZ,
            "before_yaw", beforeYaw, "before_pitch", beforePitch,
            "immediate_after_x", mob.getX(),
            "immediate_after_y", mob.getY(),
            "immediate_after_z", mob.getZ(),
            "immediate_after_yaw", mob.getYaw(),
            "immediate_after_pitch", mob.getPitch()
        );
        Phase9Telemetry.event(COMMAND_ACCEPTED, acceptedFields);
        if (!accepted) {
            emitBlocked(world, mob, action, executionId, decisionId, tick,
                "EXECUTOR_REJECTED_COMMAND", beforeX, beforeY, beforeZ, beforeYaw, beforePitch,
                mob.getX(), mob.getY(), mob.getZ(), mob.getYaw(), mob.getPitch(),
                false, 0.0, false, false, episodeId, roundId, stageIndex);
            emitTaskOutcome(world, mob, action, executionId, decisionId, tick,
                PHYSICAL_RESPONSE_BLOCKED, false, episodeId, roundId, stageIndex);
            return;
        }
        Pending10 p = new Pending10();
        p.episodeId = episodeId;
        p.roundId = roundId;
        p.stageId = newStageId(tick);
        p.decisionId = decisionId;
        p.executionId = executionId;
        p.entityId = mob.getUuid();
        p.targetId = target == null ? null : target.getUuid();
        p.action = action;
        p.decisionTick = tick;
        p.dueTick = tick + Math.max(1, Phase9TaskConfig.executionIntervalTicks);
        p.publishedEpochId = publishedEpoch;
        p.world = world;
        p.beforeX = beforeX;
        p.beforeY = beforeY;
        p.beforeZ = beforeZ;
        p.beforeYaw = beforeYaw;
        p.beforePitch = beforePitch;
        p.targetHealthBefore = targetHealthBefore;
        p.stageIndex = stageIndex;
        synchronized (Phase10ExecutionTracker.class) {
            PENDING.add(p);
        }
    }

    /** Advance pending fixed-interval physical observations on the server thread. */
    public static synchronized void tick(MinecraftServer server, long tick) {
        if (PENDING.isEmpty()) return;
        Iterator<Pending10> it = PENDING.iterator();
        List<Pending10> due = new ArrayList<>();
        while (it.hasNext()) {
            Pending10 p = it.next();
            MobEntity mob = findMob(p.world, p.entityId);
            if (tick >= p.dueTick) {
                if (mob == null) {
                    due.add(p);
                    it.remove();
                    continue;
                }
                samplePhysical(p, mob);
                // Retain pending through the full due-plus-grace window so delayed physical
                // responses can be observed, while still allowing deadline classification.
                if (tick >= p.dueTick + Math.max(0, Phase9TaskConfig.executionGraceTicks)) {
                    due.add(p);
                    it.remove();
                }
                continue;
            }
            if (mob != null) {
                samplePhysical(p, mob);
            }
        }
        for (Pending10 p : due) {
            complete(p, tick);
        }
    }

    private static void samplePhysical(Pending10 p, MobEntity mob) {
        if (mob.horizontalCollision) p.sawHorizontalCollision = true;
        if (p.action != null && p.action.isMovement() && mob.getNavigation() != null) {
            p.sawNavigationFailure = mob.getNavigation().isIdle();
        } else {
            p.sawNavigationFailure = false;
        }
        double dx = mob.getX() - p.beforeX;
        double dz = mob.getZ() - p.beforeZ;
        double disp = Math.hypot(dx, dz);
        if (disp > p.maxHorizontalDisplacement) p.maxHorizontalDisplacement = disp;
        p.sampleCount++;
    }

    private static MobEntity findMob(ServerWorld world, UUID id) {
        if (world == null || id == null) return null;
        Entity e = world.getEntity(id);
        return e instanceof MobEntity mob && mob.isAlive() ? mob : null;
    }

    /** Classify physical state for movement actions with stage-aware logic. */
    static String classifyMovementState(SkeletonAction action, double horizontalDisplacement,
                                       boolean collision, boolean immobilized, int stageIndex) {
        if (horizontalDisplacement >= MOVEMENT_OBSERVED_MIN) {
            // In reciprocal stages involving private sends (0=A_PRIVATE_SEND, 4=B_PRIVATE_SEND),
            // measured displacement signifies target arrival.
            if (stageIndex == 0 || stageIndex == 4) {
                return STAGE_TARGET_REACHED;
            }
            return Phase9ExecutionTracker.PHYSICAL_RESPONSE_OBSERVED;
        }
        if (collision || immobilized) return Phase9ExecutionTracker.PHYSICAL_RESPONSE_BLOCKED;
        return Phase9ExecutionTracker.NO_PHYSICAL_RESPONSE;
    }

    /** Complete a pending measurement and emit telemetry. */
    private static void complete(Pending10 p, long tick) {
        MobEntity mob = findMob(p.world, p.entityId);
        if (mob == null) {
            Phase9Telemetry.event(ACTION_TIMEOUT, Phase9Telemetry.fields(
                "decision_id", p.decisionId,
                "execution_id", p.executionId,
                "tick", tick,
                "episode_id", p.episodeId,
                "round_id", p.roundId,
                "stage_id", p.stageId,
                "entity_id", p.entityId == null ? null : p.entityId.toString(),
                "uuid", p.entityId == null ? null : p.entityId.toString(),
                "action", p.action == null ? null : p.action.name(),
                "timeout", true,
                "physical_response_observed", false,
                "reason", "ENTITY_UNAVAILABLE_AT_SAMPLE",
                "sample_count", p.sampleCount,
                "stage_index", p.stageIndex
            ));
            emitStageOutcome(p.world, null, p.action, p.executionId, p.decisionId, tick,
                ACTION_TIMEOUT, false, p.episodeId, p.roundId, p.stageIndex);
            return;
        }
        if (tick > p.dueTick + Phase9TaskConfig.executionGraceTicks) {
            Phase9Telemetry.event(ACTION_TIMEOUT, Phase9Telemetry.fields(
                "decision_id", p.decisionId,
                "execution_id", p.executionId,
                "tick", tick,
                "episode_id", p.episodeId,
                "round_id", p.roundId,
                "stage_id", p.stageId,
                "entity_id", p.entityId.toString(),
                "uuid", p.entityId.toString(),
                "action", p.action == null ? null : p.action.name(),
                "timeout", true,
                "physical_response_observed", false,
                "reason", "OBSERVATION_DEADLINE_EXCEEDED",
                "sample_count", p.sampleCount,
                "stage_index", p.stageIndex
            ));
            emitStageOutcome(p.world, mob, p.action, p.executionId, p.decisionId, tick,
                ACTION_TIMEOUT, false, p.episodeId, p.roundId, p.stageIndex);
            return;
        }
        double afterX = mob.getX(), afterY = mob.getY(), afterZ = mob.getZ();
        double afterYaw = mob.getYaw(), afterPitch = mob.getPitch();
        double dx = afterX - p.beforeX;
        double dy = afterY - p.beforeY;
        double dz = afterZ - p.beforeZ;
        double horizontal = Math.hypot(dx, dz);
        double yawDelta = Math.abs(Phase9ExecutionTracker.wrapDegrees(afterYaw - p.beforeYaw));
        double pitchDelta = Math.abs(afterPitch - p.beforePitch);
        double orientationDelta = Math.max(yawDelta, pitchDelta);
        boolean immobilized = horizontal < IMMOBILIZED_MAX;
        boolean collision = p.sawHorizontalCollision || mob.horizontalCollision;
        boolean navigationFailure = p.sawNavigationFailure;
        double targetHealthAfter = targetHealth(p);
        boolean attackAttempted = p.action == SkeletonAction.FIRE;
        boolean attackHit = attackAttempted && p.targetId != null
            && p.targetHealthBefore >= 0.0 && targetHealthAfter < p.targetHealthBefore - 1e-6;
        boolean projectilePresent = attackAttempted && hasOwnedProjectile(p.world, mob, p.entityId);

        String movementState = classifyMovementState(p.action, horizontal, collision,
            immobilized, p.stageIndex);
        String reason;
        if (p.action == null) {
            reason = "NULL_ACTION";
        } else if (p.action == SkeletonAction.HOLD) {
            reason = "HOLD_NOOP";
        } else if (p.action.isMovement()) {
            reason = movementState.equals(PHYSICAL_RESPONSE_OBSERVED)
                ? "MEASURED_HORIZONTAL_DISPLACEMENT"
                : (movementState.equals(PHYSICAL_RESPONSE_BLOCKED)
                    ? (collision ? "COLLISION_OR_STUCK" : "IMMOBILIZED")
                    : "NO_MEASURED_DISPLACEMENT");
        } else if (p.action == SkeletonAction.AIM) {
            reason = movementState.equals(PHYSICAL_RESPONSE_OBSERVED)
                ? "MEASURED_ORIENTATION_CHANGE"
                : (movementState.equals(PHYSICAL_RESPONSE_BLOCKED)
                    ? "COLLISION" : "NO_MEASURED_ORIENTATION_CHANGE");
        } else if (p.action == SkeletonAction.FIRE) {
            if (attackHit) reason = "MEASURED_TARGET_DAMAGE";
            else if (projectilePresent) reason = "MEASURED_PROJECTILE_SPAWN";
            else if (orientationDelta >= AIM_OBSERVED_DEGREES) reason = "MEASURED_AIM_ALIGNMENT_CHANGE";
            else reason = "NO_MEASURED_ATTACK_EFFECT";
        } else {
            reason = "NO_RESPONSE_RULE";
        }
        emitPhysicalState(movementState, p, mob, tick, afterX, afterY, afterZ, afterYaw, afterPitch,
            dx, dy, dz, horizontal, yawDelta, pitchDelta, orientationDelta, immobilized,
            collision, navigationFailure, attackAttempted, attackHit, projectilePresent,
            targetHealthAfter, reason, false, p.stageIndex);
        emitStageOutcome(p.world, mob, p.action, p.executionId, p.decisionId, tick, movementState,
            false, p.episodeId, p.roundId, p.stageIndex);
    }

    private static double targetHealth(Pending10 p) {
        if (p.targetId == null || p.world == null) return -1.0;
        Entity e = p.world.getEntity(p.targetId);
        if (e instanceof LivingEntity living) return living.getHealth();
        return 0.0;
    }

    private static boolean hasOwnedProjectile(ServerWorld world, MobEntity mob, UUID ownerId) {
        if (world == null || mob == null) return false;
        try {
            Box box = new Box(mob.getX() - 12.0, mob.getY() - 12.0, mob.getZ() - 12.0,
                mob.getX() + 12.0, mob.getY() + 12.0, mob.getZ() + 12.0);
            return !world.getEntitiesByClass(PersistentProjectileEntity.class, box,
                e -> e != null && e.isAlive() && e.getOwner() != null
                    && ownerId.equals(e.getOwner().getUuid())).isEmpty();
        } catch (RuntimeException ignored) {
            return false;
        }
    }

    private static void emitBlocked(ServerWorld world, MobEntity mob, SkeletonAction action,
                                    String executionId, String decisionId, long tick,
                                    String blockReason, double beforeX, double beforeY,
                                    double beforeZ, double beforeYaw, double beforePitch,
                                    double afterX, double afterY, double afterZ,
                                    double afterYaw, double afterPitch,
                                    boolean attackAttempted, double targetHealthAfter,
                                    boolean attackHit, boolean timeout,
                                    String episodeId, String roundId, int stageIndex) {
        Phase9Telemetry.event(PHYSICAL_RESPONSE_BLOCKED, Phase9Telemetry.fields(
            "decision_id", decisionId,
            "execution_id", executionId,
            "tick", tick,
            "episode_id", episodeId,
            "round_id", roundId,
            "stage_id", stageIndex,
            "entity_id", mob.getUuid().toString(),
            "uuid", mob.getUuid().toString(),
            "action", action == null ? null : action.name(),
            "action_id", action == null ? null : action.id(),
            "physical_state", PHYSICAL_RESPONSE_BLOCKED,
            "physical_response_observed", false,
            "blocked", true,
            "block_reason", blockReason,
            "before_x", beforeX, "before_y", beforeY, "before_z", beforeZ,
            "after_x", afterX, "after_y", afterY, "after_z", afterZ,
            "before_yaw", beforeYaw, "before_pitch", beforePitch,
            "after_yaw", afterYaw, "after_pitch", afterPitch,
            "horizontal_displacement", Math.hypot(afterX - beforeX, afterZ - beforeZ),
            "vertical_displacement", afterY - beforeY,
            "attack_attempted", attackAttempted,
            "attack_hit", attackHit,
            "target_health_after", targetHealthAfter,
            "timeout", timeout,
            "stage_index", stageIndex
        ));
    }

    private static void emitPhysicalState(String state, Pending10 p, MobEntity mob, long tick,
                                          double afterX, double afterY, double afterZ,
                                          double afterYaw, double afterPitch,
                                          double dx, double dy, double dz, double horizontal,
                                          double yawDelta, double pitchDelta,
                                          double orientationDelta, boolean immobilized,
                                          boolean collision, boolean navigationFailure,
                                          boolean attackAttempted, boolean attackHit,
                                          boolean projectilePresent, double targetHealthAfter,
                                          String reason, boolean timeout, int stageIndex) {
        // Emit the physical state event with Phase 10 stage context
        Phase9Telemetry.event(state, Phase9Telemetry.fields(
            "decision_id", p.decisionId,
            "execution_id", p.executionId,
            "tick", tick,
            "episode_id", p.episodeId,
            "round_id", p.roundId,
            "stage_id", p.stageId,
            "entity_id", mob.getUuid().toString(),
            "uuid", mob.getUuid().toString(),
            "action", p.action == null ? null : p.action.name(),
            "action_id", p.action == null ? null : p.action.id(),
            "physical_state", state,
            "physical_response_observed", PHYSICAL_RESPONSE_OBSERVED.equals(state),
            "blocked", PHYSICAL_RESPONSE_BLOCKED.equals(state),
            "reason", reason,
            "timeout", timeout,
            "before_x", p.beforeX, "before_y", p.beforeY, "before_z", p.beforeZ,
            "after_x", afterX, "after_y", afterY, "after_z", afterZ,
            "after_yaw", afterYaw, "after_pitch", afterPitch,
            "dx", dx, "dy", dy, "dz", dz,
            "horizontal_displacement", horizontal,
            "vertical_displacement", dy,
            "orientation_delta_yaw_deg", yawDelta,
            "orientation_delta_pitch_deg", pitchDelta,
            "orientation_delta_deg", orientationDelta,
            "immobilized", immobilized,
            "horizontal_collision", collision,
            "collision", collision,
            "navigation_failure", navigationFailure,
            "sample_count", p.sampleCount,
            "attack_attempted", attackAttempted,
            "attack_hit", attackHit,
            "projectile_observed", projectilePresent,
            "target_health_before", p.targetHealthBefore,
            "target_health_after", targetHealthAfter,
            "task_id", "phase10_reciprocal_relay",
            "stage_index", stageIndex
        ));
    }

    private static void emitStageOutcome(ServerWorld world, MobEntity mob, SkeletonAction action,
                                          String executionId, String decisionId, long tick,
                                          String physicalState, boolean timeout,
                                          String episodeId, String roundId, int stageIndex) {
        double x = mob == null ? Double.NaN : mob.getX();
        double y = mob == null ? Double.NaN : mob.getY();
        double z = mob == null ? Double.NaN : mob.getZ();
        double distance = Double.NaN;
        boolean within = false;
        if (mob != null && "phase10_reciprocal_relay".equals(Phase9TaskConfig.taskId)) {
            double dx = x - Phase9TaskConfig.zoneX;
            double dy = y - Phase9TaskConfig.zoneY;
            double dz = z - Phase9TaskConfig.zoneZ;
            distance = Math.sqrt(dx * dx + dy * dy + dz * dz);
            within = distance <= Phase9TaskConfig.zoneRadius;
        }
        boolean taskSuccess = "phase10_reciprocal_relay".equals(Phase9TaskConfig.taskEnabled) && within;
        Phase9Telemetry.event(TASK_STAGE_OUTCOME_RECORDED, Phase9Telemetry.fields(
            "decision_id", decisionId,
            "execution_id", executionId,
            "tick", tick,
            "episode_id", episodeId,
            "round_id", roundId,
            "stage_index", stageIndex,
            "entity_id", mob == null ? null : mob.getUuid().toString(),
            "uuid", mob == null ? null : mob.getUuid().toString(),
            "action", action == null ? null : action.name(),
            "physical_state", physicalState,
            "timeout", timeout,
            "task_id", Phase9TaskConfig.taskId,
            "task_zone_enabled", Phase9TaskConfig.taskEnabled,
            "task_zone_x", Phase9TaskConfig.zoneX,
            "task_zone_y", Phase9TaskConfig.zoneY,
            "task_zone_z", Phase9TaskConfig.zoneZ,
            "task_zone_radius", Phase9TaskConfig.zoneRadius,
            "measured_x", Double.isFinite(x) ? x : null,
            "measured_y", Double.isFinite(y) ? y : null,
            "measured_z", Double.isFinite(z) ? z : null,
            "distance_to_task_zone", Double.isFinite(distance) ? distance : null,
            "within_task_zone", within,
            "task_success", taskSuccess,
            "task_outcome", mob == null ? "NO_POSITION_MEASUREMENT"
                : (taskSuccess ? "IN_TASK_ZONE" : "OUTSIDE_TASK_ZONE")
        ));
        // Also emit episode-level outcome when stage index is the final stage (5).
        if (stageIndex == 5) {
            Phase9Telemetry.event(TASK_EPISODE_OUTCOME_RECORDED, Phase9Telemetry.fields(
                "decision_id", decisionId,
                "execution_id", executionId,
                "tick", tick,
                "episode_id", episodeId,
                "round_id", roundId,
                "stage_index", stageIndex,
                "entity_id", mob == null ? null : mob.getUuid().toString(),
                "uuid", mob == null ? null : mob.getUuid().toString(),
                "action", action == null ? null : action.name(),
                "physical_state", physicalState,
                "timeout", timeout,
                "task_id", Phase9TaskConfig.taskId,
                "task_zone_enabled", Phase9TaskConfig.taskEnabled,
                "task_zone_x", Phase9TaskConfig.zoneX,
                "task_zone_y", Phase9TaskConfig.zoneY,
                "task_zone_z", Phase9TaskConfig.zoneZ,
                "task_zone_radius", Phase9TaskConfig.zoneRadius,
                "measured_x", Double.isFinite(x) ? x : null,
                "measured_y", Double.isFinite(y) ? y : null,
                "measured_z", Double.isFinite(z) ? z : null,
                "distance_to_task_zone", Double.isFinite(distance) ? distance : null,
                "within_task_zone", within,
                "task_success", taskSuccess,
                "task_outcome", mob == null ? "NO_POSITION_MEASUREMENT"
                    : (taskSuccess ? "IN_TASK_ZONE" : "OUTSIDE_TASK_ZONE")
            ));
        }
    }

    public static synchronized int pendingCount() { return PENDING.size(); }

    /** Cancel all pending measurements at server stop; emits ACTION_TIMEOUT for each. */
    public static synchronized void clear(MinecraftServer server, long tick) {
        for (Pending10 p : PENDING) {
            Phase9Telemetry.event(ACTION_TIMEOUT, Phase9Telemetry.fields(
                "decision_id", p.decisionId,
                "execution_id", p.executionId,
                "tick", tick,
                "episode_id", p.episodeId,
                "round_id", p.roundId,
                "stage_id", p.stageId,
                "entity_id", p.entityId == null ? null : p.entityId.toString(),
                "uuid", p.entityId == null ? null : p.entityId.toString(),
                "action", p.action == null ? null : p.action.name(),
                "timeout", true,
                "physical_response_observed", false,
                "reason", "SERVER_STOPPING",
                "sample_count", p.sampleCount,
                "stage_index", p.stageIndex
            ));
        }
        PENDING.clear();
    }

    public static synchronized void resetForTests() {
        PENDING.clear();
        DECISION_SEQ.set(0L);
        EXECUTION_SEQ.set(0L);
        STAGE_SEQ.set(0L);
    }
}
