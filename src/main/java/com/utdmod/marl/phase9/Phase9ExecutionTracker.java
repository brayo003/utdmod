package com.utdmod.marl.phase9;

import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonDecision;
import com.utdmod.marl.comm.CoordinationEvaluation;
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
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Phase 9E physical-execution and task-outcome lifecycle tracker.
 *
 * <p>Command acceptance is never treated as proof of physical execution. Every executed
 * command is tracked over a fixed tick interval and classified from measured before/after
 * pose, collision, orientation, projectile/hit evidence, and a separate measured task
 * outcome record. All events carry correlated decision/execution IDs.
 */
public final class Phase9ExecutionTracker {
    public static final String DECISION_SELECTED = "DECISION_SELECTED";
    public static final String COMMAND_ACCEPTED = "COMMAND_ACCEPTED";
    public static final String PHYSICAL_RESPONSE_OBSERVED = "PHYSICAL_RESPONSE_OBSERVED";
    public static final String PHYSICAL_RESPONSE_BLOCKED = "PHYSICAL_RESPONSE_BLOCKED";
    public static final String NO_PHYSICAL_RESPONSE = "NO_PHYSICAL_RESPONSE";
    public static final String ACTION_TIMEOUT = "ACTION_TIMEOUT";
    public static final String TASK_OUTCOME_RECORDED = "TASK_OUTCOME_RECORDED";

    private static final double MOVEMENT_OBSERVED_MIN = 0.25;
    private static final double IMMOBILIZED_MAX = 0.05;
    private static final double AIM_OBSERVED_DEGREES = 1.0;

    private static final AtomicLong DECISION_SEQ = new AtomicLong();
    private static final AtomicLong EXECUTION_SEQ = new AtomicLong();
    private static final List<Pending> PENDING = new ArrayList<>();

    private Phase9ExecutionTracker() {}

    private static final class Pending {
        String decisionId;
        String executionId;
        UUID entityId;
        UUID targetId;
        SkeletonAction action;
        long decisionTick;
        long dueTick;
        long publishedEpochId;
        ServerWorld world;
        double beforeX, beforeY, beforeZ, beforeYaw, beforePitch;
        double targetHealthBefore;
        boolean sawHorizontalCollision;
        boolean sawNavigationFailure;
        double maxHorizontalDisplacement;
        int sampleCount;

        Map<String, Object> base() {
            return Phase9Telemetry.fields(
                "decision_id", decisionId,
                "execution_id", executionId,
                "entity_id", entityId == null ? null : entityId.toString(),
                "action", action == null ? null : action.name(),
                "action_id", action == null ? null : action.id(),
                "decision_tick", decisionTick,
                "scheduled_due_tick", dueTick,
                "published_epoch_at_decision", publishedEpochId,
                "execution_interval_ticks", Phase9TaskConfig.executionIntervalTicks
            );
        }
    }

    public static synchronized String newDecisionId(UUID entityId, long tick) {
        long seq = DECISION_SEQ.incrementAndGet();
        return "dec-" + seq + "-t" + tick + "-"
            + (entityId == null ? "none" : entityId.toString().substring(0, 8));
    }

    private static synchronized String newExecutionId(UUID entityId, long tick) {
        long seq = EXECUTION_SEQ.incrementAndGet();
        return "exec-" + seq + "-t" + tick + "-"
            + (entityId == null ? "none" : entityId.toString().substring(0, 8));
    }

    /** Emit the DECISION_SELECTED event with full policy/observation/coordination context. */
    public static void recordDecision(String decisionId, SkeletonDecision decision,
                                      Phase9Observation observation,
                                      CoordinationEvaluation coordination, long tick) {
        if (decision == null) return;
        Map<String, Object> fields = Phase9Telemetry.fields(
            "decision_id", decisionId,
            "tick", tick,
            "entity_id", decision.entityId() == null ? null : decision.entityId().toString(),
            "uuid", decision.entityId() == null ? null : decision.entityId().toString(),
            "entity_type", decision.entityType(),
            "chunk_x", decision.chunkX(),
            "chunk_z", decision.chunkZ(),
            "policy_id", decision.policyId(),
            "observation_schema", decision.observationSchemaId(),
            "published_epoch", decision.publishedEpochId(),
            "published_tick", observation == null ? null : observation.publishedTick(),
            "sampled_server_tick", observation == null ? null : observation.sampledServerTick(),
            "observation_channels", observation == null ? null
                : observation.channels().label(),
            "ordinary_channel_enabled", observation != null
                && observation.channels().ordinaryEnabled(),
            "substrate_channel_enabled", observation != null
                && observation.channels().substrateEnabled(),
            "ledger_channel_enabled", observation != null
                && observation.channels().ledgerEnabled(),
            "observation_published_only", observation != null
                && observation.publishedStateOnly(),
            "requested_action", decision.requestedAction() == null ? null
                : decision.requestedAction().name(),
            "requested_action_id", decision.requestedAction() == null ? null
                : decision.requestedAction().id(),
            "effective_action", decision.effectiveAction() == null ? null
                : decision.effectiveAction().name(),
            "effective_action_id", decision.effectiveAction() == null ? null
                : decision.effectiveAction().id(),
            "status", decision.status() == null ? null : decision.status().name(),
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
            "coordination_evaluation_eligible", coordination != null && coordination.eligible(),
            "coordination_evaluation_reason", coordination == null ? null : coordination.reason(),
            "observed_contribution_ids", decision.observedContributionIds(),
            "observation_contribution_ids", observation == null ? List.of()
                : observation.observedContributionIds(),
            "observation_features", observation == null ? null : observation.features()
        );
        Phase9Telemetry.event(DECISION_SELECTED, fields);
    }

