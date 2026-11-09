package com.utdmod.tension;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

/**
 * Tests for ModalState evolution equations.
 * Validates the modal substrate dynamics independently of the production event path.
 */
public class ModalStateTest {

    @Test
    public void B1_neutralInitialState() {
        ModalState modal = new ModalState();
        assertEquals(0.0, modal.getIntensity(AspectType.EXTRACTIVE), 1e-12);
        assertEquals(0.0, modal.getIntensity(AspectType.COMBATIVE), 1e-12);
        assertEquals(0.0, modal.getInputAccum(AspectType.EXTRACTIVE), 1e-12);
        assertEquals(0.0, modal.getInputAccum(AspectType.COMBATIVE), 1e-12);
    }

    @Test
    public void B2_singleInjectionAndDecay() {
        ModalState modal = new ModalState();
        ModalParams params = new ModalParams();

        // Inject x = 0.08 for 1 step
        modal.addInput(AspectType.EXTRACTIVE, 0.08);
        modal.integrateStep(params);
        double I1 = modal.getIntensity(AspectType.EXTRACTIVE);
        assertTrue(I1 > 0.0, "Injection had effect");
        assertTrue(I1 < 0.08, "Formation term < x (due to σ saturation and (1-I) factor)");

        // 1000 steps of zero input
        for (int i = 0; i < 1000; i++) {
            modal.integrateStep(params);
        }
        double I_after = modal.getIntensity(AspectType.EXTRACTIVE);
        assertTrue(I_after < I1, "Decayed");
        assertTrue(I_after >= 0.0, "Never negative");
    }

    @Test
    public void B3_saturationAtOne() {
        ModalState modal = new ModalState();
        ModalParams params = new ModalParams();

        // Force I close to 1.0
        modal.setIntensity(AspectType.EXTRACTIVE, 0.999);
        // Inject large input
        modal.addInput(AspectType.EXTRACTIVE, 10.0);
        modal.integrateStep(params);
        assertTrue(modal.getIntensity(AspectType.EXTRACTIVE) <= 1.0, "Clamp holds");
    }

    @Test
    public void B4_halfLifeVerificationForExtractive() {
        ModalState modal = new ModalState();
        ModalParams params = new ModalParams();

        // 100 steps with x=0.05 to reach steady state
        for (int i = 0; i < 100; i++) {
            modal.addInput(AspectType.EXTRACTIVE, 0.05);
            modal.integrateStep(params);
        }
        double I_at_100 = modal.getIntensity(AspectType.EXTRACTIVE);

        // 693 steps zero input (expected half-life for λ=0.001)
        for (int i = 0; i < 693; i++) {
            modal.integrateStep(params);
        }
        double I_at_793 = modal.getIntensity(AspectType.EXTRACTIVE);

        // I_at_793 should be approximately I_at_100 / 2
        double expected = I_at_100 / 2.0;
        double error = Math.abs(I_at_793 - expected);
        assertTrue(error < 0.05, "Half-life within 5% tolerance (error=" + error + ")");
    }

    @Test
    public void B5_independentAspectEvolution() {
        ModalState modal = new ModalState();
        ModalParams params = new ModalParams();

        // Inject EXTRACTIVE, not COMBATIVE
        modal.addInput(AspectType.EXTRACTIVE, 0.08);
        modal.integrateStep(params);
        assertTrue(modal.getIntensity(AspectType.EXTRACTIVE) > 0.0, "EXTRACTIVE increased");
        assertEquals(0.0, modal.getIntensity(AspectType.COMBATIVE), 1e-12, "COMBATIVE unchanged");

        // Inject COMBATIVE, not EXTRACTIVE
        ModalState modal2 = new ModalState();
        modal2.addInput(AspectType.COMBATIVE, 0.10);
        modal2.integrateStep(params);
        assertTrue(modal2.getIntensity(AspectType.COMBATIVE) > 0.0, "COMBATIVE increased");
        assertEquals(0.0, modal2.getIntensity(AspectType.EXTRACTIVE), 1e-12, "EXTRACTIVE unchanged");
    }

    @Test
    public void B6_multiAspectCoexistence() {
        ModalState modal = new ModalState();
        ModalParams params = new ModalParams();

        for (int i = 0; i < 50; i++) {
            modal.addInput(AspectType.EXTRACTIVE, 0.08);
            modal.addInput(AspectType.COMBATIVE, 0.10);
            modal.integrateStep(params);
        }
        assertTrue(modal.getIntensity(AspectType.EXTRACTIVE) > 0.0, "EXTRACTIVE present");
        assertTrue(modal.getIntensity(AspectType.COMBATIVE) > 0.0, "COMBATIVE present");
        // Both aspects coexist; neither erases the other
    }

    @Test
    public void B7_inputAccumResetsAfterIntegration() {
        ModalState modal = new ModalState();
        ModalParams params = new ModalParams();

        modal.addInput(AspectType.EXTRACTIVE, 0.08);
        modal.integrateStep(params);
        assertEquals(0.0, modal.getInputAccum(AspectType.EXTRACTIVE), 1e-12, "Consumed and reset");
    }
}
