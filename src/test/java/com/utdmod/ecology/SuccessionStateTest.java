package com.utdmod.ecology;

import net.minecraft.nbt.NbtCompound;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import com.utdmod.ecology.SuccessionModel.Stage;

/**
 * Validation, copy, and persistence/migration tests for {@link SuccessionState}.
 *
 * <p>These exercise the real NBT serialisation. They cover the specification's persistence
 * requirements: NBT round trips, old-format migration, invalid-record handling and bounded storage
 * (a fixed set of scalar fields, no lists).
 */
class SuccessionStateTest {

    @Test
    void freshStateIsHealthyWithDocumentedDefaults() {
        SuccessionState state = new SuccessionState();
        assertEquals(Stage.HEALTHY, state.stage());
        assertEquals(0.0, state.degradationProgress(), 1e-12);
        assertEquals(0.0, state.recoveryProgress(), 1e-12);
        assertEquals(0.0, state.groundDisturbance(), 1e-12);
        assertEquals(1.0, state.vegetationCondition(), 1e-12);
        assertEquals(1.0, state.regenerationPotential(), 1e-12);
        assertEquals(SuccessionModel.DEFAULT_STABILITY, state.ecologicalStability(), 1e-12);
        assertTrue(state.isDegrading());
    }

    @Test
    void settersClampToDocumentedRanges() {
        SuccessionState state = new SuccessionState();
        state.setDegradationProgress(100.0);
        assertEquals(SuccessionModel.MAX_PROGRESS, state.degradationProgress(), 1e-12);
        state.setDegradationProgress(-3.0);
        assertEquals(0.0, state.degradationProgress(), 1e-12);
        state.setDegradationProgress(Double.NaN);
        assertEquals(0.0, state.degradationProgress(), 1e-12);

        state.setGroundDisturbance(5.0);
        assertEquals(1.0, state.groundDisturbance(), 1e-12);
        state.setVegetationCondition(-1.0);
        assertEquals(0.0, state.vegetationCondition(), 1e-12);
        state.setRegenerationPotential(2.0);
        assertEquals(1.0, state.regenerationPotential(), 1e-12);
        state.setEcologicalStability(-0.5);
        assertEquals(0.0, state.ecologicalStability(), 1e-12);
        state.setSoilMaturity(5.0);
        assertEquals(1.0, state.soilMaturity(), 1e-12);
        state.setSoilMaturity(-2.0);
        assertEquals(0.0, state.soilMaturity(), 1e-12);
        state.setSoilMaturity(Double.NaN);
        assertEquals(0.0, state.soilMaturity(), 1e-12);
        state.setLastSuccessionUpdate(-9L);
        assertEquals(0L, state.lastSuccessionUpdate());
    }

    @Test
    void nullStageFallsBackToHealthy() {
        SuccessionState state = new SuccessionState();
        state.setStage(null);
        assertEquals(Stage.HEALTHY, state.stage());
    }

