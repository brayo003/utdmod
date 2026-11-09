package com.utdmod.interpretation;

import com.utdmod.interpretation.RegionalWeatherCoordinator.WeatherDecision;
import com.utdmod.tension.SubstrateState;
import net.minecraft.util.math.ChunkPos;
import org.junit.jupiter.api.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Deterministic tests for the zero-state weather correction.
 *
 * <p>Weather is decided by {@link RegionalWeatherCoordinator#decide}, a pure function,
 * and the semantic inputs come from {@link SubstrateInterpretationEngine#computeSemantics}.
 * No live Minecraft runtime is required.
 */
public class RegionalWeatherCoordinatorTest {

  private static WeatherDecision rain(double stress, double stability, boolean raining) {
    return RegionalWeatherCoordinator.decide(stress, stability, 0.1, 0.05, 0.9, raining, false);
  }

  // ---- A. Fresh-world behaviour -------------------------------------------------

  @Test
  void untouchedSubstrateIsNotInterpretedAsStressed() {
    SubstrateState center = new SubstrateState(0.0, 0.0, 0.0, 0.0, 0.0);
    Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
    snapshot.put(new ChunkPos(0, 0), center);

    SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
        new ChunkPos(0, 0), center, snapshot);

    assertEquals(0.0, semantics.ecologicalStress, 1e-12);
    assertEquals(0.0, semantics.environmentalStability, 1e-12);
  }

  @Test
  void untouchedWorldDoesNotActivateOrPersistWeather() {
    // Zero stress/stability, zero evidence, no player activity.
    assertEquals(WeatherDecision.NONE,
        RegionalWeatherCoordinator.decide(0.0, 0.0, 0.0, 0.0, 0.0, false, false));
    // Even if vanilla weather happens to be active, zero evidence means UTD does not touch it.
    assertEquals(WeatherDecision.NONE,
        RegionalWeatherCoordinator.decide(0.0, 0.0, 0.0, 0.0, 0.0, true, true));
  }

  @Test
  void negligibleResidueDoesNotJustifyWeather() {
    // Numerically negligible history (evidence below the minimum) must not latch weather.
    assertEquals(WeatherDecision.NONE,
        RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.01, true, false));
    assertEquals(WeatherDecision.NONE,
        RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.01, false, false));
  }

  @Test
  void previouslyLatchingZeroStatePointNowDoesNothing() {
    // Old defect: pristine semantics (stress 0.55, stability 0.55) started rain and never stopped.
    assertEquals(WeatherDecision.NONE,
        RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.0, false, false));
    assertEquals(WeatherDecision.NONE,
        RegionalWeatherCoordinator.decide(0.55, 0.55, 0.0, 0.0, 0.0, true, false));
  }

  // ---- B. Elevated-stress behaviour ---------------------------------------------

  @Test
  void activeSubstrateProducesElevatedEcologicalStress() {
    // Low memory + real activation = fresh disturbance; gradient absent (single chunk).
    SubstrateState center = new SubstrateState(0.5, 0.05, 0.0, 0.02, 0.0);
    Map<ChunkPos, SubstrateState> snapshot = new HashMap<>();
    snapshot.put(new ChunkPos(0, 0), center);

    SubstrateSemantics semantics = SubstrateInterpretationEngine.computeSemantics(
        new ChunkPos(0, 0), center, snapshot);

    assertTrue(semantics.ecologicalStress > RegionalWeatherCoordinator.RAIN_STRESS_START,
        "expected elevated stress, got " + semantics.ecologicalStress);
  }

  @Test
  void elevatedStressWithEvidenceTriggersRain() {
    assertEquals(WeatherDecision.RAIN, rain(0.55, 0.50, false));
  }

  // ---- C. Thunder behaviour -----------------------------------------------------

  @Test
  void thunderRemainsReachable() {
    assertEquals(WeatherDecision.THUNDER,
        RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50, 0.20, 0.9, false, false));
  }

  @Test
  void thunderRequiresActivationAndTransportSupport() {
    // High stress but no transport -> cannot thunder; moderate stability keeps it at rain.
    assertEquals(WeatherDecision.RAIN,
        RegionalWeatherCoordinator.decide(0.70, 0.50, 0.50, 0.05, 0.9, false, false));
  }

  // ---- D. Recovery behaviour ----------------------------------------------------

  @Test
  void rainTerminatesWhenStressSubsides() {
    // Rain-triggering state ...
    assertEquals(WeatherDecision.RAIN, rain(0.55, 0.50, true));
    // ... then transitions to a stable, low-stress state.
    assertEquals(WeatherDecision.CLEAR, rain(0.10, 0.90, true));
  }

  @Test
  void rainTerminatesWhenStabilityBecomesEstablished() {
    // Very stable region (stability above the keep threshold) clears rain even at moderate stress.
    assertEquals(WeatherDecision.CLEAR, rain(0.45, 0.85, true));
  }

  // ---- E. Boundary behaviour ----------------------------------------------------

  @Test
  void rainStartBoundaryIsDeterministicAndExcluded() {
    assertEquals(WeatherDecision.CLEAR, rain(RegionalWeatherCoordinator.RAIN_STRESS_START, 0.50, false));
    assertEquals(WeatherDecision.RAIN,
        rain(RegionalWeatherCoordinator.RAIN_STRESS_START + 1e-6, 0.50, false));
  }

  @Test
  void stressHysteresisBandHoldsCurrentState() {
    double bandStress = 0.35; // between RAIN_STRESS_STOP (0.30) and RAIN_STRESS_START (0.38)
    // Clear stays clear (cannot start below the start threshold).
    assertEquals(WeatherDecision.CLEAR, rain(bandStress, 0.50, false));
    // Raining stays raining (above the stop threshold).
    assertEquals(WeatherDecision.RAIN, rain(bandStress, 0.50, true));

    // Crossing the start threshold while clear does not toggle back inside the band.
    assertEquals(WeatherDecision.RAIN, rain(0.39, 0.50, false));
    assertEquals(WeatherDecision.RAIN, rain(0.37, 0.50, true));
  }

  @Test
  void rainDoesNotFlipFlopAtStabilityBoundary() {
    // Just below the start guard: allowed to start when clear.
    assertEquals(WeatherDecision.RAIN, rain(0.50, 0.719, false));
    // Just above the start guard but well below the keep guard: hold while raining, no start while clear.
    assertEquals(WeatherDecision.RAIN, rain(0.50, 0.79, true));
    assertEquals(WeatherDecision.CLEAR, rain(0.50, 0.79, false));
    // Above the keep guard: clear, and cannot restart while stability stays high.
    assertEquals(WeatherDecision.CLEAR, rain(0.50, 0.81, true));
    assertEquals(WeatherDecision.CLEAR, rain(0.50, 0.81, false));
  }

  @Test
  void thunderStressHysteresisBandHolds() {
    // While thundering, stress between stop (0.55) and start (0.62) keeps thunder.
    assertEquals(WeatherDecision.THUNDER,
        RegionalWeatherCoordinator.decide(0.60, 0.50, 0.50, 0.20, 0.9, true, true));
    // Below the stop threshold thunder is not sustained.
    assertEquals(WeatherDecision.RAIN,
        RegionalWeatherCoordinator.decide(0.50, 0.50, 0.50, 0.20, 0.9, true, true));
  }

  @Test
  void decisionsAreDeterministic() {
    for (int i = 0; i < 3; i++) {
      assertEquals(WeatherDecision.RAIN, rain(0.55, 0.50, true));
      assertEquals(WeatherDecision.CLEAR, rain(0.20, 0.90, true));
      assertEquals(WeatherDecision.NONE,
          RegionalWeatherCoordinator.decide(0.0, 0.0, 0.0, 0.0, 0.0, false, false));
    }
  }
}
