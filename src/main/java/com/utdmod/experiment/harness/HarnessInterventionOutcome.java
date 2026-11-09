package com.utdmod.experiment.harness;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The actual, observed outcome of an intervention — as opposed to the {@link HarnessInterventionSpec}
 * that was merely requested.
 *
 * <p>{@code executed == false} means the operator never ran (e.g. Baritone absent). Counts are then
 * zero and {@code status} is {@code NOT_EXECUTED}; the requested actions are still recorded in the
 * spec so the difference between requested and completed actions is explicit.
 */
public final class HarnessInterventionOutcome {
  public enum Status { COMPLETED, FAILED, CANCELLED, NOT_EXECUTED, IN_PROGRESS }

  public final Status status;
  public final boolean executed;
  /**
   * Whether the operator could report exact action counts. Some operators (e.g. the Baritone task
   * adapter) can report task lifecycle but not per-block counts; those runs set this false and the
   * counts below must be read as "not measured" rather than zero.
   */
  public final boolean countsAvailable;
  public final int blocksMined;
  public final int blocksPlaced;
  public final int chunksTraversed;
  public final long startedTick;
  public final long endedTick;
  public final String failureReason;
  /** Human-readable coordinates touched ("x,y,z"); bounded to avoid unbounded records. */
  public final List<String> affectedCoordinates;
  /** Correlation id of the client-side intervention that produced this outcome, or {@code null}. */
  public final String interventionId;
  /**
   * Server-observed verification evidence when available (e.g. block id, measured removals, affected
   * chunks). Populated from observed world changes, never from the operator's requested quantity.
   * Empty when no verification ran.
   */
  public final Map<String, Object> verification;

  public HarnessInterventionOutcome(
      Status status,
      boolean executed,
      boolean countsAvailable,
      int blocksMined,
      int blocksPlaced,
      int chunksTraversed,
      long startedTick,
      long endedTick,
      String failureReason,
      List<String> affectedCoordinates) {
    this(status, executed, countsAvailable, blocksMined, blocksPlaced, chunksTraversed,
        startedTick, endedTick, failureReason, affectedCoordinates, null, Map.of());
  }

  public HarnessInterventionOutcome(
      Status status,
      boolean executed,
      boolean countsAvailable,
      int blocksMined,
      int blocksPlaced,
      int chunksTraversed,
      long startedTick,
      long endedTick,
      String failureReason,
      List<String> affectedCoordinates,
      String interventionId,
      Map<String, Object> verification) {
    this.status = status;
    this.executed = executed;
    this.countsAvailable = countsAvailable;
    this.blocksMined = blocksMined;
    this.blocksPlaced = blocksPlaced;
    this.chunksTraversed = chunksTraversed;
    this.startedTick = startedTick;
    this.endedTick = endedTick;
    this.failureReason = failureReason;
    this.affectedCoordinates = affectedCoordinates == null
        ? List.of()
        : List.copyOf(affectedCoordinates);
    this.interventionId = interventionId;
    this.verification = verification == null
        ? Map.of()
        : Collections.unmodifiableMap(new LinkedHashMap<>(verification));
  }

  public static HarnessInterventionOutcome notExecuted(long tick, String reason) {
    return new HarnessInterventionOutcome(
        Status.NOT_EXECUTED, false, true, 0, 0, 0, tick, tick, reason, List.of());
  }

  public Map<String, Object> toMap() {
    Map<String, Object> m = new LinkedHashMap<>();
    m.put("status", status.name());
    m.put("executed", executed);
    m.put("counts_available", countsAvailable);
    m.put("blocks_mined", blocksMined);
    m.put("blocks_placed", blocksPlaced);
    m.put("chunks_traversed", chunksTraversed);
    m.put("started_tick", startedTick);
    m.put("ended_tick", endedTick);
    if (failureReason != null) {
      m.put("failure_reason", failureReason);
    }
    m.put("affected_coordinates", new ArrayList<>(affectedCoordinates));
    if (interventionId != null) {
      m.put("intervention_id", interventionId);
    }
    m.put("verification", new LinkedHashMap<>(verification));
    return m;
  }
}