    @Test
    void copyIsDeepAndIndependent() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 2.0, 0.0, 7);
        SuccessionState copy = state.copy();
        assertNotSame(state, copy);
        assertEquals(state.toString(), copy.toString());
        copy.setDegradationProgress(0.0);
        assertTrue(state.degradationProgress() > 0.0, "copy must not alias the original");
    }

    @Test
    void resetRestoresHealthyDefaultsInPlace() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 2.0, 0.0, 7);
        state.reset();
        assertEquals(Stage.HEALTHY, state.stage());
        assertEquals(0.0, state.degradationProgress(), 1e-12);
        assertEquals(1.0, state.vegetationCondition(), 1e-12);
    }

    // ---------------------------------------------------------------------------------------------
    // NBT round trips and migration
    // ---------------------------------------------------------------------------------------------

    @Test
    void nbtRoundTripPreservesEveryField() {
        SuccessionState state = new SuccessionState();
        state.setStage(Stage.ESTABLISHED_RECOVERY);
        state.setDegradationProgress(1.25);
        state.setRecoveryProgress(2.5);
        state.setGroundDisturbance(0.4);
        state.setVegetationCondition(0.6);
        state.setRegenerationPotential(0.7);
        state.setEcologicalStability(0.8);
        state.setSoilMaturity(0.63);
        state.setLastSuccessionUpdate(4242L);

        SuccessionState restored = SuccessionState.fromNbt(state.toNbt());

        assertEquals(state.stage(), restored.stage());
        assertEquals(state.degradationProgress(), restored.degradationProgress(), 1e-12);
        assertEquals(state.recoveryProgress(), restored.recoveryProgress(), 1e-12);
        assertEquals(state.groundDisturbance(), restored.groundDisturbance(), 1e-12);
        assertEquals(state.vegetationCondition(), restored.vegetationCondition(), 1e-12);
        assertEquals(state.regenerationPotential(), restored.regenerationPotential(), 1e-12);
        assertEquals(state.ecologicalStability(), restored.ecologicalStability(), 1e-12);
        assertEquals(state.soilMaturity(), restored.soilMaturity(), 1e-12);
        assertEquals(state.lastSuccessionUpdate(), restored.lastSuccessionUpdate());
    }

    @Test
    void nbtRoundTripIsByteStableAcrossCycles() {
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 2.0, 0.0, 3);
        NbtCompound previous = state.toNbt();
        for (int i = 0; i < 25; i++) {
            state = SuccessionState.fromNbt(state.toNbt());
            NbtCompound next = state.toNbt();
            assertEquals(previous, next, "cycle " + i + " must be byte-stable");
            previous = next;
        }
    }

    @Test
    void emptyCompoundMigratesToHealthyDefault() {
        // A record written before succession existed has no succession compound at all.
        SuccessionState restored = SuccessionState.fromNbt(new NbtCompound());
        assertEquals(Stage.HEALTHY, restored.stage());
        assertEquals(0.0, restored.degradationProgress(), 1e-12);
        assertEquals(1.0, restored.vegetationCondition(), 1e-12);
    }

    @Test
    void nullCompoundMigratesToHealthyDefault() {
        assertEquals(Stage.HEALTHY, SuccessionState.fromNbt(null).stage());
    }

    @Test
    void unknownStageNameIsDerivedFromProgress() {
        NbtCompound nbt = new NbtCompound();
        nbt.putString("stage", "NOT_A_REAL_STAGE");
        nbt.putDouble("degrade", 2.5);
        assertEquals(Stage.DEGRADED, SuccessionState.fromNbt(nbt).stage());

        NbtCompound recovery = new NbtCompound();
        recovery.putString("stage", "ALSO_BOGUS");
        recovery.putDouble("recover", 1.2);
        assertEquals(Stage.DEVELOPING_RECOVERY, SuccessionState.fromNbt(recovery).stage());
    }

    @Test
    void missingStageWithPresentProgressIsDerived() {
        NbtCompound nbt = new NbtCompound();
        nbt.putDouble("degrade", 3.5);
        assertEquals(Stage.SEVERELY_DEGRADED, SuccessionState.fromNbt(nbt).stage());
    }

    @Test
    void outOfRangeValuesAreClampedOnLoad() {
        NbtCompound nbt = new NbtCompound();
        nbt.putDouble("degrade", 999.0);
        nbt.putDouble("recover", -4.0);
        nbt.putDouble("ground", 5.0);
        nbt.putDouble("veg", -1.0);
        nbt.putDouble("regen", 3.0);
        nbt.putDouble("stability", -2.0);
        nbt.putDouble("soil", 4.0);
        nbt.putLong("updated", -100L);

        SuccessionState restored = SuccessionState.fromNbt(nbt);
        assertEquals(SuccessionModel.MAX_PROGRESS, restored.degradationProgress(), 1e-12);
        assertEquals(0.0, restored.recoveryProgress(), 1e-12);
        assertEquals(1.0, restored.groundDisturbance(), 1e-12);
        assertEquals(0.0, restored.vegetationCondition(), 1e-12);
        assertEquals(1.0, restored.regenerationPotential(), 1e-12);
        assertEquals(0.0, restored.ecologicalStability(), 1e-12);
        assertEquals(1.0, restored.soilMaturity(), 1e-12);
        assertEquals(0L, restored.lastSuccessionUpdate());
    }

    @Test
    void serialisedFormIsBoundedScalarsOnly() {
        // Bounded storage: the compound must not grow with history — it is a fixed set of fields.
        SuccessionState state = new SuccessionState();
        SuccessionModel.update(state, 2.0, 0.0, 1);
        NbtCompound nbt = state.toNbt();
        // 10 original keys (stage + 9 scalar/long fields) + history + historyUpdateTick = 12 total
        assertEquals(12, nbt.getKeys().size(),
            "succession must serialise exactly twelve scalar fields (10 original + history + historyUpdateTick), no lists");
    }
}
