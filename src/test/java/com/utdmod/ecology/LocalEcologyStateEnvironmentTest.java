package com.utdmod.ecology;

import com.utdmod.environment.EnvironmentContext;
import com.utdmod.environment.EnvironmentalInitialization;
import com.utdmod.environment.EnvironmentalState;
import net.minecraft.nbt.NbtCompound;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * AWE-1 integration: the environmental process state is owned by the existing local ecological unit,
 * so it must survive copy and NBT persistence and must migrate an older save that has no environment
 * compound.
 */
class LocalEcologyStateEnvironmentTest {

    @Test
    void environmentIsPartOfTheLocalUnitAndStartsUninitialized() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalState environment = local.environment();
        assertFalse(environment.isInitialized());
    }

    @Test
    void environmentSurvivesCopy() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 11L, 2, 4, EnvironmentContext.fertile());
        local.environment().setValues(0.11, 0.22, 0.06, 0.03, 0.61, 0.34, 0.21);

        LocalEcologyState copy = local.copy();
        assertArrayEquals(local.environment().toArray(), copy.environment().toArray(), 0.0);
        assertTrue(copy.environment().isInitialized());

        // Independence: mutating the copy must not affect the original.
        copy.environment().setValues(0.9, 0.05, 0.02, 0.01, 0.2, 0.2, 0.2);
        assertEquals(0.11, local.environment().pioneer(), 1e-12);
    }

    @Test
    void resetClearsTheEnvironment() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 11L, 2, 4, EnvironmentContext.fertile());
        local.reset();
        assertFalse(local.environment().isInitialized());
        assertEquals(0.0, local.environment().totalCover(), 0.0);
    }

    @Test
    void nbtRoundTripPreservesEnvironment() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 11L, 2, 4, EnvironmentContext.fertile());
        local.environment().setValues(0.11, 0.22, 0.06, 0.03, 0.61, 0.34, 0.21);

        LocalEcologyState restored = LocalEcologyState.fromNbt(local.toNbt());
        assertTrue(restored.environment().isInitialized());
        assertArrayEquals(local.environment().toArray(), restored.environment().toArray(), 0.0);
    }

    @Test
    void legacyUnitWithoutEnvironmentLoadsUninitializedAndSeedsOnFirstUse() {
        // A save written before AWE-1 has a succession compound but no "env" compound.
        LocalEcologyState legacy = LocalEcologyState.fromNbt(new NbtCompound());
        assertFalse(legacy.environment().isInitialized());

        assertTrue(EnvironmentalInitialization.ensureInitialized(
            legacy.environment(), 11L, 2, 4, EnvironmentContext.temperate()));
        assertTrue(legacy.environment().isInitialized());
        assertTrue(legacy.environment().isValid());
    }

    @Test
    void environmentStepTickSurvivesCopyAndNbt() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 11L, 2, 4, EnvironmentContext.fertile());
        local.setEnvironmentLastStepTick(12345L);

        assertEquals(12345L, local.copy().environmentLastStepTick());
        assertEquals(12345L, LocalEcologyState.fromNbt(local.toNbt()).environmentLastStepTick());

        local.reset();
        assertEquals(0L, local.environmentLastStepTick());
    }

    @Test
    void environmentDoesNotAlterSuccessionDefaults() {
        LocalEcologyState local = new LocalEcologyState();
        EnvironmentalInitialization.ensureInitialized(
            local.environment(), 11L, 2, 4, EnvironmentContext.fertile());
        // AWE-1 seeds environment only. Succession stays at its existing healthy default and no
        // block placement is implied.
        assertEquals(SuccessionModel.Stage.HEALTHY, local.succession().stage());
        assertEquals(0.0, local.succession().degradationProgress(), 0.0);
        assertEquals(0.0, local.localDisturbance(), 0.0);
    }
}
