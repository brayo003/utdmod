package com.utdmod.region;

import com.utdmod.core.RegionPersistentState;
import com.utdmod.ecology.DisturbanceBus;
import com.utdmod.ecology.DisturbanceInterpreter;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.RegionHistory;
import com.utdmod.ecology.SuccessionModel;
import com.utdmod.ecology.SuccessionState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

/**
 * NBX-2.1 — Multi-region persistence matrix test.
 *
 * <p>Verifies that three {@link RegionPersistentState} regions with distinct identities, each
 * carrying non-trivial {@link SuccessionState}, {@link RegionHistory} and
 * {@link LocalEcologyState} for two chunks, all survive a serialise-deserialise round-trip
 * simultaneously, and that no cross-region contamination occurs.
 *
 * <p>Closes coverage gap D-01 from {@code OUTSTANDING_ISSUES_REGISTER.md}.
 */
class RegionPersistentStateMultiRegionTest {

    private static final String OVERWORLD = "minecraft:overworld";

    @BeforeAll
    static void initGameVersion() {
        net.minecraft.SharedConstants.createGameVersion();
    }

    // -----------------------------------------------------------------------------------------
    // 1. Three-region round-trip
    // -----------------------------------------------------------------------------------------

    @Test
    void threeRegionsWithDistinctSuccessionSurviveRoundTrip() {
        NbtCompound root = threeRegionNbt();
        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        assertEquals(3, restored.getRecords().size(), "all three region records must survive");

        // Region A — identity 10
        RegionPersistentState.RegionRecord recA = restored.getRecords().stream()
            .filter(r -> r.getIdentityId() == 10).findFirst().orElse(null);
        assertNotNull(recA, "region A (id=10) must be present after round-trip");
        assertEquals(SuccessionModel.Stage.DEGRADED, recA.getSuccession().stage());
        assertEquals(1.2, recA.getSuccession().degradationProgress(), 1e-9);
        assertEquals(5, recA.getHistory().getTreesCut());
        assertEquals(2, recA.getChunks().size(), "region A must retain both its chunks");

        // Region B — identity 20
        RegionPersistentState.RegionRecord recB = restored.getRecords().stream()
            .filter(r -> r.getIdentityId() == 20).findFirst().orElse(null);
        assertNotNull(recB, "region B (id=20) must be present after round-trip");
        assertEquals(SuccessionModel.Stage.SEVERELY_DEGRADED, recB.getSuccession().stage());
        assertEquals(3.5, recB.getSuccession().degradationProgress(), 1e-9);
        assertEquals(12, recB.getHistory().getBlocksMined());
        assertEquals(2, recB.getChunks().size(), "region B must retain both its chunks");

        // Region C — identity 30
        RegionPersistentState.RegionRecord recC = restored.getRecords().stream()
            .filter(r -> r.getIdentityId() == 30).findFirst().orElse(null);
        assertNotNull(recC, "region C (id=30) must be present after round-trip");
        assertEquals(SuccessionModel.Stage.HEALTHY, recC.getSuccession().stage());
        assertEquals(0.0, recC.getSuccession().degradationProgress(), 1e-9);
        assertEquals(0, recC.getHistory().getTreesCut());
        assertEquals(2, recC.getChunks().size(), "region C must retain both its chunks");
    }

    // -----------------------------------------------------------------------------------------
    // 2. Local-unit round-trip for all three regions
    // -----------------------------------------------------------------------------------------

    @Test
    void sixLocalUnitsAcrossThreeRegionsSurviveRoundTrip() {
        NbtCompound root = threeRegionNbt();
        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        assertEquals(6, restored.getLocalUnitCount(),
            "two local units per region (6 total) must all survive");
    }

    // -----------------------------------------------------------------------------------------
    // 3. No cross-region contamination
    // -----------------------------------------------------------------------------------------

