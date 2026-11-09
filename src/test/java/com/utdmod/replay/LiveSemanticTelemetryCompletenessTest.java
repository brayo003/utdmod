package com.utdmod.replay;

import com.utdmod.config.UTDConfig;
import com.utdmod.core.TensionTraceClock;
import com.utdmod.research.PerturbationType;
import com.utdmod.research.ResearchPerturbationBridge;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ModalParams;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Forensic H2: live semantic telemetry must record production perturbations (not only
 * offline replay) and allow correlation with subsequent field snapshots.
 */
public class LiveSemanticTelemetryCompletenessTest {

    private boolean originalTelemetry;
    private boolean originalModal;
    private boolean originalPersist;

    @BeforeEach
    void setUp() {
        originalTelemetry = UTDConfig.semanticTelemetryEnabled;
        originalModal = UTDConfig.modalEnabled;
        originalPersist = UTDConfig.semanticTelemetryPersist;
        UTDConfig.semanticTelemetryEnabled = true;
        UTDConfig.modalEnabled = true;
        UTDConfig.semanticTelemetryPersist = false;
        SemanticTelemetry.clear();
        TensionTraceClock.setServerTick(100L);
    }

    @AfterEach
    void tearDown() {
        UTDConfig.semanticTelemetryEnabled = originalTelemetry;
        UTDConfig.modalEnabled = originalModal;
        UTDConfig.semanticTelemetryPersist = originalPersist;
        SemanticTelemetry.clear();
        SemanticTelemetry.flushAndClosePersist();
    }

    @Test
    void localPerturbationRecordsSemanticEventOnce() {
        ChunkPos pos = new ChunkPos(2, 3);
        ResearchPerturbationBridge.recordLiveSemanticPerturbation(
            pos, PerturbationType.ENCHANT, "enchanting_table_use", 0.04, null);
        ResearchPerturbationBridge.recordLiveSemanticPerturbation(
            pos, PerturbationType.ENCHANT, "enchanting_table_use", 0.04, null);

        List<Map<String, Object>> buf = SemanticTelemetry.snapshot();
        assertEquals(2, buf.size(), "two distinct live events → two records (no coalescing)");
        Map<String, Object> first = buf.get(0);
        assertEquals(SemanticTelemetrySchema.EVENT_PERTURBATION, first.get("event"));
        assertEquals(100L, ((Number) first.get("tick")).longValue());
        assertEquals(2, ((Number) first.get("chunk_x")).intValue());
        assertEquals(3, ((Number) first.get("chunk_z")).intValue());
        assertEquals("ENCHANT", first.get("event_type"));
        assertEquals(EventProvenance.LIVE_UTD.id, first.get("provenance"));
        assertEquals(0.04, ((Number) first.get("disturbance_magnitude")).doubleValue(), 1e-12);
        assertNotNull(first.get("event_id"), "event_id must be present");
        @SuppressWarnings("unchecked")
        Map<String, Double> aspects = (Map<String, Double>) first.get("aspect_inputs");
        assertNotNull(aspects);
        assertEquals(0.08, aspects.get(AspectType.ARCANE.contractId), 1e-12);
    }

    @Test
    void forestrySemanticRecordIsSingleOriginEvent() {
        ChunkPos center = new ChunkPos(0, 0);
        // Neighbor field effects are not separate observed events.
        ResearchPerturbationBridge.recordLiveSemanticPerturbation(
            center, PerturbationType.FORESTRY, "mature_tree", 0.0085, null);
        assertEquals(1, SemanticTelemetry.size());
        Map<String, Object> rec = SemanticTelemetry.snapshot().get(0);
        assertEquals("FORESTRY", rec.get("event_type"));
        assertEquals(EventProvenance.LIVE_UTD.id, rec.get("provenance"));
    }

    @Test
    void snapshotCorrelatesByTickAndChunk() {
        ChunkPos pos = new ChunkPos(1, 1);
        ResearchPerturbationBridge.recordLiveSemanticPerturbation(
            pos, PerturbationType.MINING, "minecraft:stone", 0.042, null);

        SubstrateState state = new SubstrateState(0.1, 0.0, 0.0, 0.0);
        ModalState modal = new ModalState();
        modal.addInput(AspectType.EXTRACTIVE, 0.08);
        modal.integrateStep(new ModalParams());
        SemanticTelemetry.recordFieldSnapshot(SemanticFieldSnapshot.from(
            100L, 1, 1, state, modal, SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL));

        Map<String, Object> event = SemanticTelemetry.snapshot().get(0);
        Map<String, Object> snap = SemanticTelemetry.snapshot().get(1);
        assertEquals(event.get("tick"), snap.get("tick"));
        assertEquals(event.get("chunk_x"), snap.get("chunk_x"));
        assertEquals(event.get("chunk_z"), snap.get("chunk_z"));
        assertEquals(SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL, snap.get("integration_phase"));
        // Correlation is by tick+chunk (+ event_type/source_id for events). Causal attribution
        // is not claimed solely from temporal proximity of unrelated chunks.
    }

    @Test
    void disabledTelemetryAccumulatesNothing() {
        UTDConfig.semanticTelemetryEnabled = false;
        SemanticTelemetry.clear();
        ResearchPerturbationBridge.recordLiveSemanticPerturbation(
            new ChunkPos(0, 0), PerturbationType.SLEEP, "sleep_relief", -0.02, null);
        SemanticTelemetry.recordFieldSnapshot(SemanticFieldSnapshot.from(
            1L, 0, 0, new SubstrateState(), null));
        assertEquals(0, SemanticTelemetry.size());
    }

    @Test
    void modalDisabledOmitsAspectInputsButStillRecordsEvent() {
        UTDConfig.modalEnabled = false;
        SemanticTelemetry.clear();
        ResearchPerturbationBridge.recordLiveSemanticPerturbation(
            new ChunkPos(0, 0), PerturbationType.MINING, "minecraft:stone", 0.042, null);
        Map<String, Object> rec = SemanticTelemetry.snapshot().get(0);
        assertFalse(rec.containsKey("aspect_inputs"));
        assertEquals(0.042, ((Number) rec.get("disturbance_magnitude")).doubleValue(), 1e-12);
    }
}
