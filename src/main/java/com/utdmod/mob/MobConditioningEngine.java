package com.utdmod.mob;

import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.ModalSemantics;
import com.utdmod.interpretation.SubstrateSemantics;

/**
 * Pure, deterministic, bounded conditioning engine.
 *
 * <p>Inputs are the <b>interpreted</b> UTD semantics only ({@link SubstrateSemantics},
 * {@link IntentType}, {@link ModalSemantics}). This class never reads raw substrate variables
 * and never touches the world — it is a total function from (semantics, intent, modal, species,
 * previous engagement state) to a new engagement bitmask. That makes it fully unit-testable
 * without a Minecraft runtime.
 *
 * <p><b>State model.</b> The caller owns a small per-entity latch (the previous bitmask). The
 * engine returns the new bitmask; the runtime applies the difference. Because the latch is owned
 * by the caller and by nothing else, there is no hidden global state and no lifecycle leak.
 *
 * <p><b>Bounded.</b> Every output magnitude is clamped to an explicit cap. No scan, no loop over
 * the world, and no allocation is performed by this class.
 */
public final class MobConditioningEngine {

  // ── Engagement bits (fit in 0..127 so the boxed latch stays in the Integer cache) ──────────
  /** Passive = flee; villager = hold position. */
  public static final int BAND_AVOID = 1;
  /** Passive = migrate along corridor; villager = migrate. */
  public static final int BAND_MIGRATE = 2;
  /** Passive = explore corridor; villager = trade route. */
  public static final int BAND_EXPLORE = 4;
  /** Passive/hostile/villager = breeding enabled. */
  public static final int BAND_BREED = 8;
  /** Passive = ambient corridor wander. */
  public static final int BAND_WANDER = 16;
  /** Hostile = apply stress attribute modifiers. */
  public static final int BAND_STRESS = 32;
  /** Hostile = modal combative boost. */
  public static final int BAND_MODAL = 64;

  public static final int MASK_ALL = 127;

  // ── Passive hysteresis bands ────────────────────────────────────────────────────────────────
  public static final ConditioningBand PASSIVE_FLEE = new ConditioningBand(0.65, 0.55);
  public static final ConditioningBand PASSIVE_MIGRATE = new ConditioningBand(0.55, 0.45);
  public static final ConditioningBand PASSIVE_EXPLORE = new ConditioningBand(0.45, 0.35);
  public static final ConditioningBand PASSIVE_BREED_PROSPERITY = new ConditioningBand(0.55, 0.45);
  public static final ConditioningBand PASSIVE_BREED_STABILITY = new ConditioningBand(0.45, 0.35);
  public static final ConditioningBand PASSIVE_WANDER = new ConditioningBand(0.02, 0.01);

  // ── Hostile hysteresis bands ────────────────────────────────────────────────────────────────
  public static final ConditioningBand HOSTILE_STRESS = new ConditioningBand(0.50, 0.40);
  public static final ConditioningBand HOSTILE_CONFLICT = new ConditioningBand(0.55, 0.45);
  public static final ConditioningBand HOSTILE_TERRITORY = new ConditioningBand(0.30, 0.20);
  public static final ConditioningBand HOSTILE_MODAL = new ConditioningBand(0.40, 0.30);

  // ── Villager hysteresis bands (parity with VillageActuator thresholds) ───────────────────────
  public static final ConditioningBand VILLAGER_HOLD = new ConditioningBand(0.70, 0.60);
  public static final ConditioningBand VILLAGER_MIGRATE = new ConditioningBand(0.60, 0.50);
  public static final ConditioningBand VILLAGER_RECOVER = new ConditioningBand(0.60, 0.50);
  public static final ConditioningBand VILLAGER_SETTLE = new ConditioningBand(0.55, 0.45);
  public static final ConditioningBand VILLAGER_TRADE = new ConditioningBand(0.50, 0.40);
  public static final ConditioningBand VILLAGER_STRESS = new ConditioningBand(0.65, 0.55);
  public static final ConditioningBand VILLAGER_PROSPERITY = new ConditioningBand(0.45, 0.35);
  public static final ConditioningBand VILLAGER_STABILITY = new ConditioningBand(0.40, 0.30);

