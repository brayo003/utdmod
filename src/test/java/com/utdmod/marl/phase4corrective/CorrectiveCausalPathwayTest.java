package com.utdmod.marl.phase4corrective;

import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Corrective Phase 4 Java tests: isolated Task D controls and spatially matched Task E
 * geometry/controls through the authoritative production Java substrate path.
 */
class CorrectiveCausalPathwayTest {

    @SuppressWarnings("unchecked")
    private static Map<String, Object> info(Map<String, Object> res) {
        return (Map<String, Object>) res.get("info");
    }

    private static double[] obs(Map<String, Object> res) {
        double[] raw = (double[]) res.get("obs");
        return raw;
    }

    private static double[] substrate(Map<String, Object> res) {
        double[] o = obs(res);
        double[] out = new double[CorrectiveContracts.SUBSTRATE_DIM];
        System.arraycopy(o, CorrectiveContracts.ORDINARY_DIM, out, 0, out.length);
        return out;
    }

    private static double[] rawSub(Map<String, Object> info, String key) {
        @SuppressWarnings("unchecked")
        List<Number> l = (List<Number>) info.get(key);
        double[] out = new double[l.size()];
        for (int i = 0; i < out.length; i++) out[i] = l.get(i).doubleValue();
        return out;
    }

    private static long eventSeed(boolean present) throws Exception {
        for (long s = 1800000L; s < 1800500L; s++) {
            CorrectiveTaskEnvironment env = new CorrectiveTaskEnvironment("E", "B_SHARED", s, Map.of("distance", 0));
            Map<String, Object> r = env.resetResult();
            int hb = ((Number) info(r).get("hidden_bit")).intValue();
            if ((hb == 1) == present) return s;
        }
        throw new AssertionError("no seed");
    }

    private static CorrectiveTaskEnvironment findDSeed(int wantedHidden, String condition) throws Exception {
        for (long s = 1801000L; s < 1801400L; s++) {
            CorrectiveTaskEnvironment env = new CorrectiveTaskEnvironment("D", condition, s, null);
            Map<String, Object> r = env.resetResult();
            if (((Number) info(r).get("hidden_bit")).intValue() == wantedHidden) return env;
        }
        throw new AssertionError("no D seed");
    }

    @Test
    void taskDSourceAndRelayManipulationsAreIndependentAndIsolated() throws Exception {
        long seed = -1L;
        for (long s = 1801000L; s < 1801400L; s++) {
            Map<String, Object> r = new CorrectiveTaskEnvironment("D", "B_SHARED", s, null).resetResult();
            if (((Number) info(r).get("hidden_bit")).intValue() == 1) { seed = s; break; }
        }
        assertTrue(seed > 0);
        int action = 1; // RELAY_0

        CorrectiveTaskEnvironment shared = new CorrectiveTaskEnvironment("D", "B_SHARED", seed, null);
        Map<String, Object> rShared = shared.resetResult();
        Map<String, Object> sShared = shared.step(action);
        Map<String, Object> iShared0 = info(rShared);
        Map<String, Object> iShared1 = info(sShared);

        CorrectiveTaskEnvironment srcWrong = new CorrectiveTaskEnvironment("D", "D_SOURCE_WRONG", seed, null);
        Map<String, Object> rSrc = srcWrong.resetResult();
        Map<String, Object> sSrc = srcWrong.step(action);
        CorrectiveTaskEnvironment relWrong = new CorrectiveTaskEnvironment("D", "D_RELAY_WRONG", seed, null);
        Map<String, Object> rRel = relWrong.resetResult();
        Map<String, Object> sRel = relWrong.step(action);
        CorrectiveTaskEnvironment bothWrong = new CorrectiveTaskEnvironment("D", "D_BOTH_WRONG", seed, null);
        Map<String, Object> rBoth = bothWrong.resetResult();
        Map<String, Object> sBoth = bothWrong.step(action);

        // A0 source location changes only for SOURCE_WRONG/BOTH_WRONG.
        assertEquals(List.of(List.of(1, 0)), iShared0.get("source_targets_used"));
        assertEquals(List.of(List.of(-1, 0)), info(rSrc).get("source_targets_used"));
        assertEquals(List.of(List.of(1, 0)), info(rRel).get("source_targets_used"));
        assertEquals(List.of(List.of(-1, 0)), info(rBoth).get("source_targets_used"));

        // A1 relay location changes only for RELAY_WRONG/BOTH_WRONG.
        assertEquals(List.of(List.of(10, 0)), iShared1.get("relay_targets_used"));
        assertEquals(List.of(List.of(10, 0)), info(sSrc).get("relay_targets_used"));
        assertEquals(List.of(List.of(12, 0)), info(sRel).get("relay_targets_used"));
        assertEquals(List.of(List.of(12, 0)), info(sBoth).get("relay_targets_used"));

        // Magnitudes, call counts and integration ticks matched.
        assertEquals(iShared0.get("source_total_impulse"), info(rRel).get("source_total_impulse"));
        assertEquals(info(rSrc).get("source_total_impulse"), info(rBoth).get("source_total_impulse"));
        assertEquals(iShared1.get("relay_total_impulse"), info(sSrc).get("relay_total_impulse"));
        assertEquals(info(sRel).get("relay_total_impulse"), info(sBoth).get("relay_total_impulse"));
        assertEquals(iShared1.get("relay_total_impulse"), info(sRel).get("relay_total_impulse"));
        assertEquals(iShared1.get("tick"), info(sRel).get("tick"));
        assertEquals(iShared1.get("relay_contribution_calls"), info(sRel).get("relay_contribution_calls"));

        // A1 observation before relay is identical for B_SHARED vs D_RELAY_WRONG (only relay differs),
        // and changes for D_SOURCE_WRONG (source location changed; A1 sees HUB W/E signal).
        assertArrayEquals(obs(rShared), obs(rRel), 0.0);
        assertFalse(java.util.Arrays.equals(obs(rShared), obs(rSrc)));
        // A2 receiver observation differs for correct vs wrong relay location through production publication.
        double[] subShared = substrate(sShared);
        double[] subRel = substrate(sRel);
        assertArrayEquals(subShared, substrate(sSrc), 0.0);
        assertArrayEquals(subRel, substrate(sBoth), 0.0);
        assertEquals(subShared[2], subRel[4], 1e-12);
        assertEquals(subShared[4], subRel[2], 1e-12);
        assertNotEquals(subShared[2], subShared[4]);
        assertTrue(subShared[2] > 0.0 && subShared[4] >= 0.0);
        // A2 action space and rewards unchanged.
        assertEquals("A2", sShared.get("active_agent"));
        assertEquals(java.util.Arrays.asList("NOOP", "CHOOSE_0", "CHOOSE_1"),
            sShared.get("action_names"));
    }

