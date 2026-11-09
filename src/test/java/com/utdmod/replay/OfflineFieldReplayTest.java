package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import com.utdmod.interpretation.ModalInterpretationEngine;
import com.utdmod.interpretation.ModalSemantics;
import com.utdmod.tension.AspectType;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Stage D: headless offline replay determinism and scenario catalogue checks.
 */
public class OfflineFieldReplayTest {

    private boolean originalTelemetry;

    @BeforeEach
    void setUp() {
        originalTelemetry = UTDConfig.semanticTelemetryEnabled;
        UTDConfig.semanticTelemetryEnabled = false;
        SemanticTelemetry.clear();
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalTelemetry;
        SemanticTelemetry.clear();
    }

    @Test
    void idleScenarioDecaysTowardQuietState() {
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(
            ScenarioCatalog.eventsFor(ScenarioCatalog.Id.EARLY_SURVIVAL_IDLE),
            200, 50, false);
        assertEquals(0.0, r.finalState.getActivation(), 1e-12);
        assertEquals(0.0, r.finalState.getMemory(), 1e-12);
        assertFalse(r.trajectory.isEmpty());
    }

    @Test
    void stoneMiningBuildsActivationAndExtractiveAspect() {
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(
            ScenarioCatalog.stoneMining(), 400, 100, true);
        assertTrue(r.finalState.getActivation() > 0.01,
            "Mining pulses must raise A: A=" + r.finalState.getActivation());
        assertTrue(r.finalModal.getIntensity(AspectType.EXTRACTIVE) > 0.0);
        assertEquals(0.0, r.finalModal.getIntensity(AspectType.ARCANE), 1e-12);
    }

    @Test
    void equalAggregateIndustrialVsArcaneRemainDistinct() {
        OfflineFieldReplay.Result ind = OfflineFieldReplay.run(
            ScenarioCatalog.industrialEqualAggregate(), 120, 40, true);
        OfflineFieldReplay.Result arc = OfflineFieldReplay.run(
            ScenarioCatalog.arcaneEqualAggregate(), 120, 40, true);

        ModalSemantics sInd = ModalInterpretationEngine.compute(ind.finalModal);
        ModalSemantics sArc = ModalInterpretationEngine.compute(arc.finalModal);
        assertEquals(sInd.totalIntensity, sArc.totalIntensity, 1e-9);
        assertTrue(ModalInterpretationEngine.signaturesDistinguishable(
            sInd.aspectSignature, sArc.aspectSignature, 1e-9));
        assertEquals(AspectType.EXTRACTIVE, sInd.dominantAspect);
        assertEquals(AspectType.ARCANE, sArc.dominantAspect);
    }

    @Test
    void replayIsDeterministic() {
        List<SemanticReplayEvent> events = ScenarioCatalog.combatHotspot();
        OfflineFieldReplay.Result a = OfflineFieldReplay.run(events, 220, 55, true);
        OfflineFieldReplay.Result b = OfflineFieldReplay.run(events, 220, 55, true);
        assertEquals(a.finalState.getActivation(), b.finalState.getActivation(), 0.0);
        assertEquals(a.finalState.getMemory(), b.finalState.getMemory(), 0.0);
        assertEquals(a.finalState.getFieldDepth(), b.finalState.getFieldDepth(), 0.0);
        assertEquals(a.finalModal.getIntensity(AspectType.COMBATIVE),
            b.finalModal.getIntensity(AspectType.COMBATIVE), 0.0);
    }

    @Test
    void jsonlFixtureLoadsAndReplays() throws Exception {
        List<SemanticReplayEvent> events =
            SemanticReplayFixtureLoader.loadPerturbationsFromClasspath("replay/stone_mining_network.jsonl");
        assertEquals(3, events.size());
        assertEquals(AspectType.EXTRACTIVE, events.get(0).aspectInputs.keySet().iterator().next());

        OfflineFieldReplay.Result r = OfflineFieldReplay.run(events, 32, 8, true);
        assertTrue(r.finalState.getActivation() > 0.0);
        assertTrue(r.finalModal.getIntensity(AspectType.EXTRACTIVE) > 0.0);
    }

    @Test
    void semanticTelemetryOptInBuffersRecords() {
        UTDConfig.semanticTelemetryEnabled = true;
        SemanticTelemetry.clear();
        SemanticTelemetry.recordRunMeta("TEST", "unit");
        OfflineFieldReplay.run(ScenarioCatalog.ritualThenRecovery(), 60, 20, true);
        assertTrue(SemanticTelemetry.size() > 1, "Expected meta + snapshots/perturbations");
        assertEquals(SemanticTelemetrySchema.EVENT_RUN_META,
            SemanticTelemetry.snapshot().get(0).get("event"));
        assertFalse((Boolean) SemanticTelemetry.snapshot().get(0).get("contains_chat"));
    }

    @Test
    void semanticTelemetryDisabledIsNoOp() {
        UTDConfig.semanticTelemetryEnabled = false;
        SemanticTelemetry.clear();
        SemanticTelemetry.recordRunMeta("TEST", "unit");
        OfflineFieldReplay.run(ScenarioCatalog.ritualThenRecovery(), 40, 20, true);
        assertEquals(0, SemanticTelemetry.size());
    }
}
