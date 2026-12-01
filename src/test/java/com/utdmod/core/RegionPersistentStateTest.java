package com.utdmod.core;

import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtList;
import net.minecraft.nbt.NbtTagSizeTracker;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.World;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * NBT contract tests for {@link RegionPersistentState}.
 *
 * <p>These tests exercise the real serialization/migration code. They do <b>not</b> prove that a
 * running server restores regional identity: {@code RegionManager.ensureHydrated} needs a live
 * {@code MinecraftServer}, and that path is validated in the disposable Fabric server stage.
 *
 * <p>The tests cover the headless-testable half of the Phase 9 regional requirement: schema
 * round-trip, age/state/identity/membership/history preservation, allocator continuity,
 * duplicate/malformed/future data handling, legacy migration, retention, and drift-free
 * repeated save/load.
 */
class RegionPersistentStateTest {

    @org.junit.jupiter.api.BeforeAll
    static void initGameVersion() {
        // NbtHelper.putDataVersion reads the running game version; standalone tests must set it.
        net.minecraft.SharedConstants.createGameVersion();
    }

    private static final long NOW = 1_700_000_000_000L;

    // -----------------------------------------------------------------------
    // Round-trip
    // -----------------------------------------------------------------------

    @Test
    void saveAndReloadPreservesIdentityAgeStateMembershipAndHistory() {
        NbtCompound root = stateNbt(7,
            record(42, "minecraft:overworld", 955, 0.37, "STRAINED",
                history(3, 120, 1, 2, 4, 5, 900),
                6, 55L, "GROWING", 1234L, NOW, true));

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);
        List<RegionPersistentState.RegionRecord> records = restored.getRecords();

        assertEquals(1, records.size());
        RegionPersistentState.RegionRecord record = records.get(0);
        assertEquals(42, record.getIdentityId());
        assertEquals(World.OVERWORLD, record.getWorldKey());
        assertEquals(955, record.getAge(), "Region age must survive reload (Phase 8: 955 → 5)");
        assertEquals(0.37, record.getMaturity(), 1e-12);
        assertEquals("STRAINED", record.getState());
        assertEquals(6, record.getStress());
        assertEquals(55L, record.getLowTensionTicks());
        assertEquals("GROWING", record.getPreviousState());
        assertEquals(1, record.getChunks().size());
        assertTrue(record.getChunks().contains(new ChunkPos(3, -4)));

