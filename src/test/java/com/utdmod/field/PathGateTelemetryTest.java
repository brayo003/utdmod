package com.utdmod.field;

import com.utdmod.interpretation.IntentType;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * Per-branch eligibility telemetry for {@link GrassWearActuator}.
 *
 * <p>The gate is observational: it reports exactly which condition allowed or denied a path
 * mutation so a live experiment can distinguish "no request" from "corridor too weak" from
 * "surface invalid". It must never be read by the decision path.
 */
class PathGateTelemetryTest {

    @Test
    void deniedGateReportsAllBranchesFalse() {
        GrassWearActuator.PathWearResult denied =
            GrassWearActuator.evaluatePathGate(0.0, 0.0, (IntentType) null, 16.0);

        assertFalse(denied.eligible);
        assertFalse(denied.corridorPass);
        assertFalse(denied.roadPass);
        assertFalse(denied.traversalPass);
        assertFalse(denied.intentPass);
    }

    @Test
    void traversalBranchAloneCanAuthoriseWear() {
        GrassWearActuator.PathWearResult traversal =
            GrassWearActuator.evaluatePathGate(0.0, 0.0, (IntentType) null,
                GrassWearActuator.TRAVERSAL_WEAR_THRESHOLD);

        assertTrue(traversal.eligible);
        assertTrue(traversal.traversalPass);
        assertFalse(traversal.corridorPass);
        assertFalse(traversal.roadPass);
        assertFalse(traversal.intentPass);
    }

    @Test
    void corridorAndRoadBranchesRemainIndependent() {
        GrassWearActuator.PathWearResult corridor =
            GrassWearActuator.evaluatePathGate(
                GrassWearActuator.CORRIDOR_STRENGTH_THRESHOLD, 0.0, (IntentType) null, 0.0);
        assertTrue(corridor.eligible);
        assertTrue(corridor.corridorPass);
        assertFalse(corridor.traversalPass);

        GrassWearActuator.PathWearResult road =
            GrassWearActuator.evaluatePathGate(
                0.0, GrassWearActuator.ROAD_FORMATION_THRESHOLD, (IntentType) null, 0.0);
        assertTrue(road.eligible);
        assertTrue(road.roadPass);
        assertFalse(road.traversalPass);
    }

    @Test
    void explicitRoadIntentStillAuthorisesWithoutHistory() {
        GrassWearActuator.PathWearResult intent =
            GrassWearActuator.evaluatePathGate(0.0, 0.0, IntentType.CREATE_ROAD, 0.0);

        assertTrue(intent.eligible);
        assertTrue(intent.intentPass);
        assertFalse(intent.traversalPass,
            "A command/intent path must not masquerade as accumulated foot traffic");
    }
}