    @Test
    void taskDIsolatedControlsHaveCorrectIsolationSemantics() throws Exception {
        long seed = 1801201L;
        for (long s = 1801000L; s < 1801400L; s++) {
            Map<String, Object> r = new CorrectiveTaskEnvironment("D", "B_SHARED", s, null).resetResult();
            if (((Number) info(r).get("hidden_bit")).intValue() == 1) { seed = s; break; }
        }
        int action = 1;
        Map<String, Object> ablR = new CorrectiveTaskEnvironment("D", "C_ABLATION", seed, null).resetResult();
        CorrectiveTaskEnvironment ablE = new CorrectiveTaskEnvironment("D", "C_ABLATION", seed, null);
        ablE.resetResult();
        Map<String, Object> ablS = ablE.step(action);
        assertEquals(0.0, ((Number) info(ablS).get("source_total_impulse")).doubleValue());
        assertEquals(0.0, ((Number) info(ablS).get("relay_total_impulse")).doubleValue());
        assertTrue(((Number) info(ablS).get("contribution_calls")).intValue() > 0);
        for (double v : substrate(ablS)) assertEquals(0.0, v);

        CorrectiveTaskEnvironment clrE = new CorrectiveTaskEnvironment("D", "C_RELAY_CLEARED", seed, null);
        clrE.resetResult();
        Map<String, Object> clrS = clrE.step(action);
        for (double v : substrate(clrS)) assertEquals(0.0, v);
        assertTrue(((Number) info(clrS).get("relay_total_impulse")).doubleValue() > 0.0);
        double[] rawClr = rawSub(info(clrS), "a2_receiver_published_substrate");
        assertTrue(rawClr[2] > 0.0 || rawClr[4] > 0.0);

        CorrectiveTaskEnvironment delE = new CorrectiveTaskEnvironment("D", "C_RELAY_DELAYED", seed, null);
        Map<String, Object> delR = delE.resetResult();
        Map<String, Object> delS1 = delE.step(action);
        assertTrue(((Number) info(delR).get("source_total_impulse")).doubleValue() > 0.0);
        assertEquals(0.0, ((Number) info(delS1).get("relay_total_impulse")).doubleValue());
        double[] delSub = substrate(delS1);
        for (int i = 0; i < 6; i++) assertEquals(0.0, delSub[i]);
        Map<String, Object> delS2 = delE.step(1);
        assertTrue(((Number) info(delS2).get("relay_total_impulse")).doubleValue() > 0.0);
        assertEquals(List.of(List.of(10, 0)), info(delS2).get("relay_targets_used"));
        assertEquals(true, delS2.get("done"));

        CorrectiveTaskEnvironment irrE = new CorrectiveTaskEnvironment("D", "C_RELAY_IRRELEVANT", seed, null);
        irrE.resetResult();
        Map<String, Object> irrS = irrE.step(action);
        double[] irrSub = substrate(irrS);
        assertEquals(irrSub[2], irrSub[4], 1e-12);
        assertTrue(irrSub[2] > 0.0);
        assertEquals(List.of(List.of(10, 0), List.of(12, 0)), info(irrS).get("relay_targets_used"));
    }

