package com.utdmod.tension.experiments;

import com.utdmod.field.VegetationEstablishment;
import com.utdmod.interpretation.SubstrateInterpretationEngine;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * PHASE 7.5 / 7.6 — independent headless verification of persistence
 * (world-time retention, NBT round-trip incl. the extent ledger E, v4→v5
 * migration) and of the corrected ecological authorization, using the
 * PRODUCTION {@code SubstrateInterpretationEngine} and
 * {@code VegetationEstablishment} decision path.
 */
public class Phase7PersistenceAndEcologyVerification {

    private static final Path OUT = Paths.get(
        "analysis/SUBSTRATE_ARCHITECTURE_CORRECTION_2026-12/data/phase7");
    private static final double STEP = 0.25;
    private static final double STONE_IMPULSE = 0.042;
    private static final double INGAME_DAY_STEPS = 4800.0;

    private static String fmt(double v) {
        return Double.isFinite(v) ? String.format("%.6f", v) : "NaN";
    }

    private static void writeCsv(String name, String content) throws IOException {
        Files.createDirectories(OUT);
        try (PrintWriter w = new PrintWriter(Files.newBufferedWriter(OUT.resolve(name)))) {
            w.print(content);
        }
    }

    private static void mineStep(SubstrateState s, SpatialStencil st, ParameterSet p,
                                 double blocks) {
        s.applyUnifiedFieldStep(blocks * STONE_IMPULSE, 0.0, 0.0, 0.0, 0.0,
            st, p, null, null, blocks);
    }

    private static void quietStep(SubstrateState s, SpatialStencil st, ParameterSet p) {
        s.applyUnifiedFieldStep(0.0, 0.0, 0.0, 0.0, 0.0, st, p, null, null, 0.0);
    }

    // -----------------------------------------------------------------------
    // V-7.5.1 NBT round-trip preserves all five fields AND E
    // -----------------------------------------------------------------------
    @Test
    void v7_5_nbtRoundTripPreservesExtentAndFields() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(3, -7);
        SubstrateState s = data.getOrCreateSubstrateState(pos);
        // Production-shaped history: A quiet, M residual, D consolidated, E scarred.
        s.restoreFromPersistence(0.001, 0.25, 0.02, 0.83, 0.11, 0.0, 0.3, 0.5, 0.6,
            0.42, 0.05, 0.52, 40.0, 120.0, 0.01, 0.03, 0.011, 0.62);

        NbtCompound nbt = new NbtCompound();
        data.writeNbt(nbt);
        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        SubstrateState r = loaded.getSubstrateState(pos);

