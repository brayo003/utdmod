package com.utdmod.marl.taskd;

import com.utdmod.entity.TaskDProducerEntity;
import com.utdmod.entity.TaskDReceiverEntity;
import com.utdmod.entity.TaskDRelayEntity;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.world.taskd.TaskDMinecraftObjective;
import net.minecraft.block.Blocks;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;

import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.List;
import java.util.Random;

/** Server-thread-only ordered Task D episode scheduler. One episode may run per ServerWorld. */
public final class TaskDServerCoordinator {
    private static final Map<ServerWorld, Episode> ACTIVE = new IdentityHashMap<>();

    private TaskDServerCoordinator() { }

    public static synchronized String status(ServerWorld world) {
        Episode episode = ACTIVE.get(world);
        return episode == null ? "idle" : episode.summary();
    }

    public static synchronized boolean active(ServerWorld world) { return ACTIVE.containsKey(world); }

    public static synchronized boolean activeTrial(ServerWorld world, String trialId) {
        Episode episode = ACTIVE.get(world);
        return episode != null && episode.trialId.equals(trialId);
    }

    /** END_WORLD_TICK runs before the server's end-tick clock increment, so report the active tick. */
    private static long currentServerTick() { return TensionTraceClock.getServerTick() + 1L; }

    public static synchronized void start(ServerWorld world, String trialId,
                                          String condition, int seed) {
        if (world == null) throw new IllegalArgumentException("server world is required");
        if (ACTIVE.containsKey(world)) throw new IllegalStateException("a Task D episode is already active in this world");
        if (!TaskDConfig.enabled || !TaskDConfig.taskActivationEnabled) {
            throw new IllegalStateException("marl_taskd_enabled and marl_taskd_task_activation_enabled must both be true");
        }
        if (!TaskDConfig.telemetryEnabled) {
            throw new IllegalStateException("marl_taskd_telemetry_enabled must be true");
        }
        if (TaskDConfig.producerRole != TaskDRole.PRODUCER
                || TaskDConfig.receiverRole != TaskDRole.DECIDER) {
            throw new IllegalStateException("Task D requires producer_role=PRODUCER and receiver_role=DECIDER");
        }
        if (!TaskDContract.isValidCondition(condition)) {
            throw new IllegalArgumentException("condition is outside corrected Task D contract: " + condition);
        }
        if (trialId == null || trialId.isBlank()) throw new IllegalArgumentException("trial id is required");
        if (TaskDTelemetry.getInstance().hasTrialInitialization(trialId)) {
            throw new IllegalStateException("trial id already appears in durable telemetry and cannot be reused: " + trialId);
        }
        if (seed < TaskDConfig.MIN_POLICY_SEED || seed > TaskDConfig.MAX_POLICY_SEED) {
            throw new IllegalArgumentException("seed must be in the frozen 4101..4110 cohort");
        }
        TaskDProducerEntity producer = exactlyOne(world, TaskDProducerEntity.class, trialId);
        TaskDRelayEntity relay = exactlyOne(world, TaskDRelayEntity.class, trialId);
        TaskDReceiverEntity receiver = exactlyOne(world, TaskDReceiverEntity.class, trialId);
        if (!producer.persistedRoleValid() || !relay.persistedRoleValid() || !receiver.persistedRoleValid()) {
            throw new IllegalStateException("persisted entity role mismatch; refusing to start");
        }
        if (!TaskDConfig.experimentId.equals(producer.experimentId())
                || !producer.experimentId().equals(relay.experimentId())
                || !producer.experimentId().equals(receiver.experimentId())) {
            throw new IllegalStateException("assigned entity experiment identities do not match Task D configuration");
        }
        if (!condition.equals(producer.conditionId()) || !condition.equals(relay.conditionId())
                || !condition.equals(receiver.conditionId())) {
            throw new IllegalStateException("assigned entity conditions do not match requested trial condition");
        }
        for (com.utdmod.entity.TaskDAgentEntity entity : List.of(producer, relay, receiver)) {
            if (entity.assignedPosition() == null || !entity.getBlockPos().equals(entity.assignedPosition())) {
                throw new IllegalStateException("entity moved from its assigned role location: " + entity.taskRole());
            }
        }
        for (ChunkPos chunk : TaskDContract.CANDIDATE_CHUNKS) {
            if (!world.isChunkLoaded(chunk.x, chunk.z)) {
                throw new IllegalStateException("required Task D chunk is not loaded: " + chunk.x + "," + chunk.z);
            }
        }
        if (TaskDPolicyModel.loadBundled(seed, TaskDRole.RELAY) == null
                || TaskDPolicyModel.loadBundled(seed, TaskDRole.DECIDER) == null) {
            throw new IllegalStateException("both frozen role models must be available");
        }
        BlockPos target0 = receiver.getBlockPos().add(0, 0, -1).toImmutable();
        BlockPos target1 = receiver.getBlockPos().add(0, 0, 1).toImmutable();
        if (!world.isChunkLoaded(target0) || !world.isChunkLoaded(target1)
                || !world.getBlockState(target0).isAir() || !world.getBlockState(target1).isAir()) {
            throw new IllegalStateException("receiver objective targets must be loaded air blocks at the assigned receiver site");
        }

        boolean armed0 = world.setBlockState(target0, Blocks.STONE.getDefaultState());
        boolean armed1 = world.setBlockState(target1, Blocks.STONE.getDefaultState());
        if (!armed0 || !armed1 || !world.getBlockState(target0).isOf(Blocks.STONE)
                || !world.getBlockState(target1).isOf(Blocks.STONE)) {
            TaskDMinecraftObjective.cleanup(world, target0, target1);
            throw new IllegalStateException("Minecraft did not establish both objective target blocks");
        }
        Episode episode = new Episode(world, trialId, condition, seed, producer, relay,
            receiver, target0, target1);
        try {
            Map<String, Object> event = episode.identityEvent();
            event.put("condition", condition);
            event.put("seed", seed);
            event.put("hidden_bit", episode.hiddenBit);
            event.put("server_tick", currentServerTick());
            event.put("published_epoch_id", episode.runtime.data().getPublishedEpochId());
            event.put("published_tick", episode.runtime.data().getPublishedTick());
            TaskDTelemetry.getInstance().recordEvent("trial_initialized", event);
            Map<String, Object> objective = new LinkedHashMap<>();
            objective.put("experiment_id", producer.experimentId());
            objective.put("trial_id", trialId);
            objective.put("target_0", List.of(target0.getX(), target0.getY(), target0.getZ()));
            objective.put("target_1", List.of(target1.getX(), target1.getY(), target1.getZ()));
            objective.put("baseline_block_0", "minecraft:air");
            objective.put("baseline_block_1", "minecraft:air");
            objective.put("armed_block_0", "minecraft:stone");
            objective.put("armed_block_1", "minecraft:stone");
            objective.put("condition", condition);
            objective.put("server_tick", currentServerTick());
            objective.put("objective_completed", false);
            TaskDTelemetry.getInstance().recordEvent("objective_state", objective);
            ACTIVE.put(world, episode);
        } catch (RuntimeException error) {
            world.setBlockState(target0, Blocks.AIR.getDefaultState());
            world.setBlockState(target1, Blocks.AIR.getDefaultState());
            throw error;
        }
    }