    @Test
    void regionASuccessionIsNotVisibleInRegionBOrC() {
        NbtCompound root = threeRegionNbt();
        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        RegionPersistentState.RegionRecord recA = restored.getRecords().stream()
            .filter(r -> r.getIdentityId() == 10).findFirst().orElseThrow();
        RegionPersistentState.RegionRecord recB = restored.getRecords().stream()
            .filter(r -> r.getIdentityId() == 20).findFirst().orElseThrow();
        RegionPersistentState.RegionRecord recC = restored.getRecords().stream()
            .filter(r -> r.getIdentityId() == 30).findFirst().orElseThrow();

        // Region A's specific degradation must not appear in B or C
        assertEquals(1.2, recA.getSuccession().degradationProgress(), 1e-9);
        assertEquals(3.5, recB.getSuccession().degradationProgress(), 1e-9,
            "region B degradation must not be overwritten by region A's value");
        assertEquals(0.0, recC.getSuccession().degradationProgress(), 1e-9,
            "region C degradation must not be overwritten by region A's value");

        // Region B's history must not bleed into A
        assertEquals(5, recA.getHistory().getTreesCut(),
            "region A trees-cut must not be replaced by region B's history");
        assertEquals(12, recB.getHistory().getBlocksMined());
        assertEquals(0, recC.getHistory().getBlocksMined(),
            "region C blocks-mined must remain 0, not contaminated by B");
    }

    // -----------------------------------------------------------------------------------------
    // 4. Bus is independent per region compound (not per-region, but shared state is preserved)
    // -----------------------------------------------------------------------------------------

    @Test
    void busPacketsForThreeChunksAllSurviveRoundTrip() {
        NbtCompound root = threeRegionNbt();
        RegionPersistentState state = RegionPersistentState.fromNbt(root);

        // Enqueue one packet per region (addressed to each region's first chunk)
        DisturbanceBus.Key keyA = new DisturbanceBus.Key(OVERWORLD, 0, 0);
        DisturbanceBus.Key keyB = new DisturbanceBus.Key(OVERWORLD, 2, 0);
        DisturbanceBus.Key keyC = new DisturbanceBus.Key(OVERWORLD, 4, 0);
        state.bus().accept(keyA, 100L, DisturbanceInterpreter.EventType.FORESTRY, 0.5, true);
        state.bus().accept(keyB, 101L, DisturbanceInterpreter.EventType.MINING, 0.3, true);
        state.bus().accept(keyC, 102L, DisturbanceInterpreter.EventType.FIRE, 0.8, true);

        NbtCompound written = state.writeNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(written);

        assertEquals(1, restored.bus().pendingCount(keyA),
            "packet for region A's chunk must survive round-trip");
        assertEquals(1, restored.bus().pendingCount(keyB),
            "packet for region B's chunk must survive round-trip");
        assertEquals(1, restored.bus().pendingCount(keyC),
            "packet for region C's chunk must survive round-trip");
        assertEquals(3, restored.bus().pendingChunkCount(),
            "all three chunk queues must be distinct and preserved");
    }

    // -----------------------------------------------------------------------------------------
    // Helpers
    // -----------------------------------------------------------------------------------------

