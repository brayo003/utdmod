package com.utdmod.ecology;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Regression for the state-copy defect identified by the audit: {@code lastDisturbanceTick} is part
 * of the canonical {@link SuccessionState} model (it drives {@link SuccessionModel#recoveryQualified})
 * and is serialized as {@code lastDisturbance}. {@link LocalEcologyState#copy()} and
 * {@link LocalEcologyState#fromNbt} must therefore preserve it rather than silently resetting it.
 */
class LocalEcologyStateDisturbanceTickTest {

    @Test
    void copyPreservesLastDisturbanceTick() {
        LocalEcologyState source = new LocalEcologyState();
        source.succession().setLastDisturbanceTick(12_345L);
        source.succession().setLastSuccessionUpdate(12_000L);

        LocalEcologyState copy = source.copy();
        assertEquals(12_345L, copy.succession().lastDisturbanceTick());
        assertEquals(12_000L, copy.succession().lastSuccessionUpdate());
    }

    @Test
    void nbtRoundTripPreservesLastDisturbanceTick() {
        LocalEcologyState source = new LocalEcologyState();
        source.succession().setLastDisturbanceTick(9_876_543_210L);
        source.succession().setDegradationProgress(0.25);

        LocalEcologyState restored = LocalEcologyState.fromNbt(source.toNbt());
        assertEquals(9_876_543_210L, restored.succession().lastDisturbanceTick());
        assertEquals(0.25, restored.succession().degradationProgress(), 1e-12);
    }

    @Test
    void copyAndNbtAgreeOnTheField() {
        LocalEcologyState source = new LocalEcologyState();
        source.succession().setLastDisturbanceTick(777L);

        LocalEcologyState copy = source.copy();
        LocalEcologyState restored = LocalEcologyState.fromNbt(source.toNbt());
        assertEquals(copy.succession().lastDisturbanceTick(),
            restored.succession().lastDisturbanceTick());
        assertEquals(777L, restored.succession().lastDisturbanceTick());
    }
}
