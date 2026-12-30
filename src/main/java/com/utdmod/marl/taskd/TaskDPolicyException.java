package com.utdmod.marl.taskd;

/** Fail-closed exception for frozen Task D model loading or inference. */
public class TaskDPolicyException extends RuntimeException {
    public TaskDPolicyException(String message) { super(message); }
    public TaskDPolicyException(String message, Throwable cause) { super(message, cause); }
}
