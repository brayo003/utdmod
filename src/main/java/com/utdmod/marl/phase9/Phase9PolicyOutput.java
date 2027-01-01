package com.utdmod.marl.phase9;

import com.utdmod.marl.SkeletonAction;

/** Output of a Phase 9 learned policy (requested action before controller validation). */
public final class Phase9PolicyOutput {
    private final SkeletonAction requestedAction;
    private final long inferenceNanos;
    private final String diagnostic;
    private final double[] actionProbabilities;

    public Phase9PolicyOutput(SkeletonAction requestedAction, long inferenceNanos,
                              String diagnostic, double[] actionProbabilities) {
        this.requestedAction = requestedAction == null ? SkeletonAction.HOLD : requestedAction;
        this.inferenceNanos = Math.max(0L, inferenceNanos);
        this.diagnostic = diagnostic == null ? "" : diagnostic;
        this.actionProbabilities = actionProbabilities == null
            ? new double[7] : actionProbabilities.clone();
    }

    public SkeletonAction requestedAction() { return requestedAction; }
    public long inferenceNanos() { return inferenceNanos; }
    public String diagnostic() { return diagnostic; }
    public double[] actionProbabilities() { return actionProbabilities.clone(); }
}
