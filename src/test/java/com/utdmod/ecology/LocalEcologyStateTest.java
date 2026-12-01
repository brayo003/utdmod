package com.utdmod.ecology;

import net.minecraft.nbt.NbtCompound;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;

/**
 * Tests for the chunk-level ecological unit. Verifies the local bookkeeping (bounded disturbance
 * accumulator, dominant type, last-update tick), copy independence, deterministic clamping, and
 * tolerant NBT persistence/migration.
 */
class LocalEcologyStateTest {

    @Test
    void freshUnitIsHealthyWithNoLocalDisturbance() {
        LocalEcologyState local = new LocalEcologyState();
        assertEquals(SuccessionModel.Stage.HEALTHY, local.succession().stage());
        assertEquals(0.0, local.localDisturbance(), 1e-12);
        assertEquals(0.0, local.freshDisturbance(), 1e-12);
        assertNull(local.dominantType());
        assertEquals(0L, local.lastUpdateTick());
    }

    @Test
    void localDisturbanceAccumulatesAndIsCapped() {
        LocalEcologyState local = new LocalEcologyState();
        local.addDisturbance(0.5, DisturbanceInterpreter.EventType.FORESTRY);
        local.addDisturbance(0.5, DisturbanceInterpreter.EventType.MINING);
        assertEquals(1.0, local.localDisturbance(), 1e-12);

        // A burst cannot drive the accumulator past the per-step cap.
        local.addDisturbance(100.0, DisturbanceInterpreter.EventType.FIRE);
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, local.localDisturbance(), 1e-12);
    }

    @Test
    void nonPositiveOrNonFiniteEnergyIsIgnored() {
        LocalEcologyState local = new LocalEcologyState();
        local.addDisturbance(0.0, DisturbanceInterpreter.EventType.FORESTRY);
        local.addDisturbance(-1.0, DisturbanceInterpreter.EventType.FIRE);
        local.addDisturbance(Double.NaN, DisturbanceInterpreter.EventType.FIRE);
        assertEquals(0.0, local.localDisturbance(), 1e-12);
        assertEquals(0.0, local.freshDisturbance(), 1e-12);
        assertNull(local.dominantType());
    }

    @Test
    void everyDisturbanceSourceFeedsBothTheActiveAndTheMemoryAccumulator() {
        // Each of the six ecological disturbance sources is a distinct EventType. Every one must
        // reach the active (fresh) accumulator as well as the decaying memory, because both are fed
        // by the same single entry point addDisturbance.
        for (DisturbanceInterpreter.EventType type : DisturbanceInterpreter.EventType.values()) {
            LocalEcologyState local = new LocalEcologyState();
            local.addDisturbance(0.4, type);
            assertEquals(0.4, local.localDisturbance(), 1e-12,
                type + " must feed the decaying memory accumulator");
            assertEquals(0.4, local.freshDisturbance(), 1e-12,
                type + " must feed the active disturbance accumulator");
            assertEquals(0.4, local.consumeFreshDisturbance(), 1e-12,
                type + " must be consumable as active disturbance energy");
        }
    }

    @Test
    void activeAndMemoryAccumulatorsShareTheSameMagnitudeAndCap() {
        LocalEcologyState local = new LocalEcologyState();
        local.addDisturbance(0.5, DisturbanceInterpreter.EventType.FORESTRY);
        local.addDisturbance(0.5, DisturbanceInterpreter.EventType.MINING);
        assertEquals(1.0, local.freshDisturbance(), 1e-12,
            "the active accumulator sums the same per-event contributions as the memory");

        // A burst cannot drive the active accumulator past the per-step cap either.
        local.addDisturbance(100.0, DisturbanceInterpreter.EventType.FIRE);
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, local.freshDisturbance(), 1e-12);
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, local.localDisturbance(), 1e-12);
    }

    @Test
    void consumingActiveDisturbanceResetsItWithoutClearingTheMemory() {
        LocalEcologyState local = new LocalEcologyState();
        local.addDisturbance(0.6, DisturbanceInterpreter.EventType.FIRE);

        assertEquals(0.6, local.consumeFreshDisturbance(), 1e-12,
            "consumption returns the active energy observed since the last consumption");
        assertEquals(0.0, local.freshDisturbance(), 1e-12,
            "the active accumulator resets so an event is never applied twice");
        assertEquals(0.6, local.localDisturbance(), 1e-12,
            "the decaying memory is unaffected by consuming the active input");
        assertEquals(0.0, local.consumeFreshDisturbance(), 1e-12,
            "a second consumption yields nothing until a new event arrives");
    }

    @Test
    void dominantTypeKeepsTheHigherWeightDisturbance() {
        LocalEcologyState local = new LocalEcologyState();
        local.addDisturbance(0.2, DisturbanceInterpreter.EventType.MINING); // weight 0.12
        local.addDisturbance(0.2, DisturbanceInterpreter.EventType.FORESTRY); // weight 1.0
        assertEquals(DisturbanceInterpreter.EventType.FORESTRY, local.dominantType());

        // A lower-weight event afterwards does not displace the higher-weight dominant type.
        local.addDisturbance(0.2, DisturbanceInterpreter.EventType.CONSTRUCTION); // weight 0.08
        assertEquals(DisturbanceInterpreter.EventType.FORESTRY, local.dominantType());
    }

    @Test
    void decayReducesTheAccumulator() {
        LocalEcologyState local = new LocalEcologyState();
        local.addDisturbance(1.0, DisturbanceInterpreter.EventType.FORESTRY);
        local.decayDisturbance(0.5);
        assertEquals(0.5, local.localDisturbance(), 1e-12);
        local.decayDisturbance(0.0);
        assertEquals(0.0, local.localDisturbance(), 1e-12);
    }

    @Test
    void copyIsIndependentOfTheOriginal() {
        LocalEcologyState local = new LocalEcologyState();
        local.succession().setDegradationProgress(1.5);
        local.succession().setStage(SuccessionModel.Stage.EARLY_DISTURBANCE);
        local.addDisturbance(0.4, DisturbanceInterpreter.EventType.FIRE);
        local.setLastUpdateTick(500L);

        LocalEcologyState copy = local.copy();
        assertEquals(local.toString(), copy.toString());

        // Mutating the original must not touch the copy.
        local.succession().setDegradationProgress(3.0);
        local.addDisturbance(0.4, DisturbanceInterpreter.EventType.MINING);
        local.setLastUpdateTick(900L);
        assertNotEquals(local.toString(), copy.toString());
        assertEquals(1.5, copy.succession().degradationProgress(), 1e-12);
        assertEquals(500L, copy.lastUpdateTick());
    }

    @Test
    void resetReturnsToTheHealthyDefault() {
        LocalEcologyState local = new LocalEcologyState();
        local.succession().setDegradationProgress(2.0);
        local.addDisturbance(0.7, DisturbanceInterpreter.EventType.FIRE);
        local.setLastUpdateTick(42L);

        local.reset();
        assertEquals(SuccessionModel.Stage.HEALTHY, local.succession().stage());
        assertEquals(0.0, local.localDisturbance(), 1e-12);
        assertEquals(0.0, local.freshDisturbance(), 1e-12);
        assertNull(local.dominantType());
        assertEquals(0L, local.lastUpdateTick());
    }

    @Test
    void nbtRoundTripPreservesEveryField() {
        LocalEcologyState local = new LocalEcologyState();
        local.succession().setStage(SuccessionModel.Stage.DEGRADED);
        local.succession().setDegradationProgress(2.4);
        local.addDisturbance(0.5, DisturbanceInterpreter.EventType.FORESTRY);
        local.setLastUpdateTick(777L);

        LocalEcologyState restored = LocalEcologyState.fromNbt(local.toNbt());
        assertEquals(local.toString(), restored.toString());
        assertEquals(DisturbanceInterpreter.EventType.FORESTRY, restored.dominantType());
    }

    @Test
    void absentCompoundMigratesToAHealthyDefault() {
        LocalEcologyState restored = LocalEcologyState.fromNbt(new NbtCompound());
        assertEquals(SuccessionModel.Stage.HEALTHY, restored.succession().stage());
        assertEquals(0.0, restored.localDisturbance(), 1e-12);
        assertEquals(0.0, restored.freshDisturbance(), 1e-12);
        assertNull(restored.dominantType(), "an unknown/absent type must not fabricate a dominant type");
    }

    @Test
    void freshDisturbanceSurvivesNbtRoundTrip() {
        LocalEcologyState local = new LocalEcologyState();
        local.addDisturbance(0.5, DisturbanceInterpreter.EventType.FORESTRY);
        local.addDisturbance(0.25, DisturbanceInterpreter.EventType.MINING);
        assertEquals(0.75, local.freshDisturbance(), 1e-12);

        LocalEcologyState restored = LocalEcologyState.fromNbt(local.toNbt());
        assertEquals(0.75, restored.freshDisturbance(), 1e-12,
            "the active disturbance accumulator must persist across an unload/reload");
        assertEquals(local.toString(), restored.toString());
    }

    @Test
    void missingFreshKeyMigratesToZeroWithoutFabricatingActivity() {
        // A save written before the active-disturbance accumulator existed has a "dist" memory value
        // but no "fresh" key. The absent activity must initialise to zero, never be inferred from the
        // decaying memory.
        NbtCompound legacy = new NbtCompound();
        legacy.putDouble("dist", 0.8);

        LocalEcologyState restored = LocalEcologyState.fromNbt(legacy);
        assertEquals(0.8, restored.localDisturbance(), 1e-12,
            "the historical memory value must still load");
        assertEquals(0.0, restored.freshDisturbance(), 1e-12,
            "an absent active-disturbance key must load as zero activity");
    }

    @Test
    void outOfRangeFreshDisturbanceIsClampedOnLoad() {
        NbtCompound nbt = new NbtCompound();
        nbt.putDouble("fresh", -4.0);
        assertEquals(0.0, LocalEcologyState.fromNbt(nbt).freshDisturbance(), 1e-12);

        NbtCompound huge = new NbtCompound();
        huge.putDouble("fresh", 1e9);
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP,
            LocalEcologyState.fromNbt(huge).freshDisturbance(), 1e-12);
    }

    @Test
    void unknownTypeLabelLoadsAsNoDominantType() {
        NbtCompound nbt = new NbtCompound();
        nbt.putString("type", "terraforming");
        assertNull(LocalEcologyState.fromNbt(nbt).dominantType());
    }

    @Test
    void outOfRangeValuesAreClampedOnLoad() {
        NbtCompound nbt = new NbtCompound();
        nbt.putDouble("dist", 1e9);
        LocalEcologyState restored = LocalEcologyState.fromNbt(nbt);
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, restored.localDisturbance(), 1e-12);
    }

    @Test
    void toNbtOfADefaultStateIsStable() {
        LocalEcologyState local = new LocalEcologyState();
        NbtCompound first = local.toNbt();
        NbtCompound second = local.toNbt();
        assertSame(first.getClass(), second.getClass());
        assertEquals(first, second);
    }

    @Test
    void negativeTickIsClampedToZero() {
        LocalEcologyState local = new LocalEcologyState();
        local.setLastUpdateTick(-5L);
        assertEquals(0L, local.lastUpdateTick());
    }
}
