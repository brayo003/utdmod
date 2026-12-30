package com.utdmod.marl.phase2;

/** Immutable result of one deterministic Phase 2 MLP forward pass. */
public final class Phase2InferenceResult {
    private final String modelId;
    private final String modelVersion;
    private final double[] logits;
    private final double[] probabilities;
    private final int action;
    private final double value;
    private final long inferenceNanos;

    public Phase2InferenceResult(String modelId, String modelVersion, double[] logits,
                                 double[] probabilities, int action, double value,
                                 long inferenceNanos) {
        this.modelId = modelId;
        this.modelVersion = modelVersion;
        this.logits = logits.clone();
        this.probabilities = probabilities.clone();
        this.action = action;
        this.value = value;
        this.inferenceNanos = inferenceNanos;
    }

    public String modelId() { return modelId; }
    public String modelVersion() { return modelVersion; }
    public double[] logits() { return logits.clone(); }
    public double[] probabilities() { return probabilities.clone(); }
    public int action() { return action; }
    public double value() { return value; }
    public long inferenceNanos() { return inferenceNanos; }
}
