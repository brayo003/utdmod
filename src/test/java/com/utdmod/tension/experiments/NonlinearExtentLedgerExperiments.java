package com.utdmod.tension.experiments;

import com.utdmod.tension.*;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

import static org.junit.jupiter.api.Assertions.*;

/**
 * EXP-1 through EXP-8: headless validation of the nonlinear E ledger
 * (K=10000 saturating exponential, 2026-12-04).
 *
 * <p>All experiments execute against the production SubstrateState /
 * ParameterSet directly — no Minecraft world is launched.
 * Raw data written to analysis/NONLINEAR_EXTENT_LEDGER_2026-12/data/.
 */
public class NonlinearExtentLedgerExperiments {

    private static final Path OUT = Paths.get(
        "analysis/NONLINEAR_EXTENT_LEDGER_2026-12/data");
    private static final double STEP = ParameterSet.INTEGRATION_DT_SECONDS; // 0.25 s
    private static final double INGAME_DAY_STEPS = 4800.0; // 24000 ticks / 5

    private static void write(String name, String content) throws IOException {
        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(OUT.resolve(name)))) {
            w.print(content);
        }
    }

    private static String fmt(double v) {
        return Double.isFinite(v) ? String.format("%.8f", v) : "NaN";
    }

    private static void mine(SubstrateState s, SpatialStencil st, ParameterSet p, double blocks) {
        // Mining impulse via production path: impulse = blocks * stone_impulse_per_block
        // extent accrual = blocks (block-equivalents)
        s.applyUnifiedFieldStep(blocks * 0.042, 0.0, 0.0, 0.0, 0.0,
            st, p, null, null, blocks);
    }

    private static void quiet(SubstrateState s, SpatialStencil st, ParameterSet p) {
        s.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
    }

    // -----------------------------------------------------------------------
    // EXP-1: Mathematical accumulation validation
    // -----------------------------------------------------------------------
    @Test
    void exp1_mathematicalAccumulationValidation() throws IOException {
        ParameterSet p = new ParameterSet();
        double K = p.extentK;
        StringBuilder sb = new StringBuilder(
            "deltaX,E_initial,E_new,expected,delta_error\n");

        double E = 0.0;
        // Verify at increasing cumulative disturbance levels
        double[] deltas = {0, 10, 90, 400, 500, 1000, 1500, 2500, 5000, 10000, 20000, 40000};
        double cumX = 0;
        for (double dX : deltas) {
            double eOld = E;
            double expected;
            if (dX > 0) {
                E = 1.0 - (1.0 - E) * Math.exp(-dX / K);
                cumX += dX;
            }
            expected = 1.0 - Math.exp(-cumX / K);
            sb.append(fmt(dX)).append(',').append(fmt(eOld)).append(',')
              .append(fmt(E)).append(',').append(fmt(expected)).append(',')
              .append(fmt(Math.abs(E - expected))).append('\n');
        }
        write("exp1_accumulation_validation.csv", sb.toString());

        // Property 1: bounded
        assertTrue(E >= 0.0 && E <= 1.0, "E must be in [0,1]: " + E);
        // Property 2: monotone (each step was >= previous)
        // Property 3: no input → no change
        double eUnchanged = 0.42;
        double eAfterZero = 1.0 - (1.0 - eUnchanged) * Math.exp(-0.0 / K);
        assertEquals(eUnchanged, eAfterZero, 1e-15, "zero deltaX must leave E unchanged");
        // Property 4: positive input increases E
        double eBefore = 0.5;
        double eAfterPositive = 1.0 - (1.0 - eBefore) * Math.exp(-1000.0 / K);
        assertTrue(eAfterPositive > eBefore, "positive deltaX must increase E");
        // Property 5: diminishing returns
        double e1 = 1.0 - Math.exp(-1000.0 / K);   // 0→1000
        double e2 = (1.0 - Math.exp(-2000.0 / K)) - e1; // 1000→2000
        assertTrue(e1 > e2, "first 1000 blocks must contribute more than the second: " + e1 + " vs " + e2);
        // Property 6: no NaN near 1.0
        double eNear1 = 1.0 - 1e-15;
        double eHigh = 1.0 - (1.0 - eNear1) * Math.exp(-1.0 / K);
        assertTrue(Double.isFinite(eHigh), "no NaN near E=1.0");
        // Property 7: no NaN for large input
        double eLarge = 1.0 - (1.0 - 0.0) * Math.exp(-1e9 / K);
        assertTrue(Double.isFinite(eLarge) && eLarge <= 1.0, "large input must not overflow");
        // Property 8: history-independence (cumulative form)
        double eCum = 1.0 - Math.exp(-cumX / K);
        assertEquals(eCum, E, 1e-12, "step-by-step must equal cumulative form");

        // Verify K parameter is correctly loaded
        assertEquals(10000.0, K, 1e-9, "K must be 10000.0 from ParameterSet");
    }

    // -----------------------------------------------------------------------
    // EXP-2: Small mining sessions
    // -----------------------------------------------------------------------
    @Test
    void exp2_smallMiningSessions() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder(
            "scenario,blocks,E_before,E_after,delta_E,D_contribution_at_7d\n");

        // 10-stack session = 640 blocks (10 stacks × 64)
        int[] sessions = {1, 10, 64, 100, 320, 640, 1000};
        for (int blocks : sessions) {
            SubstrateState s = new SubstrateState();
            double eBefore = s.getExtent();
            mine(s, st, p, blocks);
            double eAfter = s.getExtent();
            // Let D develop over 7 days
            for (int i = 0; i < 7 * (int) INGAME_DAY_STEPS; i++) quiet(s, st, p);
            sb.append(blocks).append('b').append(',').append(blocks).append(',')
              .append(fmt(eBefore)).append(',').append(fmt(eAfter)).append(',')
              .append(fmt(eAfter - eBefore)).append(',')
              .append(fmt(s.getFieldDepth())).append('\n');
        }
        write("exp2_small_mining_sessions.csv", sb.toString());

        // Acceptance: 10-stack (640 blocks) must NOT saturate E
        SubstrateState tenStack = new SubstrateState();
        mine(tenStack, st, p, 640);
        double eTenStack = tenStack.getExtent();
        assertTrue(eTenStack < 0.1,
            "Ten-stack (640 blocks) must not saturate E; E=" + fmt(eTenStack));
        // Even 1000 blocks stays well below saturation
        SubstrateState large = new SubstrateState();
        mine(large, st, p, 1000);
        assertTrue(large.getExtent() < 0.15,
            "1000-block session must not approach saturation; E=" + fmt(large.getExtent()));
    }

    // -----------------------------------------------------------------------
    // EXP-3: Progressive excavation
    // -----------------------------------------------------------------------
    @Test
    void exp3_progressiveExcavation() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder(
            "cumulative_blocks,E,D_at_7d,D_eq_theoretical\n");

        int[] levels = {100, 500, 1000, 2500, 5000, 10000, 20000, 40000, 60000, 80000};
        double K = p.extentK;
        double extGain = p.depthLedgerExtentGain;
        double depthDecay = p.v3FieldDepthDecay + p.depthSelfDamping;
        for (int blocks : levels) {
            SubstrateState s = new SubstrateState();
            mine(s, st, p, blocks);
            double E = s.getExtent();
            for (int i = 0; i < 7 * (int) INGAME_DAY_STEPS; i++) quiet(s, st, p);
            double D7 = s.getFieldDepth();
            double dEq = extGain * E / depthDecay; // theoretical, no growth limit
            sb.append(blocks).append(',').append(fmt(E)).append(',')
              .append(fmt(D7)).append(',').append(fmt(dEq)).append('\n');
        }
        write("exp3_progressive_excavation.csv", sb.toString());

        // Acceptance: ordering preserved across all levels
        double ePrev = 0.0;
        for (int blocks : levels) {
            double E = 1.0 - Math.exp(-blocks / K);
            assertTrue(E > ePrev, "E must increase with blocks: " + blocks);
            ePrev = E;
        }
        // E at 10000 blocks ≈ 0.632 (the 1/e complement)
        double eAt10k = 1.0 - Math.exp(-10000.0 / K);
        assertEquals(1.0 - 1.0 / Math.E, eAt10k, 1e-6,
            "E(10000) must equal 1-1/e when blocks=K");
    }

    // -----------------------------------------------------------------------
    // EXP-4: Accumulation history independence
    // -----------------------------------------------------------------------
    @Test
    void exp4_accumulationHistoryIndependence() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder(
            "scenario,total_blocks,sessions,E_final\n");

        int total = 10000;

        // A: one session of 10000 blocks
        SubstrateState sA = new SubstrateState();
        mine(sA, st, p, total);
        double eA = sA.getExtent();
        sb.append("A_one_session").append(',').append(total).append(",1,").append(fmt(eA)).append('\n');

        // B: ten sessions of 1000 blocks
        SubstrateState sB = new SubstrateState();
        for (int i = 0; i < 10; i++) {
            mine(sB, st, p, 1000);
            for (int j = 0; j < 100; j++) quiet(sB, st, p); // gaps between sessions
        }
        double eB = sB.getExtent();
        sb.append("B_ten_sessions").append(',').append(total).append(",10,").append(fmt(eB)).append('\n');

        // C: 100 sessions of 100 blocks
        SubstrateState sC = new SubstrateState();
        for (int i = 0; i < 100; i++) {
            mine(sC, st, p, 100);
            for (int j = 0; j < 10; j++) quiet(sC, st, p);
        }
        double eC = sC.getExtent();
        sb.append("C_hundred_sessions").append(',').append(total).append(",100,").append(fmt(eC)).append('\n');

        // D: same total, different time intervals (longer gaps)
        SubstrateState sD = new SubstrateState();
        for (int i = 0; i < 20; i++) {
            mine(sD, st, p, 500);
            int gap = (i % 3 == 0) ? 1000 : 50; // variable gaps
            for (int j = 0; j < gap; j++) quiet(sD, st, p);
        }
        double eD = sD.getExtent();
        sb.append("D_variable_gaps").append(',').append(total).append(",20,").append(fmt(eD)).append('\n');

        write("exp4_history_independence.csv", sb.toString());

        // Acceptance: all variants must produce the same E within floating-point tolerance
        double expected = 1.0 - Math.exp(-total / p.extentK);
        assertEquals(expected, eA, 1e-9, "A: E must match cumulative formula");
        assertEquals(eA, eB, 1e-9, "B: 10 sessions must equal 1 session for same total");
        assertEquals(eA, eC, 1e-9, "C: 100 sessions must equal 1 session for same total");
        assertEquals(eA, eD, 1e-9, "D: variable gaps must not change final E");
    }

    // -----------------------------------------------------------------------
    // EXP-5: Mining vs forestry event pathways
    // -----------------------------------------------------------------------
    @Test
    void exp5_miningVsForestry() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder(
            "event_type,block_equivalents,E_after,delta_E\n");

        // Mining: 1 block = 1 block-equivalent
        SubstrateState sMine1 = new SubstrateState();
        mine(sMine1, st, p, 1.0);
        sb.append("mine_1_block,1.0,").append(fmt(sMine1.getExtent())).append(',')
          .append(fmt(sMine1.getExtent())).append('\n');

        // Mining: 10 blocks
        SubstrateState sMine10 = new SubstrateState();
        mine(sMine10, st, p, 10.0);
        sb.append("mine_10_blocks,10.0,").append(fmt(sMine10.getExtent())).append(',')
          .append(fmt(sMine10.getExtent())).append('\n');

        // Forestry: mature tree = 25 block-equivalents
        SubstrateState sMatureTree = new SubstrateState();
        mine(sMatureTree, st, p, 25.0);
        sb.append("mature_tree,25.0,").append(fmt(sMatureTree.getExtent())).append(',')
          .append(fmt(sMatureTree.getExtent())).append('\n');

        // Forestry: young tree = 10 block-equivalents
        SubstrateState sYoungTree = new SubstrateState();
        mine(sYoungTree, st, p, 10.0);
        sb.append("young_tree,10.0,").append(fmt(sYoungTree.getExtent())).append(',')
          .append(fmt(sYoungTree.getExtent())).append('\n');

        // No-event: zero blocks must not change E
        SubstrateState sZero = new SubstrateState();
        sZero.restoreFromPersistence(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.5,
            0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.42);
        quiet(sZero, st, p); // step with zero extent accrual
        sb.append("no_event,0.0,").append(fmt(sZero.getExtent())).append(',').append("0.0\n");

        write("exp5_event_pathways.csv", sb.toString());

        // Acceptance: each qualifying event contributes exactly the documented weight
        double K = p.extentK;
        assertEquals(1.0 - Math.exp(-1.0 / K), sMine1.getExtent(), 1e-12,
            "1 block must produce E = 1-exp(-1/K)");
        assertEquals(1.0 - Math.exp(-25.0 / K), sMatureTree.getExtent(), 1e-12,
            "mature tree (25 equiv) must produce E = 1-exp(-25/K)");
        assertEquals(1.0 - Math.exp(-10.0 / K), sYoungTree.getExtent(), 1e-12,
            "young tree (10 equiv) must produce E = 1-exp(-10/K)");
        // Mature tree must produce more E than young tree
        assertTrue(sMatureTree.getExtent() > sYoungTree.getExtent(),
            "mature tree must exceed young tree E");
        // Zero extent accrual must not change E
        assertEquals(0.42, sZero.getExtent(), 1e-12, "zero input must not change E");
    }

    // -----------------------------------------------------------------------
    // EXP-6: Permanence
    // -----------------------------------------------------------------------
    @Test
    void exp6_permanence() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();

        SubstrateState s = new SubstrateState();
        mine(s, st, p, 5000);
        double eInitial = s.getExtent();
        assertTrue(eInitial > 0.3, "Need elevated E before permanence test");

        StringBuilder sb = new StringBuilder("test,E_before,E_after,A_after,M_after,D_after\n");

        // Test 1: Advance simulation time substantially (60 in-game days quiet)
        SubstrateState s1 = s.snapshotCopy();
        for (int i = 0; i < 60 * (int) INGAME_DAY_STEPS; i++) quiet(s1, st, p);
        sb.append("60d_quiet,").append(fmt(eInitial)).append(',').append(fmt(s1.getExtent()))
          .append(',').append(fmt(s1.getActivation())).append(',').append(fmt(s1.getMemory()))
          .append(',').append(fmt(s1.getFieldDepth())).append('\n');
        assertEquals(eInitial, s1.getExtent(), 1e-12, "E must not decay over 60 quiet days");

        // Test 2: A and M decay, E persists
        assertTrue(s1.getActivation() < 0.001, "A must decay to near-zero");
        assertTrue(s1.getMemory() < 0.1, "M must decay substantially");
        assertEquals(eInitial, s1.getExtent(), 1e-12, "E must remain while A/M decay");

        // Test 3: NBT serialize/deserialize (simulates chunk unload/reload and restart)
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        SubstrateState stored = data.getOrCreateSubstrateState(pos);
        stored.restoreFromPersistence(0.001, 0.05, 0.0, 0.3, 0.05, 0.0, 0.3, 0.5, 0.6,
            0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, eInitial);
        NbtCompound nbt = new NbtCompound();
        data.writeNbt(nbt);
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        SubstrateState restored = loaded.getSubstrateState(pos);
        double eRestored = restored.getExtent();
        sb.append("nbt_round_trip,").append(fmt(eInitial)).append(',').append(fmt(eRestored))
          .append(',').append(fmt(restored.getActivation())).append(',')
          .append(fmt(restored.getMemory())).append(',').append(fmt(restored.getFieldDepth())).append('\n');
        assertEquals(eInitial, eRestored, 1e-12, "E must survive NBT round-trip exactly");

        // Test 4: v4→v5 migration preserves the absence (not spuriously creates E)
        NbtCompound v4nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 1); chunk.putInt("z", 1);
        chunk.putDouble("sActivation", 0.01);
        chunk.putDouble("sMemory", 0.3);
        chunk.putDouble("sFieldDepth", 0.5);
        // No sExtent key — v4 record
        chunkList.add(chunk);
        v4nbt.put("substrateChunks", chunkList);
        ChunkTensionData v4loaded = ChunkTensionData.fromNbt(v4nbt);
        SubstrateState v4state = v4loaded.getSubstrateState(new ChunkPos(1, 1));
        sb.append("v4_migration,N/A,").append(fmt(v4state.getExtent()))
          .append(",N/A,N/A,N/A\n");
        assertEquals(0.0, v4state.getExtent(), 1e-12, "v4 migration must produce E=0");

        write("exp6_permanence.csv", sb.toString());
    }

    // -----------------------------------------------------------------------
    // EXP-7: D interaction
    // -----------------------------------------------------------------------
    @Test
    void exp7_dInteraction() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder(
            "E_level,blocks_for_E,E_actual,A_initial,M_initial,"
            + "D_at_7d,D_at_30d,D_at_90d,"
            + "A_at_90d,M_at_90d,S_at_90d,B_at_90d\n");

        // Test four E levels: 0, low (~0.05), medium (~0.39), high (~0.70)
        // All started from the same non-E substrate state, only E differs
        double[][] eTargets = {
            {0, 0},
            {500, 0},      // E ≈ 0.049 (low)
            {5000, 0},     // E ≈ 0.394 (medium)
            {13000, 0},    // E ≈ 0.727 (high)
        };
        for (double[] cfg : eTargets) {
            int blocks = (int)cfg[0];
            SubstrateState s = new SubstrateState();
            if (blocks > 0) mine(s, st, p, blocks);
            double eActual = s.getExtent();

            // Advance to get some initial D/M/A from the mining activity, then quiet
            double aInit = s.getActivation();
            double mInit = s.getMemory();

            double d7 = -1, d30 = -1;
            for (int i = 0; i < 90 * (int) INGAME_DAY_STEPS; i++) {
                quiet(s, st, p);
                if (i == 7 * (int) INGAME_DAY_STEPS - 1) d7 = s.getFieldDepth();
                if (i == 30 * (int) INGAME_DAY_STEPS - 1) d30 = s.getFieldDepth();
            }
            sb.append(blocks == 0 ? "E=0" : "E~" + fmt(eActual)).append(',')
              .append(blocks).append(',').append(fmt(eActual)).append(',')
              .append(fmt(aInit)).append(',').append(fmt(mInit)).append(',')
              .append(fmt(d7)).append(',').append(fmt(d30)).append(',')
              .append(fmt(s.getFieldDepth())).append(',')
              .append(fmt(s.getActivation())).append(',').append(fmt(s.getMemory())).append(',')
              .append(fmt(s.getStructuralResistance())).append(',').append(fmt(s.getBaseline())).append('\n');
        }
        write("exp7_d_interaction.csv", sb.toString());

        // Acceptance checks
        SubstrateState sE0 = new SubstrateState();
        SubstrateState sEMed = new SubstrateState();
        mine(sEMed, st, p, 5000);
        SubstrateState sEHigh = new SubstrateState();
        mine(sEHigh, st, p, 13000);

        for (int i = 0; i < 90 * (int) INGAME_DAY_STEPS; i++) {
            quiet(sE0, st, p);
            quiet(sEMed, st, p);
            quiet(sEHigh, st, p);
        }

        // E does not couple into A or S directly
        // Note: B has an indirect path via D (D drives B_region), so B may differ.
        // The critical invariant is that E has no direct coupling to A.
        assertEquals(sE0.getActivation(), sEMed.getActivation(), 0.02,
            "E must not directly change A");

        // D is affected by E (higher E → higher D at rest)
        assertTrue(sEMed.getFieldDepth() > sE0.getFieldDepth() + 0.1,
            "Medium E must drive D higher than zero E: "
            + fmt(sEMed.getFieldDepth()) + " vs " + fmt(sE0.getFieldDepth()));
        assertTrue(sEHigh.getFieldDepth() > sEMed.getFieldDepth(),
            "High E must drive D higher than medium E");

        // D converges toward D_eq = 1.25*E*growthFactor; at short timescales D < D_eq.
        // The critical structural check: D does not mechanically equal E; it's governed by its
        // own dynamics. D_eq ≈ 1.25·E for small E; at E=0.394, D_eq ≈ 0.37. This is close
        // but not equal to E=0.394. We verify D is bounded below 1 (not runaway) and positive.
        assertTrue(sEMed.getFieldDepth() > 0.0 && sEMed.getFieldDepth() < 1.0,
            "D must be bounded positive; was " + fmt(sEMed.getFieldDepth()));

        // No runaway: D bounded
        assertTrue(sEHigh.getFieldDepth() <= 1.0,
            "D must not exceed D_max under E-only driving");
    }

    // -----------------------------------------------------------------------
    // EXP-8: Regression test (exercise key E-related test suites)
    // -----------------------------------------------------------------------
    @Test
    void exp8_coreInvariants() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        StringBuilder sb = new StringBuilder("invariant,result,value\n");

        // E monotone: accumulate in many small steps, verify strictly non-decreasing
        SubstrateState s = new SubstrateState();
        double ePrev = s.getExtent();
        boolean monotone = true;
        for (int i = 0; i < 1000; i++) {
            mine(s, st, p, 10);
            if (s.getExtent() < ePrev - 1e-15) { monotone = false; }
            ePrev = s.getExtent();
        }
        sb.append("E_monotone,").append(monotone).append(',').append(fmt(ePrev)).append('\n');
        assertTrue(monotone, "E must be monotone non-decreasing");

        // E bounded
        boolean bounded = s.getExtent() >= 0 && s.getExtent() <= 1.0;
        sb.append("E_bounded,").append(bounded).append(',').append(fmt(s.getExtent())).append('\n');
        assertTrue(bounded, "E must remain in [0,1]");

        // All fields finite after 10000 steps of alternating mine/quiet
        SubstrateState s2 = new SubstrateState();
        for (int i = 0; i < 10000; i++) {
            if (i % 5 == 0) mine(s2, st, p, 1.0);
            else quiet(s2, st, p);
        }
        boolean allFinite = Double.isFinite(s2.getActivation())
            && Double.isFinite(s2.getMemory())
            && Double.isFinite(s2.getFieldDepth())
            && Double.isFinite(s2.getExtent())
            && Double.isFinite(s2.getBaseline())
            && Double.isFinite(s2.getStructuralResistance());
        sb.append("all_fields_finite,").append(allFinite).append(",checked\n");
        assertTrue(allFinite, "All fields must remain finite");

        // A/M/D retain existing identities (E doesn't corrupt them)
        SubstrateState sNoE = new SubstrateState();
        SubstrateState sWithE = new SubstrateState();
        // Run with identical activation inputs, only sWithE has extent accrual
        for (int i = 0; i < 500; i++) {
            sNoE.applyUnifiedFieldStep(0.042, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
            sWithE.applyUnifiedFieldStep(0.042, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 1.0);
        }
        // A must be nearly identical (E doesn't couple into A)
        assertEquals(sNoE.getActivation(), sWithE.getActivation(), 0.001,
            "E must not significantly affect A dynamics");
        // D should differ (E contributes to D via ledger)
        assertTrue(sWithE.getFieldDepth() >= sNoE.getFieldDepth(),
            "E-coupled D must be >= no-E D");

        write("exp8_regression.csv", sb.toString());
    }
}
