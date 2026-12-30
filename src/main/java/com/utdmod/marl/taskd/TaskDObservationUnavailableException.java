package com.utdmod.marl.taskd;

/** Explicit failure when required Task D environmental data is missing, unloaded or invalid. */
public class TaskDObservationUnavailableException extends RuntimeException {
    public enum Reason {
        NULL_DATA, UNLOADED_CHUNK, MISSING_PUBLISHED_CHUNK, NON_FINITE_SUBSTRATE,
        INVALID_CONTRACT, CONTROLLED_CLEAR
    }

    private final Reason reason;
    private final String receiverId;
    private final String detail;

    public TaskDObservationUnavailableException(Reason reason, String receiverId, String detail) {
        super("Task D observation unavailable (" + reason + ") receiver=" + receiverId + ": " + detail);
        this.reason = reason;
        this.receiverId = receiverId;
        this.detail = detail;
    }

    public Reason reason() { return reason; }
    public String receiverId() { return receiverId; }
    public String detail() { return detail; }
}
