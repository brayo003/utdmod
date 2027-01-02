package com.utdmod.marl.phase10;

import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.SkeletonDecision;

import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import java.util.Iterator;
import java.util.List;
import java.util.ArrayList;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

/** Linked decision/execution telemetry with repeated measured physical samples. */
public final class Phase10ExecutionTracker {
    /** Leaves time inside the coordinator's 240-tick stage budget for production publication. */
    public static final int DESTINATION_TIMEOUT_TICKS = 220;
    /** Minecraft path nodes can stop at a nearby block center; require a measured 2-block radius. */
    public static final double ARRIVAL_TOLERANCE_BLOCKS = 2.0;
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
    private Phase10ExecutionTracker() {}

    private static final class Pending {
        String decisionId, executionId, episodeId;
        UUID agentId;
        int stageId;
        SkeletonAction action;
        ServerWorld world;
        long startTick, nextSampleTick;
        int sampleCount;
        double beforeX, beforeY, beforeZ, targetX, targetZ, maxDisplacement;
        boolean collision, navigationFailure;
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
        Pending p = new Pending();
        p.episodeId = episodeId; p.stageId = stageId; p.decisionId = decisionId;
        p.executionId = executionId; p.agentId = mob.getUuid(); p.action = action; p.world = world;
        p.startTick = tick; p.nextSampleTick = tick + 10;
        p.beforeX = mob.getX(); p.beforeY = mob.getY(); p.beforeZ = mob.getZ();
        p.targetX = targetX; p.targetZ = targetZ;
        p.listener = listener;
        PENDING.add(p);
        return executionId;
    }

    public static synchronized void tick(MinecraftServer server, long tick) {
        Iterator<Pending> it = PENDING.iterator();
        while (it.hasNext()) {
            Pending p = it.next();
            if (tick < p.nextSampleTick && tick - p.startTick < DESTINATION_TIMEOUT_TICKS) continue;
            MobEntity mob = find(p.world, p.agentId);
            if (mob == null) {
                if (tick - p.startTick >= DESTINATION_TIMEOUT_TICKS) {
                    emitTimeout(p, tick, "ENTITY_UNAVAILABLE");
                    if (p.listener != null) p.listener.completed(new ExecutionResult(p.episodeId,
                        p.stageId, p.decisionId, p.executionId, p.agentId, true,
                        p.maxDisplacement >= 0.25, false, Double.NaN, Double.NaN, Double.NaN,
                        tick, "ENTITY_UNAVAILABLE"));
                    it.remove();
                }
                continue;
            }
            p.sampleCount++;
            p.collision |= mob.horizontalCollision;
            p.navigationFailure = p.action != null && p.action.isMovement()
                && mob.getNavigation() != null && mob.getNavigation().isIdle();
            var path = mob.getNavigation() == null ? null : mob.getNavigation().getCurrentPath();
            double displacement = Math.hypot(mob.getX() - p.beforeX, mob.getZ() - p.beforeZ);
            p.maxDisplacement = Math.max(p.maxDisplacement, displacement);
            boolean reached = Math.hypot(mob.getX() - p.targetX, mob.getZ() - p.targetZ)
                <= ARRIVAL_TOLERANCE_BLOCKS;
            boolean response = displacement >= 0.25;
            String state = reached ? STAGE_TARGET_REACHED
                : response ? PHYSICAL_RESPONSE_OBSERVED
                : (p.collision || p.navigationFailure ? PHYSICAL_RESPONSE_BLOCKED : NO_PHYSICAL_RESPONSE);
            Phase10Telemetry.event(state, Phase10Telemetry.fields(
                "episode_id", p.episodeId, "stage_id", p.stageId,
                "decision_id", p.decisionId, "execution_id", p.executionId,
                "agent_uuid", p.agentId.toString(), "tick", tick,
                "position_before", List.of(p.beforeX, p.beforeY, p.beforeZ),
                "position_after", List.of(mob.getX(), mob.getY(), mob.getZ()),
                "displacement", displacement, "collision", mob.horizontalCollision,
                "navigation_status", mob.getNavigation() == null ? "UNAVAILABLE"
                    : (mob.getNavigation().isIdle() ? "IDLE" : "MOVING"),
                "navigation_path_target", path == null || path.getTarget() == null ? null
                    : List.of(path.getTarget().getX(), path.getTarget().getY(), path.getTarget().getZ()),
                "navigation_path_length", path == null ? 0 : path.getLength(),
                "navigation_path_node_index", path == null ? -1 : path.getCurrentNodeIndex(),
                "navigation_failure", p.navigationFailure, "sample_index", p.sampleCount,
                "destination_reached", reached, "destination_x", p.targetX, "destination_z", p.targetZ));
            if (reached || tick - p.startTick >= DESTINATION_TIMEOUT_TICKS) {
                String reason = reached ? null : "DESTINATION_NOT_REACHED_AT_NAVIGATION_DEADLINE";
                if (!reached) emitTimeout(p, tick, reason);
                if (p.listener != null) p.listener.completed(new ExecutionResult(p.episodeId,
                    p.stageId, p.decisionId, p.executionId, p.agentId, true, response,
                    reached, mob.getX(), mob.getY(), mob.getZ(), tick, reason));
                it.remove();
            } else {
                p.nextSampleTick += 5;
            }
        }
    }

    private static MobEntity find(ServerWorld world, UUID id) {
        Entity e = world == null ? null : world.getEntity(id);
        return e instanceof MobEntity m && m.isAlive() ? m : null;
    }
    private static void emitTimeout(Pending p, long tick, String reason) {
        Phase10Telemetry.event(ACTION_TIMEOUT, Phase10Telemetry.fields(
            "episode_id", p.episodeId, "stage_id", p.stageId,
            "decision_id", p.decisionId, "execution_id", p.executionId,
            "agent_uuid", p.agentId.toString(), "tick", tick, "reason", reason,
            "sample_count", p.sampleCount, "physical_response_observed", p.maxDisplacement >= 0.25));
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
    public static synchronized void resetForTests() { PENDING.clear(); IDS.set(0L); }
}
