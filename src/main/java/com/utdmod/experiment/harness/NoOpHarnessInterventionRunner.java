package com.utdmod.experiment.harness;

/**
 * Graceful-degradation runner used when no operator (e.g. Baritone) is available.
 *
 * <p>It never executes anything: the requested intervention is preserved in the spec, but the
 * outcome is always {@code NOT_EXECUTED} with zero completed actions. This keeps "requested" and
 * "completed" strictly separate.
 */
public final class NoOpHarnessInterventionRunner implements HarnessInterventionRunner {

  public static final NoOpHarnessInterventionRunner INSTANCE = new NoOpHarnessInterventionRunner();

  private final String reason;

  public NoOpHarnessInterventionRunner() {
    this("no intervention operator available (Baritone not installed / agent not connected)");
  }

  public NoOpHarnessInterventionRunner(String reason) {
    this.reason = reason == null ? "no intervention operator available" : reason;
  }

  @Override
  public boolean isAvailable() {
    return false;
  }

  @Override
  public String describe() {
    return "noop (" + reason + ")";
  }

  @Override
  public void start(HarnessInterventionSpec spec, long tick) {
    // Intentionally does nothing: no operator means no executed actions.
  }

  @Override
  public HarnessInterventionOutcome poll(long tick) {
    return HarnessInterventionOutcome.notExecuted(tick, reason);
  }

  @Override
  public void cancel(long tick) {
    // Nothing to cancel.
  }
}
