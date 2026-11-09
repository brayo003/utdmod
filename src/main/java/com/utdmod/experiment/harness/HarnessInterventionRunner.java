package com.utdmod.experiment.harness;

/**
 * Executes an intervention on behalf of the harness.
 *
 * <p>This is the seam that keeps the harness decoupled from Baritone (or any other operator). A
 * Baritone-backed implementation adapts {@code ResearchAgentController}; when no operator is
 * present a {@link NoOpHarnessInterventionRunner} reports {@link #isAvailable()} false and every
 * intervention is recorded as requested-but-not-executed.
 */
public interface HarnessInterventionRunner {

  /** @return whether an operator can actually execute interventions right now. */
  boolean isAvailable();

  /** Human-readable description (e.g. "baritone via agent agent0" or "no operator"). */
  String describe();

  /** Begin executing the requested intervention. */
  void start(HarnessInterventionSpec spec, long tick);

  /**
   * Poll for completion.
   *
   * @return the final outcome once the intervention has stopped, or {@code null} while it is still
   *     running.
   */
  HarnessInterventionOutcome poll(long tick);

  /** Abort a running intervention; subsequent {@link #poll(long)} may return a CANCELLED outcome. */
  void cancel(long tick);

  /**
   * Terminalize an intervention the harness is aborting (e.g. its phase timed out) and release any
   * resources.
   *
   * <p>Unlike {@link #cancel(long)}, this is expected to return the best-available terminal outcome
   * so that any independently observed evidence (for example the server-side block ledger) is
   * preserved instead of being discarded. A {@code FAILED} status is appropriate here: an aborted
   * intervention is a failure even when physical activity was observed. Returning {@code null}
   * means the runner could not produce an outcome; the harness then records a conservative failure.
   *
   * <p>The default implementation cancels and delegates to {@link #poll(long)}; runners that can
   * report observed evidence should override it.
   */
  default HarnessInterventionOutcome abort(long tick, String reason) {
    cancel(tick);
    return poll(tick);
  }
}