    /**
     * Build an NBT compound containing three region records with distinct identities, succession
     * states, histories, and two local units each (six total local units).
     */
    private static NbtCompound threeRegionNbt() {
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", RegionPersistentState.SCHEMA_VERSION);
        root.putInt("nextIdentityId", 31);
        root.putInt("totalRegionsCreated", 3);

        NbtList regions = new NbtList();

        // Region A: id=10, DEGRADED, 2 chunks (0,0) and (1,0)
        SuccessionState ssA = new SuccessionState();
        ssA.setStage(SuccessionModel.Stage.DEGRADED);
        ssA.setDegradationProgress(1.2);
        ssA.setLastDisturbanceTick(500L);
        regions.add(regionRecord(10, 5, 0, ssA, 0, 0, 1, 0));

        // Region B: id=20, SEVERELY_DEGRADED, 2 chunks (2,0) and (3,0)
        SuccessionState ssB = new SuccessionState();
        ssB.setStage(SuccessionModel.Stage.SEVERELY_DEGRADED);
        ssB.setDegradationProgress(3.5);
        ssB.setLastDisturbanceTick(600L);
        regions.add(regionRecord(20, 0, 12, ssB, 2, 0, 3, 0));

        // Region C: id=30, HEALTHY, 2 chunks (4,0) and (5,0)
        SuccessionState ssC = new SuccessionState();
        // defaults: HEALTHY, 0.0 degradation
        regions.add(regionRecord(30, 0, 0, ssC, 4, 0, 5, 0));

        root.put("regions", regions);

        // Six local units: two per region, each at one of the region's chunk coordinates
        NbtList locals = new NbtList();
        // Region A local units
        locals.add(localUnit(OVERWORLD, 0, 0, SuccessionModel.Stage.DEGRADED, 1.2));
        locals.add(localUnit(OVERWORLD, 1, 0, SuccessionModel.Stage.EARLY_DISTURBANCE, 0.5));
        // Region B local units
        locals.add(localUnit(OVERWORLD, 2, 0, SuccessionModel.Stage.SEVERELY_DEGRADED, 3.5));
        locals.add(localUnit(OVERWORLD, 3, 0, SuccessionModel.Stage.FRACTURED, 4.0));
        // Region C local units
        locals.add(localUnit(OVERWORLD, 4, 0, SuccessionModel.Stage.HEALTHY, 0.0));
        locals.add(localUnit(OVERWORLD, 5, 0, SuccessionModel.Stage.HEALTHY, 0.0));
        root.put("localUnits", locals);

        return root;
    }

    private static NbtCompound regionRecord(int id, int treesCut, int blocksMined,
                                             SuccessionState succession,
                                             int cx1, int cz1, int cx2, int cz2) {
        NbtCompound nbt = new NbtCompound();
        nbt.putInt("identityId", id);
        nbt.putString("world", OVERWORLD);
        nbt.putInt("age", 10);
        nbt.putDouble("maturity", 0.3);
        nbt.putString("state", "GROWING");
        nbt.putString("previousState", "GROWING");
        nbt.putInt("stress", 0);
        nbt.putLong("lowTensionTicks", 0L);
        nbt.putLong("lastSeenTick", 100L);
        nbt.putLong("lastSeenEpochMs", 1_700_000_000_000L);
        nbt.putBoolean("live", true);

        NbtList chunks = new NbtList();
        NbtCompound c1 = new NbtCompound(); c1.putInt("x", cx1); c1.putInt("z", cz1); chunks.add(c1);
        NbtCompound c2 = new NbtCompound(); c2.putInt("x", cx2); c2.putInt("z", cz2); chunks.add(c2);
        nbt.put("chunks", chunks);

        NbtCompound history = new NbtCompound();
        history.putInt("treesCut", treesCut);
        history.putInt("blocksMined", blocksMined);
        history.putInt("firesStarted", 0);
        history.putInt("structuresBuilt", 0);
        history.putInt("animalsKilled", 0);
        history.putInt("cropsHarvested", 0);
        history.putLong("age", 100L);
        nbt.put("history", history);

        nbt.put("succession", succession.toNbt());
        return nbt;
    }

    private static NbtCompound localUnit(String world, int x, int z,
                                          SuccessionModel.Stage stage, double degradation) {
        LocalEcologyState eco = new LocalEcologyState();
        eco.succession().setStage(stage);
        eco.succession().setDegradationProgress(degradation);
        eco.setLastUpdateTick(100L);

        NbtCompound unit = new NbtCompound();
        unit.putString("world", world);
        unit.putInt("x", x);
        unit.putInt("z", z);
        unit.put("eco", eco.toNbt());
        return unit;
    }
}
