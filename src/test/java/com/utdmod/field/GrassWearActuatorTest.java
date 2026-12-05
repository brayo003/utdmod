package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.interpretation.IntentType;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * M4.1 coverage: {@link GrassWearActuator} headless pathways.
 *
 * <p>Exercises the actual production eligibility gate ({@code isPathEligible} /
 * {@code evaluatePathGate}) used by {@code actuate()}, including the approved thresholds
 * (CORRIDOR_STRENGTH_THRESHOLD = 1e-6, ROAD_FORMATION_THRESHOLD = 0.45,
 * TRAVERSAL_WEAR_THRESHOLD = 31.0) and the null-world guards. No threshold is modified here;
 * the tests pin the production values.
 */
class GrassWearActuatorTest {

    private static final double CORRIDOR = GrassWearActuator.CORRIDOR_STRENGTH_THRESHOLD;
    private static final double ROAD = GrassWearActuator.ROAD_FORMATION_THRESHOLD;
    private static final double TRAVERSAL = GrassWearActuator.TRAVERSAL_WEAR_THRESHOLD;

    // ---- approved threshold values (documented, not changed) ----

    @Test
    void approvedThresholdsHaveTheirProductionValues() {
        assertEquals(1e-6, CORRIDOR, "CORRIDOR_STRENGTH_THRESHOLD is the owner-corrected 1e-6");
        assertEquals(0.45, ROAD, "ROAD_FORMATION_THRESHOLD is 0.45");
        assertEquals(31.0, TRAVERSAL, "TRAVERSAL_WEAR_THRESHOLD is 31.0");
    }

    // ---- isPathEligible: each trigger independently ----

    @Test
    void createRoadIntentAloneEligible() {
        assertTrue(GrassWearActuator.isPathEligible(0.0, 0.0, IntentType.CREATE_ROAD, 0.0));
    }

    @Test
    void corridorStrengthAtThresholdEligible() {
        assertTrue(GrassWearActuator.isPathEligible(CORRIDOR, 0.0, null, 0.0));
        assertFalse(GrassWearActuator.isPathEligible(
            Math.nextDown(CORRIDOR), 0.0, null, 0.0),
            "below the corridor threshold (strictly below the production value) is ineligible");
    }

    @Test
    void roadFormationAtThresholdEligible() {
        assertTrue(GrassWearActuator.isPathEligible(0.0, ROAD, null, 0.0));
        assertFalse(GrassWearActuator.isPathEligible(
            0.0, Math.nextDown(ROAD), null, 0.0));
    }

    @Test
    void traversalExposureAtThresholdEligible() {
        assertTrue(GrassWearActuator.isPathEligible(0.0, 0.0, null, TRAVERSAL));
        assertFalse(GrassWearActuator.isPathEligible(
            0.0, 0.0, null, Math.nextDown(TRAVERSAL)));
    }

    @Test
    void nothingSatisfiedIsIneligible() {
        assertFalse(GrassWearActuator.isPathEligible(0.0, 0.0, null, 0.0));
        assertFalse(GrassWearActuator.isPathEligible(0.0, 0.0, IntentType.EXPLORE, 0.0));
    }

    @Test
    void backwardCompatibleOverloadBehavesAsTraversalZero() {
        // The two-argument... (three-argument) legacy overload must equal the full overload
        // with traversalExposure = 0.
        assertEquals(
            GrassWearActuator.isPathEligible(CORRIDOR, ROAD, IntentType.CREATE_ROAD, 0.0),
            GrassWearActuator.isPathEligible(CORRIDOR, ROAD, IntentType.CREATE_ROAD));
    }

    // ---- evaluatePathGate: flag decomposition ----

    @Test
    void gateFlagsDecomposePerCondition() {
        GrassWearActuator.PathWearResult gate =
            GrassWearActuator.evaluatePathGate(CORRIDOR, ROAD, IntentType.CREATE_ROAD, TRAVERSAL);
        assertTrue(gate.corridorPass);
        assertTrue(gate.roadPass);
        assertTrue(gate.traversalPass);
        assertTrue(gate.intentPass);
        assertTrue(gate.eligible);
    }

    @Test
    void gateEligibleWhenExactlyOneConditionHolds() {
        GrassWearActuator.PathWearResult corridorOnly =
            GrassWearActuator.evaluatePathGate(CORRIDOR, 0.0, null, 0.0);
        assertTrue(corridorOnly.corridorPass);
        assertFalse(corridorOnly.roadPass);
        assertFalse(corridorOnly.traversalPass);
        assertFalse(corridorOnly.intentPass);
        assertTrue(corridorOnly.eligible);
    }

    @Test
    void gateIneligibleWhenNoConditionHolds() {
        GrassWearActuator.PathWearResult none =
            GrassWearActuator.evaluatePathGate(0.0, 0.0, IntentType.EXPLORE, 0.0);
        assertFalse(none.eligible);
        assertFalse(none.corridorPass);
        assertFalse(none.roadPass);
        assertFalse(none.traversalPass);
        assertFalse(none.intentPass);
    }

    // ---- telemetry seam ----

    @Test
    void telemetryGateIsNullWhenTelemetryDisabled() {
        assertNull(GrassWearActuator.telemetryGateOrNull(false, CORRIDOR, ROAD,
            IntentType.CREATE_ROAD, TRAVERSAL));
        assertNotNull(GrassWearActuator.telemetryGateOrNull(true, CORRIDOR, ROAD,
            IntentType.CREATE_ROAD, TRAVERSAL));
        assertNull(GrassWearActuator.telemetryTraceOrNull(false));
        assertNotNull(GrassWearActuator.telemetryTraceOrNull(true));
    }

    @Test
    void telemetryGateMatchesEligibilityOfFullGate() {
        GrassWearActuator.PathWearResult gated =
            GrassWearActuator.telemetryGateOrNull(true, 0.0, ROAD, null, 0.0);
        assertNotNull(gated);
        assertTrue(gated.eligible);
        assertEquals(GrassWearActuator.isPathEligible(0.0, ROAD, null, 0.0), gated.eligible);
    }

    // ---- actuate() null guards (production pathway) ----

    @Test
    void actuateNullWorldReturnsThresholdNotMet() {
        GrassWearActuator actuator = new GrassWearActuator();
        assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, actuator.actuate(null, null),
            "null world must return before any world access");
    }

    @Test
    void actuateIdIsGrassWear() {
        assertEquals("grass_wear", new GrassWearActuator().getId());
    }
}
