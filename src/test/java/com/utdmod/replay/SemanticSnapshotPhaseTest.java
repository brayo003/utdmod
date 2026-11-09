package com.utdmod.replay;

import com.utdmod.tension.AspectType;
import com.utdmod.tension.ModalParams;
import com.utdmod.tension.ModalState;
import com.utdmod.tension.SubstrateState;
import org.junit.jupiter.api.Test;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Forensic H3: snapshots must declare which integration phase they represent and must not
 * silently mix post-substrate substrate values with pre-modal-step aspect values under the
 * production contract (post_substrate_post_modal).
 */
public class SemanticSnapshotPhaseTest {

    @Test
    void snapshotDistinguishesPreAndPostModalAspectValues() {
        SubstrateState postSubstrate = new SubstrateState(0.2, 0.05, 0.0, 0.01);
        ModalState modal = new ModalState();
        modal.addInput(AspectType.EXTRACTIVE, 0.08);

        // Pre-modal-step intensities are still the prior integrated values (zero here).
        SemanticFieldSnapshot pre = SemanticFieldSnapshot.from(
            5L, 0, 0, postSubstrate, modal, SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_PRE_MODAL);
        assertEquals(0.0, pre.aspectIntensities.get(AspectType.EXTRACTIVE), 1e-12);
        assertEquals(SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_PRE_MODAL, pre.integrationPhase);

        modal.integrateStep(new ModalParams());
        SemanticFieldSnapshot post = SemanticFieldSnapshot.from(
            5L, 0, 0, postSubstrate, modal, SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL);

        assertEquals(0.2, post.activation, 1e-12);
        assertTrue(post.aspectIntensities.get(AspectType.EXTRACTIVE) > 0.0,
            "post-modal snapshot must reflect integrateStep");
        assertEquals(SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL, post.integrationPhase);
        assertEquals(SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL,
            post.toMap().get("integration_phase"));
    }

    @Test
    void offlineReplayEmitsPostModalPhase() {
        EnumMap<AspectType, Double> aspects = new EnumMap<>(AspectType.class);
        aspects.put(AspectType.EXTRACTIVE, 0.08);
        SemanticReplayEvent ev = new SemanticReplayEvent(
            0L, 0, 0, "MINING", "stone", 0.042, aspects);
        OfflineFieldReplay.Result r = OfflineFieldReplay.run(List.of(ev), 5, 1, true);
        assertFalse(r.trajectory.isEmpty());
        SemanticFieldSnapshot last = r.trajectory.get(r.trajectory.size() - 1);
        assertEquals(SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL, last.integrationPhase);
        assertTrue(last.aspectIntensities.getOrDefault(AspectType.EXTRACTIVE, 0.0) > 0.0);
        assertTrue(last.activation > 0.0);
    }

    @Test
    void defaultFromHelperUsesPostModalPhase() {
        SemanticFieldSnapshot s = SemanticFieldSnapshot.from(1L, 0, 0, new SubstrateState(), null);
        assertEquals(SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL, s.integrationPhase);
        Map<String, Object> m = s.toMap();
        assertEquals(SemanticFieldSnapshot.PHASE_POST_SUBSTRATE_POST_MODAL, m.get("integration_phase"));
    }
}
