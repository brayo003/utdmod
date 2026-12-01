package com.utdmod.environment;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The seed-once lifecycle: deferral, idempotence and preservation of evolved state. */
class EnvironmentalInitializationTest {

    @Test
    void seedsAnUninitializedState() {
        EnvironmentalState state = new EnvironmentalState();
        assertTrue(EnvironmentalInitialization.ensureInitialized(
            state, 1L, 2, 3, EnvironmentContext.fertile()));
        assertTrue(state.isInitialized());
        assertTrue(state.isValid());
    }

    @Test
    void isIdempotentAndNeverReseeds() {
        EnvironmentalState state = new EnvironmentalState();
        EnvironmentalInitialization.ensureInitialized(state, 1L, 2, 3, EnvironmentContext.fertile());
        double[] seeded = state.toArray();

        // A second call with completely different inputs must be a no-op.
        assertFalse(EnvironmentalInitialization.ensureInitialized(
            state, 999L, -50, 80, EnvironmentContext.barren()));
        assertArrayEquals(seeded, state.toArray(), 0.0);
    }

    @Test
    void evolvedStateSurvivesReinitialization() {
        EnvironmentalState state = new EnvironmentalState();
        EnvironmentalInitialization.ensureInitialized(state, 7L, 0, 0, EnvironmentContext.temperate());

        // Simulate AWE-2 evolution by mutating the state through the public setter.
        state.setValues(0.01, 0.02, 0.03, 0.04, 0.9, 0.8, 0.7);
        double[] evolved = state.toArray();

        assertFalse(EnvironmentalInitialization.ensureInitialized(
            state, 7L, 0, 0, EnvironmentContext.fertile()));
        assertArrayEquals(evolved, state.toArray(), 0.0,
            "reloading a chunk must not overwrite an evolved environmental state");
    }

    @Test
    void absentContextDefersInitialization() {
        EnvironmentalState state = new EnvironmentalState();
        assertFalse(EnvironmentalInitialization.ensureInitialized(state, 1L, 0, 0, null));
        assertFalse(state.isInitialized(),
            "an unavailable chunk must defer seeding rather than guess a context");
    }

    @Test
    void nullStateIsRejectedSafely() {
        assertFalse(EnvironmentalInitialization.ensureInitialized(
            null, 1L, 0, 0, EnvironmentContext.temperate()));
    }

    @Test
    void initializedCopyAlwaysProducesAnInitializedState() {
        EnvironmentalState copy = EnvironmentalInitialization.initializedCopy(
            3L, 4, 5, EnvironmentContext.fertile());
        assertTrue(copy.isInitialized());
        assertTrue(copy.isValid());
    }
}
