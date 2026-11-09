package com.utdmod.tension;

import com.utdmod.config.UTDConfig;
import com.utdmod.research.AspectContributionTable;
import com.utdmod.research.PerturbationType;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for modal state integration with the production event path.
 * These tests require mock world infrastructure similar to ResourceRegenerationActuatorTest.
 */
public class ModalIntegrationLoopTest {

    private boolean originalModalEnabled;

    @BeforeEach
    public void setUp() {
        originalModalEnabled = UTDConfig.modalEnabled;
        UTDConfig.modalEnabled = true;
    }

    @AfterEach
    public void tearDown() {
        UTDConfig.modalEnabled = originalModalEnabled;
    }

    @Test
    public void C1_miningEventProducesExtractiveContribution() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        // Simulate mining event
        double[] contributions = AspectContributionTable.forPerturbationType(PerturbationType.MINING);
        data.addModalContribution(pos, AspectType.EXTRACTIVE, contributions[AspectType.EXTRACTIVE.index]);

        ModalState modal = data.getOrCreateModalState(pos);
        ModalParams params = new ModalParams();
        modal.integrateStep(params);

        assertTrue(modal.getIntensity(AspectType.EXTRACTIVE) > 0.0, "EXTRACTIVE increased");
        assertEquals(0.0, modal.getIntensity(AspectType.COMBATIVE), 1e-12, "COMBATIVE unchanged");
    }

    @Test
    public void C2_combatEventProducesCombativeContribution() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        // Simulate combat event
        double[] contributions = AspectContributionTable.forPerturbationType(PerturbationType.COMBAT);
        data.addModalContribution(pos, AspectType.COMBATIVE, contributions[AspectType.COMBATIVE.index]);

        ModalState modal = data.getOrCreateModalState(pos);
        ModalParams params = new ModalParams();
        modal.integrateStep(params);

        assertTrue(modal.getIntensity(AspectType.COMBATIVE) > 0.0, "COMBATIVE increased");
        assertEquals(0.0, modal.getIntensity(AspectType.EXTRACTIVE), 1e-12, "EXTRACTIVE unchanged");
    }

    @Test
    public void C3_generalImpulseNotDuplicated() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        // Add general impulse (simulating mining)
        data.addInstantaneousImpulse(pos, 0.042);

        // Add modal contribution
        double[] contributions = AspectContributionTable.forPerturbationType(PerturbationType.MINING);
        data.addModalContribution(pos, AspectType.EXTRACTIVE, contributions[AspectType.EXTRACTIVE.index]);

        // Consume general impulse
        double impulse = data.consumeInstantaneousImpulse(pos);
        assertEquals(0.042, impulse, 1e-12, "General impulse applied exactly once");
    }

    @Test
    public void C4_eventWithZeroModalContributionLeavesModalUnchanged() {
        ChunkTensionData data = new ChunkTensionData();
        ChunkPos pos = new ChunkPos(0, 0);

        // MOVEMENT event has no modal contribution
        double[] contributions = AspectContributionTable.forPerturbationType(PerturbationType.MOVEMENT);
        data.addModalContribution(pos, AspectType.EXTRACTIVE, contributions[AspectType.EXTRACTIVE.index]);
        data.addModalContribution(pos, AspectType.COMBATIVE, contributions[AspectType.COMBATIVE.index]);

        // Add general impulse
        data.addInstantaneousImpulse(pos, 0.0015);

        ModalState modal = data.getOrCreateModalState(pos);
        ModalParams params = new ModalParams();
        modal.integrateStep(params);

        assertEquals(0.0, modal.getIntensity(AspectType.EXTRACTIVE), 1e-12, "EXTRACTIVE unchanged");
        assertEquals(0.0, modal.getIntensity(AspectType.COMBATIVE), 1e-12, "COMBATIVE unchanged");

        // General impulse should still be in the accumulator (not consumed yet)
        double impulse = data.consumeInstantaneousImpulse(pos);
        assertEquals(0.0015, impulse, 1e-12, "General impulse applied");
    }

    @Test
    public void C5_villagerKillProducesHigherCombativeContributionThanMobKill() {
        // Verifies D-MODAL-2 fix: villager kills produce 0.20 COMBATIVE, other kills 0.10.
        double[] villager = AspectContributionTable.forPerturbationType(
                PerturbationType.COMBAT, "minecraft:villager");
        double[] mob = AspectContributionTable.forPerturbationType(
                PerturbationType.COMBAT, "minecraft:zombie");

        assertEquals(0.20, villager[AspectType.COMBATIVE.index], 1e-12,
                "Villager kill: COMBATIVE = 0.20");
        assertEquals(0.10, mob[AspectType.COMBATIVE.index], 1e-12,
                "Mob kill: COMBATIVE = 0.10");
        assertEquals(0.0, villager[AspectType.EXTRACTIVE.index], 1e-12,
                "Villager kill: EXTRACTIVE = 0");
        assertTrue(villager[AspectType.COMBATIVE.index] > mob[AspectType.COMBATIVE.index],
                "Villager kill produces higher COMBATIVE than mob kill");
    }
}
