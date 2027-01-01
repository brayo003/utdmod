package com.utdmod.marl.phase10;

/** Fail-closed Phase 9 model load/inference error. */
public final class Phase10ModelException extends RuntimeException {
    public Phase10ModelException(String message) { super(message); }
    public Phase10ModelException(String message, Throwable cause) { super(message, cause); }
}
