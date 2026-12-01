package com.utdmod.mob;

import com.utdmod.interpretation.IntentType;
import com.utdmod.interpretation.ModalSemantics;
import com.utdmod.interpretation.SubstrateSemantics;
import com.utdmod.tension.AspectType;
import org.junit.jupiter.api.Test;

import static com.utdmod.mob.MobConditioningEngine.BAND_AVOID;
import static com.utdmod.mob.MobConditioningEngine.BAND_BREED;
import static com.utdmod.mob.MobConditioningEngine.BAND_EXPLORE;
import static com.utdmod.mob.MobConditioningEngine.BAND_MIGRATE;
import static com.utdmod.mob.MobConditioningEngine.BAND_MODAL;
import static com.utdmod.mob.MobConditioningEngine.BAND_STRESS;
import static com.utdmod.mob.MobConditioningEngine.BAND_WANDER;
import static com.utdmod.mob.MobConditioningEngine.MASK_ALL;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Pure unit tests for {@link MobConditioningEngine}.
 *
 * <p>The engine is a total function of (interpreted semantics, intent, modal, species, previous
 * engagement mask). It reads only {@link SubstrateSemantics} — never raw substrate variables and
 * never the world — so it is fully verifiable without a Minecraft runtime.
 *
 * <p>Coverage: deterministic output, output bounds, missing-data retention, species-specific
 * mapping, passive navigation priority, hostile stress/modal bands, and bounded magnitudes.
 */
class MobConditioningEngineTest {

  /**
   * Build a {@link SubstrateSemantics} from the gameplay channels the engine reads; every other
   * channel defaults (via the backward-compatible constructor) to zero / neutral resistance.
   */
  private static SubstrateSemantics sem(double stress, double stability, double migration,
                                        double corridor, double territory, double recovery,
                                        double prosperity, double explore, double conflict,
                                        double settle, double trade, double collapse) {
    return new SubstrateSemantics(
        stress, stability, migration, corridor, territory, recovery,
        prosperity, explore, conflict, settle,
        0.0 /* roadFormationTendency */, trade, 0.0 /* expansionTendency */, collapse,
        0.0, 0.0, 0.0, 0.0, 0.0);
  }

  private static boolean has(int mask, int bit) {
    return MobConditioningEngine.has(mask, bit);
  }

  // ── determinism & bounds ──────────────────────────────────────────────────────────────────────

  @Test
  void evaluate_isDeterministic() {
    SubstrateSemantics s = sem(0.7, 0.5, 0.6, 0.3, 0.5, 0.4, 0.6, 0.5, 0.6, 0.5, 0.5, 0.3);
    for (int i = 0; i < 100; i++) {
      assertEquals(
          MobConditioningEngine.evaluate(s, IntentType.EXPLORE, null, SpeciesConditioning.COW, 0),
          MobConditioningEngine.evaluate(s, IntentType.EXPLORE, null, SpeciesConditioning.COW, 0),
          "identical interpreted inputs must always produce the identical mask");
    }
  }

  @Test
  void evaluate_outputIsAlwaysWithinMaskBounds() {
    ModalSemantics modal = new ModalSemantics(0.0, 0.9, AspectType.COMBATIVE, 0.9);
    for (SpeciesConditioning species : SpeciesConditioning.values()) {
      for (IntentType intent : IntentType.values()) {
        int mask = MobConditioningEngine.evaluate(
            sem(1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0),
            intent, modal, species, MASK_ALL);
        assertTrue(mask >= 0, "mask must be non-negative");
        assertEquals(0, mask & ~MASK_ALL, "mask must not set any bit outside the defined bands");
      }
    }
  }

  // ── missing / invalid input ────────────────────────────────────────────────────────────────────

  @Test
  void nullSemantics_retainsLatchUnchanged() {
    assertEquals(0, MobConditioningEngine.evaluate(null, null, null, SpeciesConditioning.COW, 0));
    assertEquals(MASK_ALL,
        MobConditioningEngine.evaluate(null, null, null, SpeciesConditioning.ZOMBIE, MASK_ALL));
  }

