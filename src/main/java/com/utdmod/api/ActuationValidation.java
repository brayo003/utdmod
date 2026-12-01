package com.utdmod.api;

/**
 * Immutable result of {@link UTDActuationProvider#validate(ActuationRequest)}.
 *
 * <p>A validation is a read-only dry-run of the seven-step validation chain: it never applies an
 * event and never consumes a rate-limit slot. Use it to decide whether a submission would be
 * accepted without side effects.
 *
 * @param accepted       {@code true} when the request would be accepted now
 * @param rejectReason   the step that would reject the request, or {@code null} when accepted
 * @param detail         human-readable explanation, or {@code null} when accepted
 */
public record ActuationValidation(boolean accepted, ActuationRejectReason rejectReason, String detail) {

    /** @return an accepted validation with no reason. */
    public static ActuationValidation ok() {
        return new ActuationValidation(true, null, null);
    }

    /** @return a rejected validation carrying the failing step and an explanation. */
    public static ActuationValidation rejected(ActuationRejectReason reason, String detail) {
        return new ActuationValidation(false, reason, detail);
    }
}
