package com.utdmod.marl;

/** Raised for invalid inference input; callers must fall back rather than emit an action. */
public class MarlInferenceException extends RuntimeException {
    public enum Reason { NULL_MODEL, NULL_OBSERVATION, DIMENSION_MISMATCH,
        NON_FINITE_OBSERVATION, NON_FINITE_LOGITS, NON_FINITE_PROBABILITY }
    private final Reason reason;
    public MarlInferenceException(Reason reason, String message) {
        super(message);
        this.reason = reason;
    }
    public Reason reason() { return reason; }
}
