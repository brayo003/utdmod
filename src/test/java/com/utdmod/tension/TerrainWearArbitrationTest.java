package com.utdmod.tension;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.core.TerrainMutationSafety.GroundMaterial;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Decision D1 regression coverage: an active durable-wear claim in the existing
 * {@link SpatialTrafficLedger} blocks ecological ground restoration at the claimed column
 * ({@code DIRT}/{@code COARSE_DIRT} -> {@code GRASS_BLOCK}), while unclaimed or expired columns
 * remain restorable and the road-wear path keeps its write authority.
 *
 * <p>Like {@link SpatialRoadWearTest}, these tests exercise the world-free decision/persistence
 * layers; the {@code ServerWorld} block write itself is covered at runtime.
 */
class TerrainWearArbitrationTest {

    // Forensic conflict positions, chunk (0,-1):
    // (10, -6) has local (10,10) -> cell 10; (13, -12) has local (13,4) -> cell 7.
    private static final double CLAIM_X = 10.0;
    private static final double CLAIM_Z = -6.0;
    private static final double OTHER_CELL_X = 13.0;
    private static final double OTHER_CELL_Z = -12.0;
    private static final ChunkPos CHUNK = new ChunkPos(0, -1);

    private static SpatialTrafficLedger ledgerWithClaimAt(ChunkTensionData data,
                                                          double x, double z,
                                                          double wear) {
        SpatialTrafficLedger ledger = data.getOrCreateSpatialTraffic(chunkPosAt(x, z));
        int cell = SpatialTrafficLedger.cellIndexAt(x, z);
        assertTrue(cell >= 0 && cell < SpatialTrafficLedger.CELLS, "test cell must be valid");
        ledger.raiseDurableWear(cell, wear);
        return ledger;
    }

    private static ChunkPos chunkPosAt(double x, double z) {
        return new ChunkPos(
            (int) Math.floorDiv((long) Math.floor(x), 16L),
            (int) Math.floorDiv((long) Math.floor(z), 16L));
    }

    // -----------------------------------------------------------------------
    // 1. Active claim rejects restoration
    // -----------------------------------------------------------------------

