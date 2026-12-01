package com.utdmod.api;

/**
 * Immutable result of {@link UTDActuationProvider#submit(ActuationRequest)}.
 *
 * <p>Outcomes are synchronous and deterministic: {@link Status#ACCEPTED} means the substrate sink
 * actually applied the event. A rejected submission never reports success and always carries a
 * {@link #rejectReason()}.
 *
 * @param status       whether the sink applied the event
 * @param requestId    the correlation id of the submitting request (never {@code null} on submit)
 * @param sourceId     the source id the request named, or {@code null} when none was supplied
 * @param rejectReason the step that rejected the request, or {@code null} when accepted
 * @param detail       human-readable explanation, or {@code null} when accepted
 */
public record ActuationOutcome(Status status, String requestId, String sourceId,
                               ActuationRejectReason rejectReason, String detail) {

    public enum Status { ACCEPTED, REJECTED }

    /** @return {@code true} when the sink applied the event. */
    public boolean accepted() {
        return status == Status.ACCEPTED;
    }

    /** @return an accepted outcome with no reason. */
    public static ActuationOutcome ok(String requestId, String sourceId) {
        return new ActuationOutcome(Status.ACCEPTED, requestId, sourceId, null, null);
    }

    /** @return a rejected outcome carrying the failing step and an explanation. */
    public static ActuationOutcome rejected(String requestId, String sourceId,
                                            ActuationRejectReason reason, String detail) {
        return new ActuationOutcome(Status.REJECTED, requestId, sourceId, reason, detail);
    }
}
