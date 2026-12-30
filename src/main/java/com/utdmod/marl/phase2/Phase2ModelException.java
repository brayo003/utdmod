package com.utdmod.marl.phase2;

/** Raised when a Phase 2 model artifact is malformed or incompatible. */
public final class Phase2ModelException extends RuntimeException {
    public Phase2ModelException(String message) { super(message); }
    public Phase2ModelException(String message, Throwable cause) { super(message, cause); }
}