    public static synchronized void stop(ServerWorld world, String reason) {
        Episode episode = ACTIVE.remove(world);
        if (episode != null) episode.interrupt(reason == null ? "operator_stop" : reason);
    }

    public static synchronized void tick(ServerWorld world) {
        Episode episode = ACTIVE.get(world);
        if (episode == null) return;
        try {
            episode.tick();
            if (episode.done) ACTIVE.remove(world);
        } catch (RuntimeException error) {
            ACTIVE.remove(world);
            episode.interrupt("runtime_error:" + error.getClass().getSimpleName() + ":" + error.getMessage());
        }
    }

    public static synchronized void stopAll(String reason) {
        for (Episode episode : ACTIVE.values()) episode.interrupt(reason);
        ACTIVE.clear();
    }

    public static synchronized void entityUnloaded(net.minecraft.entity.Entity entity, ServerWorld world) {
        Episode episode = ACTIVE.get(world);
        if (episode != null && episode.contains(entity.getUuidAsString())) {
            ACTIVE.remove(world);
            episode.interrupt("taskd_entity_unloaded:" + entity.getUuidAsString());
        }
    }

    private static <T extends net.minecraft.entity.Entity> T exactlyOne(
            ServerWorld world, Class<T> type, String trialId) {
        if (!com.utdmod.entity.TaskDAgentEntity.class.isAssignableFrom(type)) {
            throw new IllegalArgumentException("Task D lookup type must be a TaskDAgentEntity");
        }
        @SuppressWarnings("unchecked")
        Class<? extends com.utdmod.entity.TaskDAgentEntity> agentType =
            (Class<? extends com.utdmod.entity.TaskDAgentEntity>) type;
        java.util.List<? extends com.utdmod.entity.TaskDAgentEntity> found =
            TaskDAgentEntityLookup.inCandidateChunks(world, agentType,
                entity -> entity.isAlive() && trialId.equals(entity.trialId()));
        if (found.size() != 1) {
            throw new IllegalStateException("trial " + trialId + " requires exactly one "
                + type.getSimpleName() + "; found " + found.size());
        }
        return type.cast(found.get(0));
    }

