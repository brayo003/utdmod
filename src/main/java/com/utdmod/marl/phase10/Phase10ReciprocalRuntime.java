package com.utdmod.marl.phase10;

import com.utdmod.api.SubstrateEventSink;
import com.utdmod.marl.MarlSkeletonConfig;
import com.utdmod.marl.MarlSkeletonService;
import com.utdmod.marl.SkeletonAction;
import com.utdmod.marl.comm.ContributionKind;
import com.utdmod.marl.comm.SkeletonContributionPayload;
import com.utdmod.marl.comm.SkeletonContributionService;
import com.utdmod.marl.phase2.Phase2ObservationContract;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.marl.phase9.Phase9ObservationContract;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.ai.pathing.EntityNavigation;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;

import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Server-thread-owned lifecycle and evidence bridge for explicit reciprocal episodes. */
public final class Phase10ReciprocalRuntime {
    /** Keep a send and its return within the existing production contribution TTL. */
    public static final double EXPERIMENT_NAVIGATION_SPEED = 1.0;
    public record Activation(boolean active, String episodeId, String reason,
                             String candidateId, String verifiedSha256) {}
    public record Assignment(String episodeId, int stageId, UUID agentId, double privateCue,
                             int originChunkX, int originChunkZ) {}
    public record Destination(double x, double y, double z) {}
    private static final Map<String, Episode> EPISODES = new HashMap<>();
    private static final Map<UUID, Episode> CLAIMS = new HashMap<>();
    private static long ids;

    private static final class Episode {
        final String experimentId, episodeId, candidateId, sha256, condition;
        final ServerWorld world;
        final Phase10ReciprocalCoordinator coordinator;
        final UUID a, b;
        final double cueA, cueB, x, y, z, distance;
        final int originChunkX, originChunkZ;
        long stageStartedTick;
        SkeletonAction selectedAction;
        Phase10Observation receiverObservation;
        UUID expectedSender;
        SkeletonAction sentBranch;
        Long ledgerId;
        ChunkPos contributionChunk;
        long publicationEpoch;
        boolean accepted;
        boolean commandPending;
        boolean waitingForPublication;
        long lastNavigationReinforcementTick = -1000L;
        final java.util.Set<String> processedExecutions = new java.util.HashSet<>();

        Episode(String experimentId, String episodeId, String candidateId, String sha256,
                String condition, ServerWorld world, UUID a, UUID b, double cueA, double cueB,
                double x, double y, double z, double distance, long tick,
                int originChunkX, int originChunkZ) {
            this.experimentId = experimentId; this.episodeId = episodeId;
            this.candidateId = candidateId; this.sha256 = sha256;
            this.condition = condition; this.world = world;
            this.a = a; this.b = b; this.cueA = cueA; this.cueB = cueB;
            this.x = x; this.y = y; this.z = z; this.distance = distance;
            this.originChunkX = originChunkX; this.originChunkZ = originChunkZ;
            this.stageStartedTick = tick;
            double[][] points = new double[6][2];
            for (int i = 0; i < 6; i++) points[i] = new double[]{x, z};
            coordinator = new Phase10ReciprocalCoordinator(experimentId, episodeId,
                a, b, cueA, cueB, points, ChunkTensionData.getServerState(world).getPublishedEpochId());
        }
    }

    private Phase10ReciprocalRuntime() {}

    /** Applies the Phase 10B controlled target-health cue at its frozen ordinary feature index. */
    public static double[] cueFeatures(double[] sampledCombatFeatures, double cue) {
        if (sampledCombatFeatures == null
            || sampledCombatFeatures.length != Phase2ObservationContract.COMBAT_DIMENSION) {
            throw new IllegalArgumentException("18 ordinary combat features required");
        }
        if (cue != 0.2 && cue != 0.6 && cue != 0.9) {
            throw new IllegalArgumentException("cue must be a frozen low, neutral, or high value");
        }
        double[] result = sampledCombatFeatures.clone();
        result[Phase2ObservationContract.FEATURE_TARGET_HEALTH_FRAC] = cue;
        return result;
    }

