package com.utdmod.marl.phase9;

/** Fail-closed Phase 9 model load/inference error. */
public final class Phase9ModelException extends RuntimeException {
    public Phase9ModelException(String message) { super(message); }
    public Phase9ModelException(String message, Throwable cause) { super(message, cause); }
}
