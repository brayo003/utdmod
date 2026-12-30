package com.utdmod.marl.phase4;

import net.minecraft.util.math.ChunkPos;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * One deterministic Phase 4 headless episode/task environment. All substrate state evolves in
 * {@link Phase4SubstrateHarness} using production Java integration/publication; this class only
 * defines synthetic task mechanics, observations, rewards and controls.
 */
public final class Phase4TaskEnvironment {
    public static final int CONTRIB_COUNT = 4;
    public static final int PRODUCER_SUBSTEPS = 5;
    public static final int TASK_C_PREP_SUBSTEPS = 80;
    public static final int[] TASK_C_DELTAS = {0, 5, 10, 20, 40, 80, 160};
    public static final ChunkPos HUB = new ChunkPos(0, 0);
    public static final ChunkPos SITE_0 = new ChunkPos(-1, 0);
    public static final ChunkPos SITE_1 = new ChunkPos(1, 0);
    public static final ChunkPos HAZARD_0 = new ChunkPos(-3, 0);
    public static final ChunkPos HAZARD_1 = new ChunkPos(3, 0);
    public static final ChunkPos RELAY_SITE_0 = new ChunkPos(10, 0);
    public static final ChunkPos RELAY_SITE_1 = new ChunkPos(12, 0);
    public static final ChunkPos RELAY_DECIDER = new ChunkPos(11, 0);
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
    private final int[] deltas;
    private final Phase4SubstrateHarness harness;
    private final List<ChunkPos> candidates;
    private final List<Map<String, Object>> contributionTelemetry = new ArrayList<>();
    private double[] peerObs;
    private int phase;
    private int deltaIndex;
    private int elapsedSincePrep;
    private int decisionsTaken;
    private boolean done;
    private double lastA1Reward;
    private boolean a1Success;
    private Map<String, Object> lastInfo;