        assertEquals(3, record.getHistory().getTreesCut());
        assertEquals(120, record.getHistory().getBlocksMined());
        assertEquals(1, record.getHistory().getFiresStarted());
        assertEquals(2, record.getHistory().getStructuresBuilt());
        assertEquals(4, record.getHistory().getAnimalsKilled());
        assertEquals(5, record.getHistory().getCropsHarvested());
        assertEquals(900L, record.getHistory().getAge());
    }

    @Test
    void multipleRegionsKeepIndependentIdentitiesAndMembership() {
        NbtCompound root = stateNbt(11,
            record(1, "minecraft:overworld", 10, 0.1, "GROWING", history(), 0, 0L, "", 1L, NOW, true),
            record(2, "minecraft:overworld", 20, 0.2, "DORMANT", history(), 0, 0L, "", 2L, NOW, true),
            record(3, "minecraft:the_nether", 30, 0.3, "FRACTURED", history(), 0, 0L, "", 3L, NOW, true));

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);
        assertEquals(3, restored.getRecords().size());
        assertEquals(List.of(1, 2, 3),
            restored.getRecords().stream().map(RegionPersistentState.RegionRecord::getIdentityId).toList());
        assertEquals(World.NETHER, restored.getRecords().get(2).getWorldKey());
    }

    // -----------------------------------------------------------------------
    // Allocator continuity
    // -----------------------------------------------------------------------

    @Test
    void allocatorContinuesAboveHighestRestoredIdentity() {
        // Deliberately inconsistent allocator on disk; the loader must never hand out a live id.
        NbtCompound root = stateNbt(2,
            record(5, "minecraft:overworld", 1, 0.0, "GROWING", history(), 0, 0L, "", 1L, NOW, true),
            record(19, "minecraft:overworld", 1, 0.0, "GROWING", history(), 0, 0L, "", 1L, NOW, true));

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);

        assertEquals(20, restored.getNextIdentityId(),
            "Allocator must be advanced past the highest restored identity");
    }

    @Test
    void totalRegionsCreatedSurvivesReload() {
        NbtCompound root = stateNbt(4, record(1, "minecraft:overworld", 1, 0.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true));
        root.putInt("totalRegionsCreated", 77);

        assertEquals(77, RegionPersistentState.fromNbt(root).getTotalRegionsCreated());
    }

    // -----------------------------------------------------------------------
    // Migration and missing data
    // -----------------------------------------------------------------------

    @Test
    void absentStateFileYieldsEmptyDefaults() {
        RegionPersistentState empty = RegionPersistentState.fromNbt(new NbtCompound());

        assertEquals(0, empty.getRecords().size());
        assertEquals(1, empty.getNextIdentityId());
        assertEquals(0, empty.getTotalRegionsCreated());
        assertEquals(0, empty.getQuarantinedRecordCount());
    }

    @Test
    void legacyStateWithoutSchemaVersionStillLoads() {
        NbtCompound legacy = record(8, "minecraft:overworld", 4, 0.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true);
        NbtCompound root = new NbtCompound();
        NbtList list = new NbtList();
        list.add(legacy);
        root.put("regions", list);
        root.putInt("nextIdentityId", 9);

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);

        assertEquals(1, restored.getRecords().size());
        assertEquals(8, restored.getRecords().get(0).getIdentityId());
        assertEquals(0, restored.getQuarantinedRecordCount(),
            "A versionless legacy record is a v1 record, not corruption");
    }

    @Test
    void unsupportedFutureSchemaIsQuarantinedAndReEmitted() {
        NbtCompound root = stateNbt(1,
            record(3, "minecraft:overworld", 1, 0.0, "GROWING", history(), 0, 0L, "", 1L, NOW, true));
        root.putInt("schemaVersion", RegionPersistentState.SCHEMA_VERSION + 100);

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);

        assertEquals(0, restored.getRecords().size(), "Future records must not be interpreted");
        assertEquals(1, restored.getQuarantinedRecordCount());

        NbtCompound rewritten = restored.writeNbt(new NbtCompound());
        assertEquals(1, rewritten.getList("regions", NbtElement.COMPOUND_TYPE).size(),
            "Quarantined data must be preserved on the next save");
        assertEquals(RegionPersistentState.SCHEMA_VERSION + 100,
            rewritten.getInt("schemaVersion"),
            "A downgrade must not re-label quarantined future records as current");
    }

    @Test
    void atomicSaveWritesCompleteFileAndReplacesExistingTarget(@org.junit.jupiter.api.io.TempDir java.nio.file.Path dir)
        throws Exception {
        NbtCompound root = stateNbt(9,
            record(4, "minecraft:overworld", 123, 0.456, "STRAINED",
                history(1, 2, 3, 4, 5, 6, 123), 7, 89L, "GROWING", 55L, NOW, true));
        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        state.setDirty(true);

        java.io.File target = dir.resolve("utd_region_state.dat").toFile();
        java.nio.file.Files.writeString(target.toPath(), "not a valid gzip stream");
        state.save(target);

        assertTrue(target.length() > 0);
        NbtCompound read = NbtIo.readCompressed(target.toPath(), NbtTagSizeTracker.ofUnlimitedBytes());
        assertTrue(read.contains("data", NbtElement.COMPOUND_TYPE),
            "Atomic save must produce a normal PersistentState envelope");
        assertEquals(4, read.getCompound("data").getList("regions", NbtElement.COMPOUND_TYPE)
            .getCompound(0).getInt("identityId"));
        assertFalse(java.nio.file.Files.exists(
            target.toPath().resolveSibling("utd_region_state.dat.tmp")),
            "The temporary file must be moved, not left behind");
    }

    @Test
    void failedTemporaryWriteLeavesExistingTargetIntact(
            @org.junit.jupiter.api.io.TempDir java.nio.file.Path dir) throws Exception {
        NbtCompound root = stateNbt(9,
            record(4, "minecraft:overworld", 123, 0.456, "STRAINED", history(), 0, 0L, "", 1L, NOW, true));
        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        state.setDirty(true);

        java.io.File target = dir.resolve("utd_region_state.dat").toFile();
        java.nio.file.Files.writeString(target.toPath(), "previous-complete-state");
        // Make the temporary path un-writable (a directory cannot be opened as a file). The
        // existing target must survive the failed save byte-for-byte.
        java.nio.file.Files.createDirectory(dir.resolve("utd_region_state.dat.tmp"));

        state.save(target);

        assertEquals("previous-complete-state",
            java.nio.file.Files.readString(target.toPath()),
            "A failed temporary write must not truncate the last complete state file");
    }

    @Test
    void malformedRecordIsQuarantinedNotGuessed() {
        NbtCompound missingIdentity = record(1, "minecraft:overworld", 1, 0.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true);
        missingIdentity.remove("identityId");

        NbtCompound badWorld = record(2, "not a valid id ::", 1, 0.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true);

        NbtCompound negativeIdentity = record(-5, "minecraft:overworld", 1, 0.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true);

        NbtCompound root = stateNbt(1, missingIdentity, badWorld, negativeIdentity);
        RegionPersistentState restored = RegionPersistentState.fromNbt(root);

        assertEquals(0, restored.getRecords().size());
        assertEquals(3, restored.getQuarantinedRecordCount());
    }

    @Test
    void invalidMembershipQuarantinesWholeRecord() {
        NbtCompound brokenChunk = record(4, "minecraft:overworld", 1, 0.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true);
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 2); // z missing
        NbtList chunks = new NbtList();
        chunks.add(chunk);
        brokenChunk.put("chunks", chunks);

        RegionPersistentState restored = RegionPersistentState.fromNbt(stateNbt(1, brokenChunk));

        assertEquals(0, restored.getRecords().size());
        assertEquals(1, restored.getQuarantinedRecordCount(),
            "A record with invalid chunk membership must not be partially restored");
    }

    @Test
    void duplicateIdentityCollapsesDeterministically() {
        NbtCompound first = record(6, "minecraft:overworld", 10, 0.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true);
        NbtCompound second = record(6, "minecraft:overworld", 99, 0.0, "DORMANT",
            history(), 0, 0L, "", 2L, NOW, true);

        RegionPersistentState restored = RegionPersistentState.fromNbt(stateNbt(7, first, second));

        assertEquals(1, restored.getRecords().size(), "One stable identity, one record");
        assertEquals(99, restored.getRecords().get(0).getAge());
    }

    @Test
    void negativeAndNonFiniteValuesAreClampedToSafeDefaults() {
        NbtCompound raw = record(7, "minecraft:overworld", -3, -1.0, "GROWING",
            history(), 0, 0L, "", 1L, NOW, true);
        RegionPersistentState restored = RegionPersistentState.fromNbt(stateNbt(1, raw));

        RegionPersistentState.RegionRecord record = restored.getRecords().get(0);
        assertEquals(1, record.getAge(), "Age is never below 1");
        assertEquals(0.0, record.getMaturity(), 0.0, "Maturity is never negative");
    }

    // -----------------------------------------------------------------------
    // Retention
    // -----------------------------------------------------------------------

    @Test
    void temporarilyAbsentIdentityIsRetainedWithinGraceWindow() {
        NbtCompound root = stateNbt(2, record(1, "minecraft:overworld", 5, 0.0, "GROWING",
            history(2, 0, 0, 0, 0, 0, 5), 0, 0L, "", 1L, NOW - 60_000L, true));

        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        state.capture(null, NOW); // no live regions in this process

        assertEquals(1, state.getRecords().size(),
            "An unloaded (not destroyed) region keeps its record inside the grace window");
        assertFalse(state.getRecords().get(0).isLive());
        assertEquals(2, state.getRecords().get(0).getHistory().getTreesCut(),
            "Retained records keep their history");
    }

    @Test
    void recordOlderThanGraceWindowIsPruned() {
        NbtCompound root = stateNbt(2, record(1, "minecraft:overworld", 5, 0.0, "GROWING",
            history(), 0, 0L, "", 1L,
            NOW - RegionPersistentState.RETENTION_GRACE_MS - 1_000L, true));

        RegionPersistentState state = RegionPersistentState.fromNbt(root);
        state.capture(null, NOW);

        assertEquals(0, state.getRecords().size(),
            "Genuinely retired identities are eventually pruned so the file stays bounded");
    }

    @Test
    void repeatedSaveLoadCyclesDoNotDrift() {
        NbtCompound root = stateNbt(9,
            record(4, "minecraft:overworld", 123, 0.456, "STRAINED",
                history(1, 2, 3, 4, 5, 6, 123), 7, 89L, "GROWING", 55L, NOW, true));

        RegionPersistentState current = RegionPersistentState.fromNbt(root);
        NbtCompound previous = current.writeNbt(new NbtCompound());

        for (int cycle = 0; cycle < 25; cycle++) {
            current = RegionPersistentState.fromNbt(current.writeNbt(new NbtCompound()));
            NbtCompound next = current.writeNbt(new NbtCompound());
            assertEquals(previous, next, "Save/load cycle " + cycle + " must be byte-stable");
            previous = next;
        }

        assertEquals(123, current.getRecords().get(0).getAge());
        assertEquals(9, current.getNextIdentityId());
    }

    // -----------------------------------------------------------------------
    // Helpers
    // -----------------------------------------------------------------------

    private static NbtCompound stateNbt(int nextIdentityId, NbtCompound... records) {
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", RegionPersistentState.SCHEMA_VERSION);
        root.putInt("nextIdentityId", nextIdentityId);
        root.putInt("totalRegionsCreated", records.length);
        NbtList list = new NbtList();
        for (NbtCompound record : records) {
            list.add(record);
        }
        root.put("regions", list);
        return root;
    }

    private static NbtCompound record(int identityId, String world, int age, double maturity,
                                       String state, NbtCompound history, int stress,
                                       long lowTension, String previousState,
                                       long lastSeenTick, long lastSeenEpochMs, boolean live) {
        NbtCompound nbt = new NbtCompound();
        nbt.putInt("identityId", identityId);
        nbt.putString("world", world);
        nbt.putInt("age", age);
        nbt.putDouble("maturity", maturity);
        nbt.putString("state", state);
        nbt.putString("previousState", previousState);
        nbt.putInt("stress", stress);
        nbt.putLong("lowTensionTicks", lowTension);
        nbt.putLong("lastSeenTick", lastSeenTick);
        nbt.putLong("lastSeenEpochMs", lastSeenEpochMs);
        nbt.putBoolean("live", live);
        nbt.put("history", history);

        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 3);
        chunk.putInt("z", -4);
        NbtList chunks = new NbtList();
        chunks.add(chunk);
        nbt.put("chunks", chunks);
        return nbt;
    }

    private static NbtCompound history() {
        return history(0, 0, 0, 0, 0, 0, 0);
    }

    private static NbtCompound history(int treesCut, int blocksMined, int firesStarted,
                                       int structuresBuilt, int animalsKilled, int cropsHarvested,
                                       long age) {
        NbtCompound nbt = new NbtCompound();
        nbt.putInt("treesCut", treesCut);
        nbt.putInt("blocksMined", blocksMined);
        nbt.putInt("firesStarted", firesStarted);
        nbt.putInt("structuresBuilt", structuresBuilt);
        nbt.putInt("animalsKilled", animalsKilled);
        nbt.putInt("cropsHarvested", cropsHarvested);
        nbt.putLong("age", age);
        return nbt;
    }
}
