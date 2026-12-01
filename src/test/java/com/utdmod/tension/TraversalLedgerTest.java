package com.utdmod.tension;

import com.utdmod.field.GrassWearActuator;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtList;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Regression coverage for the Phase 9 traversal-exposure ledger.
 *
 * <p>Phase 8 established that per-tick movement impulses reach an activation equilibrium
 * (~0.05) where deposition balances decay, so repeated walking never accumulated into a
 * visible corridor. The ledger adds a second, deliberately slow quantity measured in
 * <em>block-distance</em> units, persisted alongside the substrate, and decays with a
 * 30-minute half-life. These tests exercise the production ledger directly: they are not a
 * substitute for the live server validation, but they pin the accumulation/decay/persistence
 * contract the actuator depends on.
 */
class TraversalLedgerTest {

    private static ChunkPos p(int x, int z) {
        return new ChunkPos(x, z);
    }

    // -----------------------------------------------------------------------
    // Accumulation
    // -----------------------------------------------------------------------

    @Test
    void repeatedTraversalAccumulatesInBlockDistanceUnits() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(0, 0);

        // One 16-block pass, sampled in 0.25-block steps.
        for (int i = 0; i < 64; i++) {
            data.addTraversalExposure(pos, 0.25, 0.0);
        }
        assertEquals(16.0, data.getTraversalExposure(pos), 1e-9,
            "A 16-block pass must deposit 16 block-distance units");

