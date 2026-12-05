package com.utdmod.core;

import com.utdmod.ecology.DisturbanceBus;
import com.utdmod.ecology.DisturbanceInterpreter;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.SuccessionModel;
import com.utdmod.ecology.SuccessionState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtList;
import net.minecraft.nbt.NbtTagSizeTracker;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Production-persistence tests for the disturbance bus embedded in {@link RegionPersistentState}.
 *
 * <p>Every test serializes the real compound through the real NBT code. Crash tests reconstruct the
 * system from the last complete file on disk rather than from an in-memory object.
 */
class RegionPersistentStateBusTest {

    private static final String OVERWORLD = "minecraft:overworld";
    private static final long TICK = 42L;

    @BeforeAll
    static void initGameVersion() {
        net.minecraft.SharedConstants.createGameVersion();
    }

    // ---------------------------------------------------------------------------------------------
    // Embedded compound and round-trip
    // ---------------------------------------------------------------------------------------------

    @Test
    void busIsSerializedInTheSameCompoundAsRegionAndLocalState() {
        RegionPersistentState state = RegionPersistentState.fromNbt(migrationNbt(2, true));
        DisturbanceBus.Key key = new DisturbanceBus.Key(OVERWORLD, 3, -4);
        assertNotNull(state.bus().accept(key, TICK,
            DisturbanceInterpreter.EventType.FORESTRY, 0.166, true));
        state.bus().applyLocal(key, packet -> { });

        NbtCompound written = state.writeNbt(new NbtCompound());
        assertTrue(written.contains("regions", NbtElement.LIST_TYPE));
        assertTrue(written.contains("localUnits", NbtElement.LIST_TYPE));
        assertTrue(written.contains("disturbanceBus", NbtElement.COMPOUND_TYPE));
        assertEquals(RegionPersistentState.SCHEMA_VERSION, written.getInt("schemaVersion"));

        RegionPersistentState restored = RegionPersistentState.fromNbt(written);
        assertEquals(1, restored.getRecords().size(), "regional state must survive with the bus");
        assertEquals(1, restored.getLocalUnits().size(), "local state must survive with the bus");
        assertEquals(1, restored.bus().pendingCount(key));
        assertEquals(1L, restored.bus().ack(key).localThrough());
        assertEquals(0L, restored.bus().ack(key).regionalThrough());
        assertEquals(0.166, restored.bus().appliedEnergy(key).local, 1e-9);
    }

    @Test
    void emptyBusRoundTripsWithoutCreatingPackets() {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        RegionPersistentState restored = RegionPersistentState.fromNbt(state.writeNbt(new NbtCompound()));
        assertEquals(0, restored.bus().pendingChunkCount());
        assertEquals(0L, restored.bus().retiredPacketCount());
        assertEquals(0L, restored.bus().rejectedCount());
        assertTrue(restored.bus().energyInvariantHolds(), restored.bus().describe());
    }

    // ---------------------------------------------------------------------------------------------
    // Schema migration
    // ---------------------------------------------------------------------------------------------

    @Test
    void schemaOneLoadsWithAnEmptyBusAndNoEcologicalLoss() {
        NbtCompound root = migrationNbt(1, false);
        RegionPersistentState state = RegionPersistentState.fromNbt(root);

        assertEquals(1, state.getRecords().size());
        RegionPersistentState.RegionRecord record = state.getRecords().get(0);
        assertEquals(7, record.getIdentityId());
        assertEquals(3, record.getHistory().getTreesCut());
        assertEquals(120, record.getHistory().getBlocksMined());

        assertEquals(0, state.getLocalUnits().size(),
            "a pre-spatial file has no local units and must not fabricate any");
        assertEquals(0, state.bus().pendingChunkCount());
        assertEquals(0L, state.bus().ack(new DisturbanceBus.Key(OVERWORLD, 0, 0)).regionalThrough(),
            "old data must not be interpreted as already acknowledged");
        assertEquals(1L, state.bus().nextSequence(new DisturbanceBus.Key(OVERWORLD, 0, 0)));

        NbtCompound rewritten = state.writeNbt(new NbtCompound());
        assertEquals(RegionPersistentState.SCHEMA_VERSION, rewritten.getInt("schemaVersion"));
        assertTrue(rewritten.contains("disturbanceBus", NbtElement.COMPOUND_TYPE));
    }

