package com.utdmod.marl;

/** Raised when a Minecraft observation cannot be sampled with finite contract values. */
public class ObservationContractException extends RuntimeException {
    public enum Reason { NULL_DATA, NULL_VIEW, NON_FINITE_SUBSTRATE, NON_FINITE_ENTITY_POSITION,
        SCHEMA_MISMATCH }
    private final Reason reason;
    public ObservationContractException(Reason reason, String message) {
        super(message);
        this.reason = reason;
    }
    public Reason reason() { return reason; }
}
