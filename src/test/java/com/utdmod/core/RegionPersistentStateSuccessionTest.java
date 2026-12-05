package com.utdmod.core;

import com.utdmod.ecology.SuccessionModel;
import com.utdmod.ecology.SuccessionState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.utdmod.ecology.SuccessionModel.Stage;

/**
 * Integration tests for progressive-succession persistence inside {@link RegionPersistentState}.
 *
 * <p>Verifies that the schema-2 succession compound survives a save/load round trip, that a
 * schema-1 record without succession migrates to a healthy default, and that the serialised form
 * remains byte-stable. These complement, and do not modify, the existing NBT contract tests.
 */
class RegionPersistentStateSuccessionTest {

    @Test
    void schemaVersionIsThree() {
        assertEquals(3, RegionPersistentState.SCHEMA_VERSION);
    }

    @Test
    void successionSurvivesSaveLoadRoundTrip() {
        SuccessionState progression = new SuccessionState();
        progression.setStage(Stage.ESTABLISHED_RECOVERY);
        progression.setDegradationProgress(1.5);
        progression.setRecoveryProgress(2.25);
        progression.setGroundDisturbance(0.3);
        progression.setVegetationCondition(0.65);
        progression.setRegenerationPotential(0.8);
        progression.setEcologicalStability(0.7);
        progression.setLastSuccessionUpdate(12345L);

        NbtCompound root = stateNbt(2, recordWithSuccession(11, progression));

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);
        assertEquals(1, restored.getRecords().size());
        SuccessionState loaded = restored.getRecords().get(0).getSuccession();
        assertNotNull(loaded);
        assertEquals(progression.toString(), loaded.toString());
    }

    @Test
    void v1RecordWithoutSuccessionMigratesToHealthyDefault() {
        // Simulates a record written before succession existed: schema 1, no "succession" key.
        NbtCompound record = recordWithSuccession(5, null);
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", 1);
        root.putInt("nextIdentityId", 6);
        NbtList list = new NbtList();
        list.add(record);
        root.put("regions", list);

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);
        assertEquals(1, restored.getRecords().size());
        SuccessionState loaded = restored.getRecords().get(0).getSuccession();
        assertNotNull(loaded, "a pre-succession record must still expose a usable succession state");
        assertEquals(Stage.HEALTHY, loaded.stage());
        assertEquals(0.0, loaded.degradationProgress(), 1e-12);
        assertEquals(1.0, loaded.vegetationCondition(), 1e-12);
    }

    @Test
    void invalidSuccessionCompoundIsClampedNotTrusted() {
        NbtCompound malicious = new NbtCompound();
        malicious.putString("stage", "NOT_A_STAGE");
        malicious.putDouble("degrade", 1e9);
        malicious.putDouble("veg", -50.0);

        NbtCompound record = recordWithSuccession(3, null);
        record.put("succession", malicious);
        RegionPersistentState restored = RegionPersistentState.fromNbt(stateNbt(4, record));

        SuccessionState loaded = restored.getRecords().get(0).getSuccession();
        assertEquals(SuccessionModel.MAX_PROGRESS, loaded.degradationProgress(), 1e-12);
        assertEquals(0.0, loaded.vegetationCondition(), 1e-12);
        assertTrue(loaded.stage().isDegradation());
    }

    @Test
    void successionRoundTripIsByteStable() {
        SuccessionState progression = new SuccessionState();
        progression.setStage(Stage.SEVERELY_DEGRADED);
        progression.setDegradationProgress(3.1);
        progression.setGroundDisturbance(0.9);
        progression.setVegetationCondition(0.05);

        RegionPersistentState current =
            RegionPersistentState.fromNbt(stateNbt(2, recordWithSuccession(7, progression)));
        NbtCompound previous = current.writeNbt(new NbtCompound());
        for (int cycle = 0; cycle < 20; cycle++) {
            current = RegionPersistentState.fromNbt(current.writeNbt(new NbtCompound()));
            NbtCompound next = current.writeNbt(new NbtCompound());
            assertEquals(previous, next, "cycle " + cycle + " must be byte-stable");
            previous = next;
        }
        assertEquals(Stage.SEVERELY_DEGRADED, current.getRecords().get(0).getSuccession().stage());
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------------------------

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

    /**
     * A minimal valid region record. When {@code succession} is non-null its compound is emitted;
     * when null the key is omitted, reproducing a pre-succession (schema 1) record.
     */
    private static NbtCompound recordWithSuccession(int identityId, SuccessionState succession) {
        NbtCompound nbt = new NbtCompound();
        nbt.putInt("identityId", identityId);
        nbt.putString("world", "minecraft:overworld");
        nbt.putInt("age", 12);
        nbt.putDouble("maturity", 0.2);
        nbt.putString("state", "GROWING");
        nbt.putString("previousState", "GROWING");
        nbt.putInt("stress", 0);
        nbt.putLong("lowTensionTicks", 0L);
        nbt.putLong("lastSeenTick", 1L);
        nbt.putLong("lastSeenEpochMs", 0L);
        nbt.putBoolean("live", true);

        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 0);
        chunk.putInt("z", 0);
        NbtList chunks = new NbtList();
        chunks.add(chunk);
        nbt.put("chunks", chunks);

        NbtCompound history = new NbtCompound();
        history.putInt("treesCut", 0);
        history.putInt("blocksMined", 0);
        history.putInt("firesStarted", 0);
        history.putInt("structuresBuilt", 0);
        history.putInt("animalsKilled", 0);
        history.putInt("cropsHarvested", 0);
        history.putLong("age", 0L);
        nbt.put("history", history);

        if (succession != null) {
            nbt.put("succession", succession.toNbt());
        }
        return nbt;
    }
}