    @Test
    void schemaTwoLoadsWithAnEmptyBusAndPreservesLocalAndSuccessionState() {
        NbtCompound root = migrationNbt(2, true);
        RegionPersistentState state = RegionPersistentState.fromNbt(root);

        RegionPersistentState.RegionRecord record = state.getRecords().get(0);
        assertEquals(0.4, record.getSuccession().degradationProgress(), 1e-9);
        assertEquals(77L, record.getSuccession().lastDisturbanceTick());

        assertEquals(1, state.getLocalUnits().size());
        LocalEcologyState local = state.getLocalUnits().get(0).getState();
        assertEquals(SuccessionModel.Stage.DEGRADED, local.succession().stage());
        assertEquals(0.3, local.succession().degradationProgress(), 1e-9);
        assertEquals(55L, local.succession().lastDisturbanceTick(),
            "the canonical lastDisturbance field must survive local-unit load");

        assertEquals(0, state.bus().pendingChunkCount());
        assertTrue(state.bus().energyInvariantHolds(), state.bus().describe());
    }

    @Test
    void missingBusFieldMigratesToAValidEmptyBusWithoutFabricatingAcks() {
        NbtCompound current = migrationNbt(RegionPersistentState.SCHEMA_VERSION, true);
        current.remove("disturbanceBus");

        RegionPersistentState state = RegionPersistentState.fromNbt(current);
        assertEquals(0, state.bus().pendingChunkCount());
        assertEquals(0L, state.bus().lostEnergy().regional);
        assertEquals(0L, state.bus().lostEnergy().local);
        assertEquals(1L, state.bus().nextSequence(new DisturbanceBus.Key(OVERWORLD, 0, 0)));
        assertEquals(0L, state.bus().ack(new DisturbanceBus.Key(OVERWORLD, 0, 0)).regionalThrough());
        assertEquals(0L, state.bus().ack(new DisturbanceBus.Key(OVERWORLD, 0, 0)).localThrough());
    }

    // ---------------------------------------------------------------------------------------------
    // Atomic save semantics and failure injection
    // ---------------------------------------------------------------------------------------------