    /** Registers after TensionServerTick and the physical tracker in UTDMod.onInitialize. */
    public static void registerLifecycle() {
        ServerTickEvents.END_SERVER_TICK.register(Phase10ReciprocalRuntime::tick);
        ServerEntityEvents.ENTITY_UNLOAD.register((Entity entity, ServerWorld world) -> {
            if (entity != null) abortAgent(entity.getUuid(), "ENTITY_UNLOAD");
        });
        ServerWorldEvents.UNLOAD.register((server, world) -> abortWorld(world, "WORLD_UNLOAD"));
        ServerLifecycleEvents.SERVER_STOPPING.register(server -> abortAll("SERVER_STOPPING"));
    }

    public static synchronized Activation activate(ServerWorld world, String experimentId,
            String candidateId, Path modelPath, String expectedSha256,
            UUID agentA, UUID agentB, double cueA, double cueB,
            double originX, double originY, double originZ, double branchDistance) {
        return activate(world, experimentId, candidateId, modelPath, expectedSha256,
            agentA, agentB, cueA, cueB, originX, originY, originZ, branchDistance,
            Phase10ExperimentCondition.FULL);
    }

    public static synchronized Activation activate(ServerWorld world, String experimentId,
            String candidateId, Path modelPath, String expectedSha256,
            UUID agentA, UUID agentB, double cueA, double cueB,
            double originX, double originY, double originZ, double branchDistance,
            String condition) {
        if (world == null || !world.getServer().isOnThread()) return rejected("SERVER_THREAD_REQUIRED");
        if (condition == null || !Phase10ExperimentCondition.isSupported(condition))
            return rejected("INVALID_EXPERIMENT_CONDITION");
        if (!MarlSkeletonConfig.enabled || !MarlSkeletonConfig.isPhase10Enabled()) {
            return rejected("PHASE10_CONTROLLER_NOT_ENABLED");
        }
        if (expectedSha256 == null || Phase10ObservationConfig.modelPath == null || Phase10ObservationConfig.modelPath.isBlank()
            || !Path.of(Phase10ObservationConfig.modelPath).toAbsolutePath().normalize()
                .equals(modelPath.toAbsolutePath().normalize())
            || !expectedSha256.equalsIgnoreCase(Phase10ObservationConfig.modelSha256)) {
            return rejected("EXPLICIT_CANDIDATE_CONFIG_MISMATCH");
        }
        if (experimentId == null || experimentId.isBlank() || candidateId == null
            || candidateId.isBlank() || modelPath == null || !Double.isFinite(originX)
            || !Double.isFinite(originY) || !Double.isFinite(originZ)
            || !Double.isFinite(branchDistance) || branchDistance != 16.0
            || Math.floorMod((int)Math.floor(originX), 16) != 8
            || Math.floorMod((int)Math.floor(originZ), 16) != 8) return rejected("INVALID_CONFIG_GEOMETRY");
        if (agentA == null || agentB == null || agentA.equals(agentB)) return rejected("DISTINCT_UUIDS_REQUIRED");
        if (CLAIMS.containsKey(agentA) || CLAIMS.containsKey(agentB)) return rejected("AGENT_ALREADY_CLAIMED");
        MobEntity a = skeleton(world, agentA), b = skeleton(world, agentB);
        if (a == null || b == null) return rejected("ASSIGNED_SKELETON_NOT_LOADED_ALIVE");
        if (a.getType() != EntityType.SKELETON || b.getType() != EntityType.SKELETON) return rejected("ASSIGNED_ENTITY_NOT_SKELETON");
        int originChunkX = Math.floorDiv((int)Math.floor(originX), 16);
        int originChunkZ = Math.floorDiv((int)Math.floor(originZ), 16);
        if (a.getChunkPos().x != originChunkX || a.getChunkPos().z != originChunkZ
            || b.getChunkPos().x != originChunkX || b.getChunkPos().z != originChunkZ) {
            return rejected("AGENTS_MUST_START_IN_CONFIGURED_ORIGIN_CHUNK");
        }
        if (!a.isHolding(Items.BOW) || !b.isHolding(Items.BOW)
            || a.getNavigation() == null || b.getNavigation() == null) {
            return rejected("SKELETON_TASK_CAPABILITIES_UNAVAILABLE");
        }
        if ((cueA != 0.2 && cueA != 0.9) || (cueB != 0.2 && cueB != 0.9)) return rejected("CUE_MUST_MATCH_FROZEN_TASK_VALUES");
        final Phase10PolicyModel model;
        try {
            model = Phase10PolicyModel.loadVerified(modelPath, expectedSha256);
            if (!candidateId.equals(model.modelId())) return rejected("CANDIDATE_ID_MISMATCH");
            double[] zeros = new double[Phase10ObservationContract.FULL_DIMENSION];
            zeros[Phase10ObservationContract.stageIndex(0)] = 1.0;
            Phase10Observation probe = new Phase10Observation(zeros,
                Math.max(1L, ChunkTensionData.getServerState(world).getPublishedEpochId()),
                ChunkTensionData.getServerState(world).getPublishedTick(), world.getTime(),
                agentA, 0, Phase10ObservationConfig.channels(), java.util.List.of());
            if (Phase10Inference.infer(model, probe).logits().length != 7) return rejected("INFERENCE_PREFLIGHT_FAILED");
        } catch (RuntimeException invalid) {
            return rejected("MODEL_PREFLIGHT_FAILED:" + invalid.getMessage());
        }
        if (!MarlSkeletonService.controller().isPhase10()
            || !model.policyId().equals(MarlSkeletonService.controller().policyId())) {
            return rejected("ACTIVE_CONTROLLER_CANDIDATE_MISMATCH");
        }
        // Experiment-scoped initialization contract: materialize and publish the same 9x9
        // candidate region used by the headless simulator before any observation can be taken.
        ChunkTensionData activationData = ChunkTensionData.getServerState(world);
        if (activationData.hasExperimentIntegrationRegion())
            return rejected("EXPERIMENT_REGION_ALREADY_ACTIVE");
        activationData.setExperimentIntegrationRegion(originChunkX, originChunkZ,
            Phase10ExperimentSubstrate.REGION_RADIUS_CHUNKS);
        Phase10ExperimentSubstrate.Initialization initialization =
            Phase10ExperimentSubstrate.initialize(activationData, world,
                originChunkX, originChunkZ);
        if (activationData.getProductionScheduler() != null) {
            activationData.getProductionScheduler()
                .continueAfterPublishedEpoch(initialization.publishedEpochId());
        }
        String episodeId = experimentId + "-" + (++ids) + "-" + world.getTime();
        Episode episode = new Episode(experimentId, episodeId, candidateId,
            expectedSha256.toLowerCase(java.util.Locale.ROOT), condition, world, agentA, agentB,
            cueA, cueB, originX, originY, originZ, branchDistance, world.getTime(),
            originChunkX, originChunkZ);
        EPISODES.put(episodeId, episode); CLAIMS.put(agentA, episode); CLAIMS.put(agentB, episode);
        Phase10Telemetry.event("RECIPROCAL_EXPERIMENT_ACTIVATED", Phase10Telemetry.fields(
            "experiment_id", experimentId, "episode_id", episodeId,
            "candidate_id", candidateId, "model_path", modelPath.toAbsolutePath().toString(),
            "expected_sha256", expectedSha256, "actual_sha256", expectedSha256,
            "observation_schema", model.observationSchemaId(), "observation_dimension", model.observationDimension(),
            "action_schema", model.actionSchemaId(), "agent_a_uuid", agentA.toString(),
            "agent_b_uuid", agentB.toString(), "active", true,
            "condition", condition, "origin_chunk_x", originChunkX, "origin_chunk_z", originChunkZ,
            "initialization_candidates", initialization.candidates().size(),
            "initialization_materialized", initialization.materialized().size(),
            "initialization_existing", initialization.existing().size(),
            "initialization_unloaded", initialization.unloaded().size(),
            "initialization_published_epoch", initialization.publishedEpochId(),
            "initialization_published_tick", initialization.publishedTick()));
        return new Activation(true, episodeId, "ACTIVATED", candidateId, expectedSha256);
    }

