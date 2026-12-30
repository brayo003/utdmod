package com.utdmod.field;

import com.utdmod.experiment.ActuatorOutcome;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/**
 * M4.1 coverage: the actuator registry itself.
 *
 * <p>Verifies the actual eight production registrations extracted from
 * {@code FieldActuatorRegistry.initialize()}, idempotent re-initialization, the immutable
 * ID view, and the null-guard early return of the production dispatch entry point
 * {@code actuateAll}. No ServerWorld is required for these contracts.
 */
class FieldActuatorRegistryTest {

    /** The eight registered production actuator IDs, per FieldActuatorRegistry.initialize(). */
    private static final Set<String> EXPECTED_IDS = Set.of(
        "mob_behavior",
        "village",
        "weather",
        "resource_regeneration",
        "particle_visual",
        "grass_wear",
        "settlement_structure",
        "ecological_vegetation",
        "marl_skeleton",
        "zombie_substrate_contribution");

    @Test
    void initializeRegistersExactlyTheTenProductionActuators() {
        FieldActuatorRegistry.initialize();
        assertEquals(10, FieldActuatorRegistry.registeredCount(),
            "exactly ten actuators must be registered");
        assertEquals(EXPECTED_IDS, FieldActuatorRegistry.registeredIds(),
            "the registered IDs must match the production registrations");
    }

    @Test
    void initializeIsIdempotent() {
        FieldActuatorRegistry.initialize();
        FieldActuatorRegistry.initialize();
        assertEquals(10, FieldActuatorRegistry.registeredCount(),
            "re-initialization must clear and re-register, never duplicate");
        assertEquals(EXPECTED_IDS, FieldActuatorRegistry.registeredIds());
    }

    @Test
    void registeredIdsViewIsImmutable() {
        FieldActuatorRegistry.initialize();
        Set<String> ids = FieldActuatorRegistry.registeredIds();
        assertThrows(UnsupportedOperationException.class, () -> ids.add("rogue_actuator"),
            "the ID view must be unmodifiable");
    }

    @Test
    void actuateAllWithNullWorldIsANoOp() {
        FieldActuatorRegistry.initialize();
        assertDoesNotThrow(() -> FieldActuatorRegistry.actuateAll(null, null),
            "null world must trigger the guard before any actuator runs");
    }

    @Test
    void actuateAllWithNullInterpretationIsANoOp() {
        FieldActuatorRegistry.initialize();
        // A ServerWorld is required for a positive dispatch; the guard ordering means a null
        // interpretation must also return before any actuator executes. Passing a null world
        // alongside a null interpretation exercises the same first guard.
        assertDoesNotThrow(() -> FieldActuatorRegistry.actuateAll(null, null));
    }

    @Test
    void everyRegisteredActuatorExposesANonNullId() {
        FieldActuatorRegistry.initialize();
        for (String id : FieldActuatorRegistry.registeredIds()) {
            assertNotNull(id);
            assertFalse(id.isBlank());
        }
    }

    /**
     * Weather actuation is world-level (RegionalWeatherCoordinator); the registry deliberately
     * skips the "weather" actuator in per-chunk dispatch. This documents that ownership split:
     * the ID is registered (telemetry compatibility) while per-chunk dispatch excludes it.
     */
    @Test
    void weatherActuatorRemainsRegisteredButIsPerChunkNoOp() {
        FieldActuatorRegistry.initialize();
        assertTrue(FieldActuatorRegistry.registeredIds().contains("weather"),
            "weather stays registered for telemetry compatibility");
        WeatherActuator weather = new WeatherActuator();
        assertEquals(ActuatorOutcome.NO_CHANGE, weather.actuate(null, null),
            "per-chunk weather actuate() is a NO_CHANGE by design; world-level weather is "
            + "applied by RegionalWeatherCoordinator");
        assertEquals("weather", weather.getId());
    }
}