    @Test
    void successfulSaveClearsDirtyAndReportsAtomicReplacement(@TempDir Path dir) throws Exception {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(new DisturbanceBus.Key(OVERWORLD, 0, 0), TICK,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        state.markMutated();
        assertTrue(state.isDirty());

        File target = dir.resolve("utd_region_state.dat").toFile();
        state.save(target);

        assertFalse(state.isDirty(), "a successful durable save may clear dirty");
        assertTrue(state.wasLastSaveAtomic());
        assertNull(state.lastSaveFailure());
        assertFalse(Files.exists(dir.resolve("utd_region_state.dat.tmp")));
        NbtCompound read = NbtIo.readCompressed(target.toPath(), NbtTagSizeTracker.ofUnlimitedBytes());
        assertTrue(read.getCompound("data").contains("disturbanceBus", NbtElement.COMPOUND_TYPE));
    }

    @Test
    void failedSaveRetainsDirtyAndIsRetryable(@TempDir Path dir) throws Exception {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(new DisturbanceBus.Key(OVERWORLD, 0, 0), TICK,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        state.markMutated();

        File target = dir.resolve("utd_region_state.dat").toFile();
        // A directory at the temporary path makes the write fail deterministically.
        Files.createDirectory(dir.resolve("utd_region_state.dat.tmp"));
        state.save(target);

        assertTrue(state.isDirty(), "a failed save must not clear the dirty flag");
        assertNotNull(state.lastSaveFailure());
        assertFalse(state.wasLastSaveAtomic());

        // Remove the obstruction and retry: the same state must now persist successfully.
        Files.delete(dir.resolve("utd_region_state.dat.tmp"));
        state.save(target);
        assertFalse(state.isDirty());
        assertTrue(state.wasLastSaveAtomic());
        assertNull(state.lastSaveFailure());
        assertTrue(Files.exists(target.toPath()));
    }

    @Test
    void unsupportedAtomicMoveFailsExplicitlyAndNeverClaimsAtomicCommit(@TempDir Path dir)
        throws Exception {
        RegionPersistentState state = RegionPersistentState.fromNbt(new NbtCompound());
        state.bus().accept(new DisturbanceBus.Key(OVERWORLD, 0, 0), TICK,
            DisturbanceInterpreter.EventType.MINING, 0.02, true);
        state.markMutated();

        File target = dir.resolve("utd_region_state.dat").toFile();
        Files.writeString(target.toPath(), "previous-complete-state");
        RegionPersistentState.forceAtomicMoveUnsupportedForTest = Boolean.TRUE;
        try {
            state.save(target);
        } finally {
            RegionPersistentState.forceAtomicMoveUnsupportedForTest = null;
        }

        assertTrue(state.isDirty(), "failed atomic replacement must keep the state retryable");
        assertFalse(state.wasLastSaveAtomic());
        assertNotNull(state.lastSaveFailure());
        assertTrue(state.lastSaveFailure().contains("atomic_move_unsupported"),
            state.lastSaveFailure());
        assertEquals("previous-complete-state", Files.readString(target.toPath()),
            "the previous complete file must not be replaced by a non-atomic fallback");
    }

    // ---------------------------------------------------------------------------------------------
    // Crash consistency from the last complete file
    // ---------------------------------------------------------------------------------------------

    @Test
    void crashBeforeSaveLeavesThePreviousCompleteSnapshotAuthoritative(@TempDir Path dir)
        throws Exception {
        RegionPersistentState saved = RegionPersistentState.fromNbt(new NbtCompound());
        saved.markMutated();
        File target = dir.resolve("utd_region_state.dat").toFile();
        saved.save(target);

        // Mutate only in memory: this is the crash window before the next complete save.
        DisturbanceBus.Key key = new DisturbanceBus.Key(OVERWORLD, 5, 5);
        saved.bus().accept(key, TICK, DisturbanceInterpreter.EventType.FIRE, 0.33, true);
        saved.bus().applyRegional(key, packet -> { });
        saved.bus().applyLocal(key, packet -> { });
        saved.bus().retire(key);
        saved.markMutated();

        RegionPersistentState recovered = reload(target);
        assertEquals(0, recovered.bus().pendingChunkCount(),
            "an event that was never durably saved must not reappear from thin air");
        assertEquals(0L, recovered.bus().retiredPacketCount());
        assertEquals(1L, recovered.bus().nextSequence(key),
            "the previous snapshot's sequence allocator remains authoritative");
    }

    @Test
    void crashAfterOneConsumerAckReplaysOnlyTheOtherConsumer(@TempDir Path dir) throws Exception {
        DisturbanceBus.Key key = new DisturbanceBus.Key(OVERWORLD, 5, 5);
        RegionPersistentState saved = RegionPersistentState.fromNbt(new NbtCompound());
        saved.bus().accept(key, TICK, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        saved.bus().accept(key, TICK + 1, DisturbanceInterpreter.EventType.FIRE, 0.33, true);
        saved.bus().applyRegional(key, packet -> { });
        saved.markMutated();

        File target = dir.resolve("utd_region_state.dat").toFile();
        saved.save(target);

        RegionPersistentState recovered = reload(target);
        assertEquals(2, recovered.bus().pendingCount(key));
        assertEquals(2L, recovered.bus().ack(key).regionalThrough());
        assertEquals(0L, recovered.bus().ack(key).localThrough());

        int[] regionalCalls = {0};
        int[] localCalls = {0};
        recovered.bus().applyRegional(key, packet -> regionalCalls[0]++);
        recovered.bus().applyLocal(key, packet -> localCalls[0]++);
        assertEquals(0, regionalCalls[0], "the durable regional ack suppresses replay");
        assertEquals(2, localCalls[0]);
        assertEquals(2, recovered.bus().retire(key));
    }

    @Test
    void crashAfterCompleteSaveRestoresNewSnapshot(@TempDir Path dir) throws Exception {
        DisturbanceBus.Key key = new DisturbanceBus.Key(OVERWORLD, 5, 5);
        RegionPersistentState saved = RegionPersistentState.fromNbt(new NbtCompound());
        saved.bus().accept(key, TICK, DisturbanceInterpreter.EventType.FORESTRY, 0.166, true);
        saved.bus().applyRegional(key, packet -> { });
        saved.bus().applyLocal(key, packet -> { });
        saved.bus().retire(key);
        saved.markMutated();

        File target = dir.resolve("utd_region_state.dat").toFile();
        saved.save(target);
        RegionPersistentState recovered = reload(target);

        assertEquals(0, recovered.bus().pendingCount(key));
        assertEquals(1L, recovered.bus().retiredPacketCount());
        assertEquals(0.166, recovered.bus().appliedEnergy(key).regional, 1e-9);
        assertEquals(0.166, recovered.bus().appliedEnergy(key).local, 1e-9);
        assertEquals(2L, recovered.bus().nextSequence(key));
        assertTrue(recovered.bus().energyInvariantHolds(), recovered.bus().describe());
    }

    @Test
    void busAcksAndConsumerStateShareOneAtomicCompound(@TempDir Path dir) throws Exception {
        DisturbanceBus.Key key = new DisturbanceBus.Key(OVERWORLD, 9, 9);
        RegionPersistentState state = RegionPersistentState.fromNbt(migrationNbt(2, true));
        state.bus().accept(key, TICK, DisturbanceInterpreter.EventType.MINING, 0.02, true);
        state.bus().applyLocal(key, packet -> { });
        state.markMutated();

        File target = dir.resolve("utd_region_state.dat").toFile();
        state.save(target);
        RegionPersistentState recovered = reload(target);

        // The local consumer state and its acknowledgement must come from the same file/snapshot.
        assertEquals(1L, recovered.bus().ack(key).localThrough());
        assertEquals(1, recovered.getLocalUnits().size());
        assertEquals(55L, recovered.getLocalUnits().get(0).getState()
            .succession().lastDisturbanceTick());
        assertEquals(0.3, recovered.getLocalUnits().get(0).getState()
            .succession().degradationProgress(), 1e-9);
        assertEquals(3, recovered.getRecords().get(0).getHistory().getTreesCut());
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------------------------

    private static RegionPersistentState reload(File target) throws Exception {
        NbtCompound envelope = NbtIo.readCompressed(target.toPath(),
            NbtTagSizeTracker.ofUnlimitedBytes());
        return RegionPersistentState.fromNbt(envelope.getCompound("data"));
    }

    /**
     * Build a historical-style compound. Version 1 has no succession and no local units; version 2
     * has both; neither has the schema-3 bus.
     */
    private static NbtCompound migrationNbt(int version, boolean spatial) {
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", version);
        root.putInt("nextIdentityId", 8);
        root.putInt("totalRegionsCreated", 1);

        NbtCompound record = new NbtCompound();
        record.putInt("identityId", 7);
        record.putString("world", OVERWORLD);
        record.putInt("age", 42);
        record.putDouble("maturity", 0.5);
        record.putString("state", "STRAINED");
        record.putInt("stress", 3);
        record.putLong("lastSeenTick", 9L);
        record.putLong("lastSeenEpochMs", 1_700_000_000_000L);
        record.putBoolean("live", true);

        NbtList chunks = new NbtList();
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 0);
        chunk.putInt("z", 0);
        chunks.add(chunk);
        record.put("chunks", chunks);

        NbtCompound history = new NbtCompound();
        history.putInt("treesCut", 3);
        history.putInt("blocksMined", 120);
        history.putInt("firesStarted", 1);
        history.putInt("structuresBuilt", 2);
        history.putInt("animalsKilled", 4);
        history.putInt("cropsHarvested", 5);
        history.putLong("age", 900L);
        record.put("history", history);

        if (spatial) {
            SuccessionState succession = new SuccessionState();
            succession.setDegradationProgress(0.4);
            succession.setLastDisturbanceTick(77L);
            record.put("succession", succession.toNbt());
        }

        NbtList regions = new NbtList();
        regions.add(record);
        root.put("regions", regions);

        if (spatial) {
            LocalEcologyState local = new LocalEcologyState();
            local.succession().setStage(SuccessionModel.Stage.DEGRADED);
            local.succession().setDegradationProgress(0.3);
            local.succession().setLastDisturbanceTick(55L);

            NbtCompound unit = new NbtCompound();
            unit.putString("world", OVERWORLD);
            unit.putInt("x", 0);
            unit.putInt("z", 0);
            unit.put("eco", local.toNbt());
            NbtList locals = new NbtList();
            locals.add(unit);
            root.put("localUnits", locals);
        }
        return root;
    }
}
