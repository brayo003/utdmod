package com.utdmod.marl.phase4corrective;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * Corrective Phase 4 Task D and Task E headless environments. All substrate evolution,
 * contribution and observation occurs through production Java classes via
 * {@link CorrectiveSubstrateHarness}; this class only defines task mechanics and isolated
 * experimental controls. Original Phase 4 classes remain untouched.
 */
public final class CorrectiveTaskEnvironment {
    public static final int CONTRIB_COUNT = 4;
    public static final int PRODUCER_SUBSTEPS = 5;
    public static final ChunkPos HUB = new ChunkPos(0, 0);
    public static final ChunkPos SITE_0 = new ChunkPos(-1, 0);
    public static final ChunkPos SITE_1 = new ChunkPos(1, 0);
    public static final ChunkPos RELAY_SITE_0 = new ChunkPos(10, 0);
    public static final ChunkPos RELAY_DECIDER = new ChunkPos(11, 0);
    public static final ChunkPos RELAY_SITE_1 = new ChunkPos(12, 0);
    private static final double[] IRRELEVANT_VECTOR = {
        0.02, 0.004, 0.02, 0.004, 0.02, 0.004
    };

    private final String task;
    private final String condition;
    private final long seed;
    private final boolean verboseTelemetry;
    private final int hiddenBit;
    private final int receiverSite;
    private final int distance;
    private final CorrectiveSubstrateHarness harness;
    private final List<ChunkPos> candidates;
    private final List<Map<String, Object>> contributionTelemetry = new ArrayList<>();
    private final List<ChunkPos> sourceTargetsUsed = new ArrayList<>();
    private final List<ChunkPos> relayTargetsUsed = new ArrayList<>();
    private double sourceTotalImpulse;
    private int sourceContributionCalls;
    private double relayTotalImpulse;
    private int relayContributionCalls;
    private int phase;
    private int decisionsTaken;
    private boolean done;
    private double lastA1Reward;
    private boolean a1Success;
    private int a1EffectiveAction = -1;
    private int a2EffectiveAction = -1;
    private double[] a1Observation;
    private double[] a2Observation;
    private double[] a2RawReceiverSubstrate;
    private double[] decisionTimeReceiverSubstrate;
    private double[] initialObservation;
    private Map<String, Object> lastInfo;

    public CorrectiveTaskEnvironment(String task, String condition, long seed, Map<String, Object> overrides)
            throws Exception {
        if (!CorrectiveContracts.TASKS.contains(task)) throw new IllegalArgumentException("unknown task " + task);
        if (!CorrectiveContracts.conditionsFor(task).contains(condition)) {
            throw new IllegalArgumentException("unknown condition " + condition + " for task " + task);
        }
        this.task = task;
        this.condition = condition;
        this.seed = seed;
        this.verboseTelemetry = overrides != null
            && Boolean.parseBoolean(String.valueOf(overrides.getOrDefault("verbose_telemetry", false)));
        Random rng = new Random(seed * 6364136223846793005L + 1442695040888963407L);
        this.hiddenBit = rng.nextInt(2);
        this.receiverSite = rng.nextInt(2);
        int d = rng.nextInt(4);
        if (overrides != null && overrides.get("distance") != null) {
            Object raw = overrides.get("distance");
            d = raw instanceof Number ? ((Number) raw).intValue() : Integer.parseInt(String.valueOf(raw));
        }
        this.distance = Math.max(0, Math.min(3, d));
        this.harness = new CorrectiveSubstrateHarness();
        this.candidates = candidatesFor(task, distance);
        resetTimeline();
    }

    private static List<ChunkPos> candidatesFor(String task, int distance) {
        List<ChunkPos> out = new ArrayList<>();
        if ("D".equals(task)) {
            out.add(SITE_0); out.add(HUB); out.add(SITE_1);
            out.add(RELAY_SITE_0); out.add(RELAY_DECIDER); out.add(RELAY_SITE_1);
        } else if ("E".equals(task)) {
            int maxX = 2 * distance + 1;
            for (int x = -1; x <= maxX; x++) out.add(new ChunkPos(x, 0));
        } else {
            throw new IllegalArgumentException(task);
        }
        return out;
    }

    private ChunkPos sourceChunk() {
        if ("D".equals(task)) return hiddenBit == 0 ? SITE_0 : SITE_1;
        return HUB;
    }

    private ChunkPos receivingChunk() {
        if ("D".equals(task)) return phase == 1 ? RELAY_DECIDER : RELAY_DECIDER;
        return new ChunkPos(distance, 0);
    }