    private static Activation rejected(String reason) { return new Activation(false, null, reason, null, null); }
    private static MobEntity skeleton(ServerWorld world, UUID id) {
        Entity entity = world.getEntity(id);
        return entity instanceof MobEntity mob && mob.isAlive() ? mob : null;
    }

    public static synchronized Assignment assignment(UUID id) {
        Episode e = CLAIMS.get(id);
        if (e == null || e.coordinator.state() != Phase10ReciprocalCoordinator.State.ACTIVE) return null;
        Phase10ReciprocalCoordinator.Stage stage = e.coordinator.current();
        if (stage == null || !stage.agentId().equals(id)) return null;
        double cue = switch (stage.stageId()) {
            case 0 -> e.cueA;
            case 4 -> e.cueB;
            default -> 0.6;
        };
        return new Assignment(e.episodeId, stage.stageId(), id, cue,
            Math.floorDiv((int)Math.floor(e.x), 16), Math.floorDiv((int)Math.floor(e.z), 16));
    }

    public static synchronized boolean readyToDecide(UUID id) {
        Episode e = CLAIMS.get(id);
        return e != null && assignment(id) != null && !e.commandPending
            && !e.waitingForPublication;
    }

    public static synchronized boolean beginCommand(UUID id) {
        Episode e = CLAIMS.get(id);
        if (e == null || assignment(id) == null || e.commandPending) return false;
        e.commandPending = true;
        return true;
    }

