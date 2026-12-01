package com.utdmod.ecology;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * G-01 / S2-E: an accepted companion actuation must deposit its bounded magnitude into the local
 * ecological disturbance accumulator exactly once.
 *
 * <p>Exercises the package-private seam that {@code UTDIntegrationActuation.submit} calls. A live
 * {@code ServerWorld} is not required: the conversion, clamp and single-update semantics are the
 * parts that the wiring can get wrong.
 */
class IntegrationDisturbanceWiringTest {

    @BeforeEach
    void resetCounter() {
        RegionEcologyManager.resetTransientCaches();
    }

    @Test
    void referenceMagnitudeDepositsOneUnitOfUntypedDisturbance() {
        LocalEcologyState local = new LocalEcologyState();
        long before = RegionEcologyManager.integrationDisturbanceUpdates();

        RegionEcologyManager.applyIntegrationDisturbance(
            local, DisturbanceInterpreter.REFERENCE);

        assertEquals(1.0, local.localDisturbance(), 1e-12,
            "magnitude / REFERENCE must be deposited as local disturbance energy");
        assertEquals(1.0, local.freshDisturbance(), 1e-12,
            "the same energy must also enter the active accumulator");
        assertEquals(before + 1, RegionEcologyManager.integrationDisturbanceUpdates(),
            "exactly one accepted actuation must produce exactly one update");
    }

    @Test
    void zeroAndNegativeMagnitudesDepositNothing() {
        LocalEcologyState local = new LocalEcologyState();
        long before = RegionEcologyManager.integrationDisturbanceUpdates();

        RegionEcologyManager.applyIntegrationDisturbance(local, 0.0);
        RegionEcologyManager.applyIntegrationDisturbance(local, -1.0);
        RegionEcologyManager.applyIntegrationDisturbance(local, Double.NaN);

        assertEquals(0.0, local.localDisturbance(), 0.0);
        assertEquals(0.0, local.freshDisturbance(), 0.0);
        assertEquals(before, RegionEcologyManager.integrationDisturbanceUpdates());
    }

    @Test
    void oversizedMagnitudeIsClampedToThePerStepMaximum() {
        LocalEcologyState local = new LocalEcologyState();

        RegionEcologyManager.applyIntegrationDisturbance(local, 1.0e9);

        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, local.localDisturbance(), 1e-12,
            "a single actuation must never exceed the per-step disturbance bound");
        assertTrue(local.freshDisturbance() <= DisturbanceInterpreter.MAX_PER_STEP);
    }

    @Test
    void repeatedActuationsAccumulateAndRemainBounded() {
        LocalEcologyState local = new LocalEcologyState();
        long before = RegionEcologyManager.integrationDisturbanceUpdates();

        for (int i = 0; i < 5; i++) {
            RegionEcologyManager.applyIntegrationDisturbance(
                local, DisturbanceInterpreter.REFERENCE);
        }

        assertEquals(before + 5, RegionEcologyManager.integrationDisturbanceUpdates());
        assertEquals(DisturbanceInterpreter.MAX_PER_STEP, local.localDisturbance(), 1e-12,
            "five unit deposits must saturate at the documented bound, not overflow it");
    }
}