    private static final class Episode {
        private enum Phase { PRODUCER, INTERPHASE_TO_RELAY, RELAY_OBSERVE,
            RELAY_NOOP_ADVANCE, RELAY_CONTRIBUTE, INTERPHASE_TO_DECIDER,
            DECIDER_OBSERVE, DONE }
        private final ServerWorld world;
        private final String trialId;
        private final String condition;
        private final int seed;
        private final int hiddenBit;
        private final TaskDProducerEntity producer;
        private final TaskDRelayEntity relay;
        private final TaskDReceiverEntity receiver;
        private final BlockPos target0;
        private final BlockPos target1;
        private final TaskDLiveRuntime runtime;
        private Phase phase = Phase.PRODUCER;
        private int pulse;
        private int relayAction;
        private long dueTick;
        private boolean done;

        private Episode(ServerWorld world, String trialId, String condition, int seed,
                        TaskDProducerEntity producer, TaskDRelayEntity relay,
                        TaskDReceiverEntity receiver, BlockPos target0, BlockPos target1) {
            this.world = world;
            this.trialId = trialId;
            this.condition = condition;
            this.seed = seed;
            // Same scenario seed yields the same hidden answer in paired B_SHARED / D_RELAY_WRONG trials.
            Random scenario = new Random(seed * 6364136223846793005L + 1442695040888963407L);
            this.hiddenBit = scenario.nextInt(2);
            scenario.nextInt(2); // receiver-site draw retained from the Phase 4 corrective scenario
            scenario.nextInt(4); // distance draw retained from the Phase 4 corrective scenario
            this.producer = producer;
            this.relay = relay;
            this.receiver = receiver;
            this.target0 = target0;
            this.target1 = target1;
            this.runtime = new TaskDLiveRuntime(world);
            this.dueTick = currentServerTick() + TaskDContract.TICK_STEP;
        }

        private void tick() {
            int transitions = 0;
            while (!done && currentServerTick() >= dueTick && transitions++ < 16) {
                Phase before = phase;
                switch (phase) {
                    case PRODUCER -> producerPulse();
                    case INTERPHASE_TO_RELAY -> interphaseStep("A0_to_A1", Phase.RELAY_OBSERVE);
                    case RELAY_OBSERVE -> relayDecision();
                    case RELAY_NOOP_ADVANCE -> relayNoopStep();
                    case RELAY_CONTRIBUTE -> relayPulse();
                    case INTERPHASE_TO_DECIDER -> interphaseStep("A1_to_A2", Phase.DECIDER_OBSERVE);
                    case DECIDER_OBSERVE -> deciderAction();
                    case DONE -> { done = true; }
                }
                if (phase == before && currentServerTick() < dueTick) break;
            }
        }

        private void producerPulse() {
            ChunkPos source = TaskDGeometry.sourceChunk(hiddenBit);
            if (sourceWrong()) source = TaskDGeometry.oppositeSource(source);
            requireApplied(producer.contribute(trialId + ":A0:" + pulse, runtime, source,
                TaskDContract.CONTRIB_COUNT, usesContribution()), "A0 producer contribution", usesContribution());
            publish("A0");
            pulse++;
            if (pulse >= TaskDContract.PRODUCER_SUBSTEPS) {
                phase = Phase.INTERPHASE_TO_RELAY;
                pulse = 0;
                dueTick = currentServerTick() + TaskDContract.TICK_STEP;
            } else {
                dueTick = currentServerTick() + TaskDContract.TICK_STEP;
            }
        }

