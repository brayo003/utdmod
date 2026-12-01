package com.utdmod.mob;

/**
 * Hysteresis band for a single interpreted channel.
 *
 * <p>A band has an <b>enter</b> threshold (used while the effect is inactive) and a lower
 * <b>exit</b> threshold (used while the effect is active). Because {@code exit <= enter},
 * a value hovering exactly on the activation boundary cannot flip the effect back and forth
 * every evaluation: it must first fall below the (lower) exit threshold to disengage.
 *
 * <p>This is the same pattern already proven in {@code RegionalWeatherCoordinator}
 * (effective/clear hysteresis) and {@code ChunkTensionData} chunk-state hysteresis.
 *
 * <p>Unknown / missing input is <b>never</b> assumed to mean "no disturbance": when the value
 * is NaN the current engagement state is retained unchanged.
 */
public record ConditioningBand(double enter, double exit) {

  public ConditioningBand {
    if (Double.isNaN(enter) || Double.isNaN(exit)) {
      throw new IllegalArgumentException("band thresholds must not be NaN");
    }
    if (exit > enter) {
      throw new IllegalArgumentException(
          "exit threshold must be <= enter threshold (enter=" + enter + ", exit=" + exit + ")");
    }
  }

  /**
   * Resolve the next engagement state.
   *
   * @param value             interpreted channel value
   * @param currentlyEngaged  the previous engagement state (the latch)
   * @return the new engagement state
   */
  public boolean engaged(double value, boolean currentlyEngaged) {
    if (Double.isNaN(value)) {
      return currentlyEngaged; // missing data does not force a state change
    }
    return currentlyEngaged ? value >= exit : value >= enter;
  }

  /** Single-sided helper for already-normalised values (documentation convenience). */
  public double margin() {
    return enter - exit;
  }
}
