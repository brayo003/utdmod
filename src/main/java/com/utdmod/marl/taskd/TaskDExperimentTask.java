package com.utdmod.marl.taskd;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * Production Task D consequential collective task. Every substrate contribution uses the
 * authoritative ChunkTensionData impulse path via TaskDSubstrateContributionService; every
 * receiver observation uses TaskDObservationAdapter over the published snapshot; both
 * receivers are independent TaskDReceiverController instances with frozen policies. Task
 * mechanics and experimental controls match the corrected Phase 4 specification exactly.
 */
public final class TaskDExperimentTask {
    private final String condition;
    private final long seed;
    private final int hiddenBit;
    private final int receiverSite;
    private final TaskDSubstrateRuntime runtime;
    private final TaskDReceiverController relayController;
    private final TaskDReceiverController deciderController;
    private final TaskDTelemetry telemetry;

    private final List<Map<String, Object>> contributionTelemetry = new ArrayList<>();
    private final List<ChunkPos> sourceTargetsUsed = new ArrayList<>();
    private final List<ChunkPos> relayTargetsUsed = new ArrayList<>();
    private double sourceTotalImpulse;
    private int sourceContributionCalls;
    private double relayTotalImpulse;
    private int relayContributionCalls;
    private int phase;
    private boolean done;
    private TaskDObservation a1Observation;
    private TaskDObservation a2RawObservation;
    private TaskDObservation a2Observation;

    public TaskDExperimentTask(String condition, long seed, TaskDSubstrateRuntime runtime,
                               TaskDReceiverController relayController,
                               TaskDReceiverController deciderController,
                               TaskDTelemetry telemetry) {
        if (!TaskDContract.isValidCondition(condition)) {
            throw new IllegalArgumentException("unknown Task D condition: " + condition);
        }
        if (runtime == null) throw new IllegalArgumentException("runtime is null");
        if (relayController == null || relayController.receiverRole() != TaskDRole.RELAY) {
            throw new IllegalArgumentException("relay controller required for A1");
        }
        if (deciderController == null || deciderController.receiverRole() != TaskDRole.DECIDER) {
            throw new IllegalArgumentException("decider controller required for A2");
        }
        this.condition = condition;
        this.seed = seed;
        this.runtime = runtime;
        this.relayController = relayController;
        this.deciderController = deciderController;
        this.telemetry = telemetry == null ? TaskDTelemetry.getInstance() : telemetry;
        Random rng = new Random(seed * 6364136223846793005L + 1442695040888963407L);
        this.hiddenBit = rng.nextInt(2);
        this.receiverSite = rng.nextInt(2);
        rng.nextInt(4); // preserve corrected reference RNG consumption (distance)
        resetTimeline();
    }

    public String condition() { return condition; }
    public long seed() { return seed; }
    public int hiddenBit() { return hiddenBit; }
    public int receiverSite() { return receiverSite; }
    public int phase() { return phase; }
    public boolean done() { return done; }
    public long tick() { return runtime.tick(); }
    public TaskDObservation a1Observation() { return a1Observation; }
    public TaskDObservation a2Observation() { return a2Observation; }
    public TaskDObservation a2RawObservation() { return a2RawObservation; }

    private ChunkPos sourceChunk() { return TaskDGeometry.sourceChunk(hiddenBit); }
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

    private Map<String, Object> contributeMulti(Map<ChunkPos, Integer> counts, long atTick,
                                                TaskDRole role, String producerId) {
        TaskDSubstrateContributionService.ContributionReport report =
            TaskDSubstrateContributionService.contributeCounts(runtime.data(), producerId, role,
                counts, atTick, usesContribution());
        for (TaskDContributionRecord rec : report.records()) telemetry.recordContribution(rec);
        if (role == TaskDRole.PRODUCER) {
            sourceContributionCalls += counts.size();
            sourceTotalImpulse += report.totalImpulse();
            for (ChunkPos pos : counts.keySet()) {
                if (!sourceTargetsUsed.contains(pos)) sourceTargetsUsed.add(pos);
            }
        } else {
            relayContributionCalls += counts.size();
            relayTotalImpulse += report.totalImpulse();
            for (ChunkPos pos : counts.keySet()) {
                if (!relayTargetsUsed.contains(pos)) relayTargetsUsed.add(pos);
            }
        }
        Map<String, Object> m = report.toMap();
        m.put("condition", condition);
        m.put("phase", phase);
        m.put("role", role.name());
        m.put("agent_id", role.agentId());
        m.put("producer_id", producerId);
        m.put("call_tick", atTick);
        m.put("target_chunk", counts.size() == 1
            ? List.of(counts.keySet().iterator().next().x, counts.keySet().iterator().next().z)
            : null);
        m.put("requested_count", counts.size() == 1 ? counts.values().iterator().next() : null);
        m.put("requested_targets", requestedTargets(counts));
        contributionTelemetry.add(m);
        return m;
    }