  @Test
  void nullSpecies_retainsLatchUnchanged() {
    SubstrateSemantics s = sem(0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9);
    assertEquals(0, MobConditioningEngine.evaluate(s, IntentType.EXPLORE, null, null, 0),
        "no species mapping means no conditioning — never a generic response");
  }

  @Test
  void nanChannels_doNotForceEngagement() {
    SubstrateSemantics s = sem(Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN,
        Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN);
    int mask = MobConditioningEngine.evaluate(s, null, null, SpeciesConditioning.COW, 0);
    assertEquals(0, mask, "missing channel data must not be interpreted as disturbance");
  }

  @Test
  void nanChannels_doNotForceDisengagement() {
    SubstrateSemantics s = sem(Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN,
        Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN);
    int prior = BAND_AVOID | BAND_BREED;
    assertEquals(prior, MobConditioningEngine.evaluate(s, null, null, SpeciesConditioning.COW, prior),
        "missing channel data must retain an existing engagement (recovery is explicit, not implicit)");
  }

  // ── passive ladder ────────────────────────────────────────────────────────────────────────────

  @Test
  void passive_fleeHasPriorityAndSuppressesOtherMovementBands() {
    // High stress AND high migration/exploration: only flee may be set.
    SubstrateSemantics s = sem(0.9, 0.5, 0.9, 0.9, 0.1, 0.0, 0.0, 0.9, 0.1, 0.0, 0.0, 0.0);
    int mask = MobConditioningEngine.evaluate(s, null, null, SpeciesConditioning.COW, 0);
    assertTrue(has(mask, BAND_AVOID));
    assertFalse(has(mask, BAND_MIGRATE));
    assertFalse(has(mask, BAND_EXPLORE));
    assertFalse(has(mask, BAND_WANDER));
  }