        private void relayDecision() {
            TaskDObservation observation = TaskDObservationAdapter.sample(runtime.data(),
                relay.getUuidAsString(), TaskDRole.RELAY, TaskDContract.HUB.x, TaskDContract.HUB.z,
                0.0, 0.0, (seed & 0xFFFF) / 65535.0, currentServerTick(), runtime::isChunkLoaded);
            recordObservation("A1", observation);
            TaskDDecision decision = relay.infer(observation, currentServerTick());
            relayAction = decision.effectiveAction();
            recordActionRequested(relay.getUuidAsString(), "relay_site",
                decision.requestedAction(), decision.actionName());
            if (relayAction == 0) {
                phase = Phase.RELAY_NOOP_ADVANCE;
                pulse = 0;
                dueTick = currentServerTick() + TaskDContract.TICK_STEP;
            } else if (relayDelayed()) {
                phase = Phase.INTERPHASE_TO_DECIDER;
                pulse = 0;
                dueTick = currentServerTick() + TaskDContract.TICK_STEP;
            } else {
                phase = Phase.RELAY_CONTRIBUTE;
                pulse = 0;
                dueTick = currentServerTick() + TaskDContract.TICK_STEP;
            }
        }

        private void relayPulse() {
            ChunkPos intended = TaskDGeometry.relayChunkForAction(relayAction);
            ChunkPos target = relayWrong()
                ? TaskDGeometry.oppositeRelay(intended) : intended;
            if (relayIrrelevant()) {
                requireApplied(relay.contribute(trialId + ":A1:" + pulse + ":0", runtime,
                    TaskDContract.RELAY_SITE_0, TaskDContract.RELAY_IRRELEVANT_COUNT_PER_SITE,
                    usesContribution()), "A1 irrelevant relay site 0", usesContribution());
                requireApplied(relay.contribute(trialId + ":A1:" + pulse + ":1", runtime,
                    TaskDContract.RELAY_SITE_1, TaskDContract.RELAY_IRRELEVANT_COUNT_PER_SITE,
                    usesContribution()), "A1 irrelevant relay site 1", usesContribution());
            } else {
                requireApplied(relay.contribute(trialId + ":A1:" + pulse, runtime, target,
                    TaskDContract.CONTRIB_COUNT, usesContribution()), "A1 relay contribution", usesContribution());
            }
            publish("A1");
            pulse++;
            if (pulse >= TaskDContract.RELAY_STEPS) {
                phase = Phase.INTERPHASE_TO_DECIDER;
                pulse = 0;
                dueTick = currentServerTick() + TaskDContract.TICK_STEP;
            } else {
                dueTick = currentServerTick() + TaskDContract.TICK_STEP;
            }
        }

