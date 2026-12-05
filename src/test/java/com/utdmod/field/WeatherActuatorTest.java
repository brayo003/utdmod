package com.utdmod.field;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/**
 * M4.1 coverage: {@link WeatherActuator} contract.
 *
 * <p>Per-chunk weather actuation is owned by RegionalWeatherCoordinator (world-level, once per
 * world tick in TensionServerTick). This actuator stays registered for telemetry compatibility
 * and must never mutate per-chunk world state. Its actuate() is therefore a constant NO_CHANGE
 * — this test pins that contract so an accidental per-chunk weather mutation cannot be
 * introduced silently.
 */
class WeatherActuatorTest {

    @Test
    void actuateAlwaysReturnsNoChange() {
        WeatherActuator actuator = new WeatherActuator();
        assertEquals(com.utdmod.experiment.ActuatorOutcome.NO_CHANGE, actuator.actuate(null, null),
            "per-chunk weather actuate() must remain a NO_CHANGE for any input");
    }

    @Test
    void idIsWeather() {
        assertEquals("weather", new WeatherActuator().getId());
    }

    @Test
    void implementsFieldActuatorContract() {
        assertTrue(new WeatherActuator() instanceof FieldActuator);
    }
}
