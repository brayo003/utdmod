package com.utdmod.marl;

import com.utdmod.core.TensionTraceClock;
import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.SpatialBehaviorHelper;
import com.utdmod.marl.phase2.Phase2CombatFeatures;
import com.utdmod.marl.phase2.Phase2MlpSkeletonPolicy;
import com.utdmod.marl.phase2.Phase2Observation;
import com.utdmod.marl.phase2.Phase2ObservationAdapter;
import com.utdmod.marl.phase2.Phase2PolicyModel;
import com.utdmod.marl.comm.CoordinationEvaluation;
import com.utdmod.marl.comm.MarlPhase8Telemetry;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.marl.comm.SkeletonCoordinationLayer;
import com.utdmod.marl.phase9.Phase9Channels;
import com.utdmod.marl.phase9.Phase9ExecutionTracker;
import com.utdmod.marl.phase9.Phase9MlpSkeletonPolicy;
import com.utdmod.marl.phase9.Phase9Observation;
import com.utdmod.marl.phase9.Phase9ObservationAdapter;
import com.utdmod.marl.phase9.Phase9ObservationConfig;
import com.utdmod.marl.phase10.Phase10ObservationConfig;
import com.utdmod.marl.phase9.Phase9PolicyModel;
import com.utdmod.marl.phase9.Phase9Telemetry;
import com.utdmod.marl.phase10.Phase10ExecutionTracker;
import com.utdmod.marl.phase10.Phase10MlpSkeletonPolicy;
import com.utdmod.marl.phase10.Phase10Observation;
import com.utdmod.marl.phase10.Phase10ObservationAdapter;
import com.utdmod.marl.phase10.Phase10ObservationConfig;
import com.utdmod.marl.phase10.Phase10PolicyModel;
import com.utdmod.marl.phase10.Phase10ReciprocalRuntime;
import com.utdmod.marl.phase10.Phase10StageScheduler;
import com.utdmod.marl.phase10.Phase10StageRegistry;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.item.Items;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/** Runtime facade for the separate MARL skeleton controller. Default disabled. */
public final class MarlSkeletonService {
    private static MarlTelemetry telemetry = new MarlTelemetry();
    private static MarlSkeletonController controller;

    private MarlSkeletonService() {}

    public static synchronized MarlSkeletonController controller() {
        if (controller == null) {
            controller = buildController();
        }
        return controller;
    }

    private static MarlSkeletonController buildController() {
        if (MarlSkeletonConfig.isPhase10Enabled()) {
            try {
                String configured = Phase10ObservationConfig.modelPath;
                Phase10PolicyModel model;
                if (configured != null && !configured.isBlank()) {
                    String digest = Phase10ObservationConfig.modelSha256;
                    if (digest == null || digest.isBlank()) {
                        throw new IllegalStateException("explicit Phase 10 model path requires "
                            + Phase10ObservationConfig.KEY_MODEL_SHA256);
                    }
                    model = Phase10PolicyModel.loadVerified(java.nio.file.Path.of(configured), digest);
                } else {
                    if (Phase10ObservationConfig.modelSha256 != null
                        && !Phase10ObservationConfig.modelSha256.isBlank()) {
                        throw new IllegalStateException("Phase 10 model SHA-256 configured without model path");
                    }
                    model = Phase10PolicyModel.loadBundled();
                }
                return MarlSkeletonController.forPhase10(new Phase10MlpSkeletonPolicy(model),
                    telemetry, MarlSkeletonConfig.decisionCooldownTicks);
            } catch (Throwable failure) {
                return MarlSkeletonController.forPhase10(null, telemetry,
                    MarlSkeletonConfig.decisionCooldownTicks);
            }
        }
        if (MarlSkeletonConfig.isPhase9Enabled()) {
            try {
                String configured = Phase9ObservationConfig.modelPath;
                Phase9PolicyModel model = (configured != null && !configured.isBlank())
                    ? Phase9PolicyModel.load(java.nio.file.Path.of(configured))
                    : Phase9PolicyModel.loadBundled();
                Phase9MlpSkeletonPolicy policy = new Phase9MlpSkeletonPolicy(model);
                return MarlSkeletonController.forPhase9(policy, telemetry,
                    MarlSkeletonConfig.decisionCooldownTicks);
            } catch (Throwable failure) {
                return MarlSkeletonController.forPhase9(null, telemetry,
                    MarlSkeletonConfig.decisionCooldownTicks);
            }
        }
        if (MarlSkeletonConfig.isPhase2Enabled()) {
            try {
                Phase2PolicyModel model = Phase2PolicyModel.loadBundled();
                Phase2MlpSkeletonPolicy policy = new Phase2MlpSkeletonPolicy(model);
                return MarlSkeletonController.forPhase2(policy, telemetry,
                    MarlSkeletonConfig.decisionCooldownTicks);
            } catch (Throwable failure) {
                // Fail closed: an opt-in Phase 2 request with a missing/broken model
                // still yields a schema-gated HOLD-only controller.
                return MarlSkeletonController.forPhase2(null, telemetry,
                    MarlSkeletonConfig.decisionCooldownTicks);
            }
        }
        try {
            MarlModel model = MarlModel.loadBundled();
            RecoveredSkeletonPolicy policy = new RecoveredSkeletonPolicy(model);
            return new MarlSkeletonController(policy, telemetry,
                MarlSkeletonConfig.decisionCooldownTicks);
        } catch (Throwable failure) {
            return new MarlSkeletonController(null, telemetry,
                MarlSkeletonConfig.decisionCooldownTicks);
        }
    }