        private void deciderAction() {
            TaskDObservation observation = TaskDObservationAdapter.sample(runtime.data(),
                receiver.getUuidAsString(), TaskDRole.DECIDER,
                TaskDContract.RELAY_DECIDER.x, TaskDContract.RELAY_DECIDER.z,
                1.0, 0.0, (seed & 0xFFFF) / 65535.0, currentServerTick(), runtime::isChunkLoaded);
            TaskDObservation rawObservation = observation;
            if (relayCleared()) {
                observation = observation.withControlledSubstrateOverride(
                    new double[TaskDContract.SUBSTRATE_DIM], "C_RELAY_CLEARED");
            }
            recordObservation("A2", observation);
            TaskDDecision decision = receiver.infer(observation, currentServerTick());
            recordActionRequested(receiver.getUuidAsString(), "minecraft_objective",
                decision.requestedAction(), decision.actionName());
            TaskDMinecraftObjective.ActionResult worldAction =
                receiver.executeChoice(decision, target0, target1);
            int selectedBit = TaskDMinecraftObjective.targetIndexForAction(decision.effectiveAction());
            boolean a1Success = relayAction > 0 && relayAction - 1 == hiddenBit;
            boolean a2Success = worldAction.executed() && selectedBit == hiddenBit;
            double a1Reward = relayAction == 0 ? -0.2 : a1Success ? 1.0 : -1.0;
            double a2Reward = decision.effectiveAction() == 0 ? -0.2 : a2Success ? 1.0 : -1.0;
            boolean jointSuccess = a1Success && a2Success;
            double collectiveReward = a1Reward + a2Reward + (jointSuccess ? 0.5 : 0.0);
            Map<String, Object> outcome = identityEvent();
            outcome.put("condition", condition);
            outcome.put("seed", seed);
            outcome.put("a1_action", relayAction);
            outcome.put("a1_success", a1Success);
            outcome.put("a1_reward", a1Reward);
            outcome.put("a2_action", decision.effectiveAction());
            outcome.put("a2_success", a2Success);
            outcome.put("a2_reward", a2Reward);
            outcome.put("actual_objective_completed", worldAction.executed());
            outcome.put("actual_world_changed", worldAction.changedWorld());
            outcome.put("hidden_bit", hiddenBit);
            outcome.put("joint_success", jointSuccess);
            outcome.put("collective_reward", collectiveReward);
            outcome.put("a2_raw_observation", rawObservation.toMap());
            outcome.put("a2_effective_observation", observation.toMap());
            outcome.put("server_tick", currentServerTick());
            outcome.put("published_epoch_id", runtime.data().getPublishedEpochId());
            outcome.put("published_tick", runtime.data().getPublishedTick());
            if (relayDelayed() && relayAction > 0) {
                ChunkPos delayedTarget = TaskDGeometry.relayChunkForAction(relayAction);
                for (int i = 0; i < TaskDContract.RELAY_STEPS; i++) {
                    requireApplied(relay.contribute(trialId + ":A1:delayed:" + i, runtime,
                        delayedTarget, TaskDContract.CONTRIB_COUNT, usesContribution()),
                        "delayed A1 relay contribution", usesContribution());
                    publish("A1_DELAYED_AFTER_A2");
                }
            }
            TaskDTelemetry.getInstance().recordOutcome(outcome);
            cleanupObjective();
            done = true;
            phase = Phase.DONE;
        }

        private void publish(String producerId) {
            runtime.integrate(TaskDContract.CANDIDATE_CHUNKS, currentServerTick());
            Map<String, Object> event = identityEvent();
            event.put("producer_id", producerId);
            event.put("server_tick", currentServerTick());
            event.put("published_epoch_id", runtime.data().getPublishedEpochId());
            event.put("published_tick", runtime.data().getPublishedTick());
            TaskDTelemetry.getInstance().recordEvent("substrate_published", event);
        }

        private void relayNoopStep() {
            runtime.integrate(TaskDContract.CANDIDATE_CHUNKS, currentServerTick());
            recordPublication("A1_NOOP_ADVANCE");
            pulse++;
            if (pulse >= TaskDContract.RELAY_STEPS) {
                phase = Phase.INTERPHASE_TO_DECIDER;
                pulse = 0;
            }
            dueTick = currentServerTick() + TaskDContract.TICK_STEP;
        }

        private void interphaseStep(String label, Phase nextPhase) {
            runtime.integrate(TaskDContract.CANDIDATE_CHUNKS, currentServerTick());
            recordPublication(label);
            pulse++;
            if (pulse >= TaskDContract.INTER_PHASE_ADVANCE) {
                phase = nextPhase;
                pulse = 0;
                dueTick = currentServerTick();
                return;
            }
            dueTick = currentServerTick() + TaskDContract.TICK_STEP;
        }

        private void recordPublication(String producerId) {
            Map<String, Object> event = identityEvent();
            event.put("producer_id", producerId);
            event.put("server_tick", currentServerTick());
            event.put("published_epoch_id", runtime.data().getPublishedEpochId());
            event.put("published_tick", runtime.data().getPublishedTick());
            TaskDTelemetry.getInstance().recordEvent("substrate_published", event);
        }

        private void requireApplied(TaskDSubstrateContributionService.ContributionReport report,
                                    String label, boolean expectedApplied) {
            if (report == null || report.records().isEmpty()
                    || report.records().stream().anyMatch(record -> record.applied() != expectedApplied)) {
                throw new IllegalStateException(label + " was not applied through the UTD substrate");
            }
        }

        private boolean sourceWrong() {
            return "D_SOURCE_WRONG".equals(condition) || "D_BOTH_WRONG".equals(condition);
        }