        // Second pass over the same chunk: accumulation, not equilibrium.
        for (int i = 0; i < 64; i++) {
            data.addTraversalExposure(pos, 0.25, 0.0);
        }
        assertEquals(32.0, data.getTraversalExposure(pos), 1e-9,
            "A second pass must accumulate to 32 units, crossing the wear threshold");
    }

    @Test
    void walkingAndSprintingOverEqualDistanceDepositEqually() {
        ChunkTensionData walk = new ChunkTensionData();
        ChunkTensionData sprint = new ChunkTensionData();
        ChunkPos pos = p(1, 1);

        // The ledger is distance-based by design: the per-tick impulse class (walk/sprint)
        // is handled by the substrate field, not by this ledger. Both deposit the same
        // distance over the same line, independent of tick spacing.
        for (int i = 0; i < 32; i++) walk.addTraversalExposure(pos, 0.5, 0.0);   // 16 blocks
        for (int i = 0; i < 16; i++) sprint.addTraversalExposure(pos, 1.0, 0.0); // 16 blocks

        assertEquals(16.0, walk.getTraversalExposure(pos), 1e-9);
        assertEquals(16.0, sprint.getTraversalExposure(pos), 1e-9);
    }

    @Test
    void spatialConcentrationDoesNotBleedToUnrelatedChunks() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos travelled = p(0, 0);
        ChunkPos untouched = p(8, 8);

        for (int i = 0; i < 128; i++) {
            data.addTraversalExposure(travelled, 0.25, 0.0);
        }

        assertEquals(32.0, data.getTraversalExposure(travelled), 1e-9);
        assertEquals(0.0, data.getTraversalExposure(untouched), 0.0,
            "Unvisited chunks must remain at zero exposure");
    }

    @Test
    void adjacentChunksAccumulateIndependentlyAndContinuously() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos left = p(0, 0);
        ChunkPos right = p(1, 0);

        // Crossing the boundary: 8 blocks in each chunk.
        for (int i = 0; i < 32; i++) data.addTraversalExposure(left, 0.25, 0.0);
        for (int i = 0; i < 32; i++) data.addTraversalExposure(right, 0.25, 0.0);

        assertEquals(8.0, data.getTraversalExposure(left), 1e-9);
        assertEquals(8.0, data.getTraversalExposure(right), 1e-9,
            "Boundary crossing must deposit in both chunks, not lose the second half");
    }

    @Test
    void segmentSplittingCountsExactDistanceInsideEachChunk() {
        ChunkTensionData data = new ChunkTensionData();

        // A movement tick crossing from x=303.5 to x=320.5: 0.5 blocks in chunk 18,
        // the full 16 blocks of chunk 19, and 0.5 blocks in chunk 20.
        data.addTraversalExposureSegment(303.5, 200.5, 320.5, 200.5);

        assertEquals(0.5, data.getTraversalExposure(p(18, 12)), 1e-9);
        assertEquals(16.0, data.getTraversalExposure(p(19, 12)), 1e-9,
            "A chunk-boundary tick must not lose the distance travelled inside the chunk");
        assertEquals(0.5, data.getTraversalExposure(p(20, 12)), 1e-9);
        assertEquals(17.0, data.getTraversalAxisX(p(19, 12))
            + data.getTraversalAxisX(p(18, 12)) + data.getTraversalAxisX(p(20, 12)), 1e-9);
    }

    @Test
    void twoExactEdgeToEdgeTraversalsReachThirtyTwoUnits() {
        ChunkTensionData data = new ChunkTensionData();
        data.addTraversalExposureSegment(304.0, 200.5, 320.0, 200.5);
        data.addTraversalExposureSegment(320.0, 200.5, 304.0, 200.5);
        assertEquals(32.0, data.getTraversalExposure(p(19, 12)), 1e-9,
            "Two 16-block traversals must cross the 32-unit wear threshold exactly");
    }

    @Test
    void dominantAxisRecordsTravelDirectionWithoutCancellingBothWays() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(2, 2);

        // Eastbound then westbound: net displacement is zero but the worn axis is X.
        for (int i = 0; i < 16; i++) data.addTraversalExposure(pos, 0.5, 0.0);
        for (int i = 0; i < 16; i++) data.addTraversalExposure(pos, -0.5, 0.0);

        assertEquals(16.0, data.getTraversalExposure(pos), 1e-9);
        assertEquals(16.0, data.getTraversalAxisX(pos), 1e-9,
            "Absolute movement along X must accumulate regardless of travel direction");
        assertEquals(0.0, data.getTraversalAxisZ(pos), 0.0);
    }

    @Test
    void subThresholdMovementIsIgnored() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(3, 3);

        data.addTraversalExposure(pos, 1e-5, 1e-5);
        data.addTraversalExposure(pos, 0.0, 0.0);
        data.addTraversalExposure(pos, Double.NaN, 1.0);

        assertEquals(0.0, data.getTraversalExposure(pos), 0.0);
    }

    // -----------------------------------------------------------------------
    // Decay and idle behaviour
    // -----------------------------------------------------------------------

    @Test
    void idleDecayHalvesExposureAfterOneHalfLifeOfSteps() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(4, 4);
        for (int i = 0; i < 128; i++) data.addTraversalExposure(pos, 0.25, 0.0);
        double start = data.getTraversalExposure(pos);

        // One half-life is 1800 s; an integration step is 0.25 s, so 7200 steps.
        int steps = (int) Math.round(ChunkTensionData.TRAVERSAL_HALF_LIFE_SECONDS
            / com.utdmod.tension.ParameterSet.INTEGRATION_DT_SECONDS);
        for (int i = 0; i < steps; i++) data.decayTraversalExposure();

        assertEquals(start * 0.5, data.getTraversalExposure(pos), 0.5,
            "One half-life of decay must halve the ledger");
    }

    @Test
    void decayPrunesNegligibleEntriesInsteadOfRetainingThemForever() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(5, 5);
        data.addTraversalExposure(pos, 1.0, 0.0);
        assertTrue(data.getTraversalExposure(pos) > 0.0);

        // A single aggressive decay step drives the entry under the prune epsilon.
        data.applyTraversalDecay(0.0);

        assertEquals(0.0, data.getTraversalExposure(pos), 0.0);
        assertEquals(0.0, data.getTraversalAxisX(pos), 0.0);
        assertEquals(0.0, data.getTraversalAxisZ(pos), 0.0);
    }

    // -----------------------------------------------------------------------
    // Eligibility gate
    // -----------------------------------------------------------------------

    @Test
    void singleChunkPassDoesNotCrossWearThreshold() {
        assertFalse(GrassWearActuator.isPathEligible(0.0, 0.0, null, 16.0),
            "A single 16-block pass must not qualify: the demo target requires repetition");
        assertFalse(GrassWearActuator.isPathEligible(0.0, 0.0, null,
                GrassWearActuator.TRAVERSAL_WEAR_THRESHOLD - 0.001),
            "Below-threshold exposure must not qualify");
    }

    @Test
    void twoPassesCrossWearThreshold() {
        assertTrue(GrassWearActuator.isPathEligible(
                0.0, 0.0, null, GrassWearActuator.TRAVERSAL_WEAR_THRESHOLD),
            "At-threshold exposure must qualify");
        assertTrue(GrassWearActuator.isPathEligible(0.0, 0.0, null, 32.5),
            "Two close passes must qualify");
        assertTrue(GrassWearActuator.isPathEligible(0.0, 0.0, null, 31.55),
            "Live two-pass measurement (31.55 after decay) must qualify");
    }

    @Test
    void gateTelemetryIsCoveredInFieldPackage() {
        // PathWearResult is package-private telemetry; see PathGateTelemetryTest in
        // com.utdmod.field. Eligibility itself is asserted above.
        assertTrue(GrassWearActuator.isPathEligible(0.0, 0.0, null, 32.0));
    }

    @Test
    void legacyCallersWithoutTraversalLedgerAreUnchanged() {
        // The original three-argument contract must behave exactly as before: traversal = 0.
        assertFalse(GrassWearActuator.isPathEligible(0.0, 0.0, null));
        assertTrue(GrassWearActuator.isPathEligible(
            GrassWearActuator.CORRIDOR_STRENGTH_THRESHOLD, 0.0, null));
    }

    // -----------------------------------------------------------------------
    // Persistence
    // -----------------------------------------------------------------------

    @Test
    void traversalLedgerSurvivesNbtRoundTrip() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = p(6, 7);
        for (int i = 0; i < 128; i++) data.addTraversalExposure(pos, 0.25, 0.0);

        NbtCompound nbt = data.writeNbt(new NbtCompound());
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);

        assertEquals(32.0, restored.getTraversalExposure(pos), 1e-9);
        assertEquals(32.0, restored.getTraversalAxisX(pos), 1e-9);
        assertEquals(0.0, restored.getTraversalAxisZ(pos), 0.0);
    }

    @Test
    void preLedgerV2RecordsLoadWithZeroExposure() {
        NbtCompound chunk = new NbtCompound();
        chunk.putInt("x", 9);
        chunk.putInt("z", 9);
        chunk.putInt("state", 0);
        chunk.putInt("fieldContractVersion", 2); // v3 introduced the traversal ledger

        NbtCompound root = new NbtCompound();
        NbtList list = new NbtList();
        list.add(chunk);
        root.put("substrateChunks", list);

        ChunkTensionData restored = ChunkTensionData.fromNbt(root);

        assertEquals(0.0, restored.getTraversalExposure(p(9, 9)), 0.0,
            "A pre-ledger chunk must load as zero exposure, not be quarantined");
    }
}