    public static synchronized Destination destination(UUID id, SkeletonAction action) {
        Episode e = CLAIMS.get(id);
        Assignment a = assignment(id);
        if (e == null || a == null || action == null) return null;
        return destinationForStage(a.stageId(), action, e.x, e.y, e.z, e.distance);
    }

    public static Destination destinationForStage(int stageId, SkeletonAction action,
            double x, double y, double z, double distance) {
        if (stageId < 0 || stageId >= 6 || action == null || !Double.isFinite(distance)
            || distance != 16.0) return null;
        double dx = 0, dz = 0;
        if (stageId == 1 || stageId == 3) return action == SkeletonAction.APPROACH
            ? new Destination(x, y, z) : null;
        if (action == SkeletonAction.APPROACH) {
            if (stageId == 0 || stageId == 2) dz = -distance;
            else dx = distance;
        } else if (action == SkeletonAction.RETREAT) {
            if (stageId == 0 || stageId == 2) dz = distance;
            else dx = -distance;
        } else return null;
        return new Destination(x + dx, y, z + dz);
    }

    /** Active causal-control condition for the episode claiming this agent, FULL when none. */
    public static synchronized String conditionFor(UUID id) {
        Episode e = CLAIMS.get(id);
        return e == null ? Phase10ExperimentCondition.FULL : e.condition;
    }

    /** Applies the episode condition to a freshly built production observation. */
    public static synchronized Phase10Observation applyCondition(UUID id,
            Phase10Observation observation) {
        return Phase10ExperimentCondition.apply(conditionFor(id), observation);
    }

