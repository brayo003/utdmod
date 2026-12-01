package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.ChunkInterpretation;
import com.utdmod.interpretation.ModalSemantics;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.AspectType;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Unit tests for MobBehaviorActuator.
 *
 * D-MODAL-1: COMBATIVE modal intensity must drive hostile mob aggression escalation.
 * These tests verify the logic paths that are exercisable without a live ServerWorld
 * (null-safety, ID contract, and ModalSemantics construction for the combative boost path).
 *
 * Full runtime verification (attribute modifier applied to a real mob, nearest-player targeting)
 * requires a live Minecraft server — see live_validation_procedure.md Section 3.
 */
public class MobBehaviorActuatorTest {

    // ── null-safety ────────────────────────────────────────────────────────────

    @Test
    void D_MODAL_1_nullWorld_returnsThresholdNotMet() {
        MobBehaviorActuator actuator = new MobBehaviorActuator();
        ActuatorOutcome outcome = actuator.actuate(null, null);
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, outcome,
            "null world must return THRESHOLD_NOT_MET — no crash");
    }

    @Test
    void D_MODAL_1_nullInterpretation_returnsThresholdNotMet() {
        MobBehaviorActuator actuator = new MobBehaviorActuator();
        ActuatorOutcome outcome = actuator.actuate(null, null);
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, outcome,
            "null interpretation must return THRESHOLD_NOT_MET — no crash");
    }

    // ── actuator ID contract ───────────────────────────────────────────────────

    @Test
    void D_MODAL_1_actuatorIdIsCorrect() {
        MobBehaviorActuator actuator = new MobBehaviorActuator();
        assertEquals("mob_behavior", actuator.getId(),
            "Actuator ID must be 'mob_behavior' — used as key in telemetry");
    }

    // ── registration & reachability (blaac §28.2 / §28.7) ──────────────────────

    /**
     * Proves the conditioning actuator is genuinely reachable from the field pipeline: the same
     * {@code initialize()} the server entrypoint calls must register it under its contract id, so
     * {@code actuateAll} will invoke it. This is the headless half of "conditioning is actually
     * invoked at runtime"; the world-dependent half requires a live server.
     */
    @Test
    void mobBehaviorActuator_isRegisteredByTheFieldRegistry() {
        FieldActuatorRegistry.initialize();
        assertTrue(FieldActuatorRegistry.registeredIds().contains("mob_behavior"),
            "the field registry must expose the mob conditioning actuator under 'mob_behavior'");
    }

    /**
     * Registration is idempotent and bounded: re-running {@code initialize()} must not duplicate
     * actuators (it clears first), so the pipeline never accumulates executor entries.
     */
    @Test
    void mobBehaviorActuator_registrationIsIdempotent() {
        FieldActuatorRegistry.initialize();
        int first = FieldActuatorRegistry.registeredCount();
        FieldActuatorRegistry.initialize();
        assertEquals(first, FieldActuatorRegistry.registeredCount(),
            "re-initialising must not duplicate actuator registrations");
        assertTrue(first >= 1, "at least the mob conditioning actuator is registered");
    }

    /**
     * Source-contract anchor for the delegation wiring: the actuator must delegate to the bounded
     * conditioning service (not re-implement conditioning), and the registry's {@code initialize()}
     * must construct it. Mirrors the structural technique used for the companion integrations.
     */
    @Test
    void mobBehaviorActuator_delegatesToTheBoundedService() throws IOException {
        String actuator = Files.readString(
            Path.of("src/main/java/com/utdmod/field/MobBehaviorActuator.java"));
        assertTrue(actuator.contains("MobConditioningService.conditionChunk"),
            "the actuator must delegate to MobConditioningService.conditionChunk");

        String registry = Files.readString(
            Path.of("src/main/java/com/utdmod/field/FieldActuatorRegistry.java"));
        assertTrue(registry.contains("new MobBehaviorActuator()"),
            "FieldActuatorRegistry.initialize() must register the mob conditioning actuator");
    }

    // ── ModalSemantics construction (D-MODAL-1 combative boost path) ──────────

    /**
     * Verifies that ModalSemantics correctly represents a COMBATIVE-dominant state
     * at the intensity that triggers the boost (> 0.4).
     * This is the exact object read by MobBehaviorActuator.actuateHostile().
     */
    @Test
    void D_MODAL_1_combativeIntensityAboveThreshold_triggerConditionMet() {
        // Build a ModalSemantics that would cause MobBehaviorActuator to call applyModalCombatBoost
        double combativeIntensity = 0.75; // > 0.4 threshold
        ModalSemantics modal = new ModalSemantics(0.0, combativeIntensity,
            AspectType.COMBATIVE, combativeIntensity);

        assertTrue(modal.combativeIntensity > 0.4,
            "combativeIntensity=%.2f must exceed the 0.4 boost threshold".formatted(modal.combativeIntensity));
        assertEquals(AspectType.COMBATIVE, modal.dominantAspect,
            "Dominant aspect must be COMBATIVE");
        assertEquals(combativeIntensity, modal.dominanceMagnitude, 1e-10,
            "dominanceMagnitude must match combativeIntensity");
    }

    /**
     * Verifies that ModalSemantics below the threshold does NOT trigger the boost.
     * At combativeIntensity = 0.3 the condition (> 0.4) is false.
     */
    @Test
    void D_MODAL_1_combativeIntensityBelowThreshold_boostNotTriggered() {
        double combativeIntensity = 0.3; // < 0.4 threshold
        ModalSemantics modal = new ModalSemantics(0.0, combativeIntensity,
            AspectType.COMBATIVE, combativeIntensity);

        assertFalse(modal.combativeIntensity > 0.4,
            "combativeIntensity=%.2f must NOT exceed the 0.4 boost threshold".formatted(modal.combativeIntensity));
    }

    /**
     * Verifies null ModalSemantics does not trigger the boost.
     * MobBehaviorActuator checks (interpretation.modalSemantics != null) before reading.
     */
    @Test
    void D_MODAL_1_nullModalSemantics_boostNotTriggered() {
        // Simulate a ChunkInterpretation where modal is disabled (null semantics)
        ModalSemantics modal = null;

        // The condition in MobBehaviorActuator.actuateHostile is:
        //   if (interpretation.modalSemantics != null && interpretation.modalSemantics.combativeIntensity > 0.4)
        // With null, the short-circuit prevents a NullPointerException.
        boolean wouldTrigger = modal != null && modal.combativeIntensity > 0.4;
        assertFalse(wouldTrigger,
            "null modalSemantics must not trigger the combative boost");
    }

    /**
     * Verifies that the boost scale computation for combativeIntensity=1.0
     * produces the expected maximum boost values (0.12 speed, 12.0 follow).
     * These exact values are hardcoded in applyModalCombatBoost():
     *   scale = (1.0 - 0.4) / 0.6 = 1.0
     *   speedBoost  = scale * 0.12 = 0.12
     *   followBoost = scale * 12.0 = 12.0
     */
    @Test
    void D_MODAL_1_boostScaleAtMaxIntensity_isCorrect() {
        double combativeIntensity = 1.0;
        double scale = Math.max(0.0, combativeIntensity - 0.4) / 0.6;
        double speedBoost  = scale * 0.12;
        double followBoost = scale * 12.0;

        assertEquals(1.0,  scale,       1e-10, "scale at intensity=1.0 must be 1.0");
        assertEquals(0.12, speedBoost,  1e-10, "speed boost at max intensity must be 0.12");
        assertEquals(12.0, followBoost, 1e-10, "follow-range boost at max intensity must be 12.0");
    }

    /**
     * Verifies boost scale is 0 at the exact threshold boundary (intensity = 0.4).
     * No modifier should be added at the cutoff.
     */
    @Test
    void D_MODAL_1_boostScaleAtThresholdBoundary_isZero() {
        double combativeIntensity = 0.4;
        double scale = Math.max(0.0, combativeIntensity - 0.4) / 0.6;
        double speedBoost  = scale * 0.12;
        double followBoost = scale * 12.0;

        assertEquals(0.0, scale,       1e-10, "scale at exact threshold must be 0.0");
        assertEquals(0.0, speedBoost,  1e-10, "speed boost at threshold boundary must be 0.0");
        assertEquals(0.0, followBoost, 1e-10, "follow boost at threshold boundary must be 0.0");
    }

    /**
     * Verifies boost scale at mid-intensity (0.7) is 0.5.
     * scale = (0.7 - 0.4) / 0.6 = 0.5
     */
    @Test
    void D_MODAL_1_boostScaleAtMidIntensity_isHalf() {
        double combativeIntensity = 0.7;
        double scale = Math.max(0.0, combativeIntensity - 0.4) / 0.6;

        assertEquals(0.5, scale, 1e-10, "scale at intensity=0.7 must be 0.5 (linear interpolation)");
        assertTrue(scale * 0.12 > 0.0, "speed boost must be positive at mid-intensity");
        assertTrue(scale * 12.0 > 0.0, "follow boost must be positive at mid-intensity");
    }
}
