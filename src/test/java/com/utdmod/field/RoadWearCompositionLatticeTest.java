package com.utdmod.field;

import com.utdmod.core.TerrainMutationSafety;
import com.utdmod.field.RoadWearModel.Composition;
import com.utdmod.field.RoadWearModel.RoadStage;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Regression coverage for D4: composition must evolve monotonically up the lattice
 * {@code NONE < EXPOSED_DIRT < DIRT_PATH < COARSE_DIRT}.
 *
 * <p>The pre-repair road writer only accepted {@code GRASS_BLOCK}/{@code DIRT}. A column already
 * turned into {@code DIRT_PATH} by the trail stage could therefore never reach the
 * {@code COARSE_DIRT} composition that the road stage specifies for material hash
 * {@code [0.65, 0.80)}. These tests pin the lattice, the no-downgrade rule and that exact band.
 */
class RoadWearCompositionLatticeTest {

    @Test
    void latticeIsStrictlyIncreasing() {
        assertEquals(0, RoadWearModel.compositionRank(Composition.NONE));
        assertEquals(1, RoadWearModel.compositionRank(Composition.EXPOSED_DIRT));
        assertEquals(2, RoadWearModel.compositionRank(Composition.DIRT_PATH));
        assertEquals(3, RoadWearModel.compositionRank(Composition.COARSE_DIRT));
    }

    @Test
    void progressionAllowsEqualOrLaterOnly() {
        for (Composition existing : Composition.values()) {
            for (Composition target : Composition.values()) {
                boolean expected = target != Composition.NONE
                    && RoadWearModel.compositionRank(target) >= RoadWearModel.compositionRank(existing);
                assertEquals(expected, RoadWearModel.canProgress(existing, target),
                    existing + " -> " + target);
            }
        }
    }

    @Test
    void theExactDefectTransitionIsAllowed() {
        assertTrue(RoadWearModel.canProgress(Composition.DIRT_PATH, Composition.COARSE_DIRT),
            "a trail-stage path must be able to become the road-stage coarse composition");
        assertTrue(RoadWearModel.canProgress(Composition.EXPOSED_DIRT, Composition.DIRT_PATH));
        assertTrue(RoadWearModel.canProgress(Composition.NONE, Composition.COARSE_DIRT));
    }

    @Test
    void downgradesAndUnknownsAreRefused() {
        assertFalse(RoadWearModel.canProgress(Composition.COARSE_DIRT, Composition.DIRT_PATH));
        assertFalse(RoadWearModel.canProgress(Composition.DIRT_PATH, Composition.EXPOSED_DIRT));
        assertFalse(RoadWearModel.canProgress(Composition.EXPOSED_DIRT, Composition.NONE),
            "road wear must never erase a column back to nothing");
        assertFalse(RoadWearModel.canProgress(null, Composition.DIRT_PATH));
        assertFalse(RoadWearModel.canProgress(Composition.DIRT_PATH, null));
    }

    @Test
    void roadSurfaceRemainsOutsideTheGenericRoadEligibilityRule() {
        // The D4 repair is a progression rule, not a loosening of the ownership/safety contract:
        // terrain that is not natural soil is still not generically wearable.
        assertFalse(TerrainMutationSafety.canWearAsRoad(TerrainMutationSafety.GroundMaterial.ROAD_SURFACE));
        assertFalse(TerrainMutationSafety.canWearAsRoad(TerrainMutationSafety.GroundMaterial.COARSE_DIRT));
        assertFalse(TerrainMutationSafety.canWearAsRoad(TerrainMutationSafety.GroundMaterial.STONE));
    }

    /**
     * The band the previous campaign measured: 12 of 214 worn columns were {@code dirt_path}
     * where the stage-3 specification demanded {@code coarse_dirt}, all with material hash in
     * {@code [0.65, 0.80)}.
     */
    @Test
    void trailToRoadBandNowSpecifiesCoarseDirt() {
        List<int[]> band = new ArrayList<>();
        for (int x = -32; x < 32; x++) {
            for (int z = -32; z < 32; z++) {
                double density = RoadWearModel.unitHash(x, z, 0x51ED);
                double material = RoadWearModel.unitHash(x, z, 0x9E37);
                if (density < 0.74 && material >= 0.65 && material < 0.80) {
                    band.add(new int[] {x, z});
                }
            }
        }

        assertFalse(band.isEmpty(), "test search area must contain the defect band");
        for (int[] coord : band) {
            int x = coord[0];
            int z = coord[1];
            assertEquals(Composition.DIRT_PATH,
                RoadWearModel.compositionFor(x, z, RoadStage.ESTABLISHED_TRAIL),
                "trail stage wears the band as a path");
            assertEquals(Composition.COARSE_DIRT,
                RoadWearModel.compositionFor(x, z, RoadStage.ESTABLISHED_ROAD),
                "road stage requires the band to become coarse dirt");
            assertTrue(RoadWearModel.canProgress(Composition.DIRT_PATH, Composition.COARSE_DIRT),
                "the writer must accept the path -> coarse transition for (" + x + "," + z + ")");
        }
    }

    @Test
    void compositionStaysDeterministicAndStagePure() {
        for (int x = -8; x < 8; x++) {
            for (int z = -8; z < 8; z++) {
                for (RoadStage stage : RoadStage.values()) {
                    assertEquals(RoadWearModel.compositionFor(x, z, stage),
                        RoadWearModel.compositionFor(x, z, stage));
                }
                assertEquals(Composition.NONE,
                    RoadWearModel.compositionFor(x, z, RoadStage.NATURAL));
            }
        }
    }
}
