package com.utdmod.interpretation;

import com.utdmod.tension.SubstrateState;
import com.utdmod.tension.SpatialStencil;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Direction and containment rules for a traversal-worn path segment.
 *
 * <p>A walked corridor must produce a cardinal segment that stays inside the chunk. A diagonal
 * direction would leave the chunk partway through the span and create a dashed, half-inside
 * trail that cannot be attributed to the chunk's own eligibility decision.
 */
class TraversalWearDirectionTest {

    @Test
    void dominantXAxisWearIsCardinalAndHorizontal() {
        ChunkInterpretation interpretation = interpretation(new ChunkPos(0, 0),
            32.0, 30.0, 2.0);

        SpatialBehaviorHelper.CorridorDirection dir =
            SpatialBehaviorHelper.resolvePathDirection(null, interpretation);

        assertNotEquals(0, dir.stepX(), "Dominant X axis must wear along X");
        assertEquals(0, dir.stepZ(), "Wear must be cardinal, not diagonal");
        assertTrue(dir.strength() >= 32.0,
            "Ledger strength must dominate a weak substrate corridor for a walked chunk");
    }

    @Test
    void dominantZAxisWearIsCardinalAndVertical() {
        ChunkInterpretation interpretation = interpretation(new ChunkPos(0, 0),
            32.0, 1.0, 31.0);

        SpatialBehaviorHelper.CorridorDirection dir =
            SpatialBehaviorHelper.resolvePathDirection(null, interpretation);

        assertEquals(0, dir.stepX(), "Wear must be cardinal, not diagonal");
        assertNotEquals(0, dir.stepZ(), "Dominant Z axis must wear along Z");
    }

    @Test
    void chunkWithoutTraversalFallsBackToSubstrateDirection() {
        ChunkInterpretation interpretation = interpretation(new ChunkPos(0, 0),
            0.0, 0.0, 0.0);

        SpatialBehaviorHelper.CorridorDirection dir =
            SpatialBehaviorHelper.resolvePathDirection(null, interpretation);

        // No ledger: the pre-existing corridor resolution decides, unchanged.
        SpatialBehaviorHelper.CorridorDirection substrate =
            SpatialBehaviorHelper.resolveCorridorDirection(null, interpretation);
        assertEquals(substrate.stepX(), dir.stepX());
        assertEquals(substrate.stepZ(), dir.stepZ());
    }

    private static ChunkInterpretation interpretation(ChunkPos pos, double exposure,
                                                      double axisX, double axisZ) {
        SubstrateState state = new SubstrateState(0.02, 0.01, 0.005, 0.002);
        Map<ChunkPos, SubstrateState> map = new HashMap<>();
        map.put(pos, state);
        SpatialStencil stencil = SpatialStencil.fromChunkNeighbors(pos, state, map);
        SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(pos, state, map);
        return new ChunkInterpretation(pos, state, stencil, semantics, null, null,
            exposure, axisX, axisZ);
    }
}