  // ── Bounded output caps ──────────────────────────────────────────────────────────────────────
  public static final double MAX_STRESS_SPEED_ADD = 0.15;
  public static final double MAX_STRESS_FOLLOW_ADD = 12.0;
  public static final double MAX_STRESS_ATTACK_ADD = 0.50;
  public static final double MODAL_SPEED_ADD = 0.12;
  public static final double MODAL_FOLLOW_ADD = 12.0;
  /** combativeIntensity at/above which the modal boost starts (matches D-MODAL-1). */
  public static final double MODAL_SCALE_FLOOR = 0.40;
  public static final double MODAL_SCALE_SPAN = 0.60;

  private MobConditioningEngine() {}

  /** True when {@code mask} has {@code bit} set. */
  public static boolean has(int mask, int bit) {
    return (mask & bit) != 0;
  }

  /**
   * Navigation write policy (pure). UTD writes navigation <b>only</b> when the mob is not already
   * following a path, or on the single edge that newly engages the band. This guarantees the layer
   * never repeatedly overwrites a navigation destination that vanilla (or a previous conditioning
   * pass) is already pursuing, avoiding the navigation churn the architecture audit identified as
   * the principal performance/behaviour risk.
   *
   * @param newlyEngaged   the band engagement bit was absent in the previous mask and is now set
   * @param engaged        the band is engaged in the new mask
   * @param navigationIdle the mob's vanilla navigation currently has no active path
   */
  public static boolean shouldWriteNavigation(boolean newlyEngaged, boolean engaged, boolean navigationIdle) {
    return engaged && (newlyEngaged || navigationIdle);
  }

  /**
   * Total, deterministic, allocation-free evaluation.
   *
   * @return the new engagement bitmask
   */
  public static int evaluate(SubstrateSemantics semantics, IntentType intent, ModalSemantics modal,
                             SpeciesConditioning species, int previousMask) {
    if (semantics == null || species == null) {
      return previousMask & MASK_ALL; // no interpretation -> retain latch unchanged
    }
    switch (species.group()) {
      case PASSIVE:
        return evaluatePassive(semantics, intent, previousMask);
      case HOSTILE:
        return evaluateHostile(semantics, intent, modal, previousMask);
      case VILLAGER:
        return evaluateVillager(semantics, intent, previousMask);
      default:
        return previousMask & MASK_ALL;
    }
  }

  /**
   * Passive grazer ladder with an explicit priority (flee &gt; migrate &gt; explore &gt; wander)
   * so at most one navigation intent is ever active, exactly as the original actuator behaved —
   * but now edge-latched with hysteresis. Breeding is orthogonal to movement.
   */
  private static int evaluatePassive(SubstrateSemantics s, IntentType intent, int prev) {
    int mask = 0;

    boolean flee = intent == IntentType.ENGAGE_COMBAT
        || PASSIVE_FLEE.engaged(s.ecologicalStress, has(prev, BAND_AVOID));
    if (flee) {
      mask |= BAND_AVOID;
    }

    boolean migrate = !flee
        && PASSIVE_MIGRATE.engaged(s.migrationPressure, has(prev, BAND_MIGRATE));
    if (migrate) {
      mask |= BAND_MIGRATE;
    }

    boolean explore = !flee && !migrate
        && (intent == IntentType.EXPLORE
            || PASSIVE_EXPLORE.engaged(s.explorationTendency, has(prev, BAND_EXPLORE)));
    if (explore) {
      mask |= BAND_EXPLORE;
    }

    boolean wander = !flee && !migrate && !explore
        && (intent == IntentType.WANDER
            || PASSIVE_WANDER.engaged(s.corridorStrength, has(prev, BAND_WANDER)));
    if (wander) {
      mask |= BAND_WANDER;
    }

    boolean breed = PASSIVE_BREED_PROSPERITY.engaged(s.prosperityPotential, has(prev, BAND_BREED))
        && PASSIVE_BREED_STABILITY.engaged(s.environmentalStability, has(prev, BAND_BREED));
    if (breed) {
      mask |= BAND_BREED;
    }

    return mask;
  }