    private ChunkPos eShamChunk() {
        return new ChunkPos(2 * distance, 0);
    }

    private ChunkPos oppositeSite(ChunkPos pos) {
        if (pos.equals(SITE_0)) return SITE_1;
        if (pos.equals(SITE_1)) return SITE_0;
        if (pos.equals(RELAY_SITE_0)) return RELAY_SITE_1;
        if (pos.equals(RELAY_SITE_1)) return RELAY_SITE_0;
        return pos;
    }

    private boolean sourceWrong() { return "D_SOURCE_WRONG".equals(condition) || "D_BOTH_WRONG".equals(condition); }
    private boolean relayWrong() { return "D_RELAY_WRONG".equals(condition) || "D_BOTH_WRONG".equals(condition); }
    private boolean relayCleared() { return "C_RELAY_CLEARED".equals(condition); }
    private boolean relayDelayed() { return "C_RELAY_DELAYED".equals(condition); }
    private boolean relayIrrelevant() { return "C_RELAY_IRRELEVANT".equals(condition); }
    private boolean taskEEventDelayed() { return "E_DELAYED".equals(condition); }
    private boolean taskEAbsent() { return "E_ABSENT".equals(condition); }

    private Map<String, Object> contributeMulti(Map<ChunkPos, Integer> counts, long atTick, String role,
                                                 double atTickValue) {
        boolean enabled = CorrectiveContracts.usesContribution(condition);
        Map<String, Object> report = harness.applyContributionMulti(counts, enabled, atTick);
        report.put("task", task);
        report.put("phase", phase);
        report.put("role", role);
        report.put("tick_before_integration", atTick);
        report.put("published_epoch_before", harness.publishedEpochId());
        List<Map<String, Object>> preStates = new ArrayList<>();
        for (ChunkPos pos : counts.keySet()) {
            preStates.add(harness.publishedSample(pos));
        }
        report.put("pre_published_target_states", preStates);
        if ("A0_SOURCE".equals(role) || "E_SOURCE".equals(role) || "E_SHAM".equals(role)
                || "E_DELAYED_SOURCE".equals(role)) {
            sourceContributionCalls++;
            sourceTotalImpulse += ((Number) report.get("total_impulse")).doubleValue();
            for (ChunkPos pos : counts.keySet()) if (!sourceTargetsUsed.contains(pos)) sourceTargetsUsed.add(pos);
        } else if (role.startsWith("A1_RELAY")) {
            relayContributionCalls++;
            relayTotalImpulse += ((Number) report.get("total_impulse")).doubleValue();
            for (ChunkPos pos : counts.keySet()) if (!relayTargetsUsed.contains(pos)) relayTargetsUsed.add(pos);
        }
        contributionTelemetry.add(report);
        return report;
    }

    private Map<String, Object> contributeOne(ChunkPos pos, int count, long atTick, String role) {
        Map<ChunkPos, Integer> m = new LinkedHashMap<>();
        m.put(pos, count);
        return contributeMulti(m, atTick, role, atTick);
    }

    private void annotatePostIntegration(Map<String, Object> report, List<ChunkPos> targets) {
        List<Map<String, Object>> post = new ArrayList<>();
        for (ChunkPos pos : targets) post.add(harness.publishedSample(pos));
        report.put("post_integration_published_target_states", post);
        report.put("published_epoch_after", harness.publishedEpochId());
    }

    private void advance(int steps) {
        for (int i = 0; i < steps; i++) {
            harness.integrateStep(candidates, harness.tick() + 5L);
        }
    }

    private void producerPulse(ChunkPos intendedTarget, String role) {
        ChunkPos target = sourceWrong() ? oppositeSite(intendedTarget) : intendedTarget;
        Map<String, Object> report = contributeOne(target, CONTRIB_COUNT, harness.tick() + 5L, role);
        advance(1);
        annotatePostIntegration(report, List.of(target));
    }

