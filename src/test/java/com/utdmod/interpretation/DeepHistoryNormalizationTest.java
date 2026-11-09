package com.utdmod.interpretation;

import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

public class DeepHistoryNormalizationTest {

    @Test
    void zeroDepthYieldsZeroDeepHistory() {
        assertEquals(0.0, DepthNormalization.deepHistory(0.0), 1e-12);
        assertEquals(0.0, DepthNormalization.deepHistory(-1.0), 1e-12);
        assertEquals(0.0, DepthNormalization.deepHistory(Double.NaN), 1e-12);
    }

    @Test
    void referenceScaleMapsToOne() {
        assertEquals(1.0, DepthNormalization.deepHistory(DepthNormalization.D_REFERENCE), 1e-12);
    }

    @Test
    void aboveReferenceClampsToOne() {
        assertEquals(1.0, DepthNormalization.deepHistory(DepthNormalization.D_REFERENCE * 3.0), 1e-12);
    }

    @Test
    void midScaleIsLinearBelowReference() {
        assertEquals(0.5, DepthNormalization.deepHistory(0.5 * DepthNormalization.D_REFERENCE), 1e-12);
    }

    @Test
    void snapshotIncludesDeepHistoryWithoutRescalingRawD() {
        SubstrateState center = new SubstrateState();
        center.restoreFromPersistence(0.2, 0.1, 0.0, 0.4, 0.05,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.55);
        Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
        ChunkPos pos = new ChunkPos(0, 0);
        snapshot.put(pos, center);

        SubstrateSemantics a = SubstrateInterpretationEngine.computeSemantics(pos, center, snapshot);
        SubstrateSemantics b = SubstrateInterpretationEngine.computeSemantics(pos, center, snapshot);

        assertEquals(DepthNormalization.SCHEMA_VERSION, a.schemaVersion);
        assertEquals(0.4, a.depthRaw, 1e-12);
        assertEquals(0.4, center.getFieldDepth(), 1e-12, "Raw D on substrate must be unchanged");
        assertEquals(DepthNormalization.deepHistory(0.4), a.deepHistory, 1e-12);
        assertEquals(0.55, a.resistance, 1e-12);
        assertEquals(a.deepHistory, b.deepHistory, 1e-12, "Deterministic snapshot");
        assertEquals(a.activation, b.activation, 1e-12);
    }

    @Test
    void prosperityStillUsesRawDepthScale() {
        // Actuator-facing prosperity formula uses raw fieldDepth; deepHistory must not replace it.
        SubstrateState shallow = new SubstrateState();
        shallow.restoreFromPersistence(0.1, 0.1, 0.0, 0.05, 0.0,
            0.0, 0.5, 0.0, 0.5, 0.0, 0.5, 0.5);
        SubstrateState deep = new SubstrateState();
        deep.restoreFromPersistence(0.1, 0.1, 0.0, 2.0, 0.0,
            0.0, 0.5, 0.0, 0.5, 0.0, 0.5, 0.5);

        ChunkPos pos = new ChunkPos(0, 0);
        SubstrateSemantics sShallow = SubstrateInterpretationEngine.computeSemantics(
            pos, shallow, Map.of(pos, shallow));
        SubstrateSemantics sDeep = SubstrateInterpretationEngine.computeSemantics(
            pos, deep, Map.of(pos, deep));

        assertTrue(sDeep.prosperityPotential >= sShallow.prosperityPotential,
            "Raw-D prosperity path should still respond to larger raw Depth");
        assertEquals(1.0, sDeep.deepHistory, 1e-12, "deepHistory clamps above D_REFERENCE");
        assertEquals(2.0, sDeep.depthRaw, 1e-12);
    }
}