    @Test
    void taskEMirroredGeometryIsSpatiallyMatchedUnderJavaBehaviour() throws Exception {
        long seed = eventSeed(true);
        for (int d = 1; d <= 3; d++) {
            CorrectiveTaskEnvironment shared = new CorrectiveTaskEnvironment("E", "B_SHARED", seed,
                Map.of("distance", d));
            Map<String, Object> rs = shared.resetResult();
            CorrectiveTaskEnvironment wrong = new CorrectiveTaskEnvironment("E", "E_WRONG_MATCHED", seed,
                Map.of("distance", d));
            Map<String, Object> rw = wrong.resetResult();
            Map<String, Object> is = info(rs);
            Map<String, Object> iw = info(rw);
            assertEquals(List.of(List.of(0, 0)), is.get("source_targets_used"));
            assertEquals(List.of(List.of(2 * d, 0)), iw.get("source_targets_used"));
            assertEquals(is.get("receiver_chunk"), iw.get("receiver_chunk"));
            assertEquals(List.of(d, 0), is.get("receiver_chunk"));
            assertEquals(is.get("source_total_impulse"), iw.get("source_total_impulse"));
            assertEquals(is.get("source_contribution_calls"), iw.get("source_contribution_calls"));
            assertEquals(is.get("tick"), iw.get("tick"));
            assertEquals(is.get("published_epoch_id"), iw.get("published_epoch_id"));
            double[] ss = rawSub(is, "decision_time_receiver_substrate");
            double[] sw = rawSub(iw, "decision_time_receiver_substrate");
            assertEquals(ss[0], sw[0], 1e-9, "SELF activation mirror equal");
            assertEquals(ss[1], sw[1], 1e-9, "SELF memory mirror equal");
            assertEquals(ss[2], sw[4], 1e-7, "W correct == E sham");
            assertEquals(ss[4], sw[2], 1e-7, "E correct == W sham");
            assertTrue(ss[0] > 0.0);
        }
        // d0 is explicitly co-located/degenerate: both map to (0,0).
        CorrectiveTaskEnvironment s0 = new CorrectiveTaskEnvironment("E", "B_SHARED", seed, Map.of("distance", 0));
        CorrectiveTaskEnvironment w0 = new CorrectiveTaskEnvironment("E", "E_WRONG_MATCHED", seed, Map.of("distance", 0));
        Map<String, Object> r0s = s0.resetResult();
        Map<String, Object> r0w = w0.resetResult();
        assertEquals(List.of(List.of(0, 0)), info(r0s).get("source_targets_used"));
        assertEquals(List.of(List.of(0, 0)), info(r0w).get("source_targets_used"));
        assertArrayEquals(obs(r0s), obs(r0w), 0.0);
    }