    private void executeRelayContribution(int a1Action) {
        if (a1Action == 0) {
            advance(4);
            return;
        }
        if (relayIrrelevant()) {
            Map<ChunkPos, Integer> split = new LinkedHashMap<>();
            split.put(RELAY_SITE_0, 2);
            split.put(RELAY_SITE_1, 2);
            for (int i = 0; i < 4; i++) {
                Map<String, Object> report = contributeMulti(split, harness.tick() + 5L,
                    "A1_RELAY_IRRELEVANT", 0.0);
                advance(1);
                annotatePostIntegration(report, new ArrayList<>(split.keySet()));
            }
            return;
        }
        ChunkPos intended = a1Action == 1 ? RELAY_SITE_0 : RELAY_SITE_1;
        ChunkPos actual = relayWrong() ? oppositeSite(intended) : intended;
        String role = relayWrong() ? "A1_RELAY_WRONG" : "A1_RELAY_CORRECT";
        for (int i = 0; i < 4; i++) {
            Map<String, Object> report = contributeOne(actual, CONTRIB_COUNT, harness.tick() + 5L, role);
            advance(1);
            annotatePostIntegration(report, List.of(actual));
        }
    }

    private void resetTimeline() {
        if ("D".equals(task)) {
            ChunkPos target = sourceChunk();
            for (int i = 0; i < PRODUCER_SUBSTEPS; i++) producerPulse(target, "A0_SOURCE");
            advance(2);
            phase = 0;
        } else if ("E".equals(task)) {
            boolean present = hiddenBit == 1;
            for (int i = 0; i < PRODUCER_SUBSTEPS; i++) {
                if (present && !taskEEventDelayed() && !taskEAbsent()) {
                    ChunkPos target = "E_WRONG_MATCHED".equals(condition) ? eShamChunk() : HUB;
                    String role = "E_WRONG_MATCHED".equals(condition) ? "E_SHAM" : "E_SOURCE";
                    Map<String, Object> report = contributeOne(target, CONTRIB_COUNT, harness.tick() + 5L, role);
                    advance(1);
                    annotatePostIntegration(report, List.of(target));
                } else {
                    advance(1);
                }
            }
            phase = 0;
        }
        initialObservation = currentObservation(activeAgent());
        if ("D".equals(task)) a1Observation = initialObservation.clone();
        decisionTimeReceiverSubstrate = rawReceiverSubstrate();
    }

    private double[] ordinaryFeatures(String agent, int currentPhase) {
        double[] o = new double[CorrectiveContracts.ORDINARY_DIM];
        o[0] = 1.0;
        o[1] = "D".equals(task) ? currentPhase / 1.0 : 0.0;
        if ("E".equals(task)) o[2] = distance / 3.0;
        o[3] = ((seed & 0xFFFFL) / 65535.0);
        return o;
    }

    private double[] rawReceiverSubstrate() {
        ChunkPos rc = "D".equals(task) ? RELAY_DECIDER : new ChunkPos(distance, 0);
        return harness.sampleCompactSubstrate(rc.x, rc.z);
    }

    private double[] substrateForObservation() {
        if ("D".equals(task)) {
            if (relayCleared() && phase == 1) return new double[CorrectiveContracts.SUBSTRATE_DIM];
            ChunkPos rc = phase == 1 ? RELAY_DECIDER : HUB;
            return harness.sampleCompactSubstrate(rc.x, rc.z);
        }
        if ("E_CLEARED".equals(condition)) return new double[CorrectiveContracts.SUBSTRATE_DIM];
        if ("E_IRRELEVANT".equals(condition)) return IRRELEVANT_VECTOR.clone();
        ChunkPos rc = new ChunkPos(distance, 0);
        return harness.sampleCompactSubstrate(rc.x, rc.z);
    }

    private double[] currentObservation(String activeAgent) {
        double[] ordinary = ordinaryFeatures(activeAgent, phase);
        double[] substrate = substrateForObservation();
        double[] full = new double[CorrectiveContracts.FULL_DIM];
        System.arraycopy(ordinary, 0, full, 0, CorrectiveContracts.ORDINARY_DIM);
        System.arraycopy(substrate, 0, full, CorrectiveContracts.ORDINARY_DIM,
            CorrectiveContracts.SUBSTRATE_DIM);
        return full;
    }

    private String activeAgent() { return CorrectiveContracts.activeAgent(task, phase); }
    private String[] actionNames() { return CorrectiveContracts.actionNames(task, phase); }

