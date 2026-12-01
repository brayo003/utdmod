package com.utdmod.api;

import java.util.Optional;

/**
 * Controlled write interface through which companion mods submit bounded substrate actuation.
 *
 * <p>This is the write half of the companion architecture. A caller cannot mutate A/M/D/S/B
 * directly: every submission passes the seven-step validation chain — source, world, server thread,
 * loaded chunk, rate limit, actuation validation, sink — and is applied only by the existing core
 * sink. An unregistered source never reaches the sink.
 *
 * <p>Contract:
 * <ul>
 *   <li>All methods are server-thread only. A call that reaches the thread guard off the owning
 *       server thread is rejected with {@link ActuationRejectReason#OFF_THREAD}.</li>
 *   <li>A chunk that is not loaded is rejected; a chunk is never force-loaded to satisfy a
 *       submission.</li>
 *   <li>{@link #validate(ActuationRequest)} is a read-only dry-run: it applies nothing and does not
 *       consume a rate-limit slot.</li>
 *   <li>{@link #submit(ActuationRequest)} is synchronous: {@link ActuationOutcome.Status#ACCEPTED}
 *       is returned only when the sink actually applied the event.</li>
 *   <li>Outcomes are retained in a bounded, insertion-ordered history for later inspection via
 *       {@link #getOutcome(String)}; the history is dropped on server shutdown.</li>
 * </ul>
 *
 * <p>API version is explicit so a companion can refuse an incompatible UTD build instead of
 * guessing. Additive request/result fields do not bump {@link #API_VERSION}; a breaking contract
 * change does.
 */
public interface UTDActuationProvider {

    /** Bumped only when an existing method's contract changes; additive fields do not bump. */
    int API_VERSION = 1;

    /** @return this provider's contract version; compare against {@link #API_VERSION}. */
    int getApiVersion();

    /**
     * Dry-run the validation chain without applying anything and without consuming a rate-limit
     * slot.
     *
     * @param request the request to test; {@code null} is rejected
     * @return a validation describing whether the request would be accepted now
     */
    ActuationValidation validate(ActuationRequest request);

    /**
     * Validate and submit one bounded perturbation synchronously.
     *
     * @param request the request to submit; {@code null} yields a rejected outcome
     * @return the synchronous outcome, never {@code null}
     */
    ActuationOutcome submit(ActuationRequest request);

    /**
     * Retrieve a previously recorded outcome by its request id.
     *
     * @param requestId the correlation id used at submit time
     * @return the outcome, or {@link Optional#empty()} when no such submission was recorded (or the
     *         history has since been invalidated)
     */
    Optional<ActuationOutcome> getOutcome(String requestId);

    /** @return the default server-thread actuation provider for this UTD installation. */
    static UTDActuationProvider serverThreadProvider() {
        return DefaultUTDActuationProvider.INSTANCE;
    }

    /**
     * Internal lifecycle hook: drop the recorded-outcome history on SERVER_STOPPING so the static
     * store cannot leak stale entries across server restarts in one JVM.
     */
    static void clearOutcomes() {
        DefaultUTDActuationProvider.INSTANCE.clearOutcomes();
    }
}
