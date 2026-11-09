package com.utdmod.experiment.harness;

/**
 * Correlation state for a single harness intervention across the server↔client bridge.
 *
 * <p>The lower half ({@link #ACKNOWLEDGED}..{@link #CANCELLED}) is produced by the client and sent
 * back to the server; the server additionally owns {@link #PENDING} (request sent, nothing heard
 * yet) and {@link #DISCONNECTED} (the owning client vanished). Keeping both sides on one enum makes
 * the transport states directly comparable and machine-readable.
 *
 * <p>Nothing here fabricates success: {@link #COMPLETED} is only ever set by the client after a
 * real Baritone task has been observed running and then stopping, and the server still records the
 * independently observed world changes (see {@code InterventionBlockLedger}).
 */
public enum HarnessInterventionState {
  /** Server: request dispatched, no acknowledgement received yet. */
  PENDING(0),
  /** Client: request received and accepted for execution. */
  ACKNOWLEDGED(1),
  /** Client: no Baritone executor is present (mod absent or API incompatible). */
  UNAVAILABLE(2),
  /** Client: request refused (e.g. another intervention already running). */
  REJECTED(3),
  /** Client: the Baritone task is executing. */
  RUNNING(4),
  /** Client: the Baritone task finished. */
  COMPLETED(5),
  /** Client: the Baritone task failed. */
  FAILED(6),
  /** Client or server: the task was cancelled. */
  CANCELLED(7),
  /** Server: the owning client disconnected before the intervention finished. */
  DISCONNECTED(8);

  private final int id;

  HarnessInterventionState(int id) {
    this.id = id;
  }

  public int id() {
    return id;
  }

  public static HarnessInterventionState fromId(int id) {
    for (HarnessInterventionState s : values()) {
      if (s.id == id) {
        return s;
      }
    }
    return FAILED;
  }

  /** @return whether this state is a final disposition for an intervention. */
  public boolean isTerminal() {
    return this == COMPLETED
        || this == FAILED
        || this == CANCELLED
        || this == UNAVAILABLE
        || this == REJECTED
        || this == DISCONNECTED;
  }
}