    /** Emit a no-command event for HOLD/fallback decisions that are not dispatched. */
    public static void recordNoCommand(String decisionId, SkeletonDecision decision, long tick) {
        if (decision == null) return;
        Phase9Telemetry.event(NO_PHYSICAL_RESPONSE, Phase9Telemetry.fields(
            "decision_id", decisionId,
            "execution_id", null,
            "tick", tick,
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
     * Record command dispatch/acceptance immediately after the vanilla executor call. If the
     * executor reports false, the command is classified BLOCKED immediately; otherwise a
     * fixed-interval physical measurement is scheduled.
     */
    public static void recordCommand(ServerWorld world, MobEntity mob, LivingEntity target,
                                     SkeletonDecision decision, String decisionId,
                                     SkeletonAction action, boolean accepted,
                                     double beforeX, double beforeY, double beforeZ,
                                     double beforeYaw, double beforePitch,
                                     double targetHealthBefore, long tick, long publishedEpoch) {
        if (mob == null || decision == null) return;
        String executionId = newExecutionId(mob.getUuid(), tick);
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
                false, 0.0, false, false);
            emitTaskOutcome(world, mob, action, executionId, decisionId, tick,
                PHYSICAL_RESPONSE_BLOCKED, false);
            return;
        }
        Pending p = new Pending();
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
        synchronized (Phase9ExecutionTracker.class) {
            PENDING.add(p);
        }
    }

    /** Advance pending fixed-interval physical observations on the server thread. */
    public static synchronized void tick(MinecraftServer server, long tick) {
        if (PENDING.isEmpty()) return;
        Iterator<Pending> it = PENDING.iterator();
        List<Pending> due = new ArrayList<>();
        while (it.hasNext()) {
            Pending p = it.next();
            MobEntity mob = findMob(p.world, p.entityId);
            if (tick >= p.dueTick) {
                if (mob == null) {
                    due.add(p);
                    it.remove();
                    continue;
                }
                samplePhysical(p, mob);
                // Retain the pending measurement through the full due-plus-grace window so
                // delayed physical responses can be observed. Classify once the deadline is
                // reached (or when the entity becomes unavailable, handled above).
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
        for (Pending p : due) {
            complete(p, tick);
        }
    }

    private static void samplePhysical(Pending p, MobEntity mob) {
        if (mob.horizontalCollision) p.sawHorizontalCollision = true;
        if (p.action != null && p.action.isMovement() && mob.getNavigation() != null) {
            // Navigation idle is a current-sample observation, not sticky: an early idle
            // sample must not contaminate a later successfully moving execution.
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

    /** Pure physical-response classification used by the fixed-interval tracker. */
    public static String classifyPhysicalState(SkeletonAction action, double horizontalDisplacement,
                                               double orientationDeltaDeg, boolean collision,
                                               boolean immobilized, boolean attackHit,
                                               boolean projectilePresent) {
        if (action == null) return NO_PHYSICAL_RESPONSE;
        if (action == SkeletonAction.HOLD) return NO_PHYSICAL_RESPONSE;
        if (action.isMovement()) {
            if (horizontalDisplacement >= MOVEMENT_OBSERVED_MIN) return PHYSICAL_RESPONSE_OBSERVED;
            if (collision || immobilized) return PHYSICAL_RESPONSE_BLOCKED;
            return NO_PHYSICAL_RESPONSE;
        }
        if (action == SkeletonAction.AIM) {
            if (orientationDeltaDeg >= AIM_OBSERVED_DEGREES) return PHYSICAL_RESPONSE_OBSERVED;
            if (collision) return PHYSICAL_RESPONSE_BLOCKED;
            return NO_PHYSICAL_RESPONSE;
        }
        if (action == SkeletonAction.FIRE) {
            if (attackHit || projectilePresent) return PHYSICAL_RESPONSE_OBSERVED;
            if (orientationDeltaDeg >= AIM_OBSERVED_DEGREES) return PHYSICAL_RESPONSE_OBSERVED;
            return NO_PHYSICAL_RESPONSE;
        }
        return NO_PHYSICAL_RESPONSE;
    }

    private static void complete(Pending p, long tick) {
        MobEntity mob = findMob(p.world, p.entityId);
        if (mob == null) {
            Phase9Telemetry.event(ACTION_TIMEOUT, Phase9Telemetry.fields(
                "decision_id", p.decisionId,
                "execution_id", p.executionId,
                "tick", tick,
                "entity_id", p.entityId == null ? null : p.entityId.toString(),
                "uuid", p.entityId == null ? null : p.entityId.toString(),
                "action", p.action == null ? null : p.action.name(),
                "timeout", true,
                "physical_response_observed", false,
                "reason", "ENTITY_UNAVAILABLE_AT_SAMPLE",
                "sample_count", p.sampleCount
            ));
            emitTaskOutcome(p.world, null, p.action, p.executionId, p.decisionId, tick,
                ACTION_TIMEOUT, false);
            return;
        }
        if (tick > p.dueTick + Phase9TaskConfig.executionGraceTicks) {
            Phase9Telemetry.event(ACTION_TIMEOUT, Phase9Telemetry.fields(
                "decision_id", p.decisionId,
                "execution_id", p.executionId,
                "tick", tick,
                "entity_id", p.entityId.toString(),
                "uuid", p.entityId.toString(),
                "action", p.action == null ? null : p.action.name(),
                "timeout", true,
                "physical_response_observed", false,
                "reason", "OBSERVATION_DEADLINE_EXCEEDED",
                "sample_count", p.sampleCount
            ));
            emitTaskOutcome(p.world, mob, p.action, p.executionId, p.decisionId, tick,
                ACTION_TIMEOUT, false);
            return;
        }
        double afterX = mob.getX(), afterY = mob.getY(), afterZ = mob.getZ();
        double afterYaw = mob.getYaw(), afterPitch = mob.getPitch();
        double dx = afterX - p.beforeX;
        double dy = afterY - p.beforeY;
        double dz = afterZ - p.beforeZ;
        double horizontal = Math.hypot(dx, dz);
        double yawDelta = Math.abs(wrapDegrees(afterYaw - p.beforeYaw));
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

        String state = classifyPhysicalState(p.action, horizontal, orientationDelta,
            collision, immobilized, attackHit, projectilePresent);
        String reason;
        if (p.action == null) {
            reason = "NULL_ACTION";
        } else if (p.action == SkeletonAction.HOLD) {
            reason = "HOLD_NOOP";
        } else if (p.action.isMovement()) {
            reason = PHYSICAL_RESPONSE_OBSERVED.equals(state)
                ? "MEASURED_HORIZONTAL_DISPLACEMENT"
                : (PHYSICAL_RESPONSE_BLOCKED.equals(state)
                    ? (collision ? "COLLISION_OR_STUCK" : "IMMOBILIZED")
                    : "NO_MEASURED_DISPLACEMENT");
        } else if (p.action == SkeletonAction.AIM) {
            reason = PHYSICAL_RESPONSE_OBSERVED.equals(state)
                ? "MEASURED_ORIENTATION_CHANGE"
                : (PHYSICAL_RESPONSE_BLOCKED.equals(state)
                    ? "COLLISION" : "NO_MEASURED_ORIENTATION_CHANGE");
        } else if (p.action == SkeletonAction.FIRE) {
            if (attackHit) reason = "MEASURED_TARGET_DAMAGE";
            else if (projectilePresent) reason = "MEASURED_PROJECTILE_SPAWN";
            else if (orientationDelta >= AIM_OBSERVED_DEGREES) reason = "MEASURED_AIM_ALIGNMENT_CHANGE";
            else reason = "NO_MEASURED_ATTACK_EFFECT";
        } else {
            reason = "NO_RESPONSE_RULE";
        }
        emitPhysical(state, p, mob, tick, afterX, afterY, afterZ, afterYaw, afterPitch,
            dx, dy, dz, horizontal, yawDelta, pitchDelta, orientationDelta, immobilized,
            collision, navigationFailure, attackAttempted, attackHit, projectilePresent,
            targetHealthAfter, reason, false);
        emitTaskOutcome(p.world, mob, p.action, p.executionId, p.decisionId, tick, state, false);
    }

    private static double targetHealth(Pending p) {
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
                                    boolean attackHit, boolean timeout) {
        Phase9Telemetry.event(PHYSICAL_RESPONSE_BLOCKED, Phase9Telemetry.fields(
            "decision_id", decisionId,
            "execution_id", executionId,
            "tick", tick,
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
            "timeout", timeout
        ));
    }

    private static void emitPhysical(String state, Pending p, MobEntity mob, long tick,
                                     double afterX, double afterY, double afterZ,
                                     double afterYaw, double afterPitch,
                                     double dx, double dy, double dz, double horizontal,
                                     double yawDelta, double pitchDelta,
                                     double orientationDelta, boolean immobilized,
                                     boolean collision, boolean navigationFailure,
                                     boolean attackAttempted, boolean attackHit,
                                     boolean projectilePresent, double targetHealthAfter,
                                     String reason, boolean timeout) {
        Map<String, Object> f = p.base();
        f.put("tick", tick);
        f.put("physical_state", state);
        f.put("physical_response_observed", PHYSICAL_RESPONSE_OBSERVED.equals(state));
        f.put("blocked", PHYSICAL_RESPONSE_BLOCKED.equals(state));
        f.put("reason", reason);
        f.put("timeout", timeout);
        f.put("before_x", p.beforeX);
        f.put("before_y", p.beforeY);
        f.put("before_z", p.beforeZ);
        f.put("before_yaw", p.beforeYaw);
        f.put("before_pitch", p.beforePitch);
        f.put("after_x", afterX);
        f.put("after_y", afterY);
        f.put("after_z", afterZ);
        f.put("after_yaw", afterYaw);
        f.put("after_pitch", afterPitch);
        f.put("dx", dx);
        f.put("dy", dy);
        f.put("dz", dz);
        f.put("horizontal_displacement", horizontal);
        f.put("vertical_displacement", dy);
        f.put("orientation_delta_yaw_deg", yawDelta);
        f.put("orientation_delta_pitch_deg", pitchDelta);
        f.put("orientation_delta_deg", orientationDelta);
        f.put("immobilized", immobilized);
        f.put("horizontal_collision", collision);
        f.put("collision", collision);
        f.put("navigation_failure", navigationFailure);
        f.put("sample_count", p.sampleCount);
        f.put("attack_attempted", attackAttempted);
        f.put("attack_hit", attackHit);
        f.put("projectile_observed", projectilePresent);
        f.put("target_health_before", p.targetHealthBefore);
        f.put("target_health_after", targetHealthAfter);
        f.put("task_id", Phase9TaskConfig.taskId);
        Phase9Telemetry.event(state, f);
    }

    private static void emitTaskOutcome(ServerWorld world, MobEntity mob, SkeletonAction action,
                                        String executionId, String decisionId, long tick,
                                        String physicalState, boolean timeout) {
        double x = mob == null ? Double.NaN : mob.getX();
        double y = mob == null ? Double.NaN : mob.getY();
        double z = mob == null ? Double.NaN : mob.getZ();
        double distance = Double.NaN;
        boolean within = false;
        if (mob != null && Phase9TaskConfig.taskEnabled) {
            double dx = x - Phase9TaskConfig.zoneX;
            double dy = y - Phase9TaskConfig.zoneY;
            double dz = z - Phase9TaskConfig.zoneZ;
            distance = Math.sqrt(dx * dx + dy * dy + dz * dz);
            within = distance <= Phase9TaskConfig.zoneRadius;
        }
        boolean taskSuccess = Phase9TaskConfig.taskEnabled && within;
        Phase9Telemetry.event(TASK_OUTCOME_RECORDED, Phase9Telemetry.fields(
            "decision_id", decisionId,
            "execution_id", executionId,
            "tick", tick,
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

    private static double wrapDegrees(double value) {
        double v = value % 360.0;
        if (v >= 180.0) v -= 360.0;
        if (v < -180.0) v += 360.0;
        return v;
    }

    public static synchronized int pendingCount() { return PENDING.size(); }

    /** Cancel all pending measurements at server stop; emits ACTION_TIMEOUT for each. */
    public static synchronized void clear(MinecraftServer server, long tick) {
        for (Pending p : PENDING) {
            Phase9Telemetry.event(ACTION_TIMEOUT, Phase9Telemetry.fields(
                "decision_id", p.decisionId,
                "execution_id", p.executionId,
                "tick", tick,
                "entity_id", p.entityId == null ? null : p.entityId.toString(),
                "uuid", p.entityId == null ? null : p.entityId.toString(),
                "action", p.action == null ? null : p.action.name(),
                "timeout", true,
                "physical_response_observed", false,
                "reason", "SERVER_STOPPING",
                "sample_count", p.sampleCount
            ));
        }
        PENDING.clear();
    }

    public static synchronized void resetForTests() {
        PENDING.clear();
        DECISION_SEQ.set(0L);
        EXECUTION_SEQ.set(0L);
    }
}
