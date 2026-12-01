package com.utdmod.interpretation;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

/**
 * Regression coverage for D3: surface resolution must treat decorative cover as cover, not as
 * the ground.
 *
 * <p>The pre-repair scan returned the topmost non-air block, so a grass block under short grass,
 * a flower, snow or a leaf canopy was never identified as the surface and never worn. These tests
 * drive the extracted pure resolution rule with synthetic columns; block identity mapping and the
 * actual {@code setBlockState} write are exercised at runtime (the Minecraft block registry cannot
 * be initialised from this source set).
 */
class SpatialSurfaceResolutionTest {

    private static final int AIR = 0;
    private static final int COVER = 1;
    private static final int GROUND = 2;

    /** Resolve a synthetic column described by {@code kindByY}, top-down. */
    private static int resolve(int[] kindByY, int bottomY) {
        int topY = kindByY.length - 1;
        return SpatialBehaviorHelper.resolveGroundY(
            topY,
            bottomY,
            y -> kindByY[y] == AIR,
            y -> kindByY[y] == COVER);
    }

    private static int[] column(int height, int bottomY, int... layersTopDown) {
        int[] kinds = new int[height];
        int y = height - 1;
        for (int layer : layersTopDown) {
            kinds[y--] = layer;
        }
        // Everything below the described layers is solid ground.
        while (y >= bottomY) {
            kinds[y--] = GROUND;
        }
        return kinds;
    }

    @Test
    void shortGrassOverGrassResolvesToTheSoil() {
        int[] kinds = column(80, 0, AIR, AIR, COVER, GROUND);
        assertEquals(76, resolve(kinds, 0),
            "short grass must be skipped and the grass block returned");
    }

    @Test
    void flowerOverGrassResolvesToTheSoil() {
        int[] kinds = column(80, 0, AIR, COVER, GROUND);
        assertEquals(77, resolve(kinds, 0));
    }

    @Test
    void leavesAboveAirAboveGrassResolveToTheSoil() {
        int[] kinds = column(80, 0, AIR, COVER, COVER, AIR, GROUND);
        assertEquals(75, resolve(kinds, 0),
            "a canopy must not act as a road barrier over valid soil");
    }

    @Test
    void snowLayerOverDirtResolvesToTheDirt() {
        int[] kinds = column(80, 0, AIR, COVER, GROUND);
        assertEquals(77, resolve(kinds, 0));
    }

    @Test
    void waterIsNotCoverAndStopsResolution() {
        int[] kinds = column(80, 0, AIR, GROUND, GROUND);
        assertEquals(78, resolve(kinds, 0),
            "a fluid is a real obstruction, not decorative cover: it is returned and then "
                + "rejected by the eligibility rule, never worn through");
    }

    @Test
    void stoneIsNotCoverAndStopsResolution() {
        int[] kinds = column(80, 0, AIR, GROUND, GROUND);
        assertEquals(78, resolve(kinds, 0));
    }

    @Test
    void aPlayerBlockOverGrassStopsAtThePlayerBlock() {
        int[] kinds = column(80, 0, AIR, GROUND, GROUND, GROUND);
        assertEquals(78, resolve(kinds, 0),
            "the first real block is returned; ownership predicates then protect it");
    }

    @Test
    void columnOfOnlyAirAndCoverHasNoGround() {
        int[] kinds = new int[80];
        java.util.Arrays.fill(kinds, COVER);
        kinds[79] = AIR;
        kinds[78] = AIR;
        assertEquals(SpatialBehaviorHelper.NO_GROUND, resolve(kinds, 0));
    }

    @Test
    void coverDirectlyOnAnExistingPathStillResolvesToThePath() {
        int[] kinds = column(80, 0, AIR, COVER, GROUND);
        assertEquals(77, resolve(kinds, 0),
            "the resolver returns the path position; the composition lattice then decides "
                + "whether progression is allowed");
    }
}