        assertNotNull(r, "chunk must survive save/load");
        assertEquals(0.62, r.getExtent(), 1e-12, "E must round-trip bit-exactly");
        assertEquals(0.83, r.getFieldDepth(), 1e-12, "D must round-trip");
        assertEquals(0.25, r.getMemory(), 1e-12, "M must round-trip");
        assertEquals(0.001, r.getActivation(), 1e-12, "A must round-trip");
        assertEquals(0.11, r.getBaseline(), 1e-12, "B must round-trip");
        assertEquals(0.52, r.getStructuralResistance(), 1e-12, "S must round-trip");
    }

    // -----------------------------------------------------------------------
    // V-7.5.2 v4 record (no sExtent, no world stamp) migrates: E=0, full budget
    // -----------------------------------------------------------------------
    @Test
    void v7_5_v4RecordMigratesWithFullBudget() {
        NbtCompound nbt = new NbtCompound();
        NbtList chunkList = new NbtList();
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 11);
        chunk.putInt("z", 4);
        chunk.putInt("state", 1);
        // v4-era scalar block: all five fields, no sExtent, wall-clock access only.
        chunk.putDouble("sActivation", 0.01);
        chunk.putDouble("sMemory", 0.4);
        chunk.putDouble("sTransport", 0.0);
        chunk.putDouble("sFieldDepth", 0.7);
        chunk.putDouble("sBaseline", 0.1);
        chunk.putDouble("sExternalInput", 0.0);
        chunk.putLong("lastAccessMs", System.currentTimeMillis() - 10L * 60L * 60L * 1000L);
        chunkList.add(chunk);
        nbt.put("substrateChunks", chunkList);

        ChunkTensionData loaded = ChunkTensionData.fromNbt(nbt);
        ChunkPos pos = new ChunkPos(11, 4);
        SubstrateState r = loaded.getSubstrateState(pos);
        assertNotNull(r);
        assertEquals(0.0, r.getExtent(), 1e-12, "v4 record migrates with E=0");
        assertEquals(0.7, r.getFieldDepth(), 1e-12, "v4 D preserved");

        // Simulated restart: world clock pushes tick 5000 → migrated chunk
        // must be stamped 5000 (full new-TTL budget), NOT stale.
        loaded.setWorldTick(5000L);
        assertEquals(5000L, loaded.getLastAccessWorldTicks(pos),
            "one-time migration stamps load-time world tick");
        // The ancient wall-clock lastAccessMs must NOT prune it anymore:
        // no wall-clock pruning in production path; verify the chunk survives
        // a world-time prune immediately after restart.
        assertEquals(0, loaded.pruneInactiveWorld(3L * 24000L),
            "migrated chunk must survive pruning right after restart");
    }

    // -----------------------------------------------------------------------
    // V-7.5.3 World-time TTL: absence in world time prunes; downtime does not
    // -----------------------------------------------------------------------
    @Test
    void v7_5_worldTimeTtl() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        SubstrateState s = data.getOrCreateSubstrateState(pos);
        s.restoreFromPersistence(0.001, 0.1, 0.0, 0.9, 0.1, 0.0, 0.3, 0.5, 0.6,
            0.4, 0.05, 0.5, 40.0, 120.0, 0.01, 0.03, 0.01, 0.3);

        // Server runs to world tick 10000; chunk touched at 10000.
        data.setWorldTick(10000L);
        data.getOrCreateSubstrateState(pos); // touch → world stamp 10000

        // Simulated shutdown of any wall-clock duration: world time frozen.
        // Prune at restart: nothing may be removed (age 0 world ticks).
        assertEquals(0, data.pruneInactiveWorld(3L * 24000L),
            "downtime must not consume the retention budget (D-7)");

        // Server resumes; world advances 2.5 in-game days: still retained.
        data.setWorldTick(10000L + 60000L);
        assertEquals(0, data.pruneInactiveWorld(3L * 24000L),
            "chunk younger than 3 in-game days of world-time absence retained");

        // World advances past 3 days of absence: base TTL prunes it.
        data.setWorldTick(10000L + 3L * 24000L + 1L);
        assertEquals(1, data.pruneInactiveWorld(3L * 24000L),
            "3+ in-game days of world-time absence prunes (lifecycle stays bounded)");
        assertNull(data.getSubstrateState(pos));
    }

    // -----------------------------------------------------------------------
    // V-7.5.4 High-tension guard extends retention in world time
    // -----------------------------------------------------------------------
    @Test
    void v7_5_highTensionGuardInWorldTime() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(2, 2);
        SubstrateState s = data.getOrCreateSubstrateState(pos);
        // Tension driver: A/M/D high → local tension above the guard.
        s.restoreFromPersistence(1.4, 1.5, 0.4, 1.6, 0.6, 0.0, 0.5, 0.8, 0.9,
            1.2, 0.6, 0.6, 400.0, 900.0, 0.01, 0.03, 0.5, 0.5);
        data.setWorldTick(10000L);
        data.getOrCreateSubstrateState(pos);

        // 5 in-game days: below the 12-day guard → retained.
        data.setWorldTick(10000L + 5L * 24000L);
        assertEquals(0, data.pruneInactiveWorld(3L * 24000L),
            "high-tension chunk retained past base TTL");
        // 13 in-game days: past the 12-day guard → pruned.
        data.setWorldTick(10000L + 13L * 24000L);
        assertEquals(1, data.pruneInactiveWorld(3L * 24000L),
            "even guarded chunks are eventually reclaimed (storage lifecycle)");
    }

    // -----------------------------------------------------------------------
    // V-7.5.5 CSV evidence collector — writes v7_5_persistence_results.csv
    // so the data/phase7/ directory has machine-readable evidence for all
    // four persistence scenarios.
    // -----------------------------------------------------------------------
    @Test
    void v7_5_persistenceResultsCsv() throws Exception {
        StringBuilder sb = new StringBuilder(
            "scenario,field,expected,actual,pass\n");

        // --- V-7.5.1 NBT round-trip ---
        ChunkTensionData d1 = new ChunkTensionData();
        ChunkPos p1 = new ChunkPos(3, -7);
        SubstrateState s1 = d1.getOrCreateSubstrateState(p1);
        s1.restoreFromPersistence(0.001, 0.25, 0.02, 0.83, 0.11, 0.0, 0.3, 0.5, 0.6,
            0.42, 0.05, 0.52, 40.0, 120.0, 0.01, 0.03, 0.011, 0.62);
        NbtCompound nbt1 = new NbtCompound(); d1.writeNbt(nbt1);
        ChunkTensionData l1 = ChunkTensionData.fromNbt(nbt1);
        SubstrateState r1 = l1.getSubstrateState(p1);
        double[][] rt = {
            {0.62, r1.getExtent()}, {0.83, r1.getFieldDepth()},
            {0.25, r1.getMemory()}, {0.001, r1.getActivation()},
            {0.11, r1.getBaseline()}, {0.52, r1.getStructuralResistance()}
        };
        String[] rtN = {"E","D","M","A","B","S"};
        for (int i = 0; i < rt.length; i++) {
            boolean ok = Math.abs(rt[i][0] - rt[i][1]) < 1e-9;
            sb.append("nbt_round_trip,").append(rtN[i]).append(',')
              .append(fmt(rt[i][0])).append(',').append(fmt(rt[i][1])).append(',')
              .append(ok).append('\n');
        }

        // --- V-7.5.2 v4 migration ---
        NbtCompound nbt2 = new NbtCompound();
        NbtList cl = new NbtList();
        NbtCompound ch = new NbtCompound();
        ch.putInt("x", 11); ch.putInt("z", 4); ch.putInt("state", 1);
        ch.putDouble("sActivation", 0.01); ch.putDouble("sMemory", 0.4);
        ch.putDouble("sTransport", 0.0); ch.putDouble("sFieldDepth", 0.7);
        ch.putDouble("sBaseline", 0.1); ch.putDouble("sExternalInput", 0.0);
        ch.putLong("lastAccessMs", System.currentTimeMillis() - 10L * 60L * 60L * 1000L);
        cl.add(ch); nbt2.put("substrateChunks", cl);
        ChunkTensionData l2 = ChunkTensionData.fromNbt(nbt2);
        ChunkPos p2 = new ChunkPos(11, 4);
        SubstrateState r2 = l2.getSubstrateState(p2);
        l2.setWorldTick(5000L);
        int pruned2 = l2.pruneInactiveWorld(3L * 24000L);
        sb.append("v4_migration,E,0.0,").append(fmt(r2.getExtent())).append(',')
          .append(r2.getExtent() == 0.0).append('\n');
        sb.append("v4_migration,D,0.7,").append(fmt(r2.getFieldDepth())).append(',')
          .append(Math.abs(r2.getFieldDepth()-0.7)<1e-9).append('\n');
        sb.append("v4_migration,worldStamp,5000,")
          .append(l2.getLastAccessWorldTicks(p2)).append(',')
          .append(l2.getLastAccessWorldTicks(p2)==5000L).append('\n');
        sb.append("v4_migration,pruneAfterRestart,0,").append(pruned2).append(',')
          .append(pruned2==0).append('\n');

        // --- V-7.5.3 World-time TTL ---
        ChunkTensionData d3 = new ChunkTensionData();
        ChunkPos p3 = new ChunkPos(0, 0);
        d3.getOrCreateSubstrateState(p3).restoreFromPersistence(
            0.001, 0.1, 0.0, 0.9, 0.1, 0.0, 0.3, 0.5, 0.6,
            0.4, 0.05, 0.5, 40.0, 120.0, 0.01, 0.03, 0.01, 0.3);
        d3.setWorldTick(10000L); d3.getOrCreateSubstrateState(p3);
        int pruneAtRestart   = d3.pruneInactiveWorld(3L * 24000L);
        d3.setWorldTick(10000L + 60000L);
        int pruneAt2_5d      = d3.pruneInactiveWorld(3L * 24000L);
        d3.setWorldTick(10000L + 3L * 24000L + 1L);
        int pruneAt3dPlus1   = d3.pruneInactiveWorld(3L * 24000L);
        sb.append("world_time_ttl,prune_at_restart,0,").append(pruneAtRestart)
          .append(',').append(pruneAtRestart==0).append('\n');
        sb.append("world_time_ttl,prune_at_2.5d,0,").append(pruneAt2_5d)
          .append(',').append(pruneAt2_5d==0).append('\n');
        sb.append("world_time_ttl,prune_at_3d+1,1,").append(pruneAt3dPlus1)
          .append(',').append(pruneAt3dPlus1==1).append('\n');

        // --- V-7.5.4 High-tension guard ---
        ChunkTensionData d4 = new ChunkTensionData();
        ChunkPos p4 = new ChunkPos(2, 2);
        d4.getOrCreateSubstrateState(p4).restoreFromPersistence(
            1.4, 1.5, 0.4, 1.6, 0.6, 0.0, 0.5, 0.8, 0.9,
            1.2, 0.6, 0.6, 400.0, 900.0, 0.01, 0.03, 0.5, 0.5);
        d4.setWorldTick(10000L); d4.getOrCreateSubstrateState(p4);
        d4.setWorldTick(10000L + 5L * 24000L);
        int pruneAt5d = d4.pruneInactiveWorld(3L * 24000L);
        d4.setWorldTick(10000L + 13L * 24000L);
        int pruneAt13d = d4.pruneInactiveWorld(3L * 24000L);
        sb.append("high_tension_guard,retained_at_5d,0,").append(pruneAt5d)
          .append(',').append(pruneAt5d==0).append('\n');
        sb.append("high_tension_guard,pruned_at_13d,1,").append(pruneAt13d)
          .append(',').append(pruneAt13d==1).append('\n');

        writeCsv("v7_5_persistence_results.csv", sb.toString());

        // The assertions from the individual tests are already covering each
        // scenario; this test only fails if CSV writing itself throws.
    }

    // -----------------------------------------------------------------------
    // V-7.6 Ecological authorization scenarios (production dynamics + engine)
    // -----------------------------------------------------------------------
    @Test
    void v7_6_ecologicalAuthorizationScenarios() throws IOException {
        ParameterSet p = new ParameterSet();
        SpatialStencil st = new SpatialStencil();
        Map<ChunkPos, SubstrateState> empty = new HashMap<>();
        ChunkPos pos = new ChunkPos(5, 5);
        StringBuilder sb = new StringBuilder(
            "scenario,deepHistory,activationNorm,stress,authorized,establishes,cover\n");

        // Substrate histories driven by production dynamics:
        // (a) 5000-block excavation (K=10000: E≈0.394, D_eq≈0.37 > MIN_DEEP_HISTORY 0.10),
        //     then quiet for 2 in-game days (calm recovery site)
        SubstrateState histCalm = new SubstrateState();
        for (int i = 0; i < 5000; i++) mineStep(histCalm, st, p, 1.0);
        for (int i = 0; i < 2 * (int) INGAME_DAY_STEPS; i++) quietStep(histCalm, st, p);
        // (b) same excavation, still actively mined right now
        SubstrateState histActive = new SubstrateState();
        for (int i = 0; i < 5000; i++) mineStep(histActive, st, p, 1.0);
        for (int i = 0; i < 20; i++) mineStep(histActive, st, p, 1.0); // current burst
        // (c) pristine, quiet
        SubstrateState pristine = new SubstrateState();
        // (d) high-M/low-D hand-constructed (composition edge)
        SubstrateState highMLowD = new SubstrateState();
        highMLowD.restoreFromPersistence(0.0, 0.5, 0.0, 0.05, 0.1, 0.0, 0.3, 0.5, 0.6,
            0.42, 0.0, 0.5, 40.0, 120.0, 0.01, 0.03, 0.01, 0.0);

        record Case(String name, SubstrateState s, double vegetation, double soil,
                    double propagule) {}
        Case[] cases = {
            new Case("undisturbed_pristine", pristine, 0.8, 0.4, 0.0),
            new Case("recently_disturbed_active", histActive, 0.8, 0.4, 0.05),
            new Case("historically_disturbed_now_calm", histCalm, 0.8, 0.4, 0.0),
            new Case("historically_disturbed_poor_vegetation", histCalm, 0.1, 0.4, 0.05),
            new Case("highD_lowM_calm", quietOnly(histCalm, 15, p, st), 0.8, 0.4, 0.0),
            new Case("highM_lowD", highMLowD, 0.8, 0.4, 0.05),
        };
        Map<String, Boolean> authorized = new HashMap<>();
        Map<String, Boolean> establishes = new HashMap<>();
        for (Case c : cases) {
            SubstrateSemantics sem = SubstrateInterpretationEngine.computeSemantics(pos, c.s, empty);
            boolean auth = VegetationEstablishment.isSubstrateAuthorised(
                sem.deepHistory, sem.activation, sem.ecologicalStress);
            authorized.put(c.name, auth);
            VegetationEstablishment.State state = new VegetationEstablishment.State(
                sem.activation, sem.memory, sem.deepHistory, sem.ecologicalStress,
                sem.recoveryState, sem.prosperityPotential, 0.2, c.propagule,
                c.vegetation, 0.5, c.soil, 1, false, false);
            VegetationEstablishment.Decision d = VegetationEstablishment.decide(state);
            establishes.put(c.name, d.establishes());
            sb.append(c.name).append(',').append(fmt(sem.deepHistory)).append(',')
              .append(fmt(sem.activation)).append(',').append(fmt(sem.ecologicalStress)).append(',')
              .append(auth).append(',').append(d.establishes()).append(',')
              .append(d.cover()).append('\n');
        }
        writeCsv("v7_6_ecological_scenarios.csv", sb.toString());

        // Acceptance: scenario matrix
        assertFalse(authorized.get("undisturbed_pristine"),
            "undisturbed: no structural history → not authorized");
        assertFalse(authorized.get("recently_disturbed_active"),
            "actively disturbed: calmness gate rejects (D-9)");
        assertTrue(authorized.get("historically_disturbed_now_calm"),
            "historically disturbed, calm: D authorizes recovery (D-2 fixed)");
        assertTrue(establishes.get("historically_disturbed_now_calm"),
            "recovery must actually establish under suitable local conditions");
        assertFalse(authorized.get("highM_lowD"),
            "M alone must never authorize (D-2: gate is structural, not trace)");
        assertTrue(authorized.get("highD_lowM_calm"),
            "high D, M decayed, calm: authorization persists (the recovery path)");
        assertFalse(establishes.get("historically_disturbed_poor_vegetation"),
            "barren local vegetation must recover first (safeguard intact)");

        // Repeated disturbance during recovery: re-mining flips calmness off.
        SubstrateState relapse = snapshotOf(histCalm);
        for (int i = 0; i < 20; i++) mineStep(relapse, st, p, 1.0);
        SubstrateSemantics relapseSem =
            SubstrateInterpretationEngine.computeSemantics(pos, relapse, empty);
        assertFalse(VegetationEstablishment.isSubstrateAuthorised(
            relapseSem.deepHistory, relapseSem.activation, relapseSem.ecologicalStress),
            "disturbance during recovery must suspend establishment");
    }

    private static SubstrateState quietOnly(SubstrateState seed, int days,
                                            ParameterSet p, SpatialStencil st) {
        SubstrateState s = snapshotOf(seed);
        for (int i = 0; i < days * (int) INGAME_DAY_STEPS; i++) quietStep(s, st, p);
        return s;
    }

    private static SubstrateState snapshotOf(SubstrateState s) {
        return s.snapshotCopy();
    }
}
