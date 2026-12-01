package com.utdmod.mob;

/**
 * Instrumentation counters for the General Mobs conditioning layer.
 *
 * <p>These are <b>observational only</b> — incrementing a counter never changes conditioning
 * behaviour. They exist so that a live session (a later phase) can answer the performance
 * questions the architecture audit listed (Section H): how many entities are evaluated vs
 * actually conditioned, how often the profile changes, how many modifier writes/removals occur,
 * how many navigation writes are issued, and how long an update takes.
 *
 * <p>Server-thread only; plain {@code long} fields (no locking, no allocation).
 */
public final class MobConditioningMetrics {

  private static long chunksEvaluated;
  private static long entitiesEvaluated;
  private static long entitiesConditioned;
  private static long profileUpdates;
  private static long stateTransitions;
  private static long modifierApplications;
  private static long modifierRemovals;
  private static long navigationWrites;
  private static long interpretationLookups;
  private static long totalDurationNanos;
  private static long maxDurationNanos;

  private MobConditioningMetrics() {}

  static void recordChunk(long durationNanos) {
    chunksEvaluated++;
    totalDurationNanos += durationNanos;
    if (durationNanos > maxDurationNanos) {
      maxDurationNanos = durationNanos;
    }
  }

  static void addEntitiesEvaluated(int n) {
    if (n > 0) entitiesEvaluated += n;
  }

  static void addEntitiesConditioned(int n) {
    if (n > 0) entitiesConditioned += n;
  }

  static void addStateTransitions(int n) {
    if (n > 0) stateTransitions += n;
    if (n > 0) profileUpdates += n;
  }

  static void addModifierApplications(int n) {
    if (n > 0) modifierApplications += n;
  }

  static void addModifierRemovals(int n) {
    if (n > 0) modifierRemovals += n;
  }

  static void addNavigationWrites(int n) {
    if (n > 0) navigationWrites += n;
  }

  static void addInterpretationLookups(int n) {
    if (n > 0) interpretationLookups += n;
  }

  /** Immutable snapshot; safe to log or assert against in a test. */
  public record Snapshot(
      long chunksEvaluated,
      long entitiesEvaluated,
      long entitiesConditioned,
      long profileUpdates,
      long stateTransitions,
      long modifierApplications,
      long modifierRemovals,
      long navigationWrites,
      long interpretationLookups,
      long totalDurationNanos,
      long maxDurationNanos) {}

  public static Snapshot snapshot() {
    return new Snapshot(chunksEvaluated, entitiesEvaluated, entitiesConditioned, profileUpdates,
        stateTransitions, modifierApplications, modifierRemovals, navigationWrites,
        interpretationLookups, totalDurationNanos, maxDurationNanos);
  }

  public static void reset() {
    chunksEvaluated = 0;
    entitiesEvaluated = 0;
    entitiesConditioned = 0;
    profileUpdates = 0;
    stateTransitions = 0;
    modifierApplications = 0;
    modifierRemovals = 0;
    navigationWrites = 0;
    interpretationLookups = 0;
    totalDurationNanos = 0;
    maxDurationNanos = 0;
  }
}
