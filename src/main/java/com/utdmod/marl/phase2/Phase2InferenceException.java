package com.utdmod.marl.phase2;

/** Structured Phase 2 inference validation/overflow failure. */
public final class Phase2InferenceException extends RuntimeException {
    public enum Reason {
        NULL_MODEL, NULL_OBSERVATION, SCHEMA_MISMATCH, DIMENSION_MISMATCH,
        NON_FINITE_OBSERVATION, NON_FINITE_LOGITS, NON_FINITE_PROBABILITY
    }

    private final Reason reason;

    public Phase2InferenceException(Reason reason, String message) {
        super(message);
        this.reason = reason;
    }

    public Reason reason() { return reason; }
}
