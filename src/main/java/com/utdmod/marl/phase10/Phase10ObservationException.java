package com.utdmod.marl.phase10;

/** Fail-closed Phase 10 observation error. */
public final class Phase10ObservationException extends RuntimeException {
    public enum Reason {
        NULL_DATA,
        INVALID_ARGUMENT,
        INVALID_COMBAT_FEATURES,
        NON_FINITE_VALUE,
        NO_PUBLISHED_EPOCH,
        NULL_PUBLISHED_VIEW
    }

    public Phase10ObservationException(Reason reason, String message) {
        super(reason.name() + ": " + message);
    }
    public Phase10ObservationException(Reason reason, String message, Throwable cause) {
        super(reason.name() + ": " + message, cause);
    }
}