    private static List<Map<String, Object>> requestedTargets(Map<ChunkPos, Integer> counts) {
        List<Map<String, Object>> out = new ArrayList<>();
        for (Map.Entry<ChunkPos, Integer> e : counts.entrySet()) {
            Map<String, Object> t = new LinkedHashMap<>();
            t.put("chunk", List.of(e.getKey().x, e.getKey().z));
            t.put("count", e.getValue());
            out.add(t);
        }
        return out;
    }

    private Map<String, Object> contributeOne(ChunkPos pos, int count, long atTick,
                                              TaskDRole role, String producerId) {
        Map<ChunkPos, Integer> m = new LinkedHashMap<>();
        m.put(pos, count);
        return contributeMulti(m, atTick, role, producerId);
    }

    private void advance(int steps) {
        for (int i = 0; i < steps; i++) {
            runtime.integrate(TaskDContract.CANDIDATE_CHUNKS, runtime.tick() + TaskDContract.TICK_STEP);
        }
    }

    private void producerPulse(ChunkPos intendedTarget, String producerId) {
        ChunkPos target = sourceWrong() ? TaskDGeometry.oppositeSource(intendedTarget) : intendedTarget;
        contributeOne(target, TaskDContract.CONTRIB_COUNT, runtime.tick() + TaskDContract.TICK_STEP,
            TaskDRole.PRODUCER, producerId);
        advance(1);
    }

    private void resetTimeline() {
        ChunkPos target = sourceChunk();
        for (int i = 0; i < TaskDContract.PRODUCER_SUBSTEPS; i++) {
            producerPulse(target, "A0");
        }
        advance(TaskDContract.INTER_PHASE_ADVANCE);
        phase = 0;
        a1Observation = observeRaw(TaskDRole.RELAY);
    }

    private TaskDObservation observeRaw(TaskDRole role) {
        ChunkPos chunk = role == TaskDRole.RELAY ? TaskDContract.HUB : TaskDContract.RELAY_DECIDER;
        double phaseNorm = role == TaskDRole.RELAY ? 0.0 : 1.0;
        double noise = (seed & 0xFFFFL) / 65535.0;
        return TaskDObservationAdapter.sample(runtime.data(), role.agentId(), role,
            chunk.x, chunk.z, phaseNorm, 0.0, noise, runtime.tick(), runtime::isChunkLoaded);
    }

    private TaskDObservation applyObservationControls(TaskDRole role, TaskDObservation raw) {
        if (role == TaskDRole.DECIDER && relayCleared()) {
            return raw.withControlledSubstrateOverride(new double[TaskDContract.SUBSTRATE_DIM],
                "C_RELAY_CLEARED");
        }
        return raw;
    }

    private void executeRelayContribution(int a1Action) {
        if (a1Action == 0) {
            advance(TaskDContract.RELAY_STEPS);
            return;
        }
        if (relayIrrelevant()) {
            Map<ChunkPos, Integer> split = new LinkedHashMap<>();
            split.put(TaskDContract.RELAY_SITE_0, TaskDContract.RELAY_IRRELEVANT_COUNT_PER_SITE);
            split.put(TaskDContract.RELAY_SITE_1, TaskDContract.RELAY_IRRELEVANT_COUNT_PER_SITE);
            for (int i = 0; i < TaskDContract.RELAY_STEPS; i++) {
                contributeMulti(split, runtime.tick() + TaskDContract.TICK_STEP,
                    TaskDRole.RELAY, "A1");
                advance(1);
            }
            return;
        }
        ChunkPos intended = TaskDGeometry.relayChunkForAction(a1Action);
        ChunkPos actual = relayWrong() ? TaskDGeometry.oppositeRelay(intended) : intended;
        for (int i = 0; i < TaskDContract.RELAY_STEPS; i++) {
            contributeOne(actual, TaskDContract.CONTRIB_COUNT,
                runtime.tick() + TaskDContract.TICK_STEP, TaskDRole.RELAY, "A1");
            advance(1);
        }
    }

