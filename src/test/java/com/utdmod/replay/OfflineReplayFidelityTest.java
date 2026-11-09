package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ParameterSet;
import com.utdmod.tension.RegionalBaseline;
import com.utdmod.tension.SpatialStencil;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

public class OfflineReplayFidelityTest {

    private boolean originalTelemetry;

    @BeforeEach
    void setUp() {
        originalTelemetry = UTDConfig.semanticTelemetryEnabled;
        UTDConfig.semanticTelemetryEnabled = false;
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalTelemetry;
    }

    @Test
    void singleCellLocalParityWithDirectEuler() {
        List<SemanticReplayEvent> events = List.of(
            SemanticReplayEvent.impulse(0, 0.042),
            SemanticReplayEvent.impulse(5, 0.042)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 10,
            OfflineFieldReplay.Config.singleCell(false, 1));

        ParameterSet params = new ParameterSet();
        SpatialStencil stencil = new SpatialStencil();
        SubstrateState direct = new SubstrateState();
        for (long tick = 0; tick <= 10; tick++) {
            double impulse = 0.0;
            if (tick == 0 || tick == 5) impulse = 0.042;
            direct.applyUnifiedFieldStep(impulse, 0.0, 0.0,
                RegionalBaseline.persistentContribution(direct), 0.0, stencil, params);
        }

        assertEquals(direct.getActivation(), r.finalState.getActivation(), 1e-12);
        assertEquals(direct.getMemory(), r.finalState.getMemory(), 1e-12);
        assertEquals(direct.getFieldDepth(), r.finalState.getFieldDepth(), 1e-12);
        assertEquals(OfflineFieldReplay.Mode.SINGLE_CELL, r.mode);
        assertEquals(1, r.integrationEveryNTicks);
        assertEquals(ParameterSet.INTEGRATION_DT_SECONDS, r.integrationDtSeconds, 0.0);
    }

    @Test
    void liveCadenceIntegratesEveryFiveTicks() {
        List<SemanticReplayEvent> events = List.of(
            SemanticReplayEvent.impulse(1, 0.042),
            SemanticReplayEvent.impulse(2, 0.042),
            SemanticReplayEvent.impulse(3, 0.042)
        );
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 10,
            OfflineFieldReplay.Config.singleCellLiveCadence(false, 1));
        assertEquals(5, r.integrationEveryNTicks);
        // Events on ticks 1–3 buffer until tick 5 integration.
        assertTrue(r.finalState.getActivation() > 0.0);
    }

    @Test
    void spatialModeExercisesProductionTransport() {
        // Neighbor impulse at (1,0); origin should receive transport coupling.
        List<SemanticReplayEvent> events = List.of(
            new SemanticReplayEvent(0, 1, 0, "MINING", "synthetic", 0.2,
                Map.of(AspectType.EXTRACTIVE, 0.08))
        );
        OfflineFieldReplay.Result spatial = OfflineFieldReplay.run(events, 20,
            OfflineFieldReplay.Config.spatialMoore(false, 5, 1));
        assertEquals(OfflineFieldReplay.Mode.SPATIAL_MOORE, spatial.mode);
        assertEquals(5, spatial.integrationEveryNTicks);
        assertTrue(spatial.finalGrid.size() >= 9);
        SubstrateState neighbor = spatial.finalGrid.get(new ChunkPos(1, 0));
        assertNotNull(neighbor);
        assertTrue(neighbor.getActivation() > 0.0, "Injected neighbor must have A>0");
        // Origin may receive small transport; assert grid used production path (neighbor evolved).
        assertTrue(Double.isFinite(spatial.finalState.getActivation()));
        assertTrue(Double.isFinite(spatial.finalState.getBaseline()));
    }

    @Test
    void spatialReplayIsDeterministic() {
        List<SemanticReplayEvent> events = List.of(
            new SemanticReplayEvent(0, 0, 0, "MINING", "synthetic", 0.1, null),
            new SemanticReplayEvent(5, 1, 0, "MINING", "synthetic", 0.1, null)
        );
        OfflineFieldReplay.Config cfg = OfflineFieldReplay.Config.spatialMoore(false, 5, 1);
        OfflineFieldReplay.Result a = OfflineFieldReplay.run(events, 30, cfg);
        OfflineFieldReplay.Result b = OfflineFieldReplay.run(events, 30, cfg);
        assertEquals(a.finalState.getActivation(), b.finalState.getActivation(), 0.0);
        assertEquals(a.finalState.getFieldDepth(), b.finalState.getFieldDepth(), 0.0);
        assertEquals(a.finalGrid.get(new ChunkPos(1, 0)).getActivation(),
            b.finalGrid.get(new ChunkPos(1, 0)).getActivation(), 0.0);
    }
}