    @Test
    void activeDurableWearClaimRejectsEcologicalRestoration() {
        ChunkTensionData data = new ChunkTensionData();
        ledgerWithClaimAt(data, CLAIM_X, CLAIM_Z, 18.756);

        assertTrue(TerrainMutationSafety.isRoadClaimedAt(data, CLAIM_X, CLAIM_Z),
            "a cell with durableWear > 0.0 must hold an active road claim");
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z),
            "restoration of DIRT must be rejected while the durable-wear claim is active");
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.COARSE_DIRT, data, CLAIM_X, CLAIM_Z),
            "restoration of COARSE_DIRT must be rejected while the durable-wear claim is active");
    }

    // -----------------------------------------------------------------------
    // 2. No claim permits restoration (subject to existing safety rules)
    // -----------------------------------------------------------------------

    @Test
    void noDurableWearClaimPermitsEcologicalRestoration() {
        ChunkTensionData data = new ChunkTensionData();

        assertFalse(TerrainMutationSafety.isRoadClaimedAt(data, CLAIM_X, CLAIM_Z),
            "a chunk with no spatial ledger has no road claim");
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z),
            "DIRT remains restorable when no durable-wear claim exists");
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.COARSE_DIRT, data, CLAIM_X, CLAIM_Z),
            "COARSE_DIRT remains restorable when no durable-wear claim exists");

        // An existing ledger with zero durable wear is also unclaimed.
        data.getOrCreateSpatialTraffic(CHUNK);
        assertFalse(TerrainMutationSafety.isRoadClaimedAt(data, CLAIM_X, CLAIM_Z),
            "a zero-wear cell is not claimed");
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z),
            "zero durable wear must not block restoration");

        // Existing safety protections stay intact: only recoverable transitional ground is
        // eligible, and the established road surface is never restorable even when unclaimed.
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.ROAD_SURFACE, data, CLAIM_X, CLAIM_Z),
            "DIRT_PATH remains protected regardless of claim state");
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.GRASS_BLOCK, data, CLAIM_X, CLAIM_Z),
            "non-recoverable materials remain ineligible");
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.OTHER, data, CLAIM_X, CLAIM_Z));
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                null, null, CLAIM_X, CLAIM_Z),
            "missing material/state must not allow restoration");
    }

    // -----------------------------------------------------------------------
    // 3. Expired claim permits restoration
    // -----------------------------------------------------------------------

    @Test
    void expiredDurableWearClaimRestoresEligibility() {
        ChunkTensionData data = new ChunkTensionData();
        ledgerWithClaimAt(data, CLAIM_X, CLAIM_Z, 0.51);
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z),
            "claim must block restoration before expiry");

        int steps = 0;
        while (TerrainMutationSafety.isRoadClaimedAt(data, CLAIM_X, CLAIM_Z)) {
            data.decayTraversalExposure();
            steps++;
            assertTrue(steps < 10_000, "durable wear must decay to zero without extra state");
        }
        assertTrue(steps > 1, "the test wear must span more than one decay step");

        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z),
            "restoration becomes eligible once durable wear decays to zero");
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.COARSE_DIRT, data, CLAIM_X, CLAIM_Z),
            "COARSE_DIRT restoration also resumes after expiry");
    }

    // -----------------------------------------------------------------------
    // 4. Persisted claim continues to block
    // -----------------------------------------------------------------------

    @Test
    void persistedDurableWearClaimSurvivesRoundTripAndStillBlocksRestoration() {
        ChunkTensionData data = new ChunkTensionData();
        ledgerWithClaimAt(data, CLAIM_X, CLAIM_Z, 25.0);

        NbtCompound nbt = data.writeNbt(new NbtCompound());
        ChunkTensionData restored = ChunkTensionData.fromNbt(nbt);

        SpatialTrafficLedger restoredLedger = restored.getSpatialTraffic(CHUNK);
        assertNotNull(restoredLedger, "spatial ledger must persist through NBT round trip");
        assertTrue(TerrainMutationSafety.isRoadClaimedAt(restored, CLAIM_X, CLAIM_Z),
            "restored claim must remain active");
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, restored, CLAIM_X, CLAIM_Z),
            "persisted claim must continue to reject restoration");

        // Persistence preserves expiry too: after the restored wear decays to zero, restoration
        // is eligible again.
        while (TerrainMutationSafety.isRoadClaimedAt(restored, CLAIM_X, CLAIM_Z)) {
            restored.decayTraversalExposure();
        }
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, restored, CLAIM_X, CLAIM_Z),
            "restored claim must expire through the normal decay path");
    }

    // -----------------------------------------------------------------------
    // 5. Different position does not block
    // -----------------------------------------------------------------------

    @Test
    void claimAtAnotherPositionDoesNotBlockUnclaimedTarget() {
        ChunkTensionData data = new ChunkTensionData();
        ledgerWithClaimAt(data, CLAIM_X, CLAIM_Z, 30.0);

        // Same cell in the same chunk: blocked.
        assertTrue(TerrainMutationSafety.isRoadClaimedAt(data, 11.0, -7.0),
            "a position in the claimed cell shares the cell claim");
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, 11.0, -7.0));

        // Different cell in the same chunk: not blocked.
        assertFalse(TerrainMutationSafety.isRoadClaimedAt(
                data, OTHER_CELL_X, OTHER_CELL_Z),
            "a different cell in the same chunk is not claimed");
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, OTHER_CELL_X, OTHER_CELL_Z),
            "a claim at another position must not block restoration at the target");

        // Same local cell index in a different chunk: not blocked (claims are per-chunk).
        assertFalse(TerrainMutationSafety.isRoadClaimedAt(data, 26.0, -6.0),
            "the same local cell in another chunk is not claimed");
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, 26.0, -6.0),
            "a claim in another chunk must not block restoration at the target");
    }

    // -----------------------------------------------------------------------
    // 6. Exact expiry boundary semantics
    // -----------------------------------------------------------------------

    @Test
    void durableWearExpiryBoundaryFollowsLedgerPruneAndIntegrationStepSemantics() {
        // Ledger prune boundary: decay keeps a value at exactly WEAR_PRUNE_EPSILON (0.5) and
        // prunes only values strictly below it.
        SpatialTrafficLedger boundary = new SpatialTrafficLedger();
        int cell = SpatialTrafficLedger.cellIndexAt(CLAIM_X, CLAIM_Z);
        boundary.raiseDurableWear(cell, 1.0);
        boundary.decay(1.0, 0.5);
        assertEquals(0.5, boundary.getDurableWear(cell), 0.0,
            "a decay step landing exactly on 0.5 is retained");
        assertTrue(TerrainMutationSafety.isRoadClaimedAt(
                boundary, CLAIM_X, CLAIM_Z),
            "durableWear == 0.5 still satisfies the > 0.0 active-claim threshold");

        boundary.decay(1.0, 0.5);
        assertEquals(0.0, boundary.getDurableWear(cell), 0.0,
            "the next decay step falls below 0.5 and prunes to zero");
        assertFalse(TerrainMutationSafety.isRoadClaimedAt(
                boundary, CLAIM_X, CLAIM_Z),
            "pruned durable wear is no longer a claim");

        // Actual integration-step expiry: a claim at exactly the epsilon (0.5) expires on the
        // first production decay step, before which it is still active.
        ChunkTensionData data = new ChunkTensionData();
        ledgerWithClaimAt(data, CLAIM_X, CLAIM_Z, 0.5);
        assertTrue(TerrainMutationSafety.isRoadClaimedAt(data, CLAIM_X, CLAIM_Z),
            "claim is active immediately before the expiry step");
        assertFalse(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z));

        data.decayTraversalExposure();

        assertFalse(TerrainMutationSafety.isRoadClaimedAt(data, CLAIM_X, CLAIM_Z),
            "claim expires on the first integration decay step once wear drops below 0.5");
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z),
            "restoration is eligible on the tick boundary immediately after expiry");
    }

    // -----------------------------------------------------------------------
    // 7. Road-wear stability / no oscillation while claimed
    // -----------------------------------------------------------------------

    @Test
    void repeatedRoadWearAndRestorationAttemptsDoNotOscillateWhileClaimed() {
        ChunkTensionData data = new ChunkTensionData();
        ledgerWithClaimAt(data, CLAIM_X, CLAIM_Z, 18.756);

        GroundMaterial state = GroundMaterial.GRASS_BLOCK;
        int transitions = 0;
        int restorationAccepted = 0;
        for (int attempt = 0; attempt < 100; attempt++) {
            // Road wear keeps write authority over the claimed column.
            if (TerrainMutationSafety.canWearAsRoad(state)
                && TerrainMutationSafety.isRoadClaimedAt(data, CLAIM_X, CLAIM_Z)) {
                if (state != GroundMaterial.DIRT) {
                    state = GroundMaterial.DIRT;
                    transitions++;
                }
            }
            // Ecological restoration attempts are rejected while the claim is active.
            if (TerrainMutationSafety.isRestorationAllowed(
                    state, data, CLAIM_X, CLAIM_Z)) {
                state = GroundMaterial.GRASS_BLOCK;
                restorationAccepted++;
                transitions++;
            }
        }

        assertEquals(0, restorationAccepted,
            "no restoration may be accepted while the durable-wear claim is active");
        assertEquals(1, transitions,
            "the column must settle to DIRT with no repeated ROAD_WEAR/GROUND_RESTORATION flips");
        assertEquals(GroundMaterial.DIRT, state,
            "the claimed column remains road-worn throughout");
    }

    @Test
    void ecologyRestoreBeforeRoadClaimIsAllowedThenClaimStabilizesColumn() {
        ChunkTensionData data = new ChunkTensionData();

        // Unclaimed DIRT may be restored to GRASS_BLOCK by ecology first.
        assertTrue(TerrainMutationSafety.isRestorationAllowed(
                GroundMaterial.DIRT, data, CLAIM_X, CLAIM_Z),
            "ecology may restore an unclaimed column");
        GroundMaterial state = GroundMaterial.GRASS_BLOCK;

        // A later road pass raises durable wear and claims the cell; road wear may re-wear grass.
        ledgerWithClaimAt(data, CLAIM_X, CLAIM_Z, 18.756);
        assertTrue(TerrainMutationSafety.canWearAsRoad(state),
            "road wear retains write authority on claimed grass");
        state = GroundMaterial.DIRT;

        // Subsequent ecology attempts stay rejected under the claim.
        for (int attempt = 0; attempt < 20; attempt++) {
            assertFalse(TerrainMutationSafety.isRestorationAllowed(
                    state, data, CLAIM_X, CLAIM_Z));
        }
        assertEquals(GroundMaterial.DIRT, state,
            "after a road claim the column must not toggle back to grass");
    }
}
