package com.utdmod.marl;

import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/** Headless contract tests for the published-snapshot Minecraft observation adapter. */
class MinecraftObservationContractTest {

    private static SubstrateState state(double a, double m, double d, double b) {
        return new SubstrateState(a, m, 0.0, d, b);
    }

    @Test
    void samplesCurrentAndCardinalPublishedChunksWithMissingZerosAndPresenceMask() {
        Map<ChunkPos, SubstrateState> view = new HashMap<>();
        view.put(new ChunkPos(2, 3), state(0.11, 0.22, 0.33, 0.44));
        view.put(new ChunkPos(2, 2), state(0.51, 0.52, 0.53, 0.54));
        view.put(new ChunkPos(2, 4), state(0.61, 0.62, 0.63, 0.64));
        view.put(new ChunkPos(1, 3), state(0.71, 0.72, 0.73, 0.74));
        // East (3,3) intentionally missing.
        // Distant diagonal chunk must not be read.
        view.put(new ChunkPos(3, 2), state(9.0, 9.0, 9.0, 9.9));

        MinecraftObservation obs = MinecraftObservationAdapter.sampleFromView(
            view, 7L, 123L, 130L, 2, 3, 2 * 16 + 4.0, 3 * 16 + 12.0);

        assertEquals("utd-minecraft-skeleton-obs-v1", obs.schemaId());
        assertEquals(32, obs.features().length);
        assertEquals(7L, obs.publishedEpochId());
        assertEquals(123L, obs.publishedTick());
        assertEquals(130L, obs.sampledServerTick());
        assertEquals(2, obs.chunkX());
        assertEquals(3, obs.chunkZ());
        assertFalse(obs.resourceSupported());
        assertTrue(obs.finite());
        // SELF, N, S, W present; E missing => bits 0,1,2,3.
        assertEquals(0b01111, obs.chunkPresenceMask());
        assertTrue(obs.chunkPresent(0));
        assertTrue(obs.chunkPresent(3));
        assertFalse(obs.chunkPresent(4));

        double[] f = obs.features();
        assertArrayEquals(new double[]{0.11, 0.22, 0.33, 0.44, 0.5, 0.0},
            java.util.Arrays.copyOfRange(f, 0, 6), 1e-12);
        assertArrayEquals(new double[]{0.51, 0.52, 0.53, 0.54, 0.5, 0.0},
            java.util.Arrays.copyOfRange(f, 6, 12), 1e-12);
        assertArrayEquals(new double[]{0.61, 0.62, 0.63, 0.64, 0.5, 0.0},
            java.util.Arrays.copyOfRange(f, 12, 18), 1e-12);
        assertArrayEquals(new double[]{0.71, 0.72, 0.73, 0.74, 0.5, 0.0},
            java.util.Arrays.copyOfRange(f, 18, 24), 1e-12);
        // Missing cardinal chunk: all zeros, including sentinel.
        assertArrayEquals(new double[6],
            java.util.Arrays.copyOfRange(f, 24, 30), 1e-12);
        // Local in-chunk position, not grid position or diagonal chunk values.
        assertEquals(4.0 / 16.0, f[30], 1e-12);
        assertEquals(12.0 / 16.0, f[31], 1e-12);
    }

    @Test
    void rejectsNonFiniteSubstrateAndEntityCoordinates() {
        Map<ChunkPos, SubstrateState> view = new HashMap<>();
        SubstrateState bad = state(0.1, 0.2, 0.3, 0.4);
        // Force a non-finite value through the persistence restoration seam.
        bad.restoreFromPersistence(Double.NaN, 0.2, 0.0, 0.3, 0.4, 0.0,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        view.put(new ChunkPos(0, 0), bad);
        ObservationContractException ex = assertThrows(ObservationContractException.class,
            () -> MinecraftObservationAdapter.sampleFromView(view, 1, 1, 1, 0, 0, 1.0, 1.0));
        assertEquals(ObservationContractException.Reason.NON_FINITE_SUBSTRATE, ex.reason());

        Map<ChunkPos, SubstrateState> clean = Map.of(new ChunkPos(0, 0), state(0, 0, 0, 0));
        ObservationContractException posEx = assertThrows(ObservationContractException.class,
            () -> MinecraftObservationAdapter.sampleFromView(clean, 1, 1, 1, 0, 0,
                Double.NaN, 1.0));
        assertEquals(ObservationContractException.Reason.NON_FINITE_ENTITY_POSITION,
            posEx.reason());
        ObservationContractException nullView = assertThrows(ObservationContractException.class,
            () -> MinecraftObservationAdapter.sampleFromView(null, 1, 1, 1, 0, 0, 0, 0));
        assertEquals(ObservationContractException.Reason.NULL_VIEW, nullView.reason());
        ObservationContractException nullData = assertThrows(ObservationContractException.class,
            () -> MinecraftObservationAdapter.sample(null, 0, 0, 0, 0, 0));
        assertEquals(ObservationContractException.Reason.NULL_DATA, nullData.reason());
    }

    @Test
    void readsAuthoritativeChunkTensionDataViewAndMetadata() {
        ChunkTensionData data = new ChunkTensionData();
        // Documented startup contract: before the first epoch is published,
        // getPublishedSubstrateView() returns the working boundary view.
        data.getOrCreateSubstrateState(new ChunkPos(0, 0)).restoreFromPersistence(
            0.9, 0.9, 0.0, 0.9, 0.9, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.5,
            0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
        MinecraftObservation obs = MinecraftObservationAdapter.sample(data, 0, 0, 4.0, 8.0, 3L);
        assertEquals(0b00001, obs.chunkPresenceMask());
        assertEquals(0.9, obs.features()[0], 1e-12);
        assertEquals(0.0, obs.features()[5], 0.0, "resource sentinel");
        assertEquals(0.25, obs.features()[30], 1e-12);
        assertEquals(0.5, obs.features()[31], 1e-12);
        assertEquals(3L, obs.sampledServerTick());
        assertEquals(data.getPublishedEpochId(), obs.publishedEpochId());
        assertEquals(data.getPublishedTick(), obs.publishedTick());
    }

    @Test
    void contractDeclaresUnsupportedResourceAndLocalPositionSemantics() {
        assertFalse("utd-marl-historical-obs-v1".equals(MinecraftObservationContract.SCHEMA_ID));
        assertTrue(MinecraftObservationContract.UNSUPPORTED_RESOURCE_SEMANTICS.contains("sentinel"));
        assertTrue(MinecraftObservationContract.POSITION_SEMANTICS.contains("Local")
            || MinecraftObservationContract.POSITION_SEMANTICS.contains("local"));
        assertEquals(5, MinecraftObservationContract.RESOURCE_FEATURE_INDEX);
        assertEquals(30, MinecraftObservationContract.POSITION_X_INDEX);
        assertEquals(31, MinecraftObservationContract.POSITION_Y_INDEX);
    }
}