  /**
   * Hostile ladder.
   *
   * <ul>
   *   <li>{@link #BAND_AVOID} — conflict/aggression conditioning (a bounded corridor navigation
   *       preference). Engaged by the {@code ENGAGE_COMBAT} intent or high conflictTendency.</li>
   *   <li>{@link #BAND_STRESS} — bounded attribute modifiers. Engaged by <em>either</em> high
   *       ecological stress or high territorial pressure, and disengages only when <em>both</em>
   *       fall below their exit thresholds.</li>
   *   <li>{@link #BAND_MODAL} — modal combative boost (independent band).</li>
   * </ul>
   */
  private static int evaluateHostile(SubstrateSemantics s, IntentType intent, ModalSemantics modal, int prev) {
    int mask = 0;

    boolean conflict = intent == IntentType.ENGAGE_COMBAT
        || HOSTILE_CONFLICT.engaged(s.conflictTendency, has(prev, BAND_AVOID));
    if (conflict) {
      mask |= BAND_AVOID;
    }

    boolean stressEngaged = HOSTILE_STRESS.engaged(s.ecologicalStress, has(prev, BAND_STRESS))
        || HOSTILE_TERRITORY.engaged(s.territorialPressure, has(prev, BAND_STRESS));
    if (stressEngaged) {
      mask |= BAND_STRESS;
    }

    boolean modalEngaged = modal != null
        && HOSTILE_MODAL.engaged(modal.combativeIntensity, has(prev, BAND_MODAL));
    if (modalEngaged) {
      mask |= BAND_MODAL;
    }

    return mask;
  }

  /** Villager ladder — parity with the dedicated VillageActuator, expressed as latched bands. */
  private static int evaluateVillager(SubstrateSemantics s, IntentType intent, int prev) {
    int mask = 0;

    boolean hold = intent == IntentType.COLLAPSE
        || VILLAGER_HOLD.engaged(s.collapseTendency, has(prev, BAND_AVOID))
        || VILLAGER_STRESS.engaged(s.ecologicalStress, has(prev, BAND_WANDER));
    if (hold) {
      mask |= BAND_AVOID;
    }

    boolean migrate = !hold
        && (VILLAGER_MIGRATE.engaged(s.migrationPressure, has(prev, BAND_MIGRATE)));
    if (migrate) {
      mask |= BAND_MIGRATE;
    }

    boolean trade = !hold && !migrate
        && (intent == IntentType.INITIATE_TRADE
            || VILLAGER_TRADE.engaged(s.tradeTendency, has(prev, BAND_EXPLORE)));
    if (trade) {
      mask |= BAND_EXPLORE;
    }

    boolean breed = VILLAGER_SETTLE.engaged(s.settlementTendency, has(prev, BAND_BREED))
        || VILLAGER_RECOVER.engaged(s.recoveryState, has(prev, BAND_BREED))
        || (VILLAGER_PROSPERITY.engaged(s.prosperityPotential, has(prev, BAND_BREED))
            && VILLAGER_STABILITY.engaged(s.environmentalStability, has(prev, BAND_BREED)));
    if (breed) {
      mask |= BAND_BREED;
    }

    return mask;
  }

  // ── Bounded magnitude computations (all clamped; NaN-safe) ───────────────────────────────────

  public static double stressSpeedAdd(SubstrateSemantics s) {
    if (s == null) return 0.0;
    return clamp(s.ecologicalStress * 0.08 + s.conflictTendency * 0.05, 0.0, MAX_STRESS_SPEED_ADD);
  }

  public static double stressFollowAdd(SubstrateSemantics s) {
    if (s == null) return 0.0;
    return clamp(s.territorialPressure * 8.0, 0.0, MAX_STRESS_FOLLOW_ADD);
  }

  public static double stressAttackAdd(SubstrateSemantics s) {
    if (s == null) return 0.0;
    return clamp(s.ecologicalStress * 0.30 + s.conflictTendency * 0.20, 0.0, MAX_STRESS_ATTACK_ADD);
  }

  public static double modalSpeedAdd(double combativeIntensity) {
    return modalScale(combativeIntensity) * MODAL_SPEED_ADD;
  }

  public static double modalFollowAdd(double combativeIntensity) {
    return modalScale(combativeIntensity) * MODAL_FOLLOW_ADD;
  }

  /** Linear 0..1 ramp from {@code MODAL_SCALE_FLOOR}; exactly matches the original D-MODAL-1 scale. */
  public static double modalScale(double combativeIntensity) {
    if (Double.isNaN(combativeIntensity)) return 0.0;
    return clamp((combativeIntensity - MODAL_SCALE_FLOOR) / MODAL_SCALE_SPAN, 0.0, 1.0);
  }

  static double clamp(double value, double min, double max) {
    if (Double.isNaN(value)) return min;
    if (value < min) return min;
    return Math.min(value, max);
  }
}