  @Test
  void passive_engageCombatIntent_forcesFlee() {
    SubstrateSemantics calm = sem(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    int mask = MobConditioningEngine.evaluate(calm, IntentType.ENGAGE_COMBAT, null,
        SpeciesConditioning.SHEEP, 0);
    assertTrue(has(mask, BAND_AVOID), "ENGAGE_COMBAT intent must make a passive mob flee");
  }

  @Test
  void passive_wanderEngagesOnMinimalCorridorStrength() {
    SubstrateSemantics s = sem(0.0, 0.0, 0.0, 0.05, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    int mask = MobConditioningEngine.evaluate(s, null, null, SpeciesConditioning.PIG, 0);
    assertTrue(has(mask, BAND_WANDER));
  }

  @Test
  void passive_breedingEngagesOnlyWithProsperityAndStability() {
    SubstrateSemantics both = sem(0.1, 0.9, 0.1, 0.0, 0.1, 0.0, 0.9, 0.1, 0.1, 0.1, 0.1, 0.1);
    assertTrue(has(MobConditioningEngine.evaluate(both, null, null, SpeciesConditioning.COW, 0),
        BAND_BREED), "prosperity AND stability must enable breeding");

    SubstrateSemantics onlyProsperity =
        sem(0.1, 0.2, 0.1, 0.0, 0.1, 0.0, 0.9, 0.1, 0.1, 0.1, 0.1, 0.1);
    assertFalse(has(MobConditioningEngine.evaluate(onlyProsperity, null, null,
        SpeciesConditioning.COW, 0), BAND_BREED), "prosperity alone must not enable breeding");
  }

  // ── hostile ladder ────────────────────────────────────────────────────────────────────────────

  @Test
  void hostile_stressEngagesFromEcologicalStressOrTerritory() {
    SubstrateSemantics stressOnly = sem(0.55, 0.5, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0);
    assertTrue(has(MobConditioningEngine.evaluate(stressOnly, null, null,
        SpeciesConditioning.ZOMBIE, 0), BAND_STRESS));

    SubstrateSemantics territoryOnly = sem(0.1, 0.5, 0.0, 0.0, 0.35, 0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0);
    assertTrue(has(MobConditioningEngine.evaluate(territoryOnly, null, null,
        SpeciesConditioning.SKELETON, 0), BAND_STRESS));
  }

  @Test
  void hostile_conflictBandFromIntentOrConflictTendency() {
    SubstrateSemantics calm = sem(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    assertTrue(has(MobConditioningEngine.evaluate(calm, IntentType.ENGAGE_COMBAT, null,
        SpeciesConditioning.ZOMBIE, 0), BAND_AVOID));

    SubstrateSemantics conflicted = sem(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.9, 0.0, 0.0, 0.0);
    assertTrue(has(MobConditioningEngine.evaluate(conflicted, null, null,
        SpeciesConditioning.ZOMBIE, 0), BAND_AVOID));
  }

  @Test
  void hostile_modalBandRequiresNonNullModalAboveThreshold() {
    SubstrateSemantics calm = sem(0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    ModalSemantics low = new ModalSemantics(0.2, 0.2, AspectType.COMBATIVE, 0.2);
    ModalSemantics high = new ModalSemantics(0.2, 0.9, AspectType.COMBATIVE, 0.9);

    assertFalse(has(MobConditioningEngine.evaluate(calm, null, null,
        SpeciesConditioning.ZOMBIE, 0), BAND_MODAL), "null modal must not engage the modal band");
    assertFalse(has(MobConditioningEngine.evaluate(calm, null, low,
        SpeciesConditioning.ZOMBIE, 0), BAND_MODAL), "sub-threshold modal must not engage");
    assertTrue(has(MobConditioningEngine.evaluate(calm, null, high,
        SpeciesConditioning.ZOMBIE, 0), BAND_MODAL), "high combative intensity must engage");
  }

  // ── species-specific mapping (disjoint band sets per group) ─────────────────────────────────────

  @Test
  void speciesGroups_produceDisjointBandSets() {
    SubstrateSemantics s = sem(0.9, 0.5, 0.9, 0.9, 0.9, 0.0, 0.0, 0.9, 0.9, 0.0, 0.0, 0.0);
    int passive = MobConditioningEngine.evaluate(s, null, null, SpeciesConditioning.COW, 0);
    int hostile = MobConditioningEngine.evaluate(s, null, null, SpeciesConditioning.ZOMBIE, 0);

    assertTrue(has(passive, BAND_AVOID), "passive uses the flee band");
    assertFalse(has(passive, BAND_STRESS), "passive mobs must never receive the stress-modifier band");

    assertTrue(has(hostile, BAND_STRESS), "hostile uses the stress-modifier band");
    assertTrue(has(hostile, BAND_AVOID), "hostile uses the conflict band");
    assertFalse(has(hostile, BAND_MIGRATE), "hostile mobs must never receive passive migration");
    assertFalse(has(hostile, BAND_EXPLORE), "hostile mobs must never receive passive exploration");
    assertFalse(has(hostile, BAND_WANDER), "hostile mobs must never receive passive wander");
  }

  @Test
  void villagerGroup_evaluatesParityMigrationLadder() {
    SubstrateSemantics s = sem(0.0, 0.0, 0.65, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
    int mask = MobConditioningEngine.evaluate(s, null, null, SpeciesConditioning.VILLAGER, 0);
    assertTrue(has(mask, BAND_MIGRATE));
    assertFalse(has(mask, BAND_AVOID));
  }

  // ── bounded magnitudes ──────────────────────────────────────────────────────────────────────────

  @Test
  void stressMagnitudes_areZeroForNullSemantics() {
    assertEquals(0.0, MobConditioningEngine.stressSpeedAdd(null), 1e-12);
    assertEquals(0.0, MobConditioningEngine.stressFollowAdd(null), 1e-12);
    assertEquals(0.0, MobConditioningEngine.stressAttackAdd(null), 1e-12);
  }

  @Test
  void stressMagnitudes_areZeroAtZeroInput() {
    SubstrateSemantics zero = sem(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    assertEquals(0.0, MobConditioningEngine.stressSpeedAdd(zero), 1e-12);
    assertEquals(0.0, MobConditioningEngine.stressFollowAdd(zero), 1e-12);
    assertEquals(0.0, MobConditioningEngine.stressAttackAdd(zero), 1e-12);
  }

  @Test
  void stressMagnitudes_neverExceedTheirCaps() {
    SubstrateSemantics extreme = sem(1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0);
    // Exact clamped values at maximal input.
    assertEquals(0.13, MobConditioningEngine.stressSpeedAdd(extreme), 1e-12);   // 1.0*0.08 + 1.0*0.05
    assertEquals(8.0, MobConditioningEngine.stressFollowAdd(extreme), 1e-12);    // 1.0*8.0
    assertEquals(0.50, MobConditioningEngine.stressAttackAdd(extreme), 1e-12);   // 1.0*0.30 + 1.0*0.20
    // And every channel is provably bounded by its declared cap.
    assertTrue(MobConditioningEngine.stressSpeedAdd(extreme) <= MobConditioningEngine.MAX_STRESS_SPEED_ADD + 1e-12);
    assertTrue(MobConditioningEngine.stressFollowAdd(extreme) <= MobConditioningEngine.MAX_STRESS_FOLLOW_ADD + 1e-12);
    assertTrue(MobConditioningEngine.stressAttackAdd(extreme) <= MobConditioningEngine.MAX_STRESS_ATTACK_ADD + 1e-12);
  }

  @Test
  void stressMagnitudes_treatNaNAsZero() {
    SubstrateSemantics nan = sem(Double.NaN, 0, 0, 0, Double.NaN, 0, 0, 0, Double.NaN, 0, 0, 0);
    assertEquals(0.0, MobConditioningEngine.stressSpeedAdd(nan), 1e-12);
    assertEquals(0.0, MobConditioningEngine.stressFollowAdd(nan), 1e-12);
    assertEquals(0.0, MobConditioningEngine.stressAttackAdd(nan), 1e-12);
  }

  @Test
  void modalScale_matchesOriginalDModal1Curve() {
    assertEquals(0.0, MobConditioningEngine.modalScale(0.40), 1e-12, "at the floor the scale is 0");
    assertEquals(0.0, MobConditioningEngine.modalScale(0.30), 1e-12, "below the floor the scale is 0");
    assertEquals(0.5, MobConditioningEngine.modalScale(0.70), 1e-12, "midpoint scale is 0.5");
    assertEquals(1.0, MobConditioningEngine.modalScale(1.00), 1e-12, "at full intensity the scale is 1");
    assertEquals(0.0, MobConditioningEngine.modalScale(Double.NaN), 1e-12, "NaN scale is 0");
  }

  @Test
  void modalMagnitudes_respectCaps() {
    assertEquals(0.0, MobConditioningEngine.modalSpeedAdd(0.4), 1e-12);
    assertEquals(MobConditioningEngine.MODAL_SPEED_ADD, MobConditioningEngine.modalSpeedAdd(1.0), 1e-12);
    assertEquals(MobConditioningEngine.MODAL_FOLLOW_ADD, MobConditioningEngine.modalFollowAdd(1.0), 1e-12);
  }

  // ── navigation write policy (vanilla-AI compatibility) ───────────────────────────────────────────

  @Test
  void navWrite_onlyWhenIdleOrOnEngagementEdge() {
    assertFalse(MobConditioningEngine.shouldWriteNavigation(false, false, true),
        "no write when the band is not engaged");
    assertTrue(MobConditioningEngine.shouldWriteNavigation(false, true, true),
        "write when engaged and vanilla navigation is idle");
    assertFalse(MobConditioningEngine.shouldWriteNavigation(false, true, false),
        "no write when engaged but a path is already in progress — never overwrite vanilla movement");
    assertTrue(MobConditioningEngine.shouldWriteNavigation(true, true, false),
        "write once on the engagement edge even if a path is active");
    assertFalse(MobConditioningEngine.shouldWriteNavigation(true, false, false),
        "no write when the band is not engaged, even on an edge");
  }

  @Test
  void navWrite_doesNotRepeatWhileStateIsStableAndMoving() {
    // Simulate a steady engaged state with a non-idle navigation: after the initial edge,
    // no further writes may occur until navigation goes idle.
    boolean firstWrite = MobConditioningEngine.shouldWriteNavigation(true, true, false);
    assertTrue(firstWrite, "the engagement edge writes once");
    for (int i = 0; i < 50; i++) {
      assertFalse(MobConditioningEngine.shouldWriteNavigation(false, true, false),
          "steady engaged + moving state must never re-issue a navigation write");
    }
  }
}
