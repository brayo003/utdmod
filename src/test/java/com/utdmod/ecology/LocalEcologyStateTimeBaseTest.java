package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import net.minecraft.nbt.NbtCompound;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * AWE-6 clock-base persistence and migration.
 *
 * <p>The AWE-6 timestamp is Minecraft world simulation time, which survives a restart. A save
 * written before AWE-6 used the session-scoped tick counter; the two must not be compared, so the
 * legacy timestamp is cleared on load and a new baseline is established on first live use.
 */
class LocalEcologyStateTimeBaseTest {

    private static LocalEcologyState seeded() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 31L, 2, 7, EnvironmentContext.temperate());
        local.environment().setValues(0.10, 0.20, 0.08, 0.04, 0.55, 0.20, 0.28);
        local.succession().setSoilMaturity(0.31);
        local.succession().setLastSuccessionUpdate(444L);
        local.setLastUpdateTick(555L);
        local.setEnvironmentLastStepTick(666L);
        return local;
    }

    @Test
    void newUnitsUseTheWorldTimeBaseAndSerialiseIt() {
        LocalEcologyState local = new LocalEcologyState();
        assertTrue(local.usesWorldTimeBase());
        NbtCompound nbt = local.toNbt();
        assertTrue(nbt.contains("tbase"));
        assertEquals(1, nbt.getInt("tbase"));
    }

    @Test
    void worldTimeTimestampSurvivesRoundTripAndCopy() {
        LocalEcologyState local = seeded();
        LocalEcologyState restored = LocalEcologyState.fromNbt(local.toNbt());
        assertTrue(restored.usesWorldTimeBase());
        assertEquals(666L, restored.environmentLastStepTick());
        assertEquals(local.toString(), restored.toString());
        assertEquals(666L, local.copy().environmentLastStepTick());
    }

    @Test
    void legacySaveWithoutClockMarkerMigratesToANewBaseline() {
        LocalEcologyState local = seeded();
        NbtCompound legacy = local.toNbt();
        legacy.remove("tbase");

        LocalEcologyState restored = LocalEcologyState.fromNbt(legacy);
        assertTrue(restored.usesWorldTimeBase(), "the loaded unit is migrated forward");
        assertEquals(0L, restored.environmentLastStepTick(),
            "a session-counter timestamp is never compared with world time");
        // The ecological state itself is not discarded.
        assertEquals(local.succession().soilMaturity(), restored.succession().soilMaturity(), 0.0);
        assertEquals(local.lastUpdateTick(), restored.lastUpdateTick());
        assertTrue(restored.environment().isInitialized());
    }

    @Test
    void resetReturnsToTheWorldTimeBaseAndClearsTheTimestamp() {
        LocalEcologyState local = seeded();
        local.reset();
        assertTrue(local.usesWorldTimeBase());
        assertEquals(0L, local.environmentLastStepTick());
        assertFalse(local.environment().isInitialized());
    }

    @Test
    void emptyCompoundIsAHealthyUninitializedUnit() {
        LocalEcologyState empty = LocalEcologyState.fromNbt(new NbtCompound());
        assertTrue(empty.usesWorldTimeBase());
        assertEquals(0L, empty.environmentLastStepTick());
        assertFalse(empty.environment().isInitialized());
    }
}
