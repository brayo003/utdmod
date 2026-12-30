package com.utdmod.marl;

/** Immutable result of one deterministic two-head forward pass. */
public final class MarlInferenceResult {
    private final String modelId;
    private final double[] directionLogits;
    private final double[] exploitLogits;
    private final double[] directionProbabilities;
    private final double[] exploitProbabilities;
    private final int directionAction;
    private final int exploitAction;
    private final long inferenceNanos;

    public MarlInferenceResult(String modelId, double[] directionLogits, double[] exploitLogits,
                               double[] directionProbabilities, double[] exploitProbabilities,
                               int directionAction, int exploitAction, long inferenceNanos) {
        this.modelId = modelId;
        this.directionLogits = directionLogits.clone();
        this.exploitLogits = exploitLogits.clone();
        this.directionProbabilities = directionProbabilities.clone();
        this.exploitProbabilities = exploitProbabilities.clone();
        this.directionAction = directionAction;
        this.exploitAction = exploitAction;
        this.inferenceNanos = inferenceNanos;
    }

    public String modelId() { return modelId; }
    public double[] directionLogits() { return directionLogits.clone(); }
    public double[] exploitLogits() { return exploitLogits.clone(); }
    public double[] directionProbabilities() { return directionProbabilities.clone(); }
    public double[] exploitProbabilities() { return exploitProbabilities.clone(); }
    public int directionAction() { return directionAction; }
    public int exploitAction() { return exploitAction; }
    public long inferenceNanos() { return inferenceNanos; }
}