    public Map<String, Object> runEpisode() {
        if (done) throw new IllegalStateException("Task D episode already done");
        TaskDDecision relayDecision = relayController.decide("A1", a1Observation, runtime.tick());
        TaskDOutcome.ActionScore a1 = TaskDOutcome.score(relayDecision.requestedAction(),
            hiddenBit, TaskDRole.RELAY);

        if (!relayDelayed()) {
            executeRelayContribution(a1.effectiveAction());
        } else if (a1.effectiveAction() == 0) {
            advance(TaskDContract.RELAY_STEPS);
        }
        advance(TaskDContract.INTER_PHASE_ADVANCE);
        phase = 1;

        a2RawObservation = observeRaw(TaskDRole.DECIDER);
        a2Observation = applyObservationControls(TaskDRole.DECIDER, a2RawObservation);
        TaskDDecision deciderDecision = deciderController.decide("A2", a2Observation, runtime.tick());
        TaskDOutcome.ActionScore a2 = TaskDOutcome.score(deciderDecision.requestedAction(),
            hiddenBit, TaskDRole.DECIDER);

        if (relayDelayed() && a1.effectiveAction() > 0) {
            ChunkPos intended = TaskDGeometry.relayChunkForAction(a1.effectiveAction());
            for (int i = 0; i < TaskDContract.RELAY_STEPS; i++) {
                contributeOne(intended, TaskDContract.CONTRIB_COUNT,
                    runtime.tick() + TaskDContract.TICK_STEP, TaskDRole.RELAY, "A1");
                advance(1);
            }
        }
        done = true;
        double collective = TaskDOutcome.collective(a1.reward(), a1.success(),
            a2.reward(), a2.success());
        boolean jointSuccess = a1.success() && a2.success();

        Map<String, Object> result = baseResult();
        result.put("done", true);
        result.put("phase", phase);
        result.put("tick", runtime.tick());
        result.put("hidden_bit", hiddenBit);
        result.put("receiver_site", receiverSite);
        result.put("a1_observation", a1Observation.toMap());
        result.put("a2_raw_observation", a2RawObservation.toMap());
        result.put("a2_observation", a2Observation.toMap());
        result.put("a2_receiver_published_substrate",
            toList(a2RawObservation.substrateSlice()));
        result.put("a1_decision", relayDecision.toMap());
        result.put("a2_decision", deciderDecision.toMap());
        result.put("a1_action_requested", a1.requestedAction());
        result.put("a1_action_effective", a1.effectiveAction());
        result.put("a1_action_name", a1.actionName());
        result.put("a1_action_valid", a1.actionValid());
        result.put("a1_success", a1.success());
        result.put("a1_reward", a1.reward());
        result.put("a2_action_requested", a2.requestedAction());
        result.put("a2_action_effective", a2.effectiveAction());
        result.put("a2_action_name", a2.actionName());
        result.put("a2_action_valid", a2.actionValid());
        result.put("a2_success", a2.success());
        result.put("a2_reward", a2.reward());
        Map<String, Object> rewards = new LinkedHashMap<>();
        rewards.put("A1", a1.reward());
        rewards.put("A2", a2.reward());
        result.put("rewards", rewards);
        result.put("collective_reward", collective);
        result.put("joint_success", jointSuccess);
        result.put("source_total_impulse", sourceTotalImpulse);
        result.put("relay_total_impulse", relayTotalImpulse);
        result.put("source_contribution_calls", sourceContributionCalls);
        result.put("relay_contribution_calls", relayContributionCalls);
        result.put("source_targets_used", chunkList(sourceTargetsUsed));
        result.put("relay_targets_used", chunkList(relayTargetsUsed));
        result.put("contributions", new ArrayList<>(contributionTelemetry));
        result.put("published_probe", probePublished());
        telemetry.recordOutcome(outcomeSummary(a1, a2, collective, jointSuccess));
        return result;
    }

    private Map<String, Object> outcomeSummary(TaskDOutcome.ActionScore a1,
                                               TaskDOutcome.ActionScore a2,
                                               double collective, boolean jointSuccess) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("schema_id", TaskDContract.TELEMETRY_SCHEMA_ID);
        m.put("experiment_id", TaskDConfig.experimentId);
        m.put("condition", condition);
        m.put("seed", seed);
        m.put("hidden_bit", hiddenBit);
        m.put("a1_action", a1.actionName());
        m.put("a2_action", a2.actionName());
        m.put("a1_reward", a1.reward());
        m.put("a2_reward", a2.reward());
        m.put("collective_reward", collective);
        m.put("joint_success", jointSuccess);
        return m;
    }

    private Map<String, Object> baseResult() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("schema_id", TaskDContract.TELEMETRY_SCHEMA_ID);
        m.put("implementation_version", TaskDContract.IMPLEMENTATION_VERSION);
        m.put("experiment_id", TaskDConfig.experimentId);
        m.put("condition", condition);
        m.put("seed", seed);
        m.put("published_epoch_id", runtime.data().getPublishedEpochId());
        m.put("published_tick", runtime.data().getPublishedTick());
        m.put("telemetry_event_count", telemetry.events().size());
        return m;
    }

    private Map<String, Object> probePublished() {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("published_epoch_id", runtime.data().getPublishedEpochId());
        out.put("published_tick", runtime.data().getPublishedTick());
        List<Map<String, Object>> chunks = new ArrayList<>();
        Map<ChunkPos, SubstrateState> view = runtime.data().getPublishedSubstrateView();
        for (ChunkPos pos : TaskDContract.CANDIDATE_CHUNKS) {
            SubstrateState s = view.get(pos);
            Map<String, Object> c = new LinkedHashMap<>();
            c.put("chunk", List.of(pos.x, pos.z));
            c.put("present", s != null);
            if (s != null) {
                c.put("activation", s.getActivation());
                c.put("memory", s.getMemory());
                c.put("field_depth", s.getFieldDepth());
                c.put("baseline", s.getBaseline());
                c.put("transport", s.getTransport());
            }
            chunks.add(c);
        }
        out.put("chunks", chunks);
        return out;
    }

    private static List<Double> toList(double[] values) {
        List<Double> out = new ArrayList<>();
        for (double v : values) out.add(v);
        return out;
    }

    private static List<List<Integer>> chunkList(List<ChunkPos> positions) {
        List<List<Integer>> out = new ArrayList<>();
        for (ChunkPos p : positions) out.add(List.of(p.x, p.z));
        return out;
    }
}