    public static synchronized MarlTelemetry telemetry() { return telemetry; }

    public static void registerLifecycle() {
        ServerEntityEvents.ENTITY_UNLOAD.register((Entity entity, ServerWorld world) -> {
            if (entity != null) {
                controller().removeEntity(entity.getUuid());
                Phase10StageRegistry.remove(entity.getUuid());
                Phase10ReciprocalRuntime.abortAgent(entity.getUuid(), "ENTITY_UNLOAD");
                SkeletonContributionService.onEntityUnload(entity.getUuid());
            }
        });
        ServerWorldEvents.UNLOAD.register((server, world) ->
            Phase10ReciprocalRuntime.abortWorld(world, "WORLD_UNLOAD"));
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> clear());
        SkeletonContributionService.registerLifecycle();
    }

    public static void clear() {
        synchronized (MarlSkeletonService.class) {
            Phase10ReciprocalRuntime.abortAll("SERVICE_CLEAR");
            if (controller != null) controller.clear();
            SkeletonContributionService.clear();
            Phase10StageRegistry.clear();
            Phase10ExecutionTracker.resetForTests();
            Phase9ExecutionTracker.resetForTests();
            Phase10ExecutionTracker.resetForTests();
        }
    }

    /** Explicit opt-in activation; ordinary/default controller configuration is not changed. */
    public static Phase10ReciprocalRuntime.Activation activateReciprocalExperiment(
            ServerWorld world, String experimentId, String candidateId,
            java.nio.file.Path modelPath, String expectedSha256,
            java.util.UUID agentA, java.util.UUID agentB, double cueA, double cueB,
            double originX, double originY, double originZ, double branchDistance) {
        return Phase10ReciprocalRuntime.activate(world, experimentId, candidateId,
            modelPath, expectedSha256, agentA, agentB, cueA, cueB,
            originX, originY, originZ, branchDistance);
    }

    public static Phase10ReciprocalRuntime.Activation activateReciprocalExperiment(
            ServerWorld world, String experimentId, String candidateId,
            java.nio.file.Path modelPath, String expectedSha256,
            java.util.UUID agentA, java.util.UUID agentB, double cueA, double cueB,
            double originX, double originY, double originZ, double branchDistance,
            String condition) {
        return Phase10ReciprocalRuntime.activate(world, experimentId, candidateId,
            modelPath, expectedSha256, agentA, agentB, cueA, cueB,
            originX, originY, originZ, branchDistance, condition);
    }

    /** Test seam: rebuild controller after config changes. Does not enable the feature. */
    public static synchronized void resetForTests() {
        telemetry = new MarlTelemetry();
        controller = buildController();
    }

    /** Emit a bounded contribution from this skeleton's own observation/action state. */
    private static void emitContribution(ServerWorld world, MobEntity mob, LivingEntity target,
                                         long tick, SkeletonAction previousAction) {
        if (!SkeletonContributionConfigChannel.enabled()) return;
        boolean engaged = mob.isUsingItem()
            || (previousAction != null && previousAction != SkeletonAction.HOLD);
        SkeletonContributionService.maybeContribute(world, mob, target, tick, engaged);
    }

    /** Local indirection keeps the config reference explicit and inspectable. */
    private static final class SkeletonContributionConfigChannel {
        static boolean enabled() {
            return com.utdmod.marl.comm.SkeletonContributionConfig.enabled;
        }
    }

    private static void observeTelemetry(String phase, ChunkTensionData data, MobEntity mob,
                                         LivingEntity target, boolean hasLos, long tick,
                                         ChunkPos chunkPos) {
        if (!MarlPhase8Telemetry.isEnabled()) return;
        SubstrateState published = data == null || data.getPublishedSubstrateView() == null
            ? null : data.getPublishedSubstrateView().get(chunkPos);
        MarlPhase8Telemetry.event("skeleton_observed", MarlPhase8Telemetry.fields(
            "phase", phase,
            "tick", tick,
            "entity_id", mob.getUuid().toString(),
            "entity_type", mob.getType().toString(),
            "chunk_x", chunkPos.x,
            "chunk_z", chunkPos.z,
            "x", mob.getX(),
            "y", mob.getY(),
            "z", mob.getZ(),
            "health", mob.getHealth(),
            "max_health", mob.getMaxHealth(),
            "target_id", target == null ? null : target.getUuid().toString(),
            "has_target", target != null && target.isAlive(),
            "has_line_of_sight", hasLos,
            "published_epoch", data == null ? 0L : data.getPublishedEpochId(),
            "published_tick", data == null ? 0L : data.getPublishedTick(),
            "published_chunk_activation", published == null ? 0.0 : published.getActivation(),
            "published_ledger_entries", data == null ? 0
                : data.getPublishedSkeletonContributions(chunkPos).size()
        ));
    }

    private static void decisionTelemetry(String phase, SkeletonDecision decision,
                                          CoordinationEvaluation coordination, long tick) {
        if (decision == null || !MarlPhase8Telemetry.isEnabled()) return;
        MarlPhase8Telemetry.event("policy_decision", MarlPhase8Telemetry.fields(
            "phase", phase,
            "tick", tick,
            "entity_id", decision.entityId() == null ? null : decision.entityId().toString(),
            "entity_type", decision.entityType(),
            "chunk_x", decision.chunkX(),
            "chunk_z", decision.chunkZ(),
            "published_epoch", decision.publishedEpochId(),
            "observation_schema", decision.observationSchemaId(),
            "policy_id", decision.policyId(),
            "requested_action", decision.requestedAction() == null ? null
                : decision.requestedAction().name(),
            "effective_action", decision.effectiveAction() == null ? null
                : decision.effectiveAction().name(),
            "status", decision.status() == null ? null : decision.status().name(),
            "reason", decision.reason(),
            "action_probabilities", decision.actionProbabilities(),
            "coordination_applied", decision.coordinationApplied(),
            "coordination_reason", decision.coordinationReason(),
            "coordination_recommended_action", decision.coordinationRecommendedAction() == null
                ? null : decision.coordinationRecommendedAction().name(),
            "coordination_salience", decision.coordinationSalience(),
            "coordination_enabled",
            com.utdmod.marl.comm.SkeletonContributionConfig.coordinationEnabled,
            "observed_contribution_ids", decision.observedContributionIds(),
            "coordination_observed_count",
            coordination == null ? 0 : coordination.observed().size(),
            "policy_incorporated", true
        ));
    }

    private static void executionTelemetry(String phase, MobEntity mob, SkeletonAction action,
                                           boolean ok, long tick, double beforeX, double beforeY,
                                           double beforeZ, double beforeHealth, LivingEntity target) {
        if (!MarlPhase8Telemetry.isEnabled()) return;
        MarlPhase8Telemetry.event("action_execution", MarlPhase8Telemetry.fields(
            "phase", phase,
            "tick", tick,
            "entity_id", mob.getUuid().toString(),
            "action", action == null ? null : action.name(),
            "applied", ok,
            "before_x", beforeX,
            "before_y", beforeY,
            "before_z", beforeZ,
            "after_x", mob.getX(),
            "after_y", mob.getY(),
            "after_z", mob.getZ(),
            "before_health", beforeHealth,
            "after_health", mob.getHealth(),
            "target_id", target == null ? null : target.getUuid().toString()
        ));
    }

    public static ActuatorOutcome actuateChunk(ServerWorld world, ChunkInterpretation interpretation) {
        if (!MarlSkeletonConfig.enabled) return ActuatorOutcome.NO_CHANGE;
        if (world == null || interpretation == null || interpretation.chunkPos == null
            || interpretation.semantics == null) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        ChunkPos chunkPos = interpretation.chunkPos;
        if (!SpatialBehaviorHelper.isChunkLoaded(world, chunkPos)) {
            return ActuatorOutcome.THRESHOLD_NOT_MET;
        }
        ChunkTensionData data = ChunkTensionData.getServerState(world);
        long tick = TensionTraceClock.getServerTick();
        Box area = new Box(chunkPos.getStartX(), world.getBottomY(), chunkPos.getStartZ(),
            chunkPos.getStartX() + 16, world.getTopY(), chunkPos.getStartZ() + 16);
        List<MobEntity> skeletons = new ArrayList<>();
        for (MobEntity mob : world.getEntitiesByClass(MobEntity.class, area,
                e -> e != null && e.isAlive() && e.getType() == EntityType.SKELETON)) {
            skeletons.add(mob);
        }
        if (skeletons.isEmpty()) return ActuatorOutcome.NO_TARGET;
        skeletons.sort(Comparator.comparing(e -> e.getUuid().toString()));
        int limit = Math.min(skeletons.size(), MarlSkeletonConfig.maxEntitiesPerChunk);
        MarlSkeletonController c = controller();
        boolean applied = false;
        for (int i = 0; i < limit; i++) {
            MobEntity mob = skeletons.get(i);
            if (c.isPhase10()) {
                Phase10ReciprocalRuntime.Assignment experiment =
                    Phase10ReciprocalRuntime.assignment(mob.getUuid());
                if (experiment != null && !Phase10ReciprocalRuntime.readyToDecide(mob.getUuid())) continue;
                Phase10StageRegistry.Assignment legacy = experiment == null
                    ? Phase10StageRegistry.assignment(mob.getUuid()) : null;
                if (experiment == null && legacy == null) continue;
                String episodeId = experiment != null ? experiment.episodeId() : legacy.episodeId();
                int stageId = experiment != null ? experiment.stageId() : legacy.stageId();
                LivingEntity target = mob.getTarget();
                boolean hasTarget = target != null && target.isAlive();
                boolean hasLos = hasTarget && mob.canSee(target);
                boolean hasBow = mob.isHolding(Items.BOW);
                boolean navAvailable = mob.getNavigation() != null;
                boolean vanillaOwnsNav = navAvailable && !mob.getNavigation().isIdle();
                SkeletonActionContext ctx = experiment == null
                    ? new SkeletonActionContext(hasTarget, hasLos, hasBow, navAvailable,
                        vanillaOwnsNav, mob.isUsingItem(), tick, Long.MIN_VALUE, Long.MIN_VALUE)
                    : new SkeletonActionContext(true, true, true, navAvailable, false,
                        false, tick, Long.MIN_VALUE, Long.MIN_VALUE);
                MarlSkeletonController.StateSnapshot state = c.stateSnapshot(mob.getUuid());
                long nextDecisionTick = state == null ? Long.MIN_VALUE : state.nextDecisionTick();
                long nextFireTick = state == null ? Long.MIN_VALUE : state.nextFireTick();
                Phase10Observation obs;
                try {
                    if (experiment != null) {
                        String condition = Phase10ReciprocalRuntime.conditionFor(mob.getUuid());
                        Phase9Channels channels = com.utdmod.marl.phase10.Phase10ExperimentCondition
                            .channels(condition, Phase10ObservationConfig.channels());
                        obs = com.utdmod.marl.phase10.Phase10TaskObservationAdapter.sample(
                            data, chunkPos.x, chunkPos.z, mob.getX(), mob.getZ(), tick,
                            stageId, experiment.originChunkX(), experiment.originChunkZ(),
                            experiment.privateCue(), mob.getUuid(), channels);
                        obs = Phase10ReciprocalRuntime.applyCondition(mob.getUuid(), obs);
                    } else {
                        double[] combat = Phase2CombatFeatures.sample(mob, target, tick,
                            nextDecisionTick, nextFireTick);
                        obs = Phase10ObservationAdapter.sample(data, chunkPos.x, chunkPos.z,
                            mob.getX(), mob.getZ(), tick, combat, mob.getUuid(),
                            Phase10ObservationConfig.channels(), stageId);
                    }
                    if (experiment != null && (stageId == Phase10StageScheduler.B_RECEIVE_A
                        || stageId == Phase10StageScheduler.A_RECEIVE_B)
                        && !Phase10ReciprocalRuntime.receiverEligible(mob.getUuid(), obs,
                            data, chunkPos.x, chunkPos.z)) continue;
                } catch (RuntimeException invalid) {
                    continue;
                }
                SkeletonDecision decision = c.decidePhase10(mob.getUuid(),
                    mob.getType().toString(), tick, chunkPos.x, chunkPos.z, obs, ctx);
                String decisionId = Phase10ExecutionTracker.recordDecision(episodeId,
                    stageId, decision, obs, tick);
                if (decision.status() == DecisionStatus.APPLIED) {
                    if (experiment != null) {
                        Phase10ReciprocalRuntime.selected(mob.getUuid(), decision.effectiveAction());
                        if (!Phase10ReciprocalRuntime.beginCommand(mob.getUuid())) continue;
                        Phase10ReciprocalRuntime.Destination destination =
                            Phase10ReciprocalRuntime.destination(mob.getUuid(), decision.effectiveAction());
                        boolean ok = destination != null && VanillaSkeletonActionExecutor.applyToDestination(
                            mob, destination.x(), destination.y(), destination.z(),
                            Phase10ReciprocalRuntime.EXPERIMENT_NAVIGATION_SPEED);
                        telemetry.recordExecution(ok);
                        Phase10ExecutionTracker.recordCommand(episodeId, stageId, decisionId,
                            world, mob, decision.effectiveAction(), ok,
                            destination == null ? mob.getX() : destination.x(),
                            destination == null ? mob.getZ() : destination.z(), tick,
                            Phase10ReciprocalRuntime::onExecution);
                        if (ok) applied = true;
                        continue;
                    }
                    boolean ok = VanillaSkeletonActionExecutor.apply(mob,
                        decision.effectiveAction(), target);
                    telemetry.recordExecution(ok);
                    Phase10ExecutionTracker.recordCommand(episodeId, stageId,
                        decisionId, world, mob, decision.effectiveAction(), ok,
                        legacy.destinationX(), legacy.destinationZ(), tick);
                    if (ok) applied = true;
                }
                continue;
            }
            if (c.isPhase9()) {
                LivingEntity target = mob.getTarget();
                boolean hasTarget = target != null && target.isAlive();
                boolean hasLos = hasTarget && mob.canSee(target);
                boolean hasBow = mob.isHolding(Items.BOW);
                boolean navAvailable = mob.getNavigation() != null;
                boolean vanillaOwnsNav = navAvailable && !mob.getNavigation().isIdle();
                boolean vanillaUsingItem = mob.isUsingItem();
                SkeletonActionContext ctx = new SkeletonActionContext(hasTarget, hasLos,
                    hasBow, navAvailable, vanillaOwnsNav, vanillaUsingItem, tick,
                    Long.MIN_VALUE, Long.MIN_VALUE);
                MarlSkeletonController.StateSnapshot state = c.stateSnapshot(mob.getUuid());
                long nextDecisionTick = state == null ? Long.MIN_VALUE : state.nextDecisionTick();
                long nextFireTick = state == null ? Long.MIN_VALUE : state.nextFireTick();
                observeTelemetry("phase9", data, mob, target, hasLos, tick, chunkPos);
                emitContribution(world, mob, target, tick,
                    state == null ? null : state.lastAction());
                CoordinationEvaluation coordination = SkeletonCoordinationLayer.evaluate(
                    data, mob.getUuid(), chunkPos, tick, ctx);
                Phase9Channels channels = Phase9ObservationConfig.channels();
                Phase9Observation p9obs = null;
                String observationFailure = null;
                try {
                    double[] combat = Phase2CombatFeatures.sample(mob, target, tick,
                        nextDecisionTick, nextFireTick);
                    p9obs = Phase9ObservationAdapter.sample(data, chunkPos.x, chunkPos.z,
                        mob.getX(), mob.getZ(), tick, combat, mob.getUuid(), channels);
                } catch (RuntimeException invalid) {
                    observationFailure = invalid.getMessage();
                }
                String decisionId = Phase9ExecutionTracker.newDecisionId(mob.getUuid(), tick);
                SkeletonDecision decision = c.decidePhase9(mob.getUuid(),
                    mob.getType().toString(), tick, chunkPos.x, chunkPos.z, p9obs, ctx,
                    coordination);
                decisionTelemetry("phase9", decision, coordination, tick);
                if (observationFailure != null) {
                    Phase9Telemetry.event("OBSERVATION_UNAVAILABLE", Phase9Telemetry.fields(
                        "decision_id", decisionId,
                        "tick", tick,
                        "entity_id", mob.getUuid().toString(),
                        "uuid", mob.getUuid().toString(),
                        "chunk_x", chunkPos.x, "chunk_z", chunkPos.z,
                        "reason", observationFailure,
                        "published_epoch", data == null ? 0L : data.getPublishedEpochId()));
                }
                Phase9ExecutionTracker.recordDecision(decisionId, decision, p9obs, coordination,
                    tick);
                if (decision.status() == DecisionStatus.APPLIED) {
                    double bx = mob.getX(), by = mob.getY(), bz = mob.getZ(),
                        byaw = mob.getYaw(), bpitch = mob.getPitch();
                    double targetHealthBefore = target == null ? -1.0 : target.getHealth();
                    long publishedEpoch = data == null ? 0L : data.getPublishedEpochId();
                    boolean ok = VanillaSkeletonActionExecutor.apply(mob,
                        decision.effectiveAction(), target);
                    telemetry.recordExecution(ok);
                    executionTelemetry("phase9", mob, decision.effectiveAction(), ok, tick,
                        bx, by, bz, mob.getHealth(), target);
                    Phase9ExecutionTracker.recordCommand(world, mob, target, decision,
                        decisionId, decision.effectiveAction(), ok, bx, by, bz, byaw, bpitch,
                        targetHealthBefore, tick, publishedEpoch);
                    if (ok) applied = true;
                } else {
                    Phase9ExecutionTracker.recordNoCommand(decisionId, decision, tick);
                }
                continue;
            }
            if (c.isPhase2()) {
                LivingEntity target = mob.getTarget();
                boolean hasTarget = target != null && target.isAlive();
                boolean hasLos = hasTarget && mob.canSee(target);
                boolean hasBow = mob.isHolding(Items.BOW);
                boolean navAvailable = mob.getNavigation() != null;
                boolean vanillaOwnsNav = navAvailable && !mob.getNavigation().isIdle();
                boolean vanillaUsingItem = mob.isUsingItem();
                SkeletonActionContext ctx = new SkeletonActionContext(hasTarget, hasLos,
                    hasBow, navAvailable, vanillaOwnsNav, vanillaUsingItem, tick,
                    Long.MIN_VALUE, Long.MIN_VALUE);
                MarlSkeletonController.StateSnapshot state = c.stateSnapshot(mob.getUuid());
                long nextDecisionTick = state == null ? Long.MIN_VALUE : state.nextDecisionTick();
                long nextFireTick = state == null ? Long.MIN_VALUE : state.nextFireTick();
                observeTelemetry("phase2", data, mob, target, hasLos, tick, chunkPos);
                emitContribution(world, mob, target, tick,
                    state == null ? null : state.lastAction());
                CoordinationEvaluation coordination = SkeletonCoordinationLayer.evaluate(
                    data, mob.getUuid(), chunkPos, tick, ctx);
                Phase2Observation p2obs;
                try {
                    double[] combat = Phase2CombatFeatures.sample(mob, target, tick,
                        nextDecisionTick, nextFireTick);
                    p2obs = Phase2ObservationAdapter.sample(data, chunkPos.x, chunkPos.z,
                        mob.getX(), mob.getZ(), tick, combat);
                } catch (RuntimeException invalid) {
                    SkeletonDecision failed = c.decidePhase2Coordinated(mob.getUuid(),
                        mob.getType().toString(), tick, chunkPos.x, chunkPos.z, null, ctx,
                        coordination);
                    decisionTelemetry("phase2", failed, coordination, tick);
                    continue;
                }
                SkeletonDecision decision = c.decidePhase2Coordinated(mob.getUuid(),
                    mob.getType().toString(), tick, chunkPos.x, chunkPos.z, p2obs, ctx,
                    coordination);
                decisionTelemetry("phase2", decision, coordination, tick);
                if (decision.status() == DecisionStatus.APPLIED) {
                    double bx = mob.getX(), by = mob.getY(), bz = mob.getZ(),
                        bh = mob.getHealth();
                    boolean ok = VanillaSkeletonActionExecutor.apply(mob,
                        decision.effectiveAction(), target);
                    telemetry.recordExecution(ok);
                    executionTelemetry("phase2", mob, decision.effectiveAction(), ok, tick,
                        bx, by, bz, bh, target);
                    if (ok) applied = true;
                }
                continue;
            }
            MinecraftObservation obs;
            try {
                obs = MinecraftObservationAdapter.sample(data, chunkPos.x, chunkPos.z,
                    mob.getX(), mob.getZ(), tick);
            } catch (ObservationContractException invalid) {
                SkeletonActionContext ctx = new SkeletonActionContext(false, false, false,
                    false, false, false, tick, Long.MIN_VALUE, Long.MIN_VALUE);
                c.decide(mob.getUuid(), mob.getType().toString(), tick, chunkPos.x, chunkPos.z,
                    null, ctx);
                continue;
            }
            LivingEntity target = mob.getTarget();
            boolean hasTarget = target != null && target.isAlive();
            boolean hasLos = hasTarget && mob.canSee(target);
            boolean hasBow = mob.isHolding(Items.BOW);
            boolean navAvailable = mob.getNavigation() != null;
            boolean vanillaOwnsNav = navAvailable && !mob.getNavigation().isIdle();
            boolean vanillaUsingItem = mob.isUsingItem();
            SkeletonActionContext ctx = new SkeletonActionContext(hasTarget, hasLos, hasBow,
                navAvailable, vanillaOwnsNav, vanillaUsingItem, tick, Long.MIN_VALUE, Long.MIN_VALUE);
            observeTelemetry("phase1", data, mob, target, hasLos, tick, chunkPos);
            MarlSkeletonController.StateSnapshot state = c.stateSnapshot(mob.getUuid());
            emitContribution(world, mob, target, tick,
                state == null ? null : state.lastAction());
            SkeletonDecision decision = c.decide(mob.getUuid(), mob.getType().toString(), tick,
                chunkPos.x, chunkPos.z, obs, ctx);
            decisionTelemetry("phase1", decision, null, tick);
            if (decision.status() == DecisionStatus.APPLIED) {
                double bx = mob.getX(), by = mob.getY(), bz = mob.getZ(), bh = mob.getHealth();
                boolean ok = VanillaSkeletonActionExecutor.apply(mob, decision.effectiveAction(),
                    target);
                telemetry.recordExecution(ok);
                executionTelemetry("phase1", mob, decision.effectiveAction(), ok, tick,
                    bx, by, bz, bh, target);
                if (ok) applied = true;
            }
        }
        return applied ? ActuatorOutcome.SUCCESS : ActuatorOutcome.NO_CHANGE;
    }
}
