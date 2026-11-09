package com.utdmod.interpretation;

import com.utdmod.experiment.ActuatorOutcome;
import com.utdmod.experiment.ExperimentLogger;
import com.utdmod.tension.SubstrateState;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.world.WorldProperties;
import net.minecraft.world.level.ServerWorldProperties;

import java.util.Map;

/**
 * Aggregates chunk semantics into world-level weather without per-chunk fighting.
 *
 * <p>Weather is a response to <em>recorded</em> substrate history. A region with no
 * recorded history (untouched, or fully decayed back to zero) carries no evidence of
 * ecological condition and must not be read as stressed, so no transition is imposed
 * while evidence is insufficient. Transitions use hysteresis so that a state sitting
 * on a threshold cannot oscillate.
 */
public final class RegionalWeatherCoordinator {
  private RegionalWeatherCoordinator() {}

  /** Minimum mean evidence required before UTD may transition weather at all. */
  static final double MIN_WEATHER_EVIDENCE = 0.05;

  // Thunder: high stress with activation/transport support. Stress carries hysteresis.
  static final double THUNDER_STRESS_START = 0.62;
  static final double THUNDER_STRESS_STOP = 0.55;
  static final double THUNDER_ACTIVATION = 0.35;
  static final double THUNDER_TRANSPORT = 0.12;

  // Rain: elevated stress at moderate stability. While rain is already established the
  // thresholds loosen (lower stress, higher tolerated stability), so the keep region is
  // a strict superset of the start region and a single boundary cannot flip-flop.
  static final double RAIN_STRESS_START = 0.38;
  static final double RAIN_STRESS_STOP = 0.30;
  static final double RAIN_STABILITY_START = 0.72;
  static final double RAIN_STABILITY_STOP = 0.80;

  /** World weather action chosen for the current aggregate. */
  enum WeatherDecision { NONE, RAIN, THUNDER, CLEAR }

  /**
   * Pure weather decision from aggregated observables and the current weather flags.
   * Performs no world mutation, so it is fully deterministic for tests.
   */
  static WeatherDecision decide(double meanStress, double meanStability,
                                double meanActivation, double meanTransport, double meanEvidence,
                                boolean raining, boolean thundering) {
    // Insufficient information: no recorded substrate history justifies a transition.
    if (!(meanEvidence >= MIN_WEATHER_EVIDENCE)) {
      return WeatherDecision.NONE;
    }

    double thunderStressThreshold = thundering ? THUNDER_STRESS_STOP : THUNDER_STRESS_START;
    if (meanStress > thunderStressThreshold
        && meanActivation > THUNDER_ACTIVATION
        && meanTransport > THUNDER_TRANSPORT) {
      return WeatherDecision.THUNDER;
    }

    double rainStressThreshold = raining ? RAIN_STRESS_STOP : RAIN_STRESS_START;
    double rainStabilityThreshold = raining ? RAIN_STABILITY_STOP : RAIN_STABILITY_START;
    if (meanStress > rainStressThreshold && meanStability < rainStabilityThreshold) {
      return WeatherDecision.RAIN;
    }

    return WeatherDecision.CLEAR;
  }

  public static void applyWorldWeather(ServerWorld world, Map<ChunkPos, ChunkInterpretation> interpretations) {
    if (interpretations.isEmpty()) {
      return;
    }
    double stressSum = 0.0;
    double transportSum = 0.0;
    double activationSum = 0.0;
    double stabilitySum = 0.0;
    double evidenceSum = 0.0;
    int count = 0;
    for (ChunkInterpretation interpretation : interpretations.values()) {
      SubstrateSemantics semantics = interpretation.semantics;
      SubstrateState substrate = interpretation.substrate;
      stressSum += semantics.ecologicalStress;
      transportSum += substrate.getTransport();
      activationSum += substrate.getActivation();
      stabilitySum += semantics.environmentalStability;
      evidenceSum += SubstrateState.computeEvidence(substrate.getActivation(), substrate.getMemory(),
          substrate.getFieldDepth(), substrate.getTransport(), substrate.getBaseline());
      count++;
    }
    if (count == 0) {
      return;
    }
    double meanStress = stressSum / count;
    double meanTransport = transportSum / count;
    double meanActivation = activationSum / count;
    double meanStability = stabilitySum / count;
    double meanEvidence = evidenceSum / count;

    WeatherDecision decision = decide(meanStress, meanStability, meanActivation, meanTransport,
        meanEvidence, world.isRaining(), world.isThundering());
    if (decision == WeatherDecision.NONE) {
      return;
    }

    WorldProperties properties = world.getLevelProperties();
    if (!(properties instanceof ServerWorldProperties serverProperties)) {
      return;
    }

    switch (decision) {
      case THUNDER -> {
        if (!world.isThundering()) {
          serverProperties.setThundering(true);
        }
        if (!world.isRaining()) {
          serverProperties.setRaining(true);
        }
        ExperimentLogger.logGlobalDecision(world.getTime(), world, "weather_regional",
            "START_THUNDER", "aggregated ecological stress + transport",
            "setThundering(true);setRaining(true)", ActuatorOutcome.SUCCESS);
      }
      case RAIN -> {
        if (world.isThundering()) {
          serverProperties.setThundering(false);
        }
        if (!world.isRaining()) {
          serverProperties.setRaining(true);
        }
        ExperimentLogger.logGlobalDecision(world.getTime(), world, "weather_regional",
            "START_RAIN", "aggregated stress with moderate stability",
            "setRaining(true)", ActuatorOutcome.SUCCESS);
      }
      case CLEAR -> {
        if (world.isThundering()) {
          serverProperties.setThundering(false);
        }
        if (world.isRaining()) {
          serverProperties.setRaining(false);
          ExperimentLogger.logGlobalDecision(world.getTime(), world, "weather_regional",
              "STOP_RAIN", "aggregated stability above threshold",
              "setRaining(false);setThundering(false)", ActuatorOutcome.SUCCESS);
        }
      }
      default -> { }
    }
  }
}
