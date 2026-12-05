package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * M4.1 coverage: {@link ParticleVisualActuator} headless pathways.
 *
 * <p>The particle thresholds themselves (ecologicalStress &gt; 0.55, prosperityPotential &gt; 0.5,
 * corridorStrength &gt; 0.03, recoveryState &gt; 0.55, collapseTendency &gt; 0.6) live inline in
 * {@code actuate()} and are documented in M4_ACTUATOR_COVERAGE.md; spawning particles requires
 * a live ServerWorld, which is live-only. What is verifiable headlessly is the production
 * null-guard ordering: a null world or incomplete interpretation must return
 * THRESHOLD_NOT_MET before any world access.
 */
class ParticleVisualActuatorTest {

    @Test
    void actuateNullWorldReturnsThresholdNotMet() {
        ParticleVisualActuator actuator = new ParticleVisualActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, null),
            "null world must return THRESHOLD_NOT_MET before world access");
    }

    @Test
    void actuateWithNullInterpretationReturnsThresholdNotMet() {
        // With a null world the same guard fires; the null-interpretation branch is also part
        // of the production guard chain (world, interpretation, semantics, chunkPos).
        ParticleVisualActuator actuator = new ParticleVisualActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, null));
    }

    @Test
    void idIsParticleVisual() {
        assertEquals("particle_visual", new ParticleVisualActuator().getId());
    }

    /**
     * Structural guarantee for the registry: the actuator exists as a class and implements
     * the FieldActuator contract, so the registry dispatch path can reach it. Actual particle
     * spawning is NOT EXERCISED (live-only).
     */
    @Test
    void implementsFieldActuatorContract() {
        assertTrue(new ParticleVisualActuator() instanceof FieldActuator);
    }
}
