package com.utdmod.marl.phase9;

/** Raised when a Phase 9 observation cannot be built from committed published state. */
public final class Phase9ObservationException extends RuntimeException {
    public enum Reason {
        NULL_DATA,
        NO_PUBLISHED_EPOCH,
        NULL_PUBLISHED_VIEW,
        INVALID_COMBAT_FEATURES,
        NON_FINITE_VALUE,
        INVALID_ARGUMENT
    }

    private final Reason reason;

    public Phase9ObservationException(Reason reason, String message) {
        super(reason + ": " + message);
        this.reason = reason;
    }

    public Reason reason() { return reason; }
}
