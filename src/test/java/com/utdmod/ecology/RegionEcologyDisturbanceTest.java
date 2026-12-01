package com.utdmod.ecology;

import com.utdmod.tension.TensionThresholds;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Tests for the disturbance-interpretation path: the counter snapshot, the weighted disturbance
 * energy derived from counter <em>increments</em>, the per-type breakdown and dominant-type
 * selection, the surface-treatment mapping, and the substrate-mediated recovery support.
 *
 * <p>These are the pure, world-free parts of the disturbance path. The block-level realisation of
 * each treatment needs a live server and belongs to the bounded runtime verification stage.
 */
class RegionEcologyDisturbanceTest {

    @Test
    void weightTableCoversTheSixCountersInDocumentedOrder() {
        assertEquals(6, DisturbanceInterpreter.EventType.values().length);
        // {treesCut, blocksMined, firesStarted, structuresBuilt, animalsKilled, cropsHarvested}
        assertEquals(0, DisturbanceInterpreter.EventType.FORESTRY.counterIndex());
        assertEquals(1, DisturbanceInterpreter.EventType.MINING.counterIndex());
        assertEquals(2, DisturbanceInterpreter.EventType.FIRE.counterIndex());
        assertEquals(3, DisturbanceInterpreter.EventType.CONSTRUCTION.counterIndex());
        assertEquals(4, DisturbanceInterpreter.EventType.HUNTING.counterIndex());
        assertEquals(5, DisturbanceInterpreter.EventType.FARMING.counterIndex());

        double tree = DisturbanceInterpreter.EventType.FORESTRY.weight();
        double block = DisturbanceInterpreter.EventType.MINING.weight();
        double fire = DisturbanceInterpreter.EventType.FIRE.weight();
        double structure = DisturbanceInterpreter.EventType.CONSTRUCTION.weight();
        double animal = DisturbanceInterpreter.EventType.HUNTING.weight();
        double crop = DisturbanceInterpreter.EventType.FARMING.weight();
        assertTrue(fire > tree, "fire is the most disturbing single event");
        assertTrue(tree > animal);
        assertTrue(animal > block);
        assertTrue(block > structure);
        assertEquals(structure, crop, 1e-12, "construction and harvesting share a passive weight");
    }

    @Test
    void countSnapshotMapsCountersInOrderAndExcludesAge() {
        RegionHistory history = new RegionHistory(3, 120, 1, 2, 4, 5, 900);
        int[] counters = RegionEcologyManager.countSnapshot(history);
        assertEquals(6, counters.length);
        assertEquals(3, counters[0]);
        assertEquals(120, counters[1]);
        assertEquals(1, counters[2]);
        assertEquals(2, counters[3]);
        assertEquals(4, counters[4]);
        assertEquals(5, counters[5]);
    }

    @Test
    void countSnapshotOfNullIsZero() {
        int[] counters = RegionEcologyManager.countSnapshot(null);
        assertEquals(6, counters.length);
        for (int c : counters) {
            assertEquals(0, c);
        }
    }

    @Test
    void disturbanceEnergyUsesIncrementNotLifetimeTotal() {
        int[] previous = RegionEcologyManager.countSnapshot(new RegionHistory(10, 100, 0, 0, 0, 0, 5));
        int[] same = RegionEcologyManager.countSnapshot(new RegionHistory(10, 100, 0, 0, 0, 0, 6));
        assertEquals(0.0, DisturbanceInterpreter.energy(previous, same), 1e-12,
            "an unchanged counter set delivers no disturbance, so the unit can recover");

        int[] grew = RegionEcologyManager.countSnapshot(new RegionHistory(11, 100, 0, 0, 0, 0, 6));
        assertTrue(DisturbanceInterpreter.energy(previous, grew) > 0.0);
    }

    @Test
    void firstObservationDeliversNoDisturbance() {
        int[] current = RegionEcologyManager.countSnapshot(new RegionHistory(10, 100, 3, 1, 2, 4, 5));
        assertEquals(0.0, DisturbanceInterpreter.energy(null, current), 1e-12,
            "the lifetime total must not be treated as a single burst of new disturbance");
    }

    @Test
    void negativeCounterDeltaIsIgnored() {
        int[] previous = RegionEcologyManager.countSnapshot(new RegionHistory(5, 0, 0, 0, 0, 0, 5));
        int[] current = RegionEcologyManager.countSnapshot(new RegionHistory(3, 0, 0, 0, 0, 0, 6));
        assertEquals(0.0, DisturbanceInterpreter.energy(previous, current), 1e-12);
    }

