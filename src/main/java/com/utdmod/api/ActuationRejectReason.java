package com.utdmod.api;

/**
 * Typed rejection reason for a {@link UTDActuationProvider} submission or validation.
 *
 * <p>Each value names the step of the seven-step validation chain that rejected the request, so a
 * companion can react deterministically instead of parsing a message:
 * <ol>
 *   <li>{@link #UNREGISTERED_SOURCE} — source validation.</li>
 *   <li>{@link #NO_WORLD} — world validation.</li>
 *   <li>{@link #OFF_THREAD} — server-thread validation.</li>
 *   <li>{@link #NO_CHUNK} / {@link #CHUNK_UNLOADED} — loaded-chunk validation (never force-loads).</li>
 *   <li>{@link #RATE_LIMITED} — rate limiting.</li>
 *   <li>{@link #SINK_REJECTED} — actuation validation (bounds, dimensions, thread) or sink
 *       rejection. The gate reports a single reason for steps 6 and 7 because the sink is the
 *       authority for both and never partially applies an event.</li>
 * </ol>
 *
 * <p>The value set is deliberately identical to the integration gate's internal reason enum so the
 * mapping is a total, deterministic one-to-one correspondence.
 */
public enum ActuationRejectReason {

    /** No world was supplied. */
    NO_WORLD,
    /** Called off the owning server thread. */
    OFF_THREAD,
    /** No target chunk supplied. */
    NO_CHUNK,
    /** The target chunk is not loaded (and is never force-loaded). */
    CHUNK_UNLOADED,
    /** The source id was never registered. */
    UNREGISTERED_SOURCE,
    /** The per-source / per-chunk rate limit rejected the submission. */
    RATE_LIMITED,
    /** The core sink rejected the event (dimension mismatch, magnitude/aspect bounds, …). */
    SINK_REJECTED
}
