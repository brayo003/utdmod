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
 *
 * <h2>Testability boundary</h2>
 * The production actuation and transition-logging path is split into
 * {@link #applyDecision(WeatherDecision, WeatherState, WeatherEventSink)} which
 * accepts narrow interfaces. {@link #applyWorldWeather} wires real {@link ServerWorld}
 * adapters; tests supply deterministic fakes. The same state machine code runs in both
 * paths — no duplicate implementation.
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

  // ---------------------------------------------------------------------------
  // Testability interfaces
  // ---------------------------------------------------------------------------

  /**
   * Read-only view of the world's current weather state.
   * Production adapter wraps {@link ServerWorld}; tests supply a mutable fake.
   */
  interface WeatherState {
    boolean isRaining();
    boolean isThundering();
    long getTime();
  }

  /**
   * Sink for weather actuation and transition logging.
   * Production adapter drives {@link ServerWorldProperties} and {@link ExperimentLogger};
   * tests capture events into a list for assertion.
   */
  interface WeatherEventSink {
    void setRaining(boolean raining);
    void setThundering(boolean thundering);
    /** Called with "START_RAIN" or "STOP_RAIN" on an actual state transition. */
    void logTransition(long tick, String event);
  }

  // ---------------------------------------------------------------------------
  // Actuation + transition-logging state machine (the testable core)
  // ---------------------------------------------------------------------------

  /**
   * Applies a weather decision to the given weather state, emitting actuation and
   * transition events through the sink. This method contains the entire state machine
   * body and is exercised identically by production (via real ServerWorld adapters) and
   * by unit tests (via fakes). There is exactly one implementation.
   *
   * <p>Transitions are detected from the <em>observed</em> weather state: the raining
   * flag is read before actuation and again after. START_RAIN is logged only when the
   * world actually flipped from not-raining to raining in this tick; STOP_RAIN only when
   * it flipped from raining to not-raining. This makes repeated assertions (already
   * raining + RAIN decision, or already clear + CLEAR decision) indistinguishable from
   * no-ops, and makes startup on an already-raining world emit nothing — as required by
   * the Milestone 3 specification (AC-7: "0 START_RAIN logs if already raining at start
   * of sequence").
   *
   * <p>Contract:
   * <ul>
   *   <li>THUNDER: sets thundering=true and raining=true if not already set.</li>
   *   <li>RAIN: clears thundering if present, sets raining=true if not already set.</li>
   *   <li>CLEAR: clears thundering and raining if present.</li>
   *   <li>NONE: no actuation, no logging.</li>
   * </ul>
   *
   * @param decision the decision produced by {@link #decide}
   * @param state    the current weather state (read before and after actuation)
   * @param sink     receives actuation calls and transition log events
   */
  static void applyDecision(WeatherDecision decision, WeatherState state, WeatherEventSink sink) {
    if (decision == WeatherDecision.NONE) {
      return; // No recorded evidence: never actuate, never log.
    }

    boolean rainingBefore = state.isRaining();

    // Actuate
    switch (decision) {
      case THUNDER -> {
        if (!state.isThundering()) {
          sink.setThundering(true);
        }
        if (!state.isRaining()) {
          sink.setRaining(true);
        }
      }
      case RAIN -> {
        if (state.isThundering()) {
          sink.setThundering(false);
        }
        if (!state.isRaining()) {
          sink.setRaining(true);
        }
      }
      case CLEAR -> {
        if (state.isThundering()) {
          sink.setThundering(false);
        }
        if (state.isRaining()) {
          sink.setRaining(false);
        }
      }
      default -> { }
    }

    // Transition-aware logging: emit only when the observed world state actually flipped.
    boolean rainingAfter = state.isRaining();

    if (!rainingBefore && rainingAfter) {
      sink.logTransition(state.getTime(), "START_RAIN");
    } else if (rainingBefore && !rainingAfter) {
      sink.logTransition(state.getTime(), "STOP_RAIN");
    }
  }

  // ---------------------------------------------------------------------------
  // Pure decision function
  // ---------------------------------------------------------------------------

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

  // ---------------------------------------------------------------------------
  // Production entry point
  // ---------------------------------------------------------------------------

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

    // Wire real ServerWorld to the testability interfaces and delegate.
    WeatherState state = new WeatherState() {
      @Override public boolean isRaining()    { return world.isRaining(); }
      @Override public boolean isThundering() { return world.isThundering(); }
      @Override public long    getTime()      { return world.getTime(); }
    };

    WorldProperties properties = world.getLevelProperties();
    if (!(properties instanceof ServerWorldProperties serverProperties)) {
      // Cannot actuate; nothing to log (no transition can occur).
      return;
    }

    final WeatherDecision decisionForLog = decision;
    WeatherEventSink sink = new WeatherEventSink() {
      @Override public void setRaining(boolean r)    { serverProperties.setRaining(r); }
      @Override public void setThundering(boolean t) { serverProperties.setThundering(t); }
      @Override public void logTransition(long tick, String event) {
        boolean viaThunder = decisionForLog == WeatherDecision.THUNDER;
        String reason = "START_RAIN".equals(event)
            ? (viaThunder
                ? "extreme aggregated stress with activation/transport support (thunder)"
                : "aggregated stress with moderate stability")
            : "aggregated stability above threshold";
        String effect = "START_RAIN".equals(event)
            ? (viaThunder ? "setRaining(true);setThundering(true)" : "setRaining(true)")
            : "setRaining(false);setThundering(false)";
        ExperimentLogger.logGlobalDecision(tick, world, "weather_regional",
            event, reason, effect, ActuatorOutcome.SUCCESS);
      }
    };

    applyDecision(decision, state, sink);
  }
}
