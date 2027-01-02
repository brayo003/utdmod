package com.utdmod.marl.phase10;

import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonDecision;

import net.minecraft.entity.Entity;
import net.minecraft.entity.ai.pathing.EntityNavigation;
import net.minecraft.entity.ai.pathing.Path;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Linked decision/execution telemetry with measured physical settlement.
 *
 * <p>A movement command completes only when, on {@value #STABILITY_SAMPLES} consecutive
 * server ticks, the entity is (a) within {@value #ARRIVAL_TOLERANCE_BLOCKS} blocks of the
 * commanded destination, (b) its navigation controller is idle and no longer following the
 * previous destination path, and (c) its horizontal position stays within
 * {@value #STABILITY_TOLERANCE_BLOCKS} blocks of the first sample in that stable window.
 * Entity disappearance fails immediately; timeout fails closed. Each server tick is
 * evaluated (no sampling gaps).
 */
public final class Phase10ExecutionTracker {
    /** Leaves time inside the coordinator's 240-tick stage budget for production publication. */
    public static final int DESTINATION_TIMEOUT_TICKS = 220;
    /** Measured arrival tolerance around the commanded destination (Minecraft path node radius). */
    public static final double ARRIVAL_TOLERANCE_BLOCKS = 2.0;
    /** Maximum horizontal drift allowed across the consecutive stability window. */
    public static final double STABILITY_TOLERANCE_BLOCKS = 0.05;
    /** Number of consecutive server-tick samples required for settled arrival. */
    public static final int STABILITY_SAMPLES = 5;
    public static final String DECISION_SELECTED = "DECISION_SELECTED";
    public static final String COMMAND_ACCEPTED = "COMMAND_ACCEPTED";
    public static final String PHYSICAL_RESPONSE_OBSERVED = "PHYSICAL_RESPONSE_OBSERVED";
    public static final String PHYSICAL_RESPONSE_BLOCKED = "PHYSICAL_RESPONSE_BLOCKED";
    public static final String NO_PHYSICAL_RESPONSE = "NO_PHYSICAL_RESPONSE";
    public static final String ACTION_TIMEOUT = "ACTION_TIMEOUT";
    public static final String STAGE_TARGET_REACHED = "STAGE_TARGET_REACHED";
    public static final String TASK_STAGE_OUTCOME_RECORDED = "TASK_STAGE_OUTCOME_RECORDED";
    public static final String TASK_EPISODE_OUTCOME_RECORDED = "TASK_EPISODE_OUTCOME_RECORDED";
    private static final AtomicLong IDS = new AtomicLong();
    private static final List<Pending> PENDING = new ArrayList<>();
    @FunctionalInterface public interface CompletionListener { void completed(ExecutionResult result); }
    public record ExecutionResult(String episodeId, int stageId, String decisionId,
                                  String executionId, UUID agentId, boolean commandAccepted,
                                  boolean physicalResponse, boolean destinationReached,
                                  double finalX, double finalY, double finalZ,
                                  long tick, String failureReason) {}

    /** Server-thread entity/navigation sample used by the settlement state machine. */
    record Sample(boolean present, double x, double y, double z,
                  boolean navigationAvailable, boolean navigationIdle,
                  boolean followingPath, boolean pathFinished,
                  boolean pathTargetNearDestination, boolean horizontalCollision) {
        static Sample absent() {
            return new Sample(false, Double.NaN, Double.NaN, Double.NaN,
                false, false, false, true, false, false);
        }
    }

    @FunctionalInterface
    interface EntitySampler {
        Sample sample(ServerWorld world, UUID agentId, double targetX, double targetZ);
    }

    private static final EntitySampler REAL_SAMPLER = Phase10ExecutionTracker::sampleReal;
    private static volatile EntitySampler sampler = REAL_SAMPLER;

    private Phase10ExecutionTracker() {}

    private static final class Pending {
        String decisionId, executionId, episodeId;
        UUID agentId;
        int stageId;
        SkeletonAction action;
        ServerWorld world;
        long startTick;
        int sampleCount;
        int stableSamples;
        double stabilityAnchorX, stabilityAnchorZ;
        double beforeX, beforeY, beforeZ, targetX, targetZ, maxDisplacement;
        boolean collision;
        CompletionListener listener;
    }

    private static String id(String prefix, UUID agent, long tick) {
        return prefix + "-" + IDS.incrementAndGet() + "-t" + tick + "-"
            + (agent == null ? "none" : agent.toString().substring(0, 8));
    }

    public static String recordDecision(String episodeId, int stageId, SkeletonDecision decision,
                                        Phase10Observation observation, long tick) {
        String decisionId = id("decision", decision == null ? null : decision.entityId(), tick);
        Phase10Telemetry.event(DECISION_SELECTED, Phase10Telemetry.fields(
            "episode_id", episodeId, "stage_id", stageId, "decision_id", decisionId,
            "agent_uuid", decision == null || decision.entityId() == null ? null : decision.entityId().toString(),
            "tick", tick, "requested_action", decision == null || decision.requestedAction() == null
                ? null : decision.requestedAction().name(),
            "effective_action", decision == null || decision.effectiveAction() == null
                ? null : decision.effectiveAction().name(),
            "decision_status", decision == null || decision.status() == null
                ? null : decision.status().name(),
            "probabilities", decision == null ? null : decision.actionProbabilities(),
            "policy_id", decision == null ? null : decision.policyId(),
            "observation_schema", observation == null ? null : observation.schemaId(),
            "published_epoch", observation == null ? null : observation.publishedEpochId(),
            "observation_epoch", observation == null ? null : observation.publishedEpochId(),
            "observed_contribution_ids", observation == null ? List.of()
                : observation.observedContributionIds(),
            "coordination_enabled", false, "coordination_reason", "PHASE10_LEARNED_ONLY",
            "observation_features", observation == null ? null : observation.features()));
        return decisionId;
    }

    public static synchronized String recordCommand(String episodeId, int stageId,
            String decisionId, ServerWorld world, MobEntity mob, SkeletonAction action,
            boolean accepted, double targetX, double targetZ, long tick) {
        return recordCommand(episodeId, stageId, decisionId, world, mob, action, accepted,
            targetX, targetZ, tick, null);
    }

    public static synchronized String recordCommand(String episodeId, int stageId,
            String decisionId, ServerWorld world, MobEntity mob, SkeletonAction action,
            boolean accepted, double targetX, double targetZ, long tick,
            CompletionListener listener) {
        String executionId = id("execution", mob == null ? null : mob.getUuid(), tick);
        Phase10Telemetry.event(COMMAND_ACCEPTED, Phase10Telemetry.fields(
            "episode_id", episodeId, "stage_id", stageId, "decision_id", decisionId,
            "execution_id", executionId, "agent_uuid", mob == null ? null : mob.getUuid().toString(),
            "requested_action", action == null ? null : action.name(), "command_accepted", accepted,
            "tick", tick, "position_before", mob == null ? null
                : List.of(mob.getX(), mob.getY(), mob.getZ())));
        if (!accepted || mob == null || world == null) {
            if (listener != null) listener.completed(new ExecutionResult(episodeId, stageId,
                decisionId, executionId, mob == null ? null : mob.getUuid(), false,
                false, false, mob == null ? Double.NaN : mob.getX(),
                mob == null ? Double.NaN : mob.getY(), mob == null ? Double.NaN : mob.getZ(),
                tick, "COMMAND_REJECTED_OR_ENTITY_UNAVAILABLE"));
            return executionId;
        }
        registerPending(episodeId, stageId, decisionId, executionId, mob.getUuid(), action,
            world, mob.getX(), mob.getY(), mob.getZ(), targetX, targetZ, tick, listener);
        return executionId;
    }

    /** Package-private deterministic seam used by settlement state-machine tests. */
    static synchronized String recordCommandForTests(String episodeId, int stageId,
            String decisionId, UUID agentId, SkeletonAction action, double x, double y,
            double z, double targetX, double targetZ, long tick, CompletionListener listener) {
        String executionId = id("execution", agentId, tick);
        registerPending(episodeId, stageId, decisionId, executionId, agentId, action,
            null, x, y, z, targetX, targetZ, tick, listener);
        return executionId;
    }

    private static void registerPending(String episodeId, int stageId, String decisionId,
            String executionId, UUID agentId, SkeletonAction action, ServerWorld world,
            double x, double y, double z, double targetX, double targetZ, long tick,
            CompletionListener listener) {
        // A newer movement command supersedes any still-pending command for the same agent.
        // The old callback is failed closed and removed so it can never complete the new command.
        Iterator<Pending> existing = PENDING.iterator();
        while (existing.hasNext()) {
            Pending old = existing.next();
            if (!agentId.equals(old.agentId)) continue;
            existing.remove();
            emitTimeout(old, tick, "SUPERSEDED_BY_NEW_COMMAND");
            if (old.listener != null) old.listener.completed(new ExecutionResult(
                old.episodeId, old.stageId, old.decisionId, old.executionId, old.agentId,
                true, old.maxDisplacement >= 0.25, false, x, y, z,
                tick, "SUPERSEDED_BY_NEW_COMMAND"));
        }
        Pending p = new Pending();
        p.episodeId = episodeId; p.stageId = stageId; p.decisionId = decisionId;
        p.executionId = executionId; p.agentId = agentId; p.action = action; p.world = world;
        p.startTick = tick; p.beforeX = x; p.beforeY = y; p.beforeZ = z;
        p.targetX = targetX; p.targetZ = targetZ; p.listener = listener;
        PENDING.add(p);
    }

    public static synchronized void tick(MinecraftServer server, long tick) {
        Iterator<Pending> it = PENDING.iterator();
        while (it.hasNext()) {
            Pending p = it.next();
            Sample sample = sampler.sample(p.world, p.agentId, p.targetX, p.targetZ);
            if (!sample.present()) {
                // Entity disappearance fails closed immediately; never wait for timeout.
                emitTimeout(p, tick, "ENTITY_UNAVAILABLE");
                if (p.listener != null) p.listener.completed(new ExecutionResult(p.episodeId,
                    p.stageId, p.decisionId, p.executionId, p.agentId, true,
                    p.maxDisplacement >= 0.25, false, Double.NaN, Double.NaN, Double.NaN,
                    tick, "ENTITY_UNAVAILABLE"));
                it.remove();
                continue;
            }
            p.sampleCount++;
            p.collision |= sample.horizontalCollision();
            double displacement = Math.hypot(sample.x() - p.beforeX, sample.z() - p.beforeZ);
            p.maxDisplacement = Math.max(p.maxDisplacement, displacement);
            double remaining = Math.hypot(sample.x() - p.targetX, sample.z() - p.targetZ);
            boolean withinArrivalTolerance = remaining <= ARRIVAL_TOLERANCE_BLOCKS;
            boolean movementCommand = p.action != null && p.action.isMovement();
            boolean navigationSettled = navigationSettled(sample);
            boolean stable = withinArrivalTolerance && navigationSettled;
            if (stable) {
                if (p.stableSamples == 0) {
                    p.stabilityAnchorX = sample.x();
                    p.stabilityAnchorZ = sample.z();
                    p.stableSamples = 1;
                } else if (Math.hypot(sample.x() - p.stabilityAnchorX,
                        sample.z() - p.stabilityAnchorZ) <= STABILITY_TOLERANCE_BLOCKS) {
                    p.stableSamples++;
                } else {
                    p.stabilityAnchorX = sample.x();
                    p.stabilityAnchorZ = sample.z();
                    p.stableSamples = 1;
                }
            } else {
                p.stableSamples = 0;
            }
            boolean reached = withinArrivalTolerance && navigationSettled
                && (!movementCommand || p.stableSamples >= STABILITY_SAMPLES);
            boolean response = displacement >= 0.25;
            boolean navigationFailure = movementCommand
                && (!sample.navigationAvailable() || (p.action == SkeletonAction.HOLD));
            String state = reached ? STAGE_TARGET_REACHED
                : response ? PHYSICAL_RESPONSE_OBSERVED
                : (sample.horizontalCollision() || navigationFailure
                    ? PHYSICAL_RESPONSE_BLOCKED : NO_PHYSICAL_RESPONSE);
            Path path = p.world == null ? null
                : currentPath(p.world, p.agentId);
            Phase10Telemetry.event(state, Phase10Telemetry.fields(
                "episode_id", p.episodeId, "stage_id", p.stageId,
                "decision_id", p.decisionId, "execution_id", p.executionId,
                "agent_uuid", p.agentId.toString(), "tick", tick,
                "position_before", List.of(p.beforeX, p.beforeY, p.beforeZ),
                "position_after", List.of(sample.x(), sample.y(), sample.z()),
                "displacement", displacement, "collision", sample.horizontalCollision(),
                "navigation_status", !sample.navigationAvailable() ? "UNAVAILABLE"
                    : (sample.navigationIdle() ? "IDLE" : "MOVING"),
                "navigation_path_target", path == null || path.getTarget() == null ? null
                    : List.of(path.getTarget().getX(), path.getTarget().getY(), path.getTarget().getZ()),
                "navigation_path_length", path == null ? 0 : path.getLength(),
                "navigation_path_node_index", path == null ? -1 : path.getCurrentNodeIndex(),
                "navigation_failure", navigationFailure, "sample_index", p.sampleCount,
                "within_arrival_tolerance", withinArrivalTolerance,
                "navigation_settled", navigationSettled,
                "stable_sample_count", p.stableSamples,
                "stability_required_samples", STABILITY_SAMPLES,
                "destination_reached", reached, "destination_x", p.targetX,
                "destination_z", p.targetZ));
            boolean timeout = tick - p.startTick >= DESTINATION_TIMEOUT_TICKS;
            if (reached || timeout) {
                String reason = reached ? null : "DESTINATION_NOT_REACHED_AT_NAVIGATION_DEADLINE";
                if (!reached) emitTimeout(p, tick, reason);
                if (p.listener != null) p.listener.completed(new ExecutionResult(p.episodeId,
                    p.stageId, p.decisionId, p.executionId, p.agentId, true, response,
                    reached, sample.x(), sample.y(), sample.z(), tick, reason));
                it.remove();
            }
        }
    }

    private static boolean navigationSettled(Sample sample) {
        return sample.navigationIdle() && !sample.followingPath()
            && !sample.pathTargetNearDestination()
            && (sample.pathFinished() || sample.navigationIdle());
    }

    private static Sample sampleReal(ServerWorld world, UUID agentId,
                                     double targetX, double targetZ) {
        Entity entity = world == null ? null : world.getEntity(agentId);
        if (!(entity instanceof MobEntity mob) || !mob.isAlive()) return Sample.absent();
        EntityNavigation navigation = mob.getNavigation();
        boolean navAvailable = navigation != null;
        boolean idle = !navAvailable || navigation.isIdle();
        boolean following = navAvailable && navigation.isFollowingPath();
        Path path = navAvailable ? navigation.getCurrentPath() : null;
        boolean finished = path == null || path.isFinished();
        boolean targetNear = false;
        if (path != null && !path.isFinished() && path.getTarget() != null) {
            double dx = (path.getTarget().getX() + 0.5) - targetX;
            double dz = (path.getTarget().getZ() + 0.5) - targetZ;
            targetNear = Math.hypot(dx, dz) <= ARRIVAL_TOLERANCE_BLOCKS;
        }
        return new Sample(true, mob.getX(), mob.getY(), mob.getZ(),
            navAvailable, idle, following, finished, targetNear, mob.horizontalCollision);
    }

    private static Path currentPath(ServerWorld world, UUID agentId) {
        if (world == null) return null;
        Entity entity = world.getEntity(agentId);
        if (!(entity instanceof MobEntity mob) || mob.getNavigation() == null) return null;
        return mob.getNavigation().getCurrentPath();
    }

    private static void emitTimeout(Pending p, long tick, String reason) {
        Phase10Telemetry.event(ACTION_TIMEOUT, Phase10Telemetry.fields(
            "episode_id", p.episodeId, "stage_id", p.stageId,
            "decision_id", p.decisionId, "execution_id", p.executionId,
            "agent_uuid", p.agentId.toString(), "tick", tick, "reason", reason,
            "sample_count", p.sampleCount, "physical_response_observed",
            p.maxDisplacement >= 0.25));
    }
    public static void recordTaskStage(String episodeId, int stageId, String outcome, boolean success) {
        Phase10Telemetry.event(TASK_STAGE_OUTCOME_RECORDED, Phase10Telemetry.fields(
            "episode_id", episodeId, "stage_id", stageId, "outcome", outcome, "success", success));
    }
    public static void recordTaskEpisode(String episodeId, boolean success, String outcome) {
        Phase10Telemetry.event(TASK_EPISODE_OUTCOME_RECORDED, Phase10Telemetry.fields(
            "episode_id", episodeId, "success", success, "outcome", outcome));
    }
    public static synchronized int pendingCount() { return PENDING.size(); }
    public static synchronized void resetForTests() {
        PENDING.clear(); IDS.set(0L); sampler = REAL_SAMPLER;
    }
    /** Package-private test seam; production always uses the real entity sampler. */
    static synchronized void setEntitySamplerForTests(EntitySampler replacement) {
        sampler = replacement == null ? REAL_SAMPLER : replacement;
    }
}