    public Phase4TaskEnvironment(String task, String condition, long seed, Map<String, Object> overrides)
            throws Exception {
        if (!Phase4Contracts.TASKS.contains(task)) throw new IllegalArgumentException("unknown task " + task);
        if (!Phase4Contracts.EVALUATION_CONDITIONS.contains(condition)) {
            throw new IllegalArgumentException("unknown condition " + condition);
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
        if (overrides != null && overrides.get("retention_delta") != null) {
            Object raw = overrides.get("retention_delta");
            int delta = raw instanceof Number ? ((Number) raw).intValue() : Integer.parseInt(String.valueOf(raw));
            this.deltas = new int[]{delta};
        } else {
            this.deltas = TASK_C_DELTAS.clone();
        }
        this.harness = new Phase4SubstrateHarness();
        this.candidates = candidatesFor(task, receiverSite, distance);
        resetTimeline();
    }

    private static List<ChunkPos> candidatesFor(String task, int receiverSite, int distance) {
        List<ChunkPos> out = new ArrayList<>();
        switch (task) {
            case "A":
            case "C":
                out.add(HUB); out.add(SITE_0); out.add(SITE_1); break;
            case "B":
                out.add(HAZARD_0); out.add(HAZARD_1); break;
            case "D":
                out.add(SITE_0); out.add(HUB); out.add(SITE_1);
                out.add(RELAY_SITE_0); out.add(RELAY_DECIDER); out.add(RELAY_SITE_1); break;
            case "E":
                for (int x = -1; x <= distance + 1; x++) out.add(new ChunkPos(x, 0));
                break;
            default: throw new IllegalArgumentException(task);
        }
        return out;
    }

    private ChunkPos receiverChunk() {
        switch (task) {
            case "A": case "C": case "D": return task.equals("D") ? RELAY_DECIDER : HUB;
            case "B": return receiverSite == 0 ? HAZARD_0 : HAZARD_1;
            case "E": return new ChunkPos(distance, 0);
            default: throw new IllegalStateException(task);
        }
    }

    private ChunkPos sourceChunk() {
        if (task.equals("A") || task.equals("C")) return hiddenBit == 0 ? SITE_0 : SITE_1;
        if (task.equals("B")) return hiddenBit == 0 ? HAZARD_0 : HAZARD_1;
        if (task.equals("D")) return hiddenBit == 0 ? SITE_0 : SITE_1;
        if (task.equals("E")) return HUB;
        throw new IllegalStateException(task);
    }

    private boolean delayedControl() { return "C_DELAYED".equals(condition); }
    private boolean wrongControl() { return "C_WRONG".equals(condition); }

    private void contribute(ChunkPos pos, long atTick) {
        boolean enabled = Phase4Contracts.usesContribution(condition);
        int requestedCount = "D_INTERVENTION".equals(condition) ? CONTRIB_COUNT * 2 : CONTRIB_COUNT;
        Map<String, Object> report = harness.applyContribution(pos, requestedCount, enabled, atTick);
        report.put("task", task);
        report.put("phase", phase);
        report.put("elapsed_since_prep", elapsedSincePrep);
        contributionTelemetry.add(report);
    }

    private void advance(int steps) {
        for (int i = 0; i < steps; i++) {
            harness.integrateStep(candidates, harness.tick() + 5L);
        }
    }

    private void producerPulse(ChunkPos target) {
        if (!delayedControl()) {
            contribute(wrongControl() ? oppositeSite(target) : target, harness.tick() + 5L);
        }
        advance(1);
    }

    private ChunkPos oppositeSite(ChunkPos pos) {
        if (pos.equals(SITE_0)) return SITE_1;
        if (pos.equals(SITE_1)) return SITE_0;
        if (pos.equals(HAZARD_0)) return HAZARD_1;
        if (pos.equals(HAZARD_1)) return HAZARD_0;
        if (pos.equals(RELAY_SITE_0)) return RELAY_SITE_1;
        if (pos.equals(RELAY_SITE_1)) return RELAY_SITE_0;
        return pos;
    }

    private void resetTimeline() {
        switch (task) {
            case "A":
            case "B": {
                ChunkPos target = sourceChunk();
                for (int i = 0; i < PRODUCER_SUBSTEPS; i++) producerPulse(target);
                phase = 0;
                break;
            }
            case "C": {
                ChunkPos target = sourceChunk();
                for (int i = 0; i < TASK_C_PREP_SUBSTEPS; i++) producerPulse(target);
                int firstDelta = deltas[0];
                if (firstDelta > 0) {
                    advance(firstDelta);
                    elapsedSincePrep = firstDelta;
                }
                deltaIndex = 0;
                phase = 0;
                break;
            }
            case "D": {
                ChunkPos target = sourceChunk();
                for (int i = 0; i < PRODUCER_SUBSTEPS; i++) producerPulse(target);
                advance(2);
                phase = 0;
                break;
            }
            case "E": {
                boolean present = hiddenBit == 1;
                for (int i = 0; i < PRODUCER_SUBSTEPS; i++) {
                    if (present && !delayedControl()) {
                        contribute(wrongControl() ? new ChunkPos(2, 0) : HUB, harness.tick() + 5L);
                    }
                    advance(1);
                }
                phase = 0;
                break;
            }
            default: throw new IllegalStateException(task);
        }
        if ("C_SHUFFLED".equals(condition)) {
            peerObs = computePeerObservation();
        }
    }

    private double[] ordinaryFeatures(String agent, int currentPhase) {
        double[] o = new double[Phase4Contracts.ORDINARY_DIM];
        o[0] = 1.0; // active receiver/decision agent role
        o[1] = task.equals("D") ? currentPhase / 1.0 : 0.0;
        if ("B".equals(task)) {
            o[2] = receiverSite;
        } else if ("C".equals(task)) {
            int delta = deltas[Math.min(deltaIndex, deltas.length - 1)];
            o[2] = delta / 160.0;
        } else if ("E".equals(task)) {
            o[2] = distance / 3.0;
        }
        // Feature 3 is seed-only public noise (independent of hidden state).
        o[3] = ((seed & 0xFFFFL) / 65535.0);
        return o;
    }

    private double[] substrateForObservation() {
        if ("A_BASELINE".equals(condition)) return null;
        if ("C_CLEARED".equals(condition)) return new double[Phase4Contracts.SUBSTRATE_DIM];
        if ("C_IRRELEVANT".equals(condition)) return IRRELEVANT_VECTOR.clone();
        if ("C_SHUFFLED".equals(condition)) {
            if (task.equals("C")) {
                int idx = Math.min(deltaIndex, peerObs.length / Phase4Contracts.SUBSTRATE_DIM - 1);
                return Arrays.copyOfRange(peerObs, idx * Phase4Contracts.SUBSTRATE_DIM,
                    (idx + 1) * Phase4Contracts.SUBSTRATE_DIM);
            }
            return peerObs.clone();
        }
        ChunkPos rc = activeChunkForObservation();
        return harness.sampleCompactSubstrate(rc.x, rc.z);
    }

    private ChunkPos activeChunkForObservation() {
        if (task.equals("D")) return phase == 1 ? RELAY_DECIDER : HUB;
        return receiverChunk();
    }

    private double[] currentObservation(String activeAgent) {
        double[] ordinary = ordinaryFeatures(activeAgent, phase);
        double[] substrate = substrateForObservation();
        if (substrate == null) return ordinary;
        double[] full = new double[Phase4Contracts.FULL_DIM];
        System.arraycopy(ordinary, 0, full, 0, Phase4Contracts.ORDINARY_DIM);
        System.arraycopy(substrate, 0, full, Phase4Contracts.ORDINARY_DIM, Phase4Contracts.SUBSTRATE_DIM);
        return full;
    }

    private double[] computePeerObservation() {
        try {
            int peerHidden = 1 - hiddenBit;
            Phase4SubstrateHarness ph = new Phase4SubstrateHarness();
            List<ChunkPos> pc = candidatesFor(task, receiverSite, distance);
            if (task.equals("A") || task.equals("B")) {
                ChunkPos target = peerTarget(peerHidden);
                for (int i = 0; i < PRODUCER_SUBSTEPS; i++) {
                    ph.applyContribution(target, CONTRIB_COUNT, true, ph.tick() + 5L);
                    ph.integrateStep(pc, ph.tick() + 5L);
                }
                ChunkPos rc = task.equals("A") ? HUB : (receiverSite == 0 ? HAZARD_0 : HAZARD_1);
                return ph.sampleCompactSubstrate(rc.x, rc.z);
            }
            if (task.equals("C")) {
                ChunkPos target = peerTarget(peerHidden);
                for (int i = 0; i < TASK_C_PREP_SUBSTEPS; i++) {
                    ph.applyContribution(target, CONTRIB_COUNT, true, ph.tick() + 5L);
                    ph.integrateStep(pc, ph.tick() + 5L);
                }
                double[] all = new double[deltas.length * Phase4Contracts.SUBSTRATE_DIM];
                int last = 0;
                for (int j = 0; j < deltas.length; j++) {
                    int adv = deltas[j] - last;
                    for (int k = 0; k < adv; k++) ph.integrateStep(pc, ph.tick() + 5L);
                    last = deltas[j];
                    double[] sample = ph.sampleCompactSubstrate(HUB.x, HUB.z);
                    System.arraycopy(sample, 0, all, j * Phase4Contracts.SUBSTRATE_DIM,
                        Phase4Contracts.SUBSTRATE_DIM);
                }
                return all;
            }
            if (task.equals("D")) {
                ChunkPos target = peerHidden == 0 ? SITE_0 : SITE_1;
                for (int i = 0; i < PRODUCER_SUBSTEPS; i++) {
                    ph.applyContribution(target, CONTRIB_COUNT, true, ph.tick() + 5L);
                    ph.integrateStep(pc, ph.tick() + 5L);
                }
                for (int i = 0; i < 2; i++) ph.integrateStep(pc, ph.tick() + 5L);
                ChunkPos relay = peerHidden == 0 ? RELAY_SITE_0 : RELAY_SITE_1;
                for (int i = 0; i < 4; i++) {
                    ph.applyContribution(relay, CONTRIB_COUNT, true, ph.tick() + 5L);
                    ph.integrateStep(pc, ph.tick() + 5L);
                }
                for (int i = 0; i < 2; i++) ph.integrateStep(pc, ph.tick() + 5L);
                return ph.sampleCompactSubstrate(RELAY_DECIDER.x, RELAY_DECIDER.z);
            }
            if (task.equals("E")) {
                int peerEvent = 1 - hiddenBit;
                for (int i = 0; i < PRODUCER_SUBSTEPS; i++) {
                    if (peerEvent == 1) ph.applyContribution(HUB, CONTRIB_COUNT, true, ph.tick() + 5L);
                    ph.integrateStep(pc, ph.tick() + 5L);
                }
                ChunkPos rc = new ChunkPos(distance, 0);
                return ph.sampleCompactSubstrate(rc.x, rc.z);
            }
            throw new IllegalStateException(task);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    private ChunkPos peerTarget(int peerHidden) {
        if (task.equals("A") || task.equals("C") || task.equals("D")) {
            return peerHidden == 0 ? SITE_0 : SITE_1;
        }
        if (task.equals("B")) return peerHidden == 0 ? HAZARD_0 : HAZARD_1;
        return HUB;
    }

    private String activeAgent() { return Phase4Contracts.activeAgent(task, phase); }
    private String[] actionNames() { return Phase4Contracts.actionNames(task, phase); }
    private int actionCount() { return actionNames().length; }

    public Map<String, Object> resetResult() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ok", true);
        m.put("active_agent", activeAgent());
        m.put("obs", currentObservation(activeAgent()));
        m.put("obs_schema_id", Phase4Contracts.OBS_SCHEMA_ID);
        m.put("action_schema_id", Phase4Contracts.ACTION_SCHEMA_ID);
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

        if (task.equals("D") && phase == 0) {
            int guess = action == 0 ? -1 : action - 1;
            success = guess == hiddenBit;
            reward = !valid ? -1.0 : action == 0 ? -0.2 : success ? 1.0 : -1.0;
            rewardComponents.put("relay_correct", success ? 1.0 : 0.0);
            rewardComponents.put("valid_action", valid ? 1.0 : 0.0);
            lastA1Reward = reward;
            a1Success = success;
            // Relay contribution through the real production seam.
            if (!delayedControl() && action != 0) {
                ChunkPos relayPos = action == 1 ? RELAY_SITE_0 : RELAY_SITE_1;
                if (wrongControl()) relayPos = oppositeSite(relayPos);
                for (int i = 0; i < 4; i++) {
                    contribute(relayPos, harness.tick() + 5L);
                    advance(1);
                }
            } else {
                advance(4);
            }
            advance(2);
            phase = 1;
            decisionsTaken++;
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("ok", true);
            out.put("active_agent", activeAgent());
            out.put("obs", currentObservation(activeAgent()));
            out.put("obs_schema_id", Phase4Contracts.OBS_SCHEMA_ID);
            out.put("action_schema_id", Phase4Contracts.ACTION_SCHEMA_ID);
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

        // Final decision for this turn.
        if ("A".equals(task) || "C".equals(task)) {
            int guess = action == 0 ? -1 : action - 1;
            success = guess == hiddenBit;
            reward = !valid ? -1.0 : action == 0 ? -0.2 : success ? 1.0 : -1.0;
        } else if ("B".equals(task)) {
            int trueAction = receiverSite == hiddenBit ? 2 : 1;
            success = action == trueAction;
            reward = !valid ? -1.0 : action == 0 ? -0.2 : success ? 1.0 : -1.0;
        } else if ("D".equals(task)) {
            int guess = action == 0 ? -1 : action - 1;
            success = guess == hiddenBit;
            reward = !valid ? -1.0 : action == 0 ? -0.2 : success ? 1.0 : -1.0;
            rewardComponents.put("decider_correct", success ? 1.0 : 0.0);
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
        out.put("obs_schema_id", Phase4Contracts.OBS_SCHEMA_ID);
        out.put("action_schema_id", Phase4Contracts.ACTION_SCHEMA_ID);
        out.put("action_names", Arrays.asList(names));
        out.put("condition", condition);
        out.put("task", task);
        out.put("phase", phase);

        // Task C has multiple retention checkpoints in one episode.
        boolean hasNextC = "C".equals(task) && deltaIndex + 1 < deltas.length;
        if (hasNextC) {
            int oldDelta = deltas[deltaIndex];
            int newDelta = deltas[deltaIndex + 1];
            for (int i = 0; i < newDelta - oldDelta; i++) harness.integrateStep(candidates, harness.tick() + 5L);
            elapsedSincePrep = newDelta;
            deltaIndex++;
            out.put("done", false);
            out.put("active_agent", activeAgent());
            out.put("obs", currentObservation(activeAgent()));
            out.put("phase", phase);
            Map<String, Object> info = stateInfo(oldDelta);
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

        // Delayed control: execute delayed production contribution after the decision.
        if (delayedControl()) {
            ChunkPos target = task.equals("D") ? sourceChunk()
                : task.equals("E") ? HUB : sourceChunk();
            for (int i = 0; i < 4; i++) {
                contribute(target, harness.tick() + 5L);
                advance(1);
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
        if (task.equals("D")) {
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

    private Map<String, Object> stateInfo() {
        return stateInfo("C".equals(task) ? deltas[Math.min(deltaIndex, deltas.length - 1)] : null);
    }

    private Map<String, Object> stateInfo(Integer decisionDelta) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("implementation_version", Phase4Contracts.IMPLEMENTATION_VERSION);
        m.put("telemetry_schema_id", Phase4Contracts.TELEMETRY_SCHEMA_ID);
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
        m.put("retention_delta", decisionDelta);
        m.put("event_present", task.equals("E") ? hiddenBit == 1 : null);
        m.put("published_epoch_id", harness.publishedEpochId());
        m.put("published_tick", harness.publishedTick());
        m.put("contribution_calls", harness.contributionCalls());
        m.put("contribution_reported_chunks", harness.contributionReportedChunks());
        m.put("contribution_total_impulse", harness.contributionTotalImpulse());
        m.put("contributions", new ArrayList<>(contributionTelemetry));
        if (verboseTelemetry) {
            m.put("substrate_probe", harness.probeChunks(candidates));
        }
        return m;
    }
}