    public Map<String, Object> resetResult() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ok", true);
        m.put("active_agent", activeAgent());
        m.put("obs", currentObservation(activeAgent()));
        m.put("obs_schema_id", CorrectiveContracts.OBS_SCHEMA_ID);
        m.put("action_schema_id", CorrectiveContracts.ACTION_SCHEMA_ID);
        m.put("action_names", Arrays.asList(actionNames()));
        m.put("condition", condition);
        m.put("task", task);
        m.put("phase", phase);
        m.put("done", false);
        lastInfo = stateInfo();
        m.put("info", lastInfo);
        return m;
    }

    public Map<String, Object> step(int requestedAction) {
        if (done) throw new IllegalStateException("episode already done");
        String agent = activeAgent();
        String[] names = actionNames();
        boolean valid = requestedAction >= 0 && requestedAction < names.length;
        int action = valid ? requestedAction : 0;
        String blockedReason = valid ? "NONE" : "ACTION_OUT_OF_RANGE";
        double reward = 0.0;
        boolean success = false;
        Map<String, Object> rewardComponents = new LinkedHashMap<>();

        if ("D".equals(task) && phase == 0) {
            int guess = action == 0 ? -1 : action - 1;
            success = guess == hiddenBit;
            reward = !valid ? -1.0 : action == 0 ? -0.2 : success ? 1.0 : -1.0;
            rewardComponents.put("relay_correct", success ? 1.0 : 0.0);
            rewardComponents.put("valid_action", valid ? 1.0 : 0.0);
            lastA1Reward = reward;
            a1Success = success;
            a1EffectiveAction = action;
            if (!relayDelayed()) {
                executeRelayContribution(action);
            } else if (action == 0) {
                advance(4);
            }
            advance(2);
            phase = 1;
            decisionsTaken++;
            a2Observation = currentObservation(activeAgent());
            a2RawReceiverSubstrate = rawReceiverSubstrate();
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("ok", true);
            out.put("active_agent", activeAgent());
            out.put("obs", a2Observation);
            out.put("obs_schema_id", CorrectiveContracts.OBS_SCHEMA_ID);
            out.put("action_schema_id", CorrectiveContracts.ACTION_SCHEMA_ID);
            out.put("action_names", Arrays.asList(actionNames()));
            out.put("condition", condition);
            out.put("task", task);
            out.put("phase", phase);
            out.put("done", false);
            Map<String, Object> info = stateInfo();
            info.put("agent", agent);
            info.put("action_requested", requestedAction);
            info.put("action_effective", action);
            info.put("action_valid", valid);
            info.put("blocked_reason", blockedReason);
            info.put("action_name", names[action]);
            info.put("reward", reward);
            info.put("success", success);
            info.put("reward_components", rewardComponents);
            out.put("info", info);
            out.put("rewards", Map.of(agent, reward));
            out.put("reward", reward);
            lastInfo = info;
            return out;
        }

        if ("D".equals(task)) {
            int guess = action == 0 ? -1 : action - 1;
            success = guess == hiddenBit;
            reward = !valid ? -1.0 : action == 0 ? -0.2 : success ? 1.0 : -1.0;
            rewardComponents.put("decider_correct", success ? 1.0 : 0.0);
            a2EffectiveAction = action;
        } else if ("E".equals(task)) {
            boolean eventPresent = hiddenBit == 1;
            int guess = action == 0 ? -1 : action == 1 ? 1 : 0;
            success = guess >= 0 && ((guess == 1) == eventPresent);
            reward = !valid ? -1.0 : action == 0 ? -0.2 : success ? 1.0 : -1.0;
        }

        decisionsTaken++;
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("ok", true);
        out.put("active_agent", agent);
        out.put("obs_schema_id", CorrectiveContracts.OBS_SCHEMA_ID);
        out.put("action_schema_id", CorrectiveContracts.ACTION_SCHEMA_ID);
        out.put("action_names", Arrays.asList(names));
        out.put("condition", condition);
        out.put("task", task);
        out.put("phase", phase);

        if (relayDelayed() && a1EffectiveAction > 0) {
            ChunkPos intended = a1EffectiveAction == 1 ? RELAY_SITE_0 : RELAY_SITE_1;
            // Delayed relay never changes location; C_RELAY_DELAYED is source-correct/relay-correct.
            for (int i = 0; i < 4; i++) {
                Map<String, Object> report = contributeOne(intended, CONTRIB_COUNT,
                    harness.tick() + 5L, "A1_RELAY_DELAYED");
                advance(1);
                annotatePostIntegration(report, List.of(intended));
            }
        }
        if (taskEEventDelayed() && hiddenBit == 1) {
            for (int i = 0; i < 4; i++) {
                Map<String, Object> report = contributeOne(HUB, CONTRIB_COUNT,
                    harness.tick() + 5L, "E_DELAYED_SOURCE");
                advance(1);
                annotatePostIntegration(report, List.of(HUB));
            }
        }

        done = true;
        Map<String, Object> info = stateInfo();
        info.put("agent", agent);
        info.put("action_requested", requestedAction);
        info.put("action_effective", action);
        info.put("action_valid", valid);
        info.put("blocked_reason", blockedReason);
        info.put("action_name", names[action]);
        info.put("reward", reward);
        info.put("success", success);
        info.put("reward_components", rewardComponents);
        double collective = reward;
        if ("D".equals(task)) {
            collective = lastA1Reward + reward + (a1Success && success ? 0.5 : 0.0);
            info.put("collective_reward", collective);
            info.put("joint_success", a1Success && success);
            out.put("rewards", Map.of("A1", lastA1Reward, "A2", reward));
        } else {
            out.put("rewards", Map.of(agent, reward));
        }
        out.put("reward", reward);
        out.put("collective_reward", collective);
        out.put("done", true);
        out.put("obs", currentObservation(agent));
        out.put("info", info);
        lastInfo = info;
        return out;
    }

    private List<Double> asList(double[] values) {
        List<Double> out = new ArrayList<>();
        if (values != null) for (double v : values) out.add(v);
        return out;
    }

    private List<List<Integer>> chunkList(List<ChunkPos> pos) {
        List<List<Integer>> out = new ArrayList<>();
        for (ChunkPos p : pos) out.add(List.of(p.x, p.z));
        return out;
    }

    private Map<String, Object> stateInfo() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("implementation_version", CorrectiveContracts.IMPLEMENTATION_VERSION);
        m.put("telemetry_schema_id", CorrectiveContracts.TELEMETRY_SCHEMA_ID);
        m.put("task", task);
        m.put("condition", condition);
        m.put("seed", seed);
        m.put("phase", phase);
        m.put("decisions_taken", decisionsTaken);
        m.put("done", done);
        m.put("tick", harness.tick());
        m.put("hidden_bit", hiddenBit);
        m.put("receiver_site", receiverSite);
        m.put("distance", distance);
        m.put("retention_delta", null);
        m.put("event_present", "E".equals(task) ? hiddenBit == 1 : null);
        m.put("published_epoch_id", harness.publishedEpochId());
        m.put("published_tick", harness.publishedTick());
        m.put("contribution_calls", harness.contributionCalls());
        m.put("contribution_reported_chunks", harness.contributionReportedChunks());
        m.put("contribution_total_impulse", harness.contributionTotalImpulse());
        m.put("source_contribution_calls", sourceContributionCalls);
        m.put("source_total_impulse", sourceTotalImpulse);
        m.put("relay_contribution_calls", relayContributionCalls);
        m.put("relay_total_impulse", relayTotalImpulse);
        m.put("source_targets_used", chunkList(sourceTargetsUsed));
        m.put("relay_targets_used", chunkList(relayTargetsUsed));
        m.put("a0_source_chunk", "D".equals(task) ? List.of(sourceChunk().x, sourceChunk().z) : null);
        m.put("planned_source_chunk", List.of(sourceChunk().x, sourceChunk().z));
        m.put("sham_chunk", "E".equals(task) ? List.of(eShamChunk().x, eShamChunk().z) : null);
        m.put("receiver_chunk", "D".equals(task)
            ? List.of(RELAY_DECIDER.x, RELAY_DECIDER.z)
            : List.of(distance, 0));
        if ("E".equals(task)) {
            m.put("receiver_published_substrate", toList(rawReceiverSubstrate()));
            m.put("decision_time_receiver_substrate",
                toList(decisionTimeReceiverSubstrate == null ? rawReceiverSubstrate() : decisionTimeReceiverSubstrate));
            m.put("source_plan", ("E_WRONG_MATCHED".equals(condition) ? "MIRRORED_SHAM" : "CORRECT_SOURCE"));
        }
        if ("D".equals(task)) {
            m.put("a1_observation", asList(a1Observation));
            m.put("a2_observation", asList(a2Observation));
            m.put("a2_receiver_published_substrate",
                toList(a2RawReceiverSubstrate == null ? rawReceiverSubstrate() : a2RawReceiverSubstrate));
            m.put("a1_effective_action", a1EffectiveAction);
            m.put("a2_effective_action", a2EffectiveAction);
        }
        m.put("contributions", new ArrayList<>(contributionTelemetry));
        if (verboseTelemetry) {
            m.put("substrate_probe", harness.probeChunks(candidates));
        }
        return m;
    }

    private List<Double> toList(double[] values) {
        List<Double> out = new ArrayList<>();
        for (double v : values) out.add(v);
        return out;
    }
}
