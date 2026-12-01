package com.utdmod.environment;

import net.minecraft.nbt.NbtCompound;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Bounds, cover invariant, copy/reset semantics and tolerant NBT persistence. */
class EnvironmentalStateTest {

    @Test
    void freshStateIsUninitializedZero() {
        EnvironmentalState state = new EnvironmentalState();
        assertFalse(state.isInitialized());
        for (double value : state.toArray()) {
            assertEquals(0.0, value, 0.0);
        }
        assertEquals(0.0, state.totalCover(), 0.0);
    }

    @Test
    void setValuesClampsAndMarksInitialized() {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(-1.0, 2.0, 0.3, 0.4, 5.0, -2.0, 0.6);
        assertTrue(state.isInitialized());
        assertTrue(state.isValid());
        // Each value is clamped to [0,1] first, then the cover partition scales P+G+Hs+V to 1.
        assertEquals(0.0, state.pioneer(), 0.0);
        assertTrue(state.grass() > state.shrub());
        assertTrue(state.tree() > state.shrub());
        assertEquals(1.0, state.totalCover(), 1e-12);
        assertEquals(1.0, state.nutrients(), 0.0);
        assertEquals(0.0, state.litter(), 0.0);
    }

    @Test
    void coverPartitionIsEnforcedByScaling() {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(1.0, 1.0, 1.0, 1.0, 0.5, 0.5, 0.5);
        assertEquals(1.0, state.totalCover(), 1e-12);
        assertEquals(0.25, state.pioneer(), 1e-12);
        assertEquals(0.25, state.grass(), 1e-12);
        assertEquals(0.25, state.shrub(), 1e-12);
        assertEquals(0.25, state.tree(), 1e-12);
        assertTrue(state.isValid());
    }

    @Test
    void copyIsIndependent() {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(0.1, 0.2, 0.05, 0.01, 0.6, 0.3, 0.2);
        EnvironmentalState copy = state.copy();
        assertNotSame(state, copy);
        assertEquals(state.toString(), copy.toString());
        copy.reset();
        assertTrue(state.isInitialized());
        assertEquals(0.1, state.pioneer(), 0.0);
        assertFalse(copy.isInitialized());
    }

    @Test
    void resetClearsTheInitializedFlag() {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(0.1, 0.2, 0.05, 0.01, 0.6, 0.3, 0.2);
        state.reset();
        assertFalse(state.isInitialized());
        assertEquals(0.0, state.totalCover(), 0.0);
    }

    @Test
    void nbtRoundTripPreservesEveryField() {
        EnvironmentalState state = new EnvironmentalState();
        state.setValues(0.11, 0.22, 0.06, 0.03, 0.61, 0.34, 0.21);
        EnvironmentalState restored = EnvironmentalState.fromNbt(state.toNbt());
        assertTrue(restored.isInitialized());
        assertTrue(restored.isValid());
        assertEquals(state.toString(), restored.toString());
    }

    @Test
    void emptyOrNullNbtLoadsUninitialized() {
        assertFalse(EnvironmentalState.fromNbt(new NbtCompound()).isInitialized());
        assertFalse(EnvironmentalState.fromNbt(null).isInitialized());
    }

    @Test
    void legacySaveWithoutEnvironmentInitializesOnFirstUse() {
        EnvironmentalState legacy = EnvironmentalState.fromNbt(new NbtCompound());
        assertFalse(legacy.isInitialized());
        assertTrue(EnvironmentalInitialization.ensureInitialized(
            legacy, 5L, 1, 2, EnvironmentContext.fertile()));
        assertTrue(legacy.isInitialized());
    }

    @Test
    void outOfRangeNbtIsSanitizedOnLoad() {
        NbtCompound nbt = new NbtCompound();
        nbt.putDouble("p", 5.0);
        nbt.putDouble("g", -2.0);
        nbt.putDouble("v_tree", 0.9);
        nbt.putBoolean("init", true);
        EnvironmentalState restored = EnvironmentalState.fromNbt(nbt);
        assertTrue(restored.isValid());
        assertTrue(restored.pioneer() > 0.0 && restored.pioneer() < 1.0);
        assertTrue(restored.tree() > 0.0 && restored.tree() < 1.0);
        assertEquals(0.0, restored.grass(), 0.0);
        assertEquals(1.0, restored.totalCover(), 1e-12);
        assertTrue(restored.isInitialized());
    }
}
