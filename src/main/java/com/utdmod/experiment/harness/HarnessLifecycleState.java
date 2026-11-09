package com.utdmod.experiment.harness;

/**
 * Lifecycle states for a controlled gameplay experiment.
 *
 * <p>Linear phase order for a successful run:
 * INITIALIZING → BASELINE → INTERVENTION → OBSERVATION → RECOVERY → COMPLETED.
 * FAILED and CANCELLED are terminal states reachable from any non-terminal phase.
 *
 * <p>The state machine is observational only: it never writes to the substrate field and never
 * mutates field coefficients. See {@link ExperimentHarness}.
 */
public enum HarnessLifecycleState {
  INITIALIZING,
  BASELINE,
  INTERVENTION,
  OBSERVATION,
  RECOVERY,
  COMPLETED,
  FAILED,
  CANCELLED;

  public boolean isTerminal() {
    return this == COMPLETED || this == FAILED || this == CANCELLED;
  }
}