    /** Called before inference. Receiver stages are held until exact published provenance exists. */
    public static synchronized boolean receiverEligible(UUID id, Phase10Observation observation,
            ChunkTensionData data, int chunkX, int chunkZ) {
        Episode e = CLAIMS.get(id);
        Assignment a = assignment(id);
        if (e == null || a == null || observation == null || data == null) return false;
        if (a.stageId() != 2 && a.stageId() != 5) return true;
        if (e.ledgerId == null || observation.publishedEpochId() < e.publicationEpoch
            || !observation.observedContributionIds().contains(e.ledgerId)) return false;
        UUID sender = a.stageId() == 2 ? e.a : e.b;
        for (int[] offset : Phase9ObservationContract.BLOCK_CHUNK_OFFSETS) {
            ChunkPos pos = new ChunkPos(chunkX + offset[0], chunkZ + offset[1]);
            for (var entry : data.getPublishedSkeletonContributions(pos)) {
                if (entry.ledgerId() == e.ledgerId && entry.isPublished()
                    && sender.equals(entry.contributorId()) && entry.epochId() >= e.publicationEpoch
                    && entry.epochId() <= observation.publishedEpochId()
                    && !entry.isStale(observation.sampledServerTick())) {
                    e.receiverObservation = observation; e.expectedSender = sender;
                    return true;
                }
            }
        }
        return false;
    }

    public static synchronized void onExecution(Phase10ExecutionTracker.ExecutionResult result) {
        if (result == null || result.agentId() == null) return;
        Episode e = CLAIMS.get(result.agentId());
        Assignment assignment = assignment(result.agentId());
        if (e == null || assignment == null || !e.episodeId.equals(result.episodeId())
            || assignment.stageId() != result.stageId()) return;
        if (result.executionId() == null || !e.processedExecutions.add(result.executionId())) return;
        e.commandPending = false;
        if (!result.commandAccepted() || !result.destinationReached() || !result.physicalResponse()) {
            abort(e, result.failureReason() == null ? "PHYSICAL_STAGE_FAILED" : result.failureReason()); return;
        }
        SkeletonAction expected = switch (assignment.stageId()) {
            case 0 -> e.cueA >= 0.5 ? SkeletonAction.APPROACH : SkeletonAction.RETREAT;
            case 1, 3 -> SkeletonAction.APPROACH;
            case 2 -> e.sentBranch;
            case 4 -> e.cueB >= 0.5 ? SkeletonAction.APPROACH : SkeletonAction.RETREAT;
            case 5 -> e.sentBranch;
            default -> null;
        };
        if (expected == null || e.selectedAction != expected) {
            abort(e, "TASK_ACTION_INCORRECT"); return;
        }
        if (assignment.stageId() == 0 || assignment.stageId() == 4) {
            UUID sender = result.agentId();
            e.sentBranch = e.selectedAction;
            e.contributionChunk = new ChunkPos(new net.minecraft.util.math.BlockPos(
                (int)Math.floor(result.finalX()), (int)Math.floor(result.finalY()),
                (int)Math.floor(result.finalZ())));
            long tick = result.tick();
            SkeletonContributionPayload payload = new SkeletonContributionPayload(sender,
                EntityType.SKELETON.toString(), ContributionKind.TARGET_INFORMATION,
                e.contributionChunk, tick, tick + com.utdmod.marl.comm.SkeletonContributionConfig.ttlTicks,
                0.9, null);
            SubstrateEventSink.ApplyResult applied = SkeletonContributionService.submit(e.world, payload);
            if (!applied.applied || applied.ledgerId < 0) { abort(e, "CONTRIBUTION_REJECTED"); return; }
            e.ledgerId = applied.ledgerId; e.accepted = true;
            // Stage-boundary experiment publication: integrate the experiment-owned region
            // through the authoritative Java lifecycle, matching the headless stage cadence.
            Phase10ExperimentSubstrate.publishExperimentEpoch(
                ChunkTensionData.getServerState(e.world), e.world, e.originChunkX, e.originChunkZ);
            // Hold this stage after arrival. The contributor must not execute or submit
            // again while production is still processing the accepted working-ledger row.
            e.waitingForPublication = true;
            Phase10Telemetry.event("RECIPROCAL_CONTRIBUTION_ACCEPTED", Phase10Telemetry.fields(
                "experiment_id", e.experimentId, "episode_id", e.episodeId,
                "stage_id", assignment.stageId(), "ledger_id", applied.ledgerId,
                "contributor_uuid", sender.toString(), "origin_x", e.contributionChunk.x,
                "origin_z", e.contributionChunk.z, "published", false));
            e.stageStartedTick = result.tick();
            return;
        }
        Phase10ReciprocalCoordinator.Evidence evidence = new Phase10ReciprocalCoordinator.Evidence(
            true, true, true, true, false, false, 0L,
            assignment.stageId() == 2 || assignment.stageId() == 5,
            e.receiverObservation == null ? 0L : e.receiverObservation.publishedEpochId(),
            e.ledgerId, assignment.stageId() == 2 || assignment.stageId() == 5);
        if (!e.coordinator.completeStage(evidence)) { abort(e, "STAGE_EVIDENCE_REJECTED"); return; }
        afterTransition(e, result.tick());
    }

