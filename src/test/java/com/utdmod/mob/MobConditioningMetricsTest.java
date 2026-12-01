package com.utdmod.mob;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Unit tests for {@link MobConditioningMetrics} — the observational instrumentation counters.
 *
 * <p>The counters are server-thread-only static longs with package-private mutators; this test
 * lives in the same package so it can drive them directly and assert the accounting is exact and
 * that {@link MobConditioningMetrics#reset()} zeroes every channel.
 */
class MobConditioningMetricsTest {

  @BeforeEach
  @AfterEach
  void reset() {
    MobConditioningMetrics.reset();
  }

  @Test
  void freshCountersAreZero() {
    MobConditioningMetrics.Snapshot s = MobConditioningMetrics.snapshot();
    assertEquals(0, s.chunksEvaluated());
    assertEquals(0, s.entitiesEvaluated());
    assertEquals(0, s.entitiesConditioned());
    assertEquals(0, s.profileUpdates());
    assertEquals(0, s.stateTransitions());
    assertEquals(0, s.modifierApplications());
    assertEquals(0, s.modifierRemovals());
    assertEquals(0, s.navigationWrites());
    assertEquals(0, s.interpretationLookups());
    assertEquals(0, s.totalDurationNanos());
    assertEquals(0, s.maxDurationNanos());
  }

  @Test
  void countersAccumulateExactly() {
    MobConditioningMetrics.recordChunk(1_000);
    MobConditioningMetrics.recordChunk(3_000);
    MobConditioningMetrics.addEntitiesEvaluated(4);
    MobConditioningMetrics.addEntitiesConditioned(2);
    MobConditioningMetrics.addStateTransitions(3);
    MobConditioningMetrics.addModifierApplications(5);
    MobConditioningMetrics.addModifierRemovals(1);
    MobConditioningMetrics.addNavigationWrites(2);
    MobConditioningMetrics.addInterpretationLookups(1);

    MobConditioningMetrics.Snapshot s = MobConditioningMetrics.snapshot();
    assertEquals(2, s.chunksEvaluated());
    assertEquals(4_000, s.totalDurationNanos());
    assertEquals(3_000, s.maxDurationNanos(), "max duration must track the slowest chunk");
    assertEquals(4, s.entitiesEvaluated());
    assertEquals(2, s.entitiesConditioned());
    assertEquals(3, s.stateTransitions());
    assertEquals(3, s.profileUpdates(), "every state transition is also a profile update");
    assertEquals(5, s.modifierApplications());
    assertEquals(1, s.modifierRemovals());
    assertEquals(2, s.navigationWrites());
    assertEquals(1, s.interpretationLookups());
  }

  @Test
  void nonPositiveAddsAreIgnored() {
    MobConditioningMetrics.addEntitiesEvaluated(0);
    MobConditioningMetrics.addEntitiesEvaluated(-3);
    MobConditioningMetrics.addModifierApplications(-1);
    MobConditioningMetrics.addNavigationWrites(0);
    MobConditioningMetrics.Snapshot s = MobConditioningMetrics.snapshot();
    assertEquals(0, s.entitiesEvaluated());
    assertEquals(0, s.modifierApplications());
    assertEquals(0, s.navigationWrites());
  }

  @Test
  void resetClearsEveryChannel() {
    MobConditioningMetrics.recordChunk(500);
    MobConditioningMetrics.addEntitiesEvaluated(1);
    MobConditioningMetrics.addEntitiesConditioned(1);
    MobConditioningMetrics.addStateTransitions(1);
    MobConditioningMetrics.addModifierApplications(1);
    MobConditioningMetrics.addModifierRemovals(1);
    MobConditioningMetrics.addNavigationWrites(1);
    MobConditioningMetrics.addInterpretationLookups(1);

    MobConditioningMetrics.reset();

    MobConditioningMetrics.Snapshot s = MobConditioningMetrics.snapshot();
    assertEquals(0, s.chunksEvaluated());
    assertEquals(0, s.entitiesEvaluated());
    assertEquals(0, s.entitiesConditioned());
    assertEquals(0, s.profileUpdates());
    assertEquals(0, s.stateTransitions());
    assertEquals(0, s.modifierApplications());
    assertEquals(0, s.modifierRemovals());
    assertEquals(0, s.navigationWrites());
    assertEquals(0, s.interpretationLookups());
    assertEquals(0, s.totalDurationNanos());
    assertEquals(0, s.maxDurationNanos());
  }

  @Test
  void snapshotIsAnImmutableCopy() {
    MobConditioningMetrics.addEntitiesEvaluated(1);
    MobConditioningMetrics.Snapshot first = MobConditioningMetrics.snapshot();
    MobConditioningMetrics.addEntitiesEvaluated(1);
    MobConditioningMetrics.Snapshot second = MobConditioningMetrics.snapshot();
    assertTrue(first.entitiesEvaluated() == 1);
    assertTrue(second.entitiesEvaluated() == 2);
  }
}