    @Test
    void taskEControlsClearedDelayedIrrelevantAblationAbsentAndLeakFree() throws Exception {
        long presentSeed = eventSeed(true);
        long absentSeed = eventSeed(false);
        for (int d = 0; d <= 3; d++) {
            Map<String, Object> over = Map.of("distance", d);
            Map<String, Object> shared = new CorrectiveTaskEnvironment("E", "B_SHARED", presentSeed, over).resetResult();
            double rawSelf = rawSub(info(shared), "decision_time_receiver_substrate")[0];
            if (d == 0) assertTrue(rawSelf > 0.0);
            Map<String, Object> cleared = new CorrectiveTaskEnvironment("E", "E_CLEARED", presentSeed, over).resetResult();
            for (double v : substrate(cleared)) assertEquals(0.0, v);
            assertTrue(((Number) info(cleared).get("source_total_impulse")).doubleValue() > 0.0);
            double[] cRaw = rawSub(info(cleared), "decision_time_receiver_substrate");
            assertEquals(rawSelf, cRaw[0], 1e-12);

            Map<String, Object> irr = new CorrectiveTaskEnvironment("E", "E_IRRELEVANT", presentSeed, over).resetResult();
            double[] irrSub = substrate(irr);
            assertEquals(0.02, irrSub[0], 0.0);
            assertEquals(0.004, irrSub[1], 0.0);

            Map<String, Object> abl = new CorrectiveTaskEnvironment("E", "E_ABLATION", presentSeed, over).resetResult();
            assertEquals(0.0, ((Number) info(abl).get("source_total_impulse")).doubleValue());
            assertTrue(((Number) info(abl).get("contribution_calls")).intValue() > 0);
            for (double v : substrate(abl)) assertEquals(0.0, v);

            Map<String, Object> absent = new CorrectiveTaskEnvironment("E", "E_ABSENT", presentSeed, over).resetResult();
            assertEquals(0.0, ((Number) info(absent).get("source_total_impulse")).doubleValue());
            assertEquals(0, ((Number) info(absent).get("contribution_calls")).intValue());

            // E_DELAYED has no timely contribution; receiver obs zero before decision.
            CorrectiveTaskEnvironment del = new CorrectiveTaskEnvironment("E", "E_DELAYED", presentSeed, over);
            Map<String, Object> dr = del.resetResult();
            assertEquals(0.0, ((Number) info(dr).get("source_total_impulse")).doubleValue());
            for (double v : substrate(dr)) assertEquals(0.0, v);
            Map<String, Object> ds = del.step(1);
            assertTrue(((Number) info(ds).get("source_total_impulse")).doubleValue() > 0.0);
            assertTrue(ds.get("done").equals(true));

            // E_ABSENT never contributes even though event true; action label still evaluated normally.
            assertEquals(0.0, ((Number) info(absent).get("contribution_total_impulse")).doubleValue());
        }
        // Absent event in B_SHARED produces no contribution/zero substrate.
        Map<String, Object> absentShared = new CorrectiveTaskEnvironment("E", "B_SHARED", absentSeed,
            Map.of("distance", 1)).resetResult();
        assertEquals(0.0, ((Number) info(absentShared).get("source_total_impulse")).doubleValue());
        for (double v : substrate(absentShared)) assertEquals(0.0, v);
        // Observation shape/finite and no hidden label leakage through extra observation fields.
        assertEquals(CorrectiveContracts.FULL_DIM, obs(absentShared).length);
        for (double v : obs(absentShared)) assertTrue(Double.isFinite(v));
        // Invalid action blocked deterministically.
        CorrectiveTaskEnvironment inv = new CorrectiveTaskEnvironment("E", "B_SHARED", presentSeed,
            Map.of("distance", 1));
        inv.resetResult();
        Map<String, Object> bad = inv.step(99);
        assertEquals(false, info(bad).get("action_valid"));
        assertEquals("ACTION_OUT_OF_RANGE", info(bad).get("blocked_reason"));
        assertEquals(0, info(bad).get("action_effective"));
        assertEquals(-1.0, ((Number) bad.get("reward")).doubleValue());
    }

    @Test
    void deterministicReplayAcrossCorrectiveConditions() throws Exception {
        for (String cond : CorrectiveContracts.TASK_D_CONDITIONS) {
            CorrectiveTaskEnvironment a = new CorrectiveTaskEnvironment("D", cond, 1802222L, null);
            CorrectiveTaskEnvironment b = new CorrectiveTaskEnvironment("D", cond, 1802222L, null);
            Map<String, Object> ra = a.resetResult();
            Map<String, Object> rb = b.resetResult();
            assertArrayEquals(obs(ra), obs(rb), 0.0);
            assertArrayEquals(obs(a.step(1)), obs(b.step(1)), 0.0);
        }
        for (String cond : CorrectiveContracts.TASK_E_CONDITIONS) {
            Map<String, Object> over = Map.of("distance", 2);
            CorrectiveTaskEnvironment a = new CorrectiveTaskEnvironment("E", cond, 1803333L, over);
            CorrectiveTaskEnvironment b = new CorrectiveTaskEnvironment("E", cond, 1803333L, over);
            Map<String, Object> ra = a.resetResult();
            Map<String, Object> rb = b.resetResult();
            assertArrayEquals(obs(ra), obs(rb), 0.0);
            assertArrayEquals(obs(a.step(1)), obs(b.step(1)), 0.0);
        }
    }
}