    public static synchronized void selected(UUID id, SkeletonAction action) {
        Episode e = CLAIMS.get(id); if (e != null && assignment(id) != null) e.selectedAction = action;
    }

    private static void tick(MinecraftServer server) {
        synchronized (Phase10ReciprocalRuntime.class) {
            for (Episode e : new java.util.ArrayList<>(EPISODES.values())) {
                if (e.coordinator.state() != Phase10ReciprocalCoordinator.State.ACTIVE) continue;
                if (e.world.getServer() != server) continue;
                if (skeleton(e.world, e.a) == null || skeleton(e.world, e.b) == null) {
                    abort(e, "AGENT_UNAVAILABLE"); continue;
                }
                long tick = com.utdmod.core.TensionTraceClock.getServerTick();
                Phase10ReciprocalCoordinator.Stage activeStage = e.coordinator.current();
                if (activeStage != null) {
                    MobEntity activeMob = skeleton(e.world, activeStage.agentId());
                    if (activeMob != null) maintainExperimentNavigation(e, activeStage, activeMob, tick);
                }
                if (tick - e.stageStartedTick > 240) { abort(e, "STAGE_TIMEOUT"); continue; }
                int stage = e.coordinator.stageId();
                if ((stage == 0 || stage == 4) && e.accepted && e.ledgerId != null) {
                    var data = ChunkTensionData.getServerState(e.world);
                    for (var entry : data.getPublishedSkeletonContributions(e.contributionChunk)) {
                        if (entry.ledgerId() == e.ledgerId && entry.isPublished()
                            && entry.contributorId().equals(stage == 0 ? e.a : e.b)
                            && entry.epochId() > e.coordinator.publishedEpochId()) {
                            e.publicationEpoch = entry.epochId();
                            Phase10ReciprocalCoordinator.Evidence evidence =
                                new Phase10ReciprocalCoordinator.Evidence(true, true, true, true,
                                    true, true, entry.epochId(), false, 0L, e.ledgerId, false);
                            if (!e.coordinator.completeStage(evidence)) { abort(e, "PUBLICATION_EVIDENCE_REJECTED"); break; }
                            Phase10Telemetry.event("RECIPROCAL_CONTRIBUTION_PUBLISHED", Phase10Telemetry.fields(
                                "experiment_id", e.experimentId, "episode_id", e.episodeId,
                                "stage_id", stage, "ledger_id", e.ledgerId,
                                "contributor_uuid", entry.contributorId().toString(),
                                "publication_epoch", entry.epochId()));
                            e.accepted = false; e.receiverObservation = null;
                            e.waitingForPublication = false;
                            afterTransition(e, tick);
                            break;
                        }
                    }
                }
            }
        }
    }

