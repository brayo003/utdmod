package com.utdmod.mob;

import com.utdmod.experiment.ActuatorOutcome;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Unit tests for the runtime-facing contracts of {@link MobConditioningService} that do not
 * require a live {@code ServerWorld}.
 *
 * <p>These tests pin the <b>configuration gating</b> and <b>latch lifecycle</b> behaviour at the
 * service boundary:
 * <ul>
 *   <li>When the switch is off, {@code conditionChunk} returns immediately with no world access
 *       and no metric movement — vanilla behaviour, zero conditioning work.</li>
 *   <li>When the switch is on, invalid input is rejected with {@code THRESHOLD_NOT_MET} rather
 *       than throwing.</li>
 *   <li>The hysteresis latch is empty after {@code clear()} and after a reset.</li>
 * </ul>
 *
 * <p>The world-dependent application paths (attribute-modifier writes, navigation writes, breeding
 * gating) require a live server and are validated in a later phase — see KNOWN_LIMITATIONS.md.
 */
class MobConditioningServiceTest {

  @BeforeEach
  @AfterEach
  void reset() {
    MobConditioningConfig.setEnabled(false);
    MobConditioningService.clear();
    MobConditioningMetrics.reset();
  }

  @Test
  void disabled_returnsNoChangeWithoutTouchingTheWorld() {
    // A null world/interpretation pair is safe only because the disabled short-circuit fires
    // before any world access — proving the switch is the very first gate on the execution path.
    assertEquals(ActuatorOutcome.NO_CHANGE, MobConditioningService.conditionChunk(null, null));
  }

  @Test
  void disabled_performsNoInstrumentedWork() {
    MobConditioningService.conditionChunk(null, null);
    MobConditioningMetrics.Snapshot s = MobConditioningMetrics.snapshot();
    assertEquals(0, s.chunksEvaluated());
    assertEquals(0, s.entitiesEvaluated());
    assertEquals(0, s.interpretationLookups());
    assertEquals(0, s.modifierApplications());
  }

  @Test
  void enabled_rejectsInvalidInputWithThresholdNotMet() {
    MobConditioningConfig.setEnabled(true);
    assertEquals(ActuatorOutcome.THRESHOLD_NOT_MET, MobConditioningService.conditionChunk(null, null));
  }

  @Test
  void clearEmptiesTheLatch() {
    assertEquals(0, MobConditioningService.latchSize());
    MobConditioningService.clear();
    assertEquals(0, MobConditioningService.latchSize());
  }

  // ── breeding semantics (Issue 3.2 correction) ────────────────────────────────────────────────

  @Test
  void breedingPolicy_liftsOnlyAnActivePostBreedCooldown() {
    // 6000 = the vanilla post-breed cooldown (AnimalEntity.BREEDING_COOLDOWN): the only age the
    // conditioning layer is permitted to reset, so a fed animal can breed again immediately.
    assertTrue(MobConditioningService.shouldLiftBreedingCooldown(6000),
        "an animal on the post-breed cooldown must have it lifted");
    assertTrue(MobConditioningService.shouldLiftBreedingCooldown(1),
        "any positive remaining cooldown is actionable");
  }

  @Test
  void breedingPolicy_leavesReadyAdultsAndBabiesUntouched() {
    // 0 = ready adult: no cooldown to lift; the vanilla food (love) gate must decide breeding.
    assertFalse(MobConditioningService.shouldLiftBreedingCooldown(0),
        "a ready adult must be left untouched so the vanilla food gate owns breeding");
    // -24000 = BABY_AGE: conditioning must never age up (or otherwise manipulate) a baby.
    assertFalse(MobConditioningService.shouldLiftBreedingCooldown(-24000),
        "a baby must be left untouched");
    assertFalse(MobConditioningService.shouldLiftBreedingCooldown(-1),
        "any negative (baby) breeding age must be left untouched");
  }

  @Test
  void breedingPolicy_isIdempotentAcrossRepeatedEvaluation() {
    // The first pass lifts the cooldown; the resulting age (0) is not actionable, so a second
    // pass performs no work — the correction cannot repeatedly manipulate breeding state.
    int afterFirstPass = 0; // setBreedingAge(0) result
    assertTrue(MobConditioningService.shouldLiftBreedingCooldown(6000));
    assertFalse(MobConditioningService.shouldLiftBreedingCooldown(afterFirstPass),
        "a lifted cooldown must not be re-lifted on subsequent passes");
  }
}