    @Test
    void disturbanceEnergyIsNormalizedAndCapped() {
        int[] zero = RegionEcologyManager.countSnapshot(new RegionHistory(0, 0, 0, 0, 0, 0, 0));

        // Six felled trees == one reference unit of disturbance energy.
        int[] sixTrees = RegionEcologyManager.countSnapshot(new RegionHistory(6, 0, 0, 0, 0, 0, 1));
        assertEquals(1.0, DisturbanceInterpreter.energy(zero, sixTrees), 1e-9);

        // 50 mined blocks also == one reference unit (50 * 0.12 = 6.0).
        int[] fiftyBlocks = RegionEcologyManager.countSnapshot(new RegionHistory(0, 50, 0, 0, 0, 0, 1));
        assertEquals(1.0, DisturbanceInterpreter.energy(zero, fiftyBlocks), 1e-9);

        // A single fire weighs 2.0 / 6.0.
        int[] oneFire = RegionEcologyManager.countSnapshot(new RegionHistory(0, 0, 1, 0, 0, 0, 1));
        assertEquals(2.0 / 6.0, DisturbanceInterpreter.energy(zero, oneFire), 1e-9);

        // A huge burst is capped so one step cannot jump straight to FRACTURED.
        int[] manyTrees = RegionEcologyManager.countSnapshot(new RegionHistory(1000, 0, 0, 0, 0, 0, 1));
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP,
            DisturbanceInterpreter.energy(zero, manyTrees), 1e-12);
    }

    @Test
    void combinedDisturbanceIsTheWeightedSumOfIncrements() {
        int[] zero = RegionEcologyManager.countSnapshot(new RegionHistory(0, 0, 0, 0, 0, 0, 0));
        // 1 fire (2.0) + 1 tree (1.0) = 3.0 weighted => 0.5 normalized.
        int[] mixed = RegionEcologyManager.countSnapshot(new RegionHistory(1, 0, 1, 0, 0, 0, 1));
        assertEquals(0.5, DisturbanceInterpreter.energy(zero, mixed), 1e-9);

        // fire + tree as separate increments in one step must equal the same combined sum.
        int[] onlyFire = RegionEcologyManager.countSnapshot(new RegionHistory(0, 0, 1, 0, 0, 0, 1));
        int[] addedTree = RegionEcologyManager.countSnapshot(new RegionHistory(1, 0, 1, 0, 0, 0, 1));
        double combined = DisturbanceInterpreter.energy(onlyFire, addedTree);
        assertEquals(1.0 / 6.0, combined, 1e-9);
    }

    @Test
    void everyCounterTypeContributesDisturbanceAndTypesAreNotEquivalent() {
        for (DisturbanceInterpreter.EventType type : DisturbanceInterpreter.EventType.values()) {
            int[] current = new int[DisturbanceInterpreter.COUNTER_COUNT];
            current[type.counterIndex()] = 3;
            DisturbanceInterpreter.Breakdown breakdown =
                DisturbanceInterpreter.interpret(new int[DisturbanceInterpreter.COUNTER_COUNT], current);
            assertTrue(breakdown.of(type) > 0.0,
                type + " must influence the breakdown — no counter is inert");
            assertEquals(breakdown.of(type), breakdown.total(), 1e-12,
                "a single-type increment must not leak into other type buckets");
        }

        // Equal event counts of different types produce different energy: types are not equivalent.
        double fire = DisturbanceInterpreter.energy(new int[6], snapshotWith(2, 1));
        double forestry = DisturbanceInterpreter.energy(new int[6], snapshotWith(0, 1));
        double hunting = DisturbanceInterpreter.energy(new int[6], snapshotWith(4, 1));
        double mining = DisturbanceInterpreter.energy(new int[6], snapshotWith(1, 1));
        assertTrue(fire > forestry);
        assertTrue(forestry > hunting);
        assertTrue(hunting > mining);
    }

    @Test
    void dominantTypeIsTheLargestContributor() {
        int[] previous = new int[DisturbanceInterpreter.COUNTER_COUNT];
        int[] current = new int[DisturbanceInterpreter.COUNTER_COUNT];
        current[DisturbanceInterpreter.EventType.MINING.counterIndex()] = 40; // 40 * 0.12 = 4.8
        current[DisturbanceInterpreter.EventType.FORESTRY.counterIndex()] = 2; // 2 * 1.0 = 2.0
        current[DisturbanceInterpreter.EventType.FIRE.counterIndex()] = 1; // 1 * 2.0 = 2.0

        DisturbanceInterpreter.Breakdown breakdown = DisturbanceInterpreter.interpret(previous, current);
        assertEquals(DisturbanceInterpreter.EventType.MINING, breakdown.dominant(),
            "the single largest energy contributor leads the step");
    }

    @Test
    void dominantTypeIsNullWithoutDisturbance() {
        int[] counters = RegionEcologyManager.countSnapshot(new RegionHistory(5, 5, 5, 5, 5, 5, 9));
        DisturbanceInterpreter.Breakdown breakdown = DisturbanceInterpreter.interpret(counters, counters);
        assertNull(breakdown.dominant(), "an unchanged step has no dominant disturbance type");
        assertEquals(DisturbanceInterpreter.Breakdown.NONE.total(), breakdown.total(), 1e-12);
    }

    @Test
    void surfaceTreatmentIsDistinctPerDisturbanceType() {
        assertEquals(RegionEcologyManager.SurfaceTreatment.EXPOSE_DIRT,
            RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.FORESTRY));
        assertEquals(RegionEcologyManager.SurfaceTreatment.BURN,
            RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.FIRE));
        assertEquals(RegionEcologyManager.SurfaceTreatment.EXPOSE_GRAVEL,
            RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.MINING));
        assertEquals(RegionEcologyManager.SurfaceTreatment.OCCUPY,
            RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.CONSTRUCTION));
        assertEquals(RegionEcologyManager.SurfaceTreatment.CULTIVATE,
            RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.FARMING));
        assertEquals(RegionEcologyManager.SurfaceTreatment.TRAMPLE,
            RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.HUNTING));

        // No disturbance this step: neutral degradation look.
        assertSame(RegionEcologyManager.SurfaceTreatment.EXPOSE_DIRT,
            RegionEcologyManager.treatmentFor(null));

        // Forestry, fire, mining and hunting must not collapse to the same treatment.
        assertNotEquals(RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.FORESTRY),
            RegionEcologyManager.treatmentFor(DisturbanceInterpreter.EventType.FIRE));
    }

    @Test
    void recoverySupportIsGatedBySustainedLowTension() {
        RegionEcologyManager.RegionalSubstrateState calm =
            new RegionEcologyManager.RegionalSubstrateState(0.0, 0.0, 0.0, 0.0);

        assertEquals(0.0, RegionEcologyManager.recoverySupport(calm, 39), 1e-12,
            "recovery is withheld until the region has sustained enough low-tension steps");
        assertEquals(1.0, RegionEcologyManager.recoverySupport(calm, 40), 1e-12);
        assertEquals(1.0, RegionEcologyManager.recoverySupport(calm, 10_000), 1e-12);
    }

    @Test
    void recoverySupportDecreasesAsTensionRises() {
        RegionEcologyManager.RegionalSubstrateState half =
            new RegionEcologyManager.RegionalSubstrateState(
                TensionThresholds.CHUNK_STRAINED_THRESHOLD / 2.0, 0.0, 0.0, 0.0);
        assertEquals(0.5, RegionEcologyManager.recoverySupport(half, 40), 1e-9);

        RegionEcologyManager.RegionalSubstrateState strained =
            new RegionEcologyManager.RegionalSubstrateState(
                TensionThresholds.CHUNK_STRAINED_THRESHOLD, 0.0, 0.0, 0.0);
        assertEquals(0.0, RegionEcologyManager.recoverySupport(strained, 40), 1e-9);

        RegionEcologyManager.RegionalSubstrateState fractured =
            new RegionEcologyManager.RegionalSubstrateState(0.8, 0.0, 0.0, 0.0);
        assertEquals(0.0, RegionEcologyManager.recoverySupport(fractured, 40), 1e-12,
            "support is clamped at zero once tension exceeds the strained threshold");
    }

    @Test
    void recoverySupportOfNullSubstrateIsZero() {
        assertEquals(0.0, RegionEcologyManager.recoverySupport(null, 1000), 1e-12);
    }

    /** Build a snapshot with a single increment of {@code count} at {@code counterIndex}. */
    private static int[] snapshotWith(int counterIndex, int count) {
        int[] snapshot = new int[DisturbanceInterpreter.COUNTER_COUNT];
        snapshot[counterIndex] = count;
        return snapshot;
    }
}