    /**
     * Preserve an already-selected production movement command when an enabled vanilla AI
     * movement goal starts its own navigation path. The policy decision, measured destination,
     * settlement requirements, and AI remain untouched; only the active experiment path is
     * reasserted after an observed override, with bounded retry when navigation stalls outside
     * the arrival tolerance. Arrived/settling commands are never disturbed.
     */
    private static void maintainExperimentNavigation(Episode e,
            Phase10ReciprocalCoordinator.Stage stage, MobEntity mob, long tick) {
        if (!e.commandPending || e.selectedAction == null) return;
        Destination dest = destinationForStage(stage.stageId(), e.selectedAction,
            e.x, e.y, e.z, e.distance);
        if (dest == null) return;
        EntityNavigation navigation = mob.getNavigation();
        if (navigation == null) return;
        net.minecraft.entity.ai.pathing.Path path = navigation.getCurrentPath();
        boolean following = navigation.isFollowingPath();
        boolean targetNearDestination = false;
        if (path != null && !path.isFinished() && path.getTarget() != null) {
            double dx = (path.getTarget().getX() + 0.5) - dest.x();
            double dz = (path.getTarget().getZ() + 0.5) - dest.z();
            targetNearDestination = Math.hypot(dx, dz)
                <= Phase10ExecutionTracker.ARRIVAL_TOLERANCE_BLOCKS;
        }
        double remaining = Math.hypot(mob.getX() - dest.x(), mob.getZ() - dest.z());
        boolean overridden = (following && !targetNearDestination)
            || (navigation.isIdle()
                && remaining > Phase10ExecutionTracker.ARRIVAL_TOLERANCE_BLOCKS);
        if (!overridden) return;
        if (tick - e.lastNavigationReinforcementTick < 2L) return;
        e.lastNavigationReinforcementTick = tick;
        com.utdmod.marl.VanillaSkeletonActionExecutor.applyToDestination(
            mob, dest.x(), dest.y(), dest.z(), EXPERIMENT_NAVIGATION_SPEED);
    }

    private static void afterTransition(Episode e, long tick) {
        int nextStage = e.coordinator.stageId();
        if (nextStage == 3 || nextStage == 6) e.ledgerId = null;
        e.stageStartedTick = tick; e.selectedAction = null; e.receiverObservation = null;
        if (e.coordinator.state() == Phase10ReciprocalCoordinator.State.COMPLETE) {
            Phase10Telemetry.event("RECIPROCAL_EPISODE_COMPLETE", Phase10Telemetry.fields(
                "experiment_id", e.experimentId, "episode_id", e.episodeId,
                "agent_a_uuid", e.a.toString(), "agent_b_uuid", e.b.toString(), "success", true));
            release(e);
        }
    }
    public static synchronized void abortAgent(UUID id, String reason) {
        Episode e = CLAIMS.get(id); if (e != null) abort(e, reason);
    }
    public static synchronized boolean abortEpisode(String episodeId, String reason) {
        Episode e = EPISODES.get(episodeId);
        if (e == null) return false;
        abort(e, reason);
        return true;
    }
    public static synchronized void abortWorld(ServerWorld world, String reason) {
        for (Episode e : new java.util.ArrayList<>(EPISODES.values())) if (e.world == world) abort(e, reason);
    }
    public static synchronized void abortAll(String reason) {
        for (Episode e : new java.util.ArrayList<>(EPISODES.values())) abort(e, reason);
    }
    private static void abort(Episode e, String reason) {
        e.coordinator.abort(reason);
        Phase10Telemetry.event("RECIPROCAL_EPISODE_ABORTED", Phase10Telemetry.fields(
            "experiment_id", e.experimentId, "episode_id", e.episodeId,
            "stage_id", e.coordinator.stageId(), "reason", reason));
        release(e);
    }
    private static void release(Episode e) {
        EPISODES.remove(e.episodeId); CLAIMS.remove(e.a, e); CLAIMS.remove(e.b, e);
        boolean anySameWorld = false;
        for (Episode other : EPISODES.values()) {
            if (other.world == e.world) { anySameWorld = true; break; }
        }
        if (!anySameWorld && e.world != null) {
            ChunkTensionData state = ChunkTensionData.getServerState(e.world);
            if (state != null) state.clearExperimentIntegrationRegion();
        }
    }
    public static synchronized void clearForTests() { abortAll("TEST_RESET"); EPISODES.clear(); CLAIMS.clear(); }
}
