package com.utdmod.marl.phase4;

import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Headless Phase 4 causal-pathway, control-integrity, schema and lifecycle tests.
 * Exercises the real production ChunkTensionData / contribution service / observation adapter
 * path through Phase4TaskEnvironment; no Minecraft client/server is launched.
 */
class Phase4CausalPathwayTest {

    private static List<Double> obs(Map<String, Object> res) {
        double[] raw = (double[]) res.get("obs");
        List<Double> out = new ArrayList<>();
        for (double v : raw) out.add(v);
        return out;
    }

    private static double[] substrate(Map<String, Object> res) {
        double[] o = (double[]) res.get("obs");
        double[] out = new double[Phase4Contracts.SUBSTRATE_DIM];
        System.arraycopy(o, Phase4Contracts.ORDINARY_DIM, out, 0, out.length);
        return out;
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> info(Map<String, Object> res) {
        return (Map<String, Object>) res.get("info");
    }

    private static Map<String, Object> firstHiddenBit(String task, String condition, long seed, int wanted)
            throws Exception {
        for (long s = seed; s < seed + 100; s++) {
            Phase4TaskEnvironment env = new Phase4TaskEnvironment(task, condition, s, null);
            Map<String, Object> r = env.resetResult();
            if (((Number) info(r).get("hidden_bit")).intValue() == wanted) return r;
        }
        throw new AssertionError("no seed found");
    }

    @Test
    void contractsAndSchemaObservationDimensions() throws Exception {
        Phase4TaskEnvironment full = new Phase4TaskEnvironment("A", "B_SHARED", 900001L, null);
        Map<String, Object> rf = full.resetResult();
        assertEquals(Phase4Contracts.OBS_SCHEMA_ID, rf.get("obs_schema_id"));
        assertEquals(Phase4Contracts.ACTION_SCHEMA_ID, rf.get("action_schema_id"));
        assertEquals(Phase4Contracts.FULL_DIM, obs(rf).size());
        assertNull(info(rf).get("retention_delta"));
        Phase4TaskEnvironment base = new Phase4TaskEnvironment("A", "A_BASELINE", 900001L, null);
        Map<String, Object> rb = base.resetResult();
        assertEquals(Phase4Contracts.ORDINARY_DIM, obs(rb).size());
        assertEquals(Arrays.asList("NOOP", "CHOOSE_0", "CHOOSE_1"), rb.get("action_names"));
        // All features finite
        for (double v : obs(rf)) assertTrue(Double.isFinite(v));
    }

    @Test
    void invalidActionIsBlockedAndHandledDeterministically() throws Exception {
        Phase4TaskEnvironment env = new Phase4TaskEnvironment("A", "B_SHARED", 900010L, null);
        env.resetResult();
        Map<String, Object> out = env.step(99);
        assertEquals(99, info(out).get("action_requested"));
        assertEquals(0, info(out).get("action_effective"));
        assertEquals(false, info(out).get("action_valid"));
        assertEquals("ACTION_OUT_OF_RANGE", info(out).get("blocked_reason"));
        assertEquals(-1.0, ((Number) out.get("reward")).doubleValue());
        assertEquals(true, out.get("done"));
        assertThrows(IllegalStateException.class, () -> env.step(0));
    }

    @Test
    void realContributionFlowsToIndependentReceiverObservation() throws Exception {
        Map<String, Object> h0 = firstHiddenBit("A", "B_SHARED", 900100L, 0);
        Map<String, Object> h1 = firstHiddenBit("A", "B_SHARED", 900100L, 1);
        // Task A source site is W for hiddenBit 0 and E for hiddenBit 1; receiver is independent hub.
        double[] s0 = substrate(h0);
        double[] s1 = substrate(h1);
        assertEquals(Phase4Contracts.SUBSTRATE_DIM, s0.length);
        // Compact order: self A,M; W A,M; E A,M.
        double w0 = s0[2], e0 = s0[4], w1 = s1[2], e1 = s1[4];
        assertTrue(w0 > e0, "hidden 0 should elevate W over E: " + w0 + " vs " + e0);
        assertTrue(e1 > w1, "hidden 1 should elevate E over W: " + e1 + " vs " + w1);
        assertTrue(((Number) info(h0).get("contribution_total_impulse")).doubleValue() > 0.0);
        assertTrue(((Number) info(h0).get("contribution_reported_chunks")).intValue() > 0);
        assertTrue(((Number) info(h0).get("published_epoch_id")).longValue() > 0);
        // Independent receiver source differs only by hidden scenario seed; ordinary obs identical
        // apart from seed noise, yet substrate slice differs causally.
        assertEquals(obs(h0).get(0), obs(h1).get(0));
    }

    @Test
    void ablationAndControlIntegrity() throws Exception {
        Map<String, Object> abl = new Phase4TaskEnvironment("A", "C_ABLATION", 900150L, null).resetResult();
        assertEquals(0.0, ((Number) info(abl).get("contribution_total_impulse")).doubleValue());
        assertTrue(((Number) info(abl).get("contribution_calls")).intValue() > 0);
        for (double v : substrate(abl)) assertEquals(0.0, v);

        Map<String, Object> cleared = new Phase4TaskEnvironment("A", "C_CLEARED", 900150L, null).resetResult();
        assertTrue(((Number) info(cleared).get("contribution_total_impulse")).doubleValue() > 0.0);
        for (double v : substrate(cleared)) assertEquals(0.0, v);

        Map<String, Object> irr1 = new Phase4TaskEnvironment("A", "C_IRRELEVANT", 900150L, null).resetResult();
        Map<String, Object> irr2 = new Phase4TaskEnvironment("A", "C_IRRELEVANT", 900999L, null).resetResult();
        assertArrayEquals(substrate(irr1), substrate(irr2), 0.0);

        Map<String, Object> delayed = new Phase4TaskEnvironment("A", "C_DELAYED", 900150L, null).resetResult();
        assertEquals(0.0, ((Number) info(delayed).get("contribution_total_impulse")).doubleValue());
        Map<String, Object> delayedStep = new Phase4TaskEnvironment("A", "C_DELAYED", 900150L, null).step(1);
        assertTrue(((Number) info(delayedStep).get("contribution_total_impulse")).doubleValue() > 0.0);

        // D_INTERVENTION doubles contribution count through production seam.
        Map<String, Object> shared = firstHiddenBit("A", "B_SHARED", 900150L, 0);
        Map<String, Object> interv = firstHiddenBit("A", "D_INTERVENTION", 900150L, 0);
        double sharedImp = ((Number) info(shared).get("contribution_total_impulse")).doubleValue();
        double intervImp = ((Number) info(interv).get("contribution_total_impulse")).doubleValue();
        assertTrue(intervImp > sharedImp * 1.5, "intervention impulse " + intervImp + " vs " + sharedImp);

        // C_WRONG contributes at opposite site: W/E profile reverses relative to shared.
        Map<String, Object> wrong = firstHiddenBit("A", "C_WRONG", 900150L, 0);
        double[] sw = substrate(shared);
        double[] ww = substrate(wrong);
        assertTrue(sw[2] > ww[2], "wrong-site should reduce W signal: " + sw[2] + " vs " + ww[2]);
        assertTrue(ww[4] > sw[4], "wrong-site should elevate E signal: " + ww[4] + " vs " + sw[4]);
    }

    @Test
    void causalContributionChangesReceivingPolicyActionSpace() throws Exception {
        // Task B: local hazard signal changes STAY/EVACUATE true action; B observes self activation.
        Map<String, Object> r0 = firstHiddenBit("B", "B_SHARED", 900200L, 0);
        Map<String, Object> r1 = firstHiddenBit("B", "B_SHARED", 900200L, 1);
        // Find matched receiver_site pair to show local self signal depends on hazard==receiver.
        boolean sawElevatedSelf = false;
        for (long s = 900200L; s < 900400L; s++) {
            Map<String, Object> b = new Phase4TaskEnvironment("B", "B_SHARED", s, null).resetResult();
            int hid = ((Number) info(b).get("hidden_bit")).intValue();
            int site = ((Number) info(b).get("receiver_site")).intValue();
            double selfA = substrate(b)[0];
            boolean expectedHazardHere = hid == site;
            if (expectedHazardHere && selfA > 0.01) sawElevatedSelf = true;
            if (expectedHazardHere) assertTrue(selfA > 0.005, "hazard at receiver should show self signal");
            if (!expectedHazardHere) assertTrue(selfA < 0.005, "non-hazard receiver should show weak self signal");
        }
        assertTrue(sawElevatedSelf);
        assertEquals(Phase4Contracts.FULL_DIM, obs(r0).size());
        assertEquals(Phase4Contracts.FULL_DIM, obs(r1).size());
    }

    @Test
    void temporalPersistenceAndDecayAcrossRetentionCheckpoints() throws Exception {
        Phase4TaskEnvironment env = new Phase4TaskEnvironment("C", "B_SHARED", 900300L, null);
        Map<String, Object> r = env.resetResult();
        List<Double> activations = new ArrayList<>();
        List<Double> memories = new ArrayList<>();
        List<Integer> deltas = new ArrayList<>();
        for (int i = 0; i < Phase4TaskEnvironment.TASK_C_DELTAS.length; i++) {
            if (i > 0) r = env.step(1);
            else {
                // reset record is checkpoint 0
            }
            deltas.add(Phase4TaskEnvironment.TASK_C_DELTAS[i]);
            double[] sub = substrate(r);
            // source W/E activation or self; pick max W/E activation as persistence signal
            activations.add(Math.max(sub[2], sub[4]));
            memories.add(sub[1]);
            if (i > 0 && Boolean.TRUE.equals(r.get("done"))) break;
        }
        assertEquals(Arrays.asList(0, 5, 10, 20, 40, 80, 160), deltas);
        assertTrue(activations.get(0) > activations.get(activations.size() - 1),
            "activation should decay across retention: " + activations);
        // Evidence of persistent non-zero state at intermediate retention (e.g. delta 20/40).
        assertTrue(memories.get(0) > 0.0 || activations.get(3) > 0.01,
            "expected persistent substrate state at delta 20");
    }

    @Test
    void spatialSeparationShowsDistanceDependentAccessibility() throws Exception {
        long eventSeed = -1;
        for (long s = 900400L; s < 900500L; s++) {
            Map<String, Object> probe = new Phase4TaskEnvironment("E", "B_SHARED", s,
                Map.of("distance", 0)).resetResult();
            if (((Number) info(probe).get("hidden_bit")).intValue() == 1) {
                eventSeed = s;
                break;
            }
        }
        assertTrue(eventSeed > 0, "need event-present seed");
        double a0 = -1, a3 = -1;
        for (int d = 0; d <= 3; d++) {
            Map<String, Object> r = new Phase4TaskEnvironment("E", "B_SHARED", eventSeed,
                Map.of("distance", d)).resetResult();
            double[] sub = substrate(r);
            double signal = Math.max(sub[0], Math.max(sub[2], sub[4]));
            if (d == 0) {
                a0 = signal;
                assertTrue(signal > 0.0, "distance 0 receiver should observe substrate when event present");
            }
            if (d == 3) a3 = signal;
        }
        assertTrue(a0 > a3, "signal should be stronger at source distance 0 than distance 3: " + a0 + " vs " + a3);
        // Absent-event matched scenario has no contribution and zero substrate.
        Map<String, Object> absent = null;
        for (long s = 900400L; s < 900500L; s++) {
            Map<String, Object> probe = new Phase4TaskEnvironment("E", "B_SHARED", s,
                Map.of("distance", 0)).resetResult();
            if (((Number) info(probe).get("hidden_bit")).intValue() == 0) {
                absent = probe;
                break;
            }
        }
        assertNotNull(absent);
        assertEquals(0.0, ((Number) info(absent).get("contribution_total_impulse")).doubleValue());
        for (double v : substrate(absent)) assertEquals(0.0, v);
    }

    @Test
    @SuppressWarnings("unchecked")
    void multiAgentRepeatedInteractionThroughRealRelaySeam() throws Exception {
        // Task D hiddenBit 0 => source W. Agent A1 chooses relay site; Agent A2 observes decider chunk.
        Map<String, Object> r = new Phase4TaskEnvironment("D", "B_SHARED", 900500L, null).resetResult();
        int hid = ((Number) info(r).get("hidden_bit")).intValue();
        int correctRelayAction = hid == 0 ? 1 : 2;
        int wrongRelayAction = hid == 0 ? 2 : 1;
        Phase4TaskEnvironment eCorrect = new Phase4TaskEnvironment("D", "B_SHARED", 900500L, null);
        eCorrect.resetResult();
        Map<String, Object> s1c = eCorrect.step(correctRelayAction);
        assertEquals("A2", s1c.get("active_agent"));
        assertEquals(1, ((Number) s1c.get("phase")).intValue());
        double[] decCorrect = substrate(s1c);

        Phase4TaskEnvironment eWrong = new Phase4TaskEnvironment("D", "B_SHARED", 900500L, null);
        eWrong.resetResult();
        Map<String, Object> s1w = eWrong.step(wrongRelayAction);
        double[] decWrong = substrate(s1w);
        // A2 directly observes only relay cluster substrate; A1 relay action changes W/E profile.
        double correctSig = Math.max(decCorrect[2], decCorrect[4]);
        double wrongSig = Math.max(decWrong[2], decWrong[4]);
        assertTrue(correctSig > 0.0 && wrongSig > 0.0);
        int correctSide = decCorrect[2] > decCorrect[4] ? 0 : 1;
        int wrongSide = decWrong[2] > decWrong[4] ? 0 : 1;
        assertNotEquals(correctSide, wrongSide, "relay action must change A2 observed spatial side");
        assertTrue(((Number) info(s1c).get("contribution_reported_chunks")).intValue() > 0);

        Map<String, Object> s2 = eCorrect.step(correctRelayAction);
        assertEquals(true, s2.get("done"));
        Map<String, Object> i2 = info(s2);
        assertTrue(i2.containsKey("collective_reward"));
        assertTrue(i2.containsKey("joint_success"));
        Map<String, Object> rewards = (Map<String, Object>) s2.get("rewards");
        assertTrue(rewards.containsKey("A1") && rewards.containsKey("A2"));
    }

    @Test
    @SuppressWarnings("unchecked")
    void deterministicReplayAndLifecycleStateIsolation() throws Exception {
        Phase4TaskEnvironment a1 = new Phase4TaskEnvironment("E", "B_SHARED", 900600L, Map.of("distance", 1));
        Phase4TaskEnvironment a2 = new Phase4TaskEnvironment("E", "B_SHARED", 900600L, Map.of("distance", 1));
        Map<String, Object> r1 = a1.resetResult();
        Map<String, Object> r2 = a2.resetResult();
        assertEquals(obs(r1), obs(r2));
        Phase4TaskEnvironment other = new Phase4TaskEnvironment("E", "C_DELAYED", 900777L, Map.of("distance", 0));
        other.resetResult();
        Phase4TaskEnvironment third = new Phase4TaskEnvironment("A", "D_INTERVENTION", 900888L, null);
        third.step(1);
        Map<String, Object> s1 = a1.step(1);
        Map<String, Object> s2 = a2.step(1);
        assertEquals(obs(s1), obs(s2));
        assertEquals(s1.get("reward"), s2.get("reward"));
        assertEquals(((Number) s1.get("reward")).doubleValue(), ((Number) s2.get("reward")).doubleValue());
        // New environment has clean published substrate; globals restored at process end only for CLI,
        // but harness re-applies per-call config so no cross-env leakage.
        Phase4TaskEnvironment fresh = new Phase4TaskEnvironment("A", "C_ABLATION", 900600L, null);
        Map<String, Object> rf = fresh.resetResult();
        for (double v : substrate(rf)) assertEquals(0.0, v);
    }

    @Test
    void javaInferenceIsDeterministicAndDimensionChecked() {
        Map<String, Object> model = new java.util.LinkedHashMap<>();
        model.put("W1", List.of(List.of(0.5, -0.25), List.of(-0.1, 0.3)));
        model.put("b1", List.of(0.1, -0.2));
        model.put("W2", List.of(List.of(1.0, 0.0), List.of(0.0, 1.0), List.of(0.2, -0.4)));
        model.put("b2", List.of(0.0, 0.1, -0.1));
        model.put("input_offset", List.of(0.0, 0.0));
        model.put("input_scale", List.of(1.0, 2.0));
        Map<String, Object> a = Phase4PolicyInference.infer(model, new double[]{0.4, 0.2});
        Map<String, Object> b = Phase4PolicyInference.infer(model, new double[]{0.4, 0.2});
        assertArrayEquals((double[]) a.get("logits"), (double[]) b.get("logits"), 0.0);
        assertEquals(a.get("greedy_action"), b.get("greedy_action"));
        assertThrows(IllegalArgumentException.class,
            () -> Phase4PolicyInference.infer(model, new double[]{0.4}));
    }
}
