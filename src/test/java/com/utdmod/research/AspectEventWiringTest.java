package com.utdmod.research;

import com.utdmod.config.UTDConfig;
import com.utdmod.tension.AspectType;
import com.utdmod.tension.ChunkTensionData;
import com.utdmod.tension.ModalParams;
import com.utdmod.tension.ModalState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Production-path aspect wiring: {@link ResearchPerturbationBridge#applyAspectContributions}
 * → stored {@link ModalState}, not table lookup alone.
 */
public class AspectEventWiringTest {

    private boolean originalModal;

    @BeforeEach
    void setUp() {
        originalModal = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = true;
    }

    @AfterEach
    void tearDown() {
        UTDConfig.modalEnabled = originalModal;
    }

    private static void assertOnlyChannels(ModalState modal, AspectType... expectedPositive) {
        boolean[] want = new boolean[AspectType.COUNT];
        for (AspectType a : expectedPositive) {
            want[a.index] = true;
            assertTrue(modal.getIntensity(a) > 0.0, a + " should be > 0");
        }
        for (AspectType a : AspectType.values()) {
            if (!want[a.index]) {
                assertEquals(0.0, modal.getIntensity(a), 1e-12, a + " must stay zero");
            }
        }
    }

    private ModalState applyOnce(PerturbationType type, String detail) {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        ResearchPerturbationBridge.applyAspectContributions(data, pos, type, detail);
        ModalState modal = data.getOrCreateModalState(pos);
        modal.integrateStep(new ModalParams());
        return modal;
    }

    @Test
    void enchantAppliesArcaneOnce() {
        assertOnlyChannels(applyOnce(PerturbationType.ENCHANT, "enchanting_table_use"), AspectType.ARCANE);
    }

    @Test
    void ritualAppliesArcaneOnce() {
        assertOnlyChannels(applyOnce(PerturbationType.RITUAL, "ritual_block_activation"), AspectType.ARCANE);
    }

    @Test
    void portalAppliesCombativeAndArcane() {
        assertOnlyChannels(applyOnce(PerturbationType.PORTAL, "nether_portal_ignite"),
            AspectType.COMBATIVE, AspectType.ARCANE);
    }

    @Test
    void sleepAppliesBiological() {
        assertOnlyChannels(applyOnce(PerturbationType.SLEEP, "sleep_relief"), AspectType.BIOLOGICAL);
    }

    @Test
    void bulkBuildAppliesExtractive() {
        assertOnlyChannels(applyOnce(PerturbationType.BULK_BUILD, "bulk_build_placement"), AspectType.EXTRACTIVE);
    }

    @Test
    void deepMiningAppliesExtractive() {
        assertOnlyChannels(applyOnce(PerturbationType.DEEP_MINING, "deep_layer_y<20"), AspectType.EXTRACTIVE);
    }

    @Test
    void forestryAppliesExtractiveAndBiological() {
        assertOnlyChannels(applyOnce(PerturbationType.FORESTRY, "mature_tree"),
            AspectType.EXTRACTIVE, AspectType.BIOLOGICAL);
    }

    @Test
    void zeroVectorTypesProduceZeroContribution() {
        for (PerturbationType type : new PerturbationType[]{
            PerturbationType.MOVEMENT, PerturbationType.FATIGUE, PerturbationType.BOT, PerturbationType.SYNTHETIC
        }) {
            ModalState modal = applyOnce(type, "noop");
            for (AspectType a : AspectType.values()) {
                assertEquals(0.0, modal.getIntensity(a), 1e-12, type + "/" + a);
            }
        }
    }

    @Test
    void thermalAndHydrologicalRemainZeroForAllSupportedTypes() {
        for (PerturbationType type : PerturbationType.values()) {
            double[] v = AspectContributionTable.forPerturbationType(type);
            assertEquals(0.0, v[AspectType.THERMAL.index], 1e-12, type + " THERMAL");
            assertEquals(0.0, v[AspectType.HYDROLOGICAL.index], 1e-12, type + " HYDROLOGICAL");
        }
    }

    @Test
    void duplicateApplicationPrevention_singleCallMatchesTableOnce() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        double expected = AspectContributionTable.forPerturbationType(PerturbationType.ENCHANT)[AspectType.ARCANE.index];

        ResearchPerturbationBridge.applyAspectContributions(data, pos, PerturbationType.ENCHANT, "once");
        // InputAccum holds the raw contribution before integrate; intensity rises after integrate.
        ModalState modal = data.getOrCreateModalState(pos);
        assertEquals(expected, modal.getInputAccum(AspectType.ARCANE), 1e-12,
            "Single apply must deposit table magnitude exactly once");

        // Second accidental apply would double — assert the helper is idempotent only if called once.
        ResearchPerturbationBridge.applyAspectContributions(data, pos, PerturbationType.ENCHANT, "twice");
        assertEquals(2.0 * expected, modal.getInputAccum(AspectType.ARCANE), 1e-12,
            "Two calls deposit twice — callers must invoke once per event");
    }

    @Test
    void modalDisabledLeavesAspectStateUntouched() {
        UTDConfig.modalEnabled = false;
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);
        ResearchPerturbationBridge.applyAspectContributions(data, pos, PerturbationType.ENCHANT, "off");
        // getOrCreate would create empty; ensure no prior contribution
        ModalState modal = data.getModalState(pos);
        assertTrue(modal == null || modal.getInputAccum(AspectType.ARCANE) == 0.0);
    }

    @Test
    void miningMagnitudesUnchangedInTable() {
        assertEquals(0.08, AspectContributionTable.forPerturbationType(PerturbationType.MINING)[AspectType.EXTRACTIVE.index], 1e-12);
        assertEquals(0.05, AspectContributionTable.forPerturbationType(PerturbationType.FORESTRY)[AspectType.EXTRACTIVE.index], 1e-12);
        assertEquals(0.10, AspectContributionTable.forPerturbationType(PerturbationType.COMBAT)[AspectType.COMBATIVE.index], 1e-12);
    }
}
