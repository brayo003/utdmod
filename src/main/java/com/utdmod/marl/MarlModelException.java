package com.utdmod.marl;

/** Raised when a frozen model artifact is missing, malformed or contract-incompatible. */
public class MarlModelException extends RuntimeException {
    public MarlModelException(String message) { super(message); }
    public MarlModelException(String message, Throwable cause) { super(message, cause); }
}
