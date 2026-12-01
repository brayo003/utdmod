package com.utdmod.core;

import com.utdmod.ecology.DisturbanceInterpreter;
import com.utdmod.ecology.LocalEcologyState;
import com.utdmod.ecology.SuccessionModel;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Integration tests for chunk-local ecological unit persistence inside
 * {@link RegionPersistentState}.
 *
 * <p>Verifies that the additive top-level {@code localUnits} list survives a save/load round trip
 * (including split/merge-style place-based keying), migrates by absence for a pre-spatial save,
 * stays bounded, and is clamped rather than trusted on load. These complement, and do not modify,
 * the existing NBT contract tests.
 */
class RegionPersistentStateLocalEcologyTest {

    @Test
    void schemaRemainsTwoBecauseLocalUnitsAreAdditive() {
        assertEquals(2, RegionPersistentState.SCHEMA_VERSION);
    }

    @Test
    void localUnitsSurviveSaveLoadRoundTrip() {
        LocalEcologyState eco = new LocalEcologyState();
        eco.succession().setStage(SuccessionModel.Stage.DEGRADED);
        eco.succession().setDegradationProgress(2.4);
        eco.succession().setVegetationCondition(0.3);
        eco.addDisturbance(0.5, DisturbanceInterpreter.EventType.FORESTRY);
        eco.setLastUpdateTick(777L);

        RegionPersistentState restored = RegionPersistentState.fromNbt(
            stateNbt(localUnit("minecraft:overworld", 4, -9, eco)));

        assertEquals(1, restored.getLocalUnitCount());
        RegionPersistentState.LocalUnitRecord unit = restored.getLocalUnits().get(0);
        assertEquals(4, unit.getX());
        assertEquals(-9, unit.getZ());
        assertEquals("minecraft:overworld", unit.getWorldKey().getValue().toString());
        assertEquals(eco.toString(), unit.getState().toString());
        assertEquals(DisturbanceInterpreter.EventType.FORESTRY, unit.getState().dominantType());
    }

    @Test
    void localUnitsRoundTripIsByteStable() {
        LocalEcologyState eco = new LocalEcologyState();
        eco.succession().setStage(SuccessionModel.Stage.FRACTURED);
        eco.succession().setDegradationProgress(4.0);
        eco.addDisturbance(1.0, DisturbanceInterpreter.EventType.FIRE);
        eco.setLastUpdateTick(12L);

        RegionPersistentState current =
            RegionPersistentState.fromNbt(stateNbt(localUnit("minecraft:overworld", 1, 2, eco)));
        NbtCompound previous = current.writeNbt(new NbtCompound());
        for (int cycle = 0; cycle < 10; cycle++) {
            current = RegionPersistentState.fromNbt(current.writeNbt(new NbtCompound()));
            NbtCompound next = current.writeNbt(new NbtCompound());
            assertEquals(previous, next, "cycle " + cycle + " must be byte-stable");
            previous = next;
        }
        assertEquals(1, current.getLocalUnitCount());
    }

    @Test
    void preSpatialSaveMigratesByAbsence() {
        // A schema-2 file written before the spatial layer: regions present, no localUnits key.
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", 2);
        root.putInt("nextIdentityId", 1);
        root.put("regions", new NbtList());

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);
        assertEquals(0, restored.getLocalUnitCount());
        assertTrue(restored.getLocalUnits().isEmpty());
    }

    @Test
    void localUnitsAreIndependentOfRegionIdentityAcrossSplitAndMerge() {
        // Two units in the same world, addressed purely by chunk position. No region identity is
        // involved, so a region split/merge cannot relocate or drop a unit.
        NbtCompound root = stateNbt(
            localUnit("minecraft:overworld", 0, 0, disturbed(2.0)),
            localUnit("minecraft:overworld", 1, 0, disturbed(3.0)),
            localUnit("minecraft:the_nether", 0, 0, disturbed(1.0)));

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);
        assertEquals(3, restored.getLocalUnitCount());

        // Deterministic order: world name, then x, then z.
        assertEquals("minecraft:overworld", restored.getLocalUnits().get(0).getWorldKey().getValue().toString());
        assertEquals("minecraft:the_nether", restored.getLocalUnits().get(2).getWorldKey().getValue().toString());
    }

    @Test
    void freshlyCreatedUnitLoadsAsHealthyWhenCompoundIsEmpty() {
        NbtCompound unit = new NbtCompound();
        unit.putString("world", "minecraft:overworld");
        unit.putInt("x", 7);
        unit.putInt("z", 7);
        // Deliberately no "eco" compound.
        RegionPersistentState restored = RegionPersistentState.fromNbt(stateNbt(unit));

        assertEquals(1, restored.getLocalUnitCount());
        LocalEcologyState state = restored.getLocalUnits().get(0).getState();
        assertEquals(SuccessionModel.Stage.HEALTHY, state.succession().stage());
        assertNull(state.dominantType());
    }

    @Test
    void malformedLocalUnitsAreSkippedNotTrusted() {
        NbtCompound missingWorld = new NbtCompound();
        missingWorld.putInt("x", 1);
        missingWorld.putInt("z", 1);
        NbtCompound badWorld = new NbtCompound();
        badWorld.putString("world", "not a valid id!!");
        badWorld.putInt("x", 2);
        badWorld.putInt("z", 2);

        RegionPersistentState restored = RegionPersistentState.fromNbt(
            stateNbt(missingWorld, badWorld, localUnit("minecraft:overworld", 3, 3, new LocalEcologyState())));
        assertEquals(1, restored.getLocalUnitCount(), "only the well-formed unit is retained");
        assertEquals(3, restored.getLocalUnits().get(0).getX());
    }

    @Test
    void localUnitCountIsBoundedOnLoad() {
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", 2);
        root.putInt("nextIdentityId", 1);
        root.put("regions", new NbtList());
        NbtList units = new NbtList();
        int overflow = RegionPersistentState.MAX_LOCAL_UNITS + 5;
        for (int i = 0; i < overflow; i++) {
            units.add(localUnit("minecraft:overworld", i, 0, new LocalEcologyState()));
        }
        root.put("localUnits", units);

        RegionPersistentState restored = RegionPersistentState.fromNbt(root);
        assertEquals(RegionPersistentState.MAX_LOCAL_UNITS, restored.getLocalUnitCount(),
            "the persisted local layer must stay bounded regardless of file contents");
    }

    // ---------------------------------------------------------------------------------------------
    // Helpers
    // ---------------------------------------------------------------------------------------------

    private static LocalEcologyState disturbed(double progress) {
        LocalEcologyState local = new LocalEcologyState();
        local.succession().setDegradationProgress(progress);
        local.succession().setStage(SuccessionModel.degradationStageFor(progress));
        return local;
    }

    private static NbtCompound localUnit(String world, int x, int z, LocalEcologyState state) {
        NbtCompound nbt = new NbtCompound();
        nbt.putString("world", world);
        nbt.putInt("x", x);
        nbt.putInt("z", z);
        nbt.put("eco", state.toNbt());
        return nbt;
    }

    private static NbtCompound stateNbt(NbtCompound... units) {
        NbtCompound root = new NbtCompound();
        root.putInt("schemaVersion", RegionPersistentState.SCHEMA_VERSION);
        root.putInt("nextIdentityId", 1);
        root.putInt("totalRegionsCreated", 0);
        root.put("regions", new NbtList());
        NbtList localList = new NbtList();
        for (NbtCompound unit : units) {
            localList.add(unit);
        }
        root.put("localUnits", localList);
        return root;
    }
}