        private boolean relayWrong() {
            return "D_RELAY_WRONG".equals(condition) || "D_BOTH_WRONG".equals(condition);
        }

        private boolean relayCleared() { return "C_RELAY_CLEARED".equals(condition); }
        private boolean relayDelayed() { return "C_RELAY_DELAYED".equals(condition); }
        private boolean relayIrrelevant() { return "C_RELAY_IRRELEVANT".equals(condition); }
        private boolean usesContribution() { return !"C_ABLATION".equals(condition); }

        private void recordObservation(String role, TaskDObservation observation) {
            Map<String, Object> event = identityEvent();
            event.put("role", role);
            event.put("entity_uuid", role.equals("A1") ? relay.getUuidAsString() : receiver.getUuidAsString());
            net.minecraft.util.math.BlockPos position = role.equals("A1")
                ? relay.getBlockPos() : receiver.getBlockPos();
            event.put("world_position", List.of(position.getX(), position.getY(), position.getZ()));
            event.put("observation", observation.toMap());
            event.put("server_tick", currentServerTick());
            event.put("published_epoch_id", observation.publishedEpochId());
            event.put("published_tick", observation.publishedTick());
            TaskDTelemetry.getInstance().recordEvent("observation", event);
        }

        private void recordActionRequested(String entityUuid, String actionType, int action, String name) {
            Map<String, Object> event = identityEvent();
            event.put("entity_uuid", entityUuid);
            event.put("action_type", actionType);
            event.put("requested_action", action);
            event.put("action_name", name);
            event.put("server_tick", currentServerTick());
            TaskDTelemetry.getInstance().recordEvent("action_requested", event);
        }

        private Map<String, Object> identityEvent() {
            Map<String, Object> event = new LinkedHashMap<>();
            event.put("experiment_id", producer.experimentId());
            event.put("trial_id", trialId);
            event.put("producer_uuid", producer.getUuidAsString());
            event.put("relay_uuid", relay.getUuidAsString());
            event.put("receiver_uuid", receiver.getUuidAsString());
            event.put("producer_position", position(producer.getBlockPos()));
            event.put("relay_position", position(relay.getBlockPos()));
            event.put("receiver_position", position(receiver.getBlockPos()));
            event.put("producer_assigned_position", position(producer.assignedPosition()));
            event.put("relay_assigned_position", position(relay.assignedPosition()));
            event.put("receiver_assigned_position", position(receiver.assignedPosition()));
            return event;
        }

        private List<Integer> position(BlockPos pos) {
            return pos == null ? null : List.of(pos.getX(), pos.getY(), pos.getZ());
        }

        private String summary() {
            return "trial=" + trialId + " condition=" + condition + " phase=" + phase
                + " tick=" + currentServerTick() + " seed=" + seed;
        }

        private boolean contains(String uuid) {
            return producer.getUuidAsString().equals(uuid) || relay.getUuidAsString().equals(uuid)
                || receiver.getUuidAsString().equals(uuid);
        }

        private void interrupt(String reason) {
            if (done) return;
            Phase interruptedPhase = phase;
            done = true;
            phase = Phase.DONE;
            cleanupObjective();
            Map<String, Object> event = identityEvent();
            event.put("condition", condition);
            event.put("server_tick", currentServerTick());
            event.put("phase", interruptedPhase.name());
            event.put("reason", reason);
            TaskDTelemetry.getInstance().recordEvent("trial_interrupted", event);
        }

        private void cleanupObjective() {
            TaskDMinecraftObjective.cleanup(world, target0, target1);
            Map<String, Object> event = identityEvent();
            event.put("target_0", List.of(target0.getX(), target0.getY(), target0.getZ()));
            event.put("target_1", List.of(target1.getX(), target1.getY(), target1.getZ()));
            event.put("target_0_after_cleanup", world.isChunkLoaded(target0)
                ? world.getBlockState(target0).getBlock().toString() : null);
            event.put("target_1_after_cleanup", world.isChunkLoaded(target1)
                ? world.getBlockState(target1).getBlock().toString() : null);
            event.put("server_tick", currentServerTick());
            TaskDTelemetry.getInstance().recordEvent("trial_cleanup", event);
        }
    }
}
