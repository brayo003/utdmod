package com.utdmod.mob;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Pure unit tests for {@link ConditioningBand} — the hysteresis primitive.
 *
 * <p>These tests run without a Minecraft runtime: the band is a total function of
 * (value, previous state). They cover activation, deactivation, oscillation suppression,
 * missing-data retention, and constructor validation.
 */
class ConditioningBandTest {

  private static final ConditioningBand BAND = new ConditioningBand(0.50, 0.40);

  // ── construction validation ────────────────────────────────────────────────────────────────

  @Test
  void exitAboveEnter_isRejected() {
    assertThrows(IllegalArgumentException.class, () -> new ConditioningBand(0.40, 0.50),
        "exit > enter must be rejected — that would invert the hysteresis direction");
  }

  @Test
  void nanEnter_isRejected() {
    assertThrows(IllegalArgumentException.class, () -> new ConditioningBand(Double.NaN, 0.10));
  }

  @Test
  void nanExit_isRejected() {
    assertThrows(IllegalArgumentException.class, () -> new ConditioningBand(0.50, Double.NaN));
  }

  @Test
  void equalThresholds_areAllowed() {
    ConditioningBand flat = new ConditioningBand(0.50, 0.50);
    assertTrue(flat.engaged(0.50, false));
    assertFalse(flat.engaged(0.499, false));
    assertTrue(flat.engaged(0.50, true));
    assertFalse(flat.engaged(0.499, true));
  }

  // ── activation ──────────────────────────────────────────────────────────────────────────────

  @Test
  void activatesAtEnterThreshold_whenInactive() {
    assertTrue(BAND.engaged(0.50, false), "value == enter must engage while inactive");
    assertTrue(BAND.engaged(0.75, false));
    assertFalse(BAND.engaged(0.499, false), "value < enter must not engage while inactive");
  }

  // ── deactivation ────────────────────────────────────────────────────────────────────────────

  @Test
  void deactivatesBelowExit_whenActive() {
    assertTrue(BAND.engaged(0.50, true));
    assertTrue(BAND.engaged(0.40, true), "value == exit must stay engaged (inclusive exit)");
    assertFalse(BAND.engaged(0.399, true), "value < exit must disengage while active");
  }

  // ── hysteresis / oscillation ─────────────────────────────────────────────────────────────────

  @Test
  void hysteresis_retainsStateBetweenThresholds() {
    // A value between exit and enter must not change the state in either direction.
    assertFalse(BAND.engaged(0.45, false), "between-band value must not engage an inactive band");
    assertTrue(BAND.engaged(0.45, true), "between-band value must not disengage an active band");
  }

  @Test
  void oscillation_aroundEnterThreshold_doesNotChatter() {
    // Values that repeatedly straddle the enter threshold (0.50) but never fall below the
    // exit threshold (0.40) must leave the band engaged once it has engaged.
    boolean engaged = false;
    double[] sequence = {0.50, 0.49, 0.51, 0.48, 0.50, 0.47, 0.52};
    for (double v : sequence) {
      engaged = BAND.engaged(v, engaged);
    }
    assertTrue(engaged, "band that crossed enter must remain engaged until it falls below exit");
  }

  @Test
  void oscillation_acrossFullRange_disengagesOnlyBelowExit() {
    boolean engaged = false;
    engaged = BAND.engaged(0.60, engaged);   // engage
    assertTrue(engaged);
    engaged = BAND.engaged(0.30, engaged);   // below exit -> disengage
    assertFalse(engaged);
    engaged = BAND.engaged(0.45, engaged);   // between -> stays disengaged
    assertFalse(engaged);
  }

  // ── missing / invalid data ────────────────────────────────────────────────────────────────────

  @Test
  void nanValue_retainsEngagedState() {
    assertTrue(BAND.engaged(Double.NaN, true),
        "missing data must never forcibly disengage an active band");
  }

  @Test
  void nanValue_retainsDisengagedState() {
    assertFalse(BAND.engaged(Double.NaN, false),
        "missing data must never forcibly engage an inactive band");
  }

  // ── margin ────────────────────────────────────────────────────────────────────────────────────

  @Test
  void margin_isEnterMinusExit() {
    assertEquals(0.10, BAND.margin(), 1e-12);
    assertEquals(0.0, new ConditioningBand(0.5, 0.5).margin(), 1e-12);
  }
}
